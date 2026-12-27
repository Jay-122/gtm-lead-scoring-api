"""GTM Lead Scoring & Routing API - FastAPI application.

Flow for POST /webhooks/lead:
    validate -> normalize email -> idempotency/dedupe check -> ICP score
    -> route (sales/nurture) -> save -> background notification hook.
"""

import csv
import io
import logging
import time
import uuid
from collections import defaultdict, deque

from fastapi import (
    BackgroundTasks,
    Depends,
    FastAPI,
    Header,
    HTTPException,
    Query,
    Request,
    Response,
)
from fastapi.responses import JSONResponse, StreamingResponse
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import __version__
from app.config import Settings
from app.database import Base, get_db, make_engine, make_session_factory
from app.models import DuplicateEvent, Lead
from app.notifications import notify_new_lead
from app.schemas import HealthOut, LeadCreate, LeadOut, StatsOut, StatusUpdate
from app.scoring import score_lead

logging.basicConfig(
    level=logging.INFO,
    format='{"time":"%(asctime)s","level":"%(levelname)s","logger":"%(name)s","msg":"%(message)s"}',
)
logger = logging.getLogger("lead_api")


def require_api_key(request: Request, x_api_key: str = Header(default="")) -> None:
    """Auth is enforced only when API_KEY is set in the environment."""
    expected = request.app.state.settings.api_key
    if expected and x_api_key != expected:
        raise HTTPException(status_code=401, detail="invalid or missing API key")


def lead_to_out(lead: Lead, duplicate: bool = False) -> LeadOut:
    data = LeadOut.model_validate(lead)
    data.duplicate = duplicate
    return data


