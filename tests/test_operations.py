from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

import pytest
from django.db import connections
from rest_framework.exceptions import ValidationError

from desk.errors import Conflict
from desk.intake import create
from desk.jobs import tick
from desk.mailbox import receive
from desk.models import Event, Mail, Message, Ticket
from desk.workflow import mutate


def race(fn):
    start = Barrier(2)

    def run(index):
        try:
            start.wait(timeout=5)
            return fn(index)
        finally:
            connections.close_all()

    with ThreadPoolExecutor(2) as pool:
        return list(pool.map(run, [1, 2]))


@pytest.mark.django_db(transaction=True)
def test_f05_concurrent_claim(client_as, people, payload):
    t = create(people["student"], payload)

    def claim(n):
        name = f"tech-{n}"
        return (
            client_as(name)
            .post(
                f"/api/tickets/{t.pk}/assign",
                {"technician": people[name].pk, "version": 1},
                secure=True,
            )
            .status_code
        )

    assert sorted(race(claim)) == [200, 409]
    assert Event.objects.filter(action="assigned").count() == 1


def test_f06(work, people, client_as, now):
    tech = people["tech-1"]
    with pytest.raises(Conflict):
        mutate(tech, work.pk, "transitions", {"version": 3, "action": "start"}, now)
    with pytest.raises(ValidationError):
        mutate(tech, work.pk, "transitions", {"version": 3, "action": "resolve"}, now)
    mutate(
        tech,
        work.pk,
        "comments",
        {"version": 3, "body": "Secret", "internal": True},
        now,
    )
    assert work.targets.get(kind="response").completed is None
    mutate(tech, work.pk, "comments", {"version": 4, "body": "Testing"}, now)
    for login, count in [("student", 1), ("tech-1", 2)]:
        assert (
            len(
                client_as(login)
                .get(f"/api/tickets/{work.pk}", secure=True)
                .json()["comments"]
            )
            == count
        )


def test_f07_pause(work, people, now):
    tech = people["tech-1"]
    mutate(
        tech,
        work.pk,
        "comments",
        {"version": 3, "body": "Checking"},
        now + timedelta(minutes=20),
    )
    mutate(
        tech,
        work.pk,
        "transitions",
        {"version": 4, "action": "wait"},
        now + timedelta(minutes=90),
    )
    tick(now + timedelta(minutes=120))
    t = mutate(
        people["student"],
        work.pk,
        "comments",
        {"version": 5, "body": "Room 15"},
        now + timedelta(minutes=135),
    )
    assert t.state == "In progress"
    due = now + timedelta(hours=8, minutes=45)
    assert t.targets.get(kind="resolution").due == due
    tick(due - timedelta(seconds=1))
    assert not Message.objects.exists()
    tick(due)
    assert Message.objects.filter(sent=due).count() == 2
    assert t.targets.get(kind="response").completed == now + timedelta(minutes=20)


@pytest.mark.django_db(transaction=True)
def test_f08_workers(people, payload, now):
    t = create(people["student"], payload, now)
    for hours, count in [(1, 1), (8, 2)]:
        instant = now + timedelta(hours=hours)
        race(lambda _, at=instant: tick(at))
        tick(instant)
        assert t.events.filter(action="escalated").count() == count
        assert Message.objects.filter(sent=instant).count() == 2
        assert Message.objects.count() == count * 2


def test_f08_exact_reply_and_priority(work, people, now):
    due = now + timedelta(hours=1)
    mutate(people["tech-1"], work.pk, "comments", {"version": 3, "body": "Late"}, due)
    assert work.targets.get(kind="response").breached == due
    mutate(
        people["lead-1"],
        work.pk,
        "priority",
        {"version": 4, "impact": "High", "urgency": "High"},
        due,
    )
    assert work.targets.get(kind="response").due == due
    assert work.targets.get(kind="resolution").due == now + timedelta(hours=2)


def test_f03_mail(people):
    def mail(i, ref="", sender="student", envelope=None):
        address = sender + "@campus.test"
        raw = f"From: {address}\nMessage-ID: <{i}@test>\nSubject: Wi-Fi\n"
        if ref:
            raw += f"In-Reply-To: <{ref}@test>\n"
        return receive((raw + "\nNot working").encode(), envelope or address)

    assert mail(1) == "created"
    assert mail(1) == "replay"
    assert mail(2, 1) == "reply"
    assert mail(2, 1) == "replay"
    assert mail(3, 1, "staff") == "held"
    assert mail(4, 999) == "held"
    assert mail(5, 1, envelope="staff@campus.test") == "held"
    assert Ticket.objects.get().comments.count() == 1
    assert Mail.objects.filter(result="held").count() == 3


def test_pause_both_then_priority(work, people, now):
    tech = people["tech-1"]
    mutate(
        tech,
        work.pk,
        "transitions",
        {"version": 3, "action": "wait"},
        now + timedelta(minutes=10),
    )
    tick(now + timedelta(hours=2))
    assert not Message.objects.exists()
    reply = now + timedelta(hours=3)
    mutate(
        people["student"], work.pk, "comments", {"version": 4, "body": "Online"}, reply
    )
    assert work.targets.get(kind="response").due == reply + timedelta(minutes=50)
    mutate(
        people["lead-1"],
        work.pk,
        "priority",
        {"version": 5, "impact": "High", "urgency": "High"},
        reply,
    )
    assert work.targets.get(kind="response").due == reply + timedelta(minutes=5)


def test_handoff_retry_after_revocation(work, people, now):
    from desk.jobs import inspect_queue

    lead = people["lead-1"]
    due = now + timedelta(hours=1)
    mutate(
        people["tech-1"], work.pk, "comments", {"version": 3, "body": "Checking"}, due
    )
    lead.active = False
    lead.save()
    tick(due)
    assert Message.objects.filter(sent=None).count() == 1
    assert not inspect_queue(due + timedelta(seconds=46))["healthy"]
    lead.active = True
    lead.save()
    tick(due + timedelta(seconds=50))
    assert Message.objects.filter(sent__isnull=False).count() == 2


def test_drill_fixtures(people, now):
    from desk.management.commands.drill import fixtures

    ids = fixtures(now)
    tick(now - timedelta(seconds=1))
    assert not Message.objects.exists()
    tick(now)
    assert Message.objects.count() == 5
    assert Ticket.objects.get(pk=ids[2]).state == "Closed"
