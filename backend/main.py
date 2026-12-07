import csv
import hashlib
import io
import json
import logging
import os
import secrets
import threading
import time
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from datetime import timedelta, timezone
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator, model_validator
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .analysis import WEIGHTS, ai_strategy, demo_html, recommendations, website_audit
from .db import Automation, Base, Business, Job, LoginSession, Organization, Record, Session, Usage, User, engine, now
from .discovery import CATEGORIES, discover, identity
from .security import hash_password, verify_password

log = logging.getLogger("lead-hunter")
executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="hunter")
provider_lock = threading.Lock()
stop = threading.Event()
STAGES = [
    "Yeni keşfedildi",
    "Analiz bekliyor",
    "Analiz tamamlandı",
    "Potansiyel müşteri",
    "Demo hazırlanıyor",
    "Demo hazır",
    "Mesaj hazırlandı",
    "İletişime geçildi",
    "Yanıt bekleniyor",
    "Yanıt alındı",
    "Toplantı planlandı",
    "Teklif gönderildi",
    "Pazarlık aşamasında",
    "Satış gerçekleşti",
    "Olumsuz yanıt",
    "Daha sonra iletişim kurulacak",
    "İletişim istemiyor",
    "Arşivlendi",
]
DEFAULTS = {
    "brand": "AI Lead Hunter",
    "agency": "",
    "email": "",
    "phone": "",
    "provider": os.getenv("AI_PROVIDER", "rules"),
    "website_price": 15000,
    "social_price": 7500,
    "currency": "TRY",
    "weights": WEIGHTS,
    "allow_public_overpass": False,
    "ai_free_tier_confirmed": os.getenv("AI_FREE_TIER_CONFIRMED", "false").lower() == "true",
}


def iso(value):
    return value.replace(tzinfo=timezone.utc).isoformat() if value.tzinfo is None else value.isoformat()


def istanbul_time(value):
    return value.replace(tzinfo=timezone.utc).astimezone(timezone(timedelta(hours=3)))


def add_record(db, org_id, kind, data, business_id=None):
    record = Record(org_id=org_id, kind=kind, data=data, business_id=business_id)
    db.add(record)
    return record


def job_execute(job_id):
    with Session() as db:
        job = db.get(Job, job_id)
        if not job or job.cancelled or job.status != "queued":
            return
        job.status = "running"
        job.attempts += 1
        db.commit()
        try:
            if job.kind == "discovery":
                if job.params.get("provider", "osm") != "osm":
                    raise ValueError("Desteklenmeyen keşif sağlayıcısı")
                settings = db.get(Organization, job.org_id).settings
                if (
                    not settings.get("allow_public_overpass")
                    and os.getenv("ALLOW_PUBLIC_OVERPASS", "false").lower() != "true"
                    and "overpass-api.de" in os.getenv("OVERPASS_URL", "https://overpass-api.de/api/interpreter")
                ):
                    raise ValueError("Paylaşımlı Overpass için düşük hacimli yerel kullanım onayı Ayarlar ekranında gerekli.")
                # Explicit local opt-in is passed per call, never flips global tenant state.
                params = {**job.params, "_public_opt_in": settings.get("allow_public_overpass", False)}
                with provider_lock:
                    reserve_usage(db, job.org_id, "osm", int(os.getenv("DISCOVERY_DAILY_LIMIT", "10")))
                items, remark = discover(params)
                created = duplicates = 0
                for index, item in enumerate(items):
                    db.refresh(job)
                    if job.cancelled:
                        job.status = "cancelled"
                        break
                    existing = db.scalar(select(Business).where(Business.org_id == job.org_id, Business.identity == identity(item)))
                    if existing:
                        duplicates += 1
                    else:
                        business = Business(
                            org_id=job.org_id,
                            identity=identity(item),
                            name=item["name"],
                            category=item["category"],
                            data={**item, "obtained_at": now().isoformat()},
                        )
                        db.add(business)
                        created += 1
                    job.progress = round((index + 1) / max(1, len(items)) * 100)
                    db.commit()
                job.result = {
                    "created": created,
                    "duplicates": duplicates,
                    "returned": len(items),
                    "remark": remark,
                    "cost_usd": 0,
                    "coverage": "OSM verileri ve sorgu limitiyle sınırlı; tüm işletmeleri kapsamaz. Listede site olmaması, site yokluğu değildir.",
                    "source": "© OpenStreetMap contributors, ODbL 1.0",
                }
            elif job.kind == "audit":
                business = db.scalar(select(Business).where(Business.id == job.params["business_id"], Business.org_id == job.org_id))
                if not business:
                    raise ValueError("İşletme bulunamadı")
                website = business.data.get("website")
                audit = website_audit(website) if website else None
                db.refresh(job)
                if job.cancelled:
                    job.status = "cancelled"
                    db.commit()
                    return
                if audit:
                    add_record(db, job.org_id, "website_audit", audit, business.id)
                result = recommendations(business, audit)
                settings = {**DEFAULTS, **db.get(Organization, job.org_id).settings}
                from .analysis import score_lead

                result.update(score_lead(result["components"], settings["weights"]))
                business.score = result["score"]
                if business.stage in ("Yeni keşfedildi", "Analiz bekliyor", "Analiz tamamlandı"):
                    business.stage = "Analiz tamamlandı"
                add_record(db, job.org_id, "lead_score", result, business.id)
                job.result = result
            if job.status != "cancelled":
                job.status, job.progress = "completed", 100
            add_record(db, job.org_id, "audit_log", {"action": "job_" + job.status, "job_id": job.id})
            db.commit()
        except Exception as exc:
            db.rollback()
            job = db.get(Job, job_id)
            job.status = "failed"
            # External exception strings can contain credential-bearing URLs. Store safe classifications.
            message = (
                str(exc)
                if isinstance(exc, ValueError)
                else f"{type(exc).__name__}: dış servis veya veri işlemi başarısız. Bağlantı ve sağlayıcı durumunu kontrol edin."
            )
            job.result = {"error": message[:1000], "retry_available": job.attempts < 3}
            db.commit()
            log.warning("job_failed id=%s kind=%s error_type=%s", job.id, job.kind, type(exc).__name__)


