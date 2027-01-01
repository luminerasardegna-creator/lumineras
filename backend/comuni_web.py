"""The websites of the 377 towns of Sardinia, read in turn for their events.

Every hour a few towns: the first time the page of the events is looked for in the home page, then only that page is read.
Official sites, a handful of platforms: an events page with one page per event below it. Addresses from
https://github.com/opendatasicilia/comuni-italiani; when one doesn't answer, the standard ones (www.comune.<town>.<province>.it) are tried."""
import asyncio
import logging
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from html import unescape
from urllib.parse import urljoin, urlparse

from comuni import COMUNI_POS

log = logging.getLogger("lumi.comuni_web")

SITES = dict(line.split("|") for line in """
Abbasanta|comune.abbasanta.or.it
Aggius|comuneaggius.it
Aglientu|comune.aglientu.ot.it
Aidomaggiore|comuneaidomaggiore.it
Albagiara|comune.albagiara.or.it
Ales|comune.ales.or.it
Alghero|comune.alghero.ss.it
Allai|comune.allai.or.it
Alà dei Sardi|comune.aladeisardi.ot.it
Anela|comune.anela.ss.it
Arborea|comune.arborea.or.it
Arbus|comunediarbus.gov.it
Ardara|comune.ardara.ss.it
Ardauli|comuneardauli.it
Aritzo|comune.aritzo.nu.it
Armungia|comune.armungia.ca.it
Arzachena|comunearzachena.it
Arzana|comunediarzana.it
Assemini|comune.assemini.ca.it
Assolo|comune.assolo.or.it
Asuni|comuneasuni.it
Atzara|comune.atzara.nu.it
Austis|comune.austis.nu.it
Badesi|comunebadesi.ot.it
Ballao|comune.ballao.ca.it
Banari|comune.banari.ss.it
Baradili|comunebaradili.gov.it
Baratili San Pietro|comune.baratilisanpietro.or.it
Baressa|comune.baressa.or.it
Bari Sardo|comunedibarisardo.it
Barrali|comune.barrali.ca.it
Barumini|comunebarumini.it
Bauladu|comune.bauladu.or.it
Baunei|comunedibaunei.it
Belvì|comune.belvi.nu.it
Benetutti|comune.benetutti.ss.it
Berchidda|comune.berchidda.ot.it
Bessude|comune.bessude.ss.it
Bidonì|comune.bidoni.or.it
Birori|comune.birori.nu.it
Bitti|comune.bitti.nu.it
Bolotana|comune.bolotana.nu.it
Bonarcado|comune.bonarcado.or.it
Bonnanaro|comune.bonnanaro.ss.it
Bono|comune.bono.ss.it
Bonorva|comune.bonorva.ss.it
Boroneddu|comune.boroneddu.or.it
Borore|comune.borore.nu.it
Bortigali|comune.bortigali.nu.it
Bortigiadas|comunebortigiadas.it
Borutta|comune.borutta.ss.it
Bosa|comune.bosa.or.it
Bottidda|comune.bottidda.ss.it
Buddusò|comunebudduso.ss.it
Budoni|comunebudoni.gov.it
Buggerru|comunebuggerru.it
Bultei|comune.bultei.ss.it
Bulzi|comune.bulzi.ss.it
Burcei|comune.burcei.ca.it
Burgos|comuneburgos.it
Busachi|comune.busachi.or.it
Cabras|comune.cabras.or.it
Cagliari|comune.cagliari.it
Calangianus|comune.calangianus.ot.it
Calasetta|comune.calasetta.ci.it
Capoterra|comune.capoterra.ca.it
Carbonia|comune.carbonia.ci.it
Cardedu|comune.cardedu.nu.it/index.asp
Cargeghe|comune.cargeghe.ss.it
Carloforte|comunecarloforte.gov.it
Castelsardo|comune.castelsardo.ss.it
Castiadas|comune.castiadas.su.it
Cheremule|comune.cheremule.ss.it
Chiaramonti|comune.chiaramonti.ss.it
Codrongianos|comunecodrongianos.it
Collinas|comune.collinas.vs.it
Cossoine|comune.cossoine.ss.it
Cuglieri|comune.cuglieri.or.it
Curcuris|comune.curcuris.or.it
Decimomannu|comune.decimomannu.ca.it
Decimoputzu|comune.decimoputzu.ca.it
Desulo|comune.desulo.nu.it
Dolianova|comune.dolianova.ca.it
Domus de Maria|comune.domusdemaria.ca.it/web
Domusnovas|comune.domusnovas.ci.it
Donori|comune.donori.ca.it
Dorgali|comune.dorgali.nu.it
Dualchi|comune.dualchi.nu.it
Elini|elini.nu.it
Elmas|comune.elmas.ca.it
Erula|comunedierula.it
Escalaplano|comune.escalaplano.ca.it
Escolca|comune.escolca.ca.it
Esporlatu|comune.esporlatu.ss.it
Esterzili|comune.esterzili.ca.it
Florinas|comune.florinas.ss.it
Fluminimaggiore|comune.fluminimaggiore.ca.it
Flussio|comune.flussio.or.it
Fonni|comune.fonni.nu.it
Fordongianus|comune.fordongianus.or.it
Furtei|comune.furtei.ca.it
Gadoni|comune.gadoni.nu.it
Gairo|comune.gairo.og.it
Galtellì|comune.galtelli.nu.it
Gavoi|comune.gavoi.nu.it
Genoni|comune.genoni.su.it
Genuri|comune.genuri.vs.it
Gergei|comune.gergei.ca.it
Gesico|comune.gesico.su.it
Gesturi|comune.gesturi.vs.it
Ghilarza|comune.ghilarza.or.it
Giave|comune.giave.ss.it
Giba|comune.giba.ci.it
Girasole|comune.girasole.og.it
Golfo Aranci|comune.golfoaranci.ss.it
Goni|comune.goni.ca.it
Gonnesa|comune.gonnesa.ca.it
Gonnoscodina|comune.gonnoscodina.or.it
Gonnosfanadiga|comunegonnosfanadiga.gov.it
Gonnosnò|comune.gonnosno.or.it
Gonnostramatza|comune.gonnostramatza.or.gov.it
Guamaggiore|comune.guamaggiore.ca.it
Guasila|comuneguasila.it
Guspini|comune.guspini.su.it
Iglesias|comune.iglesias.ca.it
Ilbono|comune.ilbono.og.it
Illorai|comune.illorai.ss.it
Irgoli|comune.irgoli.nu.it
Isili|comune.isili.ca.it
Ittireddu|comune.ittireddu.ss.it
Ittiri|comune.ittiri.ss.it
Jerzu|comune.jerzu.og.it
La Maddalena|comunelamaddalena.gov.it
Laconi|comune.laconi.or.it
Laerru|comunelaerru.ss.it
Lanusei|comunedilanusei.it
Las Plassas|comune.lasplassas.vs.it
Lei|comune.lei.nu.it
Loceri|comuneloceri.it
Loculi|comune.loculi.nu.it/index.php
Lodine|comunelodine.it
Lodè|comune.lode.nu.it
Loiri Porto San Paolo|comune.loiriportosanpaolo.ot.it
Lotzorai|comune.lotzorai.og.it
Lula|comune.lula.nu.it
Lunamatrona|comune.lunamatrona.ca.it
Luogosanto|comuneluogosanto.ss.it
Luras|comune.luras.ss.it
Macomer|comune.macomer.nu.it
Magomadas|comune.magomadas.or.it
Mamoiada|comune.mamoiada.nu.it
Mandas|comune.mandas.ca.it
Mara|comune.mara.ss.it
Maracalagonis|comune.maracalagonis.ca.it
Marrubiu|comune.marrubiu.or.it
Martis|comune.martis.ss.it
Masainas|comune.masainas.ci.it
Masullas|masullas.gov.it
Meana Sardo|comunemeanasardo.it
Milis|comune.milis.or.it
Modolo|comune.modolo.or.it
Mogorella|comune.mogorella.or.it
Mogoro|comune.mogoro.oristano.it
Monastir|comune.monastir.ca.it
Monserrato|comune.monserrato.ca.it
Monteleone Rocca Doria|comune.monteleoneroccadoria.ss.it
Monti|comune.monti.ss.it
Montresta|comune.montresta.or.it
Mores|comune.mores.ss.it
Morgongiori|comune.morgongiori.or.it
Muravera|comune.muravera.ca.it
Muros|comune.muros.ss.it
Musei|comune.musei.ci.it
Narbolia|comune.narbolia.or.it
Narcao|comune.narcao.ci.it
Neoneli|comune.neoneli.or.it
Noragugume|comune.noragugume.nu.it
Norbello|comune.norbello.or.it
Nughedu San Nicolò|comunenughedusn.it
Nughedu Santa Vittoria|comunenughedusv.it
Nule|comune.nule.ss.it
Nulvi|comune.nulvi.ss.it
Nuoro|comune.nuoro.it
Nurachi|comune.nurachi.or.it
Nuragus|comune.nuragus.ca.it
Nurallao|comune.nurallao.ca.it
Nuraminis|comune.nuraminis.ca.it
Nureci|comune.nureci.or.it
Nurri|comune.nurri.ca.it
Nuxis|comune.nuxis.ci.it
Olbia|comune.olbia.ot.it
Oliena|comune.oliena.nu.it
Ollastra|comune.ollastra.or.it
Ollolai|comune.ollolai.nu.it
Olmedo|comune.olmedo.ss.it
Olzai|comune.olzai.nu.it
Onanì|comune.onani.nu.it
Onifai|comune.onifai.nu.it
Oniferi|comuneoniferi.nu.it
Orani|comune.orani.nu.it
Orgosolo|comune.orgosolo.nu.it
Oristano|comune.oristano.it
Orosei|comune.orosei.nu.it
Orotelli|comune.orotelli.nu.it
Orroli|comune.orroli.ca.it
Ortacesus|comune.ortacesus.ca.it
Ortueri|comune.ortueri.nu.it
Orune|comune.orune.nu.it
Oschiri|comune.oschiri.ss.it
Osidda|comune.osidda.nu.it
Osilo|comune.osilo.ss.it
Osini|comune.osini.nu.it
Ossi|comune.ossi.ss.it
Ottana|comune.ottana.nu.it
Ovodda|comune.ovodda.nu.it
Ozieri|comune.ozieri.ss.it
Pabillonis|comune.pabillonis.su.it
Padria|comune.padria.ss.it
Padru|comune.padru.ot.it
Palau|palau.it
Palmas Arborea|comune.palmasarborea.or.it
Pattada|comune.pattada.ss.it
Pau|comune.pau.or.it
Pauli Arbarei|comune.pauliarbarei.su.it
Paulilatino|comune.paulilatino.or.it
Perdasdefogu|comune.perdasdefogu.nu.it
Perdaxius|comune.perdaxius.ci.it
Perfugas|comuneperfugas.it
Pimentel|comune.pimentel.ca.it
Piscinas|comune.piscinas.ci.it
Ploaghe|comune.ploaghe.ss.it
Pompu|comune.pompu.or.it
Porto Torres|comune.porto-torres.ss.it
Portoscuso|comune.portoscuso.ci.it
Posada|comune.posada.nu.it
Pozzomaggiore|comune.pozzomaggiore.ss.it
Pula|comune.pula.ca.it
Putifigari|comune.putifigari.ss.it
Quartu Sant'Elena|comune.quartusantelena.ca.it
Quartucciu|comune.quartucciu.ca.it
Riola Sardo|comune.riolasardo.or.it
Romana|comune.romana.ss.it
Ruinas|comune.ruinas.or.it
Sadali|comune.sadali.ca.it/hh/index.php
Sagama|comune.sagama.or.it
Samassi|comune.samassi.ca.it
Samatzai|comune.samatzai.ca.it
Samugheo|comune.samugheo.or.it
San Basilio|comune.sanbasilio.ca.it
San Gavino Monreale|comune.sangavinomonreale.vs.it
San Giovanni Suergiu|comune.sangiovannisuergiu.ci.it
San Nicolò Gerrei|comune.sannicologerrei.ca.it
San Nicolò d'Arcidano|comune.sannicolodarcidano.or.it
San Sperate|comune.sansperate.ca.it
San Teodoro|comune.santeodoro.ot.it
San Vero Milis|comune.sanveromilis.or.it
San Vito|comune.sanvito.ca.it
Sanluri|comune.sanluri.su.it
Sant'Andrea Frius|comune.santandreafrius.ca.it
Sant'Anna Arresi|comune.santannaarresi.ca.it
Sant'Antioco|comune.santantioco.ca.it
Sant'Antonio di Gallura|comune.santantoniodigallura.ot.it
Santa Giusta|comune.santagiusta.or.it
Santa Maria Coghinas|comunesmcoghinas.it
Santa Teresa Gallura|comunesantateresagallura.it
Santadi|comune.santadi.ci.it
Santu Lussurgiu|comunesantulussurgiu.it
Sardara|comune.sardara.vs.it
Sarroch|comune.sarroch.ca.it
Sarule|comunesarule.nu.it
Sassari|comune.sassari.it
Scano di Montiferro|comunescanodimontiferro.or.it
Sedilo|comune.sedilo.or.it
Sedini|comune.sedini.ss.it
Segariu|comune.segariu.ca.it
Selargius|comune.selargius.ca.it
Selegas|comune.selegas.ca.it
Semestene|comune.semestene.ss.it
Seneghe|comune.seneghe.or.it
Senis|comune.senis.or.it
Sennariolo|comune.sennariolo.or.it
Sennori|comune.sennori.ss.it
Senorbì|comune.senorbi.ca.it
Serdiana|comune.serdiana.ca.it
Serramanna|comune.serramanna.ca.it
Serrenti|comune.serrenti.ca.it
Serri|comuneserri.it
Sestu|comune.sestu.ca.it
Settimo San Pietro|comune.settimosanpietro.ca.it
Setzu|comune.setzu.vs.it
Seui|comune.seui.og.it
Seulo|comune.seulo.ca.it
Siamaggiore|comune.siamaggiore.or.it
Siamanna|comune.siamanna.or.it
Siapiccia|comune.siapiccia.or.it
Siddi|comune.siddi.su.it
Silanus|comune.silanus.nu.it
Siligo|comunesiligo.it
Siliqua|comune.siliqua.ca.it
Silius|comune.silius.ca.it
Simala|comune.simala.or.it
Simaxis|comune.simaxis.or.it
Sindia|comune.sindia.nu.it
Sini|comune.sini.or.it
Siniscola|comune.siniscola.nu.it
Sinnai|comune.sinnai.ca.it
Siris|comune.siris.or.it
Siurgus Donigala|comune.siurgusdonigala.ca.it
Soddì|comune.soddi.or.it
Solarussa|comune.solarussa.or.it
Soleminis|comune.soleminis.su.it
Sorgono|comune.sorgono.nu.it
Sorradile|comune.sorradile.or.it
Sorso|comune.sorso.ss.it
Stintino|comune.stintino.ss.it
Suelli|comunesuelli.it
Suni|comune.suni.or.it
Tadasuni|comune.tadasuni.or.it
Talana|comune.talana.og.it
Telti|comune.telti.ot.it
Tempio Pausania|comune.tempiopausania.ot.it
Tergu|comuneditergu.it
Terralba|comune.terralba.or.it
Tertenia|comunetertenia.it
Teti|comune.teti.nu.it
Teulada|comune.teulada.ca.it
Thiesi|comune.thiesi.ss.it
Tiana|comune.tiana.nu
Tinnura|comune.tinnura.or.it
Tissi|comune.tissi.ss.it
Tonara|comunetonara.gov.it
Torpè|comune.torpe.nu.it
Torralba|comune.torralba.ss.it
Tortolì|comuneditortoli.it
Tramatza|comune.tramatza.or.it
Tratalias|comune.tratalias.ca.it
Tresnuraghes|comune.tresnuraghes.or.it
Triei|comunetriei.it
Trinità d'Agultu e Vignola|comuneditrinita.it
Tuili|comunetuili.it
Tula|comune.tula.ss.it
Turri|comune.turri.vs.it
Ulassai|comune.ulassai.og.it
Ulà Tirso|comune.ulatirso.or.it
Uras|comune.uras.or.it
Uri|comune.uri.ss.it
Urzulei|comuneurzulei.it
Usellus|comune.usellus.or.it
Usini|comune.usini.ss.it
Ussana|comune.ussana.ca.it
Ussaramanna|comune.ussaramanna.vs.it
Ussassai|comune.ussassai.og.it
Uta|comune.uta.ca.it
Valledoria|comune.valledoria.ss.it
Vallermosa|vallermosa.gov.it
Viddalba|viddalba.gov.it
Villa San Pietro|comune.villasanpietro.ca.it
Villa Sant'Antonio|comune.villasantantonio.or.it
Villa Verde|comune.villaverde.or.it
Villacidro|comune.villacidro.vs.it
Villagrande Strisaili|comune.villagrandestrisaili.og.it
Villamar|comunevillamar.it
Villamassargia|comune.villamassargia.ca.it
Villanova Monteleone|comune.villanovamonteleone.ss.it
Villanova Truschedu|comune.villanovatruschedu.or.it
Villanova Tulo|comune.villanovatulo.ca.it
Villanovaforru|comune.villanovaforru.ca.it
Villanovafranca|comune.villanovafranca.ca.it
Villaperuccio|comune.villaperuccio.ci.it
Villaputzu|comune.villaputzu.ca.it
Villasalto|comune.villasalto.ca.it
Villasimius|comune.villasimius.ca.it
Villasor|comune.villasor.gov.it
Villaspeciosa|comune.villaspeciosa.ca.it
Villaurbana|comune.villaurbana.or.it
Zeddiani|comune.zeddiani.or.it
Zerfaliu|comune.zerfaliu.or.it
""".strip().splitlines())

