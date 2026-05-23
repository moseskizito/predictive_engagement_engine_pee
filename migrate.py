"""
Migration script to load JSON data into SQLite.
Run this once to populate the database.

Usage:
    python migrate.py
"""

import json
from pathlib import Path
from sqlalchemy.orm import Session
from database import engine, SessionLocal, init_db
from models import (
    Base,
    Customer,
    Banker,
    Recommendation,
    Action,
    Campaign,
    Experiment,
    ModelRegistry,
    ModelScore,
    GovernanceCheck,
    Interaction,
    AuditEvent,
)

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"

DATASET_MAPPING = {
    "customers.json": (Customer, "customer_id"),
    "bankers.json": (Banker, "banker_id"),
    "nba_recommendations.json": (Recommendation, "recommendation_id"),
    "action_catalogue.json": (Action, "action_id"),
    "campaigns.json": (Campaign, "campaign_id"),
    "experiments.json": (Experiment, "experiment_id"),
    "model_registry.json": (ModelRegistry, "model_id"),
    "model_scores.json": (ModelScore, "score_id"),
    "governance_checks.json": (GovernanceCheck, "governance_check_id"),
    "interactions.json": (Interaction, "interaction_id"),
    "audit_events.json": (AuditEvent, "audit_event_id"),
}


def load_json_file(filename: str) -> list:
    """Load JSON file from data directory."""
    filepath = DATA_DIR / filename
    if not filepath.exists():
        print(f"Warning: {filename} not found, skipping...")
        return []
    
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    return data if isinstance(data, list) else [data]


def migrate():
    """Load all JSON data into SQLite."""
    from datetime import datetime
    
    # Create tables
    print("Creating database tables...")
    init_db()
    print("✓ Tables created")
    
    db = SessionLocal()
    
    try:
        for filename, (model_class, id_field) in DATASET_MAPPING.items():
            print(f"\nLoading {filename}...")
            data = load_json_file(filename)
            
            if not data:
                continue
            
            # Check if data already exists
            existing_count = db.query(model_class).count()
            if existing_count > 0:
                print(f"  ✓ {existing_count} records already exist, skipping...")
                continue
            
            for record in data:
                try:
                    # Filter fields to only those in the model
                    model_fields = {col.name for col in model_class.__table__.columns}
                    filtered_record = {k: v for k, v in record.items() if k in model_fields}
                    
                    # Parse datetime fields
                    datetime_fields = {"created_at", "occurred_at", "checked_at", "timestamp", "valid_from", "expires_at"}
                    for field in datetime_fields:
                        if field in filtered_record and filtered_record[field]:
                            try:
                                filtered_record[field] = datetime.fromisoformat(filtered_record[field].replace("Z", "+00:00"))
                            except (ValueError, AttributeError):
                                pass
                    
                    instance = model_class(**filtered_record)
                    db.add(instance)
                except Exception as e:
                    print(f"  Error loading record {record.get(id_field, 'unknown')}: {e}")
                    continue
            
            db.commit()
            print(f"  ✓ Loaded {len(data)} records")
        
        print("\n✓ Migration complete!")
        
    except Exception as e:
        print(f"\n✗ Migration failed: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    migrate()