def reserve_usage(db, org_id, provider, limit):
    midnight = now().replace(hour=0, minute=0, second=0, microsecond=0)
    count = db.scalar(select(func.count()).select_from(Usage).where(Usage.org_id == org_id, Usage.provider == provider, Usage.created >= midnight))
    if count >= limit:
        raise ValueError("Günlük yerel işlem sınırı doldu; ücretli geçiş yapılmadı.")
    usage = Usage(org_id=org_id, provider=provider, status="reserved")
    db.add(usage)
    db.commit()
    return usage


def scheduler_tick():
    with Session() as db:
        for rule in db.scalars(select(Automation).where(Automation.enabled == True, Automation.next_run <= now())):  # noqa: E712
            rule.next_run = now() + timedelta(hours=rule.interval_hours)
            config = rule.config
            if config.get("action") == "discovery":
                job = Job(org_id=rule.org_id, kind="discovery", params=config["discovery"])
                db.add(job)
                db.flush()
                job_id = job.id
                add_record(db, rule.org_id, "automation_run", {"automation_id": rule.id, "job_id": job_id})
                db.commit()
                executor.submit(job_execute, job_id)
            elif config.get("action") == "daily_report":
                count = db.scalar(select(func.count()).select_from(Business).where(Business.org_id == rule.org_id))
                add_record(db, rule.org_id, "daily_report", {"total_businesses": count, "automation_id": rule.id, "generated_at": now().isoformat()})
                db.commit()


def scheduler_loop():
    while not stop.wait(20):
        try:
            scheduler_tick()
        except Exception:
            log.exception("scheduler tick failed")


@asynccontextmanager
async def lifespan(_):
    Base.metadata.create_all(engine)
    with Session() as db:
        for job in db.scalars(select(Job).where(Job.status.in_(["running", "queued"]))):
            job.status = "failed"
            job.result = {"error": "Sunucu yeniden başladı. Kaydedilen veriler korundu; yeniden deneyebilirsiniz.", "retry_available": True}
        db.commit()
    stop.clear()
    thread = threading.Thread(target=scheduler_loop, daemon=True)
    thread.start()
    yield
    stop.set()
    thread.join(timeout=2)


app = FastAPI(title="AI Lead Hunter", version="0.1.0", lifespan=lifespan)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=os.getenv("TRUSTED_HOSTS", "localhost,127.0.0.1,testserver").split(","))
rate_buckets = defaultdict(deque)
rate_lock = threading.Lock()


@app.middleware("http")
async def security_middleware(request: Request, call_next):
    if request.url.path.startswith("/api"):
        if request.method not in ("GET", "HEAD", "OPTIONS") and request.headers.get("origin"):
            from urllib.parse import urlsplit

            if urlsplit(request.headers["origin"]).netloc != request.headers.get("host"):
                return Response("Origin doğrulaması başarısız", status_code=403)
        is_auth = request.url.path.startswith("/api/auth")
        key = (request.client.host if request.client else "local", "auth" if is_auth else "api")
        with rate_lock:
            bucket = rate_buckets[key]
            while bucket and bucket[0] < time.monotonic() - 60:
                bucket.popleft()
            if len(bucket) >= (25 if is_auth else 240):
                return Response("İstek sınırı aşıldı", status_code=429)
            bucket.append(time.monotonic())
        if (
            request.method not in ("GET", "HEAD", "OPTIONS")
            and request.cookies.get("session")
            and request.headers.get("x-requested-with") != "LeadHunter"
        ):
            return Response("CSRF doğrulaması başarısız", status_code=403)
        length = request.headers.get("content-length")
        if length:
            try:
                size = int(length)
            except ValueError:
                return Response("Geçersiz gövde boyutu", status_code=400)
            if size < 0 or size > 2_000_000:
                return Response("İstek çok büyük", status_code=413)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    policy = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https://tile.openstreetmap.org; connect-src 'self'; frame-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'self'"
    if request.url.path in ("/docs", "/redoc"):
        policy = "default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; img-src 'self' data: https://fastapi.tiangolo.com; object-src 'none'; frame-ancestors 'self'"
    response.headers.setdefault("Content-Security-Policy", policy)
    if request.url.path.startswith("/api"):
        response.headers["Cache-Control"] = "no-store"
    return response