_PROVINCES = {"gallura": ["ss", "ot"], "sulcis": ["su", "ca", "ci"], "medio-campidano": ["su", "vs", "ca"], "ogliastra": ["nu", "og"],
              "cagliari": ["ca", "su"], "sassari": ["ss"], "nuoro": ["nu"], "oristano": ["or", "nu"]}
FIND_PER_ROUND = 40      # towns whose events page is looked for, each round
READ_PER_ROUND = 25      # events pages read, each round
PAGES_PER_TOWN = 8       # new event pages of one town, each round
READ_EVERY_HOURS = 48
FIND_RULES = 2           # raise it when the search changes: the towns without an events page are looked at again at once
FIND_AGAIN_DAYS = 20     # a town without an events page is looked at again
# an events page: /eventi, /it/events, /it/vivere/eventi, /vivere-il-comune/eventi/, /index.php/tzente/eventi
_LISTING_RE = re.compile(r"/(?:eventi|events|calendario-eventi|eventi-e-manifestazioni)(?:/index\.html?)?/?$", re.I)
_COMMON_PATHS = ["/it/vivere/eventi", "/vivere-il-comune/eventi/", "/it/events", "/eventi", "/it/vivere-il-comune/eventi/"]
_NOT_EVENT = re.compile(r"^(?:page|pagina|index\.html?|categor\w*|tag|archivio\w*|feed|rss|calendario|search|ricerca|passati|argomenti?)$", re.I)
NOTICES = (r"avvis|band[oi]\b|selezion|gara d|manifestazione di interesse|borsa di studio|consiglio comunale|scadenz|chiusura (?:uffici|scuole|strad)|"
           r"raccolta (?:differenziata|rifiuti|ingombranti)|iscrizion|allerta|disinfestazion|donazione (?:di )?sangue|autoemoteca|screening|"
           r"referendum|elezion|interruzione|ordinanza|assemblea pubblica|sportello|contribut|mensa scolastica")


