"""Tests des algorithmes, comparés à des méthodes simples et sûres :
- Dijkstra contre Floyd-Warshall (chapitre 4), sur des graphes aléatoires ;
- Kruskal et Prim contre l'énumération de tous les arbres couvrants ;
- connexité contre le nombre de composantes attendu.
"""

import itertools
import random

import pytest

from backend.algorithmes.acpm import kruskal, prim, UnionFind
from backend.algorithmes.connexite import (composantes_connexes, parcours_largeur,
                                           parcours_profondeur, verifier_connexite)
from backend.algorithmes.plus_court_chemin import plus_court_chemin
from backend.graphe import Graphe


def graphe_aleatoire(n, p, graine, poids_max=20):
    rnd = random.Random(graine)
    g = Graphe()
    for i in range(n):
        g.ajouter_sommet(i)
    for i, j in itertools.combinations(range(n), 2):
        if rnd.random() < p:
            g.ajouter_arete(i, j, rnd.randint(0, poids_max))
    return g


def floyd_warshall(g):
    s = list(g.sommets())
    inf = float("inf")
    W = {(i, j): (0 if i == j else inf) for i in s for j in s}
    for u, v, p in g.aretes():
        W[u, v] = W[v, u] = min(W[u, v], p)
    for k in s:
        for i in s:
            for j in s:
                if W[i, k] + W[k, j] < W[i, j]:
                    W[i, j] = W[i, k] + W[k, j]
    return W


def longueur(g, chemin):
    return sum(g.poids(a, b) for a, b in zip(chemin, chemin[1:]))


@pytest.mark.parametrize("graine", range(30))
def test_dijkstra_egal_floyd_warshall(graine):
    g = graphe_aleatoire(12, 0.25, graine)
    W = floyd_warshall(g)
    for a in g.sommets():
        for b in g.sommets():
            d, chemin = plus_court_chemin(g, a, b)
            assert d == W[a, b]
            if chemin:
                assert chemin[0] == a and chemin[-1] == b
                assert longueur(g, chemin) == d


def test_dijkstra_exemple_cours():
    # Contre-exemple du cours, ici sans poids négatif : A-B 2, A-C 3, C-B 1
    g = Graphe()
    g.ajouter_arete("A", "B", 2)
    g.ajouter_arete("A", "C", 3)
    g.ajouter_arete("C", "B", 1)
    assert plus_court_chemin(g, "A", "C") == (3, ["A", "C"])
    assert plus_court_chemin(g, "C", "A") == (3, ["C", "A"])


def test_poids_negatif_refuse():
    with pytest.raises(ValueError):
        Graphe().ajouter_arete("A", "B", -1)


def poids_acpm_force_brute(g):
    n = len(g)
    aretes = list(g.aretes())
    meilleur = None
    for groupe in itertools.combinations(aretes, n - 1):
        uf = UnionFind(g.sommets())
        if all(uf.unir(u, v) for u, v, _ in groupe):
            p = sum(x[2] for x in groupe)
            meilleur = p if meilleur is None else min(meilleur, p)
    return meilleur


@pytest.mark.parametrize("graine", range(25))
def test_kruskal_et_prim_minimaux(graine):
    g = graphe_aleatoire(7, 0.5, graine)
    k, p = kruskal(g), prim(g)
    assert k["poids_total"] == p["poids_total"]
    if verifier_connexite(g)["connexe"]:
        assert k["est_un_arbre"] and k["nb_aretes"] == len(g) - 1
        assert k["poids_total"] == poids_acpm_force_brute(g)
    # les étapes forment bien un graphe sans cycle
    uf = UnionFind(g.sommets())
    assert all(uf.unir(e["de"], e["vers"]) for e in k["etapes"])
    assert k["etapes"][-1]["poids_cumule"] == k["poids_total"] if k["etapes"] else True


def test_foret_si_non_connexe():
    g = Graphe()
    g.ajouter_arete(1, 2, 5)
    g.ajouter_arete(3, 4, 1)
    for res in (kruskal(g), prim(g)):
        assert res["nb_composantes"] == 2 and not res["est_un_arbre"]
        assert res["poids_total"] == 6


def test_connexite():
    g = graphe_aleatoire(30, 0.0, 1)
    assert len(composantes_connexes(g)) == 30
    g.ajouter_arete(0, 1, 1)
    assert verifier_connexite(g)["nb_composantes"] == 29
    for i in range(29):
        g.ajouter_arete(i, i + 1, 1)
    res = verifier_connexite(g)
    assert res["connexe"] and res["nb_composantes"] == 1


def test_parcours_ordre_du_cours():
    # carré 1-2-3-4 avec la diagonale 1-3
    g = Graphe()
    for u, v in [(1, 2), (2, 3), (3, 4), (4, 1), (1, 3)]:
        g.ajouter_arete(u, v, 1)
    ordre_pl, peres_pl = parcours_largeur(g, 1)
    assert ordre_pl[0] == 1 and set(ordre_pl) == {1, 2, 3, 4}
    assert peres_pl[2] == peres_pl[3] == peres_pl[4] == 1  # tous voisins de 1
    ordre_pp, peres_pp = parcours_profondeur(g, 1)
    assert ordre_pp == [1, 2, 3, 4]  # on descend : 1 -> 2 -> 3 -> 4
    assert peres_pp == {1: None, 2: 1, 3: 2, 4: 3}
