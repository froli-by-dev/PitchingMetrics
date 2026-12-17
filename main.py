
import os
import shutil
import cv2
import mediapipe as mp
import numpy as np

from pathlib import Path
from datetime import datetime, timedelta
from uuid import uuid4, UUID

from fastapi import (
    FastAPI,
    UploadFile,
    File,
    HTTPException,
    Depends,
    status
)

from security import (
    verify_password,
    get_password_hash,
    create_access_token,
    decode_access_token,
    get_current_user
)


from fastapi.responses import FileResponse
from fastapi.concurrency import run_in_threadpool
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm

from pydantic import BaseModel
from passlib.context import CryptContext
from jose import jwt

from pydantic import BaseModel, EmailStr, Field
from typing import Optional, Literal
from datetime import date
from sqlalchemy.exc import IntegrityError

from base_de_datos import (
    SessionLocal,
    Pitcher,
    Coach,
    Organization,
    AccountUsername,
    AccountEmail,
    AnalisisBiomecanico,
)

# ==========================================================
# 1. CONFIGURACIÓN GENERAL
# ==========================================================

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR / "Frontend"
VIDEOS_DIR = BASE_DIR / "videos_procesados"

VIDEOS_DIR.mkdir(parents=True, exist_ok=True)

SECRET_KEY = os.getenv("SECRET_KEY")

if not SECRET_KEY:
    SECRET_KEY = "CAMBIAR_ESTA_CLAVE_ANTES_DE_PRODUCCION"

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

CONFIDENCE_THRESHOLD = 0.65

# Configuración de la dirección del lanzamiento en el video.
# "max": el movimiento progresa hacia la derecha.
# "min": el movimiento progresa hacia la izquierda.
RELEASE_DIRECTION = "max"

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)

app = FastAPI(
    title="API de Biomecánica de Pitching Pro",
    description="Analizador biomecánico para pitchers mediante visión por computadora.",
    version="3.8.0"
)


# ==========================================================
# 2. ARCHIVOS ESTÁTICOS Y CORS
# ==========================================================

if not FRONTEND_DIR.exists():
    raise RuntimeError(
        f"No se encontró la carpeta Frontend: {FRONTEND_DIR}"
    )

app.mount(
    "/frontend",
    StaticFiles(directory=str(FRONTEND_DIR), html=True),
    name="frontend"
)



app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# ==========================================================
# 3. AUTENTICACIÓN TEMPORAL
# ==========================================================

# Este diccionario conserva temporalmente el comportamiento
# de tu versión anterior. No es autenticación PostgreSQL.
# No utilizarlo como sistema definitivo de cuentas.


# ==========================================================
# 3. REGISTRO Y AUTENTICACIÓN POSTGRESQL
# ==========================================================

class UsuarioRegistro(BaseModel):
    account_type: Literal["pitcher", "coach", "academy"]

    username: str = Field(min_length=3, max_length=40)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)

    # Datos de pitcher
    full_name: Optional[str] = None
    birth_date: Optional[date] = None
    height_cm: Optional[float] = None
    weight_kg: Optional[float] = None
    throwing_hand: Optional[Literal["left", "right"]] = None
    experience_level: Optional[str] = None

    # Datos de coach
    specialization: Optional[str] = None
    experience_years: Optional[int] = Field(default=None, ge=0, le=100)

    # Datos de academia
    organization_name: Optional[str] = None
    description: Optional[str] = None


class LoginSchema(BaseModel):
    username: str
    password: str



def buscar_cuenta_por_username(db, username):

    registro = (
        db.query(AccountUsername)
        .filter(AccountUsername.username == username)
        .first()
    )

    if not registro:
        return None, None

    modelos = {
        "pitcher": Pitcher,
        "coach": Coach,
        "academy": Organization
    }

    modelo = modelos.get(registro.account_type)

    if not modelo:
        return None, None

    cuenta = (
        db.query(modelo)
        .filter(modelo.id == registro.account_id)
        .first()
    )

    return cuenta, registro.account_type


