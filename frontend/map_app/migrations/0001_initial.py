from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="LoginThrottleState",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                (
                    "scope",
                    models.CharField(
                        choices=[
                            ("acct_ip", "Account + IP"),
                            ("ip", "IP address"),
                            ("acct", "Account"),
                        ],
                        max_length=16,
                    ),
                ),
                ("key_hash", models.CharField(max_length=64)),
                ("failures", models.PositiveIntegerField(default=0)),
                ("window_started_at", models.DateTimeField()),
                ("locked_until", models.DateTimeField(blank=True, db_index=True, null=True)),
                ("last_attempt_at", models.DateTimeField(db_index=True)),
            ],
            options={
                "indexes": [
                    models.Index(fields=["scope", "key_hash"], name="idx_login_throttle_lookup"),
                ],
                "constraints": [
                    models.UniqueConstraint(
                        fields=("scope", "key_hash"),
                        name="uniq_login_throttle_scope_key",
                    ),
                ],
            },
        ),
    ]
