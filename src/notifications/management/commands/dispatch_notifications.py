"""
The notification worker (ADR-003).

A thin command-line wrapper. The dispatch logic lives in
notifications.dispatcher so it can be tested without invoking Django's
management machinery.

Run with:  python manage.py dispatch_notifications
"""

import time

from django.conf import settings
from django.core.management.base import BaseCommand

from notifications.dispatcher import NotificationDispatcher


class Command(BaseCommand):
    help = "Poll the notification outbox and dispatch pending messages."

    def add_arguments(self, parser):
        parser.add_argument(
            "--once",
            action="store_true",
            help="Process one batch and exit, instead of looping.",
        )

    def handle(self, *args, **options):
        dispatcher = NotificationDispatcher()

        if options["once"]:
            self.stdout.write(f"Dispatched {dispatcher.run_batch()} message(s).")
            return

        self.stdout.write("Notification worker started.")
        while True:
            self.run_one_batch(dispatcher)
            time.sleep(settings.NOTIFICATION_POLL_SECONDS)

    def run_one_batch(self, dispatcher):
        """
        A failing batch must never stop the worker: if this process dies,
        no patient is notified while the queue still looks healthy.
        """
        try:
            dispatcher.run_batch()
        except Exception as exc:  # noqa: BLE001 - deliberate: the worker must survive
            self.stderr.write(f"Worker error, continuing: {exc}")
