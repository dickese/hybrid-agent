# G4 Architecture Reconciliation Handoff

The owner’s Simplified Hybrid Agent Runtime and Fault-Tolerant Orchestration amendment governs G4. [The G4 plan](handoff/G4_PLAN.md) remains the phase and acceptance contract. G0–G3 and G4-A retain their acceptance. G4-B is accepted and marked done in the durable plan. G4-C is the next eligible phase. G4-C through G4-E remain pending.

## Architecture dispositions

| Disposition | Requirement |
|---|---|
| RETAINED | Codex classifies tasks, selects and coordinates agents, owns recovery decisions and accepts results. Workers decide how to execute within their task contract. |
| RETAINED | External execution uses the existing Augani CLI Bridge, OpenCode and 9Router. Preserve all six routes, plan and job lifecycle, dependencies, events, dashboard, deterministic verification, complete-file delivery, compatibility and executor policy integrity. |
| RETAINED | One authorized implementation writer per canonical working tree. Reuse existing coordination. Confirm the previous writer has ceased, preserve its work and identify the remaining scope before handing over. Read-only work can use stable inputs concurrently. |
| SIMPLIFIED | Use Codex native subagents for Native Architect, Coder, Correction, Reviewer and Specialist when their capabilities fit. Codex owns their lifecycle and records actual native results through existing evidence and supported durable reconciliation. Augani owns External jobs and durable plan state. |
| SIMPLIFIED | Use managed workspace access for authorized ordinary development, including source discovery, related edits, shell, builds and tests. Expected files are advisory unless explicitly binding. Workers explain additional related edits. Major architectural or business-scope changes, unrelated work and destructive operations require Orchestrator approval. |
| SIMPLIFIED | L0–L3 select only the necessary stages. Risk is independent of workflow level. Use deterministic verification before independent review and require appropriately strong review for critical logic, security, permissions, state integrity and architecture. |
| SIMPLIFIED | Apply runtime-aware budgets. Use hard limits where supported. Use monitored deadlines and native interruption when the owner and task risk permit. Record enforced, monitored and unsupported controls explicitly. |
| MADE CONDITIONAL | Qualify a capability when missing evidence materially affects execution or safety. Use stronger preflight, staging, complete-file delivery or isolation when justified by risk, trust, sensitive data or an explicit requirement. |
| SUPERSEDED | Universal per-file prevention, universal qualification and the independent codex exec configuration-parity gate for G4-B. |
| DEFERRED | Managed configuration and live shell-policy parity for execution routes requiring verified dedicated isolation. Retain the historical probes for conditional G4-D work. |

Use low-cost eligible External routes where practical. Consider objective, capability, access, complexity, risk, cost, availability, relevant track record and remaining budget. Record the choice and reason. Native Coder and Native Correction use gpt-6-luna at the lowest sufficient authorized low, medium or high effort. G4-B Recovery 002 explicitly authorizes high.

The task scope and the runtime filesystem boundary are separate. Keep managed controls, credentials, unrelated host files and workspaces, user changes, durable state and protected Git metadata protected. After execution, inspect changed files and verify scope. Only verified runtime enforcement supports a preventive isolation claim. G4-B retains its strict four-path scope under trusted workspace development.

## Recovery decisions

| Decision | Criteria |
|---|---|
| ACCEPT | Mandatory verification and any required independent review pass. |
| CORRECTION_REQUIRED | The External approach is viable and localized fixes remain. Prefer safe session continuation, describe the failed criteria and preserve passing work. Use a configurable limit, normally up to two cycles within the task’s total budget. Stop when progress stalls. |
| RETRY_REQUIRED | The approach is fundamentally wrong and the task has capacity for its single approach-changing External retry. Supply the corrected direction, reusable parts, mandatory constraints and criteria. |
| FALLBACK_REQUIRED | The one approach-changing retry failed, corrections are exhausted or unproductive, required External capability is unavailable, or further authorized External execution is unlikely to succeed. Pass only the remaining scope to an eligible, authorized Native Coder. A viable revised approach may receive bounded local correction. |
| RUNTIME_BLOCKED | Runtime, connectivity, permission or delivery failure requires bounded recovery via existing mechanisms. Pre-dispatch failure preserves implementation counters. Preserve actual invocations and observed usage when a failure occurs after dispatch. |
| BUDGET_EXHAUSTED | The required next action has no remaining authorization. Agent, model route and session changes preserve all counters. |

Keep one Augani-backed execution history. Distinguish initial External work, External correction, the one approach-changing retry, Native fallback and correction, and runtime recovery. Report hard controls, cooperative constraints, observed usage and unavailable metering separately. A positive review cannot override a mandatory deterministic failure.

On a monitored deadline, request interruption, stop sending implementation or correction instructions, and track the resulting status. Hold writer handoff and integration while execution is active or uncertain. Escalate to stronger controls when a task requires them. Reuse the selected runtime’s lifecycle controls.

## G4-B handoff

Candidate 003 passed complete-file delivery, scope, exact replay, the legacy loader and 24 Windows compatibility tests. Its adaptive suite passed 24/40 and its independent probes passed 3/7. The three rejected External jobs and the 3/3 budget stand. Candidate 003 was preserved without integration.

Recovery 001 failed before implementation. Its rejection records the original environment error, actual invocation, elapsed time and usage. Preserve the legacy Windows sandbox failure, passing standalone MXC and SYSTEMROOT probes, passing verification tree, failed shared-profile and shared-overrides parity diagnostics, and unverified live parity. Those records remain conditional G4-D evidence.

Recovery 002 used its single coding allocation under the owner-approved monitored 900-second deadline. Preserve that rejection and the subsequent correction records. Direct Correction 006 passed deterministic verification and independent review, was integrated, and is preserved at source revision `bdb618d484359873986737dfaf39a9f29e2b64ac`. The owner-authorized reconciliation marked `g4/item-002` done using the pinned Augani plan reader and saver under the existing repository lock. The three rejected External jobs and the 3/3 attempt history remain intact. [Acceptance evidence](.runtime/poc-g4/native-recovery/direct-006.json) · [Reconciliation record](.runtime/poc-g4/native-recovery/plan-reconciliation-006/reconciliation.json)

## G4-C handoff

Begin at `g4/item-003` when phase execution is authorized. Reuse the accepted G4-B routing and recovery decisions to coordinate conditional stages, dependencies and remaining-scope handoffs through the existing Augani plan and Codex lifecycle. Carry into G4-C and G4-D the requirement to record genuine Native Subagent and direct Orchestrator completions in the durable plan lifecycle without relying on an External job record. This reconciliation used one-time maintenance because the pinned runtime’s normal acceptance command requires a job review.
