# Engineering roadmap

**Status:** Proposed sequence. Milestones require evidence, not merely code completion.

## M0 — Architecture and contracts

Deliver threat model and TCB inventory; task-manifest draft; worker lifecycle; event model; receipt and verifier contracts; execution profiles; decision log.

**Exit:** Every component has a documented responsibility and privilege level. Every claim maps to evidence and a check. Unsupported claims are explicit. The CPU vertical slice can be implemented without inventing missing interfaces.

## M1 — Minimal CPU vertical slice

Build task submission and validation, content-addressed artifact intake, Xen-managed disposable worker prototype, Unikraft DomU feasibility prototype (or tested alternative), bounded CPU/memory/time/output execution, structured events, independent deterministic verifier, signed receipt, and confirmed teardown.

**Exit:** Repeated runs are consistent; malformed manifests/artifacts are rejected; resource limits are enforced outside the workload; crashes/timeouts are non-success; no tenant code runs in Dom0; teardown is tested; receipt limitations are demonstrated.

## M2 — Security qualification

Audit Xen/Unikraft configuration; test worker escape and hostile inputs; harden Dom0 RPC/parsers; test capability enforcement, artifact substitution, replay, key custody, lifecycle races, and fault injection.

**Exit:** Threat-model invariants have tests where practical; gaps and mitigations are documented; no unsupported isolation or attestation claims.

## M3 — Runtime and inference backends

Define stable adapters; integrate CPU inference first; bind model, tokenizer, templates, quantization, context policy, and backend identity into manifests; define strict/performance reproducibility; add independent result checks.

**Exit:** Backends can be replaced without changing task semantics; receipts identify output-relevant parameters; claims match actual tests.

## M4 — Generated programs and inner sandbox

Define narrow worker ABI and capability model; evaluate Ring-3/W^X or equivalent inner sandbox; enforce code/data/stack bounds, syscall restrictions, timeouts, and output capture.

**Exit:** Inner sandbox tests pass for supported profile. Documentation distinguishes inner process isolation from Xen tenant isolation.

## M5 — Accelerator service

Start with dedicated-device prototype. Qualify IOMMU/DMA, device ownership, VRAM/context cleanup, reset, driver/firmware, error handling, and independent result checks.

**Exit:** Dedicated-device execution is repeatable. No shared multi-tenant GPU claim until isolation, reset, and cross-tenant tests demonstrate it. Accelerator identity is included in receipts.

## M6 — Advanced verification, repair, and settlement

Explore independent multi-host re-execution, qualified attestation, verifier diversity/quorum, bounded repair proposals with independent validation, disputes, and state-channel settlement.

**Exit:** Each assurance claim has a defined adversary model and evidence. LLM proposals cannot self-authorize or self-verify. Settlement consumes explicit outcomes and handles replay, disputes, and signer compromise.

## Working rules

- Prefer a small end-to-end vertical slice over disconnected demos.
- Prototype risky assumptions before committing to broad implementation.
- Keep experimental code behind replaceable interfaces.
- Record versions, commands, configuration, evidence, failures, and root causes.
- Do not call a milestone complete without reproducible tests and documented limitations.
- Do not promote a component to the TCB merely because it works in a demo.
