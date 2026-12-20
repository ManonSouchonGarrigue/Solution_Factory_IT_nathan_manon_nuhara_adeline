"""Arbre couvrant de poids minimum (chapitre 2 du cours) : Kruskal et Prim.

Les deux algorithmes renvoient les ÉTAPES de construction (arêtes choisies dans
l'ordre), pour que l'interface montre l'arbre se construire progressivement.

Kruskal : trier toutes les arêtes par poids croissant, puis prendre la plus petite
qui ne crée pas de cycle. Le test de cycle se fait avec Union-Find (deux extrémités
dans le même groupe = cycle). Complexité O(E log E), dominée par le tri.
=> algorithme recommandé pour le métro, qui est un graphe CREUX.

Prim : faire grandir un seul arbre depuis une station, en ajoutant à chaque étape la
plus petite arête qui relie l'arbre à une station nouvelle. On regarde les voisins de
TOUT l'arbre, pas seulement du dernier sommet ajouté. Avec un tas : O(E log V).

Si le graphe n'est pas connexe, on obtient une forêt couvrante (un arbre par
composante) : Kruskal le gère naturellement, Prim est relancé sur chaque composante.
"""

from heapq import heappush, heappop
from itertools import count


class UnionFind:
    """Union-Find avec compression de chemin et union par rang :
    chaque opération coûte presque O(1) (fonction d'Ackermann inverse)."""

    def __init__(self, elements):
        self.parent = {e: e for e in elements}
        self.rang = {e: 0 for e in elements}

    def trouver(self, x):
        racine = x
        while self.parent[racine] != racine:
            racine = self.parent[racine]
        while self.parent[x] != racine:  # compression de chemin
            self.parent[x], x = racine, self.parent[x]
        return racine

    def unir(self, a, b):
        """Fusionne les groupes de a et b. Renvoie False s'ils étaient déjà ensemble
        (l'arête a-b créerait un cycle)."""
        ra, rb = self.trouver(a), self.trouver(b)
        if ra == rb:
            return False
        if self.rang[ra] < self.rang[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        if self.rang[ra] == self.rang[rb]:
            self.rang[ra] += 1
        return True


def _resultat(graphe, etapes, nb_rejetees, algo):
    poids_total = sum(e["poids"] for e in etapes)
    nb_composantes = len(graphe) - len(etapes)
    return {
        "algorithme": algo,
        "poids_total": poids_total,
        "nb_aretes": len(etapes),
        "nb_sommets": len(graphe),
        "est_un_arbre": nb_composantes == 1,  # n - 1 arêtes <=> connexe
        "nb_composantes": nb_composantes,
        "nb_aretes_rejetees": nb_rejetees,
        "etapes": etapes,
    }


def kruskal(graphe):
    aretes = sorted(graphe.aretes(), key=lambda a: (a[2], str(a[0]), str(a[1])))
    uf = UnionFind(graphe.sommets())
    etapes, rejetees = [], 0
    cumul = 0
    for u, v, p in aretes:
        if uf.unir(u, v):
            cumul += p
            etapes.append({"numero": len(etapes) + 1, "de": u, "vers": v,
                           "poids": p, "poids_cumule": cumul})
            if len(etapes) == len(graphe) - 1:
                break  # un arbre à n sommets a n - 1 arêtes : fini
        else:
            rejetees += 1  # les deux bouts sont déjà reliés : cycle
    return _resultat(graphe, etapes, rejetees, "kruskal")


def prim(graphe, depart=None):
    if len(graphe) == 0:
        return _resultat(graphe, [], 0, "prim")
    dans_arbre = set()
    etapes, rejetees = [], 0
    cumul = 0
    departage = count()
    ordre_departs = ([depart] if depart is not None else []) + sorted(graphe.sommets(), key=str)
    for racine in ordre_departs:
        if racine in dans_arbre:
            continue
        dans_arbre.add(racine)  # nouvel arbre (nouvelle composante si non connexe)
        tas = []
        for v, p in graphe.voisins(racine):
            heappush(tas, (p, next(departage), racine, v))
        while tas:
            p, _, u, v = heappop(tas)
            if v in dans_arbre:
                rejetees += 1  # arête vers l'arbre : elle ferait un cycle
                continue
            dans_arbre.add(v)
            cumul += p
            etapes.append({"numero": len(etapes) + 1, "de": u, "vers": v,
                           "poids": p, "poids_cumule": cumul})
            for w, q in graphe.voisins(v):
                if w not in dans_arbre:
                    heappush(tas, (q, next(departage), v, w))
    return _resultat(graphe, etapes, rejetees, "prim")
