# Execution contract and receipt model

**Status:** Proposed schema concepts; not yet a normative wire format.

## 1. Task manifest

A task manifest is the canonical, versioned description of the requested execution. Canonicalize it before hashing or signing.

Minimum logical fields:

| Field | Purpose |
|---|---|
| schema_version | Manifest schema identity |
| task_id | Stable unique task identifier |
| tenant_id | Authenticated tenant reference; avoid personal data |
| artifact | Digest, format, size, provenance, loader requirements |
| entrypoint | Explicit program or model entrypoint |
| inputs | Input digests and encoding/schema |
| execution_profile | Worker image, runtime, backend and platform constraints |
| resources | vCPU, memory, wall-clock, storage, I/O and output limits |
| capabilities | Explicit filesystem, network, device and service permissions |
| determinism | Reproducibility mode and allowed nondeterminism |
| verification_plan | Checks, references, tolerances and assurance requirements |
| output_policy | Output schema, size, retention and confidentiality |
| expiry_replay | Validity window, nonce and idempotency semantics |

Do not allow caller-supplied host paths, hypervisor operations, arbitrary device identifiers, or privileged service endpoints.

## 2. Artifact identity

A cryptographic digest over exact bytes is the artifact identity. Names and version labels are metadata.

Record as applicable:
- Program/model digest.
- Tokenizer digest and configuration.
- Runtime and backend digest/version.
- Dependencies and conversion-tool identities.
- Model quantization and layout.
- Chat template, normalization, and special-token policy.
- Compiler/assembler and flags.
- Worker image digest.
- Reference implementation and verifier digest.

For inference, model identity alone is insufficient. Tokenizer behavior, context policy, sampling, quantization, runtime, and backend can alter outputs.

## 3. Execution record

Capture observed events, not intended behavior. Suggested events include admission/rejection, artifact digest check, worker provisioning/configuration, capability grant/revocation, execution start/stop, resource consumption, output digest, fault/timeout/crash, verification, and confirmed teardown.

Events should include schema version, task ID, sequence number, component identity, monotonic timestamp, wall-clock timestamp where available, and integrity protection. State clock assumptions. Do not rely solely on wall-clock order.

## 4. Verification outcomes

Use explicit outcomes: PASS, FAIL, NOT_RUN, INDETERMINATE, and NOT_APPLICABLE.

| Level | Label | Meaning |
|---|---|---|
| V0 | Recorded | Provider supplied a record; no independent correctness check |
| V1 | Integrity-checked | Artifact and receipt digests/signatures validated; output correctness not established |
| V2 | Policy-checked | Declared runtime, capability, and resource checks passed |
| V3 | Result-checked | Task-specific output checked against an oracle, invariant, or declared tolerance |
| V4 | Independently re-executed | Independent implementation/environment reproduced or accepted result under a defined comparison |
| V5 | Attested | Qualified hardware/software attestation supports specified platform claims |

These levels are not a simple total ordering. Attestation does not establish semantic correctness; re-execution does not automatically prove isolation. A receipt carries a vector of claims and checks, not one assurance number that implies everything.

## 5. Receipt contents

A receipt should bind:
1. Schema/version, task ID, and manifest digest.
2. Tenant/requester reference.
3. Artifact and dependency digests.
4. Worker image, runtime, backend, and platform profile.
5. Policy and capability decision identifiers.
6. Execution times and lifecycle outcome.
7. Input/output digests and immutable references.
8. Resource measurements and limits.
9. Evidence references and integrity digests.
10. Verification plan identity and per-check outcomes.
11. Assurance claims and limitations.
12. Signer identity, key ID, algorithm, and signature.
13. Nonce, expiry, and replay-protection fields.

A signature authenticates the receipt and signer. It does not prove that measurements were truthful, the verifier independent, or the computation correct.

## 6. Reproducibility modes

**Strict mode:** Pin artifacts, runtime, backend, and configuration; constrain supported nondeterminism; define exact comparison semantics; fail or downgrade claims when unsupported nondeterminism occurs.

**Performance mode:** Permit explicitly listed nondeterministic optimizations; record sampling, quantization, concurrency, context eviction, accelerator mode, and tolerances; verify workload-appropriate properties rather than promise bit-identical output.

A task selects a mode. The system must not silently switch.

## 7. Verifier contract

The verifier receives the canonical manifest, artifact identities, execution record, evidence references, output bytes or immutable reference, verification plan, and trusted reference material.

It returns verifier identity/version, checks performed and outcomes, comparison method/tolerances, evidence digests, limitations, assumptions, and final disposition.

A worker-provided success flag is never a substitute for running the specified checks. Failed and indeterminate results remain visible.

## 8. Settlement boundary

Settlement is a consumer of task records, not part of the execution truth model. It must define accepted issuers/profiles, required checks, replay handling, disputes, timeouts, partial/indeterminate outcomes, signer revocation, and compromised-key handling. Do not implement settlement until these semantics stabilize.
