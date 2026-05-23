# Validation Rules

The backend includes a validation layer that checks whether the JSON data is ready for scoring, API use, and eventual database loading.

## API Endpoints

- `/api/validation/rules`
- `/api/validation/report`

The main endpoint is:

```text
http://localhost:8000/api/validation/report
```

It returns:

- Overall validation status
- Dataset record counts
- Errors
- Warnings
- Scoring readiness
- Database-load readiness
- Detailed issue list
- Rule definitions

## Rule Groups

### Required Fields

Checks that each core record includes the required fields from the data model.

Examples:

- Customers must have `customer_id`, `name`, `financial_profile`, `risk_profile`, and `consent_profile`.
- Recommendations must have `customer_id`, `action_id`, `confidence`, `guardrails`, and `status`.
- Governance checks must have `entity_type`, `entity_id`, `result`, `score`, and `review_status`.

### Unique Identifiers

Checks that each primary identifier is unique inside its dataset.

Examples:

- `customer_id`
- `banker_id`
- `action_id`
- `recommendation_id`
- `campaign_id`
- `experiment_id`

### Relationship Integrity

Checks that foreign keys point to existing records.

Examples:

- A recommendation's `customer_id` must exist in `customers`.
- A recommendation's `action_id` must exist in `actions`.
- An experiment's `campaign_id` must exist in `campaigns`.
- A governance check must point to an existing model, recommendation, campaign, experiment, action, governance check, or customer.

### Allowed Values

Checks that controlled fields use approved vocabulary.

Examples:

- Customer risk bands: `low`, `medium`, `high`, `critical`
- Recommendation status: `new`, `assigned`, `accepted`, `deferred`, `completed`, `expired`, `rejected`
- Governance result: `passed`, `warning`, `failed`, `review_required`

### Numeric Ranges

Checks that scores and percentages are within expected bounds.

Examples:

- Recommendation confidence must be between `0` and `1`.
- Governance score must be between `0` and `1`.
- Experiment allocation values must be between `0` and `1`.
- Wallet share must be between `0` and `1`.

### Date Order

Checks that dates are parseable and logically ordered.

Examples:

- Campaign `end_date` must be after `start_date`.
- Model score `expires_at` must be after `valid_from`.
- Interaction, governance, recommendation, and audit timestamps must be parseable.

### Banker Permissions

Checks whether the assigned banker has the permissions required by the recommended action.

This is a warning because the recommendation can still exist, but it may need reassignment or approval.

### Consent And Suitability

Checks whether recommendations respect consent, channel restrictions, vulnerability flags, and suitability guardrails.

Examples:

- Customers who do not allow data use should not receive automated recommendations.
- Vulnerable customers should require human review.
- Restricted channels should not be used.

### Experiment Design

Checks whether experiments are structured well enough for decisioning.

Examples:

- At least two variants
- Variant allocations sum to `1.0`
- Guardrail metrics are defined

## Status Meaning

`passed`: No errors or warnings.

`warning`: No blocking errors, but some records should be reviewed.

`failed`: At least one blocking error exists.

The app is considered ready for scoring when:

```text
ready_for_scoring = true
```

The data is considered ready for database loading when:

```text
ready_for_database_load = true
```
