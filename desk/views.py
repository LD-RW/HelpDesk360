import re

from django.db.models import Count, Exists, OuterRef, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils.http import content_disposition_header
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework.decorators import api_view
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response

from .intake import create
from .models import Attachment, Category, Person, Target, Team, Ticket
from .policy import Role, require, visible


@ensure_csrf_cookie
@api_view(["GET"])
def me(request):
    u = request.user
    return Response(
        {
            "id": u.pk,
            "name": u.name,
            "role": u.role,
            "team": u.team_id,
            "teams": list(Team.objects.order_by("id").values("id", "name")),
            "agents": list(
                Person.objects.filter(team=u.team, role=Role.TECH, active=True).values(
                    "id", "name"
                )
            )
            if u.support
            else [],
        }
    )


@api_view(["GET"])
def categories(request):
    return Response(
        list(Category.objects.order_by("name").values("id", "name", "team_id"))
    )


def page(request, rows, serialize):
    p = PageNumberPagination()
    p.page_size = 20
    data = p.paginate_queryset(rows, request)
    return Response(
        {
            "count": p.page.paginator.count,
            "pages": p.page.paginator.num_pages,
            "results": [serialize(row) for row in data],
        }
    )


def summary(t):
    return {
        "id": t.pk,
        "title": t.title,
        "team": t.team.name,
        "category": t.category.name,
        "priority": t.rule.priority,
        "state": t.state,
        "created": t.created,
        "assignee": t.assignee.name if t.assignee else None,
        "version": t.version,
        "escalated": any(x.breached for x in t.targets.all()),
        "due": None
        if t.closed
        else min(
            (x.due for x in t.targets.all() if not x.completed and not x.paused),
            default=None,
        ),
    }


def tickets_for(user):
    return (
        visible(user)
        .select_related("team", "category", "rule", "assignee")
        .prefetch_related("targets")
    )


@api_view(["GET", "POST"])
def tickets(request, team=None):
    if team is not None:
        require(
            request.user.support
            and request.user.team_id == team
            and request.method == "GET"
        )
    if request.method == "POST":
        ticket = create(request.user, request.data)
        return Response({"id": ticket.pk}, status=201)
    rows = tickets_for(request.user)
    groups = {
        "open": Q(closed=None, cutoff=None),
        "waiting": Q(state=Ticket.State.WAIT),
        "resolved": Q(state=Ticket.State.RESOLVED),
        "escalated": Q(
            Exists(
                Target.objects.filter(ticket_id=OuterRef("pk"), breached__isnull=False)
            )
        ),
    }
    counts = rows.aggregate(
        all=Count("id"), **{k: Count("id", filter=q) for k, q in groups.items()}
    )
    if group := request.GET.get("group"):
        if group not in groups:
            raise ValidationError({"group": "Unknown ticket group."})
        rows = rows.filter(groups[group])
    if query := request.GET.get("q", "").strip():
        match = re.fullmatch(r"HD-([0-9]{1,18})", query, re.IGNORECASE)
        rows = (
            rows.filter(pk=int(match[1]))
            if match
            else rows.filter(title__icontains=query[:140])
        )
    for name, field in [("state", "state"), ("priority", "rule__priority")]:
        if request.GET.get(name):
            rows = rows.filter(**{field: request.GET[name]})
    orders = {
        "newest": ("-id",),
        "oldest": ("id",),
        "priority": ("rule__priority", "id"),
    }
    order = orders.get(request.GET.get("sort", "newest"))
    if order is None:
        raise ValidationError({"sort": "Unknown sort order."})
    response = page(request, rows.order_by(*order), summary)
    response.data["counts"] = counts
    return response


@api_view(["GET"])
def detail(request, pk):
    u = request.user
    t = get_object_or_404(tickets_for(u), pk=pk)
    comments = t.comments.select_related("author").order_by("id")
    if not u.support:
        comments = comments.filter(internal=False)
    return Response(
        {
            **summary(t),
            "description": t.description,
            "impact": t.rule.impact,
            "urgency": t.rule.urgency,
            "decision": t.decision,
            "change": bool(t.approver_id),
            "code": t.code,
            "cutoff": t.cutoff,
            "score": t.survey.score
            if hasattr(t, "survey") and u.role == Role.REQUESTER
            else None,
            "targets": [
                {
                    "kind": x.kind,
                    "cycle": x.cycle,
                    "due": x.due,
                    "completed": x.completed,
                    "breached": x.breached,
                    "paused": x.paused,
                }
                for x in t.targets.all()
            ],
            "files": list(t.files.values("id", "name")),
            "comments": [
                {
                    "author": c.author.name,
                    "created": c.created,
                    "body": c.body,
                    "internal": c.internal,
                }
                for c in comments
            ],
        }
    )


@api_view(["GET"])
def attachment(request, pk):
    file = get_object_or_404(Attachment, ticket__in=visible(request.user), pk=pk)
    response = HttpResponse(bytes(file.data), content_type=file.mime)
    response["Content-Disposition"] = content_disposition_header(True, file.name)
    return response


@api_view(["POST"])
def update(request, pk, operation):
    from .workflow import mutate

    t = mutate(request.user, pk, operation, request.data)
    return Response({"id": t.pk, "version": t.version, "state": t.state})


@api_view(["GET"])
def inbox(request):
    from .models import Message

    rows = Message.objects.filter(
        recipient=request.user, ticket__in=visible(request.user), sent__isnull=False
    ).order_by("-sent", "id")
    return page(
        request,
        rows,
        lambda m: {"ticket": m.ticket_id, "reason": m.reason, "sent": m.sent},
    )
