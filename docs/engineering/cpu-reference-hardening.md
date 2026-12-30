# CPU reference hardening log

## Changes in this pass
- Enforced exact artifact field sets and operation-specific input types.
- Rejected booleans, non-finite floats, oversized vectors, and integers above 256 bits.
- Rejected dot products with unequal vector lengths rather than silently truncating via `zip`.
- Added explicit host-reference resource bounds and one-vCPU restriction.
- Added Ed25519 receipt verification against an externally supplied public key. The public key remains out-of-band; a receipt signature is not hardware attestation.
- Expanded tests for malformed inputs, artifact tampering, and signature verification.

## Boundary and limitations
This remains a Linux/POSIX host-process reference. It is not a hostile-code sandbox, Xen isolation, Unikraft, measured boot, or hardware attestation. The operation set is fixed and does not execute user-supplied machine code. Resource limits are best-effort process limits; the parent wall-clock timeout is separately enforced. The worker is not granted network or filesystem capabilities by the manifest contract.

## Verification
The GitHub Actions workflow was observed queued during this pass; no passing CI result is claimed until GitHub reports a completed successful run. Local execution should use Python 3.11+ and the declared cryptography dependency.
