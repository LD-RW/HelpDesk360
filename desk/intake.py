from datetime import timedelta
from io import BytesIO

from django.db import transaction
from django.utils import timezone
from PIL import Image
from rest_framework import serializers as s

from .models import Attachment, Category, Event, Person, Rule, Target, Ticket
from .policy import LEVELS, VERSION, Role, State, require


class Pair(s.Serializer):
    impact = s.ChoiceField(choices=LEVELS)
    urgency = s.ChoiceField(choices=LEVELS)

    def validate(self, data):
        try:
            data["rule"] = Rule.objects.get(
                version=VERSION, impact=data.pop("impact"), urgency=data.pop("urgency")
            )
        except Rule.DoesNotExist as exc:
            raise s.ValidationError("No active priority rule.") from exc
        return data


class Intake(Pair):
    category = s.PrimaryKeyRelatedField(
        queryset=Category.objects.select_related("team")
    )
    title = s.CharField(max_length=140)
    description = s.CharField(max_length=8000)
    change = s.BooleanField(default=False)
    attachments = s.ListField(
        child=s.FileField(max_length=150), max_length=4, required=False
    )

    def validate_attachments(self, files):
        if sum(f.size for f in files) > 10 * 1024**2:
            raise s.ValidationError("Maximum total upload is 10 MiB.")
        return [validate_file(f) for f in files]


def validate_file(upload):
    mime = upload.content_type
    data = upload.read()
    try:
        if mime == "text/plain" and upload.name.lower().endswith(".txt"):
            if "\x00" in data.decode("utf8"):
                raise ValueError
        else:
            with Image.open(BytesIO(data), formats=("PNG", "JPEG")) as image:
                ext = {"PNG": (".png",), "JPEG": (".jpg", ".jpeg")}[image.format]
                if (
                    mime != Image.MIME[image.format]
                    or not upload.name.lower().endswith(ext)
                    or image.width * image.height > 16000000
                ):
                    raise ValueError
                image.verify()
    except (ValueError, OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise s.ValidationError(
            "Use UTF-8 text, JPEG or PNG up to 16 megapixels."
        ) from exc
    return {"mime": mime, "name": upload.name, "data": data}


def audit(ticket, actor, action, now, **details):
    Event.objects.create(
        ticket=ticket,
        actor=actor,
        action=action,
        at=now,
        details={"version": ticket.version, "policy": ticket.rule.version, **details},
    )


def start_target(ticket, kind, now):
    return Target.objects.create(
        ticket=ticket,
        kind=kind,
        cycle=ticket.cycle,
        start=now,
        due=now + timedelta(minutes=getattr(ticket.rule, kind)),
        delay=timedelta(),
    )


@transaction.atomic
def create(user, data, now=None):
    require(user.role == Role.REQUESTER)
    form = Intake(data=data)
    form.is_valid(raise_exception=True)
    fields = form.validated_data
    category = fields["category"]
    files = fields.pop("attachments", [])
    if fields.pop("change"):
        approver = (
            Person.objects.filter(
                role=Role.APPROVER,
                active=True,
                team=category.team if category.team.security else None,
            )
            .order_by("pk")
            .first()
        )
        if not approver:
            raise s.ValidationError("No designated approver available.")
        fields.update(approver=approver, state=State.PENDING)
    now = now or timezone.now()
    ticket = Ticket.objects.create(
        **fields,
        created=now,
        requester=user,
        team=category.team,
        route_version=category.version,
    )
    for file in files:
        Attachment.objects.create(ticket=ticket, **file)
    for kind in ("response", "resolution"):
        start_target(ticket, kind, now)
    audit(
        ticket,
        user,
        "created",
        now,
        route=category.version,
        priority=ticket.rule.priority,
    )
    return ticket
