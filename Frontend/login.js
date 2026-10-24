const API_URL = "http://127.0.0.1:8000";

// Asegúrate de que el evento 'submit' o el botón de ingresar ejecute esto:
document.querySelector("form").addEventListener("submit", async function(event) {
    event.preventDefault();

    // Captura los valores de los inputs (ajusta los selectores si tus inputs tienen ID o clase diferente)
    const email = document.querySelector('input[type="email"], #email').value;
    const password = document.querySelector('input[type="password"], #password').value;

    try {
        const response = await fetch("http://127.0.0.1:8080/login", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ email, password })
        });

        if (response.ok) {
            const data = await response.json();
            // Guarda el token real en el navegador
            localStorage.setItem("token", data.access_token);
            // Redirige al panel principal
            window.location.href = "index.html";
        } else {
            alert("Correo o contraseña incorrectos");
        }
    } catch (error) {
        console.error("Error de conexión:", error);
        alert("Error con la conexion de el servidor");
    }
});