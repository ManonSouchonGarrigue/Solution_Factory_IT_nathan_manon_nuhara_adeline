"""Arbre couvrant de poids minimum (Kruskal) sur le graphe du métro."""
from pathlib import Path


class UnionFind:
    """ détecte si deux sommets sont déjà reliés."""

    def __init__(self, sommets):
        self.parent = {s: s for s in sommets}
        self.rang = {s: 0 for s in sommets}

    def trouver(self, s):
        racine = s
        while self.parent[racine] != racine:
            racine = self.parent[racine]
        while self.parent[s] != racine:  # compression de chemin
            self.parent[s], s = racine, self.parent[s]
        return racine

    def unir(self, a, b):
        """Fusionne les ensembles de a et b. Renvoie False s'ils étaient déjà unis."""
        ra, rb = self.trouver(a), self.trouver(b)
        if ra == rb:
            return False
        if self.rang[ra] < self.rang[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra  # le plus petit arbre se rattache au plus grand
        if self.rang[ra] == self.rang[rb]:
            self.rang[ra] += 1
        return True


def aretes_non_orientees(graphe):
    """Liste (poids, u, v), une seule fois par paire de sommets.

    Le graphe du métro est orienté : si une paire est reliée dans les deux
    sens, on garde la durée la plus courte.
    """
    meilleures = {}
    for u in graphe:
        for v, poids in graphe.adj[u].items():
            if u == v:
                continue
            cle = frozenset((u, v))
            if cle not in meilleures or poids < meilleures[cle][0]:
                meilleures[cle] = (poids, u, v)
    return list(meilleures.values())


def kruskal_etapes(graphe):
    """Génère les arêtes retenues, une par une, pour l'animation
    """
    aretes = aretes_non_orientees(graphe)
    aretes.sort(key=lambda a: a[0])  # tri sur le poids seul : les sommets ne sont pas comparables
    uf = UnionFind(graphe)
    retenues = 0
    for poids, u, v in aretes:
        if uf.unir(u, v):
            retenues += 1
            yield poids, u, v
            if retenues == len(graphe) - 1:
                return  # arbre complet : inutile de continuer


def kruskal(graphe):
    """Renvoie (poids total, liste des arêtes de l'ACPM).

    Si le graphe n'est pas connexe, on obtient une forêt couvrante.
    """
    arbre = list(kruskal_etapes(graphe))
    return sum(poids for poids, _, _ in arbre), arbre


if __name__ == "__main__":
    import sys
    from Quai import construire_graphe

    dossier_par_defaut = Path(__file__).resolve().parent.parent / "data"
    dossier = sys.argv[1] if len(sys.argv) > 1 else dossier_par_defaut
    g = construire_graphe(dossier)
    total, arbre = kruskal(g)
    print(f"{len(arbre)} arêtes, poids total : {total} s")
    print(f"Arbre complet : {len(arbre) == len(g) - 1}")