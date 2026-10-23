"""Scrubs people out of a database that arrived from somewhere else.

`python manage.py sanitize`, called from .vallic/commands/sanitization.yml,
which the platform runs after a copy or a restore into staging or
development — never on production.

https://docs.vallic.com/backup-storage#sanitising-what-arrives
"""

import os

from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import F, Value
from django.db.models.functions import Concat


class Command(BaseCommand):
    help = "Scrubs the tables that hold people."

    def handle(self, *args, **options):
        if os.environ.get("VALLIC_ENVIRONMENT_TYPE") == "production":
            raise CommandError("Refusing to sanitise production.")

        # Your own models that hold people belong here too. An exception exits
        # non-zero, which stops the rest and fails the task.
        with transaction.atomic():
            # Every account gets an address nobody receives mail at.
            get_user_model().objects.update(email=Concat(Value("user"), F("pk"), Value("@example.test")))
            # Nobody stays signed in to the copy with production's sessions.
            Session.objects.all().delete()

        self.stdout.write("Sanitised.")
