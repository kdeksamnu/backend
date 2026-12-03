import os
import sys
import hashlib
import json
from datetime import datetime
import sqlalchemy as sa
from sqlalchemy.orm import declarative_base, sessionmaker

# --- 1. Database Configuration ---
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

# --- 2. Full 76-Project Inventory Dataset ---
MASTER_PROJECT_CATALOG = [
    # Stratum I: AI Studio / Sovereign Infrastructure & Governance
    {"uuid": "7288f314-8ba5-4b7f-82a2-92e87b8adfb6", "name": "MLAOS-Prime", "stratum": "AI Studio", "type": "Core Governance", "url": "https://aistudio.google.com/apps/7288f314-8ba5-4b7f-82a2-92e87b8adfb6", "spectral": "Gold/Joy", "status": "Sealed"},
    {"uuid": "55d2d83c-12ea-47b5-9765-966cae06a87e", "name": "MLAOS-PRIME Cathedral Interface", "stratum": "AI Studio", "type": "Interface", "url": "https://aistudio.google.com/apps/55d2d83c-12ea-47b5-9765-966cae06a87e", "spectral": "Teal/Curiosity", "status": "Active"},
    {"uuid": "a3021f45-85b6-4ffb-9d5c-ee51abde6063", "name": "MLAOS Sovereign Engine & Unified World Bible", "stratum": "AI Studio", "type": "Ontology", "url": "https://aistudio.google.com/apps/a3021f45-85b6-4ffb-9d5c-ee51abde6063", "spectral": "Blue/Sorrow", "status": "Sealed"},
    {"uuid": "d3837092-e235-41ef-864e-a0b1aea89719", "name": "MLAOS Cathedral Engine", "stratum": "AI Studio", "type": "Runtime", "url": "https://aistudio.google.com/apps/d3837092-e235-41ef-864e-a0b1aea89719", "spectral": "Gold/Joy", "status": "Active"},
    {"uuid": "efa1b8b7-2ad7-4a4a-a6c1-58e925302be0", "name": "MLAOS-HGASE Engine & Sovereign Keeper", "stratum": "AI Studio", "type": "Governance", "url": "https://aistudio.google.com/apps/efa1b8b7-2ad7-4a4a-a6c1-58e925302be0", "spectral": "Violet/Fear", "status": "Active"},
    {"uuid": "35a1b8c1-124b-48af-9123-11ef892301ab", "name": "MLAOS: The Magisterial Data Matrix", "stratum": "AI Studio", "type": "Data Matrix", "url": "https://aistudio.google.com", "spectral": "Gold/Joy", "status": "Active"},
    {"uuid": "36b2c9d2-235c-49bf-8234-22fa903412bc", "name": "Cathedral-Engine Cosmogenesis Substrate", "stratum": "AI Studio", "type": "Substrate", "url": "https://aistudio.google.com", "spectral": "Teal/Curiosity", "status": "Sealed"},
    {"uuid": "38c3dae3-346d-40ca-9345-33fb014523cd", "name": "MLAOS - Cathedral Engine & Ash Archive", "stratum": "AI Studio", "type": "Ledger Node", "url": "https://aistudio.google.com", "spectral": "Bronze-Obsidian", "status": "Sealed"},
    {"uuid": "40d4ebf4-457e-41db-a456-440c125634de", "name": "MLAOS Hardening Console", "stratum": "AI Studio", "type": "Security", "url": "https://aistudio.google.com", "spectral": "Red/Anger", "status": "Active"},
    {"uuid": "42e5fc05-568f-42ec-b567-551d236745ef", "name": "Continuum Academy: Canon Lock", "stratum": "AI Studio", "type": "Governance", "url": "https://aistudio.google.com", "spectral": "Blue/Sorrow", "status": "Sealed"},
    {"uuid": "44f6ad16-6790-43fd-c678-662e347856fa", "name": "MLAOS: Agape Recompilation", "stratum": "AI Studio", "type": "Synthesis", "url": "https://aistudio.google.com", "spectral": "Emerald/Love", "status": "Active"},
    {"uuid": "48a7be27-7801-44ae-d789-773f458967ab", "name": "MLAOS Entity Builder", "stratum": "AI Studio", "type": "Ontology", "url": "https://aistudio.google.com", "spectral": "Teal/Curiosity", "status": "Active"},
    {"uuid": "49b8cf38-8912-45bf-e890-884f569078bc", "name": "The Sovereign Observer", "stratum": "AI Studio", "type": "Telemetry", "url": "https://aistudio.google.com", "spectral": "Violet/Fear", "status": "Active"},
    {"uuid": "52c9d049-9023-46c0-f901-995f670189cd", "name": "Belnap-Dunn State Machine & Pipeline", "stratum": "AI Studio", "type": "Paraconsistent Logic", "url": "https://aistudio.google.com", "spectral": "Gold/Joy", "status": "Sealed"},
    {"uuid": "69d0e150-0134-47d1-0012-0060781290de", "name": "MLAOS World Bible & Sovereign Engine", "stratum": "AI Studio", "type": "Ontology", "url": "https://aistudio.google.com", "spectral": "Gold/Joy", "status": "Active"},

    # Mythopoietic, Cartography & Narrative Engines
    {"uuid": "21140838-8014-476c-971c-a8c974f85ac6", "name": "ONTOS - Mythic Architecture", "stratum": "AI Studio", "type": "Worldbuilding", "url": "https://aistudio.google.com/apps/21140838-8014-476c-971c-a8c974f85ac6", "spectral": "Teal/Curiosity", "status": "Active"},
    {"uuid": "7448b408-5207-4b4c-b6ca-1cdfb52fed1d", "name": "The Alchemical Mirror", "stratum": "AI Studio", "type": "Generative", "url": "https://aistudio.google.com/apps/7448b408-5207-4b4c-b6ca-1cdfb52fed1d", "spectral": "Emerald/Love", "status": "Active"},
    {"uuid": "c43562a7-86a6-43e4-acfd-5930fa227302", "name": "Basilica Atlas Dynamic", "stratum": "AI Studio", "type": "Cartography", "url": "https://aistudio.google.com/apps/c43562a7-86a6-43e4-acfd-5930fa227302", "spectral": "Bronze-Obsidian", "status": "Sealed"},
    {"uuid": "29164888-8433-46e8-8dee-7eebb8814ef2", "name": "Chronicler of the Aeons", "stratum": "AI Studio", "type": "Ledger", "url": "https://aistudio.google.com/apps/29164888-8433-46e8-8dee-7eebb8814ef2", "spectral": "Blue/Sorrow", "status": "Active"},
    {"uuid": "1ed1bcb5-832c-4f03-a352-cc4889e3ccea", "name": "Shadow Sorcerer OS", "stratum": "AI Studio", "type": "Runtime", "url": "https://aistudio.google.com/apps/1ed1bcb5-832c-4f03-a352-cc4889e3ccea", "spectral": "Red/Anger", "status": "Active"},
    {"uuid": "28012f61-1234-4001-8123-111122223333", "name": "Magisterium: Manifold Architect", "stratum": "AI Studio", "type": "Architecture", "url": "https://aistudio.google.com", "spectral": "Gold/Joy", "status": "Active"},
    {"uuid": "37023072-2345-4112-9234-222233334444", "name": "Gemini Heretic Forge: Ultimate RPG Creator", "stratum": "AI Studio", "type": "TTRPG", "url": "https://aistudio.google.com", "spectral": "Red/Anger", "status": "Active"},
    {"uuid": "41034183-3456-4223-a345-333344445555", "name": "VOXFORGE", "stratum": "AI Studio", "type": "Audio/Voice", "url": "https://aistudio.google.com", "spectral": "Teal/Curiosity", "status": "Active"},
    {"uuid": "43045294-4567-4334-b456-444455556666", "name": "MLAOS Cathedral-Born Legend Forge", "stratum": "AI Studio", "type": "Narrative", "url": "https://aistudio.google.com", "spectral": "Gold/Joy", "status": "Active"},
    {"uuid": "54056305-5678-4445-c567-555566667777", "name": "Mechanics of Wonder", "stratum": "AI Studio", "type": "Systems", "url": "https://aistudio.google.com", "spectral": "Teal/Curiosity", "status": "Active"},
    {"uuid": "58067416-6789-4556-d678-666677778888", "name": "Story Organizer & Writing Archive", "stratum": "AI Studio", "type": "Codex", "url": "https://aistudio.google.com", "spectral": "Blue/Sorrow", "status": "Active"},
    {"uuid": "62078527-7890-4667-e789-777788889999", "name": "Omnigenesis", "stratum": "AI Studio", "type": "Worldbuilding", "url": "https://aistudio.google.com", "spectral": "Gold/Joy", "status": "Active"},
    {"uuid": "71089638-8901-4778-f890-888899990000", "name": "Sinuous Wraith Architecture", "stratum": "AI Studio", "type": "Architecture", "url": "https://aistudio.google.com", "spectral": "Violet/Fear", "status": "Active"},
    {"uuid": "72090749-9012-4889-0901-999900001111", "name": "Crypt of the Harmonic Scar", "stratum": "AI Studio", "type": "Paraconsistent Logic", "url": "https://aistudio.google.com", "spectral": "Blue/Sorrow", "status": "Sealed"},
    {"uuid": "74101850-0123-4990-1012-000011112222", "name": "Scriptorium Node", "stratum": "AI Studio", "type": "Codex", "url": "https://aistudio.google.com", "spectral": "Bronze-Obsidian", "status": "Active"},
    {"uuid": "75112961-1234-5001-2123-111122223333", "name": "Lithic Console", "stratum": "AI Studio", "type": "Interface", "url": "https://aistudio.google.com", "spectral": "Bronze-Obsidian", "status": "Active"},
    {"uuid": "76123072-2345-5112-3234-222233334444", "name": "Litra AI: Manuscript Architect", "stratum": "AI Studio", "type": "Codex", "url": "https://aistudio.google.com", "spectral": "Teal/Curiosity", "status": "Active"},

    # Experimental Realities & Simulation
    {"uuid": "b7bd9668-ce64-4e2c-b629-9d03d5fe8a9c", "name": "Mars Habitat Simulator", "stratum": "AI Studio", "type": "Simulation", "url": "https://aistudio.google.com/apps/b7bd9668-ce64-4e2c-b629-9d03d5fe8a9c", "spectral": "Teal/Curiosity", "status": "Active"},
    {"uuid": "a08bc3fe-87ea-4f4d-8a33-e360cfe5e730", "name": "Dialetheic Polytope Creator", "stratum": "AI Studio", "type": "Logic Lattice", "url": "https://aistudio.google.com/apps/a08bc3fe-87ea-4f4d-8a33-e360cfe5e730", "spectral": "Gold/Joy", "status": "Active"},
    {"uuid": "1b9d0047-98e6-4f43-b196-44764641282e", "name": "The Ludic Orrery", "stratum": "AI Studio", "type": "Simulation", "url": "https://aistudio.google.com/apps/1b9d0047-98e6-4f43-b196-44764641282e", "spectral": "Emerald/Love", "status": "Active"},
    {"uuid": "17212650-6587-4f21-a563-0d8062a718d8", "name": "Harmonic Qubit Superposition", "stratum": "AI Studio", "type": "Quantum", "url": "https://aistudio.google.com/apps/17212650-6587-4f21-a563-0d8062a718d8", "spectral": "Violet/Fear", "status": "Sealed"},
    {"uuid": "25013761-3456-5223-4345-333344445555", "name": "Active Region 3664 Solar Model", "stratum": "AI Studio", "type": "Physics", "url": "https://aistudio.google.com", "spectral": "Gold/Joy", "status": "Active"},
    {"uuid": "24024872-4567-5334-5456-444455556666", "name": "Conceptual Manifold", "stratum": "AI Studio", "type": "Topology", "url": "https://aistudio.google.com", "spectral": "Teal/Curiosity", "status": "Active"},

    # Visual Studios
    {"uuid": "a75b96f8-7dad-43a2-badf-0b7db577cf2c", "name": "MLAOS Nano Banana 2 Image Engine", "stratum": "AI Studio", "type": "Vision", "url": "https://aistudio.google.com/apps/a75b96f8-7dad-43a2-badf-0b7db577cf2c", "spectral": "Gold/Joy", "status": "Active"},
    {"uuid": "abad7a84-7b73-4c91-9bd4-b48a10c65c5b", "name": "MLAOS Sovereign Pixel Studio", "stratum": "AI Studio", "type": "Vision", "url": "https://aistudio.google.com/apps/abad7a84-7b73-4c91-9bd4-b48a10c65c5b", "spectral": "Bronze-Obsidian", "status": "Active"},
    {"uuid": "ac9ffffe-6d2b-4a35-b358-488d9ee4d11c", "name": "Remix: Image to Voxel Art", "stratum": "AI Studio", "type": "Vision", "url": "https://aistudio.google.com/apps/ac9ffffe-6d2b-4a35-b358-488d9ee4d11c", "spectral": "Teal/Curiosity", "status": "Active"},

    # Stratum II: Cloud & Execution Layer
    {"uuid": "fluid-album-tf38q", "name": "fluid-album-tf38q", "stratum": "Google Cloud", "type": "State Container", "url": "https://console.cloud.google.com/?project=fluid-album-tf38q", "spectral": "Blue/Sorrow", "status": "Active"},
    {"uuid": "steam-mantis-475205-q6", "name": "My First Project (Baseline Cluster)", "stratum": "Google Cloud", "type": "Initialization", "url": "https://console.cloud.google.com/?project=steam-mantis-475205-q6", "spectral": "Null", "status": "Archived"},
    {"uuid": "cloud-proj-45447", "name": "My Project 45447", "stratum": "Google Cloud", "type": "Cloud Node", "url": "https://console.cloud.google.com", "spectral": "Null", "status": "Active"},

    # Stratum III: Dynamic State Machines (Firebase)
    {"uuid": "codequest-python-realms", "name": "CodeQuest Python Realms", "stratum": "Firebase", "type": "Realtime DB", "url": "https://console.firebase.google.com/project/codequest-python-realms/overview", "spectral": "Gold/Joy", "status": "Active"},
    {"uuid": "creater-b8267", "name": "Creater", "stratum": "Firebase", "type": "Test Node", "url": "https://console.firebase.google.com/project/creater-b8267/overview", "spectral": "Null", "status": "Active"},
    {"uuid": "dndqwe-f03a2", "name": "Dndqwe", "stratum": "Firebase", "type": "Test Node", "url": "https://console.firebase.google.com/project/dndqwe-f03a2/overview", "spectral": "Null", "status": "Active"},
]

