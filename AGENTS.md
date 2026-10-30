# AGENTS.md - Guía para Asistentes de IA

## 1. Resumen del Proyecto
- **Nombre:** PitchingMetrics Pro
- **Propósito:** Crear una app funcional para analizar la biomecánica del picheo, calcular métricas y dar recomendaciones al atleta.
- **Stack Tecnológico:**
  - Backend: Python con FastAPI (servido con Uvicorn).
  - Frontend: HTML y JavaScript (vanilla, sin framework ni paso de compilación).
  - Base de datos: base de datos ligera en Python (confirmar motor exacto, p. ej. SQLite, antes de asumir uno).
- **Entrada principal:** `main.py` (objeto `app`).

## 2. Comandos de Compilación y Pruebas
Usa exactamente estos comandos:
- Levantar servidor de desarrollo: `uvicorn main:app --reload --port 8000`
- Instalar dependencias: `pip install -r requirements.txt` (si el archivo existe; si no, pregunta antes de crearlo).
- Pruebas: si no hay suite de pruebas configurada, no inventes un comando; propón uno y espera confirmación.
- Verifica siempre que el servidor arranca sin errores después de cada cambio en el backend.

## 3. Estilo de Código y Convenciones
- Escribe código limpio y modular; una responsabilidad por función o módulo.
- **Python:** sigue PEP 8, usa type hints en funciones públicas, `snake_case` para funciones y variables, `PascalCase` para clases.
- **JavaScript:** usa `const`/`let` (nunca `var`), `camelCase` para funciones y variables, módulos ES cuando sea posible.
- **HTML/CSS:** estructura semántica, nombres de clases descriptivos en minúsculas con guiones.
- Maneja siempre los errores: `try/except` en Python (captura excepciones específicas, no `except:` genérico) y `try/catch` en JavaScript.
- Separa la lógica de cálculo de métricas biomecánicas de las rutas de la API, para poder probarla de forma independiente.
- Comenta en español las fórmulas y los criterios biomecánicos (ángulos, velocidades, umbrales).

## 4. Flujo de Trabajo (Git / PR)
- No hagas commits directos a `main`.
- Crea ramas descriptivas (ej. `fix/error-calculo-angulo`, `feat/nuevo-dashboard`).
- Escribe mensajes de commit claros siguiendo Conventional Commits.
- Haz cambios pequeños y enfocados; explica qué resolviste y por qué en cada commit o PR.

## 5. Reglas de Seguridad y Restricciones
- No expongas claves API ni subas archivos `.env` al repositorio.
- No subas videos de atletas ni datos personales a Git; usa `.gitignore` para ellos.
- Consulta antes de instalar nuevas librerías pesadas de terceros.
- Consulta antes de cambiar el esquema de la base de datos o borrar datos existentes.
