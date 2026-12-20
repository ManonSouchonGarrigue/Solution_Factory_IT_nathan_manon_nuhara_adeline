"""Construit le graphe du métro à partir des fichiers GTFS (version 2)."""
import csv
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from graphe import Graphe

RATP = "IDFM:Operator_100"
METRO = "1"


@dataclass(frozen=True)
class Quai:
    """Un sommet : une station sur une ligne donnée."""
    station_id: str
    nom: str
    ligne: str


def lire_csv(dossier, fichier):
    with open(Path(dossier) / fichier, encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def secondes(heure):
    h, m, s = map(int, heure.split(":"))
    return 3600 * h + 60 * m + s


def construire_graphe(dossier):
    # Lignes de métro : route_id -> nom de la ligne
    lignes = {}
    for ligne_csv in lire_csv(dossier, "routes.txt"):
        est_ratp = ligne_csv["agency_id"] == RATP
        est_metro = ligne_csv["route_type"] == METRO
        if est_ratp and est_metro:
            id_ligne = ligne_csv["route_id"]
            numero_ligne = ligne_csv["route_short_name"]
            lignes[id_ligne] = numero_ligne

    # Courses de métro : trip_id -> nom de la ligne
    courses = {}
    for course_csv in lire_csv(dossier, "trips.txt"):
        id_ligne = course_csv["route_id"]
        if id_ligne in lignes:
            id_course = course_csv["trip_id"]
            numero_ligne = lignes[id_ligne]
            courses[id_course] = numero_ligne

    # Arrêts de ces courses
    passages = defaultdict(list)
    for passage_csv in lire_csv(dossier, "stop_times.txt"):
        id_course = passage_csv["trip_id"]
        if id_course in courses:
            ordre_arret = int(passage_csv["stop_sequence"])
            arrivee = secondes(passage_csv["arrival_time"])
            depart = secondes(passage_csv["departure_time"])
            id_arret = passage_csv["stop_id"]
            passages[id_course].append((ordre_arret, arrivee, depart, id_arret))

    arrets = {s["stop_id"]: s for s in lire_csv(dossier, "stops.txt")}

    def quai(stop_id, ligne):
        arret = arrets[stop_id]
        id_station = arret["parent_station"] if arret["parent_station"] else stop_id
        nom_station = arret["stop_name"]
        return Quai(id_station, nom_station, ligne)

    # Durées observées entre deux arrêts consécutifs, dans le sens de la course
    durees = defaultdict(list)
    quais = {}  # (station_id, ligne) -> Quai, pour un seul nom par sommet
    for trip_id, arrets_course in passages.items():
        ligne = courses[trip_id]
        arrets_course.sort()
        suite = []
        for _, arrivee, depart, stop_id in arrets_course:
            q = quai(stop_id, ligne)
            q = quais.setdefault((q.station_id, ligne), q)
            suite.append((q, arrivee, depart))

        for i in range(len(suite) - 1):
            u, _, depart_u = suite[i]
            v, arrivee_v, _ = suite[i + 1]
            durees[(u, v)].append(arrivee_v - depart_u)

    # Graphe orienté
    graphe = Graphe(oriente=True)
    for (u, v), valeurs in durees.items():
        # Horaires arrondis à la minute : la moyenne est plus précise
        graphe.ajouter_arete(u, v, round(sum(valeurs) / len(valeurs)))


    par_station = defaultdict(list)
    for q in quais.values():
        par_station[q.station_id].append(q)
    for groupe in par_station.values():
        for u in groupe:
            for v in groupe:
                if u != v:
                    graphe.ajouter_arete(u, v, 0)
    return graphe


def est_fortement_connexe(graphe):
    if len(graphe) == 0:
        return False
    inverse = Graphe(oriente=True)
    for u in graphe:
        inverse.ajouter_sommet(u)
        for v in graphe.voisins(u):
            inverse.ajouter_arete(v, u)
    depart = next(iter(graphe))
    aller_ok = sum(1 for _ in graphe.parcours_profondeur(depart)) == len(graphe)
    retour_ok = sum(1 for _ in inverse.parcours_profondeur(depart)) == len(graphe)
    return aller_ok and retour_ok


if __name__ == "__main__":
    dossier_par_defaut = Path(__file__).resolve().parent.parent / "data"
    dossier = sys.argv[1] if len(sys.argv) > 1 else dossier_par_defaut

    g = construire_graphe(dossier)
    print("Sommets :", len(g))
    print("Lignes  :", sorted({q.ligne for q in g}))
    print("Fortement connexe :", est_fortement_connexe(g))
