from django.db import models


class LoginThrottleState(models.Model):
    """Persistent multi-worker login brute-force and credential-spraying state."""

    SCOPE_ACCT_IP = "acct_ip"
    SCOPE_IP = "ip"
    SCOPE_ACCT = "acct"

    SCOPE_CHOICES = [
        (SCOPE_ACCT_IP, "Account + IP"),
        (SCOPE_IP, "IP address"),
        (SCOPE_ACCT, "Account"),
    ]

    scope = models.CharField(max_length=16, choices=SCOPE_CHOICES)
    key_hash = models.CharField(max_length=64)
    failures = models.PositiveIntegerField(default=0)
    window_started_at = models.DateTimeField()
    locked_until = models.DateTimeField(null=True, blank=True, db_index=True)
    last_attempt_at = models.DateTimeField(db_index=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["scope", "key_hash"],
                name="uniq_login_throttle_scope_key",
            ),
        ]
        indexes = [
            models.Index(fields=["scope", "key_hash"], name="idx_login_throttle_lookup"),
        ]

    def __str__(self) -> str:
        return f"{self.scope}:{self.key_hash[:12]} failures={self.failures}"
