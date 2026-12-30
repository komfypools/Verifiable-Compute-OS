# ADR 0001 — Initial architecture and trust boundaries

- **Status:** Accepted as working baseline; subject to evidence and revision.
- **Date:** 2026-12-30
- **Scope:** Initial platform direction and component boundaries.

## Context

VcOS needs to execute untrusted workloads while separating orchestration, execution, verification, and settlement. Reference research includes low-level inference/runtime implementations, generated-program sandboxes, Linux security hooks, GPU-specific engines, and an AMD SVM-based kernel-repair prototype. These are useful inputs, not a unified VcOS architecture.

## Decisions

### D1 — Xen is the proposed outer isolation substrate
Use Xen as the initial Type-1 hypervisor direction. Qualify its configuration, management interface, device model, and host integration before making security claims.

### D2 — Dom0 is control plane, not workload host
Dom0 owns orchestration, worker lifecycle, policy, and collection. Tenant code never runs in Dom0. Keep privileged services small and minimize parsers and network-facing code.

### D3 — Unikraft DomU is the initial worker candidate
Evaluate Unikraft as a small, purpose-built guest runtime. Qualify Xen integration, lifecycle, memory, networking/storage, device model, debugging, and maintenance. If it fails, preserve the worker interface and select another guest.

### D4 — Disposable workers are the default
Create workers for bounded tasks and destroy/reset them after completion, timeout, or fault. Reuse requires documented sanitization evidence.

### D5 — Verification is independent of execution reporting
Worker output/logs are evidence inputs, not proof. Task-specific checks are first-class manifest and receipt fields.

### D6 — GPU is separately managed
GPU access is denied by default. Begin with dedicated-device experiments. Do not claim safe shared multi-tenant isolation without demonstrated DMA, memory, reset, and context separation.

### D7 — LLM repair is advisory only
Models may propose diagnoses or bounded changes. Deterministic policy and independent validation govern acceptance. Worker replacement is the default recovery path.

### D8 — Settlement follows execution semantics
Payment/state-channel logic is downstream of execution and verification. It cannot redefine a receipt's assurance level.

## Rejected alternatives

- Running tenant code in Dom0: collapses the privileged control-plane boundary.
- Treating a signed worker log as proof: a signature authenticates a signer, not truth.
- Sharing a GPU by default: isolation and reset behavior are unqualified.
- Porting the AMD SVM Ring -1 Surgeon unchanged underneath Xen: Xen already owns the hardware virtualization layer. Reuse diagnostic ideas only through a Xen-aware service with narrow authority.
- Starting with settlement/token mechanics: task identity, execution, and verification semantics must stabilize first.

## Open questions

1. Which Xen release, Dom0 distribution, and hardware form the first supported platform?
2. Which Unikraft release and guest configuration meet worker requirements?
3. Should the first worker use a minimal custom runtime, Unikraft application, or conventional Linux guest as a control?
4. Which observations can be collected outside the worker without trusting worker cooperation?
5. What is the first useful workload and independent oracle?
6. How are receipt signing keys isolated from Dom0 compromise?
7. Which verification profiles can honestly be supported in the first release?

## Revisit triggers

Revisit if Xen/Unikraft qualification fails, a materially stronger isolation substrate is demonstrated, or the vertical slice shows that the proposed boundary cannot support required workloads.
