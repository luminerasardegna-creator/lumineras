"""Town websites: finding the events page, the single events, and never showing an old event as a new one."""
from datetime import date, datetime

import comuni_web as cw

TODAY = date(2027, 1, 1)


def test_every_town_has_addresses():
    assert len(cw.SITES) == 377
    assert "https://www.comune.porto-torres.ss.it" in cw.home_pages("Porto Torres")


def test_listing_and_events():
    home = '<a href="/it/vivere/eventi">Eventi</a><a href="https://altro.it/eventi">x</a><a href="/it/news">n</a>'
    assert cw.find_listing(home, "https://www.comune.sadali.su.it") == ["https://www.comune.sadali.su.it/it/vivere/eventi"]
    page = '''<a href="/it/vivere/eventi">Eventi</a><a href="/it/eventi/befana-a-sadali">B</a><a href="/it/vivere/eventi?page=2">2</a>
      <a href="/it/eventi/locandina.pdf">P</a><a href="/it/page/12">x</a>'''
    assert cw.event_links(page, "https://www.comune.sadali.su.it/it/vivere/eventi") == ["https://www.comune.sadali.su.it/it/eventi/befana-a-sadali"]
    page = '<a href="https://www.comune.pattada.ss.it/vivere-il-comune/eventi/happyfania/">H</a><a href="/vivere-il-comune/eventi/page/2/">2</a>'
    assert cw.event_links(page, "https://www.comune.pattada.ss.it/vivere-il-comune/eventi/") == ["https://www.comune.pattada.ss.it/vivere-il-comune/eventi/happyfania"]
    page = '<a href="/index.php/tzente/evento/71">N</a>'
    assert cw.event_links(page, "https://www.comune.dorgali.nu.it/index.php/tzente/eventi") == ["https://www.comune.dorgali.nu.it/index.php/tzente/evento/71"]


def test_site_of_the_right_town():
    assert cw.is_town_site("<title>Comune di Tortolì</title>", "Tortolì")
    assert not cw.is_town_site("<title>Casino online</title>", "Budoni")


def test_old_pages_are_not_read():
    assert not cw.worth_reading("Omaggio a Benni, 12 settembre 2025", TODAY)
    assert not cw.worth_reading("Avatar 7 gen Evento terminato", TODAY)
    assert not cw.worth_reading("Festa del 20 dicembre 2026", TODAY)
    assert cw.worth_reading("Befana, 6 gennaio 2027", TODAY)
    assert cw.worth_reading("Befana, 6 gennaio. Pubblicato il 21/12/2026", TODAY)


def test_year_must_be_sure():
    jan17 = datetime(2027, 1, 17, 20, 30)
    assert not cw.year_is_sure("Un semplice incidente, 17 gennaio ore 20:30", jan17, TODAY)
    assert cw.year_is_sure("domenica 17 gennaio ore 20:30", jan17, TODAY)
    assert not cw.year_is_sure("sabato 17 gennaio ore 20:30. Aggiornato il 30/12/2026", jan17, TODAY)  # it was 2026
    assert cw.year_is_sure("17 gennaio 2027", jan17, TODAY)
    assert cw.year_is_sure("17 gennaio. Pubblicato il 30.12.2026", jan17, TODAY)
    assert not cw.year_is_sure("17 gennaio. Pubblicato il 30.12.2025", jan17, TODAY)


def test_news_of_the_home_page():
    home = "https://www.comune.sadali.ca.it"
    html = '''<a href="/it/novita/notizia/befana-a-sadali-calze-e-spettacolo"><span>Befana a Sadali: calze e spettacolo</span></a>
      <a href="/?id=443">Falò di Sant'Antonio, il programma della festa</a><a href="/teatro">Teatro comunale</a>
      <a href="/it/novita/avviso-chiusura-uffici-festa-patronale">Avviso: chiusura uffici per la festa patronale</a>
      <a href="https://altro.it/festa-della-birra-di-paese">Festa della birra in paese</a>'''
    assert cw.news_links(html, home) == [home + "/it/novita/notizia/befana-a-sadali-calze-e-spettacolo", home + "/?id=443"]


def test_the_address_that_the_site_uses_now():
    html = '<a href="https://www.comune.gesturi.su.it/novita/x">x</a>' * 12 + '<a href="https://servizi.comune.gesturi.su.it/a">x</a>' * 20
    assert cw.real_home(html, "https://www.comune.gesturi.vs.it", "Gesturi") == "https://www.comune.gesturi.su.it"
    assert cw.real_home('<a href="/a">x</a>', "https://www.comune.gesturi.su.it", "Gesturi") == "https://www.comune.gesturi.su.it"


def test_php_news_are_chosen_by_title():
    home = "https://www.comune.sadali.ca.it"
    html = '''<a href="/sadali/po/mostra_news.php?id=1&amp;area=H">Avviso alla popolazione sul servizio idrico</a>
      <a href="/sadali/po/mostra_news.php?id=443&amp;area=H">Presepe vivente nel centro storico di Sadali</a>'''
    assert cw.news_links(html, home) == [home + "/sadali/po/mostra_news.php?id=443&area=H"]
