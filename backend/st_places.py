"""Single places taken from the Sardegna Turismo itineraries: they become stops in the AI itinerary.
Descriptions are our own short notes; details and photos stay on their site (link in "url").
Coordinates are approximate (used only to find what is near)."""

_ST = "https://www.sardegnaturismo.it/it/"

# (slug of the place page, name, town, lat, lon, slug of the itinerary, themes, our note)
_ROWS = [
    ('nuraghe-arrubiu', 'Nuraghe Arrubiu', 'Orroli', 39.66, 9.30, 'le-regge-della-protostoria-sarda', 'archeologia', 'Nuraghe raro, con cinque torri strette attorno a quella centrale.'),
    ('su-nuraxi', 'Su Nuraxi', 'Barumini', 39.706, 8.991, 'le-regge-della-protostoria-sarda', 'archeologia', "Il complesso nuragico più noto dell'isola, patrimonio UNESCO dal 1997."),
    ('santissima-trinita-di-saccargia', 'Santissima Trinità di Saccargia', 'Codrongianos', 40.671, 8.689, 'forme-e-colori-nel-romanico-settentrionale', 'arte, storia', 'Basilica romanica a fasce bianche e nere, di calcare e basalto.'),
    ('nostra-signora-del-regno', 'Nostra Signora del Regno', 'Ardara', 40.621, 8.811, 'forme-e-colori-nel-romanico-settentrionale', 'arte, storia', 'Chiesa romanica che custodisce un retablo alto 12 metri.'),
    ('santantioco-di-bisarcio', "Sant'Antioco di Bisarcio", 'Ozieri', 40.648, 8.893, 'forme-e-colori-nel-romanico-settentrionale', 'arte, storia', 'Chiesa romanica ricostruita nel XII secolo dopo un incendio.'),
    ('poglina-spiaggia-corallo', 'Poglina', 'Villanova Monteleone', 40.50, 8.36, 'il-fascino-misterioso-della-nurra', 'mare, natura', 'Promontorio sul mare con una torre spagnola del Cinquecento.'),
    ('porto-ferro', 'Porto Ferro', 'Sassari', 40.683, 8.205, 'il-fascino-misterioso-della-nurra', 'mare, natura', 'Baia di sabbia tra la Torre Bianca e la Torre Negra.'),
    ('argentiera', 'Argentiera', 'Sassari', 40.74, 8.15, 'il-fascino-misterioso-della-nurra', 'miniere, mare, arte', 'Ex borgo minerario sul mare, con un museo a cielo aperto.'),
    ('porto-torres', 'Porto Torres', 'Porto Torres', 40.837, 8.401, 'il-fascino-misterioso-della-nurra', 'archeologia, mare', 'Torre aragonese sul porto, accanto ai resti romani di Turris Libisonis.'),
    ('rena-bianca', 'Rena Bianca', 'Santa Teresa Gallura', 41.244, 9.188, 'dai-graniti-della-gallura-alle-torri-della-baronia', 'mare, natura', "Spiaggia da guardare dall'alto, dalla Torre di Longonsardo."),
    ('roccia-dellorso', "Roccia dell'Orso", 'Palau', 41.178, 9.417, 'dai-graniti-della-gallura-alle-torri-della-baronia', 'natura, panorami', 'Grande roccia di granito affacciata sul mare, simbolo di Palau.'),
    ('san-pantaleo', 'San Pantaleo', 'Olbia', 41.046, 9.467, 'dai-graniti-della-gallura-alle-torri-della-baronia', 'borghi, artigianato', 'Piccolo borgo vicino alla Costa Smeralda.'),
    ('porto-istana', 'Porto Istana', 'Olbia', 40.888, 9.615, 'dai-graniti-della-gallura-alle-torri-della-baronia', 'mare, natura', "Spiaggia tra graniti rosa, con Tavolara all'orizzonte."),
    ('la-caletta', 'La Caletta', 'Siniscola', 40.61, 9.75, 'dai-graniti-della-gallura-alle-torri-della-baronia', 'mare', 'Borgo di mare a nord del golfo di Orosei.'),
    ('modolo', 'Modolo', 'Modolo', 40.274, 8.53, 'la-strada-della-malvasia-di-bosa', 'borghi, vino', "Il comune più piccolo dell'isola, tra le vigne della Malvasia."),
    ('magomadas', 'Museo del Vino della Planargia', 'Magomadas', 40.264, 8.523, 'la-strada-della-malvasia-di-bosa', 'vino, tradizioni', 'Museo del vino in una casa parrocchiale del Settecento.'),
    ('tresnuraghes', 'Torri di Tresnuraghes', 'Tresnuraghes', 40.253, 8.519, 'la-strada-della-malvasia-di-bosa', 'mare, storia', 'Tre torri costiere costruite nel Cinquecento dalla Corona spagnola.'),
    ('flussio', 'Flussio', 'Flussio', 40.269, 8.539, 'la-strada-della-malvasia-di-bosa', 'artigianato, tradizioni', "Il paese dei cestini intrecciati con l'asfodelo."),
    ('tinnura', 'Murales di Tinnura', 'Tinnura', 40.269, 8.549, 'la-strada-della-malvasia-di-bosa', 'arte, borghi', "Paese-museo all'aperto, con murales e la fontana dello Zodiaco."),
    ('suni', 'Suni', 'Suni', 40.281, 8.55, 'la-strada-della-malvasia-di-bosa', 'archeologia, tradizioni', 'Parco archeologico con domus de Janas e due nuraghi.'),
    ('san-giovanni-di-sinis-0', 'San Giovanni di Sinis', 'Cabras', 39.885, 8.44, 'preziose-architetture-romaniche-delloristanese', 'arte, storia', 'Antica chiesa di origine bizantina, vicino a Tharros.'),
    ('santa-maria-assunta-duomo-di-oristano', 'Duomo di Oristano', 'Oristano', 39.903, 8.591, 'preziose-architetture-romaniche-delloristanese', 'arte, storia', 'Cattedrale dove convivono gotico, barocco e neoclassico.'),
    ('basilica-di-santa-giusta', 'Basilica di Santa Giusta', 'Santa Giusta', 39.879, 8.61, 'preziose-architetture-romaniche-delloristanese', 'arte, storia', 'Chiesa romanica con influssi pisani e una cripta sotterranea.'),
    ('san-gregorio-solarussa', 'San Gregorio Magno', 'Solarussa', 39.95, 8.67, 'preziose-architetture-romaniche-delloristanese', 'arte, campagna', 'Chiesa romanica di campagna in pietra di due colori.'),
    ('santa-sofia', 'Santa Sofia', 'San Vero Milis', 40.01, 8.60, 'preziose-architetture-romaniche-delloristanese', 'arte, storia', 'Chiesa la cui facciata mescola gotico, rinascimento e barocco.'),
    ('cittadella-dei-musei', 'Cittadella dei Musei', 'Cagliari', 39.222, 9.117, 'percorsi-darte-pittorica-cagliari', 'arte, musei', 'Il più grande complesso di musei della Sardegna.'),
    ('duomo-di-cagliari', 'Duomo di Cagliari', 'Cagliari', 39.219, 9.117, 'percorsi-darte-pittorica-cagliari', 'arte, storia', 'Cattedrale con un tesoro che comprende il Trittico di Clemente VII.'),
    ('biblioteca-universitaria-di-cagliari', 'Biblioteca Universitaria', 'Cagliari', 39.218, 9.116, 'percorsi-darte-pittorica-cagliari', 'arte, libri', 'Custodisce la collezione Piloni, con dipinti dal Cinquecento al Novecento.'),
    ('palazzo-civico-di-cagliari', 'Palazzo Civico', 'Cagliari', 39.215, 9.109, 'percorsi-darte-pittorica-cagliari', 'arte, storia', 'Il municipio, con arazzi fiamminghi e quadri di Figari e Marghinotti.'),
    ('museo-deleddiano', 'Museo Deleddiano', 'Nuoro', 40.323, 9.334, 'percorsi-deleddiani-nuoro', 'libri, musei', 'La casa natale di Grazia Deledda, museo dal 1983.'),
    ('ortobene', 'Monte Ortobene', 'Nuoro', 40.322, 9.371, 'percorsi-deleddiani-nuoro', 'natura, panorami', 'Il monte di Nuoro, con il Redentore in bronzo sulla cima.'),
    ('museo-nivola', 'Museo Nivola', 'Orani', 40.25, 9.178, 'costantino-nivola-un-ponte-tra-barbagia-e-america', 'arte, musei', 'La più grande raccolta di opere di Costantino Nivola, nel suo paese.'),
    ('piazza-satta-nuoro', 'Piazza Sebastiano Satta', 'Nuoro', 40.321, 9.331, 'costantino-nivola-un-ponte-tra-barbagia-e-america', 'arte, libri', 'Piazza di Nivola: massi di granito con piccoli bronzi del poeta Satta.'),
    ('necropoli-di-santandrea-priu', "Necropoli di Sant'Andrea Priu", 'Bonorva', 40.42, 8.85, 'domus-de-janas-dimore-leternita', 'archeologia', 'Domus de Janas con la Tomba del Capo, un labirinto di 18 stanze.'),
    ('necropoli-di-mandra-antine', 'Necropoli di Mandra Antine', 'Thiesi', 40.51, 8.68, 'domus-de-janas-dimore-leternita', 'archeologia, arte', 'Domus de Janas con rare pitture rosse, nere e gialle.'),
    ('necropoli-di-puttu-codinu', 'Necropoli di Puttu Codinu', 'Villanova Monteleone', 40.47, 8.53, 'domus-de-janas-dimore-leternita', 'archeologia', 'Nove domus de Janas, una scolpita come una casa.'),
    ('sincantu-necropoli-di-monte-siseri', "S'Incantu, Monte Siseri", 'Putifigari', 40.56, 8.49, 'domus-de-janas-dimore-leternita', 'archeologia, arte', 'Domus de Janas famosa per le architetture dipinte.'),
    ('necropoli-di-santu-pedru', 'Necropoli di Santu Pedru', 'Alghero', 40.60, 8.39, 'domus-de-janas-dimore-leternita', 'archeologia', 'Dieci domus de Janas nel tufo; una diventò chiesa nel VI secolo.'),
    ('necropoli-di-sa-figu', 'Necropoli di Sa Figu', 'Ittiri', 40.57, 8.57, 'domus-de-janas-dimore-leternita', 'archeologia', "Parco archeologico che racconta l'evoluzione delle domus de Janas."),
    ('necropoli-di-corona-moltana', 'Necropoli di Corona Moltana', 'Bonnanaro', 40.53, 8.77, 'domus-de-janas-dimore-leternita', 'archeologia', 'Cinque tombe preistoriche che hanno dato il nome alla cultura di Bonnanaro.'),
    ('santuario-di-santa-vittoria', 'Santuario di Santa Vittoria', 'Serri', 39.71, 9.12, 'dove-la-luna-si-riflette-sulle-sacre-acque', 'archeologia', 'Santuario nuragico su un altopiano di basalto.'),
    ('santuario-di-santanastasia', "Santuario di Sant'Anastasia", 'Sardara', 39.615, 8.82, 'dove-la-luna-si-riflette-sulle-sacre-acque', 'archeologia', "Santuario nuragico legato ai culti dell'acqua."),
    ('santuario-di-santa-cristina', 'Pozzo sacro di Santa Cristina', 'Paulilatino', 40.06, 8.73, 'dove-la-luna-si-riflette-sulle-sacre-acque', 'archeologia', 'Il tempio a pozzo nuragico meglio conservato.'),
    ('su-sirboni', 'Su Sirboni', 'Gairo', 39.77, 9.67, 'logliastra-piedi-di-torre-torre', 'mare, natura', 'Caletta nascosta della marina di Gairo.'),
    ('torre-di-bari', 'Torre di Barì', 'Bari Sardo', 39.835, 9.685, 'logliastra-piedi-di-torre-torre', 'mare, storia', 'Torre del Cinquecento che divide in due una lunga spiaggia.'),
    ('arbatax', 'Arbatax', 'Tortolì', 39.94, 9.70, 'logliastra-piedi-di-torre-torre', 'mare, musica', 'Il borgo delle rocce rosse e del blues.'),
    ('pedra-longa', 'Pedra Longa', 'Baunei', 40.02, 9.70, 'logliastra-piedi-di-torre-torre', 'natura, trekking, mare', 'Guglia di calcare che sale dritta dal mare.'),
    ('tonara', 'Tonara', 'Tonara', 40.025, 9.172, 'le-strade-del-torrone', 'sapori, borghi', 'Il paese che produce più torrone in Sardegna.'),
    ('desulo', 'Casa Montanaru', 'Desulo', 40.01, 9.23, 'le-strade-del-torrone', 'tradizioni, libri', 'Museo etnografico nella casa del poeta Antioco Casula.'),
    ('aritzo', 'Aritzo', 'Aritzo', 39.957, 9.197, 'le-strade-del-torrone', 'sapori, montagna', 'Paese a circa 800 metri, noto per il torrone e la carapigna, un sorbetto al limone.'),
    ('buggerru', 'Galleria Henry', 'Buggerru', 39.40, 8.40, 'miniere-abbandonate-e-villaggi-fantasma', 'miniere, storia', 'Galleria mineraria che si apre sul porto di Buggerru.'),
    ('masua-e-porto-flavia', 'Porto Flavia', 'Iglesias', 39.335, 8.41, 'miniere-abbandonate-e-villaggi-fantasma', 'miniere, mare, panorami', 'Porto minerario scavato nella scogliera, davanti al Pan di Zucchero.'),
    ('miniera-di-nebida', 'Miniera di Nebida', 'Iglesias', 39.31, 8.44, 'miniere-abbandonate-e-villaggi-fantasma', 'miniere, panorami', 'I resti della laveria La Marmora e del villaggio dei minatori.'),
    ('cattedrale-di-san-nicola', 'Cattedrale di San Nicola', 'Sassari', 40.726, 8.556, 'il-neoclassicismo-sassarese-tra-musica-e-preghiera', 'arte, storia', 'Il duomo di Sassari, nel cuore della città vecchia.'),
    ('santa-maria-di-betlem', 'Santa Maria di Betlem', 'Sassari', 40.727, 8.552, 'il-neoclassicismo-sassarese-tra-musica-e-preghiera', 'arte, tradizioni', 'Una delle chiese storiche di Sassari.'),
]

