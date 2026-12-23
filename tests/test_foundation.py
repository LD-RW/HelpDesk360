from datetime import timedelta

import pytest
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from desk.identity import identify
from desk.intake import create
from desk.models import Category, Rule, Ticket


def test_f01_session(people):
    claims = {
        "sub": "test-id",
        "iss": settings.ISSUER,
        "email_verified": True,
        "email": people["student"].email,
    }
    actor = identify(claims)
    for changed in [
        {"sub": "different"},
        {"email_verified": False},
        {"iss": "other"},
    ]:
        with pytest.raises(ValueError):
            identify({**claims, **changed})
    c = APIClient(enforce_csrf_checks=True)
    assert c.get("/api/me", secure=True).status_code == 401
    s = c.session
    s["person"] = actor.id
    s.save()
    assert c.get("/api/me", secure=True).json()["role"] == "requester"
    assert c.post("/api/tickets", {}, secure=True).status_code == 403
    s.set_expiry(-10)
    s.save()
    assert c.get("/api/tickets", secure=True).status_code == 401


def test_f04_all_pairs(people, payload, now):
    levels = ["High", "Medium", "Low"]
    for i, a in enumerate(levels):
        for j, b in enumerate(levels):
            t = create(people["student"], dict(payload, impact=a, urgency=b), now)
            assert t.rule.priority == "P" + ["123", "234", "344"][i][j]
            assert t.team.name == "Networks" and t.assignee is None
            minutes = [(15, 120), (60, 480), (240, 1440), (480, 2880)][
                int(t.rule.priority[1]) - 1
            ]
            assert [x.due for x in t.targets.order_by("pk")] == [
                now + timedelta(minutes=m) for m in minutes
            ]


def test_f02_private_file(client_as, payload):
    c = client_as("student")
    file = SimpleUploadedFile("log.txt", b"offline", content_type="text/plain")
    res = c.post("/api/tickets", dict(payload, attachments=[file]), secure=True)
    assert res.status_code == 201, res.content
    t = Ticket.objects.get()
    url = f"/api/attachments/{t.files.get().id}"
    assert c.get(url, secure=True).content == b"offline"
    for login in ["staff", "tech-6", "approver"]:
        assert client_as(login).get(url, secure=True).status_code == 404
    assert (
        client_as("tech-1")
        .get(f"/api/queues/{t.team_id}?priority=P2", secure=True)
        .json()["count"]
        == 1
    )


def test_f02_rollback(client_as, payload):
    c = client_as("student")
    for bad in [
        {"category": -1},
        {"urgency": ""},
        {"title": " "},
        {
            "attachments": [
                SimpleUploadedFile("log.png", b"invalid", content_type="image/png")
            ]
        },
    ]:
        assert (
            c.post("/api/tickets", {**payload, **bad}, secure=True).status_code == 400
        )
    Rule.objects.all().delete()
    assert c.post("/api/tickets", payload, secure=True).status_code == 400
    assert not Ticket.objects.exists()


def test_n05(people, payload, client_as):
    t = create(
        people["student"],
        dict(payload, category=Category.objects.get(name="Phishing").pk, change=True),
    )
    for login in people:
        c = client_as(login)
        allowed = people[login].cleared
        assert c.get("/api/tickets", secure=True).json()["count"] == int(allowed)
        assert c.get(f"/api/tickets/{t.pk}", secure=True).status_code == (
            200 if allowed else 404
        )


def test_logout_revokes_local_session(people, monkeypatch):
    import requests

    def offline(*args, **kwargs):
        raise requests.Timeout()

    monkeypatch.setattr("desk.identity.requests.post", offline)
    client = APIClient()
    session = client.session
    session["person"] = people["student"].pk
    session["refresh"] = "test"
    session.save()
    assert client.post("/auth/logout", secure=True).status_code == 302
    assert client.get("/api/me", secure=True).status_code == 401


def test_valid_png_and_disallowed_tiff(people, payload):
    from io import BytesIO

    from PIL import Image
    from rest_framework.exceptions import ValidationError

    for kind in ("PNG", "TIFF"):
        stream = BytesIO()
        Image.new("RGB", (2, 2)).save(stream, format=kind)
        upload = SimpleUploadedFile(
            "test.png", stream.getvalue(), content_type="image/png"
        )
        data = dict(payload, attachments=[upload])
        if kind == "PNG":
            assert create(people["staff"], data).files.get().mime == "image/png"
        else:
            with pytest.raises(ValidationError):
                create(people["staff"], data)


def test_queue_discovery_respects_scope(client_as, people, payload, now):
    from desk.jobs import tick

    student = people["student"]
    first = create(student, payload, now)
    urgent = create(student, dict(payload, urgency="High"), now)
    private = create(
        student, dict(payload, category=Category.objects.get(name="Phishing").pk), now
    )
    create(people["staff"], payload, now)
    tick(now + timedelta(hours=2))
    c = client_as("student")
    url = "/api/tickets"
    result = c.get(
        url, {"q": "hALL", "sort": "priority", "group": "open"}, secure=True
    ).json()
    assert [t["id"] for t in result["results"]] == [urgent.pk, first.pk]
    assert result["counts"] == {
        "open": 2,
        "all": 2,
        "waiting": 0,
        "resolved": 0,
        "escalated": 2,
    }
    result = c.get(url, {"q": f"hd-{private.pk}"}, secure=True).json()
    assert result["count"] == 0 and result["counts"]["all"] == 2
    result = c.get(
        url, {"group": "escalated", "priority": "P2", "sort": "oldest"}, secure=True
    ).json()
    assert result["count"] == 1 and result["results"][0]["id"] == first.pk
    for key in ["group", "sort"]:
        assert c.get(url, {key: "unknown"}, secure=True).status_code == 400


def test_queue_search_spans_pages(client_as, people, payload, now):
    student = people["student"]
    oldest = create(student, dict(payload, title="Printer offline"), now)
    for _ in range(20):
        create(student, payload, now)
    c = client_as("student")
    page = c.get("/api/tickets", {"page": 2}, secure=True).json()
    assert page["pages"] == 2 and page["count"] == page["counts"]["all"] == 21
    assert [row["id"] for row in page["results"]] == [oldest.pk]
    for term in ("PRINTER", f"HD-{oldest.pk}"):
        match = c.get("/api/tickets", {"q": term}, secure=True).json()
        assert match["count"] == match["pages"] == 1
        assert match["counts"]["all"] == 21
        assert match["results"][0]["id"] == oldest.pk
