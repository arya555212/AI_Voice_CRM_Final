import os
import re
import secrets
from datetime import datetime
from typing import Optional

import httpx
from .telnyx_service import get_telnyx_config_status
from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import (
    HTMLResponse,
    RedirectResponse,
    JSONResponse,
)
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from passlib.context import CryptContext

from sqlalchemy import (
    create_engine,
    String,
    Integer,
    DateTime,
    Text,
    select,
    or_,
)

from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    sessionmaker,
)


# ============================================================
# CONFIGURATION
# ============================================================

BASE = os.path.dirname(os.path.abspath(__file__))

DB_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./crm.db"
)

engine = create_engine(
    DB_URL,
    connect_args={"check_same_thread": False}
    if DB_URL.startswith("sqlite")
    else {}
)

SessionLocal = sessionmaker(
    bind=engine
)

# PBKDF2 password hashing
pwd = CryptContext(
    schemes=["pbkdf2_sha256"],
    deprecated="auto"
)


# ============================================================
# DATABASE BASE
# ============================================================

class Base(DeclarativeBase):
    pass


# ============================================================
# USER MODEL
# ============================================================

class User(Base):

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    username: Mapped[str] = mapped_column(
        String(80),
        unique=True
    )

    password_hash: Mapped[str] = mapped_column(
        String(255)
    )


# ============================================================
# CONTACT MODEL
# ============================================================

class Contact(Base):

    __tablename__ = "contacts"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    name: Mapped[str] = mapped_column(
        String(120)
    )

    email: Mapped[str] = mapped_column(
        String(160),
        default=""
    )

    phone: Mapped[str] = mapped_column(
        String(50),
        default=""
    )

    company: Mapped[str] = mapped_column(
        String(120),
        default=""
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow
    )


# ============================================================
# LEAD MODEL
# ============================================================

class Lead(Base):

    __tablename__ = "leads"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    name: Mapped[str] = mapped_column(
        String(120)
    )

    company: Mapped[str] = mapped_column(
        String(120),
        default=""
    )

    email: Mapped[str] = mapped_column(
        String(160),
        default=""
    )

    status: Mapped[str] = mapped_column(
        String(40),
        default="New"
    )

    notes: Mapped[str] = mapped_column(
        Text,
        default=""
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow
    )


# ============================================================
# CALL HISTORY MODEL
# ============================================================

class CallHistory(Base):

    __tablename__ = "call_history"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    contact_name: Mapped[str] = mapped_column(
        String(120),
        default=""
    )

    phone: Mapped[str] = mapped_column(
        String(50),
        default=""
    )

    call_type: Mapped[str] = mapped_column(
        String(30),
        default="AI Call"
    )

    duration_seconds: Mapped[int] = mapped_column(
        Integer,
        default=0
    )

    result: Mapped[str] = mapped_column(
        String(40),
        default="Pending"
    )

    lead_status: Mapped[str] = mapped_column(
        String(40),
        default="Not a Lead"
    )

    ai_summary: Mapped[str] = mapped_column(
        Text,
        default=""
    )

    keywords: Mapped[str] = mapped_column(
        Text,
        default=""
    )

    recall_required: Mapped[str] = mapped_column(
        String(10),
        default="No"
    )

    follow_up_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime,
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow
    )


# ============================================================
# CHAT HISTORY MODEL
# ============================================================

class ChatHistory(Base):

    __tablename__ = "chat_history"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    contact_name: Mapped[str] = mapped_column(
        String(120),
        default=""
    )

    contact_phone: Mapped[str] = mapped_column(
        String(50),
        default=""
    )

    message: Mapped[str] = mapped_column(
        Text,
        default=""
    )

    ai_reply: Mapped[str] = mapped_column(
        Text,
        default=""
    )

    ai_summary: Mapped[str] = mapped_column(
        Text,
        default=""
    )

    keywords: Mapped[str] = mapped_column(
        Text,
        default=""
    )

    lead_status: Mapped[str] = mapped_column(
        String(40),
        default="Unknown"
    )

    follow_up_required: Mapped[str] = mapped_column(
        String(10),
        default="No"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow
    )


# ============================================================
# VOICE ARCHITECTURE MODEL
# ============================================================

