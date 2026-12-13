import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./razorguard.db")

engine_kwargs = {}
if DATABASE_URL.startswith("sqlite"):
    engine_kwargs["connect_args"] = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, **engine_kwargs)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_schema_compatibility():
    """Safely add new columns to existing tables without losing existing records."""
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())

    column_migrations = {
        "transactions": {
            "order_id": "VARCHAR",
            "payment_status": "VARCHAR DEFAULT 'SUCCESS'",
            "failure_reason": "VARCHAR",
            "final_decision": "VARCHAR",
            "decision_confidence": "FLOAT",
            "location_anomaly": "BOOLEAN DEFAULT 0",
        },
        "investigations": {
            "structured_evidence": "TEXT",
            "tool_calls": "TEXT",
            "agent_response": "TEXT",
            "final_decision": "VARCHAR",
            "decision_policy": "VARCHAR",
            "decision_reason": "TEXT",
            "decision_confidence": "FLOAT",
        },
    }

    with engine.begin() as conn:
        for table_name, columns in column_migrations.items():
            if table_name not in existing_tables:
                continue
            current_cols = {col["name"] for col in inspector.get_columns(table_name)}
            for col_name, col_ddl in columns.items():
                if col_name not in current_cols:
                    conn.execute(
                        text(f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_ddl}")
                    )
        if "transactions" in existing_tables and "audit_trail" in existing_tables:
            conn.execute(
                text(
                    "UPDATE transactions "
                    "SET final_decision = recommendation "
                    "WHERE (final_decision IS NULL OR (final_decision = 'ALLOW' AND recommendation != 'ALLOW')) "
                    "AND transaction_id NOT IN (SELECT transaction_id FROM audit_trail)"
                )
            )
