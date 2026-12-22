import re
from email import policy
from email.parser import BytesParser

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import APIException

from .intake import create
from .models import Category, Mail, Person
from .policy import Role, visible
from .workflow import mutate

ID = re.compile(r"<[^<>\s@]+@[^<>\s@]+>")


@transaction.atomic
def receive(raw, envelope, category="Other"):
    """The trusted test mailbox supplies the authenticated envelope separately."""
    if len(raw) > 128 * 1024:
        raise ValueError("Message too large")
    message = BytesParser(policy=policy.default).parsebytes(raw)
    identifier = str(message.get("Message-ID", ""))
    if (
        len(identifier) > 255
        or not ID.fullmatch(identifier)
        or len(message.get_all("Message-ID", [])) != 1
    ):
        raise ValueError("One valid Message-ID required")
    record, new = Mail.objects.get_or_create(
        identifier=identifier, defaults={"result": "held"}
    )
    if not new:
        return "replay"
    actor = Person.objects.filter(
        email=envelope.lower(), role=Role.REQUESTER, active=True
    ).first()
    sender = message.get("From")
    if (
        not actor
        or not sender
        or len(message.get_all("From")) != 1
        or len(sender.addresses) != 1
        or sender.addresses[0].addr_spec.lower() != actor.email
    ):
        return "held"
    if message.get_content_type() != "text/plain" or message.defects:
        return "held"
    try:
        body = message.get_content()
        subject = str(message.get("Subject", ""))
        ref = str(message.get("In-Reply-To", ""))
        if ref or "References" in message or subject.lower().startswith("re:"):
            if not ID.fullmatch(ref) or len(message.get_all("In-Reply-To", [])) != 1:
                return "held"
            parent = Mail.objects.filter(
                identifier=ref, ticket__in=visible(actor)
            ).first()
            if not parent:
                return "held"
            t = visible(actor).select_for_update(of=("self",)).get(pk=parent.ticket_id)
            mutate(
                actor,
                t.pk,
                "comments",
                {"version": t.version, "body": body},
                timezone.now(),
            )
            record.result = "reply"
        else:
            route = Category.objects.get(name=category)
            t = create(
                actor,
                {
                    "title": subject,
                    "description": body,
                    "category": route.pk,
                    "impact": "Medium",
                    "urgency": "Medium",
                },
            )
            record.result = "created"
    except (APIException, LookupError, ValueError, Category.DoesNotExist):
        return "held"
    record.ticket = t
    record.save()
    return record.result