class VoiceArchitecture(Base):

    __tablename__ = "voice_architecture"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    # Healthcare, Retail, Banking, etc.
    industry: Mapped[str] = mapped_column(
        String(100),
        default=""
    )

    # Sales Agent, Customer Support, Receptionist, etc.
    voice_type: Mapped[str] = mapped_column(
        String(100),
        default=""
    )

    # Female, Male, Neutral
    voice_gender: Mapped[str] = mapped_column(
        String(30),
        default=""
    )

    # Human-like, Robotic, Natural, Professional
    voice_style: Mapped[str] = mapped_column(
        String(50),
        default=""
    )

    # Inbound, Outbound, Both
    usage_area: Mapped[str] = mapped_column(
        String(100),
        default=""
    )

    # ElevenLabs, Telnyx, etc.
    voice_provider: Mapped[str] = mapped_column(
        String(100),
        default=""
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow
    )


# ============================================================
# CREATE DATABASE TABLES
# ============================================================

Base.metadata.create_all(engine)


# ============================================================
# CREATE DEFAULT ADMIN
# ============================================================

with SessionLocal() as db:

    admin = db.scalar(
        select(User).where(
            User.username == "admin"
        )
    )

    if not admin:

        db.add(
            User(
                username="admin",
                password_hash=pwd.hash("admin123")
            )
        )

        db.commit()


# ============================================================
# FASTAPI APPLICATION
# ============================================================

app = FastAPI(
    title="AI Voice CRM"
)
# ============================================================
# TELNYX CONFIGURATION STATUS
# ============================================================

@app.get("/api/telnyx/config-status")
async def telnyx_config_status():

    return {
        "success": True,
        "telnyx": get_telnyx_config_status()
    }
# ============================================================
# TELNYX WEBHOOK - TEMPORARILY BLOCKED
# ============================================================

@app.post("/api/telnyx/webhook")
async def telnyx_webhook():

    return JSONResponse(
        status_code=403,
        content={
            "success": False,
            "status": "verification_not_configured",
            "message": "Telnyx webhook verification is not configured. Event rejected."
        }
    )
# ============================================================
# STATIC FILES
# ============================================================

static_directory = os.path.join(
    BASE,
    "static"
)

os.makedirs(
    static_directory,
    exist_ok=True
)

app.mount(
    "/static",
    StaticFiles(directory=static_directory),
    name="static"
)


# ============================================================
# TEMPLATES
# ============================================================

templates = Jinja2Templates(
    directory=os.path.join(
        BASE,
        "templates"
    )
)


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def logged_in(request: Request):

    return bool(
        request.cookies.get(
            "crm_session"
        )
    )


def guard(request: Request):

    if not logged_in(request):

        return RedirectResponse(
            "/login",
            status_code=303
        )

    return None


def ctx(request: Request, **kw):

    return {
        "request": request,
        **kw
    }


# ============================================================
# LOGIN PAGE
# ============================================================

@app.get(
    "/login",
    response_class=HTMLResponse
)
def login_page(request: Request):

    if logged_in(request):

        return RedirectResponse(
            "/",
            status_code=303
        )

    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context=ctx(request)
    )


# ============================================================
# LOGIN
# ============================================================

@app.post("/login")
def login(
    username: str = Form(...),
    password: str = Form(...)
):

    with SessionLocal() as db:

        user = db.scalar(
            select(User).where(
                User.username == username
            )
        )

    if not user:

        return RedirectResponse(
            "/login?error=1",
            status_code=303
        )

    if not pwd.verify(
        password,
        user.password_hash
    ):

        return RedirectResponse(
            "/login?error=1",
            status_code=303
        )

    response = RedirectResponse(
        "/",
        status_code=303
    )

    response.set_cookie(
        key="crm_session",
        value=secrets.token_urlsafe(24),
        httponly=True,
        samesite="lax"
    )

    return response


# ============================================================
# LOGOUT
# ============================================================

@app.get("/logout")
def logout():

    response = RedirectResponse(
        "/login",
        status_code=303
    )

    response.delete_cookie(
        "crm_session"
    )

    return response


# ============================================================
# DASHBOARD
# ============================================================

