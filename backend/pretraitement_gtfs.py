"""Prétraitement des données GTFS d'IDFM (Version 2 du projet).

Entrée : le dossier GTFS (routes.txt, trips.txt, stops.txt, stop_times.txt,
transfers.txt en option). Sortie : un petit fichier JSON (quelques centaines de Ko)
qui contient uniquement le métro et que le backend charge au démarrage.

Étapes (slide 17 de opendata_gtfs.pdf : routes -> trips -> stop_times -> stops) :
1. routes.txt     : on garde les lignes de métro (route_type = 1, nom 1 à 14, 3B, 7B).
2. trips.txt      : on garde les courses (trip_id) de ces lignes.
3. stop_times.txt : (675 Mo) lu en flux, ligne par ligne, sans tout charger. Pour
                    chaque course on récupère la suite des arrêts et des horaires.
4. stops.txt      : chaque quai (stop_id) est rattaché à sa station (parent_station),
                    qui donne le nom, les coordonnées et l'accessibilité.

Pourquoi une station apparaît plusieurs fois dans les données : il y a un QUAI
(stop_id) par ligne et par sens, et une course par horaire. On regroupe donc les quais
par station (même nom de station), et une station desservie par plusieurs lignes
devient plusieurs sommets « station + ligne » reliés par des correspondances
(voir modele.py).

Poids d'un tronçon A -> B : moyenne, sur toutes les courses de la ligne, de
(arrivée en B - départ de A). Les horaires GTFS sont à la minute près : la moyenne sur
des centaines de courses lisse cet arrondi mieux qu'une seule course.

Branchements (lignes 7, 13...) : on prend TOUTES les suites d'arrêts différentes, donc
chaque branche apparaît. Les terminus sont les premières et dernières stations des
courses.

Usage :
    python -m backend.pretraitement_gtfs --gtfs Version2_Version3/gtfs --sortie data/metro_v2.json
"""

import argparse
import csv
import json
import re
import sys
import time
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROUTE_TYPE_METRO = "1"
NOM_LIGNE_METRO = re.compile(r"^(\d{1,2})(B|bis)?$", re.IGNORECASE)


def normaliser(texte):
    """Clé de regroupement : minuscules, sans accents ni ponctuation."""
    t = unicodedata.normalize("NFD", texte.casefold())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def en_secondes(hhmmss):
    """'25:01:00' -> 90060 (GTFS autorise les heures > 24 après minuit)."""
    h, m, s = hhmmss.strip().split(":")
    return int(h) * 3600 + int(m) * 60 + int(s)


def nom_ligne(short_name):
    m = NOM_LIGNE_METRO.match(short_name.strip())
    if not m:
        return None
    return m.group(1) + ("bis" if m.group(2) else "")


