# Backend « Métro, Efrei, Dodo » (Version 2, GTFS IDFM)

Backend Python : prétraitement des données GTFS, graphe du métro, algorithmes
(connexité, Dijkstra, Kruskal et Prim, codés à la main) et API JSON pour le frontend.

Résultat sur les données IDFM du 2 mars 2024 : 16 lignes, 308 stations, 378 tronçons
(dont 13 à sens unique : boucles de la 7bis et de la 10), réseau connexe, ACPM de
307 arêtes pour 25 688 s (7 h 08 min). Prétraitement : environ 35 s. Un itinéraire :
environ 1 ms.

## Lancer le backend

```bash
pip install -r requirements.txt

# 1. Une seule fois : transformer le GTFS (Version2_Version3/gtfs/) en data/metro_v2.json
python -m backend.pretraitement_gtfs --gtfs Version2_Version3/gtfs --sortie data/metro_v2.json

# 2. Lancer l'API sur http://localhost:5000
python -m backend.api

# Tests
python -m pytest -q backend/tests
```

`make data`, `make run` et `make test` font la même chose (voir le Makefile à la racine).
Le dossier `Version2_Version3/gtfs/` n'est pas sur GitHub (trop lourd) : chacun le
télécharge depuis le lien de `Version2_Version3/DATA.md`. Le fichier `data/metro_v2.json`,
lui, est petit et versionné : le frontend peut tourner sans le GTFS.

## Organisation