@app.get(
    "/",
    response_class=HTMLResponse
)
def dashboard(request: Request):

    g = guard(request)

    if g:
        return g

    with SessionLocal() as db:

        contacts = db.query(
            Contact
        ).count()

        leads = db.query(
            Lead
        ).count()

        new = db.query(
            Lead
        ).filter_by(
            status="New"
        ).count()

        total_calls = db.query(
            CallHistory
        ).count()

        successful_calls = db.query(
            CallHistory
        ).filter_by(
            result="Successful"
        ).count()

        unsuccessful_calls = db.query(
            CallHistory
        ).filter_by(
            result="Unsuccessful"
        ).count()

        follow_ups = db.query(
            CallHistory
        ).filter_by(
            recall_required="Yes"
        ).count()

        voice_configurations = db.query(
            VoiceArchitecture
        ).count()

        latest_voice = db.scalars(
            select(VoiceArchitecture).order_by(
                VoiceArchitecture.id.desc()
            )
        ).first()

        recent_calls = db.scalars(
            select(CallHistory).order_by(
                CallHistory.id.desc()
            ).limit(5)
        ).all()

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context=ctx(
            request,
            contacts=contacts,
            leads=leads,
            new=new,
            total_calls=total_calls,
            successful_calls=successful_calls,
            unsuccessful_calls=unsuccessful_calls,
            follow_ups=follow_ups,
            voice_configurations=voice_configurations,
            latest_voice=latest_voice,
            recent_calls=recent_calls
        )
    )


# ============================================================
# CONTACTS PAGE
# ============================================================

@app.get(
    "/contacts",
    response_class=HTMLResponse
)
def contacts(
    request: Request,
    q: str = ""
):

    g = guard(request)

    if g:
        return g

    with SessionLocal() as db:

        stmt = select(Contact)

        if q:

            stmt = stmt.where(
                or_(
                    Contact.name.ilike(f"%{q}%"),
                    Contact.email.ilike(f"%{q}%"),
                    Contact.phone.ilike(f"%{q}%"),
                    Contact.company.ilike(f"%{q}%")
                )
            )

        rows = db.scalars(
            stmt.order_by(
                Contact.id.desc()
            )
        ).all()

    return templates.TemplateResponse(
        request=request,
        name="contacts.html",
        context=ctx(
            request,
            contacts=rows,
            q=q
        )
    )


# ============================================================
# ADD CONTACT
# ============================================================

@app.post("/contacts")
def add_contact(
    request: Request,
    name: str = Form(...),
    email: str = Form(""),
    phone: str = Form(""),
    company: str = Form("")
):

    g = guard(request)

    if g:
        return g

    with SessionLocal() as db:

        db.add(
            Contact(
                name=name,
                email=email,
                phone=phone,
                company=company
            )
        )

        db.commit()

    return RedirectResponse(
        "/contacts",
        status_code=303
    )


# ============================================================
# EDIT CONTACT
# ============================================================

@app.post("/contacts/{id}/edit")
def edit_contact(
    request: Request,
    id: int,
    name: str = Form(...),
    email: str = Form(""),
    phone: str = Form(""),
    company: str = Form("")
):

    g = guard(request)

    if g:
        return g

    with SessionLocal() as db:

        contact = db.get(
            Contact,
            id
        )

        if not contact:

            raise HTTPException(
                status_code=404,
                detail="Contact not found"
            )

        contact.name = name
        contact.email = email
        contact.phone = phone
        contact.company = company

        db.commit()

    return RedirectResponse(
        "/contacts",
        status_code=303
    )


# ============================================================
# DELETE CONTACT
# ============================================================

@app.post("/contacts/{id}/delete")
def delete_contact(
    request: Request,
    id: int
):

    g = guard(request)

    if g:
        return g

    with SessionLocal() as db:

        contact = db.get(
            Contact,
            id
        )

        if contact:

            db.delete(contact)
            db.commit()

    return RedirectResponse(
        "/contacts",
        status_code=303
    )


# ============================================================
# LEADS PAGE
# ============================================================

@app.get(
    "/leads",
    response_class=HTMLResponse
)
def leads(request: Request):

    g = guard(request)

    if g:
        return g

    with SessionLocal() as db:

        rows = db.scalars(
            select(Lead).order_by(
                Lead.id.desc()
            )
        ).all()

    return templates.TemplateResponse(
        request=request,
        name="leads.html",
        context=ctx(
            request,
            leads=rows
        )
    )


# ============================================================
# ADD LEAD
# ============================================================