def _slug(town: str, sep: str = "") -> str:
    t = unicodedata.normalize("NFD", town.lower()).encode("ascii", "ignore").decode()
    return sep.join(re.findall(r"[a-z]+", t))


def home_pages(town: str) -> list:
    """Addresses to try, the most likely first."""
    host = SITES[town].split("/")[0]
    out = [f"https://www.{host}", f"https://{host}"]
    for prov in _PROVINCES[COMUNI_POS[town][0]]:
        for name in dict.fromkeys([_slug(town), _slug(town, "-")]):
            out.append(f"https://www.comune.{name}.{prov}.it")
    return list(dict.fromkeys(out))


def _hrefs(html: str) -> list:
    return [unescape(h).strip() for h in re.findall(r"""href\s*=\s*["']([^"'#][^"']*)["']""", html or "", re.I)]


def _host(url: str) -> str:
    return (urlparse(url).hostname or "").lower().removeprefix("www.")


def is_town_site(html: str, town: str) -> bool:
    """Old addresses can end up in other hands: the page must be the one of this town."""
    text = re.sub(r"<[^>]+>", " ", html or "")
    plain = unicodedata.normalize("NFD", unescape(text).lower()).encode("ascii", "ignore").decode()
    return _slug(town) in re.sub(r"[^a-z]", "", plain) and "comun" in plain


