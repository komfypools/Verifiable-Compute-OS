# Unikraft Xen worker build qualification

## Purpose

This is the first minimal VCOS worker image candidate. It is deliberately not connected
to task execution, receipts, or the Dom0 adapter. Its only job is to boot as a Unikraft
guest and emit: `VCOS_WORKER_READY protocol=1`.

## Build definition

- Kraftfile specification: v0.7
- Target: xen/x86_64
- Runtime: Unikraft `base:latest`
- Root filesystem: static executable built in Alpine
- Entrypoint: `/vcos-worker`

The build uses the official `unikraft/kraftkit` GitHub Action and currently tracks its
`staging` ref, matching the upstream KraftKit integration example. This is not an
immutable toolchain pin. Record the resolved action revision and KraftKit version from
workflow logs before treating a build as reproducible.

## Validation stages

1. CI build: KraftKit accepts the manifest and produces a Xen/x86_64 image.
2. Artifact inspection: record output image name, size, SHA-256, and tool versions.
3. Real Xen boot: boot that exact artifact on a Xen host and capture the readiness marker.
4. Lifecycle qualification: create-paused, unpause, observe readiness, destroy, and independently
   confirm domain absence using the Dom0 adapter.
5. Protocol integration: only after stages 1–4, define a bounded worker protocol and connect
   it to task manifests and receipt verification.

## What this does not prove

A successful image build does not prove guest boot, runtime compatibility, or isolation.
It does not qualify memory/vCPU enforcement, networking, storage, grant tables, event
channels, console capture, or teardown under failure. No task-supplied code is executed.

## Current qualification status

- Source and build workflow: added in the VCOS Xen lab branch.
- KraftKit/Xen image build: pending workflow result.
- Artifact digest and toolchain versions: pending build.
- Real Xen boot: requires an actual Xen host; not claimed.
- Dom0 lifecycle integration: not yet implemented.
