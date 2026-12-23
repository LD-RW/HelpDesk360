from datetime import timedelta

import pytest
from dateutil.relativedelta import relativedelta
from rest_framework.exceptions import PermissionDenied

from desk.errors import Conflict
from desk.intake import create
from desk.jobs import inspect_queue, purge, tick
from desk.models import Category, Message, Ticket
from desk.workflow import mutate


def test_f09(people, payload, now):
    tech = people["tech-1"]
    t = create(people["student"], dict(payload, change=True), now)
    for v in [1, 2]:
        with pytest.raises(Conflict):
            mutate(tech, t.pk, "transitions", {"version": v, "action": "start"}, now)
        if v == 1:
            with pytest.raises(PermissionDenied):
                mutate(
                    people["student"],
                    t.pk,
                    "approval",
                    {"version": 1, "decision": "approved"},
                    now,
                )
            mutate(
                people["approver"],
                t.pk,
                "approval",
                {"version": 1, "decision": "approved"},
                now,
            )
    mutate(tech, t.pk, "assign", {"technician": tech.pk, "version": 2}, now)
    assert (
        mutate(tech, t.pk, "transitions", {"version": 3, "action": "start"}, now).state
        == "In progress"
    )
    assert t.events.get(action="approval").actor == people["approver"]
    other = create(people["student"], dict(payload, change=True), now)
    assert (
        mutate(
            people["approver"],
            other.pk,
            "approval",
            {"version": 1, "decision": "rejected"},
            now,
        ).state
        == "Rejected"
    )


@pytest.fixture
def resolved(work, people, now):
    return mutate(
        people["tech-1"],
        work.pk,
        "transitions",
        {"version": 3, "action": "resolve", "code": "VPN-RESET"},
        now,
    )


def test_f10(resolved, people):
    instant = resolved.cutoff - timedelta(seconds=1)
    t = mutate(
        people["student"],
        resolved.pk,
        "transitions",
        {"version": 4, "action": "reopen"},
        instant,
    )
    tick(resolved.cutoff)
    assert t.targets.get(cycle=2).due == instant + timedelta(hours=8)
    assert t.targets.count() == 3
    assert not Message.objects.exists()


def test_f11(resolved, people, client_as):
    with pytest.raises(Conflict):
        mutate(
            people["student"],
            resolved.pk,
            "transitions",
            {"version": 4, "action": "reopen"},
            resolved.cutoff,
        )
    tick(resolved.cutoff)
    tick(resolved.cutoff)
    assert Message.objects.get().sent == resolved.cutoff
    student = client_as("student")
    assert student.get("/api/inbox", secure=True).json()["count"] == 1
    url = f"/api/tickets/{resolved.pk}/survey"
    assert student.post(url, {"version": 5, "score": 6}, secure=True).status_code == 400
    assert student.post(url, {"version": 5, "score": 4}, secure=True).status_code == 200
    assert student.post(url, {"version": 6, "score": 2}, secure=True).status_code == 409
    assert (
        client_as("manager").get("/api/dashboard", secure=True).json()["satisfaction"]
        == 4
    )
    cutoff = resolved.cutoff + relativedelta(months=24)
    purge(cutoff - timedelta(seconds=1))
    assert Ticket.objects.exists()
    purge(cutoff)
    assert not Ticket.objects.exists()


def test_f12(client_as):
    data = {"title": "Campus Wi-Fi", "body": "Connect with your university account."}
    for login, code in [("student", 403), ("tech-1", 201)]:
        assert (
            client_as(login).post("/api/articles", data, secure=True).status_code
            == code
        )
    assert (
        client_as("student")
        .get("/api/articles?q=campus", secure=True)
        .json()["results"][0]["body"]
        == data["body"]
    )


def test_f13_f16_n05(work, people, payload, now, client_as, monkeypatch):
    t = create(
        people["student"],
        dict(payload, category=Category.objects.get(name="Malware").pk),
        now,
    )
    mutate(
        people["lead-1"],
        work.pk,
        "priority",
        {"version": 3, "impact": "High", "urgency": "High"},
        now,
    )
    instant = now + timedelta(hours=2)
    tick(instant)
    assert inspect_queue(instant)["healthy"]
    assert set(
        Message.objects.filter(ticket=t).values_list("recipient__email", flat=True)
    ) == {"security-manager@campus.test", "lead-4@campus.test"}
    monkeypatch.setattr("django.utils.timezone.now", lambda: instant)
    for endpoint in ["dashboard", "audit"]:
        assert (
            client_as("student").get("/api/" + endpoint, secure=True).status_code == 403
        )
    c = client_as("manager")
    report = c.get("/api/dashboard", secure=True).json()
    assert report["total"] == report["open"] == 1
    assert report["age_hours"] == 2
    assert report["sla"]["resolution"] == {"missed": 1, "met": 0}
    assert (
        c.get(
            f"/api/dashboard?team={work.team_id}&category={work.category_id}&week=2026-11-04",
            secure=True,
        ).json()
        == report
    )
    assert c.get("/api/dashboard?week=2026-11-09", secure=True).json()["total"] == 0
    assert (
        client_as("security-manager").get("/api/dashboard", secure=True).json()["total"]
        == 2
    )
    records = c.get("/api/audit", secure=True).json()["results"]
    assert {e["ticket"] for e in records} == {work.pk}
    assert {e["action"] for e in records} >= {"priority", "assigned", "escalated"}


def test_sample(people, client_as):
    from django.core.management import call_command

    call_command("sample")
    data = client_as("security-manager").get("/api/dashboard", secure=True).json()
    assert (data["total"], data["open"]) == (2000, 200)
    assert Ticket.objects.filter(team__security=True).count() == 400
    assert (
        client_as("manager").get("/api/dashboard", secure=True).json()["total"] == 1600
    )