@app.post("/registro", status_code=201)
def registrar_usuario(usuario: UsuarioRegistro):
    

    db = SessionLocal()

    try:
        username = usuario.username.strip().lower()
        email = str(usuario.email).strip().lower()

        if not username.replace("_", "").replace("-", "").isalnum():
            raise HTTPException(
                status_code=400,
                detail="El username solo puede contener letras, números, guiones y guiones bajos."
            )

        if db.query(AccountUsername).filter(
            AccountUsername.username == username
        ).first():
            raise HTTPException(
                status_code=409,
                detail="Este username ya está registrado."
            )
        if db.query(AccountEmail).filter(
            AccountEmail.email == email
        ).first():
        
            raise HTTPException(
            status_code=409,
            detail="Este correo electrónico ya está registrado."
        )

        # Generar hash de contraseña.
        password_hash = get_password_hash(usuario.password)

        # ------------------------------------------
        # CREAR PITCHER
        # ------------------------------------------

        if usuario.account_type == "pitcher":

            if not usuario.full_name:
                raise HTTPException(
                    status_code=400,
                    detail="El nombre completo es obligatorio."
                )

            if not usuario.throwing_hand:
                raise HTTPException(
                    status_code=400,
                    detail="Debes seleccionar la mano lanzadora."
                )

            cuenta = Pitcher(
                username=username,
                email=email,
                password_hash=password_hash,
                full_name=usuario.full_name.strip(),
                birth_date=usuario.birth_date,
                height_cm=usuario.height_cm,
                weight_kg=usuario.weight_kg,
                throwing_hand=usuario.throwing_hand,
                experience_level=usuario.experience_level,
                account_status="active"
            )

        # ------------------------------------------
        # CREAR COACH
        # ------------------------------------------

        elif usuario.account_type == "coach":

            if not usuario.full_name:
                raise HTTPException(
                    status_code=400,
                    detail="El nombre completo es obligatorio."
                )

            if not usuario.specialization:
                raise HTTPException(
                    status_code=400,
                    detail="La especialización es obligatoria."
                )

            cuenta = Coach(
                username=username,
                email=email,
                password_hash=password_hash,
                full_name=usuario.full_name.strip(),
                specialization=usuario.specialization.strip(),
                experience_years=usuario.experience_years,
                account_status="active"
            )

        # ------------------------------------------
        # CREAR ACADEMIA
        # ------------------------------------------

        elif usuario.account_type == "academy":

            if not usuario.organization_name:
                raise HTTPException(
                    status_code=400,
                    detail="El nombre de la academia es obligatorio."
                )

            cuenta = Organization(
                username=username,
                email=email,
                password_hash=password_hash,
                organization_name=usuario.organization_name.strip(),
                description=usuario.description,
                account_status="active"
            )

        # ------------------------------------------
        # GUARDAR CUENTA Y USERNAME
        # ------------------------------------------

        db.add(cuenta)
        db.flush()

        registro_username = AccountUsername(
            username=username,
            account_type=usuario.account_type,
            account_id=cuenta.id
        )

        db.add(registro_username)
        registro_email = AccountEmail(
            email=email,
            account_type=usuario.account_type,
            account_id=cuenta.id
        )

        db.add(registro_email)

        db.commit()

        return {
            "mensaje": "Cuenta creada exitosamente.",
            "account_type": usuario.account_type,
            "account_id": str(cuenta.id),
            "username": username
        }

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="No se pudo registrar la cuenta. Comprueba que los datos no estén duplicados."
        )

    except Exception as e:
        db.rollback()
        print("ERROR REAL AL REGISTRAR:", repr(e))
        raise HTTPException(
            status_code=500,
            detail=str(e)
    )

    finally:
        db.close()



@app.post("/login")
def login(datos: LoginSchema):

    db = SessionLocal()

    try:
        username = datos.username.strip().lower()

        cuenta, account_type = buscar_cuenta_por_username(
            db,
            username
        )

        if (
            not cuenta
            or cuenta.account_status != "active"
            or not verify_password(
                datos.password,
                cuenta.password_hash
            )
        ):
            raise HTTPException(
                status_code=401,
                detail="Username o contraseña incorrectos."
            )

        access_token = create_access_token({
            "sub": str(cuenta.id),
            "account_type": account_type,
            "username": username
        })

        return {
            "access_token": access_token,
            "token_type": "bearer",
            "account_type": account_type,
            "account_id": str(cuenta.id),
            "username": username
        }

    finally:
        db.close()

@app.get("/auth/me")
def obtener_usuario_actual(
    usuario_actual: dict = Depends(get_current_user)
):
    return {
        "mensaje": "Autenticación correcta.",
        "usuario": usuario_actual
    }



# ==========================================================
# 4. IDENTIFICACIÓN DEL BRAZO LANZADOR
# ==========================================================

