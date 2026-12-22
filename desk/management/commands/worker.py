import logging
import signal
from threading import Event

from django.core.management.base import BaseCommand, CommandError
from django.db import close_old_connections
from django.utils import timezone

from desk.jobs import inspect_queue, purge, tick


class Command(BaseCommand):
    help = "Process deadlines, dispatch test notifications and enforce retention."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true")
        parser.add_argument("--check", action="store_true")

    def handle(self, once, check, **options):
        if check:
            status = inspect_queue(timezone.now())
            self.stdout.write(str(status))
            if not status["healthy"]:
                raise CommandError("Worker stale or queue overdue")
            return
        stop = Event()
        for sig in [signal.SIGTERM, signal.SIGINT]:
            signal.signal(sig, lambda *_: stop.set())
        last = None
        while not stop.is_set():
            try:
                close_old_connections()
                tick()
                now = timezone.now()
                if last != now.date():
                    purge(now)
                    last = now.date()
            except Exception as exc:
                if once:
                    raise
                logging.getLogger("django").error(
                    '{"event":"worker_failure","type":"%s"}', type(exc).__name__
                )
            if once:
                return
            stop.wait(10)
