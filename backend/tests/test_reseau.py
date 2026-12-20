"""Tests de bout en bout sur le petit GTFS de test : prétraitement, modèle et API."""

import json

import pytest

from backend.api import creer_app
from backend.modele import Reseau
from backend.pretraitement_gtfs import construire
from backend.tests.creer_fixture import DOSSIER, main as creer_fixture


@pytest.fixture(scope="module")
def donnees():
    creer_fixture()
    return construire(DOSSIER)


@pytest.fixture(scope="module")
def reseau(donnees):
    return Reseau(donnees)


@pytest.fixture(scope="module")
def client(donnees, tmp_path_factory):
    chemin = tmp_path_factory.mktemp("d") / "metro.json"
    chemin.write_text(json.dumps(donnees, ensure_ascii=False), encoding="utf-8")
    return creer_app(chemin).test_client()


def test_pretraitement(donnees):
    assert set(donnees["lignes"]) == {"1", "7"}  # bus et Orlyval ignorés
    assert donnees["meta"]["nb_stations"] == 8   # les 2 Châtelet fusionnés
    assert "arret-de-bus" not in donnees["stations"]
    chatelet = donnees["stations"]["chatelet"]
    assert chatelet["lignes"] == ["1", "7"]
    durees = {(t["ligne"], t["a"], t["b"]): t["duree"] for t in donnees["troncons"]}
    assert durees == {
        ("1", "alpha", "beta"): 120, ("1", "beta", "chatelet"): 130, ("1", "chatelet", "delta"): 180,
        ("7", "chatelet", "epsilon"): 240, ("7", "chatelet", "fourche"): 120,
        ("7", "fourche", "gamma"): 120, ("7", "fourche", "hotel"): 180,
    }
    assert donnees["lignes"]["7"]["terminus"] == ["epsilon", "gamma", "hotel"]
    assert donnees["lignes"]["1"]["terminus"] == ["alpha", "delta"]
    assert donnees["lignes"]["1"]["terminus_partiels"] == ["chatelet"]
    assert donnees["stations"]["beta"]["accessible"] is False
    assert donnees["correspondances"] == [
        {"station": "chatelet", "ligne_a": "1", "ligne_b": "7", "duree_min": 240}]


def test_itineraire_avec_correspondance(reseau):
    it = reseau.itineraire("Alpha", "gamma")
    assert it["trouve"] and it["duree_totale"] == 120 + 130 + 120 + 120
    assert it["correspondances"] == ["Châtelet"]
    e1, e2 = it["etapes"]
    assert (e1["ligne"], e1["direction"], e1["nb_arrets"]) == ("1", ["Delta"], 2)
    assert (e2["ligne"], e2["direction"], e2["nb_arrets"]) == ("7", ["Gamma"], 2)


def test_direction_ignore_terminus_partiel(reseau):
    it = reseau.itineraire("Delta", "Bêta")
    assert it["etapes"][0]["direction"] == ["Alpha"]  # pas « Châtelet »


def test_direction_sur_le_tronc_commun(reseau):
    it = reseau.itineraire("Epsilon", "Fourche")
    assert it["etapes"][0]["direction"] == ["Gamma", "Hôtel"]  # les deux branches


def test_options(reseau):
    reel = reseau.itineraire("Alpha", "Gamma", temps_correspondance_reels=True)
    assert reel["duree_totale"] == 490 + 240 and reel["duree_trajet_seul"] == 490
    assert not reseau.itineraire("Alpha", "Bêta", accessible=True)["trouve"]  # Bêta non accessible
    assert reseau.itineraire("Alpha", "Gamma", accessible=True)["trouve"]
    assert reseau.itineraire("chatelet", "Châtelet")["duree_totale"] == 0


def test_connexite_et_acpm(reseau):
    assert reseau.connexite()["connexe"]
    k, p = reseau.acpm("kruskal"), reseau.acpm("prim", "Alpha")
    assert k["poids_total"] == p["poids_total"] == 1090  # le réseau de test est déjà un arbre
    assert k["nb_aretes"] == 7 and k["est_un_arbre"]
    assert p["etapes"][0]["de"]["nom"] == "Alpha"


