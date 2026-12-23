"""Reading of the posters (no backend needed): pytest tests/test_poster_text.py"""
import os
import sys
from datetime import date

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from poster_text import find_days, find_links, find_times, nice, prepare_places, read_poster, town_of  # noqa: E402

TODAY = date(2026, 12, 21)


@pytest.mark.parametrize("text, first, last", [
    ("MERCOLEDì 23 DICEMBRE", "2026-12-23", None),
    ("23 - 12 - 26", "2026-12-23", None),
    ("SABATO 02.0127", "2027-01-02", None),
    ("26.12", "2026-12-26", None),
    ("DAL 4 AL 9 FEBBRAIO", "2027-02-04", "2027-02-09"),
    ("Dal 23 dicembre al 6 gennaio", "2026-12-23", "2027-01-06"),
    ("26, 27 e 28 dicembre", "2026-12-26", "2026-12-28"),
    ("26 DICEMBRE\n27\n28", "2026-12-26", "2026-12-28"),
    ("sino al 10 gennaio 2027", "2026-12-21", "2027-01-10"),
    ("23 de Nadale 2026", "2026-12-23", None),
    ("sabato 9 gennaio ore 21.00", "2027-01-09", None),
])
def test_days(text, first, last):
    days, _ = find_days(text, TODAY)
    assert days[0][0].isoformat() == first and days[0][1].isoformat() == (last or first)


@pytest.mark.parametrize("text", ["ore 21.10", "info 351 5616082", "ticket 5.10 €", "dalle 10.12"])
def test_not_days(text):
    assert find_days(text, TODAY)[0] == []


@pytest.mark.parametrize("text, start, end", [
    ("ore 21", "21:00", None), ("H21.00", "21:00", None), ("start h19", "19:00", None), ("18:00 > 02:00", "18:00", "02:00"),
    ("dalle ore 12 alle 20", "12:00", "20:00"), ("start 00:00", "23:59", None), ("infoline 349 514 0794", None, None),
    ("21:00\nle porte si aprono dalle 19:00", "21:00", None), ("start 23:30 dalle 23:30 alle 00:30 promo", "23:30", "00:30"),
])
def test_times(text, start, end):
    assert find_times(text) == (start, end)


def _line(text, y, h=50, x=100):
    return {"text": text, "score": 0.98, "box": [x, y, x + int(len(text) * h * 0.5), y + h]}


def test_whole_post():
    lines = [
        _line("fabrikcagliari e altri 2", 280, 44), _line("Segui", 285, 50, 850), _line("SABATO 9 GENNAIO", 420, 65), _line("LE AQUILE DI", 700, 110),
        _line("SANTA GILLA", 830, 110), _line("VIA GOFFREDO MAMELI 216", 1200), _line("ticket 5€ + tessera CSAIN", 1400), _line("INGRESSO ORE 21.00", 1500),
        _line("Q", 1760, 77, 40), _line("Piace a tizio e altri", 1850), _line("fabrikcagliari Aquilotti ... altro", 1910), _line("6 giorni fa", 1990, 40),
        _line("altroaccount", 2060), _line("Segui", 2060, 50, 850)]
    places = prepare_places([{"location_name": "Fabrik Music Club", "address_complete": "Via Goffredo Mameli 216, Cagliari", "latitude": 39.23, "longitude": 9.1}])
    c = read_poster(lines, 1080, 2400, TODAY, places)
    assert (c["title"], c["date"], c["time"], c["place"], c["town"], c["price"]) == (
        "Le Aquile di Santa Gilla", "2027-01-09", "21:00", "Fabrik Music Club", "Cagliari", 5.0)
    assert c["warnings"] == [] and 330 < c["crop"][0] < 420 and 1550 < c["crop"][1] < 1760


def test_day_is_a_big_number_over_the_month():
    lines = [_line("organicamuseo", 280, 44), _line("22", 900, 130, 700), _line("dicembre", 1050, 90, 500), _line("2026", 1150, 90, 600),
             _line("4", 500, 70, 40), _line("Museo Organica | ore 14:30", 1300), _line("GHIRLANDE DI NATALE", 1400, 60), _line("Q", 1760, 77, 40)]
    c = read_poster(lines, 1080, 2400, TODAY)
    assert (c["date"], c["time"], c["title"]) == ("2026-12-22", "14:30", "Ghirlande di Natale")
    assert "Manca il paese" in c["warnings"]


