let lignes = {};           // nom -> { nom, couleur, terminus... }
let ligneChoisie = null;

/* thème clair ou sombre, retenu d'une visite à l'autre */

const boutonTheme = document.getElementById("theme");

function choisirTheme(theme) {
    document.documentElement.dataset.theme = theme;
    boutonTheme.textContent = theme === "sombre" ? "Thème clair" : "Thème sombre";
    localStorage.setItem("theme", theme);
}

boutonTheme.addEventListener("click", () => {
    choisirTheme(document.documentElement.dataset.theme === "sombre" ? "clair" : "sombre");
});
choisirTheme(localStorage.getItem("theme") ?? "clair");

/* liste des lignes */

function creerPastille(ligne) {
    const pastille = document.createElement("span");
    pastille.className = "pastille";
    pastille.style.background = ligne.couleur;
    pastille.style.color = ligne.couleur_texte;
    pastille.textContent = ligne.nom.replace("bis", "");
    if (ligne.nom.endsWith("bis")) {
        const bis = document.createElement("small");
        bis.textContent = "bis";
        pastille.append(bis);
    }
    return pastille;
}

// null = aucune ligne choisie
function choisirLigne(nom) {
    ligneChoisie = nom;
    for (const bouton of document.getElementById("lignes").children) {
        bouton.setAttribute("aria-pressed", String(bouton.dataset.ligne === nom));
    }
    if (nom === null) toutAfficher();
    else mettreLigneEnAvant(nom);
}

function afficherLignes() {
    const zone = document.getElementById("lignes");
    // 1, 2, 3, 3bis, 4...
    const triees = Object.values(lignes).sort((a, b) => parseInt(a.nom) - parseInt(b.nom));

    for (const ligne of triees) {
        const bouton = document.createElement("button");
        bouton.className = "ligne";

        const terminus = document.createElement("span");
        terminus.textContent = ligne.terminus.map((id) => stations[id].infos.nom).join(" / ");
        bouton.append(creerPastille(ligne), terminus);

        bouton.dataset.ligne = ligne.nom;

        // recliquer sur la même ligne réaffiche tout
        bouton.addEventListener("click", () => {
            choisirLigne(ligneChoisie === ligne.nom ? null : ligne.nom);
        });
        zone.append(bouton);
    }
}

/* connexité */

document.getElementById("connexite").addEventListener("click", async () => {
    fermerTrajet();
    try {
        const reponse = await fetch("/api/connexite");
        const resultat = await reponse.json();
        message.textContent = resultat.connexe
            ? `Le réseau est connexe. Depuis n'importe quelle station, on peut rejoindre les ${resultat.nb_stations - 1} autres.`
            : "Le réseau n'est pas connexe. Certaines stations ne peuvent pas être rejointes.";
    } catch (erreur) {
        console.error(erreur);
        message.textContent = "La vérification n'a pas marché. Vérifie que l'API est bien lancée.";
    }
});

async function demarrer() {
    try {
        const reponse = await fetch("/api/reseau");
        const reseau = await reponse.json();
        lignes = reseau.lignes;
        dessinerReseau(reseau);
        afficherLignes();
        remplirSuggestions();
    } catch (erreur) {
        console.error(erreur);
        document.getElementById("message").textContent =
            "Impossible de charger le réseau. Vérifie que l'API est bien lancée.";
    }
}

demarrer();
