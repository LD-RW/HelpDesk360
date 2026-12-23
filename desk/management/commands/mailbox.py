import sys

from django.core.management.base import BaseCommand, CommandError

from desk.mailbox import receive
from desk.models import Mail


class Command(BaseCommand):
    help = "Import a plain text .eml on stdin from a trusted test mailbox or list held IDs."

    def add_arguments(self, parser):
        group = parser.add_mutually_exclusive_group(required=True)
        group.add_argument("--sender")
        group.add_argument("--held", action="store_true")
        parser.add_argument("--category", default="Other")

    def handle(self, sender, held, category, **options):
        if held:
            for identifier in Mail.objects.filter(result="held").values_list(
                "identifier", flat=True
            ):
                self.stdout.write(ascii(identifier))
            return
        try:
            return receive(sys.stdin.buffer.read(131073), sender, category)
        except ValueError as exc:
            raise CommandError(str(exc)) from exc
