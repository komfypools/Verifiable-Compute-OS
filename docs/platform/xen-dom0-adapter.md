# Xen Dom0 adapter: first control-plane increment

**Status:** adapter implementation with fake-toolstack tests; not a Xen qualification result.

## Why this increment

Unikraft supports Xen as a target, and the current upstream application examples document building for Xen. A successful Unikraft build is still not evidence of safe worker lifecycle or teardown. This increment isolates the control-plane seam that VcOS must own: a narrow Dom0 service invoking Xen's `xl` toolstack.

## Implementation

`vcos.xen.XenXL` wraps only:
- `xl domid`
- `xl create -p` (create paused)
- `xl unpause`
- `xl destroy`

Safety properties in this adapter:
- Task manifests cannot supply Xen config paths or arbitrary `xl` arguments.
- Config files must be administrator-authored, named for a VcOS-generated domain ID, and live directly under a trusted config directory.
- Subprocess invocation uses an argument vector, `shell=False`, captured output, and a finite timeout.
- Domain identity is rechecked before start/destroy to reduce stale-name/ID mistakes.
- Teardown is not reported successful until a follow-up lookup confirms the domain is absent.

## What this does not prove

- No Xen host was available to run real `xl` commands in this environment.
- Fake-runner tests validate adapter logic, not Xen toolstack behavior.
- The exact Unikraft Xen guest mode, kernel ABI, console, event channel, grant-table, storage/network configuration, and resource enforcement remain unqualified.
- This is not yet wired into the CPU reference CLI or receipt path.
- The current CPU subprocess worker remains the only runnable execution backend.

## Host qualification procedure

On a disposable Xen test host with the intended Dom0/toolstack installed:

1. Build the minimal VcOS Unikraft worker for `x86_64/xen` using a pinned KraftKit/Unikraft toolchain.
2. Install an administrator-owned per-worker config under the configured trusted directory. Do not accept config from a tenant/task.
3. Run the adapter as a dedicated Dom0 service account with only the required toolstack permissions.
4. Execute create-paused, unpause, crash, forced destroy, and absence checks.
5. Repeat create/destroy 100 times and retain `xl` output, domain IDs, timings, and residual-resource observations.
6. Only after this passes should grant tables, event channels, bounded I/O, and worker protocol be added.

## Required next evidence

- Exact host CPU/firmware, Xen, Dom0, xl, Unikraft, KraftKit and compiler versions.
- Pinned worker image digest and config digest.
- Successful real-domain boot and console handshake.
- CPU/memory limit observations, not only config declarations.
- Negative tests for cross-domain memory access, stale grants, malformed/replayed events, and undeclared I/O.
- Teardown evidence including domain absence, grant revocation, and backend resource cleanup.
