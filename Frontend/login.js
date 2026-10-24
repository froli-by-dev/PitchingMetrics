const API_URL = "http://127.0.0.1:8000";

// Temporal: desactivado login/registro para trabajar en análisis biomecánico
const DESACTIVADO = true;

// Asegúrate de que el evento 'submit' o el botón de ingresar ejecute esto:
document.querySelector("form").addEventListener("submit", async function(event) {
    event.preventDefault();
    alert("Inicio de sesión temporalmente desactivado. Puedes acceder directamente al análisis biomecánico.");
});