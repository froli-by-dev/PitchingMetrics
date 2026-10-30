(() => {
  const STORAGE_KEY = "pitchingmetrics-theme";
  const THEMES = ["dark", "light"];
  const root = document.documentElement;

  function readTheme() {
    try {
      const savedTheme = localStorage.getItem(STORAGE_KEY);
      return THEMES.includes(savedTheme) ? savedTheme : null;
    } catch (error) {
      console.warn("No se pudo leer la preferencia de tema:", error);
      return null;
    }
  }

  function saveTheme(theme) {
    try {
      localStorage.setItem(STORAGE_KEY, theme);
    } catch (error) {
      console.warn("No se pudo guardar la preferencia de tema:", error);
    }
  }

  function applyTheme(theme) {
    const normalizedTheme = THEMES.includes(theme) ? theme : "dark";
    root.dataset.theme = normalizedTheme;

    document.querySelectorAll("[data-theme-toggle]").forEach((button) => {
      const isLight = normalizedTheme === "light";
      button.textContent = `Tema: ${isLight ? "Claro" : "Oscuro"}`;
      button.setAttribute("aria-label", `Cambiar al tema ${isLight ? "oscuro" : "claro"}`);
      button.setAttribute("aria-pressed", String(isLight));
    });
  }

  function toggleTheme() {
    const nextTheme = root.dataset.theme === "light" ? "dark" : "light";
    applyTheme(nextTheme);
    saveTheme(nextTheme);
  }

  function buildThemeDialog() {
    const dialog = document.createElement("dialog");
    dialog.className = "theme-dialog";
    dialog.setAttribute("aria-labelledby", "theme-dialog-title");
    dialog.innerHTML = `
      <h2 id="theme-dialog-title">¿Qué tema prefieres?</h2>
      <p>Elige cómo quieres ver PitchingMetrics Pro. Podrás cambiarlo cuando quieras desde el panel de control.</p>
      <div class="theme-dialog-actions">
        <button type="button" class="theme-choice theme-choice-light" data-theme-choice="light">Claro</button>
        <button type="button" class="theme-choice theme-choice-dark" data-theme-choice="dark">Oscuro</button>
      </div>
    `;

    dialog.addEventListener("cancel", (event) => event.preventDefault());

    dialog.querySelectorAll("[data-theme-choice]").forEach((button) => {
      button.addEventListener("click", () => {
        const selectedTheme = button.dataset.themeChoice;
        applyTheme(selectedTheme);
        saveTheme(selectedTheme);
        dialog.close();
        dialog.remove();
      });
    });

    document.body.appendChild(dialog);
    return dialog;
  }

  const initialTheme = readTheme();
  applyTheme(initialTheme || "dark");

  document.addEventListener("DOMContentLoaded", () => {
    applyTheme(root.dataset.theme);

    document.querySelectorAll("[data-theme-toggle]").forEach((button) => {
      button.addEventListener("click", toggleTheme);
    });

    if (!readTheme() && document.body.dataset.themePrompt === "true") {
      const dialog = buildThemeDialog();
      dialog.showModal();
    }
  });

  window.addEventListener("storage", (event) => {
    if (event.key === STORAGE_KEY && THEMES.includes(event.newValue)) {
      applyTheme(event.newValue);
    }
  });
})();
