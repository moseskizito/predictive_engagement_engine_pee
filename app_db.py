from __future__ import annotations

import os
import socket
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    import uvicorn
    from fastapi import FastAPI, HTTPException, Depends
    from fastapi.responses import FileResponse
    from sqlalchemy.orm import Session
except ModuleNotFoundError as exc:
    missing_package = exc.name
    raise SystemExit(
        f"Missing Python package: {missing_package}\n"
        "Install the backend requirements with:\n"
        "python -m pip install -r requirements.txt\n"
        "Then run the app again with:\n"
        "py app.py"
    ) from exc

from database import get_db, init_db
from models import (
    Customer, Banker, Recommendation, Action, Campaign, Experiment,
    ModelRegistry, ModelScore, GovernanceCheck, Interaction, AuditEvent
)

ROOT = Path(__file__).resolve().parent
DEFAULT_PORT = 8000

SCORING_VERSION = "0.1.0"

MODEL_DEFINITIONS = {
    "churn": {
        "model_id": "SCORE-CHURN-001",
        "model_name": "Rule-based Churn Risk",
        "model_type": "churn",
        "version": SCORING_VERSION,
    },
    "propensity": {
        "model_id": "SCORE-PROP-001",
        "model_name": "Rule-based Product Propensity",
        "model_type": "propensity",
        "version": SCORING_VERSION,
    },
    "financial_health": {
        "model_id": "SCORE-FH-001",
        "model_name": "Rule-based Financial Health Need",
        "model_type": "financial_health",
        "version": SCORING_VERSION,
    },
    "suitability": {
        "model_id": "SCORE-SUIT-001",
        "model_name": "Rule-based Suitability",
        "model_type": "suitability",
        "version": SCORING_VERSION,
    },
}

VALIDATION_RULES = [
    {
        "rule_id": "required-fields",
        "description": "Core records must include the fields required by the data model.",
        "severity": "error",
    },
    {
        "rule_id": "unique-identifiers",
        "description": "Primary identifiers must be unique inside each dataset.",
        "severity": "error",
    },
    {
        "rule_id": "relationship-integrity",
        "description": "Foreign keys must reference existing records.",
        "severity": "error",
    },
    {
        "rule_id": "allowed-values",
        "description": "Statuses, risk bands, objectives, sentiments, and result values must use approved vocabulary.",
        "severity": "error",
    },
    {
        "rule_id": "numeric-ranges",
        "description": "Scores, confidence values, allocation values, and percentages must be within expected ranges.",
        "severity": "error",
    },
    {
        "rule_id": "date-order",
        "description": "Campaign, score, and timestamp dates must be parseable and logically ordered.",
        "severity": "error",
    },
    {
        "rule_id": "banker-permissions",
        "description": "Assigned bankers should have the permissions required by the recommended action.",
        "severity": "warning",
    },
    {
        "rule_id": "consent-and-suitability",
        "description": "Recommendations should respect data-use consent, channel restrictions, vulnerability flags, and suitability guardrails.",
        "severity": "warning",
    },
    {
        "rule_id": "experiment-design",
        "description": "Experiment variants should have complete allocation and metric definitions.",
        "severity": "warning",
    },
]

ALLOWED_CUSTOMER_TYPES = {"individual", "household", "sme", "commercial", "corporate"}
ALLOWED_RELATIONSHIP_TIERS = {"standard", "priority", "premium", "strategic"}
ALLOWED_RISK_BANDS = {"low", "medium", "high", "critical"}
ALLOWED_SENTIMENTS = {"positive", "neutral", "negative", "anxious", "frustrated", "unknown"}
ALLOWED_OBJECTIVES = {"growth", "retention", "customer_outcome", "outcomes", "risk_reduction", "service_quality"}
ALLOWED_RECOMMENDATION_STATUSES = {"new", "assigned", "accepted", "deferred", "completed", "expired", "rejected"}
ALLOWED_CAMPAIGN_STATUSES = {"draft", "live", "paused", "completed", "archived"}
ALLOWED_EXPERIMENT_STATUSES = {"planned", "live", "analysing", "winner_selected", "stopped"}
ALLOWED_GOVERNANCE_RESULTS = {"passed", "warning", "failed", "review_required"}
ALLOWED_REVIEW_STATUSES = {"not_required", "pending", "approved", "rejected", "escalated"}
ALLOWED_INTERACTION_OUTCOMES = {"accepted", "declined", "follow_up", "unreachable", "complaint", "resolved", "no_action"}
ALLOWED_ACTOR_TYPES = {"system", "banker", "analyst", "reviewer", "admin"}
ALLOWED_ENTITY_TYPES = {"model", "recommendation", "campaign", "experiment", "action", "governance_check", "customer"}
ALLOWED_ACTION_TYPES = {"product_offer", "service_recovery", "financial_health_support", "retention_action", "advice"}