def test_api(client):
    assert client.get("/api/sante").json["ok"]
    assert len(client.get("/api/stations").json) == 8
    assert client.get("/api/stations/recherche?q=chat").json[0]["id"] == "chatelet"
    r = client.get("/api/itineraire?depart=alpha&arrivee=gamma").json
    assert r["duree_lisible"] == "8 min 10 s"
    assert client.get("/api/itineraire?depart=alpha&arrivee=zzz").status_code == 404
    assert client.get("/api/itineraire?depart=alpha").status_code == 400
    assert client.get("/api/connexite").json["connexe"]
    assert client.get("/api/acpm?algo=prim&depart=delta").json["poids_total"] == 1090
    assert len(client.get("/api/itineraires?depart=alpha&arrivee=gamma").json) >= 1
    assert client.get("/api/acpm?algo=bidule").status_code == 400


def test_sens_unique():
    """Boucle à sens unique (comme la 7bis) : A -> B -> C -> A seulement."""
    st = {k: {"id": k, "nom": k.upper(), "lat": 0, "lon": 0, "lignes": ["7bis"],
              "accessible": None, "lignes_accessibles": []} for k in "abc"}
    tr = [{"ligne": "7bis", "a": "a", "b": "b", "duree": 60, "directions": {"a>b": ["C"]}},
          {"ligne": "7bis", "a": "b", "b": "c", "duree": 60, "directions": {"b>c": ["C"]}},
          {"ligne": "7bis", "a": "a", "b": "c", "duree": 60, "directions": {"c>a": ["A"]}}]
    r = Reseau({"meta": {}, "lignes": {"7bis": {"terminus": ["a", "c"]}}, "stations": st,
                "troncons": tr})
    assert r.itineraire("b", "a")["duree_totale"] == 120  # b -> c -> a, pas b -> a
    assert r.itineraire("a", "b")["duree_totale"] == 60
    assert r.connexite()["connexe"]  # le graphe des stations, lui, n'est pas orienté


def test_demi_tour_sur_une_boucle():
    """Comme Pré-Saint-Gervais -> Place des Fêtes sur la 7bis : on monte vers X,
    on descend en D et on repart dans l'autre sens."""
    st = {k: {"id": k, "nom": k.upper(), "lat": 0, "lon": 0, "lignes": ["7bis"]} for k in "xdpq"}
    tr = [{"ligne": "7bis", "a": "d", "b": "x", "duree": 60, "directions": {"d>x": ["X"], "x>d": ["P"]}},
          {"ligne": "7bis", "a": "d", "b": "q", "duree": 60, "directions": {"d>q": ["P"]}},
          {"ligne": "7bis", "a": "p", "b": "q", "duree": 60, "directions": {"q>p": ["P"]}},
          {"ligne": "7bis", "a": "d", "b": "p", "duree": 60, "directions": {"p>d": ["X"]}}]
    r = Reseau({"meta": {}, "lignes": {"7bis": {"terminus": ["x", "p"]}}, "stations": st,
                "troncons": tr})
    it = r.itineraire("p", "q")  # p -> d (vers X), puis d -> q (vers P)
    assert [(e["depart"], e["arrivee"], e["direction"]) for e in it["etapes"]] == [
        ("P", "D", ["X"]), ("D", "Q", ["P"])]
    assert it["nb_correspondances"] == 1


def test_penalite_evite_les_allers_retours():
    """Deux lignes parallèles (comme 8 et 9) : sans pénalité, Dijkstra zigzague."""
    st = {k: {"id": k, "nom": k.upper(), "lat": 0, "lon": 0, "lignes": ["8", "9"]} for k in "abcd"}
    def t(l, a, b, d):
        return {"ligne": l, "a": a, "b": b, "duree": d, "directions": {f"{a}>{b}": [], f"{b}>{a}": []}}
    tr = [t("8", "a", "b", 60), t("8", "b", "c", 61), t("8", "c", "d", 60),
          t("9", "a", "b", 61), t("9", "b", "c", 60), t("9", "c", "d", 61)]
    r = Reseau({"meta": {}, "lignes": {}, "stations": st, "troncons": tr})
    assert r.itineraire("a", "d", penalite_correspondance=0)["nb_correspondances"] == 2
    it = r.itineraire("a", "d")
    assert it["nb_correspondances"] == 0 and it["duree_totale"] == 181
