import base64
import hashlib
import hmac
import json
import os
import time
from typing import Optional, List
from fastapi import Depends, HTTPException, Header, status
from sqlalchemy.orm import Session
from backend.config import settings
from backend.database.session import get_db
from backend.database.models import UserDB, CandidateDB

_ITER = 120_000


def hash_password(password: str) -> str:
    salt = os.urandom(16).hex()
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), _ITER).hex()
    return f"pbkdf2${_ITER}${salt}${dk}"


def verify_password(password: str, stored: str) -> bool:
    if not stored:
        return False
    if stored.startswith("pbkdf2$"):
        _, it, salt, dk = stored.split("$")
        calc = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(it)).hex()
        return hmac.compare_digest(calc, dk)
    legacy = hashlib.sha256((password + "skill_lens_ai_secret_key_2026").encode()).hexdigest()  # pre-2.0 accounts
    return hmac.compare_digest(legacy, stored)


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def _unb64(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def create_token(user_id: str, role: str, company_id: Optional[str] = None, ttl_hours: Optional[int] = None) -> str:
    payload = {"sub": user_id, "role": role, "company_id": company_id,
               "exp": int(time.time() + 3600 * (ttl_hours or settings.TOKEN_TTL_HOURS))}
    body = _b64(json.dumps(payload, separators=(",", ":")).encode())
    sig = _b64(hmac.new(settings.SECRET_KEY.encode(), body.encode(), hashlib.sha256).digest())
    return f"{body}.{sig}"


def decode_token(token: str) -> Optional[dict]:
    try:
        body, sig = token.split(".")
        good = _b64(hmac.new(settings.SECRET_KEY.encode(), body.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(sig, good):
            return None
        payload = json.loads(_unb64(body))
        if payload.get("exp", 0) < time.time():
            return None
        return payload
    except Exception:
        return None


def get_current_user(authorization: Optional[str] = Header(None), db: Session = Depends(get_db)) -> UserDB:
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Please sign in to continue.")
    payload = decode_token(authorization.replace("Bearer ", "").strip())
    if not payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Your session has expired. Please sign in again.")
    user = db.query(UserDB).filter(UserDB.id == payload.get("sub")).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account not found.")
    return user


def get_optional_user(authorization: Optional[str] = Header(None), db: Session = Depends(get_db)) -> Optional[UserDB]:
    if not authorization:
        return None
    payload = decode_token(authorization.replace("Bearer ", "").strip())
    return db.query(UserDB).filter(UserDB.id == payload.get("sub")).first() if payload else None


def require_role(allowed_roles: List[str]):
    def role_checker(current_user: UserDB = Depends(get_current_user)) -> UserDB:
        if current_user.role not in allowed_roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Access denied. Requires role: {', '.join(allowed_roles)}")
        return current_user
    return role_checker


RECRUITER_ROLES = ["RECRUITER", "COMPANY_ADMIN", "PLATFORM_ADMIN"]


def verify_candidate_ownership(user: UserDB, candidate_id: str, db: Session):
    if user.role in RECRUITER_ROLES:
        return
    cand = db.query(CandidateDB).filter(CandidateDB.user_id == user.id).first()
    if not cand or cand.id != candidate_id:
        raise HTTPException(status_code=403, detail="You can only access your own candidate profile.")


def verify_company_access(user: UserDB, company_id: str):
    if user.role == "PLATFORM_ADMIN":
        return
    if user.company_id != company_id:
        raise HTTPException(status_code=403, detail="Forbidden: Access denied to another company's data.")