def real_home(html: str, home: str, town: str) -> str:
    """Old addresses lead to the new one (comune.gesturi.vs.it is now comune.gesturi.su.it): the one that its links use."""
    count: dict = {}
    for h in _hrefs(html):
        u = urlparse(h)
        host = (u.hostname or "").lower()
        if re.match(r"(?:www\.)?(?:comune|[a-z-]+\.(?:gov\.)?it$)", host) and _slug(town) in re.sub(r"[^a-z]", "", host):
            count[host] = count.get(host, 0) + 1
    best = max(count, key=count.get) if count else ""
    return f"https://{best}" if best and best.removeprefix("www.") != _host(home) and count[best] >= 10 else home


def find_listing(html: str, home: str) -> list:
    """Events pages linked from the home page, the shortest address first."""
    out = []
    for h in _hrefs(html):
        full = urljoin(home + "/", h).split("?")[0]
        if _host(full) == _host(home) and _LISTING_RE.search(urlparse(full).path) and full not in out:
            out.append(full)
    return sorted(out, key=len)


def event_links(html: str, listing: str) -> list:
    """Pages of the single events linked from the events page: /it/eventi/<name>, /vivere-il-comune/eventi/<name>, .../evento/71"""
    out = []
    own = re.sub(r"/index\.html?$", "", urlparse(listing).path).rstrip("/")
    for h in _hrefs(html):
        full = urljoin(listing, h)
        u = urlparse(full)
        path = re.sub(r"/index\.html?$", "", u.path).rstrip("/")
        if _host(full) != _host(listing) or path == own or _LISTING_RE.search(path):
            continue
        parts = path.split("/")
        under = path.startswith(own + "/") or bool(re.search(r"/(?:eventi|events|evento|event|dettaglio-evento)/[^/]+(?:/[^/]+)?$", path, re.I))
        if not under or len(parts) < 2 or any(_NOT_EVENT.match(p) for p in parts[-2:]) or re.search(r"\.(?:pdf|jpe?g|png|ics|xml)$", path, re.I):
            continue
        clean = f"{u.scheme}://{u.netloc}{path}"
        if clean not in out:
            out.append(clean)
    return out


