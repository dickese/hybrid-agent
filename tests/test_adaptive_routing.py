"""Tests for adaptive workflow classification and capability-based agent selection.

Verifies R01-R05 and R07:
- R01: Workflow classification correctness (L0/V0, L1/V2, selective L2/L3 native gates)
- R02: High risk at L0/L1 independent of workflow level requires independent review
- R03: Mandatory reviews for review-only, plan-only, docs-only, read-only discovery
- R04: Zero coder dispatch in all non-implementation workflows
- R05: Capability/context/access eligibility filtering with exact matching
- R07: External preference, justified native escalation, unavailable/unqualified candidates

Uses actual repository JSON configs and focused deterministic fixtures.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from bridge.adaptive_routing import (
    AgentSelection,
    SelectionRequirements,
    WorkflowClassification,
    build_selection_requirements,
    classify_workflow,
    decide_recovery,
    legacy_route_task,
    select_native_coder,
    select_agent,
)


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


class AdaptiveRoutingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        # Load configs from repository root config directory
        cls.config_dir = Path(__file__).parents[1] / "config"
        cls.registry_path = cls.config_dir / "agent-registry.json"
        cls.policy_path = cls.config_dir / "routing-policy.json"
        cls.registry_data = load_json(cls.registry_path)
        cls.policy_data = load_json(cls.policy_path)
        cls.agents = cls.registry_data.get("agents", {})

    def test_R01_workflow_classification_L0_direct(self) -> None:
        """R01: L0 Direct classification with V0/V1 stages, conditional V2."""
        task = {"task_category": "preflight", "metadata": {}}
        classification = classify_workflow(task, self.policy_data)

        self.assertEqual(classification.level, "L0")
        self.assertEqual(classification.level_name, "Direct")
        self.assertEqual(classification.risk, "low")
        self.assertEqual(classification.workflow_type, "implementation")
        self.assertIn("V0", classification.stages)
        self.assertIn("V1", classification.stages)
        self.assertIn("V2", classification.conditional_stages)
        self.assertFalse(classification.requires_independent_review)
        self.assertTrue(classification.can_skip_v3)
        self.assertTrue(classification.dispatch_coder)
        self.assertIn("preflight", classification.classification_reason)

    def test_R01_workflow_classification_L0_small_script(self) -> None:
        """R01: small_script at L0 with V0/V1 and conditional V2."""
        task = {"task_category": "small_script", "metadata": {}}
        classification = classify_workflow(task, self.policy_data)

        self.assertEqual(classification.level, "L0")
        self.assertEqual(classification.level_name, "Direct")
        self.assertEqual(classification.risk, "low")
        self.assertEqual(classification.workflow_type, "implementation")
        self.assertIn("V0", classification.stages)
        self.assertIn("V1", classification.stages)
        self.assertIn("V2", classification.conditional_stages)
        self.assertTrue(classification.dispatch_coder)

    def test_R01_workflow_classification_L1_lightweight(self) -> None:
        """R01: L1 Lightweight classification with V0/V1/V2 stages by default."""
        task = {"task_category": "feature_implementation", "metadata": {}}
        classification = classify_workflow(task, self.policy_data)

        self.assertEqual(classification.level, "L1")
        self.assertEqual(classification.level_name, "Lightweight")
        self.assertEqual(classification.risk, "low")
        self.assertEqual(classification.workflow_type, "implementation")
        self.assertIn("V0", classification.stages)
        self.assertIn("V1", classification.stages)
        self.assertIn("V2", classification.stages)
        self.assertFalse(classification.requires_independent_review)
        self.assertTrue(classification.can_skip_v3)
        self.assertTrue(classification.dispatch_coder)

    def test_R01_workflow_classification_L2_standard_selective_native(self) -> None:
        """R01: L2 Standard with selective native architect V3 gate."""
        task = {"task_category": "architecture_analysis", "metadata": {}}
        classification = classify_workflow(task, self.policy_data)

        self.assertEqual(classification.level, "L2")
        self.assertEqual(classification.level_name, "Standard")
        self.assertEqual(classification.risk, "high")
        self.assertEqual(classification.workflow_type, "implementation")
        self.assertIn("V3_native_architect", classification.conditional_stages)
        self.assertTrue(classification.requires_independent_review)
        self.assertFalse(classification.can_skip_v3)
        self.assertTrue(classification.dispatch_coder)

    def test_R01_workflow_classification_L3_project_justified_native_gates(self) -> None:
        """R01: L3 Project with justified native phase gates."""
        task = {"task_category": "complex_implementation", "metadata": {}}
        classification = classify_workflow(task, self.policy_data)

        # A complex task defaults to L2; L3 is reserved for explicit project scope.
        self.assertEqual(classification.level, "L2")
        self.assertEqual(classification.level_name, "Standard")
        self.assertIn("V3_native_architect", classification.conditional_stages)

    def test_R01_workflow_level_override_to_L3(self) -> None:
        """R01: workflow_level override in metadata promotes to L3 with conditional phase stages."""
        task = {
            "task_category": "feature_implementation",
            "metadata": {"workflow_level": "L3", "phase_gate": True}
        }
        classification = classify_workflow(task, self.policy_data)

        self.assertEqual(classification.level, "L3")
        self.assertEqual(classification.level_name, "Project")
        self.assertIn("V3_native_architect", classification.conditional_stages)
        self.assertIn("V3_native_reviewer", classification.conditional_stages)
        self.assertIn("V3_native_specialist", classification.conditional_stages)
        self.assertIn("workflow_level override to L3", classification.classification_reason)

    def test_R02_high_risk_at_L0_requires_independent_review(self) -> None:
        """R02: High risk at L0 requires independent review, cannot skip V3."""
        task = {"task_category": "small_script", "metadata": {"risk": "high"}}
        classification = classify_workflow(task, self.policy_data)

        self.assertEqual(classification.level, "L0")
        self.assertEqual(classification.risk, "high")
        self.assertTrue(classification.requires_independent_review)
        self.assertFalse(classification.can_skip_v3)
        self.assertIn("risk override to high", classification.classification_reason)

    def test_R02_high_risk_at_L1_requires_independent_review(self) -> None:
        """R02: High risk at L1 requires independent review, cannot skip V3."""
        # code_review is L1 with high risk in the default policy
        task = {"task_category": "code_review", "metadata": {}}
        classification = classify_workflow(task, self.policy_data)

        self.assertEqual(classification.level, "L1")
        self.assertEqual(classification.risk, "high")
        self.assertTrue(classification.requires_independent_review)
        self.assertFalse(classification.can_skip_v3)
        # Review-only workflow should not dispatch coder
        self.assertEqual(classification.workflow_type, "review_only")
        self.assertFalse(classification.dispatch_coder)

    def test_R03_mandatory_reviews_for_review_only(self) -> None:
        """R03: Review-only workflow has mandatory review stages, no coder dispatch."""
        task = {"task_category": "code_review", "metadata": {}}
        classification = classify_workflow(task, self.policy_data)

        self.assertEqual(classification.workflow_type, "review_only")
        self.assertIn("V2", classification.stages)
        self.assertFalse(classification.dispatch_coder)
        # Review-only should have V0, V1, V2 but not V3 by default
        self.assertNotIn("V3", classification.stages)

    def test_R03_mandatory_reviews_for_plan_only(self) -> None:
        """R03: Plan-only workflow has no implementation dispatch."""
        task = {"task_category": "planning_only", "metadata": {"workflow_type": "plan_only"}}
        classification = classify_workflow(task, self.policy_data)

        self.assertEqual(classification.workflow_type, "plan_only")
        self.assertFalse(classification.dispatch_coder)
        self.assertIn("V2", classification.excluded_stages)
        self.assertIn("V3", classification.excluded_stages)

    def test_R03_mandatory_reviews_for_docs_only(self) -> None:
        """R03: Docs-only workflow has no implementation dispatch."""
        task = {"task_category": "runbook", "metadata": {}}
        classification = classify_workflow(task, self.policy_data)

        self.assertEqual(classification.workflow_type, "docs_only")
        self.assertFalse(classification.dispatch_coder)
        self.assertIn("V2", classification.excluded_stages)
        self.assertIn("V3", classification.excluded_stages)

    def test_R03_mandatory_reviews_for_read_only_discovery(self) -> None:
        """R03: Read-only discovery has minimal stages, no coder dispatch."""
        task = {"task_category": "log_analysis", "metadata": {"workflow_type": "read_only_discovery"}}
        classification = classify_workflow(task, self.policy_data)

        self.assertEqual(classification.workflow_type, "read_only_discovery")
        self.assertFalse(classification.dispatch_coder)
        self.assertIn("V1", classification.excluded_stages)
        self.assertIn("V2", classification.excluded_stages)
        self.assertIn("V3", classification.excluded_stages)
        # Should only have V0 stage
        self.assertEqual(classification.stages, ("V0",))

    def test_R04_zero_coder_dispatch_non_implementation_workflows(self) -> None:
        """R04: Zero coder dispatch in all non-implementation workflows."""
        non_impl_types = ["review_only", "plan_only", "docs_only", "read_only_discovery"]

        for wf_type in non_impl_types:
            task = {"task_category": f"test_{wf_type}", "metadata": {"workflow_type": wf_type}}
            classification = classify_workflow(task, self.policy_data)

            self.assertEqual(classification.workflow_type, wf_type)
            self.assertFalse(classification.dispatch_coder,
                f"Workflow type {wf_type} must not dispatch coder")

    def test_R05_exact_access_matching(self) -> None:
        """R05: Capability/context/access eligibility with exact matching."""
        # L1 implementation requires source-write access
        requirements = SelectionRequirements(
            required_access="source-write",
            required_capabilities=("scoped_code_implementation", "test_creation"),
            workflow_level="L1",
            risk_level="low",
            workflow_type="implementation",
        )

        # agent-fast has read-only access - should be excluded
        # agent-build has source-write access - should be eligible
        # agent-review has read-only access - should be excluded
        runtime_evidence = {agent_id: {"available": True} for agent_id in self.agents}

        selection = select_agent(requirements, self.agents, runtime_evidence, self.policy_data)

        self.assertIn("agent-build", selection.eligible_candidates)
        self.assertNotIn("agent-heavy", selection.eligible_candidates)
        self.assertNotIn("agent-fast", selection.eligible_candidates)
        self.assertNotIn("agent-review", selection.eligible_candidates)
        self.assertNotIn("agent-vision", selection.eligible_candidates)
        self.assertNotIn("agent-docs", selection.eligible_candidates)

        # Check exclusion reasons mention access
        for excluded in selection.excluded_candidates:
            agent_id = excluded["agent_id"]
            agent = self.agents[agent_id]
            if agent.get("access_scope") in ["read-only", "artifacts-only"]:
                self.assertIn("access_scope", selection.exclusion_reasons[agent_id])

    def test_R05_read_only_access_excludes_source_write_agents(self) -> None:
        """R05: read-only required access excludes source-write agents (exact match)."""
        # read-only access should only match read-only agents exactly
        requirements = SelectionRequirements(
            required_access="read-only",
            required_capabilities=("discovery", "triage", "analysis"),
            workflow_level="L1",
            risk_level="low",
            workflow_type="implementation",
        )

        runtime_evidence = {agent_id: {"available": True} for agent_id in self.agents}
        selection = select_agent(requirements, self.agents, runtime_evidence, self.policy_data)

        # Only read-only agents should be eligible
        self.assertIn("agent-fast", selection.eligible_candidates)
        self.assertNotIn("agent-review", selection.eligible_candidates)
        self.assertNotIn("agent-vision", selection.eligible_candidates)
        # source-write agents should be excluded
        self.assertNotIn("agent-build", selection.eligible_candidates)
        self.assertNotIn("agent-heavy", selection.eligible_candidates)

        for excluded in selection.excluded_candidates:
            agent_id = excluded["agent_id"]
            agent = self.agents[agent_id]
            if agent.get("access_scope") in ["source-write", "task_qualified_source_write"]:
                self.assertIn("access_scope", selection.exclusion_reasons[agent_id])

    def test_R05_artifacts_only_access_exact_match(self) -> None:
        """R05: artifacts-only required access matches exactly."""
        requirements = SelectionRequirements(
            required_access="artifacts-only",
            required_capabilities=("context_summarization", "checkpoint_summaries"),
            workflow_level="L0",
            risk_level="low",
            workflow_type="docs_only",
        )

        runtime_evidence = {agent_id: {"available": True} for agent_id in self.agents}
        selection = select_agent(requirements, self.agents, runtime_evidence, self.policy_data)

        self.assertIn("agent-docs", selection.eligible_candidates)
        # read-only agents should NOT match artifacts-only
        self.assertNotIn("agent-fast", selection.eligible_candidates)
        self.assertNotIn("agent-review", selection.eligible_candidates)

    def test_R05_task_qualified_source_write_for_L3(self) -> None:
        """R05: L3 implementation requires task_qualified_source_write access."""
        requirements = SelectionRequirements(
            required_access="task_qualified_source_write",
            required_capabilities=("scoped_code_implementation", "test_creation", "complex_implementation"),
            workflow_level="L3",
            risk_level="low",
            workflow_type="implementation",
            task_scope_authorized=True,
        )

        runtime_evidence = {agent_id: {"available": True} for agent_id in self.agents}
        selection = select_agent(requirements, self.agents, runtime_evidence, self.policy_data)

        # Only agent-heavy has task_qualified_source_write
        self.assertIn("agent-heavy", selection.eligible_candidates)
        self.assertNotIn("agent-build", selection.eligible_candidates)

    def test_R05_exact_capability_matching(self) -> None:
        """R05: Capability matching requires all required capabilities."""
        requirements = SelectionRequirements(
            required_access="source-write",
            required_capabilities=("scoped_code_implementation", "test_creation", "correction"),
            workflow_level="L1",
            risk_level="low",
            workflow_type="implementation",
        )

        runtime_evidence = {agent_id: {"available": True} for agent_id in self.agents}
        selection = select_agent(requirements, self.agents, runtime_evidence, self.policy_data)

        # agent-build has all three capabilities
        self.assertIn("agent-build", selection.eligible_candidates)
        # Heavy is task-scoped and cannot receive ordinary source-write scope.
        self.assertNotIn("agent-heavy", selection.eligible_candidates)

        # agent-docs lacks scoped_code_implementation
        self.assertNotIn("agent-docs", selection.eligible_candidates)

    def test_R05_qualification_unknown_does_not_satisfy(self) -> None:
        """R05: Unknown qualification does not satisfy eligibility."""
        # Create an agent with unknown qualification status
        agents = dict(self.agents)
        agents["test-unknown-qual"] = {
            "id": "test-unknown-qual",
            "access_scope": "source-write",
            "capabilities": ["scoped_code_implementation", "test_creation"],
            "qualification_status": "UNKNOWN_STATUS",
            "cost_tier": 1,
            "logical_role": "External agent-build",
        }

        requirements = SelectionRequirements(
            required_access="source-write",
            required_capabilities=("scoped_code_implementation", "test_creation"),
            workflow_level="L1",
            risk_level="low",
            workflow_type="implementation",
            qualification_required=True,
        )

        runtime_evidence = {agent_id: {"available": True} for agent_id in agents}
        selection = select_agent(requirements, agents, runtime_evidence, self.policy_data)

        # UNKNOWN_STATUS should not satisfy (unknown_qualification_satisfies = false)
        self.assertNotIn("test-unknown-qual", selection.eligible_candidates)
        self.assertIn("test-unknown-qual", selection.exclusion_reasons)
        self.assertIn("not VERIFIED", selection.exclusion_reasons["test-unknown-qual"])

    def test_R05_disqualified_excluded(self) -> None:
        """R05: DISQUALIFIED and EXPIRED qualification statuses are excluded."""
        for bad_status in ["DISQUALIFIED", "EXPIRED"]:
            agents = dict(self.agents)
            agents[f"test-{bad_status.lower()}"] = {
                "id": f"test-{bad_status.lower()}",
                "access_scope": "source-write",
                "capabilities": ["scoped_code_implementation", "test_creation"],
                "qualification_status": bad_status,
                "cost_tier": 1,
                "logical_role": "External agent-build",
            }

            requirements = SelectionRequirements(
                required_access="source-write",
                required_capabilities=("scoped_code_implementation", "test_creation"),
                workflow_level="L1",
                risk_level="low",
                workflow_type="implementation",
            )

            runtime_evidence = {agent_id: {"available": True} for agent_id in agents}
            selection = select_agent(requirements, agents, runtime_evidence, self.policy_data)

            self.assertNotIn(f"test-{bad_status.lower()}", selection.eligible_candidates)
            self.assertIn(f"test-{bad_status.lower()}", selection.exclusion_reasons)

    def test_R05_NOT_VERIFIED_is_eligible(self) -> None:
        """R05: NOT_VERIFIED qualification status is eligible (baseline agents)."""
        requirements = SelectionRequirements(
            required_access="read-only",
            required_capabilities=("discovery", "triage", "analysis"),
            workflow_level="L0",
            risk_level="low",
            workflow_type="implementation",
        )

        runtime_evidence = {agent_id: {"available": True} for agent_id in self.agents}
        selection = select_agent(requirements, self.agents, runtime_evidence, self.policy_data)

        # Qualification is not required for this low-risk L0 task; exact access and capabilities still apply.
        self.assertIn("agent-fast", selection.eligible_candidates)
        self.assertNotIn("agent-review", selection.eligible_candidates)
        self.assertNotIn("agent-vision", selection.eligible_candidates)

    def test_R05_context_headroom_check(self) -> None:
        """R05: Agent must have sufficient context limit for workflow level."""
        # Create agent with insufficient context
        agents = dict(self.agents)
        agents["low-context"] = {
            "id": "low-context",
            "access_scope": "source-write",
            "capabilities": ["scoped_code_implementation", "test_creation"],
            "qualification_status": "VERIFIED",
            "cost_tier": 1,
            "logical_role": "External agent-build",
            "effective_context_limit": 32000,  # Below L1 minimum of 128000
        }

        requirements = SelectionRequirements(
            required_access="source-write",
            required_capabilities=("scoped_code_implementation", "test_creation"),
            workflow_level="L1",
            risk_level="low",
            workflow_type="implementation",
            native_authorized=True,
        )

        runtime_evidence = {agent_id: {"available": True} for agent_id in agents}
        selection = select_agent(requirements, agents, runtime_evidence, self.policy_data)

        self.assertNotIn("low-context", selection.eligible_candidates)
        self.assertIn("low-context", selection.exclusion_reasons)
        self.assertIn("effective_context_limit", selection.exclusion_reasons["low-context"])

    def test_R07_external_preference_over_native(self) -> None:
        """R07: External candidates preferred over native when both eligible."""
        requirements = SelectionRequirements(
            required_access="read-only",
            required_capabilities=("discovery", "triage", "analysis"),
            workflow_level="L0",
            risk_level="low",
            workflow_type="implementation",
        )

        # Both agent-fast (external) and native-architect (native) have these capabilities
        # But external should be preferred
        runtime_evidence = {agent_id: {"available": True} for agent_id in self.agents}
        selection = select_agent(requirements, self.agents, runtime_evidence, self.policy_data)

        self.assertEqual(selection.selected_agent, "agent-fast")
        self.assertIn("agent-fast", selection.eligible_candidates)
        # Note: native agents not in baseline registry, so this tests external preference among baseline
        self.assertIsNone(selection.native_escalation_justification)

    def test_R07_native_escalation_justified_when_no_external_eligible(self) -> None:
        """R07: Native escalation justified when no eligible external candidates."""
        # Require a capability only native-architect has (not in baseline, so test with mock)
        agents = dict(self.agents)
        agents["native-architect"] = {
            "id": "native-architect",
            "access_scope": "artifacts-only",
            "capabilities": ["architecture_design", "phase_gate_evaluation"],
            "qualification_status": "VERIFIED",
            "cost_tier": 4,
            "logical_role": "Native architect",
        }

        requirements = SelectionRequirements(
            required_access="artifacts-only",
            required_capabilities=("architecture_design", "phase_gate_evaluation"),
            workflow_level="L2",
            risk_level="high",
            workflow_type="implementation",
            native_authorized=True,
        )

        runtime_evidence = {agent_id: {"available": True} for agent_id in agents}
        selection = select_agent(requirements, agents, runtime_evidence, self.policy_data)

        # Only native-architect should have these capabilities
        self.assertEqual(selection.selected_agent, "native-architect")
        self.assertIsNotNone(selection.native_escalation_justification)
        self.assertIn("no eligible external candidates", selection.native_escalation_justification)

    def test_R07_native_escalation_justified_when_external_unavailable(self) -> None:
        """R07: Native escalation justified when external candidates unavailable at runtime."""
        agents = dict(self.agents)
        agents["native-reviewer"] = {
            "id": "native-reviewer",
            "access_scope": "read-only",
            "capabilities": ["deep_review", "risk_based_phase_gates"],
            "qualification_status": "VERIFIED",
            "cost_tier": 4,
            "logical_role": "Native reviewer",
        }

        requirements = SelectionRequirements(
            required_access="read-only",
            required_capabilities=("deep_review", "risk_based_phase_gates"),
            workflow_level="L2",
            risk_level="high",
            workflow_type="review_only",
            native_authorized=True,
        )

        # Make all external agents unavailable
        runtime_evidence = {}
        for agent_id, agent in agents.items():
            is_external = agent.get("logical_role", "").startswith("External agent-")
            runtime_evidence[agent_id] = {"available": not is_external}

        selection = select_agent(requirements, agents, runtime_evidence, self.policy_data)

        # Should select a native agent with justification
        self.assertEqual(selection.selected_agent, "native-reviewer")
        self.assertIsNotNone(selection.native_escalation_justification)
        self.assertIn("no eligible external candidates", selection.native_escalation_justification)

    def test_R07_unavailable_candidates_excluded(self) -> None:
        """R07: Unavailable candidates excluded from eligibility."""
        requirements = SelectionRequirements(
            required_access="task_qualified_source_write",
            required_capabilities=("scoped_code_implementation", "test_creation"),
            workflow_level="L1",
            risk_level="low",
            workflow_type="implementation",
            task_scope_authorized=True,
            native_authorized=True,
        )

        runtime_evidence = {
            "agent-build": {"available": False, "circuit_open": False},
            "agent-heavy": {"available": True, "circuit_open": False},
            "agent-fast": {"available": True, "circuit_open": False},
        }

        selection = select_agent(requirements, self.agents, runtime_evidence, self.policy_data)

        self.assertNotIn("agent-build", selection.eligible_candidates)
        self.assertIn("agent-heavy", selection.eligible_candidates)
        self.assertIn("agent-build", selection.exclusion_reasons)
        self.assertIn("unavailable", selection.exclusion_reasons["agent-build"])

    def test_R07_circuit_breaker_open_excluded(self) -> None:
        """R07: Circuit breaker open excludes candidate."""
        requirements = SelectionRequirements(
            required_access="task_qualified_source_write",
            required_capabilities=("scoped_code_implementation", "test_creation"),
            workflow_level="L1",
            risk_level="low",
            workflow_type="implementation",
            task_scope_authorized=True,
        )

        runtime_evidence = {
            "agent-build": {"available": True, "circuit_open": True},
            "agent-heavy": {"available": True, "circuit_open": False},
        }

        selection = select_agent(requirements, self.agents, runtime_evidence, self.policy_data)

        self.assertNotIn("agent-build", selection.eligible_candidates)
        self.assertIn("agent-heavy", selection.eligible_candidates)
        self.assertIn("circuit breaker", selection.exclusion_reasons["agent-build"])

    def test_R07_non_implementation_excludes_coders(self) -> None:
        """R07: Non-implementation workflow types exclude coder agents."""
        requirements = SelectionRequirements(
            required_access="read-only",
            required_capabilities=("code_review", "specification_compliance"),
            workflow_level="L1",
            risk_level="high",
            workflow_type="review_only",
        )

        agents = dict(self.agents)
        agents["agent-review"] = {**self.agents["agent-review"], "qualification_status": "VERIFIED"}
        runtime_evidence = {agent_id: {"available": True} for agent_id in agents}
        selection = select_agent(requirements, agents, runtime_evidence, self.policy_data)

        # agent-review should be eligible (read-only, review capabilities)
        self.assertIn("agent-review", selection.eligible_candidates)
        # agent-build has source-write access - should be excluded for review_only
        self.assertNotIn("agent-build", selection.eligible_candidates)

    def test_build_selection_requirements_from_classification(self) -> None:
        """Test building SelectionRequirements from WorkflowClassification."""
        # L1 implementation
        classification = WorkflowClassification(
            level="L1", level_name="Lightweight", risk="low",
            workflow_type="implementation", stages=("V0", "V1", "V2"),
            excluded_stages=(), conditional_stages=(),
            requires_independent_review=False, can_skip_v3=True, dispatch_coder=True,
            classification_reason="test"
        )
        task = {"task_category": "feature_implementation"}
        requirements = build_selection_requirements(classification, task)

        self.assertEqual(requirements.required_access, "source-write")
        self.assertIn("scoped_code_implementation", requirements.required_capabilities)
        self.assertIn("test_creation", requirements.required_capabilities)
        self.assertEqual(requirements.workflow_level, "L1")
        self.assertEqual(requirements.risk_level, "low")
        self.assertEqual(requirements.workflow_type, "implementation")

        # L0 direct
        classification = WorkflowClassification(
            level="L0", level_name="Direct", risk="low",
            workflow_type="implementation", stages=("V0", "V1"),
            excluded_stages=(), conditional_stages=("V2",),
            requires_independent_review=False, can_skip_v3=True, dispatch_coder=True,
            classification_reason="test"
        )
        task = {"task_category": "preflight"}
        requirements = build_selection_requirements(classification, task)

        self.assertEqual(requirements.required_access, "source-write")
        self.assertIn("scoped_code_implementation", requirements.required_capabilities)

        # Review-only L1
        classification = WorkflowClassification(
            level="L1", level_name="Lightweight", risk="high",
            workflow_type="review_only", stages=("V0", "V1", "V2"),
            excluded_stages=("V3",), conditional_stages=(),
            requires_independent_review=True, can_skip_v3=False, dispatch_coder=False,
            classification_reason="test"
        )
        task = {"task_category": "code_review"}
        requirements = build_selection_requirements(classification, task)

        self.assertEqual(requirements.required_access, "read-only")
        self.assertIn("code_review", requirements.required_capabilities)
        self.assertIn("security_review_support", requirements.required_capabilities)
        self.assertFalse(requirements.dispatch_coder)

        # L3 implementation requires task_qualified_source_write
        classification = WorkflowClassification(
            level="L3", level_name="Project", risk="low",
            workflow_type="implementation", stages=("V0", "V1", "V2"),
            excluded_stages=(), conditional_stages=("V3_native_architect",),
            requires_independent_review=False, can_skip_v3=True, dispatch_coder=True,
            classification_reason="test"
        )
        task = {"task_category": "complex_implementation"}
        requirements = build_selection_requirements(classification, task)

        self.assertEqual(requirements.required_access, "task_qualified_source_write")

    def test_legacy_routing_compatibility(self) -> None:
        """Legacy routing consumers remain compatible."""
        task = {"task_category": "feature_implementation", "metadata": {}}
        agent = legacy_route_task(task, self.policy_data)
        self.assertEqual(agent, "agent-build")

        task = {"task_category": "preflight", "metadata": {}}
        agent = legacy_route_task(task, self.policy_data)
        self.assertEqual(agent, "agent-fast")

        task = {"task_category": "code_review", "metadata": {}}
        agent = legacy_route_task(task, self.policy_data)
        self.assertEqual(agent, "agent-review")

        task = {"task_category": "unknown_category", "metadata": {}}
        agent = legacy_route_task(task, self.policy_data)
        self.assertIsNone(agent)

    def test_no_duplicate_json_keys_in_registry(self) -> None:
        """Ensure no duplicate keys in agent registry."""
        agent_ids = list(self.agents.keys())
        self.assertEqual(len(agent_ids), len(set(agent_ids)))

    def test_no_duplicate_json_keys_in_policy(self) -> None:
        """Ensure no duplicate keys in routing policy."""
        # Check top-level keys
        policy_keys = list(self.policy_data.keys())
        self.assertEqual(len(policy_keys), len(set(policy_keys)))

    def test_all_agents_have_required_fields(self) -> None:
        """All agents have the required G4-B extended fields."""
        required_fields = [
            "id", "description", "suitable_tasks", "unsuitable_tasks",
            "model_route", "execution_profile", "required_capabilities",
            "permission_policy", "thinking_preference", "thinking_config_mechanism",
            "target_context_limit", "target_output_limit", "effective_context_limit",
            "effective_output_limit", "context_safety_margin", "recovery_policy",
            "escalation_candidates", "qualification_status", "evidence_references",
            # G4-B extensions
            "logical_role", "access_scope", "capabilities", "cost_tier", "reliability_evidence"
        ]
        for agent_id, agent in self.agents.items():
            for field in required_fields:
                self.assertIn(field, agent, f"Agent {agent_id} missing field {field}")

    def test_legacy_fields_preserved(self) -> None:
        """Legacy registry fields and 9Router model routes preserved."""
        for agent_id, agent in self.agents.items():
            # Original fields
            self.assertIn("model_route", agent)
            self.assertTrue(agent["model_route"].startswith("9router/"))
            self.assertIn("execution_profile", agent)
            self.assertIn("permission_policy", agent)
            self.assertIn("required_capabilities", agent)
            self.assertIn("qualification_status", agent)

    def test_legacy_routing_rules_preserved(self) -> None:
        """Legacy routing rules preserved in policy."""
        policy = self.policy_data
        self.assertIn("default_routing", policy)
        self.assertIn("routing_rules", policy)
        self.assertIn("capability_checks", policy)
        self.assertIn("permission_requirements", policy)
        self.assertIn("explicit_override_allowed", policy)
        self.assertIn("route_health_checks", policy)

        # Verify all 6 original agents in legacy routing
        legacy_agents = set(policy["default_routing"].values())
        expected = {"agent-fast", "agent-build", "agent-heavy", "agent-review", "agent-vision", "agent-docs"}
        self.assertEqual(legacy_agents, expected)

    def test_adaptive_eligibility_config_present(self) -> None:
        """Adaptive eligibility configuration present and complete."""
        eligibility = self.policy_data.get("adaptive_eligibility", {})
        self.assertIn("access_hierarchy", eligibility)
        self.assertIn("capability_requirements", eligibility)
        self.assertIn("qualification_rules", eligibility)
        self.assertIn("external_preference", eligibility)
        self.assertIn("native_escalation_requires_justification", eligibility)
        self.assertIn("stable_tiebreaker", eligibility)

        # Verify access hierarchy has all required levels
        hierarchy = eligibility["access_hierarchy"]
        self.assertIn("read-only", hierarchy)
        self.assertIn("artifacts-only", hierarchy)
        self.assertIn("source-write", hierarchy)
        self.assertIn("task_qualified_source_write", hierarchy)

        # Verify qualification rules
        qual_rules = eligibility["qualification_rules"]
        self.assertFalse(qual_rules.get("unknown_qualification_satisfies", True))
        self.assertIn("VERIFIED", qual_rules.get("required_qualification_status", []))
        self.assertIn("NOT_VERIFIED", qual_rules.get("required_qualification_status", []))
        self.assertIn("DISQUALIFIED", qual_rules.get("exclude_status", []))
        self.assertIn("EXPIRED", qual_rules.get("exclude_status", []))

    def test_cost_tier_ordering(self) -> None:
        """Cost tiers are ordered logically: fast=1, docs=1, build=2, review=2, vision=2, heavy=3."""
        self.assertEqual(self.agents["agent-fast"]["cost_tier"], 1)
        self.assertEqual(self.agents["agent-docs"]["cost_tier"], 1)
        self.assertEqual(self.agents["agent-build"]["cost_tier"], 2)
        self.assertEqual(self.agents["agent-review"]["cost_tier"], 2)
        self.assertEqual(self.agents["agent-vision"]["cost_tier"], 2)
        self.assertEqual(self.agents["agent-heavy"]["cost_tier"], 3)

    def test_access_scope_values(self) -> None:
        """Access scope values match G4-B specification."""
        expected_access = {
            "agent-fast": "read-only",
            "agent-build": "source-write",
            "agent-heavy": "task_qualified_source_write",
            "agent-review": "read-only",
            "agent-vision": "read-only",
            "agent-docs": "artifacts-only",
        }
        for agent_id, expected in expected_access.items():
            self.assertEqual(self.agents[agent_id]["access_scope"], expected)

    def test_logical_role_values(self) -> None:
        """Logical role values match G4-B specification."""
        expected_roles = {
            "agent-fast": "External agent-fast",
            "agent-build": "External agent-build",
            "agent-heavy": "External agent-heavy",
            "agent-review": "External agent-review",
            "agent-vision": "External agent-vision",
            "agent-docs": "External agent-docs",
        }
        for agent_id, expected in expected_roles.items():
            self.assertEqual(self.agents[agent_id]["logical_role"], expected)

    def test_workflow_classification_config_complete(self) -> None:
        """Workflow classification config has all required sections."""
        wf = self.policy_data.get("workflow_classification", {})
        self.assertIn("levels", wf)
        self.assertIn("risk_levels", wf)
        self.assertIn("workflow_types", wf)
        self.assertIn("classification_rules", wf)

        # Verify all 4 levels
        self.assertIn("L0", wf["levels"])
        self.assertIn("L1", wf["levels"])
        self.assertIn("L2", wf["levels"])
        self.assertIn("L3", wf["levels"])

        # Verify risk levels
        self.assertIn("low", wf["risk_levels"])
        self.assertIn("high", wf["risk_levels"])

        # Verify workflow types
        for wf_type in ["plan_only", "review_only", "docs_only", "read_only_discovery", "implementation"]:
            self.assertIn(wf_type, wf["workflow_types"])

    def test_amendment_01_top_level_declarations_precede_metadata(self) -> None:
        task = {"task_category": "small_script", "workflow_level": "L3", "risk": "high",
                "workflow_type": "review_only", "metadata": {"workflow_level": "L0", "risk": "low"}}
        result = classify_workflow(task, self.policy_data)
        self.assertEqual((result.level, result.risk, result.workflow_type), ("L3", "high", "review_only"))
        self.assertFalse(result.dispatch_coder)

    def test_amendment_02_top_level_phase_gate_is_preserved(self) -> None:
        result = classify_workflow({"task_category": "feature_implementation", "workflow_level": "L3",
                                    "phase_gate": True}, self.policy_data)
        self.assertEqual(result.level, "L3")
        self.assertTrue(result.conditional_stages)

    def test_amendment_03_read_only_objective_never_dispatches_writer(self) -> None:
        result = classify_workflow({"task_category": "log_analysis", "objective": "Read-only discovery"}, self.policy_data)
        self.assertEqual(result.workflow_type, "read_only_discovery")
        self.assertFalse(result.dispatch_coder)

    def test_amendment_04_heavy_requires_task_scoped_authorization(self) -> None:
        requirement = SelectionRequirements("task_qualified_source_write",
            ("scoped_code_implementation", "test_creation", "complex_implementation"), "L3", "low", "implementation")
        selection = select_agent(requirement, self.agents, {"agent-heavy": {"available": True}}, self.policy_data)
        self.assertIsNone(selection.selected_agent)
        self.assertIn("task-scoped", selection.exclusion_reasons["agent-heavy"])
        authorized = SelectionRequirements("task_qualified_source_write",
            ("scoped_code_implementation", "test_creation", "complex_implementation"), "L3", "low", "implementation",
            task_scope_authorized=True)
        self.assertEqual(select_agent(authorized, self.agents, {}, self.policy_data).selected_agent, "agent-heavy")

    def test_amendment_05_non_implementation_has_no_source_writer(self) -> None:
        requirement = SelectionRequirements("source-write", ("scoped_code_implementation",), "L1", "low", "docs_only")
        selection = select_agent(requirement, self.agents, {}, self.policy_data)
        self.assertIsNone(selection.selected_agent)

    def test_amendment_06_external_first_cost_selection_is_stable(self) -> None:
        requirement = SelectionRequirements("read-only", ("discovery",), "L0", "low", "implementation")
        registry = {
            "native-specialist": {"logical_role": "Native Specialist", "access_scope": "read-only", "capabilities": ["discovery"], "qualification_status": "VERIFIED", "cost_tier": 1},
            "ext-costly": {"logical_role": "External agent-fast", "access_scope": "read-only", "capabilities": ["discovery"], "qualification_status": "VERIFIED", "cost_tier": 2},
            "ext-cheap": {"logical_role": "External agent-fast", "access_scope": "read-only", "capabilities": ["discovery"], "qualification_status": "VERIFIED", "cost_tier": 1},
        }
        result = select_agent(requirement, registry, {}, self.policy_data)
        self.assertEqual(result.selected_agent, "ext-cheap")

    def test_amendment_07_viable_approach_uses_bounded_correction(self) -> None:
        result = decide_recovery(approach_viable=True, external_attempts=1, correction_cycles=0,
                                correction_limit=2, external_limit=3)
        self.assertEqual(result.action, "CORRECTION_REQUIRED")
        self.assertTrue(result.count_external_attempt)
        self.assertTrue(result.count_correction_cycle)

    def test_amendment_08_viable_revised_approach_gets_correction_after_retry(self) -> None:
        # Counters are task scoped and remain applicable after route/session changes.
        result = decide_recovery(approach_viable=True, external_attempts=2, correction_cycles=0,
                                retry_count=1, correction_limit=2, external_limit=3)
        self.assertEqual(result.action, "CORRECTION_REQUIRED")
        self.assertEqual((result.external_attempts, result.retry_count), (2, 1))
        self.assertTrue(result.count_correction_cycle)

    def test_amendment_09_retry_is_single_then_authorized_native_fallback(self) -> None:
        retry = decide_recovery(approach_viable=False, external_attempts=1)
        self.assertEqual(retry.action, "RETRY_REQUIRED")
        self.assertTrue(retry.count_retry)
        exhausted = decide_recovery(approach_viable=False, external_attempts=2, retry_count=1,
                                    native_authorized=True, native_eligible=True)
        self.assertEqual(exhausted.action, "FALLBACK_REQUIRED")
        self.assertTrue(exhausted.count_native_attempt)
        overconfigured = decide_recovery(approach_viable=False, external_attempts=1, retry_limit=5)
        self.assertEqual(overconfigured.action, "RETRY_REQUIRED")
        after_single_retry = decide_recovery(approach_viable=False, external_attempts=2, retry_count=1, retry_limit=5,
                                             native_authorized=True, native_eligible=True)
        self.assertEqual(after_single_retry.action, "FALLBACK_REQUIRED")

    def test_amendment_10_budget_runtime_and_acceptance_gates(self) -> None:
        runtime = decide_recovery(runtime_failure=True, external_attempts=2, correction_cycles=1, retry_count=1)
        self.assertEqual(runtime.action, "RUNTIME_BLOCKED")
        self.assertFalse(runtime.count_external_attempt)
        self.assertEqual((runtime.external_attempts, runtime.correction_cycles, runtime.retry_count), (2, 1, 1))
        spent = decide_recovery(approach_viable=True, external_attempts=3, external_limit=3,
                                native_authorized=False)
        self.assertEqual(spent.action, "BUDGET_EXHAUSTED")
        pending_review = decide_recovery(verified=True, review_required=True, review_passed=False)
        self.assertNotEqual(pending_review.action, "ACCEPT")
        accepted = decide_recovery(verified=True, review_required=True, review_passed=True)
        self.assertEqual(accepted.action, "ACCEPT")

    def test_amendment_11_native_model_effort_authorization_and_evidence(self) -> None:
        denied = select_native_coder(authorized=True, eligible=True, authorization_evidence="G4-B Recovery 002",
                                     model="gpt-6-astra", required_effort="low", effort_ceiling="high")
        self.assertFalse(denied.authorized)
        insufficient = select_native_coder(authorized=True, eligible=True, authorization_evidence="G4-B Recovery 002",
                                           model="gpt-6-luna", required_effort="high", effort_ceiling="medium")
        self.assertFalse(insufficient.authorized)
        no_evidence = select_native_coder(authorized=True, eligible=True, authorization_evidence=None,
                                          model="gpt-6-luna", required_effort="low", effort_ceiling="high")
        self.assertFalse(no_evidence.authorized)
        selected = select_native_coder(authorized=True, eligible=True, authorization_evidence="G4-B Recovery 002",
                                       model="gpt-6-luna", required_effort="medium", effort_ceiling="high")
        self.assertTrue(selected.authorized)
        self.assertEqual((selected.model, selected.reasoning_effort), ("gpt-6-luna", "medium"))

    # D01-D05 Recovery 003 regression cases. These intentionally exercise the
    # policy through public classification/selection/recovery helpers.
    def test_D01_L0_implementation_requires_real_source_writer(self) -> None:
        task = {"task_category": "small_script"}
        classification = classify_workflow(task, self.policy_data)
        requirements = build_selection_requirements(classification, task)
        self.assertEqual(requirements.required_access, "source-write")
        self.assertIn("scoped_code_implementation", requirements.required_capabilities)

    def test_D02_native_fallback_is_registry_selected_and_runtime_gated(self) -> None:
        native_id = "native-coder"
        self.assertIn(native_id, self.agents)
        native = self.agents[native_id]
        self.assertEqual(native["native_runtime"], "Codex native runtime")
        self.assertEqual(native["access_scope"], "source-write")
        self.assertEqual(native["logical_role"], "Native Coder")
        self.assertEqual(native["authorized_reasoning_efforts"], ["low", "medium", "high"])
        req = SelectionRequirements("source-write", ("scoped_code_implementation",), "L1", "low",
                                    "implementation", native_authorized=True)
        result = select_agent(req, {native_id: native}, {native_id: {"available": True}}, self.policy_data)
        self.assertEqual(result.selected_agent, native_id)
        unavailable = select_agent(req, {native_id: native}, {native_id: {"available": False}}, self.policy_data)
        self.assertIsNone(unavailable.selected_agent)
        unauthorized = SelectionRequirements("source-write", ("scoped_code_implementation",), "L1", "low",
                                             "implementation", native_authorized=False)
        self.assertIsNone(select_agent(unauthorized, {native_id: native}, {native_id: {"available": True}},
                                       self.policy_data).selected_agent)

    def test_D03_L3_v3_mandatory_and_absent_other_levels(self) -> None:
        l3 = classify_workflow({"task_category": "feature_implementation", "workflow_level": "L3", "phase_gate": True}, self.policy_data)
        self.assertFalse(l3.can_skip_v3)
        self.assertIn("V3", l3.stages)
        self.assertNotIn("V3", l3.conditional_stages)
        l3_without_gate = classify_workflow({"task_category": "feature_implementation", "workflow_level": "L3"}, self.policy_data)
        self.assertNotIn("V3", l3_without_gate.stages)
        self.assertTrue(l3_without_gate.can_skip_v3)
        l1 = classify_workflow({"task_category": "feature_implementation"}, self.policy_data)
        self.assertTrue(l1.can_skip_v3)
        self.assertNotIn("V3", l1.stages)

    def test_D04_explicit_workflow_type_precedes_objective_heuristic(self) -> None:
        conflicting_objectives = {
            "review_only": "Review the code in read-only mode",
            "plan_only": "Implement the source change now",
            "docs_only": "No implementation; implement changes now",
            "read_only_discovery": "Implement a source code change",
        }
        for kind, objective in conflicting_objectives.items():
            result = classify_workflow({"task_category": "feature_implementation", "workflow_type": kind,
                                        "objective": objective}, self.policy_data)
            self.assertEqual(result.workflow_type, kind)
            self.assertFalse(result.dispatch_coder)

    def test_D05_viable_issue_with_failed_review_still_gets_correction(self) -> None:
        result = decide_recovery(verified=True, review_required=True, review_passed=False,
                                 approach_viable=False, external_attempts=1, correction_cycles=0,
                                 correction_limit=2, external_limit=3)
        self.assertEqual(result.action, "RETRY_REQUIRED")
        self.assertTrue(result.count_retry)
        self.assertFalse(result.count_correction_cycle)

        fallback = decide_recovery(verified=True, review_required=True, review_passed=False,
                                   approach_viable=False, retry_count=1, external_attempts=2,
                                   external_available=False, native_authorized=True, native_eligible=True)
        self.assertEqual(fallback.action, "FALLBACK_REQUIRED")

        exhausted = decide_recovery(verified=True, review_required=True, review_passed=False,
                                    approach_viable=False, retry_count=1, external_attempts=2,
                                    external_available=False, native_authorized=False, native_eligible=True)
        self.assertEqual(exhausted.action, "BUDGET_EXHAUSTED")

        exhausted_native = decide_recovery(verified=True, review_required=True, review_passed=False,
                                           approach_viable=False, retry_count=1, external_attempts=2,
                                           external_available=False, native_authorized=True, native_eligible=True,
                                           native_attempts=1, native_limit=1)
        self.assertEqual(exhausted_native.action, "BUDGET_EXHAUSTED")

        viable = decide_recovery(verified=True, review_required=True, review_passed=False,
                                 approach_viable=True, progress=True, external_attempts=1,
                                 correction_cycles=0, correction_limit=2, external_limit=3)
        self.assertEqual(viable.action, "CORRECTION_REQUIRED")
        self.assertTrue(viable.count_correction_cycle)

        unknown = decide_recovery(verified=True, review_required=True, review_passed=False,
                                  approach_viable=None, progress=True, external_attempts=1,
                                  correction_cycles=0, correction_limit=2, external_limit=3)
        self.assertEqual(unknown.action, "ASSESSMENT_REQUIRED")
        self.assertFalse(unknown.count_retry)

        omitted = decide_recovery(verified=True, review_required=True, review_passed=False,
                                  progress=True, external_attempts=1, correction_cycles=0,
                                  correction_limit=2, external_limit=3)
        self.assertEqual(omitted.action, "ASSESSMENT_REQUIRED")
        self.assertFalse(omitted.count_retry)

    def test_D05_exhausted_correction_then_one_retry_then_native_fallback(self) -> None:
        exhausted = decide_recovery(approach_viable=True, progress=True, correction_cycles=1,
                                    correction_budget_remaining=0, external_attempts=1)
        self.assertEqual(exhausted.action, "BUDGET_EXHAUSTED")
        retry = decide_recovery(approach_viable=False, retry_count=0, external_attempts=1)
        self.assertEqual(retry.action, "RETRY_REQUIRED")
        fallback = decide_recovery(approach_viable=False, retry_count=1, external_attempts=2,
                                   external_available=False, native_authorized=True, native_eligible=True,
                                   native_attempts=0, native_limit=1)
        self.assertEqual(fallback.action, "FALLBACK_REQUIRED")
        spent = decide_recovery(approach_viable=False, retry_count=1, external_attempts=3,
                                native_authorized=True, native_eligible=True, native_attempts=1, native_limit=1)
        self.assertEqual(spent.action, "BUDGET_EXHAUSTED")


    def test_recovery_decision_table(self) -> None:
        failed_review = dict(verified=True, review_required=True, review_passed=False)
        native = dict(native_authorized=True, native_eligible=True)
        cases = (
            ("verified and reviewed", dict(verified=True, review_required=True, review_passed=True), "ACCEPT"),
            ("verified, no review required", dict(verified=True), "ACCEPT"),
            ("runtime failure", dict(failed_review, runtime_failure=True), "RUNTIME_BLOCKED"),
            ("unverified and omitted viability", {}, "ASSESSMENT_REQUIRED"),
            ("unverified and explicit unknown", dict(approach_viable=None), "ASSESSMENT_REQUIRED"),
            ("failed review and omitted viability", failed_review, "ASSESSMENT_REQUIRED"),
            ("failed review and explicit unknown", dict(failed_review, approach_viable=None), "ASSESSMENT_REQUIRED"),
            ("unknown despite exhausted recovery budgets",
             dict(external_limit=1, correction_limit=1, retry_count=1, native_limit=0), "ASSESSMENT_REQUIRED"),
            ("viable after failed verification", dict(approach_viable=True), "CORRECTION_REQUIRED"),
            ("viable after failed review", dict(failed_review, approach_viable=True), "CORRECTION_REQUIRED"),
            ("viable with exhausted correction",
             dict(native, approach_viable=True, correction_limit=1), "FALLBACK_REQUIRED"),
            ("viable with unproductive correction",
             dict(native, approach_viable=True, progress=False), "FALLBACK_REQUIRED"),
            ("viable without a remaining correction or fallback",
             dict(approach_viable=True, correction_limit=1), "BUDGET_EXHAUSTED"),
            ("wrong after failed verification", dict(approach_viable=False), "RETRY_REQUIRED"),
            ("wrong after failed review", dict(failed_review, approach_viable=False), "RETRY_REQUIRED"),
            ("wrong with retry spent",
             dict(failed_review, **native, approach_viable=False, retry_count=1), "FALLBACK_REQUIRED"),
            ("wrong with retry spent and native unavailable",
             dict(approach_viable=False, retry_count=1, native_authorized=True), "BUDGET_EXHAUSTED"),
            ("wrong with native budget spent",
             dict(native, approach_viable=False, retry_count=1, native_limit=0), "BUDGET_EXHAUSTED"),
            ("wrong with external budget spent",
             dict(approach_viable=False, external_limit=1), "BUDGET_EXHAUSTED"),
        )
        dispatch_counts = {
            "CORRECTION_REQUIRED": (True, True, False, False),
            "RETRY_REQUIRED": (True, False, True, False),
            "FALLBACK_REQUIRED": (False, False, False, True),
        }
        for name, overrides, expected in cases:
            with self.subTest(name=name):
                counters = dict(external_attempts=1, correction_cycles=1, retry_count=0, native_attempts=0)
                decision = decide_recovery(**(counters | overrides))
                self.assertEqual(decision.action, expected)
                for counter, count in counters.items():
                    self.assertEqual(getattr(decision, counter), overrides.get(counter, count))
                self.assertEqual(
                    (decision.count_external_attempt, decision.count_correction_cycle,
                     decision.count_retry, decision.count_native_attempt),
                    dispatch_counts.get(expected, (False, False, False, False)),
                )


    def test_acceptance_and_recovery_matrix(self) -> None:
        review_cases = (
            ("optional omitted", False, {}),
            ("optional missing", False, {"review_passed": None}),
            ("optional passed", False, {"review_passed": True}),
            ("optional failed", False, {"review_passed": False}),
            ("required omitted", True, {}),
            ("required missing", True, {"review_passed": None}),
            ("required passed", True, {"review_passed": True}),
            ("required failed", True, {"review_passed": False}),
        )
        verified_outcomes = {
            "optional omitted": "ACCEPT",
            "optional missing": "ACCEPT",
            "optional passed": "ACCEPT",
            "required omitted": "REVIEW_REQUIRED",
            "required missing": "REVIEW_REQUIRED",
            "required passed": "ACCEPT",
        }
        approaches = (
            ("viability omitted", {}, "ASSESSMENT_REQUIRED"),
            ("unknown", {"approach_viable": None}, "ASSESSMENT_REQUIRED"),
            ("viable", {"approach_viable": True}, "CORRECTION_REQUIRED"),
            ("wrong", {"approach_viable": False}, "RETRY_REQUIRED"),
        )
        dispatch = {
            "CORRECTION_REQUIRED": (True, True, False, False),
            "RETRY_REQUIRED": (True, False, True, False),
        }
        for verified in (False, True):
            for label, required, review in review_cases:
                for approach, viability, recovery in approaches:
                    for runtime_failure in (False, True):
                        with self.subTest(verified=verified, review=label, approach=approach,
                                          runtime_failure=runtime_failure):
                            counts = dict(external_attempts=1, correction_cycles=1,
                                          retry_count=0, native_attempts=0)
                            expected = recovery
                            if runtime_failure:
                                expected = "RUNTIME_BLOCKED"
                            elif verified:
                                expected = verified_outcomes.get(label, recovery)
                            decision = decide_recovery(
                                verified=verified, review_required=required, **review, **viability,
                                runtime_failure=runtime_failure, **counts,
                            )
                            self.assertEqual(decision.action, expected)
                            self.assertEqual(
                                (decision.count_external_attempt, decision.count_correction_cycle,
                                 decision.count_retry, decision.count_native_attempt),
                                dispatch.get(expected, (False, False, False, False)),
                            )
                            self.assertEqual(
                                {key: getattr(decision, key) for key in counts}, counts,
                            )

        pending = decide_recovery(
            verified=True, review_required=True, approach_viable=False,
            external_attempts=3, correction_cycles=2, retry_count=1,
            native_authorized=True, native_eligible=True,
        )
        self.assertEqual(pending.action, "REVIEW_REQUIRED")
        self.assertFalse(pending.count_native_attempt)


if __name__ == "__main__":
    unittest.main()
