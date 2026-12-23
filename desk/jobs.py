import logging
from datetime import timedelta

from dateutil.relativedelta import relativedelta
from django.contrib.sessions.models import Session
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .clocks import evaluate
from .models import Heartbeat, Mail, Message, Target, Ticket
from .policy import State, visible

log = logging.getLogger("desk.jobs")


def outstanding():
    return Target.objects.filter(
        completed=None, breached=None, paused=None, ticket__closed=None
    )


def inspect_queue(now):
    heartbeat = Heartbeat.objects.filter(pk=1).first()
    pending = Message.objects.filter(sent=None)
    due = outstanding().order_by("due").first()
    oldest = pending.order_by("queued").first()
    cutoff = now - timedelta(seconds=45)
    return {
        "healthy": bool(
            heartbeat
            and heartbeat.at > cutoff
            and (not due or due.due > cutoff)
            and (not oldest or oldest.queued > cutoff)
        ),
        "heartbeat": heartbeat.at if heartbeat else None,
        "unsent": pending.count(),
        "oldest": oldest.queued if oldest else None,
        "due": due.due if due else None,
    }


@transaction.atomic
def dispatch(pk, now):
    message = Message.objects.select_for_update().filter(pk=pk, sent=None).first()
    if not message:
        return
    recipient = message.recipient
    if (
        not recipient.active
        or not visible(recipient).filter(pk=message.ticket_id).exists()
    ):
        log.error('{"event":"delivery_denied"}')
        return
    # The recipient inbox is the test relay. A single row is the delivery receipt.
    message.sent = now or timezone.now()
    message.save(update_fields=["sent"])


def tick(at=None):
    now = at or timezone.now()
    due = outstanding().filter(due__lte=now).values("ticket_id")
    ids = Ticket.objects.filter(
        Q(pk__in=due) | Q(state=State.RESOLVED, cutoff__lte=now)
    ).values_list("pk", flat=True)
    for pk in list(ids):
        with transaction.atomic():
            t = Ticket.objects.select_for_update().filter(pk=pk, closed=None).first()
            if t:
                evaluate(t, at or timezone.now())
    for pk in list(
        Message.objects.filter(sent=None)
        .order_by("queued")
        .values_list("pk", flat=True)
    ):
        dispatch(pk, at)
    Heartbeat.objects.update_or_create(pk=1, defaults={"at": at or timezone.now()})
    if not inspect_queue(at or timezone.now())["healthy"]:
        log.error('{"event":"queue_lag"}')


def purge(now):
    cutoff = now - relativedelta(months=24)
    count, _ = Ticket.objects.filter(closed__lte=cutoff).delete()
    Mail.objects.filter(ticket=None, received__lte=cutoff).delete()
    Session.objects.filter(expire_date__lte=now).delete()
    if count:
        log.info('{"event":"disposed","rows":%d}', count)