def db_session():
    with Session() as db:
        yield db


def user_required(request: Request, db=Depends(db_session)):
    raw = request.cookies.get("session", "")
    session = db.get(LoginSession, hashlib.sha256(raw.encode()).hexdigest())
    if not session or session.expires.replace(tzinfo=timezone.utc) < now():
        raise HTTPException(401, "Lütfen giriş yapın.")
    user = db.get(User, session.user_id)
    if not user:
        raise HTTPException(401)
    return user


def owner(user=Depends(user_required)):
    if user.role != "owner":
        raise HTTPException(403, "Yönetici yetkisi gerekli")
    return user


def get_business(db, org_id, business_id):
    business = db.scalar(select(Business).where(Business.id == business_id, Business.org_id == org_id))
    if not business:
        raise HTTPException(404, "İşletme bulunamadı")
    return business


def serialize_business(b):
    return {
        "id": b.id,
        "name": b.name,
        "category": b.category,
        "stage": b.stage,
        "score": b.score,
        "suppressed": b.suppressed,
        "data": b.data,
        "created": iso(b.created),
    }


def serialize_record(r):
    return {"id": r.id, "kind": r.kind, "data": r.data, "business_id": r.business_id, "created": iso(r.created)}


class Credentials(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=12, max_length=128)
    organization: str = Field(default="Ajansım", min_length=2, max_length=120)

    @field_validator("email")
    @classmethod
    def email_valid(cls, value):
        import re

        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
            raise ValueError("Geçerli e-posta adresi girin")
        return value.lower().strip()


@app.post("/api/auth/register")
def register(payload: Credentials, response: Response, db=Depends(db_session)):
    org = Organization(name=payload.organization, settings=DEFAULTS.copy())
    db.add(org)
    db.flush()
    user = User(org_id=org.id, email=payload.email, password=hash_password(payload.password))
    db.add(user)
    try:
        db.flush()
        login_cookie(db, user, response)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Bu adresle hesap oluşturulamıyor.") from None
    return {"id": user.id, "email": user.email, "organization": org.name}


def login_cookie(db, user, response):
    token = secrets.token_urlsafe(32)
    db.add(LoginSession(id=hashlib.sha256(token.encode()).hexdigest(), user_id=user.id, expires=now() + timedelta(hours=12)))
    response.set_cookie(
        "session", token, httponly=True, samesite="strict", secure=os.getenv("COOKIE_SECURE", "false").lower() == "true", max_age=43200, path="/"
    )


@app.post("/api/auth/login")
def login(payload: Credentials, response: Response, db=Depends(db_session)):
    user = db.scalar(select(User).where(User.email == payload.email))
    if not user or not verify_password(payload.password, user.password):
        raise HTTPException(401, "E-posta veya parola hatalı")
    login_cookie(db, user, response)
    db.commit()
    return {"email": user.email}


@app.post("/api/auth/logout")
def logout(request: Request, response: Response, db=Depends(db_session)):
    db.execute(delete(LoginSession).where(LoginSession.id == hashlib.sha256(request.cookies.get("session", "").encode()).hexdigest()))
    db.commit()
    response.delete_cookie("session")
    return {"ok": True}


@app.get("/api/auth/me")
def me(user=Depends(user_required), db=Depends(db_session)):
    org = db.get(Organization, user.org_id)
    return {"email": user.email, "role": user.role, "organization": org.name, "settings": {**DEFAULTS, **org.settings}}


@app.get("/api/meta")
def meta():
    return {"categories": list(CATEGORIES), "stages": STAGES, "ai_providers": ["rules", "gemini", "ollama"]}


@app.get("/api/health")
def health():
    return {"status": "ok", "version": "0.1.0"}


