from datetime import datetime
import hashlib
import json
import os
from typing import Any, Dict, List, Optional
from fastapi import FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import sqlalchemy as sa
from sqlalchemy.orm import declarative_base, sessionmaker

DB_PATH = os.getenv("ASH_LEDGER_DB", "ash_archive.db")
DATABASE_URL = f"sqlite:///{DB_PATH}"

engine = sa.create_engine(
    DATABASE_URL,
    connect_args={"timeout": 30, "isolation_level": None},
    future=True,
)

with engine.connect() as conn:
    conn.execute(sa.text("PRAGMA journal_mode=WAL;"))
    conn.execute(sa.text("PRAGMA synchronous=NORMAL;"))

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
Base = declarative_base()


class AshArchiveRecordModel(Base):
    __tablename__ = "ash_archive_records"

    id = sa.Column(sa.Integer, primary_key=True, autoincrement=True)
    uuid = sa.Column(sa.String(36), unique=True, nullable=False, index=True)
    content_hash = sa.Column(sa.String(64), nullable=False, index=True)
    payload = sa.Column(sa.Text, nullable=False)
    status = sa.Column(sa.String(20), nullable=False, default="sealed")
    created_at = sa.Column(sa.DateTime, nullable=False, default=datetime.utcnow)
    user_id = sa.Column(sa.Integer, nullable=False, default=1)


def init_db_and_triggers():
    Base.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        conn.execute(sa.text("""
            CREATE TRIGGER IF NOT EXISTS trg_ash_archive_prevent_update
            BEFORE UPDATE ON ash_archive_records
            BEGIN
                SELECT RAISE(ABORT, 'Lex I Violation: Ash Archive records are strictly immutable. Updates prohibited.');
            END;
        """))
        conn.execute(sa.text("""
            CREATE TRIGGER IF NOT EXISTS trg_ash_archive_prevent_delete
            BEFORE DELETE ON ash_archive_records
            BEGIN
                SELECT RAISE(ABORT, 'Lex I Violation: Ash Archive records are permanently sealed. Deletion prohibited.');
            END;
        """))


init_db_and_triggers()


class ProjectManifest(BaseModel):
    uuid: str = Field(..., description="Globally unique identifier for the project node")
    name: str = Field(..., description="Human-readable project title")
    stratum: str = Field(..., description="Architectural layer (AI Studio, Google Cloud, Firebase)")
    environment_url: str = Field(..., description="Direct deep-link or console URI")
    metadata_tags: Dict[str, Any] = Field(default_factory=dict)


class IngestionResponse(BaseModel):
    status: str
    record_id: int
    uuid: str
    content_hash: str
    timestamp: datetime


class PaginatedLedgerResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: List[Dict[str, Any]]


app = FastAPI(
    title="MLAOS Sovereign Indexer API",
    description="Append-only project cataloging gateway backed by SQLite WAL and Lex I immutability.",
    version="1.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def compute_sha256(payload_str: str) -> str:
    return hashlib.sha256(payload_str.encode("utf-8")).hexdigest()


@app.post(
    "/api/v1/projects/catalog",
    response_model=IngestionResponse,
    status_code=status.HTTP_201_CREATED,
)
def catalog_project(project: ProjectManifest):
    session = SessionLocal()
    try:
        payload_json = project.model_dump_json(exclude_none=True)
        content_hash = compute_sha256(payload_json)

        existing = session.query(AshArchiveRecordModel).filter_by(uuid=project.uuid).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Lex I Notice: Project UUID '{project.uuid}' already exists in the ledger.",
            )

        db_record = AshArchiveRecordModel(
            uuid=project.uuid,
            content_hash=content_hash,
            payload=payload_json,
            status="sealed",
            user_id=1,
        )
        session.add(db_record)
        session.commit()
        session.refresh(db_record)

        return IngestionResponse(
            status="sealed",
            record_id=db_record.id,
            uuid=db_record.uuid,
            content_hash=db_record.content_hash,
            timestamp=db_record.created_at,
        )
    except HTTPException as he:
        session.rollback()
        raise he
    except Exception as e:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to catalog project manifest: {str(e)}",
        )
    finally:
        session.close()


@app.get("/api/v1/projects/ledger", response_model=PaginatedLedgerResponse)
def query_ledger(
    limit: int = Query(18, ge=1, le=200),
    offset: int = Query(0, ge=0),
    search: Optional[str] = Query(None, description="Search term across name, type, or spectral constant"),
    stratum: Optional[str] = Query(None, description="Filter by stratum (AI Studio, Google Cloud, Firebase)"),
    status: Optional[str] = Query(None, description="Filter by status (Active, Sealed, Archived)"),
):
    """Retrieves server-side filtered, paginated project entries across all 76 database rows."""
    session = SessionLocal()
    try:
        query = session.query(AshArchiveRecordModel)

        # Apply server-side filters extracting JSON payload fields via SQLite JSON functions or text matching
        if stratum and stratum != "All":
            query = query.filter(AshArchiveRecordModel.payload.like(f'%"{stratum}"%'))

        if status and status != "All":
            # Match status column or payload status
            query = query.filter(
                sa.or_(
                    AshArchiveRecordModel.status.ilike(status),
                    AshArchiveRecordModel.payload.ilike(f'%"{status}"%')
                )
            )

        if search and search.strip():
            term = search.strip()
            query = query.filter(AshArchiveRecordModel.payload.ilike(f'%{term}%'))

        total_count = query.with_entities(sa.func.count(AshArchiveRecordModel.id)).scalar() or 0

        records = (
            query.order_by(AshArchiveRecordModel.id.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )

        items = [
            {
                "id": r.id,
                "uuid": r.uuid,
                "content_hash": r.content_hash,
                "status": r.status,
                "created_at": r.created_at.isoformat(),
                "payload": json.loads(r.payload),
            }
            for r in records
        ]

        return PaginatedLedgerResponse(
            total=total_count,
            limit=limit,
            offset=offset,
            items=items,
        )
    finally:
        session.close()
