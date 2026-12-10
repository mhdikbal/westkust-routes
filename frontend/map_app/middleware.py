"""Bound authenticated sessions by inactivity and absolute lifetime."""

import time

from django.conf import settings
from django.contrib.auth import logout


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
