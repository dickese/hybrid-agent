# G4 Adaptive Capability Routing Implementation Plan

Build on the existing Augani-backed Hybrid Agent. Use the [architecture handoff](../G4_RECONCILIATION_HANDOFF.md) for dispositions and recovery rules. This plan defines the phase contracts and acceptance gates. Keep the accepted G3 fixture, runtime, durable history, and existing user changes.

## Workflows and routing

| Level | Default implementation stages |
|---|---|
| L0 Direct | Interpret, code, verify, accept. Add independent review when required by risk. |
| L1 Lightweight | Short plan, targeted discovery as needed, code, verify, conditional review, accept. |
| L2 Standard | Plan, relevant discovery, delegate, implement, verify, independently review, accept. Use native architecture or review when complexity or risk warrants it. |
| L3 Project | Master plan, phase breakdown, dependency-aware execution, checkpoints, phase acceptance and final acceptance. Select L0–L2 per subtask as appropriate. |

Preserve explicit risk, access and phase gates at every level. Plan-only, discovery-only, review-only and docs-only use their applicable stages and never select a source Coder. Prefer agent-fast for discovery, agent-build for ordinary code, agent-build or agent-heavy for complex code, agent-review for routine review, agent-vision for visual analysis, and agent-docs for documentation. Prefer Native Architect for complex architecture, Native Reviewer for critical review, and Native Specialist for discovery or modality gaps. Prefer the current Coder for localized corrections and record any replacement reason. Use Native Coder for authorized remaining-scope fallback.

Before dispatch check required runtime and route, access, essential tools, writer ownership and authorization. Reuse valid evidence. Qualify capabilities and test stronger controls when their absence materially affects safety or the task. Report what access and controls the runtime actually provides.

## Phase contracts

| Phase / Augani item | Status | Deliverable and exit gate |
|---|---|---|
| G4-A / item-001 | Accepted | Preserve the accepted component and ownership reconciliation. This amendment updates its documentation. |
| G4-B / item-002 | Accepted and reconciled | Pure workflow, eligibility, native effort and recovery decisions in the four authorized paths. Legacy loader, deterministic checks and independent review passed. |
| G4-C / item-003 | Pending, next eligible | Coordinate conditional stages, dependencies, checkpoints and compact task and result handoffs using Augani and Codex lifecycle. Preserve accepted work, support safe continuation, revised direction and remaining-scope fallback. Invalidate evidence tied to changed inputs. Use fake workers where real execution lacks authorization. Verify L0–L3, non-implementation objectives, dependency gating and restart preservation. |
| G4-D / item-004 | Pending | Reuse managed access, existing writer coordination, bounded Docker and 9Router readiness and recovery, and executor policy integrity. Verify cross-alias ownership, previous worker cessation and supported timeout and cancellation. Preserve durable External correction and retry counts and separate Native authorization. Verify required credential, host and Git protections and stronger isolation on routes that need it. |
| G4-E / item-005 | Pending | Demonstrate representative L0–L3 and objective-only flows, External success, correction, one retry, retry failure or correction exhaustion followed by fallback, runtime recovery, budget exhaustion, native limits, progress preservation, workspace coordination and risk-based review. Run compatibility regression and exercise new live capabilities only within authorization. |

## Task and result contracts

Include task ID, objective, project workspace, relevant context, implementation scope, constraints, acceptance criteria, verification commands, dependencies and budget. Allow ordinary authorized coding, discovery, debugging and verification within managed permissions. Treat expected files as advisory unless the task marks them binding. The worker returns status, summary, actual changed files, test results, remaining issues and blockers.

For correction send the viable approach, failed criteria, localized defects, behavior to preserve and remaining correction budget. Resume the current session when supported and safe. For the single approach-changing retry send why the approach failed, revised direction, reusable parts, constraints, criteria and remaining retry capacity. Use a fresh session only when justified. Native fallback receives the original objective, remaining scope, candidate, accepted components, failures and approved model, effort and budget.

## G4-B Recovery 002 contract

For Recovery 002 this section supersedes the isolated output and independent CLI parity dispatch instructions in the archived native recovery task. Keep its historical contents and evidence intact. Reuse candidate 003 and the prepared verification tree if accessible under current managed permissions. Keep candidate inputs, canonical baseline, user edits and durable evidence protected.

- Native Coder with gpt-6-luna at high reasoning. One additional coding invocation, at most one internal correction cycle, an owner-approved monitored 900-second deadline and zero automatic retries.
- Binding paths are config/agent-registry.json, config/routing-policy.json, bridge/adaptive_routing.py and tests/test_adaptive_routing.py. At most four implementation files may change. Use trusted workspace development and verify actual changes before integration.
- Monitor elapsed time and native agent status. At the deadline, request interruption and send no further coding or correction instructions. Track final status. Hold writer handoff and integration while execution remains active or uncertain.
- Preserve the viable candidate logic. Fix explicit workflow level, risk, objective and phase-gate precedence, eligibility and access compatibility, cost-aware selection, native model and authorized effort, and budget-aware correction, retry, fallback and runtime decisions. Keep these pure decisions. Support task-scoped heavy authorization and prevent source-writer selection for non-implementation objectives.
- External development stays at 3/3. Keep the three rejected jobs and prior native invocation and usage unchanged.

### Native runtime inspection

The active Codex collaboration interface exposes spawn, messaging, follow-up, status, waiting and interruption. Its model override supports gpt-6-luna with high effort using a fresh task context. The read-only context reader exercised agent creation and result collection separately from Recovery 002. No coding invocation or model smoke test was run.

