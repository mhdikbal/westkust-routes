"""Idempotent Django management command to provision a penyakit_only user."""

import os
import secrets

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand, CommandError

from map_app.middleware import PENYAKIT_ONLY_GROUP


class Command(BaseCommand):
    help = "Create or update a user restricted exclusively to the /atlas/riset/penyakit/ menu."

    def add_arguments(self, parser):
        parser.add_argument("--username", default="wahyusy", help="Target username (default: wahyusy)")
        parser.add_argument(
            "--password",
            default="",
            help="Password (or set PENYAKIT_USER_PASSWORD env var).",
        )
        parser.add_argument(
            "--generate-password",
            action="store_true",
            help="Generate a strong random password and print it once.",
        )

    def handle(self, *args, **options):
        username = (options["username"] or "").strip()
        if not username:
            raise CommandError("Username tidak boleh kosong.")

        password = options["password"] or os.getenv("PENYAKIT_USER_PASSWORD", "")
        generated = False
        if not password and options["generate_password"]:
            password = secrets.token_urlsafe(18)
            generated = True

        group, _ = Group.objects.get_or_create(name=PENYAKIT_ONLY_GROUP)
        User = get_user_model()
        user, created = User.objects.get_or_create(
            username=username,
            defaults={
                "is_active": True,
                "is_staff": False,
                "is_superuser": False,
            },
        )
        if not created:
            user.is_active = True
            user.is_staff = False
            user.is_superuser = False

        if password:
            user.set_password(password)
        elif created:
            raise CommandError(
                "User baru membutuhkan --password, env PENYAKIT_USER_PASSWORD, atau --generate-password."
            )

        user.save()
        user.groups.set([group])

        state = "dibuat" if created else "diperbarui"
        self.stdout.write(
            self.style.SUCCESS(
                f"User '{username}' {state} dalam grup '{PENYAKIT_ONLY_GROUP}' (non-staff, non-superuser)."
            )
        )
        if generated:
            self.stdout.write(self.style.WARNING(f"GENERATED_PASSWORD={password}"))
