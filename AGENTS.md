# AGENTS.md — Reglas de Desarrollo para PitchingMetrics

## 1. Contexto del Proyecto
- **Proyecto:** PitchingMetrics (plataforma de análisis biomecánico de pitcheo).
- **Stack:** Backend en FastAPI (`FastAPI/`), procesamiento de video y biomecánica en Python (`analisis_video.py`), frontend estático en HTML/CSS/JS (`Frontend/`).
- **Base de datos objetivo:** PostgreSQL (`pitchingmetrics`), esquema `pitching_metrics`, con las tablas:
  - `pitching_metrics.organizations`
  - `pitching_metrics.coaches`
  - `pitching_metrics.pitchers`
  - `pitching_metrics.analisis_biomecanico`

---

## 2. ZONA PROTEGIDA — NO MODIFICAR (Regla Estricta)
El módulo de análisis biomecánico funciona correctamente en producción/local y **NO debe ser alterado** durante tareas de base de datos, backend o frontend.

### Archivos y lógicas estrictamente prohibidos de editar:
- **`analisis_video.py`**: **PROHIBIDO modificar, refactorizar, formatear o cambiar rutas/importaciones internas.**[cite: 1]
- **Lógica de visión por computadora y métricas:** No tocar detección de pose (MediaPipe/OpenCV), cálculo de ángulos articulares, fases del lanzamiento, renderizado de video ni generación de archivos en `videos_procesados/` o `FastAPI/videos_procesados/`[cite: 1].
- **Contrato de salida del análisis:** Los diccionarios, JSON o valores numéricos que produce el análisis biomecánico son inmutables. La capa de base de datos debe adaptarse al formato que ya entrega el análisis, **nunca al revés**.

> **Si una tarea de migración a PostgreSQL requiere cambiar cómo se guardan los resultados del análisis:**
> Hazlo únicamente en la capa de persistencia (`base_de_datos.py`, `FastAPI/conexion_postgres.py` o el endpoint receptor en `FastAPI/main.py`) mediante funciones adaptadoras[cite: 1], sin tocar ni una sola línea de `analisis_video.py`[cite: 1].

---

## 3. Reglas para la Migración a PostgreSQL
1. **Esquema explícito:** Todas las consultas SQL deben apuntar explícitamente al esquema `pitching_metrics` (ej. `pitching_metrics.analisis_biomecanico`) o asegurar el `search_path` en la conexión.
2. **Archivos permitidos para edición en este sprint:**
   - `FastAPI/conexion_postgres.py`[cite: 1]
   - `FastAPI/main.py` (solo capa de endpoints/persistencia, sin alterar lógica de invocación de video)[cite: 1]
   - `FastAPI/schemas.py` y `FastAPI/security.py`[cite: 1]
   - `base_de_datos.py`[cite: 1]
   - Nuevos scripts de migración en una carpeta dedicada (ej. `scripts/`).
3. **Seguridad y credenciales:**
   - Nunca escribir contraseñas, hosts o URLs de PostgreSQL directamente en el código. Leer siempre desde variables de entorno (`FastAPI/.env` / `.env`)[cite: 1].
   - Nunca leer, imprimir ni exponer el contenido real de `.env`[cite: 1].
4. **Integridad de datos:**
   - No modificar ni borrar `pitching_app.db`[cite: 1]; tratarlo exclusivamente como fuente de solo lectura para migración.
   - Respetar el orden de llaves foráneas al migrar: `organizations` -> `coaches` -> `pitchers` -> `analisis_biomecanico`.

---

## 4. Flujo de Trabajo Obligatorio del Agente
1. **Plan antes de editar:** Antes de modificar cualquier archivo, presenta un plan claro indicando exactamente qué archivos se van a tocar y por qué, confirmando que `analisis_video.py` permanece intacto[cite: 1].
2. **Cambios mínimos y enfocados:** No hagas limpiezas ni refactorizaciones no solicitadas en `Frontend/` ni en archivos fuera del alcance del sprint[cite: 1].
3. **Verificación:** Al finalizar cambios en base de datos, verifica conexión, inserción y lectura sin romper los contratos JSON que consume `Frontend/`[cite: 1].