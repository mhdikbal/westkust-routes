"""Defense-in-depth login security: brute-force lockout, spraying guard, honeypot, and audit logging.

Architecture notes:
- State is persisted in SQLite (`LoginThrottleState`) so limits remain consistent
  across multiple Gunicorn workers and container restarts without extra dependencies.
- Tracks three scopes simultaneously:
    1. `acct_ip`: targeted password guessing against one account from one IP
       (5 fails -> 15 min, 8 -> 60 min, 12+ -> 24 h)
    2. `ip`: credential spraying across many usernames from one IP
       (10 fails -> 30 min, 20+ -> 2 h)
    3. `acct`: distributed botnet attempts across many IPs against one account
       (12 fails -> 30 min, 24+ -> 2 h)
- Protects against username enumeration via uniform error copy and a minimum
  response-time floor + cryptographic jitter on failed attempts.
- Protects against automated form-filling bots via an off-screen honeypot field
  and an HMAC-signed form render timestamp (`_lt`).
"""
from __future__ import annotations

import hashlib
import ipaddress
import logging
import math
import secrets
import time
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import views as auth_views
from django.core.signing import BadSignature, SignatureExpired, TimestampSigner
from django.db import transaction
from django.http import HttpResponse
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache

from .models import LoginThrottleState

security_logger = logging.getLogger("map_app.security")

HONEYPOT_FIELD = "website_url"
FORM_TOKEN_FIELD = "_lt"
FORM_TOKEN_SALT = "map_app.login_form_ts.v1"

MAX_USERNAME_LEN = 150
MAX_PASSWORD_LEN = 256

TRUSTED_PROXY_NETWORKS = (
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
)

# Progressive lockout rules per scope: (window_minutes, [(threshold, lockout_seconds), ...])
LOCKOUT_RULES = {
    LoginThrottleState.SCOPE_ACCT_IP: (
        15,
        (
            (12, 24 * 60 * 60),
            (8, 60 * 60),
            (5, 15 * 60),
        ),
    ),
    LoginThrottleState.SCOPE_IP: (
        30,
        (
            (20, 2 * 60 * 60),
            (10, 30 * 60),
        ),
    ),
    LoginThrottleState.SCOPE_ACCT: (
        30,
        (
            (24, 2 * 60 * 60),
            (12, 30 * 60),
        ),
    ),
}


def _parse_ip(raw: str) -> str | None:
    candidate = (raw or "").strip()
    if not candidate:
        return None
    try:
        return str(ipaddress.ip_address(candidate))
    except ValueError:
        return None


def _is_trusted_proxy(ip_str: str) -> bool:
    try:
        addr = ipaddress.ip_address(ip_str)
    except ValueError:
        return False
    return any(addr in net for net in TRUSTED_PROXY_NETWORKS)


def extract_client_ip(request) -> str:
    """Resolve client IP safely without trusting spoofed headers from untrusted peers."""
    remote = _parse_ip(request.META.get("REMOTE_ADDR", "")) or "0.0.0.0"
    if not _is_trusted_proxy(remote):
        return remote

    # Behind Cloudflare + local host nginx -> Docker nginx: prefer CF-Connecting-IP when valid.
    cf_ip = _parse_ip(request.META.get("HTTP_CF_CONNECTING_IP", ""))
    if cf_ip and not _is_trusted_proxy(cf_ip):
        return cf_ip

    # Otherwise walk X-Forwarded-For right-to-left skipping trusted proxy hops.
    xff = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if xff:
        parts = [_parse_ip(p) for p in xff.split(",")]
        valid = [p for p in parts if p]
        for candidate in reversed(valid):
            if not _is_trusted_proxy(candidate):
                return candidate
        if valid:
            return valid[0]

    x_real = _parse_ip(request.META.get("HTTP_X_REAL_IP", ""))
    if x_real and not _is_trusted_proxy(x_real):
        return x_real
    return remote


def normalize_username(raw: str) -> str:
    return (raw or "").strip().lower()[:MAX_USERNAME_LEN]


def _hash_key(scope: str, raw_key: str) -> str:
    secret_salt = getattr(settings, "SECRET_KEY", "")[:16]
    digest = hashlib.sha256(f"{secret_salt}|{scope}|{raw_key}".encode("utf-8")).hexdigest()
    return digest


