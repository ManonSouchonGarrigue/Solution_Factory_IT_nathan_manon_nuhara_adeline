"""Structure de graphe pondéré (orienté ou non), par listes d'adjacence.

Choix de la structure (chapitre 1 du cours) :
- le réseau du métro est un graphe CREUX (|E| proche de |V|, chaque station a 2 à
  8 voisins), donc on utilise des listes d'adjacence et non une matrice :
  mémoire O(V + E) au lieu de O(V²), parcours des voisins en O(degré).
- les listes sont des dictionnaires  sommet -> {voisin: poids}  : l'ajout, le test
  d'existence et la lecture d'un poids se font en O(1) en moyenne.
"""


class Graphe:
    def __init__(self, oriente=False):
        self.oriente = oriente
        self.adj = {}

    # --- construction -----------------------------------------------------
    def ajouter_sommet(self, s):
        self.adj.setdefault(s, {})

    def ajouter_arc(self, u, v, poids):
        """Ajoute l'arc u -> v (graphe orienté). On garde le poids minimum."""
        if poids < 0:
            raise ValueError("Les durées doivent être positives ou nulles")
        self.ajouter_sommet(u)
        self.ajouter_sommet(v)
        if v not in self.adj[u] or poids < self.adj[u][v]:
            self.adj[u][v] = poids

    def ajouter_arete(self, u, v, poids):
        """Ajoute l'arête {u, v} (les deux sens). On garde le poids minimum."""
        self.ajouter_arc(u, v, poids)
        self.ajouter_arc(v, u, poids)

    # --- consultation -----------------------------------------------------
    def voisins(self, s):
        return self.adj[s].items()

    def poids(self, u, v):
        return self.adj[u][v]

    def sommets(self):
        return self.adj.keys()

    def aretes(self):
        """Chaque arête une seule fois (chaque arc en orienté) : (u, v, poids)."""
        vues = set()
        for u, voisins in self.adj.items():
            for v, p in voisins.items():
                if self.oriente or (v, u) not in vues:
                    vues.add((u, v))
                    yield u, v, p

    def nb_aretes(self):
        total = sum(len(v) for v in self.adj.values())
        return total if self.oriente else total // 2

    def degre(self, s):
        return len(self.adj[s])

    def __contains__(self, s):
        return s in self.adj

    def __len__(self):
        return len(self.adj)

    def __iter__(self):
        return iter(self.adj)
