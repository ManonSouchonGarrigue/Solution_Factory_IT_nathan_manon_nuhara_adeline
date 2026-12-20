"""Crée un petit jeu de données GTFS de test, au même format que celui d'IDFM.

Réseau de test :
    ligne 1 : Alpha - Bêta - Châtelet - Delta
    ligne 7 : Epsilon - Châtelet - Fourche, puis 2 branches : Fourche - Gamma
              et Fourche - Hôtel (comme la ligne 7 vers Villejuif ou Mairie d'Ivry)
    + une ligne de bus et Orlyval, qui doivent être ignorées.
Châtelet a deux stations parentes (une par ligne) avec le même nom, comme chez IDFM.
"""

import csv
from pathlib import Path

DOSSIER = Path(__file__).parent / "fixture_gtfs"


def ecrire(nom, entetes, lignes, bom=False):
    DOSSIER.mkdir(exist_ok=True)
    with open(DOSSIER / nom, "w", encoding="utf-8-sig" if bom else "utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(entetes)
        w.writerows(lignes)


def hhmm(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}:00"


def main():
    ecrire("routes.txt",
           ["route_id", "agency_id", "route_short_name", "route_long_name", "route_desc",
            "route_type", "route_url", "route_color", "route_text_color", "route_sort_order"],
           [["IDFM:C01371", "IDFM:Operator_100", "1", "Métro 1", "", "1", "", "FFCD00", "000000", ""],
            ["IDFM:C01377", "IDFM:Operator_100", "7", "Métro 7", "", "1", "", "FA9ABA", "000000", ""],
            ["IDFM:C00001", "IDFM:Operator_100", "74", "Bus 74", "", "3", "", "00AA00", "FFFFFF", ""],
            ["IDFM:C00002", "IDFM:Operator_200", "ORLYVAL", "Orlyval", "", "1", "", "0000FF", "FFFFFF", ""]],
           bom=True)

    parents = [  # stop_id, nom, lat, lon, accessible
        ("IDFM:P_A", "Alpha", 48.86, 2.30, "1"),
        ("IDFM:P_B", "Bêta", 48.86, 2.32, "2"),
        ("IDFM:P_C1", "Châtelet", 48.858, 2.347, "1"),
        ("IDFM:P_C7", "Châtelet", 48.859, 2.346, "1"),
        ("IDFM:P_D", "Delta", 48.86, 2.37, "0"),
        ("IDFM:P_E", "Epsilon", 48.88, 2.35, "1"),
        ("IDFM:P_F", "Fourche", 48.84, 2.35, "2"),
        ("IDFM:P_G", "Gamma", 48.82, 2.34, "1"),
        ("IDFM:P_H", "Hôtel", 48.82, 2.37, "1"),
        ("IDFM:P_BUS", "Arrêt de bus", 48.80, 2.30, "0"),
    ]
    quais = [  # stop_id, parent
        ("IDFM:qA1", "IDFM:P_A"), ("IDFM:qB1", "IDFM:P_B"), ("IDFM:qC1", "IDFM:P_C1"),
        ("IDFM:qD1", "IDFM:P_D"), ("IDFM:qE7", "IDFM:P_E"), ("IDFM:qC7", "IDFM:P_C7"),
        ("IDFM:qF7", "IDFM:P_F"), ("IDFM:qG7", "IDFM:P_G"), ("IDFM:qH7", "IDFM:P_H"),
        ("IDFM:qBUS", "IDFM:P_BUS"),
    ]
    noms = {p[0]: p for p in parents}
    entetes = ["stop_id", "stop_code", "stop_name", "stop_desc", "stop_lon", "stop_lat", "zone_id",
               "stop_url", "location_type", "parent_station", "stop_timezone", "level_id",
               "wheelchair_boarding", "platform_code"]
    lignes = [[p[0], "", p[1], "", p[3], p[2], "1", "", "1", "", "Europe/Paris", "", p[4], ""] for p in parents]
    lignes += [[q, "", noms[p][1], "", noms[p][3], noms[p][2], "1", "", "0", p, "Europe/Paris", "",
                noms[p][4], ""] for q, p in quais]
    ecrire("stops.txt", entetes, lignes)

    # Courses : (trip_id, route, headsign, [(quai, minute)])
    courses = []
    for k in range(3):
        t = 360 + 10 * k
        # ligne 1 : Alpha -> Delta (2, 2, 3 min) et retour ; la 2e course a 1 min de plus
        x = 1 if k == 1 else 0
        courses.append((f"T1A_{k}", "IDFM:C01371", "Delta",
                        [("IDFM:qA1", t), ("IDFM:qB1", t + 2), ("IDFM:qC1", t + 4 + x), ("IDFM:qD1", t + 7 + x)]))
        courses.append((f"T1R_{k}", "IDFM:C01371", "Alpha",
                        [("IDFM:qD1", t), ("IDFM:qC1", t + 3), ("IDFM:qB1", t + 5), ("IDFM:qA1", t + 7)]))
        # ligne 7 : deux branches
        courses.append((f"T7G_{k}", "IDFM:C01377", "Gamma",
                        [("IDFM:qE7", t), ("IDFM:qC7", t + 4), ("IDFM:qF7", t + 6), ("IDFM:qG7", t + 8)]))
        courses.append((f"T7H_{k}", "IDFM:C01377", "Hôtel",
                        [("IDFM:qE7", t), ("IDFM:qC7", t + 4), ("IDFM:qF7", t + 6), ("IDFM:qH7", t + 9)]))
        courses.append((f"T7E1_{k}", "IDFM:C01377", "Epsilon",
                        [("IDFM:qG7", t), ("IDFM:qF7", t + 2), ("IDFM:qC7", t + 4), ("IDFM:qE7", t + 8)]))
        courses.append((f"T7E2_{k}", "IDFM:C01377", "Epsilon",
                        [("IDFM:qH7", t), ("IDFM:qF7", t + 3), ("IDFM:qC7", t + 5), ("IDFM:qE7", t + 9)]))
    # course partielle (s'arrête en route) : Châtelet n'est pas un vrai terminus de la 1
    courses.append(("T1P", "IDFM:C01371", "Châtelet", [("IDFM:qD1", 500), ("IDFM:qC1", 503)]))
    courses.append(("TBUS", "IDFM:C00001", "Bus", [("IDFM:qBUS", 400), ("IDFM:qA1", 420)]))

    ecrire("trips.txt",
           ["route_id", "service_id", "trip_id", "trip_headsign", "trip_short_name", "direction_id",
            "block_id", "shape_id", "wheelchair_accessible", "bikes_allowed"],
           [[r, "S1", tid, h, "", "0", "", "", "1", ""] for tid, r, h, _ in courses])

    st = []
    for tid, _, _, arrets in reversed(courses):  # ordre mélangé, comme un vrai fichier
        for seq, (q, m) in enumerate(arrets):
            st.append([tid, hhmm(m), hhmm(m), q, seq, "0", "0", "", "", "1"])
    ecrire("stop_times.txt",
           ["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence", "pickup_type",
            "drop_off_type", "local_zone_id", "stop_headsign", "timepoint"], st)

    ecrire("transfers.txt", ["from_stop_id", "to_stop_id", "transfer_type", "min_transfer_time"],
           [["IDFM:qC1", "IDFM:qC7", "2", "240"], ["IDFM:qC7", "IDFM:qC1", "2", "240"],
            ["IDFM:qBUS", "IDFM:qA1", "2", "120"]])


if __name__ == "__main__":
    main()
