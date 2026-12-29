
(() => {
    const key = "ai-innovate-language";
    const toggle = document.getElementById("langToggle");

    // Get saved language
    function getLanguage() {
        return localStorage.getItem(key) || "en";
    }

    // Apply selected language
    function setLanguage(lang) {
        lang = lang === "hi" ? "hi" : "en";

        document.documentElement.lang = lang;

        // Change all translated website content
        document.querySelectorAll("[data-en][data-hi]").forEach(el => {
            const value = el.dataset[lang];

            if (value !== undefined) {
                el.innerHTML = value;
            }
        });

        // Update language button
        if (toggle) {
            toggle.textContent =
                "English / Hinglish" +
                (lang === "hi" ? " ✓" : "");
        }

        // Save language preference
        localStorage.setItem(key, lang);

        // Send selected language through forms to Flask
        document.querySelectorAll("form").forEach(form => {
            let field = form.querySelector(
                'input[name="language"]'
            );

            if (!field) {
                field = document.createElement("input");
                field.type = "hidden";
                field.name = "language";
                form.appendChild(field);
            }

            field.value = lang;
        });
    }

    // Apply previously saved language on page load
    const saved = getLanguage();
    setLanguage(saved);

    // Language toggle button
    if (toggle) {
        toggle.addEventListener("click", () => {
            const current = getLanguage();

            const next = current === "en" ? "hi" : "en";

            setLanguage(next);

            // Regenerate AI analysis in selected language
            if (
                window.location.pathname.startsWith("/analyze/")
            ) {
                const url = new URL(window.location.href);

                url.searchParams.set("lang", next);

                window.location.href = url.toString();
            }
        });
    }

})();