def _scope_keys(username: str, client_ip: str) -> list[tuple[str, str]]:
    keys = [(LoginThrottleState.SCOPE_IP, _hash_key(LoginThrottleState.SCOPE_IP, client_ip))]
    norm_u = normalize_username(username)
    if norm_u:
        keys.append(
            (LoginThrottleState.SCOPE_ACCT_IP, _hash_key(LoginThrottleState.SCOPE_ACCT_IP, f"{norm_u}|{client_ip}"))
        )
        keys.append(
            (LoginThrottleState.SCOPE_ACCT, _hash_key(LoginThrottleState.SCOPE_ACCT, norm_u))
        )
    return keys


def _lockout_duration_for(scope: str, failures: int) -> int:
    _, tiers = LOCKOUT_RULES[scope]
    for threshold, duration_sec in tiers:
        if failures >= threshold:
            return duration_sec
    return 0


def check_login_lockout(username: str, client_ip: str, now=None) -> tuple[bool, int, str]:
    """Return (is_locked, retry_after_seconds, scope) for this (username, client_ip)."""
    now = now or timezone.now()
    max_retry = 0
    locked_scope = ""
    for scope, key_hash in _scope_keys(username, client_ip):
        row = LoginThrottleState.objects.filter(scope=scope, key_hash=key_hash).first()
        if row and row.locked_until and row.locked_until > now:
            remaining = max(1, int(math.ceil((row.locked_until - now).total_seconds())))
            if remaining > max_retry:
                max_retry = remaining
                locked_scope = scope
    return (max_retry > 0, max_retry, locked_scope)


def record_login_failure(username: str, client_ip: str, now=None, weight: int = 1) -> tuple[bool, int, str, int]:
    """Increment failure counters across scopes; return (locked_now, retry_after, scope, max_failures)."""
    now = now or timezone.now()
    locked_retry = 0
    locked_scope = ""
    max_fails = 0

    with transaction.atomic():
        for scope, key_hash in _scope_keys(username, client_ip):
            window_min, _ = LOCKOUT_RULES[scope]
            window_delta = timedelta(minutes=window_min)
            row, created = LoginThrottleState.objects.select_for_update().get_or_create(
                scope=scope,
                key_hash=key_hash,
                defaults={
                    "failures": weight,
                    "window_started_at": now,
                    "locked_until": None,
                    "last_attempt_at": now,
                },
            )
            if not created:
                # Reset rolling window only if previous lock has expired and window elapsed.
                lock_expired = row.locked_until is None or row.locked_until <= now
                if lock_expired and (now - row.window_started_at) > window_delta:
                    row.failures = weight
                    row.window_started_at = now
                    row.locked_until = None
                else:
                    row.failures += weight
                row.last_attempt_at = now

            duration = _lockout_duration_for(scope, row.failures)
            if duration > 0:
                new_until = now + timedelta(seconds=duration)
                if row.locked_until is None or new_until > row.locked_until:
                    row.locked_until = new_until
                rem = max(1, int(math.ceil((row.locked_until - now).total_seconds())))
                if rem > locked_retry:
                    locked_retry = rem
                    locked_scope = scope
            row.save(update_fields=["failures", "window_started_at", "locked_until", "last_attempt_at"])
            if row.failures > max_fails:
                max_fails = row.failures

    # Opportunistic cleanup of stale records older than 7 days (~2% of failed requests).
    if secrets.randbelow(50) == 0:
        cutoff = now - timedelta(days=7)
        LoginThrottleState.objects.filter(last_attempt_at__lt=cutoff).delete()

    return (locked_retry > 0, locked_retry, locked_scope, max_fails)


def clear_login_failures(username: str, client_ip: str) -> None:
    """Clear acct_ip (and acct) failure state after legitimate authentication."""
    norm_u = normalize_username(username)
    if norm_u:
        LoginThrottleState.objects.filter(
            scope=LoginThrottleState.SCOPE_ACCT_IP,
            key_hash=_hash_key(LoginThrottleState.SCOPE_ACCT_IP, f"{norm_u}|{client_ip}"),
        ).delete()
        LoginThrottleState.objects.filter(
            scope=LoginThrottleState.SCOPE_ACCT,
            key_hash=_hash_key(LoginThrottleState.SCOPE_ACCT, norm_u),
        ).delete()


