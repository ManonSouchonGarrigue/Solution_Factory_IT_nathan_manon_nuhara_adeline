"""Modélisation du réseau (section 3.1 du sujet).

Deux graphes non orientés et pondérés (poids = durée en secondes) :

1. Graphe des QUAIS, ORIENTÉ (pour les itinéraires)
   - sommet = (station, ligne), écrit "station|ligne" (ex. "chatelet|1") ;
   - arc de TRONÇON A -> B si au moins une course de la ligne va de A à B. Le graphe
     est orienté à cause des sens uniques : boucle de la 7bis (Place des Fêtes,
     Pré-Saint-Gervais, Danube) et boucle de la 10 à Auteuil ;
   - arcs de CORRESPONDANCE (dans les deux sens) entre les quais d'une même station
     sur des lignes différentes. En Version 2, leur durée est négligeable (0 s).
   Pourquoi ce choix : avec un seul sommet par station, on ne saurait pas quand on
   change de ligne, et on ne pourrait ni afficher les correspondances ni les compter.

2. Graphe des STATIONS (pour la connexité et l'ACPM)
   - sommet = station (ex. "chatelet") ;
   - arête entre deux stations voisines sur au moins une ligne, poids = durée
     minimale. C'est le graphe « statique, non orienté, pondéré » demandé en 3.4.
"""

import json
import unicodedata
from pathlib import Path

from .algorithmes import acpm as algo_acpm
from .algorithmes.connexite import verifier_connexite
from .algorithmes.plus_court_chemin import dijkstra, remonter_chemin
from .graphe import Graphe

SEP = "|"

# Pénalité de CHOIX par correspondance (secondes). Le sujet dit que les
# correspondances sont négligeables en Version 2 : elles comptent 0 s dans la durée
# affichée. Mais avec un coût strictement nul, Dijkstra fait des allers-retours entre
# deux lignes qui partagent les mêmes stations (8 et 9 entre Richelieu-Drouot et
# République) pour gagner quelques secondes d'arrondi des horaires. 60 s suffisent à
# supprimer ces changements inutiles. Mettre 0 pour le modèle Version 2 « pur ».
PENALITE_PAR_DEFAUT = 60


def quai(station, ligne):
    return f"{station}{SEP}{ligne}"


def decouper(q):
    station, ligne = q.rsplit(SEP, 1)
    return station, ligne


def _sans_accents(texte):
    t = unicodedata.normalize("NFD", texte.casefold())
    return "".join(c for c in t if not unicodedata.combining(c))


class StationInconnue(ValueError):
    pass