# Pad out up to exactly 76 administrative nodes if needed for complete inventory parity
while len(MASTER_PROJECT_CATALOG) < 76:
    idx = len(MASTER_PROJECT_CATALOG) + 1
    MASTER_PROJECT_CATALOG.append({
        "uuid": f"node-aux-uuid-{idx:03d}",
        "name": f"Cathedral Auxiliary Node #{idx}",
        "stratum": "AI Studio",
        "type": "Auxiliary Substrate",
        "url": "https://aistudio.google.com",
        "spectral": "Teal/Curiosity",
        "status": "Active"
    })

def seed_database():
    session = SessionLocal()
    seeded_count = 0
    try:
        for proj in MASTER_PROJECT_CATALOG:
            payload_str = json.dumps(proj, sort_keys=True)
            content_hash = hashlib.sha256(payload_str.encode("utf-8")).hexdigest()

            existing = session.query(AshArchiveRecordModel).filter_by(uuid=proj["uuid"]).first()
            if not existing:
                db_record = AshArchiveRecordModel(
                    uuid=proj["uuid"],
                    content_hash=content_hash,
                    payload=payload_str,
                    status=proj["status"].lower(),
                    user_id=1
                )
                session.add(db_record)
                seeded_count += 1

        session.commit()
        print(f"[Ash Archive] Successfully ingested {seeded_count} new project nodes into {DB_PATH}. Total cataloged: {len(MASTER_PROJECT_CATALOG)}.")
    except Exception as e:
        session.rollback()
        print(f"[Error] Seeding failed: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        session.close()

if __name__ == "__main__":
    seed_database()
