# Scoring Models

The current backend includes transparent rule-based scoring models. These are not trained machine-learning models yet. They are the first production-shaped scoring layer: each score is calculated from customer data, returns a score from `0` to `1`, assigns a score band, and explains the key drivers.

These models live in `app.py` and are exposed through FastAPI endpoints.

## Models

### Churn Risk

Purpose: estimate the risk that a customer may reduce balances, products, or relationship activity.

Primary signals:

- Existing churn risk band
- Complaints in the last 90 days
- Customer sentiment
- Wallet-share leakage
- Product holding depth

Endpoint use:

- Retention prioritisation
- Service recovery
- Banker conversation urgency

### Product Propensity

Purpose: estimate how likely a customer is to be suitable for and responsive to a growth-oriented offer.

Primary signals:

- Customer type
- Wallet-share headroom
- Annual revenue
- Product count
- Digital activity
- Credit risk
- Data-use consent

Endpoint use:

- Growth recommendations
- Campaign audience selection
- Next best action confidence

### Financial Health Need

Purpose: estimate whether a customer may need affordability, repayment, or financial resilience support.

Primary signals:

- Loan-to-deposit pressure
- Credit risk band
- Sentiment
- Vulnerability flag
- Deposit buffer

Endpoint use:

- Customer outcome prioritisation
- Human review routing
- Responsible banking support

### Suitability

Purpose: check whether an action is appropriate for a customer before it is recommended.

Primary signals:

- Data-use consent
- Conduct restrictions
- Credit risk
- Customer type
- Vulnerability flags
- Action objective
- Service recovery context

Endpoint use:

- Human review decisions
- Action guardrails
- Recommendation confidence adjustment

## API Endpoints

- `/api/scoring/model-scores`
- `/api/scoring/suitability`
- `/api/scoring/recommendations`
- `/api/scoring/customer/{customer_id}`
- `/api/scoring/portfolio`

## Recommendation Scoring

The backend combines:

- Objective score, such as churn, propensity, or financial health
- Suitability score
- Existing source recommendation confidence

It returns:

- `final_confidence`
- `priority_score`
- `score_band`
- `human_review_required`
- `drivers`

The frontend now uses these calculated scores to display recommendation confidence and model explanations.

## Future Upgrade Path

Later, these rule-based functions can be replaced with trained models. The API shape should remain stable so the frontend does not need a major rewrite.

Recommended upgrade path:

- Add validated feature builders
- Store scored outputs in a database
- Add model monitoring metrics
- Train first churn and propensity models
- Compare model output against the rule-based baseline
- Promote trained models only after governance approval
