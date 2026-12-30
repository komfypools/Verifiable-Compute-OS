# Dom0 to worker contract

**Status:** Interface proposal v0.1. Transport and concrete Xen mechanisms remain to be selected and tested.

## Purpose

Define the narrow control and data exchange between privileged Dom0 and an untrusted disposable worker DomU. The worker must not receive a general-purpose Dom0 management interface.

## Design rules

- Dom0 initiates lifecycle operations; workers cannot create domains or alter hypervisor configuration.
- Every message carries protocol version, task ID, request ID, sequence, and bounded payload length.
- Requests are authenticated by transport/domain identity and authorized against current task state.
- Messages are replay-safe or explicitly idempotent.
- Unknown message types, versions, fields, and oversized payloads are rejected.
- Worker output and worker-reported events are untrusted.
- Receipt signing keys are never exposed to workers.
- Workers receive only task-scoped capabilities.

## Logical operations

| Operation | Direction | Purpose |
|---|---|---|
| CREATE | Dom0 to Xen | Create worker from admitted profile |
| CONFIGURE | Dom0 to worker | Deliver task ID, manifest, bounded input handles, capabilities |
| READY | worker to Dom0 | Report runtime initialized |
| START | Dom0 to worker | Authorize execution |
| HEARTBEAT | worker to Dom0 | Liveness only; not proof of progress |
| EVENT | worker to Dom0 | Report structured runtime event |
| OUTPUT | worker to Dom0 | Deliver bounded output or immutable reference |
| CANCEL | Dom0 to worker | Request cooperative cancellation |
| TERMINATE | Dom0 to Xen | Destroy worker after policy decision |
| TEARDOWN_STATUS | Xen management to Dom0 | Report domain destruction and cleanup |

These are logical operations, not a selected wire protocol.

## Message envelope

Every message should contain protocol_version, message_type, task_id, request_id, sequence, payload_length, payload, and transport-authenticated peer identity.

The transport must impose a maximum frame size before parsing. Canonical serialization and digest rules must be selected before messages are signed or hashed.

## Lifecycle

1. Admission validates the manifest and artifact metadata.
2. Dom0 allocates a worker using an approved profile.
3. Dom0 configures memory, vCPU, storage/network grants, and capabilities.
4. Worker validates configuration and returns READY.
5. Dom0 sends START after setup checks pass.
6. Worker executes within assigned limits and sends bounded events/output.
7. Dom0 may CANCEL; timeout or policy breach triggers termination.
8. Dom0 collects output and externally observable lifecycle evidence.
9. Xen management confirms worker destruction; missing heartbeat is not teardown confirmation.
10. Verifier evaluates checks; receipt service signs the resulting receipt.

A worker cannot declare itself verified, change its resource limits, grant itself capabilities, or prevent Dom0 termination.

## Data plane

Prefer bounded shared-memory or grant-backed buffers for bulk input/output, with explicit ownership and lifecycle:
- Dom0 creates or authorizes a buffer.
- Access is granted only to the target worker.
- Size and direction are fixed before mapping.
- Worker access is revoked on completion or termination.
- Dom0 validates lengths and digests before accepting data.
- Buffer reuse requires revocation and sanitization evidence.

Shared memory is not safe merely because it is mapped read-only by convention. Enforce permissions and validate offsets, lengths, and state transitions.

## Error model

Use explicit errors: INVALID_MESSAGE, UNSUPPORTED_VERSION, UNAUTHORIZED_OPERATION, TASK_STATE_CONFLICT, ARTIFACT_DIGEST_MISMATCH, RESOURCE_LIMIT, DEADLINE_EXCEEDED, WORKER_FAULT, OUTPUT_TOO_LARGE, TRANSPORT_FAILURE, and TEARDOWN_UNCONFIRMED.

Errors must not become successful completion. Retries preserve request identity and avoid duplicate execution unless the manifest explicitly permits it.

## Open implementation decisions

- Xenstore vs a dedicated control channel.
- Event channels and grant tables for notifications and buffers.
- In-guest agent vs linked runtime library.
- Message integrity beyond Xen domain identity.
- Independent observations for start/stop, memory, CPU, and teardown.
- Push, pull, or pre-mounted immutable artifact transfer.

Resolve these with a minimal Xen/Unikraft prototype rather than selecting a transport without evidence.