ST_PLACES = [
    {"id": f"st-{slug}", "name": name, "kind": "attraction", "city": town, "latitude": lat, "longitude": lon,
     "themes": themes, "description": note, "image_url": None, "source_name": "Sardegna Turismo",
     "source_url": f"{_ST}esplora/{slug}", "route_url": f"{_ST}itinerari/{route}"}
    for slug, name, town, lat, lon, route, themes, note in _ROWS
]

# The towns of six writers, from "Pagine di Sardegna" (Sardegna Turismo)
_WRITERS = [
    ("atzeni-cagliari", "La Cagliari di Sergio Atzeni", "Cagliari", 39.217, 9.114, "I quartieri di Cagliari raccontati in Bellas mariposas."),
    ("dessi-villacidro", "La Villacidro di Giuseppe Dessì", "Villacidro", 39.457, 8.741, "Il paese che ha ispirato Paese d'ombre."),
    ("murgia-cabras", "La Cabras di Michela Murgia", "Cabras", 39.930, 8.532, "Il paese del Sinis dove è ambientato L'incontro."),
    ("satta-nuoro", "La Nuoro di Salvatore Satta", "Nuoro", 40.321, 9.330, "Le strade e il Corso de Il giorno del giudizio."),
    ("deledda-galtelli", "La Galtellì di Grazia Deledda", "Galtellì", 40.386, 9.614, "Il borgo della Baronia legato a Canne al vento."),
    ("costa-aggius", "L'Aggius di Enrico Costa", "Aggius", 40.930, 9.064, "Il paese della Gallura de Il muto di Gallura."),
]
ST_PLACES += [
    {"id": f"st-{slug}", "name": name, "kind": "attraction", "city": town, "latitude": lat, "longitude": lon,
     "themes": "libri, borghi", "description": note, "image_url": None, "source_name": "Sardegna Turismo",
     "source_url": f"{_ST}pagine-di-sardegna", "route_url": f"{_ST}pagine-di-sardegna"}
    for slug, name, town, lat, lon, note in _WRITERS
]
