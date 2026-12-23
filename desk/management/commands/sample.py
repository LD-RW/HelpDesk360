from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from desk.models import (
    Article,
    Category,
    Comment,
    Event,
    Message,
    Person,
    Rule,
    Survey,
    Target,
    Ticket,
)
from desk.policy import VERSION, Role, State


class Command(BaseCommand):
    help = "Populate an empty pilot with 2,000 synthetic tickets relative to the current hour."

    @transaction.atomic
    def handle(self, **options):
        if Ticket.objects.exists():
            raise CommandError("Sample requires an empty ticket table.")
        categories = list(Category.objects.select_related("team").order_by("name"))
        rules = list(Rule.objects.filter(version=VERSION).order_by("id"))
        if len(categories) != 30 or len(rules) != 9:
            raise CommandError("Run seed first.")
        now = timezone.now() - timedelta(minutes=10)
        student = Person.objects.get(email="student@campus.test")
        staff = Person.objects.get(email="staff@campus.test")
        agents = {
            u.team_id: u for u in Person.objects.filter(role=Role.TECH).order_by("-id")
        }
        targets, events, comments, ratings, invites = [], [], [], [], []
        tickets = []
        for i in range(2000):
            category = categories[i % 30]
            rule = rules[(i + i // 30) % 9]
            active = i >= 1800
            created = now - timedelta(
                days=0 if active else 7 + i % 35, hours=i % 2 if active else i % 24
            )
            title = [
                "Unable to connect",
                "Setup assistance",
                "Access unavailable",
                "Intermittent failure",
                "Configuration question",
            ][(i // 30) % 5]
            tickets.append(
                Ticket(
                    title=f"{category.name} · {title}",
                    description="Synthetic classroom support request for the semester pilot.",
                    requester=student if i % 7 == 0 else staff,
                    assignee=agents[category.team_id],
                    team=category.team,
                    category=category,
                    route_version=category.version,
                    rule=rule,
                    created=created,
                    state=State.WORK if active else State.CLOSED,
                    code="" if active else "CONFIG",
                    version=3 if active else 6,
                )
            )
        Ticket.objects.bulk_create(tickets)
        for i, t in enumerate(tickets):
            active = t.state == State.WORK
            response = t.created + timedelta(minutes=5)
            end = t.created + timedelta(
                minutes=t.rule.resolution + 10 if i % 8 == 0 else 45
            )
            if not active:
                t.cutoff = t.closed = end + timedelta(hours=120)
                if not t.team.security:
                    invites.append(
                        Message(
                            ticket=t,
                            recipient=t.requester,
                            reason="Satisfaction survey",
                            queued=t.closed,
                            sent=t.closed,
                        )
                    )
                    if i % 3:
                        ratings.append(Survey(ticket=t, score=3 + i % 3))
            for kind, completed in [
                ("response", response),
                ("resolution", None if active else end),
            ]:
                due = t.created + timedelta(minutes=getattr(t.rule, kind))
                breached = due if completed and completed >= due else None
                targets.append(
                    Target(
                        ticket=t,
                        cycle=1,
                        kind=kind,
                        start=t.created,
                        due=due,
                        completed=completed,
                        breached=breached,
                        delay=timedelta(),
                    )
                )
                if breached:
                    events.append(
                        Event(
                            ticket=t,
                            action="escalated",
                            at=due,
                            details={"sample": True, "kind": kind},
                        )
                    )
            comments.append(
                Comment(
                    ticket=t,
                    author=t.assignee,
                    body="Checking the classroom configuration.",
                    created=response,
                )
            )
            events.append(
                Event(
                    ticket=t,
                    actor=t.assignee,
                    action="assigned",
                    at=t.created,
                    details={"sample": True, "technician": t.assignee.name},
                )
            )
        Ticket.objects.bulk_update(tickets, ["closed", "cutoff"], batch_size=200)
        for model, rows in [
            (Target, targets),
            (Event, events),
            (Comment, comments),
            (Message, invites),
            (Survey, ratings),
        ]:
            model.objects.bulk_create(rows, batch_size=500)
        Article.objects.create(
            author=agents[categories[0].team_id],
            title="Reconnect to campus Wi-Fi",
            body="Forget the saved campus network, reconnect and sign in with your university account. If this fails, include the room number in a Network ticket.",
        )
        return "Loaded 2,000 fictional tickets."