@app.post("/leads")
def add_lead(
    request: Request,
    name: str = Form(...),
    company: str = Form(""),
    email: str = Form(""),
    status: str = Form("New"),
    notes: str = Form("")
):

    g = guard(request)

    if g:
        return g

    with SessionLocal() as db:

        db.add(
            Lead(
                name=name,
                company=company,
                email=email,
                status=status,
                notes=notes
            )
        )

        db.commit()

    return RedirectResponse(
        "/leads",
        status_code=303
    )


# ============================================================
# UPDATE LEAD STATUS
# ============================================================

@app.post("/leads/{id}/status")
def lead_status(
    request: Request,
    id: int,
    status: str = Form(...)
):

    g = guard(request)

    if g:
        return g

    with SessionLocal() as db:

        lead = db.get(
            Lead,
            id
        )

        if lead:

            lead.status = status
            db.commit()

    return RedirectResponse(
        "/leads",
        status_code=303
    )


# ============================================================
# DELETE LEAD
# ============================================================

@app.post("/leads/{id}/delete")
def delete_lead(
    request: Request,
    id: int
):

    g = guard(request)

    if g:
        return g

    with SessionLocal() as db:

        lead = db.get(
            Lead,
            id
        )

        if lead:

            db.delete(lead)
            db.commit()

    return RedirectResponse(
        "/leads",
        status_code=303
    )


# ============================================================
# CALL HISTORY PAGE
# ============================================================

@app.get(
    "/calls",
    response_class=HTMLResponse
)
def calls(
    request: Request,
    q: str = ""
):

    g = guard(request)

    if g:
        return g

    with SessionLocal() as db:

        stmt = select(CallHistory)

        if q:

            stmt = stmt.where(
                or_(
                    CallHistory.contact_name.ilike(
                        f"%{q}%"
                    ),
                    CallHistory.phone.ilike(
                        f"%{q}%"
                    ),
                    CallHistory.result.ilike(
                        f"%{q}%"
                    ),
                    CallHistory.ai_summary.ilike(
                        f"%{q}%"
                    ),
                    CallHistory.keywords.ilike(
                        f"%{q}%"
                    )
                )
            )

        rows = db.scalars(
            stmt.order_by(
                CallHistory.id.desc()
            )
        ).all()

    return templates.TemplateResponse(
        request=request,
        name="calls.html",
        context=ctx(
            request,
            calls=rows,
            q=q
        )
    )


# ============================================================
# ADD CALL RECORD
# ============================================================

@app.post("/calls")
def add_call(
    request: Request,
    contact_name: str = Form(""),
    phone: str = Form(""),
    call_type: str = Form("AI Call"),
    duration_seconds: int = Form(0),
    result: str = Form("Pending"),
    lead_status: str = Form("Not a Lead"),
    ai_summary: str = Form(""),
    keywords: str = Form(""),
    recall_required: str = Form("No"),
    follow_up_date: str = Form("")
):

    g = guard(request)

    if g:
        return g

    follow_date = None

    if follow_up_date:

        try:

            follow_date = datetime.strptime(
                follow_up_date,
                "%Y-%m-%d"
            )

        except ValueError:

            follow_date = None

    with SessionLocal() as db:

        db.add(
            CallHistory(
                contact_name=contact_name,
                phone=phone,
                call_type=call_type,
                duration_seconds=duration_seconds,
                result=result,
                lead_status=lead_status,
                ai_summary=ai_summary,
                keywords=keywords,
                recall_required=recall_required,
                follow_up_date=follow_date
            )
        )

        db.commit()

    return RedirectResponse(
        "/calls",
        status_code=303
    )


# ============================================================
# DELETE CALL RECORD
# ============================================================

@app.post("/calls/{id}/delete")
def delete_call(
    request: Request,
    id: int
):

    g = guard(request)

    if g:
        return g

    with SessionLocal() as db:

        call = db.get(
            CallHistory,
            id
        )

        if call:

            db.delete(call)
            db.commit()

    return RedirectResponse(
        "/calls",
        status_code=303
    )


# ============================================================
# VOICE ARCHITECTURE PAGE
# ============================================================

@app.get(
    "/voice-architecture",
    response_class=HTMLResponse
)
def voice_architecture_page(request: Request):

    g = guard(request)

    if g:
        return g

    with SessionLocal() as db:

        voices = db.scalars(
            select(VoiceArchitecture).order_by(
                VoiceArchitecture.id.desc()
            )
        ).all()

    return templates.TemplateResponse(
        request=request,
        name="voice_architecture.html",
        context=ctx(
            request,
            voices=voices
        )
    )