# Many towns leave the events page empty and announce everything among the news of the home page
_EVENT_WORDS = re.compile(r"\bfest(?:a|e|ival|eggiament\w*)\b|\bsagr[ae]\b|befan|epifani|carneval|carrasc|carrase|concert|spettacol|\bmostr[ae]\b|teatr|"
                          r"sant.?anton|san.?sebastian|fal[oò]\b|fuoch|fogaron|fogadon|tombol|presep|mercatin|rassegna|presentazione del? .{0,12}libr|"
                          r"\bcor[oi]\b|cinema|proiezion|processione|palio|sartigl|maschere|mamuthon|tuffo|trekking|escursion|capodanno|natal[ei]|"
                          r"laborator|degustazion|cantine aperte|passeggiat|balli? |raduno|\bfiera\b|estate|primavera|autunno in", re.I)
_NOTICES_RE = re.compile(NOTICES + r"|graduatori|concorso|progetto|affidament|lavori|tariff|\btari\b|\bimu\b|esito|gara\b|appalt|albo|trasparen", re.I)


def news_links(html: str, home: str) -> list:
    """News of the home page that announce something to go to, from the words of the title."""
    out = []
    for h, inner in re.findall(r"""<a\b[^>]*?href\s*=\s*["']([^"'#][^"']*)["'][^>]*>([\s\S]{0,1500}?)</a>""", html or "", re.I):
        full = urljoin(home + "/", unescape(h).strip()).split("#")[0]
        u = urlparse(full)
        if _host(full) != _host(home) or _LISTING_RE.search(u.path) or re.search(r"allegato|\.(?:pdf|jpe?g|png|docx?|zip|ics|xml)$", u.path, re.I):
            continue
        # "mostra_news.php?id=461" is not an exhibition
        slug = "" if ".php" in u.path else re.sub(r"[-_/+.]|%20", " ", "/".join(u.path.split("/")[-2:]))
        title = re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", inner))).strip()
        # menu entries ("Natale", "Teatro comunale") are short: a news title is not
        if max(len(title.split()), len(slug.split())) < 4:
            continue
        text = f"{title} {slug}"
        if _EVENT_WORDS.search(text) and not _NOTICES_RE.search(text) and full not in out:
            out.append(full)
    return out


