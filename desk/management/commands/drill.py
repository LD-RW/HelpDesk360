"""Exercise real worker timing using historical synthetic starts."""

from datetime import timedelta
from time import monotonic, sleep

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from desk.intake import create
from desk.models import Category, Message, Person
from desk.workflow import mutate


@transaction.atomic
def fixtures(due):
    student = Person.objects.get(email="student@campus.test")
    tech = Person.objects.get(email="tech-1@campus.test")
    tickets = []
    for name, age in [("response", 1), ("resolution", 8), ("survey", 121)]:
        start = due - timedelta(hours=age)
        t = create(
            student,
            {
                "category": Category.objects.get(name="Network").pk,
                "title": "Timing drill · " + name,
                "description": "Fictional service exercise.",
                "impact": "High",
                "urgency": "Medium",
            },
            start,
        )
        tickets.append(t.pk)
        if name != "response":
            mutate(tech, t.pk, "assign", {"version": 1, "technician": tech.pk}, start)
            mutate(tech, t.pk, "transitions", {"version": 2, "action": "start"}, start)
            mutate(
                tech,
                t.pk,
                "comments",
                {"version": 3, "body": "Checking."},
                start + timedelta(minutes=20),
            )
        if name == "survey":
            mutate(
                tech,
                t.pk,
                "transitions",
                {"version": 4, "action": "resolve", "code": "RESTORED"},
                start + timedelta(hours=1),
            )
    return tickets


class Command(BaseCommand):
    help = "Create three historical fixtures, then verify both escalation handoffs and survey dispatch within 60 seconds."

    def handle(self, **options):
        due = timezone.now() + timedelta(seconds=5)
        ids = fixtures(due)
        self.stdout.write(f"Response, resolution and survey tickets {ids}")
        end = monotonic() + 66
        while monotonic() < end:
            logged = list(
                Message.objects.filter(
                    ticket_id__in=ids, sent__isnull=False
                ).values_list("ticket_id", "sent")
            )
            if len(logged) >= 5:
                delays = [(sent - due).total_seconds() for _, sent in logged]
                if (
                    sorted(pk for pk, _ in logged)
                    == [ids[0], ids[0], ids[1], ids[1], ids[2]]
                    and min(delays) >= 0
                    and max(delays) <= 60
                ):
                    return f"Five handoffs verified. Maximum delay {max(delays):.3f} s."
                break
            sleep(1)
        raise CommandError("Timing or recipient count failed. Inspect worker health.")