# ============================================================
# ADD VOICE ARCHITECTURE
# ============================================================

@app.post("/voice-architecture")
def add_voice_architecture(
    request: Request,
    industry: str = Form(...),
    voice_type: str = Form(...),
    voice_gender: str = Form(...),
    voice_style: str = Form(...),
    usage_area: str = Form(...),
    voice_provider: str = Form("")
):

    g = guard(request)

    if g:
        return g

    with SessionLocal() as db:

        db.add(
            VoiceArchitecture(
                industry=industry,
                voice_type=voice_type,
                voice_gender=voice_gender,
                voice_style=voice_style,
                usage_area=usage_area,
                voice_provider=voice_provider
            )
        )

        db.commit()

    return RedirectResponse(
        "/voice-architecture",
        status_code=303
    )


# ============================================================
# DELETE VOICE ARCHITECTURE
# ============================================================

@app.post("/voice-architecture/{id}/delete")
def delete_voice_architecture(
    request: Request,
    id: int
):

    g = guard(request)

    if g:
        return g

    with SessionLocal() as db:

        voice = db.get(
            VoiceArchitecture,
            id
        )

        if voice:

            db.delete(voice)
            db.commit()

    return RedirectResponse(
        "/voice-architecture",
        status_code=303
    )


# ============================================================
# INBOUND AND OUTBOUND CALLING - LOCAL SIMULATION
# ============================================================

# This is a local workflow simulation only. It does not connect to
# Telnyx, place telephone calls, receive calls, or transmit audio.
# The state is held in memory and resets when the server restarts.
# One active simulated call is allowed at a time.
_active_call = None


def _valid_phone(phone: str) -> bool:
    return bool(
        re.fullmatch(
            r"\+?[0-9\s()\-]{7,30}",
            phone or ""
        )
    )


def _find_contact_name(phone: str) -> str:
    normalized = re.sub(r"\D", "", phone or "")

    with SessionLocal() as db:
        contacts = db.scalars(
            select(Contact)
        ).all()

        for contact in contacts:
            contact_phone = re.sub(
                r"\D",
                "",
                contact.phone or ""
            )

            if contact_phone == normalized:
                return contact.name

    return "Unknown Caller"


def _active_call_response():
    if not _active_call:
        return {
            "success": True,
            "active_call": False,
            "calling_enabled": False,
            "simulation_enabled": True,
            "call": None,
            "status": "No Active Call"
        }

    return {
        "success": True,
        "active_call": True,
        "calling_enabled": False,
        "simulation_enabled": True,
        "call": {
            "direction": _active_call["direction"],
            "contact_name": _active_call["contact_name"],
            "phone": _active_call["phone"],
            "status": _active_call["status"]
        },
        "status": _active_call["status"]
    }


def _save_active_call(result: str):
    """Save the active simulated call to Call History and clear its state."""
    global _active_call

    if not _active_call:
        return None

    call_data = _active_call.copy()
    answered_at = call_data.get("answered_at")

    duration = 0
    if answered_at:
        duration = max(
            0,
            int(
                (datetime.utcnow() - answered_at).total_seconds()
            )
        )

    if call_data["direction"] == "inbound":
        call_type = "Inbound (Simulated)"
    else:
        call_type = "Outbound (Simulated)"

    with SessionLocal() as db:
        db.add(
            CallHistory(
                contact_name=call_data["contact_name"],
                phone=call_data["phone"],
                call_type=call_type,
                duration_seconds=duration,
                result=result,
                lead_status="Not a Lead",
                ai_summary=(
                    f"{call_type}. "
                    "No real telephone connection or audio was used."
                ),
                keywords=f"simulated, {call_data['direction']}",
                recall_required="No"
            )
        )
        db.commit()

    _active_call = None

    return {
        "saved": True,
        "duration_seconds": duration
    }


# -------------------------
# INBOUND CALLING PAGE
# -------------------------

@app.get(
    "/inbound",
    response_class=HTMLResponse
)
def inbound(request: Request):

    g = guard(request)

    if g:
        return g

    return templates.TemplateResponse(
        request=request,
        name="inbound.html",
        context=ctx(request)
    )


# -------------------------
# INBOUND CALL STATUS
# -------------------------

