import re
import sys
import unicodedata
from dataclasses import dataclass

from graphe import Graphe


@dataclass(frozen=True)  # frozen : hashable, donc utilisable comme sommet
class Station:
    numero: int
    nom: str
    ligne: str  # chaîne, à cause des lignes "3bis" et "7bis"
    terminus: bool
    branchement: int


SOMMET = re.compile(r"V\s+(\d+)\s+(.+?)\s*;\s*(\w+)\s*;\s*(True|False)\s+(\d+)\s*$")
ARETE = re.compile(r"E\s+(\d+)\s+(\d+)\s+(\d+)\s*$")


def normaliser(texte):
    """Ignore la casse et les accents : 'chatelet' trouve 'Châtelet'."""
    decompose = unicodedata.normalize("NFD", texte.casefold())
    return "".join(c for c in decompose if not unicodedata.combining(c))





class Metro:
    def __init__(self):
        self.graphe = Graphe()
        self.stations = {}

    @classmethod
    def depuis_fichier(cls, chemin, encodage="utf-8"):
        metro = cls()
        with open(chemin, encoding=encodage) as f:
            # Les lignes d'en-tête ne correspondent à aucun motif : ignorées
            for ligne in map(str.strip, f):
                m=SOMMET.match(ligne)
                if m :
                    num, nom, num_ligne, terminus, branche = m.groups()
                    station = Station(int(num), nom, num_ligne,
                                      terminus == "True", int(branche))
                    metro.stations[station.numero] = station
                    metro.graphe.ajouter_sommet(station)
                elif m := ARETE.match(ligne):
                    u, v, temps = map(int, m.groups())
                    metro.graphe.ajouter_arete(
                        metro.stations[u], metro.stations[v], temps)
        return metro

    def chercher(self, nom):
        """Tous les sommets d'une station commerciale (un par ligne)."""
        cible = normaliser(nom)
        trouvees = [s for s in self.stations.values() if normaliser(s.nom) == cible]
        if not trouvees:
            raise ValueError(f"Station inconnue : {nom}")
        return trouvees


    def chercher(self, nom):
        cible = normaliser(nom)
        # 1. Nom exact en priorité ("Danube" ne doit pas trouver "Rhin et Danube")
        trouvees = [s for s in self.stations.values() if normaliser(s.nom) == cible]
        if trouvees:
            return trouvees
        # 2. Sinon, nom partiel
        trouvees = [s for s in self.stations.values() if cible in normaliser(s.nom)]
        noms = sorted({s.nom for s in trouvees})
        if not noms:
            raise ValueError(f"Station inconnue : {nom}")
        if len(noms) > 1:
            raise ValueError(f"Nom ambigu, précise parmi : {' | '.join(noms)}")
        return trouvees

    def itineraire(self, depart, arrivee):
        # On essaie chaque quai de départ et d'arrivée, on garde le meilleur
        return min(
            (self.graphe.plus_court_chemin(a, b)
             for a in self.chercher(depart)
             for b in self.chercher(arrivee)),
            key=lambda resultat: resultat[0],
        )

    def est_connexe(self):
        depart = next(iter(self.graphe))
        return sum(1 for _ in self.graphe.parcours_largeur(depart)) == len(self.graphe)


if __name__ == "__main__":
    metro = Metro.depuis_fichier(sys.argv[1] if len(sys.argv) > 1 else "metro.txt")
    print(len(metro.graphe), "sommets, connexe :", metro.est_connexe())

    duree, chemin = metro.itineraire(input("Départ : "), input("Arrivée : "))
    if not chemin:
        print("Aucun trajet trouvé")
    else:
        for s in chemin:
            print(f"  ligne {s.ligne:>4} : {s.nom}")
        print(f"Durée : {duree // 60} min {duree % 60} s")