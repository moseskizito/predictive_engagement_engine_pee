# SQLite Migration Guide

This guide walks you through converting your Predictive Engagement Engine from JSON files to SQLite.

## Step 1: Install Dependencies

```bash
python -m pip install -r requirements.txt
```

This installs `sqlalchemy`, which is now required.

## Step 2: Migrate Data from JSON to SQLite

Run the migration script to load all JSON data into the SQLite database:

```bash
python migrate.py
```

Expected output:
```
Creating database tables...
✓ Tables created

Loading customers.json...
  ✓ Loaded 20 records

Loading bankers.json...
  ✓ Loaded 5 records

...

✓ Migration complete!
```

This creates `pee.db` in your project folder and populates all tables with data from `data/*.json` files.

## Step 3: Switch to Database-Backed API

The new database-aware version of the app is in `app_db.py`.

### Option A: Replace Original (Recommended)
```bash
# Backup original app.py just in case
copy app.py app_original.py

# Replace with database version
copy app_db.py app.py
```

### Option B: Run Database Version Without Replacing
```bash
python app_db.py
```

## Step 4: Verify the Setup

Start the app:

```bash
py app.py
```

Check the API health endpoint:
```
http://localhost:8000/api/health
```

You should see:
```json
{
  "status": "ok",
  "service": "predictive-engagement-engine",
  "database": "sqlite",
  "records": {
    "customers": 20,
    "bankers": 5,
    "recommendations": 25,
    "actions": 12
  },
  "scoring_models": ["churn", "financial_health", "propensity", "suitability"]
}
```

## What Changed

### Before (JSON Files)
- Data stored in `data/*.json` files
- Read synchronously on each API request
- No concurrent writes
- File I/O overhead

### After (SQLite)
- Data stored in `pee.db` (single file)
- Queried via SQLAlchemy ORM
- Better performance, cleaner code
- Can add write endpoints later
- Built-in transactions and data integrity

## Database Schema

Tables created:
- `customers` - Customer profiles and segments
- `bankers` - Banker information and permissions
- `recommendations` - NBA recommendations
- `actions` - Available actions/offers
- `campaigns` - Campaign definitions
- `experiments` - A/B experiments
- `model_registry` - Available ML models
- `model_scores` - Pre-computed scores
- `governance_checks` - Compliance checks
- `interactions` - Customer interactions
- `audit_events` - System audit trail

## API Compatibility

All API endpoints remain the same! Your frontend doesn't need changes:
- `GET /api/customers`
- `GET /api/bankers`
- `GET /api/recommendations`
- `GET /api/scoring/recommendations`
- `GET /api/validation/report`
- etc.

## Reverting to JSON

If you need to go back to JSON mode:
```bash
copy app_original.py app.py
python app.py
```

The JSON files remain in `data/` folder.

## Next Steps

Now that you're on SQLite, you can:
1. Add write endpoints to create/update records
2. Implement proper audit logging
3. Add database indexing for performance
4. Set up data backups
5. Migrate to PostgreSQL for production
