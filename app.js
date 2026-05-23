const DATA_FILES = {
  actions: "/api/actions",
  auditEvents: "/api/audit-events",
  bankers: "/api/bankers",
  campaigns: "/api/campaigns",
  customers: "/api/customers",
  experiments: "/api/experiments",
  governanceChecks: "/api/governance-checks",
  modelRegistry: "/api/model-registry",
  modelScores: "/api/scoring/model-scores",
  nbaRecommendations: "/api/recommendations",
  recommendationScores: "/api/scoring/recommendations",
  suitabilityScores: "/api/scoring/suitability",
  interactions: "/api/interactions",
};

const OBJECTIVE_LABELS = {
  growth: "Growth mode",
  retention: "Retention mode",
  outcomes: "Outcomes mode",
};

const OBJECTIVE_ALIASES = {
  customer_outcome: "outcomes",
  outcome: "outcomes",
  outcomes: "outcomes",
  growth: "growth",
  retention: "retention",
};

const OBJECTIVE_COLORS = {
  growth: ["#148f77", "#4263eb", "#d97706", "#16834a"],
  retention: ["#d64562", "#d97706", "#4263eb", "#148f77"],
  outcomes: ["#16834a", "#d64562", "#148f77", "#4263eb"],
};

const state = {
  objective: "growth",
  channel: "all",
  confidence: 72,
  conservative: false,
  selectedId: "",
};

const dataStore = {
  raw: {},
  recommendations: [],
  experiments: [],
  governance: [],
  loaded: false,
};

const elements = {
  confidenceValue: document.querySelector("#confidenceValue"),
  confidenceRange: document.querySelector("#confidenceRange"),
  channelFilter: document.querySelector("#channelFilter"),
  riskPosture: document.querySelector("#riskPosture"),
  objectiveButtons: document.querySelectorAll("[data-objective]"),
  signalMode: document.querySelector("#signalMode"),
  signalBars: document.querySelector("#signalBars"),
  clientList: document.querySelector("#clientList"),
  recommendationList: document.querySelector("#recommendationList"),
  conversationCount: document.querySelector("#conversationCount"),
  policyBadge: document.querySelector("#policyBadge"),
  selectedClientName: document.querySelector("#selectedClientName"),
  selectedClientRisk: document.querySelector("#selectedClientRisk"),
  talkTrack: document.querySelector("#talkTrack"),
  modelReason: document.querySelector("#modelReason"),
  customerOutcome: document.querySelector("#customerOutcome"),
  commercialOutcome: document.querySelector("#commercialOutcome"),
  experimentTable: document.querySelector("#experimentTable"),
  winnerBadge: document.querySelector("#winnerBadge"),
  governanceList: document.querySelector("#governanceList"),
  raiBadge: document.querySelector("#raiBadge"),
  kpiClients: document.querySelector("#kpiClients"),
  kpiClientsDelta: document.querySelector("#kpiClientsDelta"),
  kpiUplift: document.querySelector("#kpiUplift"),
  kpiUpliftDelta: document.querySelector("#kpiUpliftDelta"),
  kpiProtection: document.querySelector("#kpiProtection"),
  kpiProtectionDelta: document.querySelector("#kpiProtectionDelta"),
  kpiVelocity: document.querySelector("#kpiVelocity"),
  kpiVelocityDelta: document.querySelector("#kpiVelocityDelta"),
};

function normalizeObjective(value) {
  return OBJECTIVE_ALIASES[value] || value || "growth";
}

