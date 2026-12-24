let lignes = {};           // nom -> { nom, couleur, terminus... }
let ligneChoisie = null;
const message = document.getElementById("message");

/* le panneau montre soit la liste des lignes, soit un trajet, soit l'ACPM */

function ouvrirPanneau(id) {
    for (const panneau of ["lignes", "trajet", "panneau-acpm"]) {
        document.getElementById(panneau).hidden = panneau !== id;
    }
}

function toutFermer() {
    arreterLecture();
    arreterParcours();
    ouvrirPanneau("lignes");
    message.textContent = "";
    choisirLigne(null);
}

/* thème clair ou sombre, retenu d'une visite à l'autre */

const boutonTheme = document.getElementById("theme");

function choisirTheme(theme) {
    document.documentElement.dataset.theme = theme;
    document.getElementById("fond").setAttribute("href", theme === "sombre" ? "fond-sombre.svg" : "fond.svg");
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
            arreterParcours();
            message.textContent = "";
            choisirLigne(ligneChoisie === ligne.nom ? null : ligne.nom);
        });
        zone.append(bouton);
    }
}

async function demarrer() {
    try {
        const reponse = await fetch("api/reseau");
        const reseau = await reponse.json();
        lignes = reseau.lignes;
        dessinerReseau(reseau);
        afficherLignes();
        remplirSuggestions();
    } catch (erreur) {
        console.error(erreur);
        message.textContent =
            "Impossible de charger le réseau. Vérifie que l'API est bien lancée.";
    }
}

demarrer();