Subagents share the managed workspace and execution tools. The spawn interface exposes neither a filesystem override nor a per-agent working-directory parameter. Worker tools can address the prepared tree explicitly, subject to actual managed permissions. Administer the four-file scope through the task contract and inspect actual changes. Credential and host protections depend on the managed runtime.

The native spawn interface exposes no execution timeout or per-agent token or cost meter. Its wait timeout bounds the caller’s wait. Interrupt requests cessation without guaranteeing immediate or descendant termination. The owner approved this monitored control for Recovery 002, including the possibility of a duration above 900 seconds. Keep the earlier capability-blocked verdict as historical evidence.

Recovery 002 consumed its sole coding invocation. Codex requested interruption at the monitored deadline and observed the agent in the interrupted state. Its candidate passed the legacy loader, 24 compatibility tests, 51 adaptive tests, all seven original probes and exact four-file replay. Additional probes and independent review rejected it on L0 writer routing, native registry coverage, mandatory phase gates, explicit objective precedence, and recovery after a fundamentally wrong approach. The candidate and evidence are preserved in the existing native recovery evidence directory. No integration or durable plan transition occurred.

### Acceptance evidence

| IDs | Mandatory evidence |
|---|---|
| R01–R05, R07–R08 | All 40 prior adaptive cases, seven independent routing probes, and explicit coverage of workflow levels, preserved risk and gates, objective restrictions, capability and access, and native eligibility, effort and budget. Identify any assertion changed under a superseded owner requirement and document its replacement. |
| V05 and recovery cases | Test localized correction and preservation of the viable approach, one wrong-approach retry, fallback after retry failure, bounded correction after a viable retry, correction exhaustion, unchanged retry allowance on runtime failure, unchanged limits after agent or route changes, exhausted Native authorization and no Coder on non-implementation objectives. |
| C01–C02 | Actual legacy config loader and all 24 Windows compatibility tests. Preserve existing integrations and executor policy integrity. |
| V01–V04, V06 | Inspect actual scope, syntax, replay and deterministic results. Require an independent review after deterministic checks for G4-B. Only Codex accepts after all mandatory checks pass. |
| R06, W01–W05 | C–E evidence covers remaining-scope handoff, ownership and previous writer cessation, managed boundaries and any required isolation, user baseline and Git safety, and cancellation or crash recovery. |

### G4-B closeout

Direct Correction 006 at revision `bdb618d484359873986737dfaf39a9f29e2b64ac` passed the 128-case decision matrix, 59 adaptive tests, 24 compatibility tests, seven original probes, D01–D05, legacy loading, exact four-file replay and independent review. The canonical files match the accepted candidate and passed post-integration verification. [Acceptance and integration evidence](../.runtime/poc-g4/native-recovery/direct-006.json)

The owner-authorized maintenance operation backed up the durable plan and marked `item-002` done using pinned Augani `read_plan()` and `save_plan()` under the existing repository lock. Plan status, checkpoint and the dashboard read model verified two done items and three pending. The checkpoint names `item-003` next, and the overall plan remains incomplete. Job IDs, the three rejected verdicts, the executor allowlist and the 3/3 attempts remain unchanged. [Reconciliation evidence](../.runtime/poc-g4/native-recovery/plan-reconciliation-006/reconciliation.json)

G4-C and G4-D must support genuine Native Subagent and direct Orchestrator completion evidence in the existing durable plan lifecycle. Preserve External job history and attempt accounting when recording those completions. G4-C remains pending and has not started.

## G4-D runtime and accounting details

Reuse existing startup and recovery for Docker, Augani and externally managed or optionally launched 9Router. Prevent duplicate startup and bound readiness checks. Verify the required route from the actual worker environment when reachability is unverified. Preserve attempts on pre-dispatch infrastructure failure. Keep secrets out of logs and evidence.

Keep the executor policy integrity repair. Retry limits must remain valid across pool changes and agent, route or session switches. Preserve concurrency safety and durable history, and fail closed if a mandatory limit is missing. Qualification and runtime recovery do not create extra implementation attempts. Observe and record actual invocations, time and token usage where supported. Report enforcement and metering limits.

Use hard budget limits where supported. Use monitored deadlines and native cancellation when risk and authorization permit. Report hard enforcement, monitored controls, and unsupported guarantees distinctly. Preserve stronger requirements for tasks that explicitly need them. Use existing lifecycle tools for deadline monitoring and interruption.

Dedicated isolation remains conditional. Preserve the legacy Windows helper ACL failure and restricted-token write and denied-read limitations, successful standalone MXC probes, corrected SYSTEMROOT probe and passed complete verification tree. Recovery 001 encountered missing SYSTEMROOT before implementation. Shared profile and shared overrides diagnostics left effective managed configuration and model-driven shell-policy parity unresolved. Consider only for routes requiring verified isolation. Begin with the existing artifacts and capabilities if that work becomes necessary.

## Historical intake checkpoint

G4-A began on master at accepted G3 commit 9dc7dba299d1d66a5572a863a618ed9c8f106341 with no tracked or staged edits. The pre-existing untracked files were G4_RECONCILIATION_HANDOFF.md, check_env.py and poc/g3_plan_new.md. No local G4 plan or job state existed at intake. The Windows bridge ledger had one terminal run and no pending or running runs. Both existing lock files opened exclusively during a read-only check. Five G2/G3 jobs were terminal and the running G3 container held its service and dashboard processes. The targeted host check found Codex and no matching External writer. These observations apply to that checkpoint. A read-only context reader found the G3 adapter and offline fixtures and Codex checked bootstrap and ownership details. No External inference ran in that reconciliation.