@app.get("/api/inbound/status")
def inbound_status(request: Request):

    if not logged_in(request):
        return JSONResponse(
            {
                "success": False,
                "message": "Please log in first."
            },
            status_code=401
        )

    if _active_call and _active_call["direction"] == "inbound":
        return _active_call_response()

    return {
        "success": True,
        "calling_enabled": False,
        "simulation_enabled": True,
        "active_call": False,
        "call": None,
        "status": "No Active Inbound Call",
        "message": "No simulated inbound call is active."
    }


# -------------------------
# SIMULATE INBOUND CALL
# -------------------------

@app.post("/api/inbound/simulate")
async def simulate_inbound(request: Request):

    global _active_call

    if not logged_in(request):
        return JSONResponse(
            {
                "success": False,
                "message": "Please log in first."
            },
            status_code=401
        )

    if _active_call:
        return JSONResponse(
            {
                "success": False,
                "message": "Another simulated call is already active."
            },
            status_code=409
        )

    try:
        data = await request.json()
    except Exception:
        data = {}

    phone = str(
        data.get("phone", "+15551234567")
    ).strip()

    if not _valid_phone(phone):
        return JSONResponse(
            {
                "success": False,
                "message": "Enter a valid phone number."
            },
            status_code=400
        )

    _active_call = {
        "direction": "inbound",
        "contact_name": _find_contact_name(phone),
        "phone": phone,
        "status": "Ringing",
        "started_at": datetime.utcnow(),
        "answered_at": None
    }

    return {
        "success": True,
        "simulation": True,
        "active_call": True,
        "calling_enabled": False,
        "call": {
            "contact_name": _active_call["contact_name"],
            "phone": phone,
            "status": "Ringing"
        },
        "message": (
            "Simulated inbound call is ringing. "
            "No real call was received."
        )
    }


# -------------------------
# ANSWER INBOUND CALL
# -------------------------

@app.post("/api/inbound/answer")
def answer_inbound(request: Request):

    if not logged_in(request):
        return JSONResponse(
            {
                "success": False,
                "message": "Please log in first."
            },
            status_code=401
        )

    if (
        not _active_call
        or _active_call["direction"] != "inbound"
    ):
        return JSONResponse(
            {
                "success": False,
                "message": "No active inbound call."
            },
            status_code=404
        )

    if _active_call["status"] != "Ringing":
        return JSONResponse(
            {
                "success": False,
                "message": "This call has already been answered."
            },
            status_code=409
        )

    _active_call["status"] = "Answered (Simulation)"
    _active_call["answered_at"] = datetime.utcnow()

    return {
        "success": True,
        "simulation": True,
        "status": _active_call["status"],
        "message": (
            "Simulated inbound call answered. "
            "No audio connection exists."
        )
    }


# -------------------------
# REJECT INBOUND CALL
# -------------------------

@app.post("/api/inbound/reject")
def reject_inbound(request: Request):

    if not logged_in(request):
        return JSONResponse(
            {
                "success": False,
                "message": "Please log in first."
            },
            status_code=401
        )

    if (
        not _active_call
        or _active_call["direction"] != "inbound"
    ):
        return JSONResponse(
            {
                "success": False,
                "message": "No active inbound call."
            },
            status_code=404
        )

    saved = _save_active_call(
        "Rejected (Simulation)"
    )

    return {
        "success": True,
        "simulation": True,
        "status": "Rejected (Simulation)",
        "call_history_saved": bool(saved),
        "duration_seconds": saved["duration_seconds"] if saved else 0,
        "message": (
            "Simulated inbound call rejected "
            "and saved to Call History."
        )
    }


# -------------------------
# END INBOUND CALL
# -------------------------

@app.post("/api/inbound/end")
def end_inbound(request: Request):

    if not logged_in(request):
        return JSONResponse(
            {
                "success": False,
                "message": "Please log in first."
            },
            status_code=401
        )

    if (
        not _active_call
        or _active_call["direction"] != "inbound"
    ):
        return JSONResponse(
            {
                "success": False,
                "message": "No active inbound call."
            },
            status_code=404
        )

    if _active_call["status"] == "Ringing":
        return JSONResponse(
            {
                "success": False,
                "message": "Answer or reject the call first."
            },
            status_code=409
        )

    saved = _save_active_call(
        "Completed (Simulation)"
    )

    return {
        "success": True,
        "simulation": True,
        "status": "Completed (Simulation)",
        "call_history_saved": bool(saved),
        "duration_seconds": saved["duration_seconds"] if saved else 0,
        "message": (
            "Inbound call ended and saved to Call History."
        )
    }


