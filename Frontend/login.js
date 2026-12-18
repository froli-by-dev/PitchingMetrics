
const API_URL = "http://127.0.0.1:8080";

const loginForm = document.getElementById("login-form");
const errorMsg = document.getElementById("error-msg");

loginForm.addEventListener("submit", async function(event) {
    event.preventDefault();

    errorMsg.textContent = "";

    const email = document.getElementById("email").value.trim();
    const password = document.getElementById("password").value;

    const submitButton = loginForm.querySelector('button[type="submit"]');

    submitButton.disabled = true;
    submitButton.textContent = "Verificando...";

    try {
        const response = await fetch(`${API_URL}/login`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                email: email,
                password: password
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "No se pudo iniciar sesión.");
        }

        // Guardar sesión
        localStorage.setItem("token", data.access_token);
        localStorage.setItem("token_type", data.token_type);
        localStorage.setItem("account_type", data.account_type);
        localStorage.setItem("account_id", data.account_id);
        localStorage.setItem("username", data.username);

        // Redirección según tipo de cuenta
        if (data.account_type === "pitcher") {
            window.location.href = "index.html";
        } else {
            errorMsg.textContent =
                "Inicio de sesión correcto. El dashboard de este tipo de cuenta todavía no está disponible.";
        }

    } catch (error) {
        console.error("Error de inicio de sesión:", error);
        errorMsg.textContent = error.message;

    } finally {
        submitButton.disabled = false;
        submitButton.textContent = "Iniciar sesión →";
    }
});
