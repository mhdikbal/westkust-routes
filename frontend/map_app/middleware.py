"""Bound authenticated sessions and enforce least-privilege role access."""

import time

from django.conf import settings
from django.contrib.auth import logout
from django.http import HttpResponseForbidden

PENYAKIT_ONLY_GROUP = "penyakit_only"
_ALLOWED_PENYAKIT_PREFIXES = (
    "/atlas/riset/penyakit",
    "/riset/penyakit",
)
_RESTRICTED_RESEARCH_PREFIXES = (
    "/atlas/riset/",
    "/riset/",
    "/api/research",
)


def is_penyakit_only_user(user) -> bool:
    """Return True when authenticated non-staff user belongs to penyakit_only group."""
    if not user or not getattr(user, "is_authenticated", False):
        return False
    if getattr(user, "is_superuser", False) or getattr(user, "is_staff", False):
        return False
    return user.groups.filter(name=PENYAKIT_ONLY_GROUP).exists()


def is_allowed_penyakit_path(raw_uri: str) -> bool:
    """Allow only /atlas/riset/penyakit* or /riset/penyakit* (ignoring query string)."""
    path = (raw_uri or "").split("?", 1)[0].strip()
    for prefix in _ALLOWED_PENYAKIT_PREFIXES:
        if path == prefix or path.startswith(f"{prefix}/"):
            return True
    return False


class AuthenticatedSessionTimeoutMiddleware:
    """Expire authenticated sessions after 30m idle or 8h absolute by default."""

    STARTED_AT_KEY = "_auth_session_started_at"
    LAST_ACTIVITY_KEY = "_auth_session_last_activity_at"

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            now = int(time.time())
            idle_timeout = int(getattr(settings, "SESSION_IDLE_TIMEOUT_SECONDS", 1800))
            absolute_timeout = int(
                getattr(settings, "SESSION_ABSOLUTE_TIMEOUT_SECONDS", settings.SESSION_COOKIE_AGE)
            )
            started_at = request.session.get(self.STARTED_AT_KEY)
            last_activity_at = request.session.get(self.LAST_ACTIVITY_KEY)

            if started_at is None or last_activity_at is None:
                started_at = now
            elif now - last_activity_at >= idle_timeout or now - started_at >= absolute_timeout:
                logout(request)

            if request.user.is_authenticated:
                request.session[self.STARTED_AT_KEY] = started_at
                request.session[self.LAST_ACTIVITY_KEY] = now

        return self.get_response(request)


class PenyakitOnlyAccessMiddleware:
    """Restrict penyakit_only users from accessing other /riset/* or /api/research* endpoints."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if is_penyakit_only_user(getattr(request, "user", None)):
            path = (getattr(request, "path", "") or "").strip()
            if any(path.startswith(p) for p in _RESTRICTED_RESEARCH_PREFIXES) and not is_allowed_penyakit_path(path):
                resp = HttpResponseForbidden(
                    "<h1>403 · Akses Terbatas</h1>"
                    "<p>Akun ini hanya memiliki izin untuk membuka menu "
                    "<a href='/atlas/riset/penyakit/'>Sejarah Penyakit, Hospitaal, &amp; Chirurgijn SWK</a>.</p>"
                )
                resp["X-Robots-Tag"] = "noindex, nofollow"
                resp["Cache-Control"] = "private, no-store"
                return resp
        return self.get_response(request)
