"""Plus court chemin : algorithme de Dijkstra (chapitre 3 du cours).

Pourquoi Dijkstra : toutes les durées du réseau sont positives ou nulles, et on
cherche le plus court chemin depuis UNE station (« one to all »). Bellman-Ford
(chapitre 4) servirait pour des poids négatifs, inutile ici ; Floyd-Warshall
calculerait toutes les paires en O(V³), trop coûteux pour une seule requête.

Version avec un tas binaire (heapq) au lieu du tableau du TD :
- chaque sommet est « barré » une seule fois (on ignore les entrées périmées du tas) ;
- chaque arête provoque au plus un push dans le tas.
Complexité : O((V + E) log V). Le tableau du TD donnerait O(V²) : sur un graphe creux
comme le métro (E ≈ 1,2 V), le tas est bien plus rapide.

Coût lexicographique (durée, nombre de correspondances) : à durée égale, on préfère le
trajet avec le moins de changements. Les deux composantes sont positives et
s'additionnent, donc Dijkstra reste correct (comparaison de tuples).
"""

from heapq import heappush, heappop
from itertools import count

INFINI = float("inf")


def dijkstra(graphe, sources, cibles=None, cout_arete=None):
    """Dijkstra multi-sources.

    sources    : sommets de départ (tous à coût 0), par exemple tous les quais d'une
                 station desservie par plusieurs lignes.
    cibles     : si donné, on s'arrête dès qu'un sommet cible est barré.
    cout_arete : fonction (u, v, poids) -> tuple de coût. Par défaut (poids,).

    Renvoie (couts, peres, cible_atteinte).
    """
    if cout_arete is None:
        def cout_arete(u, v, p):
            return (p,)

    zero = None
    departage = count()  # évite de comparer les sommets quand les coûts sont égaux
    couts, peres = {}, {}
    tas = []
    for s in sources:
        if zero is None:
            # un coût nul de la bonne dimension
            zero = tuple(0 for _ in cout_arete(s, s, 0))
        couts[s] = zero
        peres[s] = None
        heappush(tas, (zero, next(departage), s))

    barres = set()
    cibles = set(cibles) if cibles is not None else None
    while tas:
        c, _, t = heappop(tas)
        if t in barres:
            continue  # entrée périmée : t a déjà été barré avec un meilleur coût
        barres.add(t)  # le coût de t est définitif
        if cibles is not None and t in cibles:
            return couts, peres, t
        for k, p in graphe.voisins(t):
            if k in barres:
                continue
            nouveau = tuple(a + b for a, b in zip(c, cout_arete(t, k, p)))
            if k not in couts or nouveau < couts[k]:  # mise à jour stricte
                couts[k] = nouveau
                peres[k] = t
                heappush(tas, (nouveau, next(departage), k))
    return couts, peres, None


def remonter_chemin(peres, cible):
    """Lit le chemin à l'envers grâce aux pères, comme dans le tableau du TD."""
    chemin = []
    s = cible
    while s is not None:
        chemin.append(s)
        s = peres[s]
    return chemin[::-1]


def plus_court_chemin(graphe, depart, arrivee):
    """Version simple (un départ, une arrivée) : renvoie (durée, chemin)."""
    couts, peres, atteinte = dijkstra(graphe, [depart], [arrivee])
    if atteinte is None:
        return INFINI, []
    return couts[atteinte][0], remonter_chemin(peres, atteinte)
