# VcOS architecture overview

**Status:** Proposed baseline — 2026-12-30.

## 1. Objective

VcOS executes workloads under an explicit contract and produces evidence-backed records. It must distinguish:

- **Requested:** what the caller asked to run.
- **Admitted:** what policy allowed.
- **Executed:** what the runtime reports happened.
- **Observed:** what measurement components actually observed.
- **Verified:** which declared properties passed, failed, or remain unknown.

These are different statements and must not collapse into a generic verified boolean.

## 2. Logical architecture

    Caller / Tenant
          |
    Task API and Gateway
          |
    Admission and Policy Engine
          |
    Scheduler and Orchestrator
          |
    +---------------- Xen ----------------+
    |                                     |
    | Dom0 control plane                  |
    |  - task and worker manager          |
    |  - artifact admission               |
    |  - policy and capability service    |
    |  - telemetry and receipt service    |
    |                                     |
    | Disposable worker DomU              |
    |  - Unikraft (initial candidate)     |
    |  - task runtime and artifact loader |
    |  - optional inner sandbox           |
    +-------------------------------------+
          |
    Evidence and observations
          |
    Independent verifier
          |
    Signed execution receipt
          |
    Client / settlement layer

This is a logical diagram. Services may be co-located in the prototype, but privilege boundaries and trust assumptions must remain explicit.

## 3. Component responsibilities

### Task API and admission
Authenticate callers, validate versioned manifests, verify artifact digests, check requested capabilities and resource bounds, and reject unsupported profiles before worker allocation.

### Dom0 control plane
Own worker lifecycle, scheduling, policy, capability issuance, event collection, and receipt coordination. Dom0 is highly privileged and part of the TCB. Minimize its code, dependencies, parsers, and network exposure. Tenant code never runs here.

### Xen and worker isolation
Xen is the proposed outer tenant boundary. Each task or security-equivalent task group receives a worker domain with bounded memory, vCPU, I/O, and device access.

Unikraft is the proposed initial DomU runtime. Its small footprint is a hypothesis, not proof of security. Qualify Xen integration, memory and device models, grant tables, event channels, teardown, and maintenance status.

### Worker runtime
Load admitted artifacts; check hashes; enforce memory, CPU, wall-clock, I/O, and output limits; expose only declared capabilities; capture task status and observations; return outputs; and avoid persistent tenant state unless explicitly declared.

The worker's report is evidence, not independent proof.

### Artifact and execution backends
Support CPU, inference, generated-program, and optional accelerator implementations behind stable contracts. Record exact backend and dependency identity for each execution.

### Verifier
Evaluate declared checks against evidence. Methods may include deterministic output comparison, independent re-execution, reference-judge comparison, application invariants, or qualified hardware attestation. Each method must state its assumptions and limits.

### Receipt and settlement
Bind the task contract to execution evidence and verification outcomes. Settlement consumes receipts under separate policy; it must not redefine verification semantics.

## 4. Worker lifecycle

    RECEIVED
       |
    VALIDATING -----> REJECTED
       |
    ADMITTED
       |
    PROVISIONING ---> PROVISION_FAILED
       |
    READY
       |
    RUNNING --------> TIMED_OUT / RESOURCE_LIMIT / CRASHED
       |
    COMPLETED
       |
    COLLECTING
       |
    VERIFYING
       |
    VERIFIED / PARTIALLY_VERIFIED / FAILED / INDETERMINATE
       |
    RECEIPT_ISSUED
       |
    DESTROYED

Transitions should be timestamped, sequenced, and associated with an actor/component. A worker is not safely reusable until teardown or sanitization is confirmed.

## 5. Initial vertical slice

1. Submit a small deterministic task and immutable artifact.
2. Validate a versioned manifest and artifact digest.
3. Provision one isolated worker.
4. Execute under strict resource limits.
5. Collect output, exit status, and lifecycle observations.
6. Verify output with an independent deterministic oracle.
7. Issue a signed receipt with explicit check outcomes.
8. Destroy the worker and verify teardown.

Do not add GPU, LLM-based repair, distributed scheduling, or settlement before this path is repeatable.
