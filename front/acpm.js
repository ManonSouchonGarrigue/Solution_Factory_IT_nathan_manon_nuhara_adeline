/* arbre couvrant de poids minimum, construit tronçon par tronçon */

const curseur = document.getElementById("curseur");
const boutonLecture = document.getElementById("lecture");

let arbre = null;       // réponse de l'API : { poids_total, troncons }
let minuterie = null;   // null = en pause

function dureeLisible(secondes) {
    const minutes = Math.round(secondes / 60);
    return `${Math.floor(minutes / 60)} h ${String(minutes % 60).padStart(2, "0")} min`;
}

// montre l'arbre tel qu'il est après un certain nombre de tronçons ajoutés
function afficherEtape(nombre) {
    const ajoutes = arbre.troncons.slice(0, nombre);
    const poids = ajoutes.reduce((somme, troncon) => somme + troncon.poids, 0);

    document.getElementById("poids").textContent =
        `${dureeLisible(poids)} sur ${dureeLisible(arbre.poids_total)}`;
    document.getElementById("avancement").textContent =
        `${nombre} tronçons ajoutés sur ${arbre.troncons.length}`;
    curseur.value = nombre;
    mettreTronconsEnAvant(ajoutes);
}

function lancerLecture() {
    // si l'arbre est fini, on recommence du début
    if (Number(curseur.value) === arbre.troncons.length) afficherEtape(0);

    boutonLecture.textContent = "Pause";
    minuterie = setInterval(() => {
        afficherEtape(Number(curseur.value) + 1);
        if (Number(curseur.value) === arbre.troncons.length) arreterLecture();
    }, 50);
}

function arreterLecture() {
    clearInterval(minuterie);
    minuterie = null;
    boutonLecture.textContent = "Lecture";
}

document.getElementById("acpm").addEventListener("click", async () => {
    toutFermer();
    try {
        const reponse = await fetch("/api/acpm");
        arbre = await reponse.json();
        curseur.max = arbre.troncons.length;
        ouvrirPanneau("panneau-acpm");
        voirTout();
        afficherEtape(0);
        lancerLecture();
    } catch (erreur) {
        console.error(erreur);
        message.textContent = "Le calcul n'a pas marché. Vérifie que l'API est bien lancée.";
    }
});

boutonLecture.addEventListener("click", () => {
    if (minuterie === null) lancerLecture();
    else arreterLecture();
});

// en bougeant le curseur on prend la main, donc la lecture s'arrête
curseur.addEventListener("input", () => {
    arreterLecture();
    afficherEtape(Number(curseur.value));
});

document.getElementById("fermer-acpm").addEventListener("click", () => toutFermer());
