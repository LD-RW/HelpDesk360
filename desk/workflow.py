from datetime import timedelta

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers as s

from . import clocks
from .errors import Conflict
from .intake import Pair, audit
from .models import Comment, Person, Survey
from .policy import Role, State, require, visible


class Version(s.Serializer):
    version = s.IntegerField(min_value=1)


class Assignment(Version):
    technician = s.IntegerField(min_value=1, max_value=2**63 - 1)


class Transition(Version):
    action = s.ChoiceField(choices=["start", "wait", "resolve", "reopen", "cancel"])
    code = s.CharField(max_length=80, required=False, allow_blank=True)


class Reply(Version):
    body = s.CharField(max_length=8000)
    internal = s.BooleanField(default=False)


class Approval(Version):
    decision = s.ChoiceField(choices=["approved", "rejected"])


class Priority(Pair, Version):
    pass


class Rating(Version):
    score = s.IntegerField(min_value=1, max_value=5)


def expect(condition):
    if not condition:
        raise Conflict()


def assign(t, user, now, technician):
    require(user.support)
    expect(t.state in [State.LOGGED, State.ASSIGNED, State.WORK, State.WAIT])
    agent = Person.objects.filter(
        pk=technician, role=Role.TECH, active=True, team=t.team
    ).first()
    require(agent is not None)
    t.assignee = agent
    if t.state == State.LOGGED:
        t.state = State.ASSIGNED
    audit(t, user, "assigned", now, technician=agent.name)


def approval(t, user, now, decision):
    require(
        user.role == Role.APPROVER
        and user.pk == t.approver_id
        and user.pk != t.requester_id
    )
    expect(t.state == State.PENDING)
    t.decision = decision
    t.state = State.LOGGED if decision == "approved" else State.REJECTED
    if t.state == State.REJECTED:
        t.closed = now
    audit(t, user, "approval", now, decision=decision)
    team = Person.objects.filter(team=t.team, role__in=[Role.TECH, Role.LEAD])
    clocks.notify(t, [t.requester, *team], "Change " + decision, now)


def transition(t, user, now, action, code=""):
    if action == "reopen":
        require(user.role == Role.REQUESTER)
        expect(t.state == State.RESOLVED and now < t.cutoff)
        clocks.reopen(t, now)
    else:
        require(user.support)
        if action == "start":
            expect(
                t.state == State.ASSIGNED
                and t.assignee_id
                and (not t.approver_id or t.decision == "approved")
            )
            t.state = State.WORK
        elif action == "wait":
            expect(
                t.state == State.WORK and (not t.team.security or t.requester.cleared)
            )
            clocks.pause(t, now)
            t.state = State.WAIT
        elif action == "cancel":
            expect(t.state == State.ASSIGNED)
            t.state = State.CANCELLED
            t.closed = now
        elif action == "resolve":
            expect(t.state == State.WORK)
            if not code:
                raise s.ValidationError({"code": "Resolution code required."})
            t.state = State.RESOLVED
            t.code = code
            t.cutoff = now + timedelta(hours=120)
            t.targets.filter(kind="resolution", cycle=t.cycle).update(completed=now)
            # Resolution publishes the human support resolution code to the requester.
            comment(t, user, now, "Resolution · " + code)
    audit(t, user, action, now, code=code if action == "resolve" else "", cycle=t.cycle)


def comment(t, user, now, body, internal=False):
    require(user.support or (user.role == Role.REQUESTER and not internal))
    expect(not t.closed)
    Comment.objects.create(
        ticket=t, author=user, created=now, internal=internal, body=body
    )
    if user.support and not internal:
        t.targets.filter(kind="response", completed=None).update(
            completed=now, paused=None
        )
    if user.role == Role.REQUESTER and t.state == State.WAIT:
        clocks.resume(t, now)
        t.state = State.WORK
        audit(t, user, "resumed", now)


def priority(t, user, now, rule):
    require(user.role == Role.LEAD)
    expect(t.state in [State.LOGGED, State.ASSIGNED, State.WORK, State.PENDING])
    clocks.reprioritize(t, rule, user, now)


def survey(t, user, now, score):
    require(user.role == Role.REQUESTER)
    expect(
        t.state == State.CLOSED
        and t.message_set.filter(reason="Satisfaction survey", recipient=user).exists()
        and not hasattr(t, "survey")
    )
    Survey.objects.create(ticket=t, score=score)


ACTIONS = {
    "assign": (Assignment, assign),
    "approval": (Approval, approval),
    "transitions": (Transition, transition),
    "priority": (Priority, priority),
    "comments": (Reply, comment),
    "survey": (Rating, survey),
}


@transaction.atomic
def mutate(user, pk, operation, data, now=None):
    serializer, handler = ACTIONS[operation]
    form = serializer(data=data)
    form.is_valid(raise_exception=True)
    t = get_object_or_404(visible(user).select_for_update(of=("self",)), pk=pk)
    now = now or timezone.now()
    fields = form.validated_data
    expect(fields.pop("version") == t.version)
    clocks.evaluate(t, now)
    t.version += 1
    handler(t, user, now, **fields)
    t.save()
    return t
