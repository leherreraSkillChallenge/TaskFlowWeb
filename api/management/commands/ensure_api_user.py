import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Create the configured API user if it does not already exist."

    def handle(self, *args, **options):
        username = os.environ.get("DJANGO_API_USERNAME", "").strip()
        password = os.environ.get("DJANGO_API_PASSWORD", "")

        if not username and not password:
            self.stdout.write("API user credentials are not configured; skipping.")
            return

        if not username or not password:
            raise CommandError(
                "Both DJANGO_API_USERNAME and DJANGO_API_PASSWORD must be set."
            )

        user_model = get_user_model()
        username_field = user_model.USERNAME_FIELD
        user_lookup = {username_field: username}
        manager = user_model._default_manager

        if manager.filter(**user_lookup).exists():
            self.stdout.write(
                f"API user '{username}' already exists; leaving it unchanged."
            )
            return

        manager.create_user(**user_lookup, password=password)
        self.stdout.write(f"Created API user '{username}'.")
