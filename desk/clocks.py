from datetime import timedelta

from django.db.models import Q

from .intake import audit, start_target
from .models import Message, Person
from .policy import Role, State


def notify(ticket, recipients, reason, now):
    for recipient in recipients:
        if recipient.active and (not ticket.team.security or recipient.cleared):
            Message.objects.get_or_create(
                ticket=ticket,
                recipient=recipient,
                reason=reason,
                defaults={"queued": now},
            )


def evaluate(ticket, now):
    for target in ticket.targets.filter(
        completed=None, breached=None, paused=None, due__lte=now
    ):
        target.breached = target.due
        target.save(update_fields=["breached"])
        reason = f"{target.kind} breach · cycle {target.cycle}"
        audit(ticket, None, "escalated", now, reason=reason, due=target.due.isoformat())
        recipients = Person.objects.select_related("team").filter(
            Q(role=Role.LEAD, team=ticket.team)
            | Q(role=Role.MANAGER, team=ticket.team if ticket.team.security else None)
        )
        notify(ticket, recipients, reason, now)
    if ticket.state == State.RESOLVED and now >= ticket.cutoff:
        ticket.state = State.CLOSED
        ticket.closed = now
        ticket.version += 1
        ticket.save()
        audit(ticket, None, "closed", now)
        notify(ticket, [ticket.requester], "Satisfaction survey", now)


def pause(ticket, now):
    ticket.targets.filter(completed=None, breached=None, due__gt=now).update(paused=now)


def resume(ticket, now):
    for target in ticket.targets.exclude(paused=None):
        elapsed = now - target.paused
        target.delay += elapsed
        target.due += elapsed
        target.paused = None
        target.save()


def reprioritize(ticket, rule, actor, now):
    previous = ticket.rule
    ticket.rule = rule
    for target in ticket.targets.filter(completed=None, breached=None):
        target.due = (
            target.start + target.delay + timedelta(minutes=getattr(rule, target.kind))
        )
        target.save()
    audit(
        ticket,
        actor,
        "priority",
        now,
        previous=previous.version,
        old=previous.priority,
        new=rule.priority,
    )
    evaluate(ticket, now)


def reopen(ticket, now):
    ticket.state = State.WORK
    ticket.cycle += 1
    ticket.cutoff = None
    ticket.code = ""
    start_target(ticket, "resolution", now)
