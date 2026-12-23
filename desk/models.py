import uuid

from django.db import models as m
from django.utils import timezone


class Team(m.Model):
    name = m.CharField(max_length=60, unique=True)
    security = m.BooleanField(default=False)


class Person(m.Model):
    class Role(m.TextChoices):
        REQUESTER = "requester"
        TECH = "technician"
        LEAD = "lead"
        MANAGER = "manager"
        APPROVER = "approver"

    subject = m.CharField(max_length=255, unique=True, null=True)
    email = m.EmailField(unique=True)
    name = m.CharField(max_length=100)
    role = m.CharField(max_length=16, choices=Role)
    team = m.ForeignKey(Team, on_delete=m.PROTECT, null=True)
    active = m.BooleanField(default=True)

    @property
    def is_authenticated(self):
        return self.active

    @property
    def cleared(self):
        return bool(self.team and self.team.security)

    @property
    def support(self):
        return self.role in (self.Role.TECH, self.Role.LEAD)


class Category(m.Model):
    name = m.CharField(max_length=80, unique=True)
    team = m.ForeignKey(Team, on_delete=m.PROTECT)
    version = m.PositiveIntegerField(default=1)


class Rule(m.Model):
    version = m.PositiveIntegerField()
    impact = m.CharField(max_length=6)
    urgency = m.CharField(max_length=6)
    priority = m.CharField(max_length=2)
    response = m.PositiveIntegerField()
    resolution = m.PositiveIntegerField()

    class Meta:
        unique_together = [("version", "impact", "urgency")]


class Ticket(m.Model):
    class State(m.TextChoices):
        LOGGED = "Logged"
        PENDING = "Pending approval"
        REJECTED = "Rejected"
        ASSIGNED = "Assigned"
        WORK = "In progress"
        WAIT = "Waiting"
        RESOLVED = "Resolved"
        CLOSED = "Closed"
        CANCELLED = "Cancelled"

    requester = m.ForeignKey(Person, on_delete=m.PROTECT, related_name="requests")
    assignee = m.ForeignKey(Person, on_delete=m.PROTECT, null=True, related_name="jobs")
    approver = m.ForeignKey(
        Person, on_delete=m.PROTECT, null=True, related_name="approvals"
    )
    decision = m.CharField(max_length=10, blank=True)
    category = m.ForeignKey(Category, on_delete=m.PROTECT)
    route_version = m.PositiveIntegerField()
    team = m.ForeignKey(Team, on_delete=m.PROTECT)
    title = m.CharField(max_length=140)
    description = m.TextField()
    rule = m.ForeignKey(Rule, on_delete=m.PROTECT)
    state = m.CharField(max_length=20, choices=State, default=State.LOGGED)
    version = m.PositiveIntegerField(default=1)
    cycle = m.PositiveIntegerField(default=1)
    created = m.DateTimeField(default=timezone.now)
    cutoff = m.DateTimeField(null=True, db_index=True)
    closed = m.DateTimeField(null=True, db_index=True)
    code = m.CharField(max_length=80, blank=True)

    class Meta:
        indexes = [
            m.Index(fields=["team", "state"]),
            m.Index(fields=["category", "created"]),
        ]


class Target(m.Model):
    ticket = m.ForeignKey(Ticket, on_delete=m.CASCADE, related_name="targets")
    cycle = m.PositiveIntegerField()
    kind = m.CharField(max_length=10)
    start = m.DateTimeField()
    due = m.DateTimeField()
    paused = m.DateTimeField(null=True)
    delay = m.DurationField()
    completed = m.DateTimeField(null=True)
    breached = m.DateTimeField(null=True)

    class Meta:
        unique_together = [("ticket", "cycle", "kind")]
        indexes = [
            m.Index(
                fields=["due"],
                condition=m.Q(completed=None, breached=None, paused=None),
                name="outstanding_due",
            )
        ]


class Attachment(m.Model):
    ticket = m.ForeignKey(Ticket, on_delete=m.CASCADE, related_name="files")
    name = m.CharField(max_length=150)
    mime = m.CharField(max_length=60)
    data = m.BinaryField()


class Comment(m.Model):
    ticket = m.ForeignKey(Ticket, on_delete=m.CASCADE, related_name="comments")
    author = m.ForeignKey(Person, on_delete=m.PROTECT)
    internal = m.BooleanField(default=False)
    body = m.TextField()
    created = m.DateTimeField()


class Event(m.Model):
    ticket = m.ForeignKey(Ticket, on_delete=m.CASCADE, related_name="events")
    actor = m.ForeignKey(Person, on_delete=m.PROTECT, null=True)
    action = m.CharField(max_length=40)
    at = m.DateTimeField()
    details = m.JSONField(default=dict)


class Message(m.Model):
    id = m.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    ticket = m.ForeignKey(Ticket, on_delete=m.CASCADE)
    recipient = m.ForeignKey(Person, on_delete=m.PROTECT)
    reason = m.CharField(max_length=80)
    queued = m.DateTimeField()
    sent = m.DateTimeField(null=True, db_index=True)

    class Meta:
        unique_together = [("ticket", "recipient", "reason")]


class Mail(m.Model):
    identifier = m.CharField(max_length=255, unique=True)
    ticket = m.ForeignKey(Ticket, on_delete=m.CASCADE, null=True)
    result = m.CharField(max_length=60)
    received = m.DateTimeField(default=timezone.now)


class Article(m.Model):
    author = m.ForeignKey(Person, on_delete=m.PROTECT)
    title = m.CharField(max_length=140)
    body = m.TextField()


class Survey(m.Model):
    ticket = m.OneToOneField(Ticket, on_delete=m.CASCADE, related_name="survey")
    score = m.PositiveSmallIntegerField()

    class Meta:
        constraints = [
            m.CheckConstraint(condition=m.Q(score__range=(1, 5)), name="rating_range")
        ]


class Heartbeat(m.Model):
    at = m.DateTimeField()
