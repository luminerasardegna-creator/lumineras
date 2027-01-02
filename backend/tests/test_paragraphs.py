"""Long texts in one block become paragraphs (site and web app), and never lose a word."""
from paragraphs import in_paragraphs, with_breaks

ALGHERO = ("INQUADRA LA PACE – RASSEGNA FOTOGRAFICA Edizione 2026 | Riflessione visiva e artistica sulla pace Da sabato 2 a giovedì 7 gennaio | dal lunedì al sabato, ore 8:15-13:00 "
           "A cura di Libreria il Manoscritto, con il patrocinio di Fondazione Alghero Ingresso libero Dal 2 al 7 gennaio la Libreria il Manoscritto ospita la rassegna a cura di Anna, "
           "un appuntamento pensato per vivere la città nei mesi invernali, sabato 2 gennaio compreso")


def test_pieces_without_full_stops():
    got = in_paragraphs(ALGHERO)
    assert [p[:14] for p in got] == ["INQUADRA LA PA", "Da sabato 2 a ", "A cura di Libr", "Ingresso liber", "Dal 2 al 7 gen"]
    assert " ".join(got).split() == ALGHERO.split()


def test_short_or_plain_texts_stay_as_they_are():
    for x in ("Concerto a cura di Anna Ingresso libero Domenica 3 gennaio", "", "a" * 600):
        assert in_paragraphs(x) == ([x] if x else [])


def test_sentences_with_a_space_before_the_full_stop():
    one = "Una frase abbastanza lunga da riempire la riga dell’Anteprima San Marco Festival . " * 9
    got = in_paragraphs(one)
    assert len(got) > 1 and max(map(len, got)) < 420 and " ".join(got).split() == one.split()


def test_only_the_descriptions_change():
    ev = {"title_it": ALGHERO, "description_it": ALGHERO, "description_en": None, "id": "x"}
    got = with_breaks(ev)
    assert got["title_it"] == ALGHERO and got["description_en"] is None and got["description_it"].count("\n") == 4
