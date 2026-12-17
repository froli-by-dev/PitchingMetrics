
import os
from datetime import datetime, timedelta, timezone
from jose import JWTError
from sqlalchemy.orm import Session
from uuid import UUID

from base_de_datos import (
    get_db,
    AccountUsername,
    Pitcher,
    Coach,
    Organization
)
from jose import jwt
from passlib.context import CryptContext
from fastapi import HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

SECRET_KEY = os.getenv("SECRET_KEY")

if not SECRET_KEY:
    raise RuntimeError("Falta configurar SECRET_KEY.")

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30


pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)


def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password):
    return pwd_context.hash(password)


def create_access_token(data: dict):
    to_encode = data.copy()

    expire = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    to_encode.update({"exp": expire})

    return jwt.encode(
        to_encode,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


def decode_access_token(token: str):
    return jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM]
    )

# ==========================================
# AUTENTICACIÓN DE SOLICITUDES
# ==========================================

bearer_scheme = HTTPBearer(auto_error=False)

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db)
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Se requiere autenticación.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    token = credentials.credentials

    try:
        payload = decode_access_token(token)
    except JWTError:
        raise HTTPException(
            status_code=401,
            detail="Token inválido o expirado.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    account_id = payload.get("sub")
    account_type = payload.get("account_type")
    username = payload.get("username")

    if not account_id or not username or account_type not in (
        "pitcher", "coach", "academy"
    ):
        raise HTTPException(
            status_code=401,
            detail="Token inválido."
        )

    try:
        account_uuid = UUID(account_id)
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=401,
            detail="Identificador de cuenta inválido."
        )

    registro = db.query(AccountUsername).filter(
        AccountUsername.username == username,
        AccountUsername.account_id == account_uuid,
        AccountUsername.account_type == account_type
    ).first()

    if not registro:
        raise HTTPException(
            status_code=401,
            detail="La cuenta ya no está registrada."
        )

    modelos = {
        "pitcher": Pitcher,
        "coach": Coach,
        "academy": Organization
    }

    modelo = modelos[account_type]

    cuenta = db.query(modelo).filter(
        modelo.id == account_uuid
    ).first()

    if not cuenta or cuenta.account_status != "active":
        raise HTTPException(
            status_code=401,
            detail="La cuenta no existe o está desactivada."
        )

    return {
        "account_id": str(cuenta.id),
        "account_type": account_type,
        "username": username
    }