app = FastAPI(
    title="Predictive Engagement Engine API",
    description=(
        "Backend API for customer analytics, predictive model scores, "
        "NBA recommendations, experiments, and responsible AI governance."
    ),
    version="0.1.0",
)


def find_port(start_port: int) -> int:
    for port in range(start_port, start_port + 50):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

            try:
                sock.bind(("127.0.0.1", port))
            except OSError:
                continue

            return port

    raise RuntimeError("No available local port found.")


def get_nested(record: dict[str, Any], path: str) -> Any:
    current: Any = record

    for part in path.split("."):
        if not isinstance(current, dict) or part not in current:
            return None

        current = current[part]

    return current


def issue(
    severity: str,
    dataset: str,
    entity_id: str | None,
    field: str,
    rule_id: str,
    message: str,
) -> dict[str, str | None]:
    return {
        "severity": severity,
        "dataset": dataset,
        "entity_id": entity_id,
        "field": field,
        "rule_id": rule_id,
        "message": message,
    }


def add_issue(
    issues: list[dict[str, str | None]],
    severity: str,
    dataset: str,
    entity_id: str | None,
    field: str,
    rule_id: str,
    message: str,
) -> None:
    issues.append(issue(severity, dataset, entity_id, field, rule_id, message))


def parse_datetime(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None

    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def clamp(value: float, minimum: float = 0.0, maximum: float = 1.0) -> float:
    return max(minimum, min(maximum, value))


def score_band(score: float) -> str:
    if score >= 0.78:
        return "high"

    if score >= 0.48:
        return "medium"

    return "low"


def risk_band_value(band: str | None) -> float:
    return {
        "low": 0.18,
        "medium": 0.48,
        "high": 0.76,
        "critical": 0.9,
    }.get((band or "low").lower(), 0.25)


def sentiment_value(sentiment: str | None) -> float:
    return {
        "positive": -0.08,
        "neutral": 0.0,
        "anxious": 0.12,
        "frustrated": 0.2,
        "negative": 0.24,
        "unknown": 0.04,
    }.get((sentiment or "unknown").lower(), 0.04)


def add_driver(drivers: list[str], condition: bool, text: str) -> None:
    if condition:
        drivers.append(text)


def model_to_dict(model_instance: Any) -> dict[str, Any]:
    """Convert SQLAlchemy model to dictionary."""
    if model_instance is None:
        return {}
    
    return {column.name: getattr(model_instance, column.name) for column in model_instance.__table__.columns}


def customer_name(customer: dict[str, Any] | Customer) -> str:
    if isinstance(customer, Customer):
        return customer.name or customer.customer_id
    return str(customer.get("name") or customer.get("customer_id"))


def churn_score(customer: dict[str, Any] | Customer) -> dict[str, Any]:
    if isinstance(customer, Customer):
        financial = customer.financial_profile or {}
        engagement = customer.engagement_profile or {}
        risk = customer.risk_profile or {}
        customer_id = customer.customer_id
    else:
        financial = customer.get("financial_profile", {})
        engagement = customer.get("engagement_profile", {})
        risk = customer.get("risk_profile", {})
        customer_id = customer.get("customer_id")

    complaints = int(engagement.get("complaints_90d") or 0)
    wallet_share = float(financial.get("estimated_wallet_share") or 0.0)
    product_count = int(financial.get("product_count") or 0)
    sentiment = engagement.get("sentiment")
    drivers: list[str] = []

    score = 0.16
    score += risk_band_value(risk.get("churn_risk_band")) * 0.42
    score += min(0.22, complaints * 0.08)
    score += sentiment_value(sentiment)

    if wallet_share < 0.4:
        score += 0.08
        drivers.append("Low estimated wallet share indicates relationship leakage.")

    if product_count >= 5:
        score -= 0.06
        drivers.append("Higher product holding reduces relationship exit risk.")

    add_driver(drivers, complaints > 0, f"{complaints} complaint(s) recorded in the last 90 days.")
    add_driver(drivers, sentiment in {"frustrated", "negative"}, f"Recent sentiment is {sentiment}.")
    add_driver(drivers, risk.get("churn_risk_band") in {"medium", "high"}, f"Source risk band is {risk.get('churn_risk_band')}.")

    score = clamp(score)
    return make_score(customer_id, "churn", score, drivers or ["No major churn stressors detected."], customer_name(customer))


def propensity_score(customer: dict[str, Any] | Customer) -> dict[str, Any]:
    if isinstance(customer, Customer):
        financial = customer.financial_profile or {}
        engagement = customer.engagement_profile or {}
        risk = customer.risk_profile or {}
        consent = customer.consent_profile or {}
        customer_id = customer.customer_id
        customer_type = customer.customer_type
    else:
        financial = customer.get("financial_profile", {})
        engagement = customer.get("engagement_profile", {})
        risk = customer.get("risk_profile", {})
        consent = customer.get("consent_profile", {})
        customer_id = customer.get("customer_id")
        customer_type = customer.get("customer_type")

    customer_type = str(customer_type or "").lower()
    wallet_share = float(financial.get("estimated_wallet_share") or 0.0)
    revenue = float(financial.get("annual_revenue_usd") or 0.0)
    product_count = int(financial.get("product_count") or 0)
    digital_activity = int(engagement.get("digital_activity_30d") or 0)
    drivers: list[str] = []

    score = 0.22

    if customer_type in {"commercial", "sme", "corporate"}:
        score += 0.22
        drivers.append("Business customer type is eligible for commercial growth actions.")

    score += clamp(1 - wallet_share) * 0.2
    score += min(0.14, revenue / 100_000_000)
    score += min(0.08, product_count * 0.015)
    score += min(0.08, digital_activity / 300)

    if risk.get("credit_risk_band") == "high":
        score -= 0.26
        drivers.append("High credit risk reduces growth suitability.")

    if consent.get("data_use_allowed") is False:
        score -= 0.35
        drivers.append("Data-use consent is not available.")

    add_driver(drivers, wallet_share < 0.5, "Wallet-share headroom suggests cross-sell opportunity.")
    add_driver(drivers, revenue >= 1_000_000, "Revenue scale supports commercial value.")
    add_driver(drivers, digital_activity >= 10, "Recent digital activity shows engagement.")

    score = clamp(score)
    return make_score(customer_id, "propensity", score, drivers or ["Moderate propensity based on available profile signals."], customer_name(customer))


def financial_health_score(customer: dict[str, Any] | Customer) -> dict[str, Any]:
    if isinstance(customer, Customer):
        financial = customer.financial_profile or {}
        engagement = customer.engagement_profile or {}
        risk = customer.risk_profile or {}
        customer_id = customer.customer_id
    else:
        financial = customer.get("financial_profile", {})
        engagement = customer.get("engagement_profile", {})
        risk = customer.get("risk_profile", {})
        customer_id = customer.get("customer_id")

    deposits = float(financial.get("average_deposit_balance_usd") or 0.0)
    loan_balance = float(financial.get("loan_balance_usd") or 0.0)
    debt_to_deposit = loan_balance / max(deposits, 1.0)
    sentiment = engagement.get("sentiment")
    drivers: list[str] = []

    score = 0.18
    score += min(0.28, debt_to_deposit / 18)
    score += risk_band_value(risk.get("credit_risk_band")) * 0.22
    score += max(0.0, sentiment_value(sentiment)) * 0.85

    if risk.get("vulnerability_flag"):
        score += 0.28
        drivers.append("Customer has a vulnerability flag requiring support-aware handling.")

    if deposits < 5_000:
        score += 0.1
        drivers.append("Low deposit buffer may indicate limited emergency liquidity.")

    add_driver(drivers, debt_to_deposit > 4, "Loan balance is high relative to deposits.")
    add_driver(drivers, sentiment == "anxious", "Anxious sentiment indicates possible financial stress.")
    add_driver(drivers, risk.get("credit_risk_band") in {"medium", "high"}, f"Credit risk band is {risk.get('credit_risk_band')}.")

    score = clamp(score)
    return make_score(customer_id, "financial_health", score, drivers or ["No acute financial-health stressor detected."], customer_name(customer))


def suitability_score(customer: dict[str, Any] | Customer, action: dict[str, Any] | Action) -> dict[str, Any]:
    if isinstance(customer, Customer):
        risk = customer.risk_profile or {}
        consent = customer.consent_profile or {}
        customer_id = customer.customer_id
        customer_type = customer.customer_type
    else:
        risk = customer.get("risk_profile", {})
        consent = customer.get("consent_profile", {})
        customer_id = customer.get("customer_id")
        customer_type = customer.get("customer_type")

    if isinstance(action, Action):
        action_dict = {
            "action_id": action.action_id,
            "action_name": action.action_name,
            "action_type": action.action_type,
            "objective": action.action_type,
        }
    else:
        action_dict = action

    customer_type = str(customer_type or "").lower()
    action_type = str(action_dict.get("action_type") or "").lower()
    objective = str(action_dict.get("objective") or "").lower()
    drivers: list[str] = []
    score = 0.86

    if consent.get("data_use_allowed") is False:
        score -= 0.45
        drivers.append("Data-use consent is unavailable.")

    if risk.get("conduct_restriction"):
        score -= 0.5
        drivers.append("Conduct restriction blocks automated action.")

    if risk.get("credit_risk_band") == "high" and action_type == "product_offer":
        score -= 0.35
        drivers.append("High credit risk conflicts with product-offer action.")

    if action_type == "product_offer" and customer_type not in {"commercial", "sme", "corporate"}:
        score -= 0.18
        drivers.append("Product offer is designed for business customers.")

    if risk.get("vulnerability_flag"):
        score -= 0.18
        drivers.append("Vulnerability flag requires extra care and possible human review.")

    if objective == "customer_outcome":
        score += 0.08
        drivers.append("Action objective is aligned to customer outcome support.")

    complaints = 0
    if isinstance(customer, Customer):
        engagement = customer.engagement_profile or {}
        complaints = engagement.get("complaints_90d", 0)
    else:
        complaints = customer.get("engagement_profile", {}).get("complaints_90d", 0)

    if action_dict.get("objective") == "retention" and complaints > 0:
        score += 0.07
        drivers.append("Recent complaint history supports service recovery action.")

    score = clamp(score)
    return {
        **MODEL_DEFINITIONS["suitability"],
        "score_id": f"AUTO-SUIT-{customer_id}-{action_dict['action_id']}",
        "customer_id": customer_id,
        "action_id": action_dict["action_id"],
        "action_name": action_dict.get("action_name"),
        "score": round(score, 3),
        "score_band": score_band(score),
        "drivers": drivers or ["Suitability rules passed with no major restrictions."],
        "human_review_required": score < 0.68 or bool(risk.get("vulnerability_flag")),
    }


def make_score(customer_id: str, model_key: str, score: float, drivers: list[str], customer_name_str: str = "") -> dict[str, Any]:
    model = MODEL_DEFINITIONS[model_key]
    return {
        **model,
        "score_id": f"AUTO-{model_key.upper()}-{customer_id}",
        "customer_id": customer_id,
        "customer_name": customer_name_str,
        "score": round(score, 3),
        "score_band": score_band(score),
        "drivers": drivers,
    }


def customer_scores(customer: Customer | dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        "churn": churn_score(customer),
        "propensity": propensity_score(customer),
        "financial_health": financial_health_score(customer),
    }


# API Endpoints

@app.get("/api/health")
def health(db: Session = Depends(get_db)) -> dict[str, Any]:
    customer_count = db.query(Customer).count()
    return {
        "status": "ok",
        "service": "predictive-engagement-engine",
        "database": "sqlite",
        "records": {
            "customers": customer_count,
            "bankers": db.query(Banker).count(),
            "recommendations": db.query(Recommendation).count(),
            "actions": db.query(Action).count(),
        },
        "scoring_models": sorted(MODEL_DEFINITIONS.keys()),
    }


@app.get("/api/bootstrap")
def bootstrap(db: Session = Depends(get_db)) -> dict[str, list[dict[str, Any]]]:
    return {
        "customers": [model_to_dict(c) for c in db.query(Customer).all()],
        "bankers": [model_to_dict(b) for b in db.query(Banker).all()],
        "recommendations": [model_to_dict(r) for r in db.query(Recommendation).all()],
        "actions": [model_to_dict(a) for a in db.query(Action).all()],
        "campaigns": [model_to_dict(c) for c in db.query(Campaign).all()],
        "experiments": [model_to_dict(e) for e in db.query(Experiment).all()],
        "model-registry": [model_to_dict(m) for m in db.query(ModelRegistry).all()],
        "model-scores": [model_to_dict(s) for s in db.query(ModelScore).all()],
        "governance-checks": [model_to_dict(g) for g in db.query(GovernanceCheck).all()],
        "interactions": [model_to_dict(i) for i in db.query(Interaction).all()],
        "audit-events": [model_to_dict(a) for a in db.query(AuditEvent).all()],
    }


@app.get("/api/validation/rules")
def validation_rules() -> list[dict[str, str]]:
    return VALIDATION_RULES


@app.get("/api/validation/report")
def validation_report_endpoint(db: Session = Depends(get_db)) -> dict[str, Any]:
    # Simplified validation for database
    issues: list[dict[str, str | None]] = []
    
    customers = db.query(Customer).all()
    bankers = db.query(Banker).all()
    recommendations = db.query(Recommendation).all()
    actions = db.query(Action).all()

    # Basic checks
    if not customers:
        add_issue(issues, "error", "customers", None, "customer_id", "required-fields", "No customers found in database.")
    
    customer_ids = {c.customer_id for c in customers}
    for rec in recommendations:
        if rec.customer_id not in customer_ids:
            add_issue(issues, "error", "recommendations", rec.recommendation_id, "customer_id", "relationship-integrity", f"Customer {rec.customer_id} not found.")

    errors = sum(1 for item in issues if item["severity"] == "error")
    warnings = sum(1 for item in issues if item["severity"] == "warning")
    status = "failed" if errors else "warning" if warnings else "passed"

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "summary": {
            "datasets_checked": 11,
            "records_checked": len(customers) + len(bankers) + len(recommendations) + len(actions),
            "issues_total": len(issues),
            "errors": errors,
            "warnings": warnings,
            "ready_for_scoring": errors == 0,
            "ready_for_database_load": errors == 0,
        },
        "dataset_counts": {
            "customers": len(customers),
            "bankers": len(bankers),
            "recommendations": len(recommendations),
            "actions": len(actions),
        },
        "rules": VALIDATION_RULES,
        "issues": sorted(issues, key=lambda item: (item["severity"] != "error", item["dataset"], item["entity_id"] or "")),
    }


