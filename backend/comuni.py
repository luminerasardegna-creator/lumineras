"""The 377 comuni of Sardinia by province (the 8 of the 2025 reform), with the position of the town.

Positions: opendatasicilia/comuni-italiani (CC BY 4.0)."""

_ROWS = {
    "oristano": """Abbasanta 40.127 8.818|Aidomaggiore 40.171 8.857|Albagiara 39.788 8.862|Ales 39.768 8.816|Allai 39.957 8.863|Arborea 39.774 8.582|
Ardauli 40.085 8.912|Assolo 39.81 8.918|Asuni 39.872 8.946|Baradili 39.721 8.897|Baratili San Pietro 39.993 8.556|Baressa 39.713 8.875|
Bauladu 40.021 8.672|Bidonì 40.113 8.936|Bonarcado 40.096 8.657|Boroneddu 40.113 8.871|Bosa 40.297 8.499|Busachi 40.033 8.897|
Cabras 39.93 8.532|Cuglieri 40.188 8.567|Curcuris 39.746 8.831|Flussio 40.267 8.54|Fordongianus 39.995 8.81|Ghilarza 40.12 8.835|
Gonnoscodina 39.7 8.836|Gonnosnò 39.761 8.872|Gonnostramatza 39.681 8.834|Laconi 39.853 9.05|Magomadas 40.265 8.523|Marrubiu 39.752 8.637|
Masullas 39.7 8.783|Milis 40.05 8.637|Modolo 40.275 8.529|Mogorella 39.865 8.858|Mogoro 39.685 8.777|Montresta 40.374 8.5|
Morgongiori 39.747 8.77|Narbolia 40.048 8.575|Neoneli 40.065 8.947|Norbello 40.135 8.832|Nughedu Santa Vittoria 40.102 8.954|Nurachi 39.973 8.54|
Nureci 39.823 8.974|Ollastra 39.951 8.734|Oristano 40.027 8.68|Palmas Arborea 39.877 8.643|Pau 39.792 8.802|Paulilatino 40.084 8.764|
Pompu 39.725 8.795|Riola Sardo 39.994 8.539|Ruinas 39.907 8.898|Sagama 40.262 8.578|Samugheo 39.946 8.941|San Nicolò d'Arcidano 39.683 8.647|
San Vero Milis 40.015 8.598|Santa Giusta 39.878 8.61|Santu Lussurgiu 40.142 8.651|Scano di Montiferro 40.216 8.584|Sedilo 40.173 8.919|
Seneghe 40.082 8.616|Senis 39.824 8.94|Sennariolo 40.213 8.555|Siamaggiore 39.95 8.636|Siamanna 39.921 8.761|Siapiccia 39.928 8.762|
Simala 39.722 8.827|Simaxis 39.93 8.692|Sini 39.754 8.904|Siris 39.713 8.775|Soddì 40.13 8.878|Solarussa 39.956 8.672|Sorradile 40.106 8.933|
Suni 40.281 8.549|Tadasuni 40.11 8.884|Terralba 39.72 8.636|Tinnura 40.269 8.548|Tramatza 40.004 8.65|Tresnuraghes 40.252 8.52|
Ulà Tirso 40.046 8.904|Uras 39.701 8.7|Usellus 39.81 8.851|Villa Sant'Antonio 39.859 8.902|Villa Verde 39.795 8.821|
Villanova Truschedu 39.989 8.752|Villaurbana 39.886 8.777|Zeddiani 39.99 8.595|Zerfaliu 39.959 8.709""",
    "gallura": """Aggius 40.929 9.065|Aglientu 41.08 9.113|Alà dei Sardi 40.65 9.328|Arzachena 41.08 9.388|Badesi 40.965 8.884|Berchidda 40.784 9.165|
Bortigiadas 40.891 9.043|Buddusò 40.578 9.258|Budoni 40.708 9.699|Calangianus 40.92 9.195|Golfo Aranci 41.006 9.615|La Maddalena 41.213 9.407|
Loiri Porto San Paolo 40.876 9.629|Luogosanto 41.055 9.204|Luras 40.935 9.175|Monti 40.806 9.326|Olbia 40.923 9.503|Oschiri 40.72 9.101|
Padru 40.766 9.52|Palau 41.181 9.382|San Teodoro 40.771 9.674|Sant'Antonio di Gallura 40.992 9.301|Santa Teresa Gallura 41.241 9.189|
Telti 40.876 9.353|Tempio Pausania 40.897 9.104|Trinità d'Agultu e Vignola 40.984 8.916""",
    "sassari": """Alghero 40.56 8.315|Anela 40.442 9.057|Ardara 40.622 8.81|Banari 40.573 8.697|Benetutti 40.456 9.169|Bessude 40.554 8.73|Bonnanaro 40.533 8.764|
Bono 40.417 9.03|Bonorva 40.419 8.768|Borutta 40.522 8.744|Bottidda 40.391 9.009|Bultei 40.456 9.064|Bulzi 40.847 8.83|Burgos 40.39 8.995|
Cargeghe 40.669 8.615|Castelsardo 40.91 8.718|Cheremule 40.506 8.725|Chiaramonti 40.749 8.819|Codrongianos 40.657 8.68|Cossoine 40.431 8.715|
Erula 40.791 8.942|Esporlatu 40.387 8.99|Florinas 40.65 8.665|Giave 40.452 8.752|Illorai 40.354 9.001|Ittireddu 40.544 8.902|
Ittiri 40.593 8.568|Laerru 40.817 8.835|Mara 40.41 8.639|Martis 40.779 8.808|Monteleone Rocca Doria 40.472 8.56|Mores 40.548 8.831|
Muros 40.678 8.617|Nughedu San Nicolò 40.557 9.021|Nule 40.462 9.19|Nulvi 40.784 8.744|Olmedo 40.652 8.38|Osilo 40.744 8.671|Ossi 40.675 8.592|
Ozieri 40.586 9.001|Padria 40.396 8.63|Pattada 40.582 9.113|Perfugas 40.833 8.883|Ploaghe 40.664 8.742|Porto Torres 40.834 8.403|
Pozzomaggiore 40.399 8.66|Putifigari 40.562 8.461|Romana 40.484 8.587|Santa Maria Coghinas 40.904 8.869|Sassari 40.778 8.922|Sedini 40.852 8.816|
Semestene 40.398 8.725|Sennori 40.789 8.592|Siligo 40.576 8.727|Sorso 40.797 8.578|Stintino 40.939 8.226|Tergu 40.867 8.717|Thiesi 40.525 8.716|
Tissi 40.678 8.563|Torralba 40.513 8.765|Tula 40.732 8.984|Uri 40.639 8.485|Usini 40.664 8.541|Valledoria 40.928 8.825|Viddalba 40.917 8.894|
Villanova Monteleone 40.504 8.471""",
    "medio-campidano": """Arbus 39.526 8.598|Barumini 39.702 9.003|Collinas 39.641 8.84|Furtei 39.562 8.945|Genuri 39.744 8.923|Gesturi 39.74 9.024|
Gonnosfanadiga 39.496 8.662|Guspini 39.541 8.633|Las Plassas 39.68 8.985|Lunamatrona 39.651 8.899|Pabillonis 39.591 8.721|
Pauli Arbarei 39.661 8.922|Samassi 39.481 8.908|San Gavino Monreale 39.551 8.792|Sanluri 39.563 8.899|Sardara 39.616 8.821|Segariu 39.564 8.982|
Serramanna 39.424 8.923|Serrenti 39.493 8.975|Setzu 39.723 8.939|Siddi 39.672 8.888|Tuili 39.714 8.96|Turri 39.705 8.917|
Ussaramanna 39.693 8.908|Villacidro 39.457 8.737|Villamar 39.618 8.959|Villanovaforru 39.632 8.869|Villanovafranca 39.645 9.001""",
    "nuoro": """Seulo 39.87 9.236|Aritzo 39.957 9.197|Atzara 39.992 9.076|Austis 40.071 9.088|Belvì 39.963 9.185|Birori 40.265 8.817|Bitti 40.479 9.384|Bolotana 40.326 8.961|
Borore 40.217 8.804|Bortigali 40.283 8.836|Desulo 40.011 9.228|Dorgali 40.293 9.589|Dualchi 40.229 8.896|Fonni 40.119 9.252|Gadoni 39.913 9.186|
Galtellì 40.387 9.614|Gavoi 40.162 9.195|Irgoli 40.409 9.63|Lei 40.304 8.918|Loculi 40.407 9.611|Lodine 40.148 9.218|Lodè 40.591 9.54|
Lula 40.47 9.486|Macomer 40.265 8.781|Mamoiada 40.216 9.28|Meana Sardo 39.944 9.072|Noragugume 40.225 8.921|Nuoro 40.128 9.342|
Oliena 40.272 9.403|Ollolai 40.169 9.178|Olzai 40.183 9.148|Onanì 40.485 9.441|Onifai 40.407 9.651|Oniferi 40.272 9.17|Orani 40.248 9.183|
Orgosolo 40.205 9.355|Orosei 40.379 9.695|Orotelli 40.306 9.113|Ortueri 40.036 8.987|Orune 40.408 9.37|Osidda 40.524 9.219|Ottana 40.233 9.045|
Ovodda 40.096 9.162|Posada 40.632 9.716|Sarule 40.229 9.167|Silanus 40.289 8.89|Sindia 40.296 8.656|Siniscola 40.572 9.692|Sorgono 40.026 9.102|
Teti 40.096 9.118|Tiana 40.068 9.147|Tonara 40.025 9.173|Torpè 40.628 9.677""",
    "cagliari": """Armungia 39.522 9.382|Assemini 39.292 9.002|Ballao 39.55 9.362|Barrali 39.475 9.101|Burcei 39.343 9.36|Cagliari 39.217 9.113|
Capoterra 39.175 8.972|Castiadas 39.236 9.501|Decimomannu 39.312 8.969|Decimoputzu 39.335 8.915|Dolianova 39.378 9.179|
Domus de Maria 38.944 8.864|Donori 39.432 9.127|Elmas 39.268 9.05|Escalaplano 39.627 9.357|Escolca 39.698 9.122|Esterzili 39.779 9.285|
Genoni 39.795 9.008|Gergei 39.7 9.1|Gesico 39.616 9.106|Goni 39.578 9.286|Guamaggiore 39.569 9.074|Guasila 39.562 9.045|Isili 39.74 9.109|
Mandas 39.656 9.13|Maracalagonis 39.285 9.229|Monastir 39.385 9.045|Monserrato 39.26 9.146|Muravera 39.421 9.574|Nuragus 39.776 9.038|
Nurallao 39.79 9.081|Nuraminis 39.443 9.015|Nurri 39.712 9.23|Orroli 39.694 9.25|Ortacesus 39.539 9.084|Pimentel 39.486 9.066|Pula 39.007 9.002|
Quartu Sant'Elena 39.24 9.188|Quartucciu 39.254 9.179|Sadali 39.813 9.272|Samatzai 39.483 9.035|San Basilio 39.537 9.198|
San Nicolò Gerrei 39.497 9.307|San Sperate 39.359 9.007|San Vito 39.443 9.541|Sant'Andrea Frius 39.478 9.17|Sarroch 39.067 9.009|
Selargius 39.257 9.168|Selegas 39.568 9.104|Senorbì 39.535 9.13|Serdiana 39.374 9.159|Serri 39.702 9.144|Sestu 39.294 9.093|
Settimo San Pietro 39.292 9.185|Siliqua 39.3 8.809|Silius 39.517 9.294|Sinnai 39.304 9.204|Siurgus Donigala 39.6 9.189|
Soleminis 39.348 9.182|Suelli 39.563 9.132|Ussana 39.395 9.073|Uta 39.291 8.954|Vallermosa 39.364 8.796|Villa San Pietro 39.034 8.995|
Villanova Tulo 39.78 9.213|Villaputzu 39.441 9.574|Villasalto 39.492 9.393|Villasimius 39.143 9.521|Villasor 39.38 8.943|
Villaspeciosa 39.312 8.925""",
    "ogliastra": """Arzana 39.919 9527.0|Bari Sardo 39.842 9.644|Baunei 40.032 9.663|Cardedu 39.797 9.625|Elini 39.9 9.531|Gairo 39.847 9.507|Girasole 39.952 9.662|
Ilbono 39.893 9.549|Jerzu 39.791 9.518|Lanusei 39.879 9.541|Loceri 39.857 9.582|Lotzorai 39.969 9.664|Osini 39.823 9.496|
Perdasdefogu 39.679 9.44|Seui 39.841 9.321|Talana 40.042 9.497|Tertenia 39.697 9.578|Tortolì 39.927 9.659|Triei 40.037 9.641|
Ulassai 39.811 9.499|Urzulei 40.093 9.508|Ussassai 39.811 9.395|Villagrande Strisaili 39.961 9.507""",
    "sulcis": """Buggerru 39.397 8.402|Calasetta 39.111 8.368|Carbonia 39.165 8.528|Carloforte 39.143 8.303|Domusnovas 39.325 8.649|Fluminimaggiore 39.439 8.498|
Giba 39.072 8.636|Gonnesa 39.267 8.472|Iglesias 39.313 8.534|Masainas 39.052 8.631|Musei 39.302 8.667|Narcao 39.168 8.675|Nuxis 39.153 8.738|
Perdaxius 39.161 8.611|Piscinas 39.074 8.666|Portoscuso 39.207 8.381|San Giovanni Suergiu 39.11 8.522|Sant'Anna Arresi 39.002 8.646|
Sant'Antioco 39.065 8.456|Santadi 39.092 8.716|Teulada 38.967 8.772|Tratalias 39.104 8.579|Villamassargia 39.276 8.64|Villaperuccio 39.112 8.67""",
}

# comune -> (province, latitude, longitude)
COMUNI_POS = {}
for _prov, _text in _ROWS.items():
    for _row in _text.replace("\n", "").split("|"):
        _name, _lat, _lon = _row.rsplit(" ", 2)
        COMUNI_POS[_name] = (_prov, float(_lat), float(_lon))
