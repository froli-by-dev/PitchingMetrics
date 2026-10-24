document.addEventListener("DOMContentLoaded", () => {
    // Temporal: desactivado registro para trabajar en análisis biomecánico
    const DESACTIVADO = true;

    // Busca el formulario o el botón de registro en tu HTML
    const registerForm = document.querySelector("form");

    if (registerForm) {
        registerForm.addEventListener("submit", async function(event) {
            event.preventDefault();
            alert("Registro temporalmente desactivado. Puedes acceder directamente al análisis biomecánico.");
        });
    }
});