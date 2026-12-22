// Chargé avant l'affichage de la page, sinon on voit un flash blanc en thème sombre.
// Au premier passage on suit le réglage du système, ensuite le choix est retenu.

let theme = localStorage.getItem("theme")
    ?? (matchMedia("(prefers-color-scheme: dark)").matches ? "sombre" : "clair");
document.documentElement.dataset.theme = theme;

document.addEventListener("DOMContentLoaded", () => {
    const bouton = document.getElementById("theme");

    function nommerBouton() {
        bouton.textContent = theme === "sombre" ? "Thème clair" : "Thème sombre";
    }

    bouton.addEventListener("click", () => {
        theme = theme === "sombre" ? "clair" : "sombre";
        document.documentElement.dataset.theme = theme;
        localStorage.setItem("theme", theme);
        nommerBouton();
    });
    nommerBouton();
});
