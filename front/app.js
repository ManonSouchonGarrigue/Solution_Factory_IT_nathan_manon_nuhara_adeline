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

function afficherLignes(lignes) {
    const zone = document.getElementById("lignes");
    // 1, 2, 3, 3bis, 4...
    const triees = Object.values(lignes).sort((a, b) => parseInt(a.nom) - parseInt(b.nom));

    for (const ligne of triees) {
        const bouton = document.createElement("button");
        bouton.className = "ligne";
        bouton.setAttribute("aria-pressed", "false");

        const terminus = document.createElement("span");
        terminus.textContent = ligne.terminus.map((id) => stations[id].infos.nom).join(" / ");
        bouton.append(creerPastille(ligne), terminus);

        bouton.addEventListener("click", () => {
            // recliquer sur la même ligne réaffiche tout
            ligneChoisie = ligneChoisie === ligne.nom ? null : ligne.nom;
            for (const autre of zone.children) {
                autre.setAttribute("aria-pressed", String(autre === bouton && ligneChoisie !== null));
            }
            mettreEnAvant(ligneChoisie);
        });
        zone.append(bouton);
    }
}

async function demarrer() {
    try {
        const reponse = await fetch("/api/reseau");
        const reseau = await reponse.json();
        dessinerReseau(reseau);
        afficherLignes(reseau.lignes);
    } catch (erreur) {
        console.error(erreur);
        document.getElementById("message").textContent =
            "Impossible de charger le réseau. Vérifie que l'API est bien lancée.";
    }
}

demarrer();