def issue_form_token() -> str:
    signer = TimestampSigner(salt=FORM_TOKEN_SALT)
    issued_ms = int(time.time() * 1000)
    return signer.sign(f"{secrets.token_hex(6)}|{issued_ms}")


def verify_form_token(token: str) -> tuple[bool, str]:
    """Verify HMAC-signed render timestamp. Returns (ok, reason).

    - Missing token is allowed only when LOGIN_REQUIRE_FORM_TOKEN is False (default False
      so legacy API/unit-test POSTs stay compatible, while real browsers always submit it).
    - Tampered or expired (> 4h) tokens are ALWAYS rejected.
    - Sub-human submit speeds (< LOGIN_MIN_FORM_FILL_SECONDS) are rejected.
    """
    token = (token or "").strip()
    if not token:
        if getattr(settings, "LOGIN_REQUIRE_FORM_TOKEN", False):
            return (False, "missing_token")
        return (True, "ok")

    signer = TimestampSigner(salt=FORM_TOKEN_SALT)
    max_age = int(getattr(settings, "LOGIN_FORM_TOKEN_MAX_AGE_SECONDS", 4 * 60 * 60))
    try:
        raw_unsigned = signer.unsign(token, max_age=max_age)
        _, issued_ms_str = raw_unsigned.split("|", 1)
        issued_ts = int(issued_ms_str) / 1000.0
    except SignatureExpired:
        return (False, "expired_token")
    except (BadSignature, ValueError):
        return (False, "tampered_token")

    min_fill = float(getattr(settings, "LOGIN_MIN_FORM_FILL_SECONDS", 0.5))
    elapsed = time.time() - issued_ts
    if min_fill > 0 and elapsed < min_fill:
        return (False, "too_fast")
    return (True, "ok")


def _enforce_min_fail_delay(t_start: float) -> None:
    min_ms = int(getattr(settings, "LOGIN_MIN_FAIL_DELAY_MS", 350))
    if min_ms <= 0:
        return
    jitter_ms = secrets.randbelow(120)
    target_sec = (min_ms + jitter_ms) / 1000.0
    elapsed = time.monotonic() - t_start
    if elapsed < target_sec:
        time.sleep(target_sec - elapsed)


def _format_wait_id(seconds: int) -> str:
    if seconds >= 3600:
        hours = math.ceil(seconds / 3600)
        return f"{hours} jam"
    if seconds >= 60:
        mins = math.ceil(seconds / 60)
        return f"{mins} menit"
    return f"{seconds} detik"


