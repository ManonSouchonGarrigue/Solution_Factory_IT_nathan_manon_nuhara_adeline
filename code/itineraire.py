import sys
import unicodedata

from Quai import construire_graphe


def normaliser(texte):
    """Ignore la casse et les accents : 'chatelet' trouve 'Châtelet'."""
    decompose = unicodedata.normalize("NFD", texte.casefold())
    return "".join(c for c in decompose if not unicodedata.combining(c))


def chercher(graphe, nom):
    """Tous les quais (un par ligne) d'une station."""
    cible = normaliser(nom)
    quais = [q for q in graphe if normaliser(q.nom) == cible]
    if not quais:
        raise ValueError(f"Station inconnue : {nom}")
    return quais


def itineraire(graphe, depart, arrivee):
    """Renvoie (durée en secondes, liste de quais) du trajet le plus rapide."""
    return min(
        (graphe.plus_court_chemin(a, b)
         for a in chercher(graphe, depart)
         for b in chercher(graphe, arrivee)),
        key=lambda resultat: resultat[0],  # compare les durées seulement
    )


if __name__ == "__main__":
    g = construire_graphe(sys.argv[1] if len(sys.argv) > 1 else "data")
    duree, chemin = itineraire(g, input("Départ : "), input("Arrivée : "))
    if not chemin:
        print("Aucun trajet trouvé")
    else:
        for i, q in enumerate(chemin):
            if i > 0 and q.ligne != chemin[i - 1].ligne:
                print(f"  -> correspondance : ligne {chemin[i - 1].ligne} vers {q.ligne}")
            print(f"ligne {q.ligne:>3} : {q.nom}")
        print(f"Durée : {duree // 60} min {duree % 60} s")