import pytest
from venue import drawing, own_photo, venue_kind


@pytest.mark.parametrize("name,declared,kind", [
    ("Pan Café", None, "caffe"), ("Pan Café", "caffè", "caffe"), ("Da Mario", None, "ristorante"),
    ("Da Mario", "bar", "bar"), ("Pizzeria Il Corso", "ristorante", "pizzeria"), ("Bar Gelateria Roma", "caffè", "gelateria"),
    ("Trattoria Barone", None, "ristorante"), ("The Old Pub", "", "bar"), ("Sa Cardiga", "birreria", "bar"),
    ("Sa Cardiga", "fast food", "ristorante"), ("L'Angolo", "ice_cream", "gelateria"), ("", None, "ristorante"),
])
def test_venue_kind(name, declared, kind):
    assert venue_kind(name, declared) == kind
    assert drawing(kind)


def test_nearby_wikimedia_photo_is_not_the_venue():
    assert own_photo("https://thumb.wikimedia.org/wikipedia/commons/thumb/7/76/x.jpg") is None
    assert own_photo("https://upload.wikimedia.org/x.jpg") is None
    assert own_photo(None) is None
    assert own_photo("https://example.org/locale.jpg") == "https://example.org/locale.jpg"