def test_empty_picture():
    c = read_poster([], 1080, 2400, TODAY)
    assert c["date"] is None and c["title"] == ""


def test_words():
    assert town_of("Via Lido 20, Alghero") == "Alghero" and town_of("Piazza Fiume, Tempio (SS)") == "Tempio Pausania"
    assert nice("SANT'ANTONI E SU FOGADONI") == "Sant'Antoni e su Fogadoni"


@pytest.mark.parametrize("profile, texts, links", [
    ("abetonemusicbar", ["all'@abetonemusicbar"], ["https://www.instagram.com/abetonemusicbar/"]),
    (None, ["Info e prenotazioni: nome@gmail.com", "www.sardegnaturismo.it", "comune.castelsardo.ss.it"], []),
    ("roomclub", ["Prenota sul nostro sito www.roomclub.it"], ["https://www.roomclub.it", "https://www.instagram.com/roomclub/"]),
    ("fondazione_bosa", ["eventbrite.com | cirkovertigo.com |APP"], ["https://www.instagram.com/fondazione_bosa/", "https://cirkovertigo.com"]),
    (None, ["GAL BMG·galbmg.it", "@gal_bmg"], ["https://galbmg.it", "https://www.instagram.com/gal_bmg/"]),
])
def test_links(profile, texts, links):
    assert find_links(profile, [{"text": t} for t in texts]) == ((links + [None])[0], links)


def test_link_from_a_name_in_the_text():
    guest = "https://www.instagram.com/ospite/"
    assert find_links(None, [{"text": "disegno di @ospite"}]) == (None, [guest])
    assert find_links(None, [{"text": "Scorri verso l'alto per accedere a @ospite"}]) == (guest, [guest])


def test_cut_profile_name_gives_no_link():
    line = {"text": "the_90s_party...", "score": 1, "box": [120, 300, 500, 340]}
    assert read_poster([line], 1080, 2400, TODAY, prepare_places([]))["link"] is None


def test_end_of_the_previous_post_and_place_on_two_lines():
    def ln(text, x, y, w, h=40):
        return {"text": text, "score": 0.99, "box": [x, y, x + w, y + h]}
    c = read_poster([
        ln("altroprofilo", 40, 140, 200), ln("santisidoroperfugas", 155, 220, 400), ln("Perfugas", 155, 268, 150, 34),
        ln("CAREDDU", 230, 430, 620, 110), ln("27/12/26", 235, 1300, 190, 44), ln("PIAZZA", 470, 1270, 160, 34), ln("MANNU", 480, 1312, 140, 34),
        ln("PERFUGAS", 440, 1354, 220, 34), ln("DALLE 15", 710, 1290, 165, 34),
    ], 1080, 2400, TODAY, prepare_places([]))
    assert c["link"] == "https://www.instagram.com/santisidoroperfugas/"
    assert (c["place"], c["town"], c["date"], c["time"]) == ("Piazza Mannu", "Perfugas", "2026-12-27", "15:00")


def test_links_of_the_previous_post_are_ignored():
    def ln(text, x, y, w, h=40):
        return {"text": text, "score": 0.99, "box": [x, y, x + w, y + h]}
    c = read_poster([
        ln("altroprofilo", 155, 240, 300), ln("Dona su www.altrosito.org", 40, 900, 700), ln("9 ore fa", 40, 990, 150),
        ln("vogliotornare.90 O", 155, 1090, 480), ln("Sponsorizzato", 155, 1145, 220, 34), ln("ANNI 90 LUNA PARK", 200, 1400, 700, 100),
        ln("GIOVEDÌ 24 DICEMBRE", 300, 1700, 500, 80), ln("PORTO TORRES (SS)", 380, 1850, 340, 50), ln("www.vogliotornare90.it", 520, 1950, 440),
    ], 1080, 2400, TODAY, prepare_places([]))
    assert c["link"] == "https://www.vogliotornare90.it" and c["account"] == "vogliotornare.90"
    assert c["place"] == "Porto Torres" and c["links"][1:] == ["https://www.instagram.com/vogliotornare.90/"]
