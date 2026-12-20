"""API web du backend (Flask). Le frontend appelle ces routes en JSON.

Lancement :  python -m backend.api   (ou  make run)
Puis :       http://localhost:5000/api/sante

Routes (détails et exemples dans backend/README.md) :
    GET /api/sante                       état du serveur et du jeu de données
    GET /api/lignes                      lignes (nom, couleur, terminus)
    GET /api/stations                    stations (id, nom, lat, lon, lignes, accessible)
    GET /api/stations/recherche?q=chat   autocomplétion
    GET /api/reseau                      stations + tronçons, pour dessiner le plan
    GET /api/connexite                   test de connexité (PL)
    GET /api/itineraire?depart=..&arrivee=..[&penalite=..][&reels=1][&accessible=1]
    GET /api/itineraires?depart=..&arrivee=..   plusieurs itinéraires (bonus)
    GET /api/acpm?algo=kruskal|prim[&depart=..]   ACPM + étapes de construction
"""

import os
import unicodedata
from pathlib import Path

from flask import Flask, jsonify, request

from .modele import PENALITE_PAR_DEFAUT, Reseau, StationInconnue

RACINE = Path(__file__).resolve().parent.parent
DONNEES_PAR_DEFAUT = RACINE / "data" / "metro_v2.json"


def creer_app(chemin_donnees=None):
    chemin = Path(chemin_donnees or os.environ.get("METRO_DONNEES") or DONNEES_PAR_DEFAUT)
    reseau = Reseau.depuis_fichier(chemin)
    app = Flask(__name__)
    app.config["JSON_AS_ASCII"] = False
    app.json.ensure_ascii = False
    app.json.sort_keys = False

    @app.after_request
    def cors(reponse):
        # Le frontend peut tourner sur un autre port (Live Server, Vite...)
        reponse.headers["Access-Control-Allow-Origin"] = "*"
        return reponse

    @app.errorhandler(StationInconnue)
    def station_inconnue(err):
        return jsonify({"erreur": str(err)}), 404

    @app.errorhandler(ValueError)
    def mauvaise_requete(err):
        return jsonify({"erreur": str(err)}), 400

    def parametre(nom):
        val = request.args.get(nom, "").strip()
        if not val:
            raise ValueError(f"Paramètre manquant : {nom}")
        return val

    def booleen(nom):
        return request.args.get(nom, "0").lower() in ("1", "true", "oui", "yes")

    @app.get("/api/sante")
    def sante():
        return jsonify({"ok": True, "donnees": str(chemin.name), **reseau.meta})

    @app.get("/api/lignes")
    def lignes():
        return jsonify(list(reseau.lignes.values()))

    @app.get("/api/stations")
    def stations():
        return jsonify([
            {k: s.get(k) for k in ("id", "nom", "lat", "lon", "lignes", "accessible",
                                   "lignes_accessibles")}
            for s in reseau.stations.values()
        ])

    @app.get("/api/stations/recherche")
    def recherche():
        q = _sans_accents(request.args.get("q", ""))
        trouvees = [s for s in reseau.stations.values() if q in _sans_accents(s["nom"])]
        trouvees.sort(key=lambda s: (not _sans_accents(s["nom"]).startswith(q), s["nom"]))
        return jsonify([{"id": s["id"], "nom": s["nom"], "lignes": s.get("lignes", [])}
                        for s in trouvees[:15]])

    @app.get("/api/reseau")
    def plan():
        return jsonify({
            "lignes": reseau.lignes,
            "stations": [{k: s.get(k) for k in ("id", "nom", "lat", "lon", "lignes", "accessible",
                                                "lignes_accessibles")}
                         for s in reseau.stations.values()],
            "troncons": [{k: t[k] for k in ("ligne", "a", "b", "duree")} for t in reseau.troncons],
        })

    @app.get("/api/connexite")
    def connexite():
        return jsonify(reseau.connexite())

    @app.get("/api/itineraire")
    def itineraire():
        return jsonify(reseau.itineraire(
            parametre("depart"), parametre("arrivee"),
            penalite_correspondance=int(request.args.get("penalite", PENALITE_PAR_DEFAUT)),
            temps_correspondance_reels=booleen("reels"),
            accessible=booleen("accessible"),
        ))

    @app.get("/api/itineraires")
    def itineraires():
        d, a = parametre("depart"), parametre("arrivee")
        options = [
            ("Le plus rapide", {}),
            ("Moins de correspondances", {"penalite_correspondance": 600}),
            ("Avec temps de correspondance réels", {"temps_correspondance_reels": True}),
        ]
        resultats, vus = [], set()
        for libelle, kw in options:
            it = reseau.itineraire(d, a, **kw)
            signature = tuple((e["ligne"], e["depart"], e["arrivee"]) for e in it.get("etapes", []))
            if it["trouve"] and signature not in vus:
                vus.add(signature)
                resultats.append({"critere": libelle, **it})
        return jsonify(resultats)

    @app.get("/api/acpm")
    def acpm():
        algo = request.args.get("algo", "kruskal").lower()
        return jsonify(reseau.acpm(algo, request.args.get("depart") or None))

    app.reseau = reseau
    return app


def _sans_accents(texte):
    t = unicodedata.normalize("NFD", texte.casefold().strip())
    return "".join(c for c in t if not unicodedata.combining(c))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    creer_app().run(host="0.0.0.0", port=port, debug=False)