def normalizar_mano_lanzadora(valor):

    if not valor:
        raise ValueError(
            "El pitcher no tiene configurada su mano lanzadora."
        )

    valor = str(valor).strip().lower()

    if valor in ("right", "derecho", "diestra", "derecha", "r"):
        return "right"

    if valor in ("left", "izquierdo", "zurda", "izquierda", "l"):
        return "left"

    raise ValueError(
        f"Mano lanzadora no reconocida: {valor}"
    )


# ==========================================================
# 5. VALIDACIÓN DE LANDMARKS
# ==========================================================

def landmark_confiable(
    landmark,
    threshold=CONFIDENCE_THRESHOLD
):
    visibility = getattr(landmark, "visibility", None)

    if visibility is None:
        return False

    return visibility >= threshold


# ==========================================================
# 6. FUNCIONES BIOMECÁNICAS
# ==========================================================

def calcular_angulo_3puntos(a, b, c):

    a = np.array(a, dtype=np.float64)
    b = np.array(b, dtype=np.float64)
    c = np.array(c, dtype=np.float64)

    vector_1 = a - b
    vector_2 = c - b

    norma_1 = np.linalg.norm(vector_1)
    norma_2 = np.linalg.norm(vector_2)

    if norma_1 == 0 or norma_2 == 0:
        return None

    coseno = np.dot(vector_1, vector_2) / (
        norma_1 * norma_2
    )

    coseno = np.clip(coseno, -1.0, 1.0)

    return round(
        float(np.degrees(np.arccos(coseno))),
        2
    )


def calcular_inclinacion_torso(
    hombro_izq,
    hombro_der,
    cadera_izq,
    cadera_der
):

    mid_hombros = [
        (hombro_izq[0] + hombro_der[0]) / 2,
        (hombro_izq[1] + hombro_der[1]) / 2
    ]

    mid_caderas = [
        (cadera_izq[0] + cadera_der[0]) / 2,
        (cadera_izq[1] + cadera_der[1]) / 2
    ]

    dx = mid_hombros[0] - mid_caderas[0]
    dy = mid_hombros[1] - mid_caderas[1]

    return round(
        float(np.degrees(np.arctan2(abs(dx), abs(dy)))),
        2
    )


def calcular_separacion_cadera_hombro(
    hombro_izq,
    hombro_der,
    cadera_izq,
    cadera_der
):

    vec_hombros = np.array([
        hombro_der[0] - hombro_izq[0],
        hombro_der[1] - hombro_izq[1]
    ])

    vec_caderas = np.array([
        cadera_der[0] - cadera_izq[0],
        cadera_der[1] - cadera_izq[1]
    ])

    norm_h = np.linalg.norm(vec_hombros)
    norm_c = np.linalg.norm(vec_caderas)

    if norm_h == 0 or norm_c == 0:
        return None

    coseno = np.dot(vec_hombros, vec_caderas) / (
        norm_h * norm_c
    )

    coseno = np.clip(coseno, -1.0, 1.0)

    return round(
        float(np.degrees(np.arccos(coseno))),
        2
    )


def evaluar_metrica(
    valor,
    minimo,
    maximo,
    unidad="°",
    mensaje_bajo="",
    mensaje_alto="",
    mensaje_ok=""
):

    if valor is None:
        return {
            "valor": None,
            "unidad": unidad,
            "rango_optimo": f"{minimo}{unidad} - {maximo}{unidad}",
            "estado": "No disponible",
            "evaluacion": "No se pudo obtener una medición confiable."
        }

    if valor < minimo:
        estado = "Bajo"
        feedback = mensaje_bajo

    elif valor > maximo:
        estado = "Alto"
        feedback = mensaje_alto

    else:
        estado = "Dentro del intervalo"
        feedback = mensaje_ok

    return {
        "valor": valor,
        "unidad": unidad,
        "rango_optimo": f"{minimo}{unidad} - {maximo}{unidad}",
        "estado": estado,
        "evaluacion": feedback
    }


# ==========================================================
# 7. PROCESAMIENTO DEL VIDEO
# ==========================================================