@method_decorator(never_cache, name="dispatch")
class SecureLoginView(auth_views.LoginView):
    """Hardened LoginView with persistent brute-force lockout, honeypot, and audit logs."""

    template_name = "map_app/login.html"

    def dispatch(self, request, *args, **kwargs):
        response = super().dispatch(request, *args, **kwargs)
        response["X-Robots-Tag"] = "noindex, nofollow"
        response["Pragma"] = "no-cache"
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.setdefault("login_form_token", issue_form_token())
        ctx.setdefault("lockout_seconds", 0)
        ctx.setdefault("lockout_wait_label", "")
        ctx.setdefault("security_error", "")
        return ctx

    def _render_locked(self, request, retry_after: int, scope: str, client_ip: str, username: str) -> HttpResponse:
        security_logger.warning(
            "LOGIN_LOCKED scope=%s ip=%s user=%s retry_after=%s ua=%s",
            scope,
            client_ip,
            normalize_username(username)[:32] or "-",
            retry_after,
            (request.META.get("HTTP_USER_AGENT", "") or "")[:80],
        )
        form = self.get_form(self.get_form_class())
        ctx = self.get_context_data(
            form=form,
            lockout_seconds=retry_after,
            lockout_wait_label=_format_wait_id(retry_after),
            security_error=(
                f"Terlalu banyak percobaan masuk gagal. Akses masuk ditangguhkan sementara selama "
                f"{_format_wait_id(retry_after)} untuk melindungi akun peneliti."
            ),
        )
        resp = self.render_to_response(ctx, status=429)
        resp["Retry-After"] = str(retry_after)
        return resp

    def post(self, request, *args, **kwargs):
        t_start = time.monotonic()
        client_ip = extract_client_ip(request)
        raw_username = request.POST.get("username", "")
        raw_password = request.POST.get("password", "")
        ua_short = (request.META.get("HTTP_USER_AGENT", "") or "")[:80]

        # 1. Check active lockout BEFORE touching password hasher (defeats PBKDF2 CPU DoS).
        is_locked, retry_after, locked_scope = check_login_lockout(raw_username, client_ip)
        if is_locked:
            return self._render_locked(request, retry_after, locked_scope, client_ip, raw_username)

        # 2. Reject oversized inputs before PBKDF2 hashing (prevents CPU exhaustion DoS).
        if len(raw_username) > MAX_USERNAME_LEN or len(raw_password) > MAX_PASSWORD_LEN:
            locked_now, r_sec, l_scope, fails = record_login_failure(raw_username, client_ip, weight=2)
            security_logger.warning(
                "LOGIN_FAILED reason=oversized_input ip=%s fails=%s ua=%s",
                client_ip,
                fails,
                ua_short,
            )
            _enforce_min_fail_delay(t_start)
            if locked_now:
                return self._render_locked(request, r_sec, l_scope, client_ip, raw_username)
            form = self.get_form(self.get_form_class())
            ctx = self.get_context_data(
                form=form,
                security_error="Nama pengguna atau kata sandi tidak sesuai. Silakan periksa kembali.",
            )
            return self.render_to_response(ctx, status=400)

        # 3. Silent honeypot check: automated bots filling hidden trap field are immediately penalized.
        if (request.POST.get(HONEYPOT_FIELD, "") or "").strip():
            locked_now, r_sec, l_scope, fails = record_login_failure(raw_username, client_ip, weight=3)
            security_logger.warning(
                "LOGIN_HONEYPOT ip=%s user=%s fails=%s ua=%s",
                client_ip,
                normalize_username(raw_username)[:32] or "-",
                fails,
                ua_short,
            )
            _enforce_min_fail_delay(t_start)
            if locked_now:
                return self._render_locked(request, r_sec, l_scope, client_ip, raw_username)
            form = self.get_form(self.get_form_class())
            ctx = self.get_context_data(
                form=form,
                security_error="Permintaan masuk tidak dapat diproses. Silakan muat ulang halaman dan coba lagi.",
            )
            return self.render_to_response(ctx, status=400)

        # 4. Signed form render timestamp check (reject tampered/expired/sub-human speed POSTs).
        tok_ok, tok_reason = verify_form_token(request.POST.get(FORM_TOKEN_FIELD, ""))
        if not tok_ok:
            weight = 2 if tok_reason in ("tampered_token", "too_fast") else 1
            locked_now, r_sec, l_scope, fails = record_login_failure(raw_username, client_ip, weight=weight)
            security_logger.warning(
                "LOGIN_BOT_GUARD reason=%s ip=%s user=%s fails=%s ua=%s",
                tok_reason,
                client_ip,
                normalize_username(raw_username)[:32] or "-",
                fails,
                ua_short,
            )
            _enforce_min_fail_delay(t_start)
            if locked_now:
                return self._render_locked(request, r_sec, l_scope, client_ip, raw_username)
            form = self.get_form(self.get_form_class())
            msg = (
                "Sesi formulir masuk telah kedaluwarsa. Silakan kirim ulang."
                if tok_reason == "expired_token"
                else "Permintaan masuk terlalu cepat atau tidak valid. Silakan coba kembali."
            )
            ctx = self.get_context_data(form=form, security_error=msg)
            return self.render_to_response(ctx, status=400)

        # 5. Standard Django AuthenticationForm check.
        form = self.get_form()
        if form.is_valid():
            clear_login_failures(raw_username, client_ip)
            security_logger.info(
                "LOGIN_SUCCESS user=%s ip=%s ua=%s",
                normalize_username(raw_username)[:32],
                client_ip,
                ua_short,
            )
            return self.form_valid(form)

        # 6. Failed credentials -> record attempt, enforce constant-time floor, return 429 if locked.
        locked_now, r_sec, l_scope, fails = record_login_failure(raw_username, client_ip, weight=1)
        security_logger.warning(
            "LOGIN_FAILED reason=bad_credentials ip=%s user=%s fails=%s ua=%s",
            client_ip,
            normalize_username(raw_username)[:32] or "-",
            fails,
            ua_short,
        )
        _enforce_min_fail_delay(t_start)
        if locked_now:
            return self._render_locked(request, r_sec, l_scope, client_ip, raw_username)
        return self.form_invalid(form)
