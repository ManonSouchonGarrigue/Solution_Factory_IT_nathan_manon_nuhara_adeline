from collections import deque
from heapq import heappush, heappop
from itertools import count


class Graphe:


    def __init__(self, oriente=False):
        self.oriente = oriente
        self.adj = {}

    # Construction 
    def ajouter_sommet(self, s):
        self.adj.setdefault(s, {})

    def ajouter_arete(self, u, v, poids=1):
        self.ajouter_sommet(u)
        self.ajouter_sommet(v)
        self.adj[u][v] = poids
        if not self.oriente:
            self.adj[v][u] = poids

    def supprimer_arete(self, u, v):
        del self.adj[u][v]
        if not self.oriente and u != v:
            del self.adj[v][u]

    def supprimer_sommet(self, s):
        del self.adj[s]
        for voisins in self.adj.values():
            voisins.pop(s, None)

    # Consultation 
    def voisins(self, s):
        return self.adj[s].keys()

    def __contains__(self, s):
        return s in self.adj

    def __len__(self):
        return len(self.adj)

    def __iter__(self):
        return iter(self.adj)

    def __str__(self):
        return "\n".join(f"{s} -> {v}" for s, v in self.adj.items())

    # --- Algorithmes --------------------------------------------------
    def parcours_largeur(self, depart):
        vus = {depart}
        file = deque([depart])
        while file:
            s = file.popleft()
            yield s
            for v in self.voisins(s):
                if v not in vus:
                    vus.add(v)
                    file.append(v)

    def parcours_profondeur(self, depart):
        vus = set()
        pile = [depart]
        while pile:
            s = pile.pop()
            if s in vus:
                continue
            vus.add(s)
            yield s
            # reversed : visite les voisins dans leur ordre d'ajout
            pile.extend(v for v in reversed(list(self.voisins(s))) if v not in vus)

    def plus_court_chemin(self, depart, arrivee):
        """Dijkstra (poids positifs). Renvoie (distance, chemin)."""
        if depart not in self or arrivee not in self:
            raise KeyError("Sommet inconnu")
        ordre = count()  # départage les égalités sans comparer les sommets
        distances = {depart: 0}
        parents = {}
        tas = [(0, next(ordre), depart)]
        while tas:
            d, _, s = heappop(tas)
            if d > distances[s]:
                continue  # entrée périmée
            if s == arrivee:
                chemin = [s]
                while chemin[-1] != depart:
                    chemin.append(parents[chemin[-1]])
                return d, chemin[::-1]
            for v, poids in self.adj[s].items():
                nouvelle = d + poids
                if nouvelle < distances.get(v, float("inf")):
                    distances[v] = nouvelle
                    parents[v] = s
                    heappush(tas, (nouvelle, next(ordre), v))
        return float("inf"), []


if __name__ == "__main__":
    g = Graphe()
    g.ajouter_arete("A", "B", 4)
    g.ajouter_arete("A", "C", 1)
    g.ajouter_arete("C", "B", 2)
    g.ajouter_arete("B", "D", 5)

    print(g)
    print("Largeur    :", list(g.parcours_largeur("A")))
    print("Profondeur :", list(g.parcours_profondeur("A")))
    print("A vers D   :", g.plus_court_chemin("A", "D"))  # (8, ['A', 'C', 'B', 'D'])