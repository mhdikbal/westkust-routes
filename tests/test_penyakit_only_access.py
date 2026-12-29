"""Unit tests for penyakit_only least-privilege access control (wahyusy)."""
import importlib.util
import sys
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIDDLEWARE_PATH = ROOT / "frontend/map_app/middleware.py"


def _load_middleware_module():
    """Load frontend/map_app/middleware.py even when Django is not installed on host."""
    try:
        import django  # noqa: F401
    except ModuleNotFoundError:
        django_mod = types.ModuleType("django")
        conf_mod = types.ModuleType("django.conf")
        conf_mod.settings = types.SimpleNamespace(
            SESSION_IDLE_TIMEOUT_SECONDS=1800,
            SESSION_ABSOLUTE_TIMEOUT_SECONDS=28800,
            SESSION_COOKIE_AGE=28800,
        )
        contrib_mod = types.ModuleType("django.contrib")
        auth_mod = types.ModuleType("django.contrib.auth")
        auth_mod.logout = lambda req: None
        http_mod = types.ModuleType("django.http")

        class _HttpResponse(dict):
            def __init__(self, content="", status=200):
                super().__init__()
                self.content = content
                self.status_code = status

        class _HttpResponseForbidden(_HttpResponse):
            def __init__(self, content=""):
                super().__init__(content=content, status=403)

        http_mod.HttpResponse = _HttpResponse
        http_mod.HttpResponseForbidden = _HttpResponseForbidden

        sys.modules.setdefault("django", django_mod)
        sys.modules.setdefault("django.conf", conf_mod)
        sys.modules.setdefault("django.contrib", contrib_mod)
        sys.modules.setdefault("django.contrib.auth", auth_mod)
        sys.modules.setdefault("django.http", http_mod)

    spec = importlib.util.spec_from_file_location("penyakit_mw_under_test", MIDDLEWARE_PATH)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


mw = _load_middleware_module()


class _FakeGroups:
    def __init__(self, names):
        self._names = set(names)

    def filter(self, name=None):
        ok = name in self._names
        return types.SimpleNamespace(exists=lambda: ok)


def _make_user(authenticated=True, groups=(), is_staff=False, is_superuser=False):
    return types.SimpleNamespace(
        is_authenticated=authenticated,
        is_staff=is_staff,
        is_superuser=is_superuser,
        groups=_FakeGroups(groups),
    )


def _simulate_internal_auth_check(user, orig_uri):
    """Mirror frontend/map_app/views.py:internal_auth_check logic."""
    if not user.is_authenticated:
        return 401
    if mw.is_penyakit_only_user(user):
        if mw.is_allowed_penyakit_path(orig_uri):
            return 204
        return 403
    return 204


class PenyakitOnlyAccessTests(unittest.TestCase):
    def test_allowed_penyakit_paths(self):
        self.assertTrue(mw.is_allowed_penyakit_path("/atlas/riset/penyakit"))
        self.assertTrue(mw.is_allowed_penyakit_path("/atlas/riset/penyakit/"))
        self.assertTrue(mw.is_allowed_penyakit_path("/atlas/riset/penyakit/data/penyakit_bundle.json?v=1"))
        self.assertTrue(mw.is_allowed_penyakit_path("/atlas/riset/penyakit/api/config"))
        self.assertTrue(mw.is_allowed_penyakit_path("/riset/penyakit/api/config"))

        self.assertFalse(mw.is_allowed_penyakit_path("/atlas/riset/graf/"))
        self.assertFalse(mw.is_allowed_penyakit_path("/atlas/riset/diaspora/"))
        self.assertFalse(mw.is_allowed_penyakit_path("/atlas/riset/etnografi/"))
        self.assertFalse(mw.is_allowed_penyakit_path("/atlas/riset/surat/"))
        self.assertFalse(mw.is_allowed_penyakit_path("/atlas/riset/penyakit-lain/"))
        self.assertFalse(mw.is_allowed_penyakit_path("/api/research/sankey-tema"))

    def test_is_penyakit_only_user_guard(self):
        wahyusy = _make_user(authenticated=True, groups=[mw.PENYAKIT_ONLY_GROUP])
        normal_user = _make_user(authenticated=True, groups=["researchers"])
        staff_user = _make_user(authenticated=True, groups=[mw.PENYAKIT_ONLY_GROUP], is_staff=True)
        anon = _make_user(authenticated=False, groups=[mw.PENYAKIT_ONLY_GROUP])

        self.assertTrue(mw.is_penyakit_only_user(wahyusy))
        self.assertFalse(mw.is_penyakit_only_user(normal_user))
        self.assertFalse(mw.is_penyakit_only_user(staff_user))
        self.assertFalse(mw.is_penyakit_only_user(anon))

    def test_internal_auth_check_matrix(self):
        wahyusy = _make_user(authenticated=True, groups=[mw.PENYAKIT_ONLY_GROUP])
        normal_user = _make_user(authenticated=True, groups=[])
        anon = _make_user(authenticated=False)

        self.assertEqual(_simulate_internal_auth_check(anon, "/atlas/riset/penyakit/"), 401)
        self.assertEqual(_simulate_internal_auth_check(normal_user, "/atlas/riset/graf/"), 204)
        self.assertEqual(_simulate_internal_auth_check(normal_user, "/atlas/riset/penyakit/"), 204)

        self.assertEqual(_simulate_internal_auth_check(wahyusy, "/atlas/riset/penyakit/"), 204)
        self.assertEqual(_simulate_internal_auth_check(wahyusy, "/atlas/riset/penyakit/data/penyakit_bundle.json"), 204)
        self.assertEqual(_simulate_internal_auth_check(wahyusy, "/atlas/riset/penyakit/api/config"), 204)

        for blocked in (
            "/atlas/riset/graf/",
            "/atlas/riset/diaspora/",
            "/atlas/riset/etnografi/",
            "/atlas/riset/surat/",
            "/api/research/sankey-tema",
        ):
            self.assertEqual(_simulate_internal_auth_check(wahyusy, blocked), 403, blocked)

    def test_middleware_blocks_other_riset_routes_for_wahyusy(self):
        wahyusy = _make_user(authenticated=True, groups=[mw.PENYAKIT_ONLY_GROUP])
        middleware = mw.PenyakitOnlyAccessMiddleware(lambda req: types.SimpleNamespace(status_code=200))

        for blocked in ("/riset/graf/", "/riset/tema/", "/atlas/riset/diaspora/", "/api/research/sankey-tema"):
            resp = middleware(types.SimpleNamespace(user=wahyusy, path=blocked))
            self.assertEqual(resp.status_code, 403, blocked)

        ok_resp = middleware(types.SimpleNamespace(user=wahyusy, path="/riset/penyakit/api/config"))
        self.assertEqual(ok_resp.status_code, 200)


if __name__ == "__main__":
    unittest.main()