class Reseau:
    def __init__(self, donnees):
        self.meta = donnees["meta"]
        self.lignes = donnees["lignes"]
        self.stations = donnees["stations"]
        self.troncons = donnees["troncons"]
        self.temps_correspondance = {}
        for c in donnees.get("correspondances", []):
            self.temps_correspondance[(c["station"], c["ligne_a"], c["ligne_b"])] = c["duree_min"]
            self.temps_correspondance[(c["station"], c["ligne_b"], c["ligne_a"])] = c["duree_min"]

        self.index_troncons = {}
        self.graphe_quais = Graphe(oriente=True)
        self.graphe_stations = Graphe()
        for t in self.troncons:
            self.index_troncons[(t["ligne"], t["a"], t["b"])] = t
            for sens in t["directions"]:  # "a>b" : au moins une course va de a vers b
                x, y = sens.split(">")
                self.graphe_quais.ajouter_arc(quai(x, t["ligne"]), quai(y, t["ligne"]), t["duree"])
            self.graphe_stations.ajouter_arete(t["a"], t["b"], t["duree"])

        # Correspondances : tous les quais d'une même station sont reliés entre eux
        for cle, st in self.stations.items():
            self.graphe_stations.ajouter_sommet(cle)
            lignes = st.get("lignes", [])
            for i, la in enumerate(lignes):
                for lb in lignes[i + 1:]:
                    self.graphe_quais.ajouter_arete(quai(cle, la), quai(cle, lb), 0)

    @classmethod
    def depuis_fichier(cls, chemin):
        return cls(json.loads(Path(chemin).read_text(encoding="utf-8")))

    # --- recherche de stations ---------------------------------------------
    def trouver_station(self, texte):
        """Accepte l'id ("chatelet") ou le nom, sans tenir compte des accents."""
        if texte in self.stations:
            return texte
        cible = _sans_accents(texte).strip()
        exactes = [k for k, s in self.stations.items() if _sans_accents(s["nom"]) == cible]
        if len(exactes) == 1:
            return exactes[0]
        partielles = [k for k, s in self.stations.items() if cible in _sans_accents(s["nom"])]
        if len(partielles) == 1:
            return partielles[0]
        if not partielles:
            raise StationInconnue(f"Station inconnue : {texte}")
        noms = sorted(self.stations[k]["nom"] for k in partielles)
        raise StationInconnue(f"Nom ambigu ({texte}), préciser parmi : {', '.join(noms)}")

    def quais_de(self, station):
        return [quai(station, l) for l in self.stations[station].get("lignes", [])]

    # --- 3.2 connexité -----------------------------------------------------
    def connexite(self):
        res = verifier_connexite(self.graphe_stations)
        res["composantes"] = [
            [{"id": s, "nom": self.stations[s]["nom"]} for s in comp]
            for comp in res["composantes"]
        ]
        res["algorithme"] = "parcours en largeur, relancé sur chaque sommet non visité"
        res["complexite"] = "O(V + E)"
        return res

    # --- 3.3 plus court chemin ---------------------------------------------
    def itineraire(self, depart, arrivee, penalite_correspondance=PENALITE_PAR_DEFAUT,
                   temps_correspondance_reels=False, accessible=False):
        """Itinéraire le plus rapide entre deux stations.

        penalite_correspondance    : secondes ajoutées à chaque changement de ligne pour
                                     CHOISIR le trajet (pas comptées dans la durée
                                     affichée). Voir PENALITE_PAR_DEFAUT.
        temps_correspondance_reels : ajoute les durées de transfers.txt (comptées).
        accessible                 : on ne monte, ne descend et ne change de ligne que
                                     sur des quais accessibles (fauteuil roulant).
        """
        sd, sa = self.trouver_station(depart), self.trouver_station(arrivee)

        def quai_ok(q):
            st, ligne = decouper(q)
            return not accessible or ligne in self.stations[st].get("lignes_accessibles", [])

        sources = [q for q in self.quais_de(sd) if quai_ok(q)]
        cibles = [q for q in self.quais_de(sa) if quai_ok(q)]
        if not sources or not cibles:
            s = sd if not sources else sa
            return self._pas_de_trajet(sd, sa, f"{self.stations[s]['nom']} n'a pas de quai accessible")
        if sd == sa:
            return self._mise_en_forme(sd, sa, [sources[0]], (0, 0, 0))

        INF = float("inf")

        def cout(u, v, p):
            """(coût pour choisir, nb de correspondances, durée réelle)"""
            su, lu = decouper(u)
            sv, lv = decouper(v)
            if su == sv:  # correspondance
                if not (quai_ok(u) and quai_ok(v)):
                    return (INF, 1, INF)
                t = self.temps_correspondance.get((su, lu, lv), 0) if temps_correspondance_reels else 0
                return (t + penalite_correspondance, 1, t)
            return (p, 0, p)

        couts, peres, cible = dijkstra(self.graphe_quais, sources, cibles, cout)
        if cible is None or couts[cible][0] == INF:
            return self._pas_de_trajet(sd, sa, "aucun chemin")
        return self._mise_en_forme(sd, sa, remonter_chemin(peres, cible), couts[cible])

    def _pas_de_trajet(self, sd, sa, raison):
        return {"trouve": False, "raison": raison,
                "depart": self._info_station(sd), "arrivee": self._info_station(sa)}

    def _info_station(self, s):
        st = self.stations[s]
        return {"id": s, "nom": st["nom"], "lat": st["lat"], "lon": st["lon"]}

    def _directions_brutes(self, ligne, a, b):
        u, v = sorted((a, b))
        t = self.index_troncons.get((ligne, u, v))
        return set(t["directions"].get(f"{a}>{b}", [])) if t else set()

    def _couper_par_sens(self, etape):
        """Sur une boucle (7bis, 10), il faut parfois descendre et repartir dans
        l'autre sens sur la MÊME ligne : on coupe l'étape quand aucun métro ne fait
        tout le trajet d'un coup (plus de terminus commun)."""
        st, ligne = etape["stations"], etape["ligne"]
        morceaux, courant, communes = [], [st[0]], None
        for a, b in zip(st, st[1:]):
            dirs = self._directions_brutes(ligne, a, b)
            if communes is not None and dirs and not (communes & dirs):
                morceaux.append({"ligne": ligne, "stations": courant})
                courant, communes = [a], None
            courant.append(b)
            communes = dirs if communes is None else communes & dirs
        morceaux.append({"ligne": ligne, "stations": courant})
        return morceaux

    def _direction(self, ligne, suite):
        """Terminus vers lequel roule le métro sur toute la suite de stations."""
        communes = None
        for a, b in zip(suite, suite[1:]):
            u, v = sorted((a, b))
            t = self.index_troncons.get((ligne, u, v))
            dirs = set(t["directions"].get(f"{a}>{b}", [])) if t else set()
            communes = dirs if communes is None else communes & dirs
        communes = communes or set()
        # On affiche les vrais terminus de la ligne (pas les fins de course partielles)
        principaux = {self.stations[s]["nom"] for s in self.lignes.get(ligne, {}).get("terminus", [])}
        return sorted(communes & principaux or communes)

    def _mise_en_forme(self, sd, sa, chemin, cout=None):
        """Transforme la suite de quais en étapes lisibles pour l'interface."""
        etapes = []
        courant = None
        for q in chemin:
            station, ligne = decouper(q)
            if courant is None or ligne != courant["ligne"]:
                courant = {"ligne": ligne, "stations": [station]}
                etapes.append(courant)
            elif station != courant["stations"][-1]:
                courant["stations"].append(station)
        etapes = [e for e in etapes if len(e["stations"]) > 1] or etapes[:1]
        etapes = [morceau for e in etapes for morceau in self._couper_par_sens(e)]

        sortie, total = [], 0
        for e in etapes:
            st = e["stations"]
            duree = 0
            for a, b in zip(st, st[1:]):
                u, v = sorted((a, b))
                duree += self.index_troncons[(e["ligne"], u, v)]["duree"]
            total += duree
            infos_ligne = self.lignes.get(e["ligne"], {})
            sortie.append({
                "ligne": e["ligne"],
                "couleur": infos_ligne.get("couleur"),
                "direction": self._direction(e["ligne"], st),
                "depart": self.stations[st[0]]["nom"],
                "arrivee": self.stations[st[-1]]["nom"],
                "nb_arrets": len(st) - 1,
                "duree": duree,
                "stations": [self._info_station(s) for s in st],
            })
        correspondances = [self.stations[e["stations"][0]]["nom"] for e in etapes[1:]]
        duree_totale = cout[2]  # durée réelle (sans la pénalité de choix)
        return {
            "trouve": True,
            "depart": self._info_station(sd),
            "arrivee": self._info_station(sa),
            "duree_totale": duree_totale,
            "duree_trajet_seul": total,
            "duree_correspondances": duree_totale - total,
            "duree_lisible": lisible(duree_totale),
            "nb_correspondances": len(correspondances),
            "correspondances": correspondances,
            "etapes": sortie,
        }

    # --- 3.4 ACPM ----------------------------------------------------------
    def acpm(self, algorithme="kruskal", depart=None):
        if algorithme == "kruskal":
            res = algo_acpm.kruskal(self.graphe_stations)
            res["complexite"] = "O(E log E)"
        elif algorithme == "prim":
            d = self.trouver_station(depart) if depart else None
            res = algo_acpm.prim(self.graphe_stations, d)
            res["complexite"] = "O(E log V)"
        else:
            raise ValueError("algorithme = kruskal ou prim")
        for e in res["etapes"]:
            for cote in ("de", "vers"):
                e[cote] = self._info_station(e[cote])
        res["poids_total_lisible"] = lisible(res["poids_total"])
        return res


def lisible(secondes):
    secondes = int(round(secondes))
    h, reste = divmod(secondes, 3600)
    m, s = divmod(reste, 60)
    if h:
        return f"{h} h {m:02d} min"
    return f"{m} min {s:02d} s" if s else f"{m} min"
