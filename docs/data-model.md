# Predictive Engagement Engine Data Model

This project needs a data structure that supports customer analytics, predictive modelling, next best action recommendations, experimentation, banker workflow, and responsible AI governance.

The model below is designed so the current static prototype can later become a real application with a Python API, database, model scoring service, and audit trail.

## Core Entities

### 1. Customer

Represents a person, household, SME, commercial client, or corporate relationship.

Key fields:

- `customer_id`: Stable unique customer identifier.
- `customer_type`: Individual, household, SME, commercial, or corporate.
- `name`: Customer display name.
- `segment`: Business or retail segment.
- `industry`: Industry or economic sector where applicable.
- `relationship_tier`: Portfolio priority tier.
- `assigned_banker_id`: Banker currently responsible for the relationship.
- `financial_profile`: Balances, revenue, deposits, loans, product count, and wallet share.
- `engagement_profile`: Recent contacts, preferred channel, sentiment, complaints, and digital activity.
- `risk_profile`: Churn risk, credit risk, vulnerability flags, conduct flags, and suitability notes.
- `consent_profile`: Marketing permissions, data usage permissions, and restricted channels.

### 2. Banker

Represents a relationship manager, branch banker, contact centre agent, or campaign owner.

Key fields:

- `banker_id`: Stable unique banker identifier.
- `name`: Banker display name.
- `role`: Relationship manager, branch banker, campaign manager, analyst, or reviewer.
- `portfolio`: Segment or book of business covered.
- `region`: Operating region.
- `capacity`: Daily or weekly conversation capacity.
- `permissions`: Actions the banker can approve or execute.

### 3. Model Registry

Represents predictive models that generate scores used by the recommendation engine.

Key fields:

- `model_id`: Stable unique model identifier.
- `model_name`: Human-readable model name.
- `model_type`: Propensity, churn, credit, suitability, uplift, sentiment, or financial health.
- `version`: Model version used for scoring.
- `owner`: Team or function accountable for the model.
- `status`: Draft, monitoring, approved, retired, or paused.
- `training_window`: Time period used for training.
- `target_definition`: What the model predicts.
- `approved_use_cases`: Where the model is allowed to be used.
- `monitoring_metrics`: Drift, accuracy, calibration, stability, and fairness indicators.

### 4. Model Score

Represents a model output for a specific customer at a specific time.

Key fields:

- `score_id`: Stable unique score identifier.
- `customer_id`: Customer being scored.
- `model_id`: Model that produced the score.
- `score`: Numeric score from 0 to 1.
- `score_band`: Low, medium, high, or critical.
- `drivers`: Top reasons behind the score.
- `valid_from`: Date when the score became active.
- `expires_at`: Date when the score should be refreshed.

### 5. Action Catalogue

Represents the products, offers, service interventions, and conversation actions that can be recommended.

Key fields:

- `action_id`: Stable unique action identifier.
- `action_name`: Display name.
- `action_type`: Product offer, service recovery, financial health support, retention action, or advice.
- `objective`: Growth, retention, customer outcome, risk reduction, or service quality.
- `eligible_channels`: Channels where the action can be delivered.
- `required_permissions`: Banker permissions needed.
- `suitability_rules`: Rules that must be satisfied before recommendation.
- `expected_customer_benefit`: Intended customer value.
- `expected_commercial_benefit`: Intended business value.

### 6. NBA Recommendation

Represents a next best action generated for a customer.

Key fields:

- `recommendation_id`: Stable unique recommendation identifier.
- `customer_id`: Target customer.
- `action_id`: Recommended action.
- `assigned_banker_id`: Banker asked to handle it.
- `objective`: Growth, retention, or outcomes.
- `confidence`: Recommendation confidence from 0 to 1.
- `priority_score`: Operational ranking score.
- `expected_value`: Revenue, balance, retention, or loss-avoidance estimate.
- `customer_outcome`: Expected customer benefit.
- `commercial_outcome`: Expected commercial benefit.
- `explanation`: Plain-language reason for the recommendation.
- `talk_track`: Suggested banker conversation opener.
- `guardrails`: Suitability, compliance, fairness, or vulnerability checks.
- `status`: New, assigned, accepted, deferred, completed, expired, or rejected.

### 7. Campaign

Represents a coordinated engagement program.

Key fields:

- `campaign_id`: Stable unique campaign identifier.
- `campaign_name`: Display name.
- `objective`: Growth, retention, outcome improvement, service recovery, or adoption.
- `audience_definition`: Rules used to select customers.
- `channels`: Branch, phone, email, SMS, digital, relationship visit, or contact centre.
- `start_date`: Campaign start date.
- `end_date`: Campaign end date.
- `owner`: Business owner.
- `status`: Draft, live, paused, completed, or archived.
- `success_metrics`: Metrics used to evaluate performance.