def procesar_y_renderizar_video(
    input_path,
    output_path,
    throwing_hand
):

    throwing_hand = normalizar_mano_lanzadora(
        throwing_hand
    )

    mp_pose = mp.solutions.pose
    mp_drawing = mp.solutions.drawing_utils
    mp_styles = mp.solutions.drawing_styles

    cap = cv2.VideoCapture(input_path)

    if not cap.isOpened():
        raise RuntimeError("No se pudo abrir el video.")

    fps_raw = cap.get(cv2.CAP_PROP_FPS)
    fps = float(fps_raw) if fps_raw and fps_raw > 0 else None

    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    if width <= 0 or height <= 0:
        cap.release()
        raise RuntimeError("Dimensiones de video inválidas.")

    fps_output = fps if fps else 30.0

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")

    out = cv2.VideoWriter(
        output_path,
        fourcc,
        fps_output,
        (width, height)
    )

    if not out.isOpened():
        cap.release()
        raise RuntimeError("No se pudo crear el video procesado.")

    if throwing_hand == "right":
        lado_brazo = "RIGHT"
        lado_delantero = "LEFT"
    else:
        lado_brazo = "LEFT"
        lado_delantero = "RIGHT"

    frames_data = []
    frames_cache = []
    frame_index = 0
    frames_con_pose = 0
    frames_con_puntos_validos = 0
    fallos_landmarks = {}

    def landmark(lm, nombre):
        return lm[
            getattr(mp_pose.PoseLandmark, nombre).value
        ]

    def punto(lm, nombre):
        p = landmark(lm, nombre)
        return np.array([
            p.x * width,
            p.y * height
        ], dtype=np.float64)

    try:

        with mp_pose.Pose(
            static_image_mode=False,
            model_complexity=2,
            min_detection_confidence=0.6,
            min_tracking_confidence=0.6
        ) as pose:

            while True:

                ret, frame = cap.read()

                if not ret:
                    break

                rgb = cv2.cvtColor(
                    frame,
                    cv2.COLOR_BGR2RGB
                )

                rgb.flags.writeable = False
                results = pose.process(rgb)
                rgb.flags.writeable = True

                if results.pose_landmarks:
                    lm = results.pose_landmarks.landmark

                    nombres = [
                        f"{lado_brazo}_SHOULDER",
                        f"{lado_brazo}_ELBOW",
                        f"{lado_brazo}_WRIST",
                        f"{lado_brazo}_HIP",
                        f"{lado_delantero}_HIP",
                        f"{lado_delantero}_KNEE",
                        f"{lado_delantero}_ANKLE",
                        "LEFT_SHOULDER",
                        "RIGHT_SHOULDER",
                        "LEFT_HIP",
                        "RIGHT_HIP",
                        "LEFT_ANKLE",
                        "RIGHT_ANKLE"
                    ]

                    if frame_index == 0:
                        print("\n--- CONFIANZA DE LANDMARKS ---")

                        for nombre in set(nombres):
                            p = landmark(lm, nombre)

                            print(
                                f"{nombre}: "
                                f"visibility={getattr(p, 'visibility', None)}, "
                                f"presence={getattr(p, 'presence', None)}"
                            )

                    frames_con_pose += 1

                    invalidos = [
                        nombre for nombre in set(nombres)
                        if not landmark_confiable(landmark(lm, nombre))
                    ]

                    for nombre in invalidos:
                        fallos_landmarks[nombre] = (
                            fallos_landmarks.get(nombre, 0) + 1
                        )

                    puntos_validos = len(invalidos) == 0

                    if puntos_validos:
                       frames_con_puntos_validos += 1

                    if puntos_validos:

                        hombro = punto(lm, f"{lado_brazo}_SHOULDER")
                        codo = punto(lm, f"{lado_brazo}_ELBOW")
                        muneca = punto(lm, f"{lado_brazo}_WRIST")
                        cadera = punto(lm, f"{lado_brazo}_HIP")

                        cadera_del = punto(lm, f"{lado_delantero}_HIP")
                        rodilla = punto(lm, f"{lado_delantero}_KNEE")
                        tobillo_del = punto(lm, f"{lado_delantero}_ANKLE")

                        h_izq = punto(lm, "LEFT_SHOULDER")
                        h_der = punto(lm, "RIGHT_SHOULDER")
                        c_izq = punto(lm, "LEFT_HIP")
                        c_der = punto(lm, "RIGHT_HIP")

                        t_izq = punto(lm, "LEFT_ANKLE")
                        t_der = punto(lm, "RIGHT_ANKLE")

                        ang_codo = calcular_angulo_3puntos(
                            hombro, codo, muneca
                        )

                        ang_hombro = calcular_angulo_3puntos(
                            cadera, hombro, codo
                        )

                        inc_torso = calcular_inclinacion_torso(
                            h_izq, h_der, c_izq, c_der
                        )

                        separacion = calcular_separacion_cadera_hombro(
                            h_izq, h_der, c_izq, c_der
                        )

                        ang_rodilla = calcular_angulo_3puntos(
                            cadera_del, rodilla, tobillo_del
                        )

                        distancia = float(
                            np.linalg.norm(t_izq - t_der)
                        )

                        valores = [
                            ang_codo,
                            ang_hombro,
                            inc_torso,
                            separacion,
                            ang_rodilla
                        ]

                        if all(v is not None for v in valores):

                            frames_data.append({
                                "frame_index": frame_index,
                                "angulo_codo": ang_codo,
                                "angulo_hombro": ang_hombro,
                                "inclinacion_torso": inc_torso,
                                "separacion_cadera_hombro": separacion,
                                "angulo_rodilla": ang_rodilla,
                                "distancia_zancada": distancia,
                                "tobillo_y": float(tobillo_del[1]),
                                "muneca_x": float(muneca[0])
                            })

                            cv2.rectangle(
                                frame,
                                (10, 10),
                                (430, 125),
                                (0, 0, 0),
                                -1
                            )

                            cv2.putText(
                                frame,
                                f"Throwing arm: {throwing_hand}",
                                (20, 35),
                                cv2.FONT_HERSHEY_SIMPLEX,
                                0.6,
                                (255, 255, 255),
                                2
                            )

                            cv2.putText(
                                frame,
                                f"Elbow: {ang_codo:.1f} deg",
                                (20, 60),
                                cv2.FONT_HERSHEY_SIMPLEX,
                                0.6,
                                (0, 255, 0),
                                2
                            )

                            cv2.putText(
                                frame,
                                f"Shoulder: {ang_hombro:.1f} deg",
                                (20, 85),
                                cv2.FONT_HERSHEY_SIMPLEX,
                                0.6,
                                (0, 255, 255),
                                2
                            )

                            cv2.putText(
                                frame,
                                f"Torso: {inc_torso:.1f} deg",
                                (20, 110),
                                cv2.FONT_HERSHEY_SIMPLEX,
                                0.6,
                                (255, 155, 0),
                                2
                            )

                    mp_drawing.draw_landmarks(
                        frame,
                        results.pose_landmarks,
                        mp_pose.POSE_CONNECTIONS,
                        landmark_drawing_spec=(
                            mp_styles.get_default_pose_landmarks_style()
                        )
                    )

                frames_cache.append(frame.copy())
                frame_index += 1

                if not frames_data:
                    print("\n--- DIAGNÓSTICO MEDIAPIPE ---")
                    print(f"Frames con pose detectada: {frames_con_pose}")
                    print(
                        f"Frames con todos los puntos válidos: "
                        f"{frames_con_puntos_validos}"
                    )
                    print("Articulaciones que fallaron:")

                    for nombre, cantidad in sorted(
                        fallos_landmarks.items(),
                        key=lambda x: x[1],
                        reverse=True
                    ):
                        print(f"{nombre}: {cantidad}")

                    raise RuntimeError(
                        "No se detectaron suficientes articulaciones confiables."
                    )
        # --------------------------------------------------
        # Estimación preliminar de Release Point
        # --------------------------------------------------

        munecas_x = [
            f["muneca_x"]
            for f in frames_data
        ]

        if RELEASE_DIRECTION == "max":
            idx_rel = int(np.argmax(munecas_x))
        elif RELEASE_DIRECTION == "min":
            idx_rel = int(np.argmin(munecas_x))
        else:
            raise ValueError("RELEASE_DIRECTION debe ser 'max' o 'min'.")

        # --------------------------------------------------
        # Estimación preliminar de Foot Strike
        # --------------------------------------------------

        frames_anteriores = frames_data[:idx_rel]

        if not frames_anteriores:
            raise RuntimeError(
                "No hay suficientes fotogramas previos al Release estimado."
            )

        idx_fs = max(
            range(len(frames_anteriores)),
            key=lambda i: frames_anteriores[i]["tobillo_y"]
        )

        data_fs = frames_data[idx_fs]
        data_rel = frames_data[idx_rel]

        frame_fs = data_fs["frame_index"]
        frame_rel = data_rel["frame_index"]

        tiempo = None

        if fps and frame_rel >= frame_fs:
            tiempo = round(
                (frame_rel - frame_fs) / fps,
                3
            )

        # --------------------------------------------------
        # Escribir todos los fotogramas
        # --------------------------------------------------

        for i, frame in enumerate(frames_cache):

            if i == frame_fs:
                cv2.putText(
                    frame,
                    "FOOT STRIKE - ESTIMATED",
                    (width // 2 - 180, 60),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0, 0, 255),
                    3
                )

            if i == frame_rel:
                cv2.putText(
                    frame,
                    "RELEASE POINT - ESTIMATED",
                    (width // 2 - 190, 95),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (255, 0, 0),
                    3
                )

            out.write(frame)

        return data_fs, data_rel, tiempo

    finally:
        cap.release()
        out.release()


# ==========================================================
# 8. ENDPOINT DE ANÁLISIS
# ==========================================================

@app.post("/analizar-video/{pitcher_id}")
async def analizar_video(
    pitcher_id: UUID,
    file: UploadFile = File(...),
    usuario_actual: dict = Depends(get_current_user)
):

    session = SessionLocal()
    temp_input_path = None
    output_video_path = None

    try:
        if usuario_actual["account_type"] != "pitcher":
            raise HTTPException(
                status_code=403,
                detail="Solo los pitchers pueden realizar esta operación."
            )

        if usuario_actual["account_id"] != str(pitcher_id):
            raise HTTPException(
                status_code=403,
                detail="No tienes autorización para analizar videos de este pitcher."
            )

        pitcher = (
            session.query(Pitcher)
            .filter(Pitcher.id == pitcher_id)
            .first()
        )

        if not pitcher:
            raise HTTPException(
                status_code=404,
                detail="Pitcher no encontrado."
            )

        nombre_pitcher = pitcher.full_name
        id_pitcher = pitcher.id

        try:
            throwing_hand = normalizar_mano_lanzadora(
                pitcher.throwing_hand
            )
        except ValueError as error:
            raise HTTPException(
                status_code=400,
                detail=str(error)
            )

        if not file.filename:
            raise HTTPException(
                status_code=400,
                detail="Archivo sin nombre válido."
            )

        extension = Path(file.filename).suffix.lower()

        if extension not in {".mp4", ".mov", ".avi", ".m4v"}:
            raise HTTPException(
                status_code=400,
                detail="Formato de video no permitido."
            )

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        unique_id = uuid4().hex[:8]

        temp_input_path = str(
            BASE_DIR / f"temp_{unique_id}{extension}"
        )

        output_filename = (
            f"pitcher_{id_pitcher}_{timestamp}_{unique_id}.mp4"
        )

        output_video_path = str(
            VIDEOS_DIR / output_filename
        )

        with open(temp_input_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        data_fs, data_rel, tiempo = await run_in_threadpool(
            procesar_y_renderizar_video,
            temp_input_path,
            output_video_path,
            throwing_hand
        )

        # --------------------------------------------------
        # Evaluaciones en Foot Strike
        # --------------------------------------------------

        evaluaciones_fs = {
            "angulo_codo": evaluar_metrica(
                data_fs["angulo_codo"], 80, 105,
                mensaje_bajo="Valor inferior al intervalo configurado.",
                mensaje_alto="Valor superior al intervalo configurado.",
                mensaje_ok="Dentro del intervalo configurado."
            ),
            "angulo_hombro": evaluar_metrica(
                data_fs["angulo_hombro"], 85, 105,
                mensaje_bajo="Valor inferior al intervalo configurado.",
                mensaje_alto="Valor superior al intervalo configurado.",
                mensaje_ok="Dentro del intervalo configurado."
            ),
            "separacion_cadera_hombro": evaluar_metrica(
                data_fs["separacion_cadera_hombro"], 25, 60,
                mensaje_bajo="Valor inferior al intervalo configurado.",
                mensaje_alto="Valor superior al intervalo configurado.",
                mensaje_ok="Dentro del intervalo configurado."
            ),
            "inclinacion_torso": evaluar_metrica(
                data_fs["inclinacion_torso"], 0, 20,
                mensaje_bajo="Valor inferior al intervalo configurado.",
                mensaje_alto="Valor superior al intervalo configurado.",
                mensaje_ok="Dentro del intervalo configurado."
            ),
            "angulo_rodilla": evaluar_metrica(
                data_fs["angulo_rodilla"], 85, 105,
                mensaje_bajo="Valor inferior al intervalo configurado.",
                mensaje_alto="Valor superior al intervalo configurado.",
                mensaje_ok="Dentro del intervalo configurado."
            )
        }

        # --------------------------------------------------
        # Evaluaciones en Release Point
        # --------------------------------------------------

        evaluaciones_release = {
            "angulo_codo": evaluar_metrica(
                data_rel["angulo_codo"], 120, 150,
                mensaje_bajo="Valor inferior al intervalo configurado.",
                mensaje_alto="Valor superior al intervalo configurado.",
                mensaje_ok="Dentro del intervalo configurado."
            ),
            "inclinacion_torso": evaluar_metrica(
                data_rel["inclinacion_torso"], 10, 35,
                mensaje_bajo="Valor inferior al intervalo configurado.",
                mensaje_alto="Valor superior al intervalo configurado.",
                mensaje_ok="Dentro del intervalo configurado."
            )
        }

        resumen = (
            f"Foot Strike - Codo: "
            f"{evaluaciones_fs['angulo_codo']['estado']} | "
            f"Separación: "
            f"{evaluaciones_fs['separacion_cadera_hombro']['estado']}"
        )

        # --------------------------------------------------
        # Guardar análisis en PostgreSQL
        # --------------------------------------------------

        nuevo_analisis = AnalisisBiomecanico(
            pitcher_id=id_pitcher,
            video_filename=output_filename,
            angulo_codo=data_fs["angulo_codo"],
            angulo_hombro=data_fs["angulo_hombro"],
            inclinacion_torso=data_fs["inclinacion_torso"],
            separacion_cadera_hombro=data_fs["separacion_cadera_hombro"],
            angulo_rodilla=data_fs["angulo_rodilla"],
            distancia_zancada=data_fs["distancia_zancada"],
            tiempo_pie_a_liberacion=tiempo,
            sugerencia=resumen
        )

        session.add(nuevo_analisis)
        session.commit()
        session.refresh(nuevo_analisis)

        return {
            "estado": "Exitoso",
            "pitcher_id": str(id_pitcher),
            "pitcher_nombre": nombre_pitcher,
            "analisis_id": str(nuevo_analisis.id),
            "video_procesado_url": (
                f"/descargar-video/{output_filename}"
            ),
            "tiempo_pie_a_liberacion": tiempo,
            "fases_biomecanicas": {
                "foot_strike": evaluaciones_fs,
                "release_point": evaluaciones_release
            }
        }

    except HTTPException:
        session.rollback()
        raise

    except Exception as error:
        session.rollback()

        # Si falla el análisis, eliminar un video incompleto.
        if output_video_path and os.path.exists(output_video_path):
            os.remove(output_video_path)

        raise HTTPException(
            status_code=500,
            detail=f"Error al procesar el análisis: {str(error)}"
        )

    finally:
        session.close()

        if temp_input_path and os.path.exists(temp_input_path):
            os.remove(temp_input_path)

        await file.close()


# ==========================================================
# 9. DESCARGA DEL VIDEO PROCESADO
# ==========================================================

@app.get("/descargar-video/{filename}")
async def descargar_video(
    filename: str,
    usuario_actual: dict = Depends(get_current_user)
):
    nombre = Path(filename).name

    if nombre != filename:
        raise HTTPException(
            status_code=400,
            detail="Nombre de archivo inválido."
        )

    if usuario_actual["account_type"] != "pitcher":
        raise HTTPException(
            status_code=403,
            detail="No tienes permiso para descargar este video."
        )

    session = SessionLocal()

    try:
        analisis = (
            session.query(AnalisisBiomecanico)
            .filter(
                AnalisisBiomecanico.video_filename == nombre,
                AnalisisBiomecanico.pitcher_id == UUID(
                    usuario_actual["account_id"]
                )
            )
            .first()
        )

        if not analisis:
            raise HTTPException(
                status_code=403,
                detail="No tienes autorización para acceder a este video."
            )

        ruta = VIDEOS_DIR / nombre

        if not ruta.is_file():
            raise HTTPException(
                status_code=404,
                detail="El video no existe."
            )

        return FileResponse(
            path=str(ruta),
            media_type="video/mp4",
            headers={
                "Content-Disposition": "inline"
            }
        )

    finally:
        session.close()