_MONTHS = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"]
_DAYS = ["lun", "mar", "mer", "gio", "ven", "sab", "dom"]
_FULL_DATE = re.compile(r"\b(\d{1,2})[°º]?\s*(?:[/.\-]\s?(\d{1,2})\s?[/.\-]|(" + "|".join(m[:3] for m in _MONTHS) + r")[a-z]*\.?,?)\s*(20\d\d)\b"
                        r"|\b(20\d\d)-(\d{2})-(\d{2})\b", re.I)


def full_dates(text: str) -> list:
    """The dates written with their year."""
    out = []
    for d, m, name, y, y2, m2, d2 in _FULL_DATE.findall(text or ""):
        try:
            month = int(m or m2 or 0) or [x[:3] for x in _MONTHS].index(name.lower()[:3]) + 1
            out.append(datetime(int(y or y2), month, int(d or d2)).date())
        except ValueError:
            continue
    return out


def worth_reading(text: str, today) -> bool:
    """False when the page is surely about the past: no need to ask the AI. Town sites keep the events of years."""
    if re.search(r"evento (?:terminato|concluso|passato|scaduto)", text or "", re.I):
        return False
    dates = full_dates(text)
    if not dates or max(dates) >= today:
        return True
    # only past dates with the year (the day of publication, perhaps): is a near day written without the year?
    if max(dates) < today - timedelta(days=120):
        return False
    near = {((today + timedelta(days=i)).day, (today + timedelta(days=i)).month) for i in range(120)}
    low = (text or "").lower()
    return any((int(d), [x[:3] for x in _MONTHS].index(m[:3]) + 1) in near
               for d, m in re.findall(r"\b(\d{1,2})[°º]?\s+(" + "|".join(_MONTHS) + r")\b(?!\s+20\d\d)", low))


