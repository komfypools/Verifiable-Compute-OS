# CPU reference execution slice

This first executable slice checks canonical artifact bytes, size and SHA-256; executes a constrained JSON compute description in a separate bounded host subprocess; independently recomputes the result in the parent; and emits an Ed25519-signed receipt. Supported operations are sum, product, dot product and SHA-256. No external inputs, network, filesystem or devices are granted.

Run: install with pip install -e ., then run vcos execute MANIFEST ARTIFACT. A local development signing key is created at .vcos/dev.key with mode 0600.

Evidence limits: this is a host subprocess, not a Xen DomU, Unikraft worker, container, seccomp sandbox or hardened hostile-code boundary. The artifact is data, not arbitrary executable code. Parent-side verification shares the host and codebase. The local key is not hardware-backed. Subprocess exit and temporary-directory cleanup are not proof of hypervisor teardown. The receipt explicitly leaves hardware attestation unknown. Do not represent this slice as production isolation or trustless computation.
