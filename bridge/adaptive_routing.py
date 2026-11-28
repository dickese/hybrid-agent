"""Pure adaptive workflow classification, agent selection, and recovery decisions."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class WorkflowClassification:
    level: str
    level_name: str
    risk: str
    workflow_type: str
    stages: tuple[str, ...]
    excluded_stages: tuple[str, ...]
    conditional_stages: tuple[str, ...]
    requires_independent_review: bool
    can_skip_v3: bool
    dispatch_coder: bool
    classification_reason: str
    matched_rule: dict[str, Any] | None = None


@dataclass(frozen=True)
class AgentSelection:
    selected_agent: str | None
    eligible_candidates: tuple[str, ...]
    excluded_candidates: tuple[dict[str, Any], ...]
    selection_reason: str
    exclusion_reasons: dict[str, str]
    native_escalation_justification: str | None
    access_match: bool
    capability_match: bool
    qualification_match: bool


@dataclass(frozen=True)
class SelectionRequirements:
    required_access: str
    required_capabilities: tuple[str, ...]
    workflow_level: str
    risk_level: str
    workflow_type: str
    task_category: str | None = None
    task_scope_authorized: bool = False
    qualification_required: bool = False
    native_authorized: bool = False
    dispatch_coder: bool = True


@dataclass(frozen=True)
class RecoveryDecision:
    """Pure recovery result; counters are inputs and only dispatch increments them."""
    action: str
    reason: str
    external_attempts: int
    correction_cycles: int
    retry_count: int
    native_attempts: int
    count_external_attempt: bool = False
    count_native_attempt: bool = False
    count_correction_cycle: bool = False
    count_retry: bool = False


@dataclass(frozen=True)
class NativeCoderSelection:
    authorized: bool
    model: str | None
    reasoning_effort: str | None
    evidence: str | None
    reason: str


def _value(task: dict[str, Any], metadata: dict[str, Any], key: str) -> Any:
    """Top-level task declarations take precedence over metadata aliases."""
    return task[key] if key in task else metadata.get(key)


def classify_workflow(task: dict[str, Any], policy: dict[str, Any]) -> WorkflowClassification:
    """Classify objective, level, risk, and applicable gates without side effects."""
    config = policy.get("workflow_classification", {})
    levels = config.get("levels", {})
    risks = config.get("risk_levels", {})
    types = config.get("workflow_types", {})
    metadata = task.get("metadata", {})
    if not isinstance(metadata, dict):
        metadata = {}
    category = _value(task, metadata, "task_category")

    matched = next((r for r in config.get("classification_rules", [])
                    if _eval_condition(r.get("condition", ""), category)), None)
    level = matched.get("level", "L1") if matched else "L1"
    risk = matched.get("risk", "low") if matched else "low"
    workflow_type = matched.get("workflow_type", "implementation") if matched else "implementation"
    reason = (f"Matched rule: {matched.get('condition')}" if matched else
              f"No matching classification rule for task_category={category}; defaulting to L1 implementation")

    declared_level = _value(task, metadata, "workflow_level")
    declared_risk = _value(task, metadata, "risk")
    declared_type = _value(task, metadata, "workflow_type")
    if declared_level in levels:
        level = declared_level
        reason += f"; workflow_level override to {level}"
    if declared_risk in risks:
        risk = declared_risk
        reason += f"; risk override to {risk}"
    if declared_type in types:
        workflow_type = declared_type
        reason += f"; workflow_type override to {workflow_type}"

    # An objective expressed in the task's objective text is a deliberate
    # read-only constraint even when a legacy category implies implementation.
    objective = str(_value(task, metadata, "objective") or "").strip().lower()
    if declared_type not in types and any(term in objective for term in ("read-only", "read only", "discovery only", "no implementation")):
        workflow_type = "read_only_discovery"
        reason += "; objective requires read-only discovery"

    level_info = levels.get(level, {})
    type_info = types.get(workflow_type, {})
    risk_info = risks.get(risk, {})
    level_stages = tuple(level_info.get("stages", ()))
    type_stages = tuple(type_info.get("stages", level_stages))
    excluded = tuple(type_info.get("excluded_stages", ()))
    stages = tuple(s for s in type_stages if s not in excluded)
    conditional = list(dict.fromkeys((*level_info.get("conditional_stages", ()),
                                     *type_info.get("conditional_stages", ()))))

    # Explicit project gates are preserved, including top-level task fields.
    if _value(task, metadata, "phase_gate") is True:
        if level == "L3" and workflow_type == "implementation" and "V3" not in stages:
            stages = (*stages, "V3")
        for stage in level_info.get("phase_gates", level_info.get("conditional_stages", ())):
            if stage not in conditional and stage not in stages:
                conditional.append(stage)
        reason += "; explicit phase gate retained"
    if risk == "high":
        for stage in level_info.get("risk_gates", ()):
            if stage not in conditional and stage not in stages:
                conditional.append(stage)

    # L3 V3 is mandatory only when its explicit phase gate is declared.
    if level == "L3" and workflow_type == "implementation" and _value(task, metadata, "phase_gate") is True:
        conditional = [stage for stage in conditional if stage != "V3"]

    dispatch = workflow_type == "implementation" and bool(type_info.get("dispatch_coder", False))
    independent = bool(risk_info.get("requires_independent_review", False)) or risk == "high"
    can_skip_v3 = bool(risk_info.get("can_skip_v3", True)) and risk != "high" and not (
        level == "L3" and _value(task, metadata, "phase_gate") is True
    )
    if not dispatch:
        # Workflow-specific stages remain applicable; implementation stages do not.
        stages = tuple(s for s in stages if s not in {"V2", "V3"}) if workflow_type in {
            "plan_only", "docs_only", "read_only_discovery"} else stages
    return WorkflowClassification(
        level=level, level_name=level_info.get("name", level), risk=risk,
        workflow_type=workflow_type, stages=stages, excluded_stages=excluded,
        conditional_stages=tuple(conditional), requires_independent_review=independent,
        can_skip_v3=can_skip_v3, dispatch_coder=dispatch,
        classification_reason=reason + f"; level={level}, risk={risk}, type={workflow_type}",
        matched_rule=matched,
    )


def select_agent(
    requirements: SelectionRequirements,
    registry: dict[str, Any],
    runtime_evidence: dict[str, Any],
    policy: dict[str, Any],
) -> AgentSelection:
    """Select a qualified, available, least-cost eligible agent deterministically."""
    eligibility = policy.get("adaptive_eligibility", {})
    known_access = eligibility.get("access_hierarchy", {})
    external_preference = eligibility.get("external_preference", True)
    required_access = requirements.required_access
    required_caps = set(requirements.required_capabilities)
    enforce_qualification = requirements.qualification_required or requirements.workflow_type in set(
        eligibility.get("qualification_required_workflows", ())) or requirements.risk_level == "high"
    blocked = set(eligibility.get("qualification_rules", {}).get("exclude_status", ("DISQUALIFIED", "EXPIRED")))

    eligible: list[str] = []
    excluded: list[dict[str, Any]] = []
    reasons: dict[str, str] = {}
    for agent_id, agent in registry.items():
        role = agent.get("logical_role", "")
        access = agent.get("access_scope", "")
        caps = set(agent.get("capabilities", ()))
        qual = agent.get("qualification_status")
        runtime = runtime_evidence.get(agent_id, {})
        why: list[str] = []

        if access != required_access:
            why.append(f"access_scope={access} does not exactly match required_access={required_access}")
        if not required_caps.issubset(caps):
            why.append(f"missing capabilities: {sorted(required_caps - caps)}")
        if qual in blocked:
            why.append(f"qualification_status={qual} is excluded")
        elif enforce_qualification and qual != "VERIFIED":
            why.append(f"qualification_status={qual or 'UNKNOWN'} is not VERIFIED for this task")
        if runtime.get("available") is False:
            why.append("runtime_evidence indicates unavailable")
        if role.startswith("Native") and runtime.get("available") is not True:
            why.append("Native runtime availability must be explicitly confirmed")
        if role.startswith("Native"):
            fallback = eligibility.get("native_fallback", {})
            limit = fallback.get("max_attempts_per_task", 1)
            attempts = runtime.get("native_attempts", 0)
            if not isinstance(attempts, int) or attempts >= limit:
                why.append("Native fallback attempt budget exhausted")
        if runtime.get("circuit_open") is True:
            why.append("circuit breaker open")
        if access == "task_qualified_source_write" and not requirements.task_scope_authorized:
            why.append("task-scoped source-write authorization is required")
        if requirements.workflow_type != "implementation" or not requirements.dispatch_coder:
            if (role.startswith(("Native Coder", "Native Correction")) or
                    access in {"source-write", "task_qualified_source_write"}):
                why.append(f"workflow_type={requirements.workflow_type} does not authorize a source writer")
        if role.startswith("Native") and not requirements.native_authorized:
            why.append("Native route is not authorized for this task")
        limit = agent.get("effective_context_limit")
        minimum = _min_context_for_level(requirements.workflow_level)
        if limit is not None and limit < minimum:
            why.append(f"effective_context_limit={limit} below minimum {minimum} for {requirements.workflow_level}")

        if why:
            reasons[agent_id] = "; ".join(why)
            excluded.append({"agent_id": agent_id, "reasons": why})
        else:
            eligible.append(agent_id)

    external = [a for a in eligible if registry[a].get("logical_role", "").startswith("External")]
    native = [a for a in eligible if registry[a].get("logical_role", "").startswith("Native")]
    if external_preference and external:
        pool, pool_name = external, "External"
    elif native:
        pool, pool_name = native, "Native"
    else:
        pool, pool_name = eligible, "eligible"
    selected = min(pool, key=lambda a: (registry[a].get("cost_tier", 999), a)) if pool else None
    justification = None
    if selected and registry[selected].get("logical_role", "").startswith("Native"):
        justification = (f"Native escalation justified: no eligible external candidates; selected {selected} for "
                         f"required capabilities {sorted(required_caps)} and access {required_access}.")
    message = (f"Selected {selected} from {len(eligible)} eligible candidates using {pool_name}-first, "
               "then cost tier and agent id." if selected else
               f"No eligible agent for access={required_access}, capabilities={sorted(required_caps)}; exclusions={reasons}")
    return AgentSelection(
        selected, tuple(sorted(eligible)), tuple(excluded), message, reasons, justification,
        any(registry[a].get("access_scope") == required_access for a in eligible),
        bool(eligible), bool(eligible),
    )


def decide_recovery(
    *, verified: bool = False, review_required: bool = False, review_passed: bool | None = None,
    approach_viable: bool | None = None, runtime_failure: bool = False, progress: bool = True,
    external_available: bool = True, native_authorized: bool = False, native_eligible: bool = False,
    external_attempts: int = 0, external_limit: int = 3, correction_cycles: int = 0,
    correction_limit: int = 2, retry_count: int = 0, retry_limit: int = 1,
    native_attempts: int = 0, native_limit: int = 1, correction_budget_remaining: int | None = None,
) -> RecoveryDecision:
    """Pure ACCEPT/correction/retry/fallback/runtime/budget routing decision.

    True means viable, False means wrong, and None requires assessment.
    A missing required review must be completed before accepting verified work.
    Inputs are durable task-level counters, independent of agent, route, or session.
    A counter changes only when the returned decision says an implementation dispatches.
    """
    counts = dict(external_attempts=external_attempts, correction_cycles=correction_cycles,
                  retry_count=retry_count, native_attempts=native_attempts)
    if runtime_failure:
        return RecoveryDecision("RUNTIME_BLOCKED", "Runtime or delivery failure; recover runtime without consuming an implementation attempt.", **counts)
    if verified:
        if review_passed is None and review_required:
            return RecoveryDecision("REVIEW_REQUIRED", "Complete the required independent review before acceptance.", **counts)
        if review_passed is True or (review_passed is None and not review_required):
            return RecoveryDecision("ACCEPT", "Verification and applicable review requirements passed.", **counts)
    if approach_viable is None:
        return RecoveryDecision("ASSESSMENT_REQUIRED", "Assess approach viability before dispatching recovery.", **counts)
    if correction_budget_remaining is not None:
        correction_limit = min(correction_limit, correction_cycles + max(0, correction_budget_remaining))
    # The task contract authorizes at most one approach-changing retry even if
    # a caller supplies a looser policy value.
    retry_limit = min(1, max(0, retry_limit))
    if approach_viable and progress and correction_cycles < correction_limit:
        if external_available and external_attempts < external_limit:
            return RecoveryDecision("CORRECTION_REQUIRED", "Viable approach has localized issues and bounded correction budget remains.",
                                    **counts, count_external_attempt=True, count_correction_cycle=True)
        return _fallback(counts, native_authorized, native_eligible, native_attempts, native_limit,
                         "External capability is unavailable or its task budget is exhausted.")
    if not approach_viable and retry_count < retry_limit:
        if external_available and external_attempts < external_limit:
            return RecoveryDecision("RETRY_REQUIRED", "Current approach is fundamentally wrong; one approach-changing retry remains.",
                                    **counts, count_external_attempt=True, count_retry=True)
        return _fallback(counts, native_authorized, native_eligible, native_attempts, native_limit,
                         "External capability is unavailable or its task budget is exhausted.")
    reason = "Viable correction is exhausted or unproductive." if approach_viable else "Approach-changing retry failed or is exhausted."
    return _fallback(counts, native_authorized, native_eligible, native_attempts, native_limit, reason)


def select_native_coder(*, authorized: bool, eligible: bool, authorization_evidence: str | None,
                        model: str, authorized_model: str = "gpt-6-luna",
                        required_effort: str, effort_ceiling: str) -> NativeCoderSelection:
    """Validate Native Coder authorization and select its lowest sufficient effort."""
    order = ("low", "medium", "high")
    if not authorized or not eligible:
        return NativeCoderSelection(False, None, None, authorization_evidence, "Native Coder is not authorized and eligible.")
    if not authorization_evidence or not authorization_evidence.strip():
        return NativeCoderSelection(False, None, None, None, "Native authorization evidence is required.")
    if model != authorized_model or authorized_model != "gpt-6-luna":
        return NativeCoderSelection(False, None, None, authorization_evidence, "Model substitution is outside the authorized gpt-6-luna route.")
    if required_effort not in order or effort_ceiling not in order:
        return NativeCoderSelection(False, None, None, authorization_evidence, "Reasoning effort must be low, medium, or high.")
    chosen = order[max(order.index(required_effort), 0)]
    if order.index(chosen) > order.index(effort_ceiling):
        return NativeCoderSelection(False, None, None, authorization_evidence, "Required effort exceeds the authorized ceiling.")
    return NativeCoderSelection(True, model, chosen, authorization_evidence,
                                f"Authorized {model} at lowest sufficient effort {chosen}.")


def _fallback(counts: dict[str, int], authorized: bool, eligible: bool, attempts: int,
              limit: int, reason: str) -> RecoveryDecision:
    if authorized and eligible and attempts < limit:
        return RecoveryDecision("FALLBACK_REQUIRED", reason + " Authorized eligible Native fallback remains.",
                                **counts, count_native_attempt=True)
    if attempts >= limit or (authorized and not eligible):
        status = "BUDGET_EXHAUSTED" if attempts >= limit else "BUDGET_EXHAUSTED"
        return RecoveryDecision(status, reason + " No further authorized eligible Native dispatch remains.", **counts)
    return RecoveryDecision("BUDGET_EXHAUSTED", reason + " Native fallback is not authorized.", **counts)


def _eval_condition(condition: str, task_category: str | None) -> bool:
    if not condition or task_category is None:
        return False
    condition = condition.strip()
    if " or " in condition:
        return any(_eval_condition(part, task_category) for part in condition.split(" or "))
    if " in " in condition:
        left, right = condition.split(" in ", 1)
        if left.strip() == "task_category" and right.strip().startswith("[") and right.strip().endswith("]"):
            return task_category in [item.strip().strip("'\"") for item in right.strip()[1:-1].split(",")]
    if "==" in condition:
        left, right = condition.split("==", 1)
        return left.strip() == "task_category" and task_category == right.strip().strip("'\"")
    return False


def _min_context_for_level(level: str) -> int:
    return {"L0": 64000, "L1": 128000, "L2": 128000, "L3": 128000}.get(level, 128000)


def build_selection_requirements(classification: WorkflowClassification, task: dict[str, Any]) -> SelectionRequirements:
    workflow_type, level, risk = classification.workflow_type, classification.level, classification.risk
    access = "source-write" if workflow_type == "implementation" else "read-only"
    if workflow_type == "implementation" and level == "L3":
        access = "task_qualified_source_write"
    elif workflow_type == "docs_only":
        access = "artifacts-only"

    caps = {
        "implementation": {
            "L0": ("scoped_code_implementation", "test_creation", "correction", "bug_fixes"),
            "L1": ("scoped_code_implementation", "test_creation", "correction", "bug_fixes", "refactoring"),
            "L2": ("scoped_code_implementation", "test_creation", "correction", "bug_fixes", "refactoring", "complex_implementation", "architecture_analysis"),
            "L3": ("scoped_code_implementation", "test_creation", "correction", "bug_fixes", "refactoring", "complex_implementation", "architecture_analysis", "multi_module_debugging", "database_migrations", "complex_state_management"),
        },
        "review_only": {"L0": ("independent_requirements_analysis", "regression_analysis"),
                        "L1": ("independent_requirements_analysis", "regression_analysis", "code_review", "specification_compliance", "test_coverage_analysis", "defect_identification", "security_review_support"),
                        "L2": ("deep_review", "risk_based_phase_gates"), "L3": ("deep_review", "risk_based_phase_gates", "security_assessment", "reliability_assessment")},
        "docs_only": {"L0": ("context_summarization", "checkpoint_summaries"), "L1": ("runbooks", "technical_specifications", "business_documentation", "implementation_artifacts", "handoff_documents", "context_summarization", "checkpoint_summaries")},
        "plan_only": {"L0": ("discovery", "triage", "analysis"), "L1": ("discovery", "triage", "analysis", "architecture_analysis", "technical_specifications")},
        "read_only_discovery": {"L0": ("discovery", "triage", "analysis"), "L1": ("discovery", "triage", "analysis")},
    }
    meta = task.get("metadata", {}) if isinstance(task.get("metadata", {}), dict) else {}
    category = task.get("task_category", meta.get("task_category"))
    return SelectionRequirements(
        access, caps.get(workflow_type, {}).get(level, ("discovery", "triage", "analysis")),
        level, risk, workflow_type, category,
        task_scope_authorized=bool(task.get("task_scope_authorized", meta.get("task_scope_authorized", False))),
        qualification_required=bool(task.get("qualification_required", meta.get("qualification_required", False))),
        native_authorized=bool(task.get("native_authorized", meta.get("native_authorized", False))),
        dispatch_coder=classification.dispatch_coder,
    )


def legacy_route_task(task: dict[str, Any], policy: dict[str, Any]) -> str | None:
    """Legacy compatibility route using only the preserved legacy fields."""
    category = task.get("metadata", {}).get("task_category") if isinstance(task.get("metadata"), dict) else None
    category = category or task.get("task_category")
    for rule in sorted(policy.get("routing_rules", ()), key=lambda r: r.get("priority", 999)):
        if _eval_condition(rule.get("condition", ""), category):
            return rule.get("agent")
    return policy.get("default_routing", {}).get(category) if category else None
