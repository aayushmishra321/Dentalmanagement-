document.addEventListener("DOMContentLoaded", () => {
    const root = document.documentElement;
    const selected = localStorage.getItem("clinic-theme");
    root.dataset.theme = selected || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
    function updateLabels() {
        document.querySelectorAll("[data-theme-toggle]").forEach(button => {
            button.textContent = root.dataset.theme === "dark" ? "Light mode" : "Dark mode";
            button.setAttribute("aria-label", button.textContent);
        });
    }
    document.querySelectorAll("[data-theme-toggle]").forEach(button => {
        button.addEventListener("click", () => {
            root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
            localStorage.setItem("clinic-theme", root.dataset.theme);
            updateLabels();
        });
    });
    document.querySelectorAll(".clinic-sidebar nav a").forEach(link => {
        if (new URL(link.href).pathname === location.pathname) link.setAttribute("aria-current", "page");
    });
    const mobile = matchMedia("(max-width: 960px)");
    const menu = document.querySelector(".clinic-menu");
    if (menu) {
        menu.open = !mobile.matches;
        mobile.addEventListener("change", event => { menu.open = !event.matches; });
    }
    updateLabels();
});