function toTitleCase(value) {
  return String(value || "")
    .replace(/_/g, " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function formatCurrency(value) {
  if (!Number.isFinite(value)) {
    return "$0";
  }

  if (value >= 1000000) {
    return `$${(value / 1000000).toFixed(value >= 10000000 ? 0 : 1)}M`;
  }

  if (value >= 1000) {
    return `$${Math.round(value / 1000)}K`;
  }

  return `$${Math.round(value)}`;
}

function formatPercent(value) {
  return `${Math.round(value * 100)}%`;
}

function percentValue(value) {
  return Math.round((Number(value) || 0) * 100);
}

function average(values) {
  const cleanValues = values.filter((value) => Number.isFinite(value));

  if (cleanValues.length === 0) {
    return 0;
  }

  return cleanValues.reduce((sum, value) => sum + value, 0) / cleanValues.length;
}

function uniqueCount(values) {
  return new Set(values.filter(Boolean)).size;
}

function checkResultWeight(result) {
  if (result === "passed") {
    return 1;
  }

  if (result === "warning" || result === "review_required") {
    return 0.72;
  }

  return 0.35;
}

function scoreForObjective(scores, objective) {
  const modelType =
    objective === "growth"
      ? "propensity"
      : objective === "retention"
        ? "churn"
        : "financial_health";

  return scores.find((score) => score.model_type === modelType) || scores[0] || {};
}

async function loadJson(path) {
  const response = await fetch(path);

  if (!response.ok) {
    throw new Error(`Could not load ${path}: ${response.status}`);
  }

  return response.json();
}

async function loadData() {
  const entries = await Promise.all(
    Object.entries(DATA_FILES).map(async ([key, path]) => [key, await loadJson(path)]),
  );

  dataStore.raw = Object.fromEntries(entries);
  buildDerivedData();
  dataStore.loaded = true;
}

function buildDerivedData() {
  const customersById = Object.fromEntries(
    dataStore.raw.customers.map((customer) => [customer.customer_id, customer]),
  );
  const bankersById = Object.fromEntries(
    dataStore.raw.bankers.map((banker) => [banker.banker_id, banker]),
  );
  const actionsById = Object.fromEntries(
    dataStore.raw.actions.map((action) => [action.action_id, action]),
  );
  const modelsById = Object.fromEntries(
    dataStore.raw.modelRegistry.map((model) => [model.model_id, model]),
  );
  const campaignsById = Object.fromEntries(
    dataStore.raw.campaigns.map((campaign) => [campaign.campaign_id, campaign]),
  );
  const scoresByCustomerId = dataStore.raw.modelScores.reduce((groups, score) => {
    groups[score.customer_id] ||= [];
    groups[score.customer_id].push(score);
    return groups;
  }, {});
  const governanceByEntityId = dataStore.raw.governanceChecks.reduce((groups, check) => {
    groups[check.entity_id] ||= [];
    groups[check.entity_id].push(check);
    return groups;
  }, {});
  const recommendationScoresById = Object.fromEntries(
    dataStore.raw.recommendationScores.map((score) => [score.recommendation_id, score]),
  );

  dataStore.recommendations = dataStore.raw.nbaRecommendations.map((recommendation) => {
    const customer = customersById[recommendation.customer_id] || {};
    const banker = bankersById[recommendation.assigned_banker_id] || {};
    const action = actionsById[recommendation.action_id] || {};
    const modelScores = scoresByCustomerId[recommendation.customer_id] || [];
    const recommendationScore = recommendationScoresById[recommendation.recommendation_id] || {};
    const objective = normalizeObjective(recommendation.objective);
    const primaryScore = scoreForObjective(modelScores, objective);
    const primaryModel = modelsById[primaryScore.model_id] || {};
    const governanceChecks = governanceByEntityId[recommendation.recommendation_id] || [];
    const expectedAmount = recommendation.expected_value?.amount_usd || 0;
    const confidence = recommendationScore.final_confidence ?? recommendation.confidence;
    const humanReviewRequired =
      recommendationScore.human_review_required || recommendation.guardrails?.human_review_required;

    return {
      id: recommendation.recommendation_id,
      objective,
      customerId: recommendation.customer_id,
      actionId: recommendation.action_id,
      client: customer.name || recommendation.customer_id,
      banker: banker.name || "Unassigned",
      need: action.objective ? toTitleCase(action.objective) : "Client need",
      nba: action.action_name || recommendation.action_id,
      reason: recommendation.explanation,
      uplift: formatCurrency(expectedAmount),
      expectedAmount,
      confidence: percentValue(confidence),
      risk: toTitleCase(customer.risk_profile?.churn_risk_band || "low"),
      creditRisk: toTitleCase(customer.risk_profile?.credit_risk_band || "low"),
      channel: recommendation.preferred_channel || action.eligible_channels?.[0] || customer.engagement_profile?.preferred_channel || "relationship_visit",
      channelLabel: toTitleCase(
        recommendation.preferred_channel ||
          action.eligible_channels?.[0] ||
          customer.engagement_profile?.preferred_channel ||
        "relationship_visit",
      ),
      guardrail: humanReviewRequired
        ? "Human review"
        : toTitleCase(recommendation.guardrails?.suitability || "cleared"),
      sentiment: toTitleCase(customer.engagement_profile?.sentiment || "unknown"),
      model: primaryScore.model_name
        ? `${primaryScore.model_name} ${primaryScore.version}`
        : primaryModel.model_name
          ? `${primaryModel.model_name} ${primaryModel.version}`
        : "Model score",
      scoreDrivers: recommendationScore.drivers || primaryScore.drivers || [],
      priorityScore: recommendationScore.priority_score || recommendation.priority_score,
      suitabilityScore: recommendationScore.suitability_score,
      talk: recommendation.talk_track,
      commercial: `${formatCurrency(expectedAmount)} ${toTitleCase(
        recommendation.expected_value?.value_type || "expected value",
      )}`,
      outcome: recommendation.customer_outcome,
      status: recommendation.status,
      createdAt: recommendation.created_at,
      customer,
      bankerRecord: banker,
      action,
      modelScores,
      governanceChecks,
      recommendationScore,
    };
  });

  dataStore.experiments = dataStore.raw.experiments.map((experiment) => {
    const campaign = campaignsById[experiment.campaign_id] || {};
    const status = experiment.status === "winner_selected" ? "Winner" : toTitleCase(experiment.status);

    return {
      id: experiment.experiment_id,
      campaignId: experiment.campaign_id,
      objective: normalizeObjective(campaign.objective),
      name: experiment.variants?.find((variant) => variant.variant_id === "treatment")?.name ||
        campaign.campaign_name ||
        experiment.experiment_id,
      campaignName: campaign.campaign_name || "Unassigned campaign",
      audience: formatAudience(campaign.audience_definition),
      lift: formatPercent(experiment.results?.observed_lift || 0),
      status,
      primaryMetric: experiment.primary_metric,
      sampleSize: experiment.results?.sample_size || 0,
      decision: experiment.results?.decision || "pending",
    };
  });

  dataStore.governance = dataStore.raw.governanceChecks.map((check) => ({
    id: check.governance_check_id,
    entityId: check.entity_id,
    entityType: check.entity_type,
    title: toTitleCase(check.check_type),
    detail: check.details,
    result: check.result,
    score: percentValue(check.score),
    reviewStatus: check.review_status,
    color: governanceColor(check.result),
  }));

  if (!state.selectedId && dataStore.recommendations.length > 0) {
    state.selectedId = dataStore.recommendations[0].id;
  }
}

function formatAudience(audienceDefinition = {}) {
  if (Array.isArray(audienceDefinition.segment)) {
    return audienceDefinition.segment.join(", ");
  }

  if (audienceDefinition.minimum_churn_score) {
    return `Churn score above ${formatPercent(audienceDefinition.minimum_churn_score)}`;
  }

  if (audienceDefinition.minimum_propensity_score) {
    return `Propensity above ${formatPercent(audienceDefinition.minimum_propensity_score)}`;
  }

  return "Defined audience";
}

function governanceColor(result) {
  if (result === "passed") {
    return "#148f77";
  }

  if (result === "warning" || result === "review_required") {
    return "#d97706";
  }

  return "#d64562";
}

function recommendationsForObjective(objective = state.objective) {
  return dataStore.recommendations.filter((item) => item.objective === objective);
}

function recommendationPool() {
  const objectiveRecommendations = recommendationsForObjective();
  const pool = objectiveRecommendations.filter((item) => {
    const matchesChannel = state.channel === "all" || item.channel === state.channel;
    const matchesConfidence = item.confidence >= state.confidence;
    const matchesPolicy = !state.conservative || item.risk !== "High";
    return matchesChannel && matchesConfidence && matchesPolicy;
  });

  if (pool.length > 0) {
    return pool;
  }

  return objectiveRecommendations.filter((item) => !state.conservative || item.risk !== "High");
}

function setText(id, value) {
  elements[id].textContent = value;
}

function objectiveSummary() {
  const recommendations = recommendationsForObjective();
  const activePool = recommendationPool();
  const expectedValue = recommendations.reduce((sum, item) => sum + item.expectedAmount, 0);
  const relatedExperiments = experimentsForObjective();
  const relatedGovernance = governanceForObjective();
  const governanceAverage = average(
    relatedGovernance.length > 0
      ? relatedGovernance.map((check) => check.score)
      : dataStore.governance.map((check) => check.score),
  );
  const confidenceAverage = average(recommendations.map((item) => item.confidence));

  return {
    recommendations,
    activePool,
    expectedValue,
    relatedExperiments,
    relatedGovernance,
    governanceAverage,
    confidenceAverage,
  };
}

function renderKpis() {
  const summary = objectiveSummary();
  const clientCount = uniqueCount(summary.recommendations.map((item) => item.customerId));
  const activeCount = summary.activePool.length;
  const completedInteractions = dataStore.raw.interactions.filter((interaction) =>
    summary.recommendations.some((item) => item.id === interaction.recommendation_id),
  ).length;

  setText("kpiClients", clientCount.toLocaleString());
  setText("kpiClientsDelta", `${activeCount} recommendations ready`);
  setText("kpiUplift", formatCurrency(summary.expectedValue));
  setText("kpiUpliftDelta", state.conservative ? "Governance-adjusted value" : "Expected portfolio value");
  setText("kpiProtection", `${Math.round(summary.governanceAverage || 0)}%`);
  setText("kpiProtectionDelta", `${summary.relatedGovernance.length || dataStore.governance.length} governance checks`);
  setText("kpiVelocity", summary.relatedExperiments.length.toString());
  setText("kpiVelocityDelta", `${completedInteractions} captured interactions`);
}

function signalRowsForObjective() {
  const summary = objectiveSummary();
  const recommendations = summary.recommendations;
  const customers = recommendations.map((item) => item.customer);
  const colors = OBJECTIVE_COLORS[state.objective];
  const averageWalletShare = average(
    customers.map((customer) => customer.financial_profile?.estimated_wallet_share),
  );
  const complaints = customers.reduce(
    (sum, customer) => sum + (customer.engagement_profile?.complaints_90d || 0),
    0,
  );
  const vulnerabilityRate =
    customers.length > 0
      ? customers.filter((customer) => customer.risk_profile?.vulnerability_flag).length / customers.length
      : 0;
  const humanReviewRate =
    recommendations.length > 0
      ? recommendations.filter((item) => item.guardrail === "Human review").length / recommendations.length
      : 0;

  if (state.objective === "retention") {
    return [
      ["Churn confidence", summary.confidenceAverage, colors[0]],
      ["Service friction", Math.min(100, complaints * 35), colors[1]],
      ["Relationship coverage", Math.min(100, recommendations.length * 34), colors[2]],
      ["Governance readiness", summary.governanceAverage, colors[3]],
    ];
  }

  if (state.objective === "outcomes") {
    return [
      ["Support need", summary.confidenceAverage, colors[0]],
      ["Vulnerability review", vulnerabilityRate * 100, colors[1]],
      ["Suitability protection", summary.governanceAverage, colors[2]],
      ["Human review routing", humanReviewRate * 100, colors[3]],
    ];
  }

  return [
    ["Recommendation confidence", summary.confidenceAverage, colors[0]],
    ["Wallet share headroom", (1 - averageWalletShare) * 100, colors[1]],
    ["Action coverage", Math.min(100, recommendations.length * 34), colors[2]],
    ["Governance readiness", summary.governanceAverage, colors[3]],
  ];
}

function renderSignalBars() {
  const confidenceAdjustment = Math.round((state.confidence - 72) / 4);
  elements.signalMode.textContent = OBJECTIVE_LABELS[state.objective];
  elements.signalBars.innerHTML = signalRowsForObjective()
    .map(([label, value, color]) => {
      const adjusted = Math.max(5, Math.min(99, Math.round(value - confidenceAdjustment)));
      return `
        <div class="signal-row">
          <span>${label}</span>
          <div class="bar-track" aria-hidden="true">
            <div class="bar-fill" style="--bar-width: ${adjusted}%; --bar-color: ${color};"></div>
          </div>
          <strong>${adjusted}%</strong>
        </div>
      `;
    })
    .join("");
}

function riskClass(risk) {
  if (risk === "High") {
    return "rose";
  }

  if (risk === "Medium") {
    return "amber";
  }

  return "teal";
}

function policyLabel() {
  return state.conservative ? "Strict policy" : "Policy cleared";
}

function ensureSelected(pool) {
  if (pool.some((item) => item.id === state.selectedId)) {
    return;
  }

  state.selectedId = pool[0]?.id || recommendationsForObjective()[0]?.id || dataStore.recommendations[0]?.id || "";
}

function renderClients() {
  const pool = recommendationPool();
  ensureSelected(pool);

  elements.conversationCount.textContent = `${pool.length} ready`;

  if (pool.length === 0) {
    elements.clientList.innerHTML = `<div class="empty-state">No recommendations match the current filters.</div>`;
    return;
  }

  elements.clientList.innerHTML = pool
    .map(
      (item) => `
        <div class="client-row ${item.id === state.selectedId ? "active" : ""}">
          <div class="client-main">
            <strong>${item.client}</strong>
            <div class="client-meta">
              <span class="meta-chip blue">${item.banker}</span>
              <span class="meta-chip ${riskClass(item.risk)}">${item.risk} risk</span>
              <span class="meta-chip">${item.confidence}% confidence</span>
            </div>
          </div>
          <button class="client-open" type="button" data-open-client="${item.id}" aria-label="Open ${item.client}">
            Open
          </button>
        </div>
      `,
    )
    .join("");
}

function renderRecommendations() {
  const pool = recommendationPool();
  elements.policyBadge.textContent = policyLabel();
  elements.policyBadge.className = `status-pill ${state.conservative ? "caution" : "positive"}`;

  if (pool.length === 0) {
    elements.recommendationList.innerHTML = `<div class="empty-state">Adjust filters to see eligible next best actions.</div>`;
    return;
  }

  elements.recommendationList.innerHTML = pool
    .slice(0, 4)
    .map(
      (item) => `
        <div class="recommendation-row">
          <strong>${item.nba}</strong>
          <p>${item.client}: ${item.reason}</p>
          <div class="recommendation-meta">
            <span class="meta-chip teal">${item.uplift}</span>
            <span class="meta-chip blue">${item.channelLabel}</span>
            <span class="meta-chip ${riskClass(item.risk)}">${item.guardrail}</span>
          </div>
        </div>
      `,
    )
    .join("");
}

function renderConversation() {
  const selected =
    dataStore.recommendations.find((item) => item.id === state.selectedId) ||
    recommendationPool()[0];

  if (!selected) {
    elements.selectedClientName.textContent = "No selected client";
    elements.selectedClientRisk.textContent = "No match";
    elements.selectedClientRisk.className = "status-pill caution";
    elements.talkTrack.textContent = "Adjust the filters to select an eligible recommendation.";
    elements.modelReason.textContent = "No model reason is available for the current filter set.";
    elements.customerOutcome.textContent = "No outcome";
    elements.commercialOutcome.textContent = "No value";
    return;
  }

  elements.selectedClientName.textContent = selected.client;
  elements.selectedClientRisk.textContent = `${selected.risk} risk`;
  elements.selectedClientRisk.className = `status-pill ${
    selected.risk === "High" ? "critical" : selected.risk === "Medium" ? "caution" : "positive"
  }`;
  elements.talkTrack.textContent = selected.talk;
  elements.modelReason.textContent =
    selected.scoreDrivers.length > 0
      ? `${selected.reason} Key drivers: ${selected.scoreDrivers.join("; ")}.`
      : selected.reason;
  elements.customerOutcome.textContent = selected.outcome;
  elements.commercialOutcome.textContent = selected.commercial;
}

function experimentsForObjective() {
  return dataStore.experiments.filter((experiment) => experiment.objective === state.objective);
}

function renderExperiments() {
  const rows = experimentsForObjective();
  const winnerCount = rows.filter((row) => row.status === "Winner").length;
  elements.winnerBadge.textContent = `${winnerCount} winner${winnerCount === 1 ? "" : "s"}`;

  if (rows.length === 0) {
    elements.experimentTable.innerHTML = `
      <tr>
        <td colspan="4">No experiments are defined for this objective yet.</td>
      </tr>
    `;
    return;
  }

  elements.experimentTable.innerHTML = rows
    .map((row) => {
      const chipClass =
        row.status === "Winner" || row.status === "Scale"
          ? "teal"
          : row.status === "Live"
            ? "blue"
            : "amber";
      return `
        <tr>
          <td><strong>${row.name}</strong></td>
          <td>${row.audience}</td>
          <td>${row.lift}</td>
          <td><span class="meta-chip ${chipClass}">${row.status}</span></td>
        </tr>
      `;
    })
    .join("");
}

function governanceForObjective() {
  const relatedRecommendations = recommendationsForObjective().map((item) => item.id);
  const relatedModels = recommendationsForObjective()
    .flatMap((item) => item.modelScores.map((score) => score.model_id))
    .filter(Boolean);
  const relatedExperiments = experimentsForObjective().map((experiment) => experiment.id);
  const relatedEntities = new Set([...relatedRecommendations, ...relatedModels, ...relatedExperiments]);
  const objectiveGovernance = dataStore.governance.filter((check) => relatedEntities.has(check.entityId));

  return objectiveGovernance.length > 0 ? objectiveGovernance : dataStore.governance;
}

function renderGovernance() {
  const strictBoost = state.conservative ? 3 : 0;
  const confidencePenalty = Math.max(0, Math.round((state.confidence - 72) / 8));
  const checks = governanceForObjective();
  const adjustedChecks = checks.map((check) => ({
    ...check,
    score: Math.max(5, Math.min(99, check.score + strictBoost - confidencePenalty)),
  }));
  const averageScore = average(adjustedChecks.map((check) => check.score));
  const resultQuality = average(checks.map((check) => checkResultWeight(check.result))) * 100;
  const combinedScore = Math.round((averageScore + resultQuality) / 2);

  elements.raiBadge.textContent = combinedScore >= 88 ? "Audit ready" : "Review queued";
  elements.raiBadge.className = `status-pill ${combinedScore >= 88 ? "positive" : "caution"}`;
  elements.governanceList.innerHTML = adjustedChecks
    .map(
      (item) => `
        <div class="governance-row">
          <div>
            <strong>${item.title}</strong>
            <span>${item.detail}</span>
          </div>
          <div class="gauge" style="--gauge-value: ${item.score}%; --gauge-color: ${item.color};">
            ${item.score}%
          </div>
        </div>
      `,
    )
    .join("");
}

function renderAll() {
  elements.confidenceValue.textContent = `${state.confidence}%`;
  renderKpis();
  renderSignalBars();
  renderClients();
  renderRecommendations();
  renderConversation();
  renderExperiments();
  renderGovernance();
}

function renderLoading() {
  elements.clientList.innerHTML = `<div class="empty-state">Loading customer and recommendation data...</div>`;
  elements.recommendationList.innerHTML = `<div class="empty-state">Loading NBA recommendations...</div>`;
  elements.governanceList.innerHTML = `<div class="empty-state">Loading governance checks...</div>`;
}

function renderLoadError(error) {
  const fileProtocolHelp =
    window.location.protocol === "file:"
      ? " Open the app through the FastAPI server by running py app.py, then visit http://localhost:8000."
      : "";
  const message = `Could not load API data.${fileProtocolHelp} ${error.message}`;

  elements.clientList.innerHTML = `<div class="empty-state error">${message}</div>`;
  elements.recommendationList.innerHTML = `<div class="empty-state error">${message}</div>`;
  elements.governanceList.innerHTML = `<div class="empty-state error">${message}</div>`;
}

function bindEvents() {
  elements.objectiveButtons.forEach((button) => {
    button.addEventListener("click", () => {
      elements.objectiveButtons.forEach((item) => item.classList.remove("active"));
      button.classList.add("active");
      state.objective = button.dataset.objective;
      state.selectedId = recommendationsForObjective()[0]?.id || dataStore.recommendations[0]?.id || "";
      renderAll();
    });
  });

  elements.confidenceRange.addEventListener("input", (event) => {
    state.confidence = Number(event.target.value);
    renderAll();
  });

  elements.channelFilter.addEventListener("change", (event) => {
    state.channel = event.target.value;
    renderAll();
  });

  elements.riskPosture.addEventListener("change", (event) => {
    state.conservative = event.target.checked;
    renderAll();
  });

  elements.clientList.addEventListener("click", (event) => {
    const target = event.target instanceof Element ? event.target : event.target.parentElement;
    const button = target?.closest("[data-open-client]");

    if (!button) {
      return;
    }

    state.selectedId = button.dataset.openClient;
    renderAll();
  });

  document.querySelector(".icon-button").addEventListener("click", () => {
    const pool = recommendationPool();

    if (pool.length === 0) {
      return;
    }

    const currentIndex = pool.findIndex((item) => item.id === state.selectedId);
    const next = pool[(currentIndex + 1) % pool.length];
    state.selectedId = next.id;
    renderAll();
  });

  document.querySelector(".primary-action").addEventListener("click", (event) => {
    const button = event.currentTarget;
    button.textContent = "Brief published";
    window.setTimeout(() => {
      button.textContent = "Publish banker brief";
    }, 1400);
  });
}

async function initializeApp() {
  bindEvents();
  renderLoading();

  try {
    await loadData();
    renderAll();
  } catch (error) {
    renderLoadError(error);
  }
}

initializeApp();
