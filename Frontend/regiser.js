document.addEventListener("DOMContentLoaded", () => {
    // Busca el formulario o el botón de registro en tu HTML
    const registerForm = document.querySelector("form");

    if (registerForm) {
        registerForm.addEventListener("submit", async function(event) {
            event.preventDefault();

            // Captura los valores de los inputs (ajusta los selectores según los IDs o names de tu HTML)
            const emailInput = document.querySelector('input[type="email"], #email, #correo');
            const passwordInput = document.querySelector('input[type="password"], #password, #contrasena');

            if (!emailInput || !passwordInput) {
                console.error("No se encontraron los campos de correo o contraseña.");
                return;
            }

            const email = emailInput.value;
            const password = passwordInput.value;

            try {
                // Petición al endpoint de FastAPI que creamos en main.py
                const response = await fetch("http://127.0.0.1:8080/register", {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify({ email, password })
                });

                const data = await response.json();

                if (response.ok) {
                    alert("¡Usuario registrado con éxito! Ahora puedes iniciar sesión.");
                    // Redirige de vuelta a la pantalla de login
                    window.location.href = "login.html";
                } else {
                    alert("Error al registrar: " + (data.detail || "Inténtalo de nuevo"));
                }
            } catch (error) {
                console.error("Error de conexión:", error);
                alert("No se pudo conectar con el servidor.");
            }
        });
    }
});