def record_duplicate(db: Session, reason: str, email: str) -> None:
    """Roka gaya duplicate likho, taaki /stats ka count real ho."""
    db.add(DuplicateEvent(reason=reason, email=email))
    db.commit()


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    engine = make_engine(settings.database_url)
    Base.metadata.create_all(bind=engine)

    app = FastAPI(
        title="GTM Lead Scoring & Routing API",
        version=__version__,
        description="Webhook lead ingestion with ICP scoring, dedupe and routing.",
    )
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = make_session_factory(engine)
    app.state.rate_buckets = defaultdict(deque)

    # ---------------- middleware: request-id, logging, rate limit --------
    @app.middleware("http")
    async def observability_and_rate_limit(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:16]
        start = time.perf_counter()

        limit = settings.rate_limit_per_minute
        if limit > 0 and request.url.path != "/health":
            client = request.client.host if request.client else "unknown"
            bucket = app.state.rate_buckets[client]
            now = time.time()
            while bucket and bucket[0] <= now - 60:
                bucket.popleft()
            if len(bucket) >= limit:
                return JSONResponse(
                    status_code=429,
                    content={"detail": "rate limit exceeded, retry after 60s"},
                    headers={"X-Request-ID": request_id, "Retry-After": "60"},
                )
            bucket.append(now)

        response = await call_next(request)
        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        response.headers["X-Request-ID"] = request_id
        logger.info(
            "request_id=%s method=%s path=%s status=%s latency_ms=%s",
            request_id, request.method, request.url.path, response.status_code, elapsed_ms,
        )
        return response

    @app.exception_handler(Exception)
    async def unhandled_error(request: Request, exc: Exception):
        logger.exception("unhandled error path=%s", request.url.path)
        return JSONResponse(status_code=500, content={"detail": "internal server error"})

    # ---------------- endpoints ------------------------------------------
    @app.get("/health", response_model=HealthOut, tags=["ops"])
    def health(db: Session = Depends(get_db)):
        try:
            db.execute(text("SELECT 1"))
            database = "ok"
        except Exception:
            database = "error"
        return HealthOut(
            status="healthy" if database == "ok" else "degraded",
            database=database,
            version=__version__,
            environment=settings.environment,
        )

    @app.post(
        "/webhooks/lead",
        response_model=LeadOut,
        status_code=201,
        tags=["leads"],
        dependencies=[Depends(require_api_key)],
    )
    def ingest_lead(
        payload: LeadCreate,
        response: Response,
        background: BackgroundTasks,
        db: Session = Depends(get_db),
        idempotency_key: str = Header(default="", alias="Idempotency-Key"),
    ):
        # 1) Idempotent replay: same key -> original lead, no new row.
        if idempotency_key:
            existing = db.scalar(
                select(Lead).where(
                    Lead.idempotency_key == idempotency_key, Lead.is_deleted.is_(False)
                )
            )
            if existing:
                record_duplicate(db, "idempotency", existing.email)
                response.status_code = 200
                return lead_to_out(existing, duplicate=True)

        # 2) Dedupe by normalized email.
        existing = db.scalar(
            select(Lead).where(Lead.email == payload.email, Lead.is_deleted.is_(False))
        )
        if existing:
            record_duplicate(db, "email", existing.email)
            response.status_code = 200
            return lead_to_out(existing, duplicate=True)

        # 3) Score + route + save.
        result = score_lead(
            payload.title, payload.company_size, payload.industry, payload.hiring_signal
        )
        lead = Lead(
            name=payload.name,
            email=payload.email,
            title=payload.title,
            company=payload.company,
            company_size=payload.company_size,
            industry=payload.industry,
            hiring_signal=payload.hiring_signal,
            source=payload.source,
            score=result.total,
            route=result.route,
            status="new",
            breakdown=result.breakdown,
            reasons=result.reasons,
            idempotency_key=idempotency_key or None,
        )
        db.add(lead)
        try:
            db.commit()
        except IntegrityError:
            # Race: another request inserted the same email/key first.
            db.rollback()
            existing = db.scalar(select(Lead).where(Lead.email == payload.email))
            if existing:
                record_duplicate(db, "race", existing.email)
                response.status_code = 200
                return lead_to_out(existing, duplicate=True)
            raise
        db.refresh(lead)

        # 4) Notify in background (mock unless env keys are set).
        background.add_task(notify_new_lead, settings, lead)
        logger.info("lead created id=%s score=%s route=%s", lead.id, lead.score, lead.route)
        return lead_to_out(lead)

    @app.get(
        "/leads/export.csv",
        tags=["leads"],
        dependencies=[Depends(require_api_key)],
    )
    def export_csv(db: Session = Depends(get_db)):
        leads = db.scalars(
            select(Lead).where(Lead.is_deleted.is_(False)).order_by(Lead.id)
        ).all()
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(
            ["id", "name", "email", "title", "company", "company_size",
             "industry", "hiring_signal", "source", "score", "route", "status", "created_at"]
        )
        for lead in leads:
            writer.writerow(
                [lead.id, lead.name, lead.email, lead.title, lead.company,
                 lead.company_size, lead.industry, lead.hiring_signal, lead.source,
                 lead.score, lead.route, lead.status, lead.created_at.isoformat()]
            )
        return StreamingResponse(
            iter([buffer.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=leads.csv"},
        )

    @app.get(
        "/leads",
        response_model=list[LeadOut],
        tags=["leads"],
        dependencies=[Depends(require_api_key)],
    )
    def list_leads(
        db: Session = Depends(get_db),
        limit: int = Query(default=20, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        route: str | None = Query(default=None, pattern="^(sales|nurture)$"),
        status_filter: str | None = Query(default=None, alias="status"),
        min_score: int = Query(default=0, ge=0, le=100),
        source: str | None = Query(default=None),
    ):
        query = select(Lead).where(
            Lead.is_deleted.is_(False), Lead.score >= min_score
        )
        if route:
            query = query.where(Lead.route == route)
        if status_filter:
            query = query.where(Lead.status == status_filter)
        if source:
            query = query.where(Lead.source == source.strip().lower())
        leads = db.scalars(
            query.order_by(Lead.score.desc(), Lead.id).limit(limit).offset(offset)
        ).all()
        return [lead_to_out(lead) for lead in leads]

    @app.get(
        "/leads/{lead_id}",
        response_model=LeadOut,
        tags=["leads"],
        dependencies=[Depends(require_api_key)],
    )
    def get_lead(lead_id: int, db: Session = Depends(get_db)):
        lead = db.scalar(
            select(Lead).where(Lead.id == lead_id, Lead.is_deleted.is_(False))
        )
        if not lead:
            raise HTTPException(status_code=404, detail="lead not found")
        return lead_to_out(lead)

    @app.patch(
        "/leads/{lead_id}/status",
        response_model=LeadOut,
        tags=["leads"],
        dependencies=[Depends(require_api_key)],
    )
    def update_status(lead_id: int, payload: StatusUpdate, db: Session = Depends(get_db)):
        lead = db.scalar(
            select(Lead).where(Lead.id == lead_id, Lead.is_deleted.is_(False))
        )
        if not lead:
            raise HTTPException(status_code=404, detail="lead not found")
        lead.status = payload.status.value
        db.commit()
        db.refresh(lead)
        return lead_to_out(lead)

    @app.delete(
        "/leads/{lead_id}",
        status_code=204,
        tags=["leads"],
        dependencies=[Depends(require_api_key)],
    )
    def delete_lead(lead_id: int, db: Session = Depends(get_db)):
        """Soft delete: row stays for audit, disappears from every read."""
        lead = db.scalar(
            select(Lead).where(Lead.id == lead_id, Lead.is_deleted.is_(False))
        )
        if not lead:
            raise HTTPException(status_code=404, detail="lead not found")
        lead.is_deleted = True
        db.commit()
        return Response(status_code=204)

    @app.get(
        "/stats",
        response_model=StatsOut,
        tags=["ops"],
        dependencies=[Depends(require_api_key)],
    )
    def stats(db: Session = Depends(get_db)):
        total = db.scalar(
            select(func.count(Lead.id)).where(Lead.is_deleted.is_(False))
        ) or 0
        sales = db.scalar(
            select(func.count(Lead.id)).where(
                Lead.is_deleted.is_(False), Lead.route == "sales"
            )
        ) or 0
        average = db.scalar(
            select(func.avg(Lead.score)).where(Lead.is_deleted.is_(False))
        )
        duplicates_blocked = db.scalar(
            select(func.count(DuplicateEvent.id))
        ) or 0
        return StatsOut(
            total=total,
            sales=sales,
            nurture=total - sales,
            duplicates_blocked=duplicates_blocked,
            average_score=round(float(average), 2) if average is not None else 0.0,
        )

    return app


app = create_app()

if __name__ == "__main__":
    import os

    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