# -------------------------
# OUTBOUND CALLING PAGE
# -------------------------

@app.get(
    "/outbound",
    response_class=HTMLResponse
)
def outbound(request: Request):

    g = guard(request)

    if g:
        return g

    with SessionLocal() as db:
        contacts = db.scalars(
            select(Contact).order_by(
                Contact.name.asc()
            )
        ).all()

    return templates.TemplateResponse(
        request=request,
        name="outbound.html",
        context=ctx(
            request,
            contacts=contacts
        )
    )


# -------------------------
# PREPARE OUTBOUND CALL
# -------------------------

@app.post("/api/outbound/prepare")
async def prepare_outbound(request: Request):

    if not logged_in(request):
        return JSONResponse(
            {
                "success": False,
                "message": "Please log in first."
            },
            status_code=401
        )

    try:
        data = await request.json()
    except Exception:
        return JSONResponse(
            {
                "success": False,
                "message": "Invalid request data."
            },
            status_code=400
        )

    name = str(
        data.get("contact_name", "")
    ).strip()

    phone = str(
        data.get("phone_number", "")
    ).strip()

    if not name or not phone:
        return JSONResponse(
            {
                "success": False,
                "message": (
                    "Name and phone number are required."
                )
            },
            status_code=400
        )

    if not _valid_phone(phone):
        return JSONResponse(
            {
                "success": False,
                "message": "Invalid phone number."
            },
            status_code=400
        )

    return {
        "success": True,
        "contact_name": name,
        "phone_number": phone,
        "status": "Prepared",
        "calling_enabled": False,
        "simulation_enabled": True,
        "message": (
            "Details validated. "
            "Ready to start a simulated call."
        )
    }


# -------------------------
# START OUTBOUND SIMULATED CALL
# -------------------------

@app.post("/api/outbound/start")
async def start_outbound(request: Request):

    global _active_call

    if not logged_in(request):
        return JSONResponse(
            {
                "success": False,
                "message": "Please log in first."
            },
            status_code=401
        )

    if _active_call:
        return JSONResponse(
            {
                "success": False,
                "message": (
                    "Another simulated call is already active."
                )
            },
            status_code=409
        )

    try:
        data = await request.json()
    except Exception:
        return JSONResponse(
            {
                "success": False,
                "message": "Invalid request data."
            },
            status_code=400
        )

    name = str(
        data.get("contact_name", "")
    ).strip()

    phone = str(
        data.get("phone_number", "")
    ).strip()

    if not name or not _valid_phone(phone):
        return JSONResponse(
            {
                "success": False,
                "message": (
                    "Enter a valid name and phone number."
                )
            },
            status_code=400
        )

    now = datetime.utcnow()

    _active_call = {
        "direction": "outbound",
        "contact_name": name,
        "phone": phone,
        "status": "In Progress (Simulation)",
        "started_at": now,
        "answered_at": now
    }

    return {
        "success": True,
        "simulation": True,
        "active_call": True,
        "calling_enabled": False,
        "contact_name": name,
        "phone_number": phone,
        "status": _active_call["status"],
        "message": (
            "Simulated outbound call started. "
            "No real telephone call was placed."
        )
    }


# -------------------------
# OUTBOUND CALL STATUS
# -------------------------

@app.get("/api/outbound/status")
def outbound_status(request: Request):

    if not logged_in(request):
        return JSONResponse(
            {
                "success": False,
                "message": "Please log in first."
            },
            status_code=401
        )

    if (
        _active_call
        and _active_call["direction"] == "outbound"
    ):
        return _active_call_response()

    return {
        "success": True,
        "calling_enabled": False,
        "simulation_enabled": True,
        "active_call": False,
        "call": None,
        "status": "No Active Outbound Call"
    }


# -------------------------
# END OUTBOUND SIMULATED CALL
# -------------------------

