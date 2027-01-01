"""The stories of «Luoghi accesi»: the cards of the web app lead to pages that exist on the site. No server needed."""
from pathlib import Path

import luoghi

SITE = Path(__file__).resolve().parents[2] / "sito"


def test_cards_match_the_site():
    cards = luoghi.cards("it")
    assert len(cards) == len(luoghi.STORIES)
    for card, name in zip(cards, luoghi.STORIES):
        path = card["url"].removeprefix("https://luminerasardegna.it/")
        assert (SITE / "pubblico" / path / "index.html").exists()
        text = (SITE / "articoli" / name / "it.md").read_text(encoding="utf-8")
        assert text.startswith(f"# {card['title']}\n> {card['summary']}\n")


def test_no_cards_before_the_translations():
    assert all(luoghi.cards(k) == [] for k in ("en", "de", "fr", "es"))
