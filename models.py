from sqlalchemy import Column, String, Float, Integer, Boolean, JSON, DateTime, ForeignKey, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()


class Customer(Base):
    __tablename__ = "customers"
    
    customer_id = Column(String, primary_key=True)
    customer_type = Column(String)
    name = Column(String)
    segment = Column(String)
    industry = Column(String)
    relationship_tier = Column(String)
    assigned_banker_id = Column(String, ForeignKey("bankers.banker_id"))
    financial_profile = Column(JSON)
    engagement_profile = Column(JSON)
    risk_profile = Column(JSON)
    consent_profile = Column(JSON)


class Banker(Base):
    __tablename__ = "bankers"
    
    banker_id = Column(String, primary_key=True)
    name = Column(String)
    role = Column(String)
    portfolio = Column(String)
    region = Column(String)
    capacity = Column(JSON)
    permissions = Column(JSON)


class Recommendation(Base):
    __tablename__ = "recommendations"
    
    recommendation_id = Column(String, primary_key=True)
    customer_id = Column(String, ForeignKey("customers.customer_id"))
    action_id = Column(String)
    assigned_banker_id = Column(String, ForeignKey("bankers.banker_id"))
    objective = Column(String)
    confidence = Column(Float)
    priority_score = Column(Integer)
    expected_value = Column(JSON)
    customer_outcome = Column(String)
    commercial_outcome = Column(String)
    explanation = Column(String)
    talk_track = Column(String)
    guardrails = Column(JSON)
    status = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)


class Action(Base):
    __tablename__ = "actions"
    
    action_id = Column(String, primary_key=True)
    action_name = Column(String)
    action_type = Column(String)
    description = Column(String)
    category = Column(String)
    required_permissions = Column(JSON)


class Campaign(Base):
    __tablename__ = "campaigns"
    
    campaign_id = Column(String, primary_key=True)
    campaign_name = Column(String)
    objective = Column(String)
    status = Column(String)
    start_date = Column(String)
    end_date = Column(String)
    target_segment = Column(String)
    budget_usd = Column(Float)
    expected_uplift = Column(Float)
    details = Column(JSON)


class Experiment(Base):
    __tablename__ = "experiments"
    
    experiment_id = Column(String, primary_key=True)
    experiment_name = Column(String)
    campaign_id = Column(String)
    objective = Column(String)
    status = Column(String)
    start_date = Column(String)
    end_date = Column(String)
    variants = Column(JSON)
    metrics = Column(JSON)
    winner = Column(String)
    details = Column(JSON)


class ModelRegistry(Base):
    __tablename__ = "model_registry"
    
    model_id = Column(String, primary_key=True)
    model_name = Column(String)
    model_type = Column(String)
    version = Column(String)
    description = Column(String)
    details = Column(JSON)


class ModelScore(Base):
    __tablename__ = "model_scores"
    
    score_id = Column(String, primary_key=True)
    customer_id = Column(String, ForeignKey("customers.customer_id"))
    model_id = Column(String, ForeignKey("model_registry.model_id"))
    score = Column(Float)
    score_band = Column(String)
    drivers = Column(JSON)
    valid_from = Column(String)
    expires_at = Column(String)


class GovernanceCheck(Base):
    __tablename__ = "governance_checks"
    
    governance_check_id = Column(String, primary_key=True)
    entity_id = Column(String)
    entity_type = Column(String)
    check_type = Column(String)
    result = Column(String)
    score = Column(Float)
    reviewer = Column(String)
    review_status = Column(String)
    details = Column(JSON)
    checked_at = Column(DateTime, default=datetime.utcnow)


class Interaction(Base):
    __tablename__ = "interactions"
    
    interaction_id = Column(String, primary_key=True)
    customer_id = Column(String, ForeignKey("customers.customer_id"))
    banker_id = Column(String, ForeignKey("bankers.banker_id"))
    recommendation_id = Column(String)
    channel = Column(String)
    outcome = Column(String)
    notes = Column(String)
    occurred_at = Column(DateTime)
    details = Column(JSON)


class AuditEvent(Base):
    __tablename__ = "audit_events"
    
    audit_event_id = Column(String, primary_key=True)
    actor_id = Column(String)
    actor_type = Column(String)
    event_type = Column(String)
    entity_id = Column(String)
    entity_type = Column(String)
    timestamp = Column(DateTime, default=datetime.utcnow)
    before = Column(JSON)
    after = Column(JSON)
    details = Column(JSON)
