// Dessin du réseau en SVG, par-dessus l'image fond.svg.
// Les coordonnées sont en mètres, avec la même origine que fond.svg.

const plan = document.getElementById("plan");
const plaque = document.getElementById("plaque");

const stations = {};   // id -> { infos, x, y, rond, nom }
const traces = [];     // { ligne, trait }

/* dessin */

function versMetres(lat, lon) {
    return { x: (lon - 2.2) * 73236, y: (48.96 - lat) * 111200 };
}

function creerSvg(nom, attributs) {
    const element = document.createElementNS("http://www.w3.org/2000/svg", nom);
    for (const cle in attributs) element.setAttribute(cle, attributs[cle]);
    plan.append(element);
    return element;
}

function dessinerReseau(reseau) {
    for (const infos of reseau.stations) {
        stations[infos.id] = { infos, ...versMetres(infos.lat, infos.lon) };
    }

    for (const troncon of reseau.troncons) {
        const a = stations[troncon.a];
        const b = stations[troncon.b];
        const couleur = reseau.lignes[troncon.ligne].couleur;
        const trait = creerSvg("line", { class: "trace", x1: a.x, y1: a.y, x2: b.x, y2: b.y, stroke: couleur });
        traces.push({ ligne: troncon.ligne, trait });
    }

    for (const station of Object.values(stations)) {
        const type = station.infos.lignes.length > 1 ? "station correspondance" : "station";
        station.rond = creerSvg("circle", { class: type, cx: station.x, cy: station.y });
        station.nom = creerSvg("text", { class: "nom", x: station.x + 50, y: station.y - 40 });
        station.nom.textContent = station.infos.nom;

        station.rond.addEventListener("mousemove", (e) => {
            plaque.textContent = station.infos.nom;
            plaque.style.left = e.clientX + "px";
            plaque.style.top = e.clientY + "px";
            plaque.hidden = false;
        });
        station.rond.addEventListener("mouseleave", () => { plaque.hidden = true; });
    }
}

// met une ligne en avant, ou toutes si nom vaut null
function mettreEnAvant(nom) {
    for (const { ligne, trait } of traces) {
        trait.classList.toggle("efface", nom !== null && ligne !== nom);
    }
    for (const { infos, rond, nom: texte } of Object.values(stations)) {
        rond.classList.toggle("efface", nom !== null && !infos.lignes.includes(nom));
        texte.classList.toggle("efface", nom !== null && !infos.lignes.includes(nom));
    }
}

/* zoom et déplacement : la viewBox est la partie du plan qu'on regarde */

const vue = {};
const FOND = { x: -7324, y: -3336, largeur: 36618, hauteur: 30024 };   // taille de fond.svg

// empêche de sortir de l'image du fond en déplaçant la carte
function resterDansLeFond() {
    const metresParPixel = Math.max(vue.largeur / plan.clientWidth, vue.hauteur / plan.clientHeight);
    const demiLargeur = plan.clientWidth * metresParPixel / 2;
    const demiHauteur = plan.clientHeight * metresParPixel / 2;

    let centreX = vue.x + vue.largeur / 2;
    let centreY = vue.y + vue.hauteur / 2;
    centreX = Math.max(FOND.x + demiLargeur, Math.min(centreX, FOND.x + FOND.largeur - demiLargeur));
    centreY = Math.max(FOND.y + demiHauteur, Math.min(centreY, FOND.y + FOND.hauteur - demiHauteur));
    vue.x = centreX - vue.largeur / 2;
    vue.y = centreY - vue.hauteur / 2;
}

function afficherVue() {
    resterDansLeFond();
    plan.setAttribute("viewBox", `${vue.x} ${vue.y} ${vue.largeur} ${vue.hauteur}`);
    plan.classList.toggle("proche", vue.largeur < 9000);
    plan.classList.toggle("avec-noms", vue.largeur < 4500);
}

function voirTout() {
    Object.assign(vue, { x: 1600, y: 900, largeur: 18500, hauteur: 21000 });
    afficherVue();
}

function zoomer(facteur) {
    // on ne dézoome pas plus loin que la vue de départ
    if (vue.largeur * facteur > 18500) {
        voirTout();
        return;
    }

    // on zoome sur le centre de l'écran
    vue.x += vue.largeur * (1 - facteur) / 2;
    vue.y += vue.hauteur * (1 - facteur) / 2;
    vue.largeur *= facteur;
    vue.hauteur *= facteur;
    afficherVue();
}

// convertit la position de la souris en position sur le plan
function positionSurPlan(e) {
    return new DOMPoint(e.clientX, e.clientY).matrixTransform(plan.getScreenCTM().inverse());
}

let depart = null;   // endroit du plan attrapé avec la souris ou le doigt

plan.addEventListener("pointerdown", (e) => { depart = positionSurPlan(e); });
window.addEventListener("pointerup", () => { depart = null; });
plan.addEventListener("pointermove", (e) => {
    if (depart === null) return;
    const ici = positionSurPlan(e);
    vue.x += depart.x - ici.x;
    vue.y += depart.y - ici.y;
    afficherVue();
});

plan.addEventListener("wheel", (e) => {
    e.preventDefault();
    zoomer(e.deltaY > 0 ? 1.2 : 0.8);
});
document.getElementById("zoom-plus").addEventListener("click", () => zoomer(0.7));
document.getElementById("zoom-moins").addEventListener("click", () => zoomer(1.4));
document.getElementById("zoom-tout").addEventListener("click", voirTout);
voirTout();