@app.get("/api/scoring/model-scores")
def scoring_model_scores(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    customers = db.query(Customer).all()
    scores: list[dict[str, Any]] = []

    for customer in customers:
        scores.extend(customer_scores(customer).values())

    return scores


@app.get("/api/scoring/suitability")
def scoring_suitability(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    customers = db.query(Customer).all()
    actions = db.query(Action).all()
    scores: list[dict[str, Any]] = []

    for customer in customers:
        for action in actions:
            scores.append(suitability_score(customer, action))

    return scores


@app.get("/api/scoring/recommendations")
def scoring_recommendations(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    customers = {c.customer_id: c for c in db.query(Customer).all()}
    actions = {a.action_id: a for a in db.query(Action).all()}
    recommendations = db.query(Recommendation).all()
    scores: list[dict[str, Any]] = []

    for recommendation in recommendations:
        customer = customers.get(recommendation.customer_id)
        action = actions.get(recommendation.action_id)

        if customer is None or action is None:
            continue

        score_snapshot = customer_scores(customer)
        suitability = suitability_score(customer, action)
        objective = recommendation.objective

        if objective == "growth":
            objective_score = score_snapshot["propensity"]["score"]
            objective_model = "propensity"
        elif objective == "retention":
            objective_score = score_snapshot["churn"]["score"]
            objective_model = "churn"
        else:
            objective_score = score_snapshot["financial_health"]["score"]
            objective_model = "financial_health"

        source_confidence = float(recommendation.confidence or 0.0)
        final_confidence = clamp((objective_score * 0.45) + (suitability["score"] * 0.35) + (source_confidence * 0.2))
        priority_score = round(final_confidence * 100)

        scores.append(
            {
                "recommendation_id": recommendation.recommendation_id,
                "customer_id": customer.customer_id,
                "action_id": action.action_id,
                "objective": objective,
                "objective_model": objective_model,
                "objective_score": round(objective_score, 3),
                "suitability_score": suitability["score"],
                "final_confidence": round(final_confidence, 3),
                "priority_score": priority_score,
                "score_band": score_band(final_confidence),
                "human_review_required": suitability["human_review_required"],
                "drivers": score_snapshot[objective_model]["drivers"][:3] + suitability["drivers"][:2],
                "score_snapshot": score_snapshot,
            }
        )

    return sorted(scores, key=lambda item: item["priority_score"], reverse=True)


@app.get("/api/scoring/customer/{customer_id}")
def scoring_customer(customer_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    customer = db.query(Customer).filter(Customer.customer_id == customer_id).first()
    
    if customer is None:
        raise HTTPException(status_code=404, detail=f"Customer not found: {customer_id}")

    actions = db.query(Action).all()
    
    return {
        "customer": model_to_dict(customer),
        "model_scores": customer_scores(customer),
        "suitability_scores": [suitability_score(customer, action) for action in actions],
        "recommendation_scores": [
            score for score in scoring_recommendations(db) if score["customer_id"] == customer_id
        ],
    }


@app.get("/api/scoring/portfolio")
def scoring_portfolio(db: Session = Depends(get_db)) -> dict[str, Any]:
    return {
        "model_scores": scoring_model_scores(db),
        "suitability_scores": scoring_suitability(db),
        "recommendation_scores": scoring_recommendations(db),
    }


@app.get("/api/customers")
def get_customers(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    customers = db.query(Customer).all()
    return [model_to_dict(c) for c in customers]


@app.get("/api/bankers")
def get_bankers(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    bankers = db.query(Banker).all()
    return [model_to_dict(b) for b in bankers]


@app.get("/api/recommendations")
def get_recommendations(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    recommendations = db.query(Recommendation).all()
    return [model_to_dict(r) for r in recommendations]


@app.get("/api/actions")
def get_actions(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    actions = db.query(Action).all()
    return [model_to_dict(a) for a in actions]


@app.get("/api/campaigns")
def get_campaigns(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    campaigns = db.query(Campaign).all()
    return [model_to_dict(c) for c in campaigns]


@app.get("/api/experiments")
def get_experiments(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    experiments = db.query(Experiment).all()
    return [model_to_dict(e) for e in experiments]


@app.get("/api/model-registry")
def get_model_registry(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    models = db.query(ModelRegistry).all()
    return [model_to_dict(m) for m in models]


@app.get("/api/governance-checks")
def get_governance_checks(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    checks = db.query(GovernanceCheck).all()
    return [model_to_dict(c) for c in checks]


@app.get("/api/interactions")
def get_interactions(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    interactions = db.query(Interaction).all()
    return [model_to_dict(i) for i in interactions]


@app.get("/api/audit-events")
def get_audit_events(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    events = db.query(AuditEvent).all()
    return [model_to_dict(e) for e in events]


@app.get("/")
def index() -> FileResponse:
    return FileResponse(ROOT / "index.html")


@app.get("/index.html")
def index_html() -> FileResponse:
    return FileResponse(ROOT / "index.html")


@app.get("/app.js")
def frontend_javascript() -> FileResponse:
    return FileResponse(ROOT / "app.js")


@app.get("/styles.css")
def frontend_styles() -> FileResponse:
    return FileResponse(ROOT / "styles.css")


def main() -> None:
    # Initialize database
    print("Initializing SQLite database...")
    init_db()
    print("✓ Database initialized")

    requested_port = int(os.environ.get("PORT", DEFAULT_PORT))
    port = find_port(requested_port)

    print("\nPredictive Engagement Engine API is running.")
    print(f"Project folder: {ROOT}")
    print(f"Database: pee.db (SQLite)")
    print(f"Frontend: http://localhost:{port}")
    print(f"API docs: http://localhost:{port}/docs")
    print("Press Ctrl+C to stop.")

    uvicorn.run(app, host="127.0.0.1", port=port, log_level="info")


if __name__ == "__main__":
    main()
