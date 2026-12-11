document.addEventListener("DOMContentLoaded", () => {
    if (window.lucide) {
        lucide.createIcons();
    }

    const sidebar = document.getElementById("sidebar");
    const backdrop = document.getElementById("sidebarBackdrop");
    const openBtn = document.getElementById("openSidebarBtn");
    const closeBtn = document.getElementById("closeSidebarBtn");

    function setSidebar(open) {
        if (!sidebar || !backdrop) return;
        sidebar.classList.toggle("open", open);
        backdrop.classList.toggle("open", open);
    }

    if (openBtn) openBtn.addEventListener("click", () => setSidebar(true));
    if (closeBtn) closeBtn.addEventListener("click", () => setSidebar(false));
    if (backdrop) backdrop.addEventListener("click", () => setSidebar(false));

    const themeBtn = document.getElementById("themeToggleBtn");
    if (themeBtn) {
        themeBtn.addEventListener("click", () => {
            const current = document.documentElement.getAttribute("data-theme") || "light";
            const next = current === "dark" ? "light" : "dark";
            document.documentElement.setAttribute("data-theme", next);
            localStorage.setItem("isdoms-theme", next);
        });
    }

    const dropdownPairs = [
        { btn: document.getElementById("notifBtn"), menu: document.getElementById("notifMenu") },
        { btn: document.getElementById("profileBtn"), menu: document.getElementById("profileMenu") },
    ];

    function closeAllDropdowns() {
        dropdownPairs.forEach(({ btn, menu }) => {
            if (menu) menu.classList.remove("open");
            if (btn) btn.setAttribute("aria-expanded", "false");
        });
    }

    dropdownPairs.forEach(({ btn, menu }) => {
        if (!btn || !menu) return;
        btn.addEventListener("click", (e) => {
            e.stopPropagation();
            const isOpen = menu.classList.contains("open");
            closeAllDropdowns();
            if (!isOpen) {
                menu.classList.add("open");
                btn.setAttribute("aria-expanded", "true");
            }
        });
    });

    document.addEventListener("click", closeAllDropdowns);

    const searchInput = document.getElementById("dashboardSearch");
    if (searchInput) {
        document.addEventListener("keydown", (e) => {
            if (e.key === "/" && document.activeElement !== searchInput && !["INPUT", "TEXTAREA"].includes(document.activeElement.tagName)) {
                e.preventDefault();
                searchInput.focus();
            }
        });

        searchInput.addEventListener("input", () => {
            const query = searchInput.value.trim().toLowerCase();
            document.querySelectorAll(".searchable-item").forEach((el) => {
                const haystack = (el.getAttribute("data-search") || el.textContent).toLowerCase();
                el.classList.toggle("is-hidden", query.length > 0 && !haystack.includes(query));
            });
        });
    }
});