def year_is_sure(text: str, start, today) -> bool:
    """The page doesn't always write the year ("17 gennaio" can be of two years ago). It is sure when the year is written next to
    the day, or the day of the week fits, or the page was published in the last three months."""
    day, low = start.date(), (text or "").lower()
    if day in full_dates(text):
        return True
    week = re.findall(rf"\b(lun|mar|mer|gio|ven|sab|dom)[a-zì]*\.?,?\s+0?{day.day}[°º]?\s+{_MONTHS[day.month - 1][:3]}", low)
    if week:
        return _DAYS[day.weekday()] in week
    return any(today - timedelta(days=90) <= d < today for d in full_dates(text))


async def _find(town: str, http_get) -> dict:
    """Where this town lists its events: {"site", "listing"} (None when not found)."""
    for home in home_pages(town):
        html = await http_get(home)
        if not html or not await asyncio.to_thread(is_town_site, html, town):
            continue
        home = await asyncio.to_thread(real_home, html, home, town)
        tried = (await asyncio.to_thread(find_listing, html, home))[:3]
        for url in tried + [home + p for p in _COMMON_PATHS if home + p not in tried]:
            page = await http_get(url)
            if page and await asyncio.to_thread(event_links, page, url):
                return {"site": home, "listing": url}
        return {"site": home, "listing": tried[0] if tried else None}
    return {"site": None, "listing": None}