class BusinessInput(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    category: str = Field(min_length=2, max_length=100)
    address: str = Field(default="", max_length=500)
    website: str | None = Field(default=None, max_length=1000)
    website_status: Literal["unknown", "present", "absent"] = "unknown"
    email: str | None = Field(default=None, max_length=254)
    phone: str | None = Field(default=None, max_length=100)
    instagram: str | None = Field(default=None, max_length=500)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    tags: list[str] = Field(default_factory=list, max_length=20)
    assigned_to: str = Field(default="", max_length=150)
    follow_up: str = Field(default="", max_length=50)
    social_metrics: dict | None = None
    source: str = Field(default="manual", max_length=1000)

    @model_validator(mode="after")
    def consistent_website(self):
        if self.website and self.website_status == "absent":
            raise ValueError("Web sitesi adresi ile yokluğu aynı anda kaydedilemez.")
        if self.website:
            self.website_status = "present"
        if self.website_status == "present" and not self.website:
            raise ValueError("Mevcut web sitesi için bağlantı girin.")
        return self

    @field_validator("website")
    @classmethod
    def website_valid(cls, value):
        if value:
            from urllib.parse import urlsplit

            parsed = urlsplit(value)
            if parsed.scheme not in ("https", "http") or not parsed.hostname or parsed.username or parsed.password:
                raise ValueError("Geçerli HTTP/HTTPS adresi girin")
        return value or None

    @field_validator("social_metrics")
    @classmethod
    def social_valid(cls, value):
        if value is not None:
            count = value.get("posts_last_30_days")
            if not isinstance(count, int) or not 0 <= count <= 10000 or not value.get("source"):
                raise ValueError("Paylaşım sayısı 0–10000 arasında ve kaynağı belirtilmiş olmalı")
        return value


@app.get("/api/businesses")
def list_businesses(q: str = "", stage: str = "", min_score: int = 0, user=Depends(user_required), db=Depends(db_session)):
    query = select(Business).where(Business.org_id == user.org_id)
    if q:
        query = query.where(Business.name.ilike("%" + q[:100] + "%"))
    if stage:
        query = query.where(Business.stage == stage)
    if min_score:
        query = query.where(Business.score >= min_score)
    return [serialize_business(b) for b in db.scalars(query.order_by(Business.created.desc()).limit(500))]


@app.post("/api/businesses")
def create_business(payload: BusinessInput, user=Depends(user_required), db=Depends(db_session)):
    data = {**payload.model_dump(), "verification": "Manuel kullanıcı beyanı", "obtained_at": now().isoformat()}
    key = identity(data)
    if db.scalar(select(Business).where(Business.org_id == user.org_id, Business.identity == key)):
        raise HTTPException(409, "Bu işletme zaten kayıtlı")
    business = Business(org_id=user.org_id, identity=key, name=payload.name, category=payload.category, data=data)
    db.add(business)
    db.flush()
    add_record(db, user.org_id, "audit_log", {"action": "business_created", "actor": user.id}, business.id)
    db.commit()
    return serialize_business(business)


@app.get("/api/businesses/{business_id}")
def business_detail(business_id: str, user=Depends(user_required), db=Depends(db_session)):
    business = get_business(db, user.org_id, business_id)
    records = db.scalars(select(Record).where(Record.org_id == user.org_id, Record.business_id == business_id).order_by(Record.created.desc()))
    return {**serialize_business(business), "records": [serialize_record(r) for r in records]}


@app.put("/api/businesses/{business_id}")
def edit_business(business_id: str, payload: BusinessInput, user=Depends(user_required), db=Depends(db_session)):
    business = get_business(db, user.org_id, business_id)
    old = business.data
    business.name, business.category = payload.name, payload.category
    business.data = {**old, **payload.model_dump(), "last_verified": now().isoformat()}
    business.score = None
    add_record(db, user.org_id, "audit_log", {"action": "business_updated", "actor": user.id}, business_id)
    db.commit()
    return serialize_business(business)


@app.delete("/api/businesses/{business_id}")
def remove_business(business_id: str, user=Depends(owner), db=Depends(db_session)):
    business = get_business(db, user.org_id, business_id)
    if db.scalar(select(Job).where(Job.org_id == user.org_id, Job.status.in_(["queued", "running"]))):
        raise HTTPException(409, "Önce aktif görevleri durdurun ve bitmesini bekleyin.")
    db.delete(business)
    add_record(db, user.org_id, "audit_log", {"action": "business_deleted", "actor": user.id})
    db.commit()
    return {"ok": True}


class StageInput(BaseModel):
    stage: str
    value: float | None = Field(default=None, ge=0, le=1e9)
    note: str = Field(default="", max_length=3000)


@app.post("/api/businesses/{business_id}/stage")
def change_stage(business_id: str, payload: StageInput, user=Depends(user_required), db=Depends(db_session)):
    if payload.stage not in STAGES:
        raise HTTPException(422, "Geçersiz aşama")
    business = get_business(db, user.org_id, business_id)
    if business.suppressed and payload.stage != "İletişim istemiyor" and payload.stage != "Arşivlendi":
        raise HTTPException(409, "İletişim reddi var. Önce kayıtlı tercihi inceleyin.")
    business.stage = payload.stage
    if payload.stage == "İletişim istemiyor":
        business.suppressed = True
    if payload.value is not None:
        business.data = {**business.data, "deal_value": payload.value}
    add_record(db, user.org_id, "crm_activity", payload.model_dump(), business_id)
    db.commit()
    return serialize_business(business)


class NoteInput(BaseModel):
    text: str = Field(min_length=1, max_length=5000)


@app.post("/api/businesses/{business_id}/notes")
def note(business_id: str, payload: NoteInput, user=Depends(user_required), db=Depends(db_session)):
    get_business(db, user.org_id, business_id)
    record = add_record(db, user.org_id, "note", {"text": payload.text, "actor": user.email}, business_id)
    db.commit()
    return serialize_record(record)


class DiscoveryInput(BaseModel):
    latitude: float = Field(default=41.043, ge=-90, le=90)
    longitude: float = Field(default=29.009, ge=-180, le=180)
    radius_km: float = Field(default=3, ge=1, le=100)
    categories: list[str] = Field(default=["Restoran"], min_length=1, max_length=9)
    limit: int = Field(default=30, ge=1, le=500)
    keyword: str = Field(default="", max_length=100)
    website_filter: Literal["all", "present", "unlisted"] = "all"

    @field_validator("categories")
    @classmethod
    def categories_valid(cls, values):
        if any(v not in CATEGORIES for v in values):
            raise ValueError("Desteklenmeyen kategori")
        return list(dict.fromkeys(values))


@app.post("/api/discovery/estimate")
def estimate(payload: DiscoveryInput, user=Depends(user_required)):
    return {
        "cost_usd": 0,
        "provider": "OpenStreetMap / Overpass",
        "queries": 1,
        "max_records": payload.limit,
        "warning": "Kapsam OSM katkılarıyla sınırlı. Google puanları/yorumları yok. Büyük alan sorguları sunucu tarafından reddedilebilir.",
    }


def enqueue(db, org_id, kind, params):
    active = db.scalar(select(Job).where(Job.org_id == org_id, Job.kind == kind, Job.status.in_(["queued", "running"])))
    if active:
        raise HTTPException(409, "Aynı türde görev zaten çalışıyor; tamamlanmasını bekleyin.")
    job = Job(org_id=org_id, kind=kind, params=params)
    db.add(job)
    db.commit()
    executor.submit(job_execute, job.id)
    return {"id": job.id, "status": job.status}


@app.post("/api/discovery")
def start_discovery(payload: DiscoveryInput, user=Depends(user_required), db=Depends(db_session)):
    return enqueue(db, user.org_id, "discovery", payload.model_dump())


@app.post("/api/businesses/{business_id}/audit")
def start_audit(business_id: str, user=Depends(user_required), db=Depends(db_session)):
    get_business(db, user.org_id, business_id)
    return enqueue(db, user.org_id, "audit", {"business_id": business_id})


@app.get("/api/jobs")
def jobs(user=Depends(user_required), db=Depends(db_session)):
    return [
        {
            "id": j.id,
            "kind": j.kind,
            "status": j.status,
            "progress": j.progress,
            "params": j.params,
            "result": j.result,
            "attempts": j.attempts,
            "created": iso(j.created),
        }
        for j in db.scalars(select(Job).where(Job.org_id == user.org_id).order_by(Job.created.desc()).limit(100))
    ]


@app.post("/api/jobs/{job_id}/{action}")
def job_action(job_id: str, action: Literal["cancel", "retry"], user=Depends(user_required), db=Depends(db_session)):
    job = db.scalar(select(Job).where(Job.id == job_id, Job.org_id == user.org_id))
    if not job:
        raise HTTPException(404)
    if action == "cancel":
        job.cancelled = True
        if job.status == "queued":
            job.status = "cancelled"
    elif job.status == "failed" and job.attempts < 3:
        job.status, job.cancelled = "queued", False
        db.commit()
        executor.submit(job_execute, job.id)
    else:
        raise HTTPException(409, "Görev yeniden başlatılamıyor")
    db.commit()
    return {"status": job.status}


@app.post("/api/businesses/{business_id}/strategy")
def strategy(business_id: str, user=Depends(user_required), db=Depends(db_session)):
    business = get_business(db, user.org_id, business_id)
    org = db.get(Organization, user.org_id)
    provider = org.settings.get("provider", "rules")
    if provider == "rules":
        raise HTTPException(409, "Kurallı analiz hazır; AI stratejisi için Gemini veya Ollama seçin.")
    if provider == "gemini" and not org.settings.get("ai_free_tier_confirmed"):
        raise HTTPException(409, "AI Studio projesinde faturalandırmanın kapalı olduğunu ve ücretsiz model seçimini Ayarlar üzerinden doğrulayın.")
    evidence = list(
        db.scalars(
            select(Record)
            .where(Record.org_id == user.org_id, Record.business_id == business_id, Record.kind.in_(["lead_score", "website_audit"]))
            .order_by(Record.created.desc())
            .limit(4)
        )
    )
    if not evidence:
        raise HTTPException(409, "Önce kanıta dayalı analiz çalıştırın.")
    usage = None
    try:
        with provider_lock:
            usage = reserve_usage(db, user.org_id, provider, int(os.getenv("AI_DAILY_LIMIT", "20")))
        result = ai_strategy(provider, [{"id": r.id, "data": r.data} for r in evidence], [r.id for r in evidence])
        usage.status, usage.tokens = "completed", result["tokens"]
        record = add_record(db, user.org_id, "ai_strategy", result, business.id)
        db.commit()
        return serialize_record(record)
    except Exception as exc:
        db.rollback()
        if usage is not None:
            usage.status = "failed"
            db.commit()
        message = str(exc) if isinstance(exc, ValueError) else "AI sağlayıcısına erişilemedi. Kurallı analiz kullanılabilir."
        raise HTTPException(409, message) from None


class DemoInput(BaseModel):
    title: str = Field(default="", max_length=200)
    description: str = Field(default="", max_length=2000)
    color: str = Field(default="#245b47", pattern=r"^#[0-9a-fA-F]{6}$")


@app.post("/api/businesses/{business_id}/demos")
def create_demo(business_id: str, payload: DemoInput, user=Depends(user_required), db=Depends(db_session)):
    business = get_business(db, user.org_id, business_id)
    record = add_record(
        db,
        user.org_id,
        "website_version",
        {"config": payload.model_dump(), "html": demo_html(business, payload.model_dump()), "template_version": "sector-v1", "review_required": True},
        business_id,
    )
    if business.stage in STAGES[:6]:
        business.stage = "Demo hazır"
    db.commit()
    return {**serialize_record(record), "preview_url": "/preview/" + record.id}


@app.get("/preview/{record_id}", response_class=HTMLResponse)
def preview(record_id: str, user=Depends(user_required), db=Depends(db_session)):
    record = db.scalar(select(Record).where(Record.id == record_id, Record.org_id == user.org_id, Record.kind == "website_version"))
    if not record:
        raise HTTPException(404)
    return HTMLResponse(
        record.data["html"],
        headers={
            "X-Robots-Tag": "noindex, nofollow",
            "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; img-src data:; form-action 'none'; sandbox allow-same-origin",
        },
    )


class MessageInput(BaseModel):
    channel: Literal["email", "whatsapp", "instagram", "phone"] = "email"


@app.post("/api/businesses/{business_id}/messages")
def message(business_id: str, payload: MessageInput, user=Depends(user_required), db=Depends(db_session)):
    business = get_business(db, user.org_id, business_id)
    if business.suppressed:
        raise HTTPException(409, "İletişim reddi mevcut; taslak oluşturulmadı.")
    latest = db.scalar(
        select(Record)
        .where(Record.org_id == user.org_id, Record.business_id == business_id, Record.kind == "lead_score")
        .order_by(Record.created.desc())
    )
    if not latest or not latest.data.get("recommendations"):
        raise HTTPException(409, "Önce kanıta dayalı hizmet önerisi oluşturun.")
    settings = {**DEFAULTS, **db.get(Organization, user.org_id).settings}
    rec = latest.data["recommendations"][0]
    text = f"Merhaba {business.name} ekibi,\n\n{settings['agency'] or 'Ajansımız'} olarak {rec['service'].lower()} konusunda bir çalışma önerisi hazırlamak istiyoruz. Ön incelememizin dayanağı: {rec['reason']} Bu tespiti sizinle doğrulamak isteriz.\n\nUygun görürseniz kapsamı birlikte konuşabiliriz. İletişim istemiyorsanız belirtmeniz yeterli; tercihinizi kaydedeceğiz.\n\n{settings['agency']}\n{settings['email']}"
    record = add_record(
        db,
        user.org_id,
        "outreach_message",
        {"channel": payload.channel, "text": text, "status": "draft", "sent": False, "approval_required": True, "evidence_id": latest.id},
        business_id,
    )
    if business.stage in STAGES[:7]:
        business.stage = "Mesaj hazırlandı"
    db.commit()
    return serialize_record(record)


class ProposalInput(BaseModel):
    package: Literal["Başlangıç", "Profesyonel", "Premium"] = "Başlangıç"
    setup_price: float = Field(ge=0, le=1e8)
    monthly_price: float = Field(default=0, ge=0, le=1e8)
    scope: str = Field(min_length=5, max_length=5000)
    delivery_days: int = Field(default=21, ge=1, le=365)
    validity_days: int = Field(default=14, ge=1, le=90)


@app.post("/api/businesses/{business_id}/proposals")
def proposal(business_id: str, payload: ProposalInput, user=Depends(user_required), db=Depends(db_session)):
    get_business(db, user.org_id, business_id)
    version = (
        db.scalar(
            select(func.count()).select_from(Record).where(Record.business_id == business_id, Record.org_id == user.org_id, Record.kind == "proposal")
        )
        + 1
    )
    record = add_record(
        db,
        user.org_id,
        "proposal",
        {
            **payload.model_dump(),
            "version": version,
            "valid_until": (istanbul_time(now()) + timedelta(days=payload.validity_days)).date().isoformat(),
            "currency": "TRY",
            "status": "draft",
        },
        business_id,
    )
    db.commit()
    return serialize_record(record)


@app.get("/api/dashboard")
def dashboard(user=Depends(user_required), db=Depends(db_session)):
    businesses = list(db.scalars(select(Business).where(Business.org_id == user.org_id)))
    counts = {stage: sum(b.stage == stage for b in businesses) for stage in STAGES}
    usage = list(db.scalars(select(Usage).where(Usage.org_id == user.org_id)))
    return {
        "total": len(businesses),
        "today": sum(istanbul_time(b.created).date() == istanbul_time(now()).date() for b in businesses),
        "hot": sum(b.score is not None and b.score >= 70 for b in businesses),
        "no_website": sum(b.data.get("website_status") == "absent" for b in businesses),
        "unknown_website": sum(b.data.get("website_status") == "unknown" for b in businesses),
        "revenue": sum(b.data.get("deal_value", 0) for b in businesses if b.stage == "Satış gerçekleşti"),
        "stages": counts,
        "api_calls": len(usage),
        "tokens": sum(u.tokens for u in usage),
        "usage": [{"provider": u.provider, "status": u.status, "tokens": u.tokens, "created": iso(u.created)} for u in usage[-100:]],
        "categories": {category: sum(b.category == category for b in businesses) for category in sorted({b.category for b in businesses})},
        "drafts": db.scalar(select(func.count()).select_from(Record).where(Record.org_id == user.org_id, Record.kind == "outreach_message")),
        "demos": db.scalar(select(func.count()).select_from(Record).where(Record.org_id == user.org_id, Record.kind == "website_version")),
        "cost_note": "Kurallı analizde API ücreti yok. Sağlayıcının fatura bilgileri içe aktarılmadı; maliyet ölçümü değildir.",
    }


class SettingsInput(BaseModel):
    brand: str = Field(min_length=2, max_length=120)
    agency: str = Field(default="", max_length=120)
    email: str = Field(default="", max_length=254)
    phone: str = Field(default="", max_length=100)
    provider: Literal["rules", "gemini", "ollama"] = "rules"
    website_price: float = Field(default=15000, ge=0, le=1e8)
    social_price: float = Field(default=7500, ge=0, le=1e8)
    weights: dict[str, float] = Field(default=WEIGHTS)
    allow_public_overpass: bool = False
    ai_free_tier_confirmed: bool = False

    @field_validator("weights")
    @classmethod
    def valid_weights(cls, value):
        if set(value) != set(WEIGHTS) or any(v < 0 or v > 100 for v in value.values()) or abs(sum(value.values()) - 100) > 0.01:
            raise ValueError("Altı ağırlığın toplamı 100 olmalı")
        return value


@app.put("/api/settings")
def settings(payload: SettingsInput, user=Depends(owner), db=Depends(db_session)):
    org = db.get(Organization, user.org_id)
    org.settings = payload.model_dump()
    add_record(db, user.org_id, "audit_log", {"action": "settings_updated", "actor": user.id})
    db.commit()
    return org.settings


@app.get("/api/integrations")
def integrations(user=Depends(user_required)):
    return [
        {
            "name": "OpenStreetMap / Overpass",
            "status": "implemented",
            "note": "Anahtar gerektirmez. Paylaşımlı sunucu koşulları ve yerel işlem sınırı uygulanır.",
        },
        {
            "name": "Gemini",
            "status": "configured" if os.getenv("GEMINI_API_KEY") else "key_required",
            "note": "Ücretsiz model/proje seçimi AI Studio üzerinde doğrulanmalı. Bağlantı ve kota hataları strateji işleminde gösterilir.",
        },
        {"name": "Ollama", "status": "local_install_required", "note": "Yerel model ve donanım gerekir. Buluta otomatik geçiş yok."},
        *[
            {"name": name, "status": "not_implemented", "note": "Bu sürümde bağlantı ve veri erişimi yok."}
            for name in ["Google Places", "Instagram / Meta", "Gmail", "Google Calendar", "Vercel", "GitHub deployment", "n8n webhook"]
        ],
    ]


@app.get("/api/records")
def records(kind: str, user=Depends(user_required), db=Depends(db_session)):
    return [
        serialize_record(r)
        for r in db.scalars(select(Record).where(Record.org_id == user.org_id, Record.kind == kind).order_by(Record.created.desc()).limit(200))
    ]


class AutomationInput(BaseModel):
    name: str = Field(min_length=3, max_length=150)
    enabled: bool = False
    interval_hours: int = Field(default=24, ge=1, le=720)
    action: Literal["discovery", "daily_report"] = "daily_report"
    discovery: DiscoveryInput = Field(default_factory=DiscoveryInput)


@app.get("/api/automations")
def automations(user=Depends(user_required), db=Depends(db_session)):
    return [
        {"id": a.id, "name": a.name, "enabled": a.enabled, "interval_hours": a.interval_hours, "next_run": iso(a.next_run), "config": a.config}
        for a in db.scalars(select(Automation).where(Automation.org_id == user.org_id))
    ]


@app.post("/api/automations")
def create_automation(payload: AutomationInput, user=Depends(owner), db=Depends(db_session)):
    automation = Automation(
        org_id=user.org_id,
        name=payload.name,
        enabled=payload.enabled,
        interval_hours=payload.interval_hours,
        config={"action": payload.action, "discovery": payload.discovery.model_dump()},
        next_run=now() + timedelta(hours=payload.interval_hours),
    )
    db.add(automation)
    db.commit()
    return {"id": automation.id}


@app.post("/api/automations/{automation_id}/{action}")
def automation_action(automation_id: str, action: Literal["enable", "disable", "run"], user=Depends(owner), db=Depends(db_session)):
    automation = db.scalar(select(Automation).where(Automation.id == automation_id, Automation.org_id == user.org_id))
    if not automation:
        raise HTTPException(404)
    if action == "run":
        if automation.config["action"] == "discovery":
            return enqueue(db, user.org_id, "discovery", automation.config["discovery"])
        add_record(db, user.org_id, "daily_report", dashboard(user, db))
    else:
        automation.enabled = action == "enable"
    db.commit()
    return {"ok": True}


@app.get("/api/export/{format}")
def export(format: Literal["csv", "json"], user=Depends(user_required), db=Depends(db_session)):
    businesses = [serialize_business(b) for b in db.scalars(select(Business).where(Business.org_id == user.org_id))]
    if format == "json":
        return Response(
            json.dumps(businesses, ensure_ascii=False, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": "attachment; filename=businesses.json"},
        )
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["name", "category", "address", "website", "website_status", "email", "phone", "stage", "score", "source", "license"])
    for b in businesses:
        row = [
            b["name"],
            b["category"],
            b["data"].get("address"),
            b["data"].get("website"),
            b["data"].get("website_status"),
            b["data"].get("email"),
            b["data"].get("phone"),
            b["stage"],
            b["score"],
            b["data"].get("source"),
            b["data"].get("license"),
        ]
        writer.writerow([("'" + str(value)) if str(value).lstrip().startswith(("=", "+", "-", "@", "\t", "\r")) else value for value in row])
    return Response("\ufeff" + output.getvalue(), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=businesses.csv"})


class ImportInput(BaseModel):
    csv_text: str = Field(max_length=1_000_000)


@app.post("/api/import")
def import_csv(payload: ImportInput, user=Depends(user_required), db=Depends(db_session)):
    rows = list(csv.DictReader(io.StringIO(payload.csv_text.lstrip("\ufeff"))))
    if len(rows) > 500:
        raise HTTPException(422, "Bir seferde en fazla 500 kayıt")
    # Validate the whole file before any mutation.
    parsed = []
    for index, row in enumerate(rows):
        try:
            parsed.append(
                BusinessInput.model_validate(
                    {
                        key: value
                        for key, value in row.items()
                        if key in BusinessInput.model_fields and value and key not in ("social_metrics", "tags")
                    }
                )
            )
        except ValueError:
            raise HTTPException(422, f"{index + 2}. satır geçersiz. name ve category zorunlu; website HTTP/HTTPS olmalı.") from None
    count = duplicate = 0
    for item in parsed:
        data = item.model_dump()
        key = identity(data)
        if db.scalar(select(Business).where(Business.org_id == user.org_id, Business.identity == key)):
            duplicate += 1
            continue
        db.add(
            Business(
                org_id=user.org_id,
                identity=key,
                name=item.name,
                category=item.category,
                data={**data, "verification": "CSV içe aktarma; doğrulanmadı", "obtained_at": now().isoformat()},
            )
        )
        db.flush()
        count += 1
    db.commit()
    return {"created": count, "duplicates": duplicate}


frontend = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if frontend.exists():
    app.mount("/", StaticFiles(directory=frontend, html=True), name="frontend")
