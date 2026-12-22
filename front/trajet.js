/* recherche d'itinéraire */

const formulaire = document.getElementById("recherche");
const zoneTrajet = document.getElementById("trajet");
const message = document.getElementById("message");

// noms proposés pendant la saisie, c'est le navigateur qui filtre
function remplirSuggestions() {
    const liste = document.getElementById("noms-stations");
    for (const station of Object.values(stations)) {
        const option = document.createElement("option");
        option.value = station.infos.nom;
        liste.append(option);
    }
}

function creerElement(balise, classe, texte = "") {
    const element = document.createElement(balise);
    element.className = classe;
    element.textContent = texte;
    return element;
}

function creerEtape(etape) {
    const noms = etape.stations.map((id) => stations[id].infos.nom);
    const ligne = lignes[etape.ligne];
    const bloc = creerElement("div", "etape");
    bloc.style.setProperty("--couleur", ligne.couleur);

    const direction = creerElement("div", "direction");
    direction.append(creerPastille(ligne), "Direction " + etape.direction.join(" ou "));
    bloc.append(creerElement("p", "", noms[0]), direction);

    // stations où on ne fait que passer, repliées par défaut
    const passage = noms.slice(1, -1);
    if (passage.length > 0) {
        const details = document.createElement("details");
        const titre = passage.length === 1 ? "1 station" : passage.length + " stations";
        details.append(creerElement("summary", "", titre + " entre les deux"));
        const liste = document.createElement("ul");
        for (const nom of passage) liste.append(creerElement("li", "", nom));
        details.append(liste);
        bloc.append(details);
    }

    bloc.append(creerElement("p", "", noms.at(-1)));
    return bloc;
}

function afficherTrajet(trajet) {
    const minutes = Math.round(trajet.duree / 60);
    const nombre = trajet.etapes.length - 1;
    const changements = ["direct", "1 changement"][nombre] ?? nombre + " changements";

    const fermer = creerElement("button", "", "Effacer le trajet");
    fermer.id = "fermer-trajet";
    fermer.addEventListener("click", fermerTrajet);

    zoneTrajet.replaceChildren(
        creerElement("p", "resume", minutes + " min, " + changements),
        ...trajet.etapes.map(creerEtape),
        fermer,
    );
    zoneTrajet.hidden = false;
    document.getElementById("lignes").hidden = true;
    mettreTrajetEnAvant(trajet.etapes);
    voirTout();
}

function fermerTrajet() {
    zoneTrajet.hidden = true;
    document.getElementById("lignes").hidden = false;
    message.textContent = "";
    choisirLigne(null);
}

formulaire.addEventListener("submit", async (e) => {
    e.preventDefault();   // sinon la page se recharge
    fermerTrajet();

    const recherche = new URLSearchParams({
        depart: document.getElementById("depart").value.trim(),
        arrivee: document.getElementById("arrivee").value.trim(),
    });
    try {
        const reponse = await fetch("/api/itineraire?" + recherche);
        const trajet = await reponse.json();
        if (trajet.erreur) message.textContent = trajet.erreur;
        else if (trajet.etapes.length === 0) message.textContent = "Tu y es déjà.";
        else afficherTrajet(trajet);
    } catch (erreur) {
        console.error(erreur);
        message.textContent = "La recherche n'a pas marché. Vérifie que l'API est bien lancée.";
    }
});