@app.post("/api/outbound/end")
def end_outbound(request: Request):

    if not logged_in(request):
        return JSONResponse(
            {
                "success": False,
                "message": "Please log in first."
            },
            status_code=401
        )

    if (
        not _active_call
        or _active_call["direction"] != "outbound"
    ):
        return JSONResponse(
            {
                "success": False,
                "message": "No active outbound call."
            },
            status_code=404
        )

    saved = _save_active_call(
        "Completed (Simulation)"
    )

    return {
        "success": True,
        "simulation": True,
        "status": "Completed (Simulation)",
        "call_history_saved": bool(saved),
        "duration_seconds": saved["duration_seconds"] if saved else 0,
        "message": (
            "Outbound call ended and saved to Call History."
        )
    }


# ============================================================
# AI ASSISTANT PAGE
# ============================================================

@app.get(
    "/assistant",
    response_class=HTMLResponse
)
def assistant_page(request: Request):

    g = guard(request)

    if g:
        return g

    return templates.TemplateResponse(
        request=request,
        name="assistant.html",
        context=ctx(request)
    )


# ============================================================
# AI ASSISTANT API
# ============================================================

@app.post("/api/assistant")
async def assistant(request: Request):

    if not logged_in(request):

        raise HTTPException(
            status_code=401,
            detail="Not logged in"
        )

    data = await request.json()

    prompt = (
        data.get("prompt") or ""
    ).strip()

    contact_name = (
        data.get("contact_name") or ""
    ).strip()

    contact_phone = (
        data.get("contact_phone") or ""
    ).strip()

    if not prompt:

        return JSONResponse(
            {
                "reply":
                "Please enter a question."
            }
        )

    url = (
        os.getenv(
            "OLLAMA_URL",
            "http://localhost:11434"
        ).rstrip("/")
        + "/api/generate"
    )

    model = os.getenv(
        "OLLAMA_MODEL",
        "gemma4:2b"
    )

    try:

        async with httpx.AsyncClient(
            timeout=60
        ) as client:

            response = await client.post(
                url,
                json={
                    "model": model,
                    "prompt": (
                        "You are a concise AI assistant "
                        "for an AI Voice CRM. "
                        + prompt
                    ),
                    "stream": False
                }
            )

            response.raise_for_status()

            reply = response.json().get(
                "response",
                "No response."
            )

        with SessionLocal() as db:

            db.add(
                ChatHistory(
                    contact_name=contact_name,
                    contact_phone=contact_phone,
                    message=prompt,
                    ai_reply=reply
                )
            )

            db.commit()

        return JSONResponse(
            {
                "reply": reply
            }
        )

    except Exception as error:

        print(
            "Ollama error:",
            error
        )

        return JSONResponse(
            {
                "reply": (
                    "Ollama is unavailable. "
                    "Start Ollama and make sure the "
                    f"model '{model}' is installed."
                )
            }
        )


# ============================================================
# CHAT HISTORY API
# ============================================================

@app.get("/api/chat-history")
def chat_history(
    request: Request,
    q: str = ""
):

    if not logged_in(request):

        raise HTTPException(
            status_code=401,
            detail="Not logged in"
        )

    with SessionLocal() as db:

        stmt = select(ChatHistory)

        if q:

            stmt = stmt.where(
                or_(
                    ChatHistory.contact_name.ilike(
                        f"%{q}%"
                    ),
                    ChatHistory.contact_phone.ilike(
                        f"%{q}%"
                    ),
                    ChatHistory.message.ilike(
                        f"%{q}%"
                    ),
                    ChatHistory.ai_reply.ilike(
                        f"%{q}%"
                    ),
                    ChatHistory.keywords.ilike(
                        f"%{q}%"
                    )
                )
            )

        rows = db.scalars(
            stmt.order_by(
                ChatHistory.id.desc()
            )
        ).all()

        result = []

        for chat in rows:

            result.append(
                {
                    "id": chat.id,
                    "contact_name":
                        chat.contact_name,
                    "contact_phone":
                        chat.contact_phone,
                    "message":
                        chat.message,
                    "ai_reply":
                        chat.ai_reply,
                    "ai_summary":
                        chat.ai_summary,
                    "keywords":
                        chat.keywords,
                    "lead_status":
                        chat.lead_status,
                    "follow_up_required":
                        chat.follow_up_required,
                    "created_at":
                        chat.created_at.isoformat()
                }
            )

    return JSONResponse(
        {
            "chats": result
        }
    )


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/api/health")
def health():

    return JSONResponse(
        {
            "status": "ok",
            "service": "AI Voice CRM"
        }
    )
