"""Autenticacion JWT (flujo client-credentials, como el conector de WhatsApp) y verificacion de token."""
import hmac
import time

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .config import get_settings

bearer = HTTPBearer(auto_error=False)


def issue_token(client_id, client_secret):
    s = get_settings()
    ok = hmac.compare_digest(client_id, s.client_id) and hmac.compare_digest(client_secret, s.client_secret)
    if not ok:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Credenciales invalidas")
    now = int(time.time())
    payload = {"sub": client_id, "iat": now, "exp": now + s.jwt_ttl_seconds, "scope": "intents:predict"}
    return jwt.encode(payload, s.jwt_secret, algorithm="HS256"), s.jwt_ttl_seconds


def require_auth(creds: HTTPAuthorizationCredentials = Depends(bearer)):
    if creds is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Falta token Bearer", headers={"WWW-Authenticate": "Bearer"})
    try:
        return jwt.decode(creds.credentials, get_settings().jwt_secret, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token expirado", headers={"WWW-Authenticate": "Bearer"})
    except jwt.InvalidTokenError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token invalido", headers={"WWW-Authenticate": "Bearer"})
