/* vérification de la connexité, on allume les stations dans l'ordre du parcours */

let minuterieParcours = null;

function arreterParcours() {
    clearInterval(minuterieParcours);
}

function conclure(resultat) {
    message.textContent = resultat.connexe
        ? `Le réseau est connexe. Depuis n'importe quelle station, on peut rejoindre les ${resultat.nb_stations - 1} autres.`
        : "Le réseau n'est pas connexe. Certaines stations ne peuvent pas être rejointes.";
}

function animerParcours(resultat) {
    const atteintes = new Set();
    minuterieParcours = setInterval(() => {
        atteintes.add(resultat.parcours[atteintes.size]);
        message.textContent = `${atteintes.size} stations atteintes sur ${resultat.nb_stations}`;
        mettreEnAvant(
            (trace) => atteintes.has(trace.a) && atteintes.has(trace.b),
            (infos) => atteintes.has(infos.id),
        );
        if (atteintes.size === resultat.parcours.length) {
            arreterParcours();
            conclure(resultat);
        }
    }, 25);
}

document.getElementById("connexite").addEventListener("click", async () => {
    toutFermer();
    try {
        const reponse = await fetch("/api/connexite");
        const resultat = await reponse.json();
        arreterParcours();   // au cas où on a cliqué deux fois
        voirTout();
        animerParcours(resultat);
    } catch (erreur) {
        console.error(erreur);
        message.textContent = "La vérification n'a pas marché. Vérifie que l'API est bien lancée.";
    }
});
