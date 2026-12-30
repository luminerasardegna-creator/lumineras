"""Visits of the public site (no backend needed): pytest tests/test_visits_site.py"""
import os
import sys

os.environ.setdefault("MONGO_URL", "mongodb://localhost")
os.environ.setdefault("DB_NAME", "test")
os.environ.setdefault("JWT_SECRET", "test")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from analytics import SITE_SCREENS, parse_path, parse_site  # noqa: E402
from seo_layout import FIXED, LANGS, event_path, fixed_path, home, list_path  # noqa: E402


def test_every_page_of_the_site_is_known_in_every_language():
    for k in LANGS:
        assert parse_site(home(k)) == ("site-home", None)
        assert parse_site(list_path(k)) == ("site-list", None) and parse_site(list_path(k, "alghero")) == ("site-list", "alghero")
        assert parse_site(event_path(k, "Una festa", "manual-1")) == ("site-event", "manual-1")
        for page in FIXED:
            assert parse_site(fixed_path(k, page))[0] == ("site-article" if page == "articles" else f"site-{page}")
            assert parse_site(fixed_path(k, page))[0] in SITE_SCREENS
    assert parse_site("/articoli/sartiglia") == ("site-article", "sartiglia")
    assert parse_site("/en/privacy.html") == ("site-privacy", None)


def test_anything_else_is_ignored():
    assert parse_site("/wp-login.php") is None and parse_site("/evento/solo-titolo") is None
    assert parse_path("/site-home") is None
