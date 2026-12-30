# Xen and Unikraft qualification plan

**Status:** Qualification plan, not a compatibility claim.

## Objective

Determine whether a specific Xen, Dom0, and Unikraft combination supports disposable VcOS workers with required lifecycle, resource controls, I/O, observability, and failure behavior. A guest boot alone is not qualification.

## Freeze the candidate tuple

Record host CPU, motherboard, RAM, storage, NIC, firmware; Xen release/configuration/boot arguments; Dom0 distribution/kernel/toolstack; Unikraft release/commit/architecture/configuration/toolchain; worker image digest; device model; network/storage backend; and test harness revision.

Do not compare results across changing tuples without recording the change.

## Qualification matrix

| Area | Test | Required evidence |
|---|---|---|
| Boot | Boot Dom0 and create minimal DomU | Console logs, versions, domain config |
| Lifecycle | Create/start/stop/destroy repeatedly | Toolstack logs, state transitions, cleanup |
| Isolation | Separate worker memory and domains | Xen config and negative access tests |
| CPU | Pin/limit vCPU and measure enforcement | Config plus measured behavior |
| Memory | Set memory bounds and exercise pressure | Config and host observations |
| Storage | Attach bounded input/output storage | Access controls, digest checks, teardown |
| Network | Default-deny and explicit allow | Rules and positive/negative packet tests |
| Shared memory | Grant/revoke test buffers | Mapping permissions and stale-access tests |
| Events | Deliver lifecycle and worker events | Ordering, loss, replay, malformed-message tests |
| Failure | Crash, hang, timeout, kill worker | Dom0 response and terminal state |
| Teardown | Destroy worker and inspect residual state | Domain absence, grant revocation, storage cleanup |
| Repeatability | Run lifecycle at least 100 times | Pass/fail counts, timing, failure records |
| Upgrade | Rebuild/redeploy worker image | Version pinning, rollback, artifact identity |

## Security negative tests

- Worker attempts to access another worker's memory or grant.
- Worker sends malformed, oversized, replayed, and out-of-order messages.
- Worker attempts undeclared network and storage access.
- Worker floods events or output beyond quota.
- Worker crashes during buffer transfer and teardown.
- Worker refuses cooperative cancellation.
- Toolstack reports partial failure.
- Stale worker identifier is reused.
- Artifact bytes change between admission and load.
- Worker reports false successful completion.

## Unikraft feasibility checks

Confirm Xen guest mode and boot ABI; vCPU and memory configuration; console/diagnostics; timers and monotonic clock; memory allocation bounds; network/storage drivers; event channel and grant-table support; runtime integration and reproducible builds; crash reporting and exit semantics; security updates and maintenance cadence.

If a required facility is missing, record a concrete blocker and test an alternative guest. Do not silently weaken the task contract.

## Go/no-go

**Go** only when the exact platform tuple repeatedly creates and destroys workers, enforces declared CPU/memory/time/output limits, supports required I/O with default-deny behavior, exposes sufficient lifecycle evidence, and passes negative tests for the supported profile.

**Conditional go** when a non-critical facility is missing but can be safely excluded from the first profile.

**No-go** when tenant separation, resource enforcement, artifact integrity, or reliable teardown cannot be demonstrated.

## Qualification report template

- Candidate tuple and commit IDs:
- Host hardware and firmware:
- Build instructions and commands:
- Test harness revision:
- Results by matrix row:
- Negative tests and failures:
- Timing and resource measurements:
- Known limitations:
- Root-cause analysis:
- Decision: go / conditional go / no-go:
- Reviewer and date:
