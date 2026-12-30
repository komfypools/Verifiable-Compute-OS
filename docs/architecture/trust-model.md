# VcOS trust model and threat boundaries

**Status:** Initial baseline. Must be refined before production use.

## 1. Security objective

Prevent tenant workloads from gaining unauthorized access to other tenants, the control plane, host resources, signing keys, or external services. Make execution claims auditable and prevent unverified claims from being presented as verified results.

Isolation, measurement, verification, attestation, and receipts are distinct:
- Isolation limits what a workload can affect.
- Measurement records selected facts.
- Verification checks specific properties.
- Attestation authenticates measurements under a defined trust chain.
- A receipt packages claims and evidence; it does not strengthen weak evidence.

## 2. Assets

Tenant inputs, outputs, models, programs, secrets; hypervisor and Dom0 integrity; worker memory; artifact registry; policy decisions; signing keys; execution logs and receipts; host resources; accelerator state; and settlement records.

## 3. Adversaries and failure sources

Assume hostile tenant binaries and manifests, escape attempts, denial of service, side-channel attempts, compromised workers, fabricated worker logs, compromised control-plane services, substituted artifacts, buggy or colluding verifiers, malicious device firmware/drivers, stolen signing keys, and ordinary crashes, races, retries, clock drift, and network partitions.

## 4. Trust boundaries

| Boundary | Initial assumption | Required qualification |
|---|---|---|
| Tenant to API | Untrusted input | Authentication, schema validation, rate limits, parser hardening |
| API to Dom0 | Authenticated service boundary | Narrow RPC, authorization, replay protection |
| Dom0 to Xen | Privileged management path | TCB minimization, audited operations, secure update story |
| Worker to hypervisor | Worker is hostile | Xen configuration review and escape testing |
| Worker to verifier | Worker report is untrusted | Independent checks; no self-attestation as proof |
| Artifact store to loader | Store/transport may be compromised | Content-addressed identity and digest verification |
| Verifier to signer | Verifier can fail or be compromised | Role separation, scoped keys, auditable inputs |
| Worker to accelerator | Device boundary is unqualified | Dedicated assignment, DMA/IOMMU and reset validation |
| Receipt to settlement | Receipt is untrusted input | Signer, schema, policy, replay, and dispute checks |

## 5. Trusted computing base

For the initial CPU profile, expected TCB elements include platform firmware to the extent relied upon, Xen and its configuration, Dom0 kernel and minimal management services, worker image/runtime/loader, cryptographic implementation, verifier and reference artifacts, and receipt signing/key custody.

The exact TCB changes by execution profile. State it per profile rather than claiming one universal trust level.

## 6. GPU and DMA policy

GPU access is denied by default. Start with a dedicated device and no mutually untrusted tenants sharing it.

Before shared-device execution is considered, demonstrate IOMMU enforcement, DMA remapping, device ownership transitions, firmware/driver trust, reset and sanitization, VRAM/context isolation, failure containment, and protection of host memory.

Discovering DMAR/IVRS tables is not evidence that IOMMU isolation is configured or enforced.

## 7. LLMs and automated repair

LLMs may propose diagnoses or bounded changes. They are not trusted authorities.
- Model output never directly receives privileged execution authority.
- Repair proposals are untrusted input and require independent validation.
- Default recovery for disposable workers is terminate, record, and replace.
- Kernel and hypervisor patching are outside the initial scope.
- Any future repair profile must specify allowed patch surface, validator, rollback, and postconditions independently of the proposing model.

## 8. Security invariants

1. Tenant code never runs in Dom0.
2. Workers receive only declared capabilities.
3. Artifact bytes are checked against the admitted digest before execution.
4. Resource limits are enforced outside tenant-controlled code.
5. Worker failure cannot forge successful verification.
6. Receipts cannot claim checks that did not run.
7. Signing keys are unavailable to workers.
8. Workers are not reused until teardown/reset is confirmed.
9. Unsupported profiles are rejected, not silently downgraded.
10. Every security claim identifies assumptions and evidence.

## 9. Initial exclusions

The first milestone does not claim protection against all microarchitectural side channels, correctness proofs for arbitrary programs, confidential-computing guarantees without qualified attestation, safe multi-tenant GPU sharing, Byzantine verifier quorum security, or survival under simultaneous compromise of host firmware, hypervisor, and signing authority.
