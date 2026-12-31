"""Management command to inspect or clear login brute-force lockouts."""
from django.core.management.base import BaseCommand
from django.utils import timezone

from map_app.login_security import _hash_key, normalize_username
from map_app.models import LoginThrottleState


class Command(BaseCommand):
    help = "Inspect or clear login brute-force lockout records."

    def add_arguments(self, parser):
        parser.add_argument("--all", action="store_true", help="Clear all login throttle records.")
        parser.add_argument("--username", type=str, help="Clear account lockout for a username.")
        parser.add_argument("--ip", type=str, help="Clear IP lockout for an IP address.")
        parser.add_argument("--status", action="store_true", help="Show count of active lockouts.")

    def handle(self, *args, **options):
        now = timezone.now()
        if options["status"] or not any((options["all"], options["username"], options["ip"])):
            total = LoginThrottleState.objects.count()
            active = LoginThrottleState.objects.filter(locked_until__gt=now).count()
            self.stdout.write(f"LoginThrottleState total={total} active_lockouts={active}")
            return

        deleted = 0
        if options["all"]:
            deleted, _ = LoginThrottleState.objects.all().delete()
        else:
            if options["username"]:
                norm = normalize_username(options["username"])
                n, _ = LoginThrottleState.objects.filter(
                    scope=LoginThrottleState.SCOPE_ACCT,
                    key_hash=_hash_key(LoginThrottleState.SCOPE_ACCT, norm),
                ).delete()
                deleted += n
                if options["ip"]:
                    n2, _ = LoginThrottleState.objects.filter(
                        scope=LoginThrottleState.SCOPE_ACCT_IP,
                        key_hash=_hash_key(LoginThrottleState.SCOPE_ACCT_IP, f"{norm}|{options['ip'].strip()}"),
                    ).delete()
                    deleted += n2
            if options["ip"]:
                n3, _ = LoginThrottleState.objects.filter(
                    scope=LoginThrottleState.SCOPE_IP,
                    key_hash=_hash_key(LoginThrottleState.SCOPE_IP, options["ip"].strip()),
                ).delete()
                deleted += n3

        self.stdout.write(self.style.SUCCESS(f"Cleared {deleted} login throttle record(s)."))
