import re
import sys
import unicodedata
from dataclasses import dataclass

from code.graphe import Graphe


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

    def _ajouter_station(self, groupes):
        num, nom, num_ligne, terminus, branche = groupes
        station = Station(
            int(num),
            nom,
            num_ligne,
            terminus == "True",
            int(branche),
        )
        self.stations[station.numero] = station
        self.graphe.ajouter_sommet(station)

    def _ajouter_arete(self, groupes):
        u, v, temps = map(int, groupes)
        self.graphe.ajouter_arete(self.stations[u], self.stations[v], temps)

    @classmethod
    def depuis_fichier(cls, chemin, encodage="utf-8"):
        metro = cls()
        with open(chemin, encoding=encodage) as f:
            # Les lignes d'en-tête ne correspondent à aucun motif : ignorées
            for ligne in map(str.strip, f):
                if match_sommet := SOMMET.match(ligne):
                    metro._ajouter_station(match_sommet.groups())
                elif match_arete := ARETE.match(ligne):
                    metro._ajouter_arete(match_arete.groups())
        return metro

    def chercher(self, nom):
        cible = normaliser(nom)

        # 1. Correspondance exacte
        exactes = [s for s in self.stations.values() if normaliser(s.nom) == cible]
        if exactes:
            return exactes

        # 2. Correspondance partielle
        partielles = [s for s in self.stations.values() if cible in normaliser(s.nom)]
        if not partielles:
            raise ValueError(f"Station inconnue : {nom}")

        noms = sorted({s.nom for s in partielles})
        if len(noms) > 1:
            raise ValueError(f"Nom ambigu, précise parmi : {' | '.join(noms)}")

        return partielles

    def itineraire(self, depart, arrivee):
        departs = self.chercher(depart)
        arrivees = self.chercher(arrivee)

        meilleur = None
        for a in departs:
            for b in arrivees:
                resultat = self.graphe.plus_court_chemin(a, b)
                if meilleur is None or resultat[0] < meilleur[0]:
                    meilleur = resultat
        return meilleur

    def est_connexe(self):
        if not self.graphe:
            return True
        depart = next(iter(self.graphe))
        visites = sum(1 for _ in self.graphe.parcours_largeur(depart))
        return visites == len(self.graphe)


if __name__ == "__main__":
    fichier = sys.argv[1] if len(sys.argv) > 1 else "metro.txt"
    metro = Metro.depuis_fichier(fichier)
    print(len(metro.graphe), "sommets, connexe :", metro.est_connexe())

    duree, chemin = metro.itineraire(input("Départ : "), input("Arrivée : "))
    if not chemin:
        print("Aucun trajet trouvé")
    else:
        for s in chemin:
            print(f"  ligne {s.ligne:>4} : {s.nom}")
        minutes, secondes = divmod(duree, 60)
        print(f"Durée : {minutes} min {secondes} s")