### 8. Experiment

Represents controlled testing inside campaigns.

Key fields:

- `experiment_id`: Stable unique experiment identifier.
- `campaign_id`: Campaign containing the experiment.
- `hypothesis`: What the test is trying to prove.
- `variants`: Control and treatment groups.
- `allocation`: Traffic split or audience allocation.
- `primary_metric`: Main metric for winner selection.
- `guardrail_metrics`: Metrics that must not worsen.
- `status`: Planned, live, analysing, winner_selected, or stopped.
- `results`: Lift, confidence interval, sample size, and decision.

### 9. Interaction

Represents customer contact history and outcome capture.

Key fields:

- `interaction_id`: Stable unique interaction identifier.
- `customer_id`: Customer contacted.
- `banker_id`: Banker or channel owner.
- `recommendation_id`: Recommendation that triggered the contact, if any.
- `channel`: Branch, phone, email, SMS, digital, or relationship visit.
- `interaction_date`: Contact date and time.
- `sentiment`: Positive, neutral, negative, anxious, frustrated, or unknown.
- `outcome`: Accepted, declined, follow_up, unreachable, complaint, resolved, or no_action.
- `notes`: Banker notes or structured summary.

### 10. Responsible AI Governance Check

Represents governance controls applied to models, recommendations, experiments, and campaigns.

Key fields:

- `governance_check_id`: Stable unique check identifier.
- `entity_type`: Model, recommendation, campaign, experiment, or action.
- `entity_id`: ID of the checked entity.
- `check_type`: Fairness, explainability, suitability, privacy, drift, human_review, or audit.
- `result`: Passed, warning, failed, or review_required.
- `score`: Numeric result from 0 to 1.
- `details`: Plain-language explanation of the check.
- `reviewer`: Human reviewer where applicable.
- `review_status`: Not_required, pending, approved, rejected, or escalated.

### 11. Audit Event

Represents a durable log of important decisions and user actions.

Key fields:

- `audit_event_id`: Stable unique audit event identifier.
- `timestamp`: Event date and time.
- `actor_type`: System, banker, analyst, reviewer, or admin.
- `actor_id`: User or system process responsible.
- `event_type`: Recommendation_created, recommendation_viewed, recommendation_completed, model_score_generated, governance_checked, campaign_changed, or experiment_decided.
- `entity_type`: Affected entity type.
- `entity_id`: Affected entity ID.
- `before`: Previous state when applicable.
- `after`: New state when applicable.
- `reason`: Explanation for the event.

## Relationship Map

- One `banker` can own many `customers`.
- One `customer` can have many `model_scores`.
- One `model` can produce many `model_scores`.
- One `action` can be reused by many `nba_recommendations`.
- One `customer` can receive many `nba_recommendations`, but only a few should be active at once.
- One `campaign` can contain many `experiments`.
- One `experiment` can affect many `nba_recommendations`.
- One `recommendation` can lead to many `interactions`.
- Governance checks can apply to models, recommendations, actions, campaigns, or experiments.
- Audit events should be created for every important system or user decision.

## Recommended Database Tables

When this moves to a backend, these should become the first tables:

- `customers`
- `bankers`
- `model_registry`
- `model_scores`
- `action_catalogue`
- `nba_recommendations`
- `campaigns`
- `experiments`
- `interactions`
- `governance_checks`
- `audit_events`

## Status Values

Recommendation status:

- `new`
- `assigned`
- `accepted`
- `deferred`
- `completed`
- `expired`
- `rejected`

Campaign status:

- `draft`
- `live`
- `paused`
- `completed`
- `archived`

Experiment status:

- `planned`
- `live`
- `analysing`
- `winner_selected`
- `stopped`

Governance result:

- `passed`
- `warning`
- `failed`
- `review_required`

Review status:

- `not_required`
- `pending`
- `approved`
- `rejected`
- `escalated`

## Current Implementation Status

The app reads data from FastAPI endpoints exposed by `app.py`.

Current API endpoints:

- `/api/health`
- `/api/bootstrap`
- `/api/actions`
- `/api/audit-events`
- `/api/bankers`
- `/api/campaigns`
- `/api/customers`
- `/api/experiments`
- `/api/governance-checks`
- `/api/interactions`
- `/api/model-registry`
- `/api/model-scores`
- `/api/recommendations`
- `/api/scoring/model-scores`
- `/api/scoring/suitability`
- `/api/scoring/recommendations`
- `/api/scoring/customer/{customer_id}`
- `/api/scoring/portfolio`
- `/api/validation/rules`
- `/api/validation/report`

The backend currently reads from the JSON files in `data/`, validates them, and calculates rule-based churn, propensity, financial health, suitability, and recommendation scores.

The next development step is to show validation readiness in the frontend, then evolve these JSON records into database tables.
