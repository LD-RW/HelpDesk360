from datetime import datetime, timedelta

from django.db.models import Avg, Count, F, Q
from django.utils import timezone
from rest_framework import serializers as s
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import Event, Target
from .policy import Role, require, visible
from .views import page


class Filters(s.Serializer):
    team = s.IntegerField(min_value=1, max_value=2**63 - 1, required=False)
    category = s.IntegerField(min_value=1, max_value=2**63 - 1, required=False)
    week = s.DateField(required=False)


def filtered(request):
    require(request.user.role == Role.MANAGER)
    f = Filters(data=request.GET)
    f.is_valid(raise_exception=True)
    fields = f.validated_data
    date = fields.pop("week", None)
    tickets = visible(request.user).filter(**fields)
    if date:
        if not 1900 <= date.year <= 9998:
            raise s.ValidationError("Week outside supported range.")
        start = timezone.make_aware(
            datetime.combine(date - timedelta(days=date.weekday()), datetime.min.time())
        )
        tickets = tickets.filter(
            created__gte=start, created__lt=start + timedelta(days=7)
        )
    return tickets


@api_view(["GET"])
def dashboard(request):
    rows = filtered(request)
    now = timezone.now()
    backlog = rows.filter(closed=None, cutoff=None)
    summary = backlog.aggregate(open=Count("id"), age=Avg(now - F("created")))
    stats = {}
    targets = Target.objects.filter(ticket__in=rows)
    for kind in ["response", "resolution"]:
        missed = Q(breached__isnull=False) | Q(
            completed=None, paused=None, due__lte=now, ticket__closed=None
        )
        stats[kind] = targets.filter(kind=kind).aggregate(
            met=Count("pk", filter=Q(completed__isnull=False, breached=None)),
            missed=Count("pk", filter=missed),
        )
    return Response(
        {
            "total": rows.count(),
            "open": summary["open"],
            "age_hours": round(summary["age"].total_seconds() / 3600, 1)
            if summary["age"]
            else 0,
            "sla": stats,
            **rows.aggregate(
                satisfaction=Avg("survey__score"), ratings=Count("survey")
            ),
        }
    )


@api_view(["GET"])
def audit(request):
    events = (
        Event.objects.filter(ticket__in=filtered(request))
        .select_related("actor")
        .order_by("-at", "-pk")
    )
    return page(
        request,
        events,
        lambda e: {
            "actor": e.actor.name if e.actor else "Worker",
            "action": e.action,
            "ticket": e.ticket_id,
            "at": e.at,
            "details": e.details,
        },
    )