| Fichier | Rôle |
| --- | --- |
| `backend/pretraitement_gtfs.py` | GTFS -> `data/metro_v2.json` (lignes de métro, stations, tronçons, durées, directions, terminus) |
| `backend/graphe.py` | classe `Graphe` (listes d'adjacence) |
| `backend/modele.py` | classe `Reseau` : graphe ORIENTÉ des quais (itinéraires, sens uniques) et graphe non orienté des stations (connexité, ACPM) |
| `backend/algorithmes/connexite.py` | parcours en largeur et en profondeur, composantes connexes |
| `backend/algorithmes/plus_court_chemin.py` | Dijkstra avec tas binaire |
| `backend/algorithmes/acpm.py` | Kruskal (Union-Find) et Prim (tas), avec les étapes |
| `backend/api.py` | API Flask |
| `backend/tests/` | tests (pytest) + petit GTFS de test |

## API pour le frontend

Toutes les routes sont en `GET` et renvoient du JSON. CORS est ouvert (`*`), donc le
frontend peut tourner sur un autre port. Les durées sont en **secondes**. Une station
s'identifie par son `id` (ex. `"chatelet"`) ou par son nom (accents ignorés).
En cas d'erreur : `{"erreur": "..."}` avec le code 400 (paramètre manquant) ou 404
(station inconnue).

### `GET /api/reseau` : pour dessiner le plan

```json
{
  "lignes": {"7": {"nom": "7", "couleur": "#F49FB3", "couleur_texte": "#000000",
                   "terminus": ["la-courneuve-8-mai-1945", "mairie-d-ivry", "villejuif-louis-aragon"],
                   "terminus_partiels": ["place-d-italie", "porte-de-la-villette"], "nb_branches": 11}},
  "stations": [{"id": "chatelet", "nom": "Châtelet", "lat": 48.8583, "lon": 2.3483,
                "lignes": ["1", "4", "7", "11", "14"], "accessible": false,
                "lignes_accessibles": ["14"]}],
  "troncons": [{"ligne": "1", "a": "chatelet", "b": "louvre-rivoli", "duree": 60}]
}
```

`terminus` = vrais terminus de la ligne ; `terminus_partiels` = stations où certaines
courses s'arrêtent avant le bout. `lignes_accessibles` = lignes dont les quais sont
accessibles en fauteuil roulant dans cette station.

Chaque tronçon relie deux `id` de stations voisines : tracer une ligne entre leurs
`lat`/`lon` avec la `couleur` de la ligne.

Autres routes simples : `GET /api/lignes`, `GET /api/stations`,
`GET /api/stations/recherche?q=chat` (autocomplétion, 15 résultats max),
`GET /api/sante` (nombre de stations, de tronçons, date du jeu de données).

### `GET /api/itineraire?depart=Châtelet&arrivee=Nation`

Paramètres optionnels :
- `penalite=60` (défaut) : secondes ajoutées par correspondance pour CHOISIR le trajet,
  jamais comptées dans la durée affichée. Elles évitent les changements inutiles entre
  lignes parallèles (8 et 9). `penalite=0` = modèle Version 2 strict, `600` = le moins
  de correspondances possible ;
- `reels=1` : ajoute les temps de correspondance de `transfers.txt` ;
- `accessible=1` : on ne monte, ne descend et ne change que sur des quais accessibles
  (en 2024, seulement la ligne 14).

Exemple réel : `/api/itineraire?depart=Porte de Clignancourt&arrivee=Villejuif - Louis Aragon`

```json
{
  "trouve": true,
  "depart": {"id": "porte-de-clignancourt", "nom": "Porte de Clignancourt", "lat": 48.8982, "lon": 2.3451},
  "arrivee": {"id": "villejuif-louis-aragon", "nom": "Villejuif - Louis Aragon", "lat": 48.7876, "lon": 2.3665},
  "duree_totale": 2120,
  "duree_trajet_seul": 2120,
  "duree_correspondances": 0,
  "duree_lisible": "35 min 20 s",
  "nb_correspondances": 1,
  "correspondances": ["Châtelet"],
  "etapes": [
    {"ligne": "4", "couleur": "#A0006E", "direction": ["Bagneux - Lucie Aubrac"],
     "depart": "Porte de Clignancourt", "arrivee": "Châtelet", "nb_arrets": 12, "duree": 914,
     "stations": [{"id": "porte-de-clignancourt", "nom": "Porte de Clignancourt", "lat": 48.8982, "lon": 2.3451},
                  {"id": "simplon", "nom": "Simplon", "lat": 48.8950, "lon": 2.3468}]},
    {"ligne": "7", "couleur": "#F49FB3", "direction": ["Villejuif - Louis Aragon"],
     "depart": "Châtelet", "arrivee": "Villejuif - Louis Aragon", "nb_arrets": 13, "duree": 1206,
     "stations": [{"id": "chatelet", "nom": "Châtelet", "lat": 48.8583, "lon": 2.3483}]}
  ]
}
```

(les listes `stations` sont raccourcies ici ; la vraie réponse contient toutes les
stations de chaque étape.)

À afficher : pour chaque étape, la ligne (avec sa couleur), la `direction` (terminus ;
deux noms si le tronçon est commun à deux branches), les stations de départ et
d'arrivée, puis les `correspondances` et `duree_lisible`. Pour le tracé sur le plan :
relier les `stations` de chaque étape. Si `trouve` vaut `false`, afficher `raison`.

`GET /api/itineraires?depart=..&arrivee=..` renvoie une liste de 1 à 3 itinéraires
différents (`critere` : le plus rapide, moins de correspondances, temps de
correspondance réels).

### `GET /api/connexite` : bouton « vérifier la connexité »

```json
{"connexe": true, "nb_sommets": 308, "nb_aretes": 367, "nb_composantes": 1,
 "composantes": [[{"id": "argentine", "nom": "Argentine"}, "... les 308 stations"]],
 "algorithme": "parcours en largeur, relancé sur chaque sommet non visité",
 "complexite": "O(V + E)"}
```

### `GET /api/acpm?algo=kruskal` ou `?algo=prim&depart=Châtelet`

```json
{"algorithme": "kruskal", "poids_total": 25688, "poids_total_lisible": "7 h 08 min",
 "nb_aretes": 307, "nb_sommets": 308, "est_un_arbre": true, "nb_composantes": 1,
 "nb_aretes_rejetees": 60, "complexite": "O(E log E)",
 "etapes": [
   {"numero": 1, "poids": 54, "poids_cumule": 54,
    "de": {"id": "mouton-duvernet", "nom": "Mouton-Duvernet", "lat": 48.8312, "lon": 2.3298},
    "vers": {"id": "denfert-rochereau", "nom": "Denfert-Rochereau", "lat": 48.8339, "lon": 2.3327}},
   {"numero": 2, "poids": 56, "poids_cumule": 110,
    "de": {"id": "alesia", "nom": "Alésia", "lat": 48.8282, "lon": 2.3269},
    "vers": {"id": "mouton-duvernet", "nom": "Mouton-Duvernet", "lat": 48.8312, "lon": 2.3298}}]}
```

Pour l'animation : afficher les `etapes` une par une (bouton « étape suivante » ou
minuterie), avec `poids_cumule` qui augmente jusqu'à `poids_total`.

Sur une boucle à sens unique, une même ligne peut apparaître dans deux étapes de
suite avec deux directions différentes (ex. 7bis, Pré-Saint-Gervais -> Place des Fêtes :
direction Louis Blanc jusqu'à Botzaris, puis direction Pré-Saint-Gervais).
