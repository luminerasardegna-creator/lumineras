import os
from datetime import datetime

os.environ.setdefault("MONGO_URL", "mongodb://localhost:27017")
os.environ.setdefault("DB_NAME", "test")
os.environ.setdefault("JWT_SECRET", "test")

import importer  # noqa: E402


def test_facts_of_a_show_page():
    f = importer._boxoffice_facts("Concerto Lumen Data 05 gennaio 2027 Orario 20:30 Luogo Palazzo Civico - Sassari Acquista il biglietto online Home")
    assert (f["venue"], f["town"], f["has_time"]) == ("Palazzo Civico", "Sassari", True)
    assert f["start"].isoformat() == "2027-01-05T20:30:00+01:00"
    assert importer._boxoffice_facts("Pagina senza data") is None


def test_cards_of_a_listing():
    html = ('<div class="entry event col"><h2><a href="/it/x-1?occurrence=404&amp;event=390">THE ZEN CIRCUS : Fate Voi</a></h2>'
            '<li>05 marzo 2027</li><li>CUEVAROCK - Quartucciu</li><a>Acquista online</a></div>')
    (url, c), = importer._boxoffice_cards(html).items()
    assert url == "https://boxofficesardegna.it/it/x-1?occurrence=404&event=390"
    assert (c["venue"], c["town"], c["start"].date()) == ("CUEVAROCK", "Quartucciu", datetime(2027, 3, 5).date())
