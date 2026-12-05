import re
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.database.session import get_db
from backend.database.models import UserDB, CandidateDB, RecruiterProfileDB, CompanyDB
from backend.auth.security import hash_password, verify_password, create_token, get_current_user

router = APIRouter(prefix="/auth", tags=["Authentication"])

PUBLIC_ROLES = ("CANDIDATE", "RECRUITER")  # Company admin / platform admin are not self-service
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
DEMO_EMAILS = {"CANDIDATE": "alex.rivera@example.com", "RECRUITER": "sarah.recruiter@example.com"}


class RegisterRequest(BaseModel):
    name: str
    email: str
    password: str
    role: str = "CANDIDATE"
    company_name: Optional[str] = None


class LoginRequest(BaseModel):
    email: str
    password: str


def _session_payload(user: UserDB, db: Session) -> dict:
    cand_id = None
    if user.role == "CANDIDATE":
        cand = db.query(CandidateDB).filter(CandidateDB.user_id == user.id).first()
        cand_id = cand.id if cand else None
    company_name = None
    if user.company_id:
        comp = db.query(CompanyDB).filter(CompanyDB.id == user.company_id).first()
        company_name = comp.name if comp else None
    return {"user_id": user.id, "name": user.name, "email": user.email, "role": user.role,
            "company_id": user.company_id, "company_name": company_name, "candidate_id": cand_id,
            "access_token": create_token(user.id, user.role, user.company_id)}


def _validate_registration(req: RegisterRequest, role: str, email: str, db: Session):
    if role not in PUBLIC_ROLES:
        raise HTTPException(status_code=400, detail="Choose either Candidate or Recruiter.")
    if not req.name.strip():
        raise HTTPException(status_code=400, detail="Please enter your name.")
    if not EMAIL_RE.match(email):
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")
    if len(req.password) < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters.")
    if db.query(UserDB).filter(UserDB.email == email).first():
        raise HTTPException(status_code=400, detail="An account with this email already exists.")


def _ensure_recruiter_company(req: RegisterRequest, role: str, db: Session) -> Optional[str]:
    if role != "RECRUITER":
        return None
    cname = (req.company_name or "").strip() or f"{req.name.strip()} Hiring"
    company = db.query(CompanyDB).filter(CompanyDB.name == cname).first()
    if not company:
        company = CompanyDB(id=f"comp_{uuid.uuid4().hex[:8]}", name=cname, industry="Technology",
                            description=f"{cname} hiring workspace.")
        db.add(company)
        db.flush()
    return company.id


def _create_role_profile(user: UserDB, role: str, email: str, company_id: Optional[str], db: Session):
    if role == "CANDIDATE":
        db.add(CandidateDB(id=f"cand_{uuid.uuid4().hex[:8]}", user_id=user.id, name=user.name, email=email))
    else:
        db.add(RecruiterProfileDB(id=f"rec_{user.id}", user_id=user.id, company_id=company_id, title="Recruiter"))


@router.post("/register")
def register_user(req: RegisterRequest, db: Session = Depends(get_db)):
    role = req.role.upper()
    email = req.email.strip().lower()
    _validate_registration(req, role, email, db)

    user_id = f"user_{uuid.uuid4().hex[:8]}"
    company_id = _ensure_recruiter_company(req, role, db)
    user = UserDB(id=user_id, email=email, name=req.name.strip(), hashed_password=hash_password(req.password),
                  role=role, company_id=company_id)
    db.add(user)
    db.flush()
    _create_role_profile(user, role, email, company_id, db)
    db.commit()
    return _session_payload(user, db)


@router.post("/login")
def login_user(req: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(UserDB).filter(UserDB.email == req.email.strip().lower()).first()
    if not user or not verify_password(req.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Incorrect email or password.")
    return _session_payload(user, db)


@router.get("/me")
def get_me(user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    p = _session_payload(user, db)
    p.pop("access_token", None)
    return p


@router.post("/demo-login/{role}")
def demo_login(role: str, db: Session = Depends(get_db)):
    role_upper = role.upper()
    email = DEMO_EMAILS.get(role_upper)
    user = db.query(UserDB).filter(UserDB.email == email).first() if email else None
    if not user:
        raise HTTPException(status_code=404, detail=f"No demo account available for role {role}.")
    return _session_payload(user, db)