async def read_towns(db, moods: list, admin_id, skip: set, http_get, import_page, seen_lately) -> dict:
    """One round: look for some events pages, read some others. The state of each town is saved at once."""
    now = datetime.now(timezone.utc)
    known = {d["town"]: d async for d in db.comuni_web.find({}, {"_id": 0})}
    due = lambda v, **k: not v or now - datetime.fromisoformat(v) >= timedelta(**k)
    towns = [t for t in SITES if t not in skip]
    to_find = [t for t in towns if not known.get(t, {}).get("listing") and (
        known.get(t, {}).get("rules") != FIND_RULES or due(known[t].get("found_at"), days=FIND_AGAIN_DAYS))]
    gate = asyncio.Semaphore(5)

    async def find(town):
        async with gate:
            try:
                res = await asyncio.wait_for(_find(town, http_get), 150)
            except Exception as e:
                res = {"site": None, "listing": None, "error": type(e).__name__}
            known[town] = {**known.get(town, {}), "town": town, **res, "found_at": now.isoformat(), "rules": FIND_RULES}
            await db.comuni_web.update_one({"town": town}, {"$set": known[town]}, upsert=True)
    await asyncio.gather(*(find(t) for t in to_find[:FIND_PER_ROUND]))

    to_read = [t for t in towns if known.get(t, {}).get("site") and ("news" not in known[t] or due(known[t].get("read_at"), hours=READ_EVERY_HOURS))]
    to_read.sort(key=lambda t: known[t].get("read_at") or "")
    created = 0
    for town in to_read[:READ_PER_ROUND]:
        home, listing, added, new = known[town]["site"], known[town].get("listing"), 0, []
        page = await http_get(listing) if listing else ""
        links = await asyncio.to_thread(event_links, page, listing) if page else []
        front = await http_get(home)
        news = await asyncio.to_thread(news_links, front, home) if front else []
        src = {"name": f"Comune di {town}", "url": home, "base": home, "region_hint": town, "multi": True,
               "skip_re": NOTICES, "sure_year": True}
        for url in list(dict.fromkeys(news[:20] + links[:60])):
            if len(new) < PAGES_PER_TOWN and not await seen_lately(url):
                new.append(url)
        for url in new:
            try:
                added += await import_page(url, src, moods, admin_id)
            except Exception as e:
                log.warning(f"comuni_web {url}: {type(e).__name__} {e}")
        state = {"read_at": now.isoformat(), "links": len(links), "news": len(news), "new_pages": len(new), "added": added,
                 "added_total": known[town].get("added_total", 0) + added, "answers": bool(page or front)}
        await db.comuni_web.update_one({"town": town}, {"$set": state})
        created += added
    return {"created": created, "left": max(0, len(to_find) - FIND_PER_ROUND) + max(0, len(to_read) - READ_PER_ROUND)}


async def towns_report(db) -> dict:
    rows = await db.comuni_web.find({}, {"_id": 0}).sort("town", 1).to_list(400)
    return {"towns": len(SITES), "looked_at": len(rows), "with_events_page": sum(bool(r.get("listing")) for r in rows),
            "read": sum(bool(r.get("read_at")) for r in rows), "events_added": sum(r.get("added_total", 0) for r in rows), "rows": rows}


async def town_report(db, town: str) -> dict:
    from importer import LAST_READ, LAST_SKIP, _http_get
    town = next((t for t in SITES if t.lower() == town.lower()), None)
    row = town and await db.comuni_web.find_one({"town": town}, {"_id": 0})
    if not row:
        return {"error": "town not found, or not looked at yet"}
    url = row.get("listing") or row.get("site")
    home = row.get("site") or ""
    front = await _http_get(home) if home else ""
    html = await _http_get(url) if url else ""
    return {**row, "listing_chars": len(html or ""), "hrefs": list(dict.fromkeys(_hrefs(html)))[:150], "events": event_links(html, url or "")[:60],
            "news_links": news_links(front, home),
            "events_read": LAST_READ.get(f"Comune di {town}", []),
            "pages_skipped": [{"url": u, **w} for u, w in list(LAST_SKIP.items()) if url and _host(u) == _host(url)][-40:]}