def lire_csv(chemin):
    # utf-8-sig : enlève le BOM éventuel au début des fichiers IDFM
    with open(chemin, encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def log(msg):
    print(msg, file=sys.stderr, flush=True)


def charger_lignes_metro(dossier):
    lignes = {}
    for r in lire_csv(dossier / "routes.txt"):
        if r.get("route_type", "").strip() != ROUTE_TYPE_METRO:
            continue
        nom = nom_ligne(r.get("route_short_name", ""))
        if nom is None:
            continue  # Orlyval, funiculaire, etc. : hors métro
        lignes[r["route_id"]] = {
            "nom": nom,
            "route_id": r["route_id"],
            "nom_long": r.get("route_long_name", ""),
            "couleur": "#" + (r.get("route_color") or "888888").strip("#"),
            "couleur_texte": "#" + (r.get("route_text_color") or "FFFFFF").strip("#"),
        }
    return lignes


def charger_courses(dossier, lignes):
    courses = {}
    for r in lire_csv(dossier / "trips.txt"):
        if r["route_id"] in lignes:
            courses[r["trip_id"]] = lignes[r["route_id"]]["nom"]
    return courses


def charger_horaires(dossier, courses):
    """Lecture en flux de stop_times.txt : on ne garde que les courses de métro."""
    arrets = defaultdict(list)
    debut = time.time()
    for i, r in enumerate(lire_csv(dossier / "stop_times.txt")):
        if i and i % 2_000_000 == 0:
            log(f"  stop_times : {i:,} lignes lues ({time.time() - debut:.0f} s)")
        trip = r["trip_id"]
        if trip in courses:
            arrets[trip].append((
                int(r["stop_sequence"]),
                r["stop_id"],
                en_secondes(r["arrival_time"]),
                en_secondes(r["departure_time"]),
            ))
    return arrets


def charger_arrets(dossier):
    return {r["stop_id"]: r for r in lire_csv(dossier / "stops.txt")}


def station_du_quai(stop_id, arrets):
    """Remonte du quai à sa station (parent_station), si elle existe."""
    quai = arrets.get(stop_id)
    if quai is None:
        return None
    parent = (quai.get("parent_station") or "").strip()
    return arrets.get(parent, quai)


def accessible(arret):
    """wheelchair_boarding : 1 = accessible, 2 = non accessible, 0/vide = inconnu."""
    val = (arret.get("wheelchair_boarding") or "").strip()
    return {"1": True, "2": False}.get(val)


def construire(dossier, transferts=True):
    dossier = Path(dossier)
    log("1/4 routes.txt")
    lignes = charger_lignes_metro(dossier)
    log(f"    {len(lignes)} lignes de métro : {sorted(l['nom'] for l in lignes.values())}")
    log("2/4 trips.txt")
    courses = charger_courses(dossier, lignes)
    log(f"    {len(courses):,} courses de métro")
    log("3/4 stop_times.txt (le plus long)")
    horaires = charger_horaires(dossier, courses)
    log("4/4 stops.txt")
    arrets = charger_arrets(dossier)

    stations = {}                 # clé -> infos de la station
    quai_vers_station = {}        # stop_id -> clé de station
    lignes_station = defaultdict(set)

    def cle_station(stop_id):
        if stop_id in quai_vers_station:
            return quai_vers_station[stop_id]
        st = station_du_quai(stop_id, arrets)
        if st is None:
            return None
        cle = normaliser(st["stop_name"])
        if cle not in stations:
            stations[cle] = {
                "id": cle,
                "nom": st["stop_name"],
                "lat": float(st["stop_lat"]),
                "lon": float(st["stop_lon"]),
                "accessible": accessible(st),
                "ids_gtfs": [],
            }
        if st["stop_id"] not in stations[cle]["ids_gtfs"]:
            stations[cle]["ids_gtfs"].append(st["stop_id"])
        quai_vers_station[stop_id] = cle
        return cle

    durees = defaultdict(list)       # (ligne, A, B) -> liste de durées en s
    directions = defaultdict(set)    # (ligne, A, B) -> terminus atteints
    fins = defaultdict(Counter)      # ligne -> nombre de courses finissant à chaque station
    motifs = defaultdict(set)        # ligne -> suites d'arrêts distinctes
    quais_ligne = defaultdict(set)   # stop_id -> lignes (pour transfers.txt)

    for trip, liste in horaires.items():
        ligne = courses[trip]
        liste.sort()
        suite = []
        for _, stop_id, arr, dep in liste:
            cle = cle_station(stop_id)
            if cle is None:
                continue
            quais_ligne[stop_id].add(ligne)
            lignes_station[cle].add(ligne)
            if suite and suite[-1][0] == cle:
                continue  # même station deux fois de suite : on ignore
            suite.append((cle, arr, dep))
        if len(suite) < 2:
            continue
        fin = suite[-1][0]
        fins[ligne][fin] += 1
        motifs[ligne].add(tuple(s[0] for s in suite))
        for (a, _, dep_a), (b, arr_b, _) in zip(suite, suite[1:]):
            d = arr_b - dep_a
            if d >= 0:
                durees[(ligne, a, b)].append(d)
                directions[(ligne, a, b)].add(fin)

    # Tronçons non orientés : on fusionne A->B et B->A d'une même ligne
    troncons = {}
    for (ligne, a, b), liste in durees.items():
        u, v = sorted((a, b))
        cle = (ligne, u, v)
        t = troncons.setdefault(cle, {"ligne": ligne, "a": u, "b": v,
                                      "_durees": [], "directions": {}})
        t["_durees"].extend(liste)
        sens = f"{a}>{b}"
        t["directions"][sens] = sorted(stations[x]["nom"] for x in directions[(ligne, a, b)])
    sortie_troncons = []
    for t in troncons.values():
        moyenne = sum(t["_durees"]) / len(t["_durees"])
        sortie_troncons.append({
            "ligne": t["ligne"], "a": t["a"], "b": t["b"],
            "duree": max(1, round(moyenne)),  # jamais 0 s entre deux stations
            "nb_mesures": len(t["_durees"]),
            "directions": t["directions"],
        })
    sortie_troncons.sort(key=lambda t: (cle_tri_ligne(t["ligne"]), t["a"], t["b"]))

    for cle, ls in lignes_station.items():
        stations[cle]["lignes"] = sorted(ls, key=cle_tri_ligne)

    # Accessibilité : IDFM la renseigne sur les QUAIS, pas sur la station parente.
    # Station accessible si tous ses quais de métro le sont, non accessible si un
    # quai ne l'est pas, inconnue sinon.
    def resume(e):
        return True if e == {True} else False if False in e else None

    etats = defaultdict(set)
    etats_ligne = defaultdict(lambda: defaultdict(set))
    for stop_id, cle in quai_vers_station.items():
        acc = accessible(arrets[stop_id])
        etats[cle].add(acc)
        for ligne in quais_ligne.get(stop_id, ()):
            etats_ligne[cle][ligne].add(acc)
    for cle, e in etats.items():
        if stations[cle]["accessible"] is None:
            stations[cle]["accessible"] = resume(e)
        # lignes dont les quais sont accessibles dans cette station
        stations[cle]["lignes_accessibles"] = sorted(
            (l for l, el in etats_ligne[cle].items() if resume(el) is True), key=cle_tri_ligne)

    # Terminus : extrémités de la ligne (degré 1 dans le graphe de la ligne) et
    # stations où finissent au moins 25 % des courses (ex. boucle de la 7bis).
    # Les autres fins de course sont des terminus partiels (ex. Gare de Lyon sur la 1).
    degre = defaultdict(Counter)
    for (ligne, a, b) in {(l, *sorted((a, b))) for (l, a, b) in durees}:
        degre[ligne][a] += 1
        degre[ligne][b] += 1
    terminus, terminus_partiels = {}, {}
    for ligne, compte in fins.items():
        total = sum(compte.values())
        principaux = {s for s, n in degre[ligne].items() if n == 1}
        principaux |= {s for s, n in compte.items() if n >= 0.25 * total}
        terminus[ligne] = sorted(principaux)
        terminus_partiels[ligne] = sorted(set(compte) - principaux)

    # Temps de correspondance minimaux (transfers.txt), utilisés en option
    correspondances = {}
    fichier_transferts = dossier / "transfers.txt"
    if transferts and fichier_transferts.exists():
        for r in lire_csv(fichier_transferts):
            a, b = r.get("from_stop_id"), r.get("to_stop_id")
            if a not in quais_ligne or b not in quais_ligne:
                continue
            sa, sb = quai_vers_station[a], quai_vers_station[b]
            if sa != sb:
                continue
            try:
                t = int(float(r.get("min_transfer_time") or 0))
            except ValueError:
                continue
            for la in quais_ligne[a]:
                for lb in quais_ligne[b]:
                    if la == lb:
                        continue
                    k = (sa, *sorted((la, lb), key=cle_tri_ligne))
                    correspondances[k] = min(t, correspondances.get(k, t))

    infos_lignes = {}
    for l in lignes.values():
        nom = l["nom"]
        if nom in infos_lignes:
            continue
        infos_lignes[nom] = {
            "nom": nom,
            "nom_long": l["nom_long"],
            "couleur": l["couleur"],
            "couleur_texte": l["couleur_texte"],
            "terminus": terminus.get(nom, []),
            "terminus_partiels": terminus_partiels.get(nom, []),
            "nb_branches": len(motifs[nom]),
        }

    return {
        "meta": {
            "source": "GTFS Île-de-France Mobilités",
            "version_projet": 2,
            "genere_le": time.strftime("%Y-%m-%d %H:%M"),
            "nb_stations": len(stations),
            "nb_troncons": len(sortie_troncons),
            "nb_lignes": len(infos_lignes),
        },
        "lignes": dict(sorted(infos_lignes.items(), key=lambda kv: cle_tri_ligne(kv[0]))),
        "stations": dict(sorted(stations.items())),
        "troncons": sortie_troncons,
        "correspondances": [
            {"station": s, "ligne_a": la, "ligne_b": lb, "duree_min": t}
            for (s, la, lb), t in sorted(correspondances.items())
        ],
    }


def cle_tri_ligne(nom):
    m = re.match(r"(\d+)(bis)?", nom)
    return (int(m.group(1)), 1 if m.group(2) else 0) if m else (999, 0)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--gtfs", required=True, help="dossier contenant les fichiers GTFS")
    p.add_argument("--sortie", default="data/metro_v2.json")
    args = p.parse_args(argv)
    debut = time.time()
    donnees = construire(args.gtfs)
    sortie = Path(args.sortie)
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(json.dumps(donnees, ensure_ascii=False, indent=1), encoding="utf-8")
    m = donnees["meta"]
    log(f"OK en {time.time() - debut:.0f} s : {m['nb_lignes']} lignes, "
        f"{m['nb_stations']} stations, {m['nb_troncons']} tronçons -> {sortie}")


if __name__ == "__main__":
    main()
