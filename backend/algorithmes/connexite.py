"""Connexité du réseau (chapitre 1 du cours : parcours en largeur et en profondeur).

Un graphe non orienté est connexe si, depuis n'importe quel sommet, on peut atteindre
tous les autres. Il suffit donc d'UN parcours depuis un sommet quelconque : si le
parcours visite les |V| sommets, le graphe est connexe.

On relance un parcours depuis chaque sommet non encore visité (« pour chaque
sommet ») : chaque relance découvre une nouvelle composante connexe.

Complexité : chaque sommet entre une seule fois dans la file et chaque arête est
regardée 2 fois (une fois par extrémité), soit O(V + E).
"""

from collections import deque


def parcours_largeur(graphe, depart):
    """PL avec une FILE. Renvoie (ordre de visite, père de chaque sommet)."""
    peres = {depart: None}
    ordre = []
    file = deque([depart])
    while file:
        s = file.popleft()
        ordre.append(s)
        for v, _ in graphe.voisins(s):
            if v not in peres:
                peres[v] = s
                file.append(v)
    return ordre, peres


def parcours_profondeur(graphe, depart):
    """PP itératif avec une PILE (pas de récursion : 300+ stations dépasseraient
    vite la pile d'appels Python). Renvoie (ordre de visite, père de chaque sommet)."""
    peres = {}
    ordre = []
    pile = [(depart, None)]  # (sommet, père qui l'a empilé)
    while pile:
        s, pere = pile.pop()
        if s in peres:
            continue  # déjà visité par un autre chemin
        peres[s] = pere
        ordre.append(s)
        # reversed : le plus petit voisin est dépilé en premier, comme en TD
        for v, _ in reversed(sorted(graphe.voisins(s), key=lambda x: str(x[0]))):
            if v not in peres:
                pile.append((v, s))
    return ordre, peres


def composantes_connexes(graphe):
    """Liste des composantes connexes (chacune = liste de sommets), par PL relancé."""
    vus = set()
    composantes = []
    for s in graphe:
        if s not in vus:
            ordre, _ = parcours_largeur(graphe, s)
            vus.update(ordre)
            composantes.append(ordre)
    return composantes


def verifier_connexite(graphe):
    """Résultat complet pour l'API : connexe ou non, et les composantes."""
    if len(graphe) == 0:
        return {"connexe": True, "nb_sommets": 0, "nb_composantes": 0, "composantes": []}
    composantes = composantes_connexes(graphe)
    composantes.sort(key=len, reverse=True)
    return {
        "connexe": len(composantes) == 1,
        "nb_sommets": len(graphe),
        "nb_aretes": graphe.nb_aretes(),
        "nb_composantes": len(composantes),
        "composantes": composantes,
    }
