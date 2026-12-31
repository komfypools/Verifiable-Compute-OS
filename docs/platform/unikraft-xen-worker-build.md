# Unikraft Xen worker build qualification

## Purpose

This is the first minimal VCOS worker candidate. It is built from the official
Unikraft `catalog-core/c-hello` application and the pinned Unikraft core source,
with the app entry point replaced by VCOS's readiness-only worker:

`VCOS_WORKER_READY protocol=1`

The worker is not connected to task execution, receipts, or the Dom0 adapter.

## Why this uses the source build

The first KraftKit image attempt successfully built the static root filesystem, but
packaging failed because the published `base:latest` runtime had no `xen/x86_64`
variant. The project therefore uses the upstream catalog-core first-principles Xen
build path rather than assuming a runtime image exists for the target.

## Build definition

- Upstream application: `unikraft/catalog-core/c-hello`
- Platform/architecture: Xen / x86_64
- Catalog-core commit: `2876cda0bfde0442f90ef0a7c7b9f234e5aaa92e`
- Unikraft core commit: `e5997419a9663a9595edf4aa57d721f37308fc8c`
- App source: `unikraft-worker/worker.c`
- Build output: `vcos-worker-xen-x86_64`
- CI artifact includes the kernel, Kconfig, SHA-256 manifest, and source commit IDs.

These source commits are pinned in CI. The Ubuntu runner image and apt package
versions are not yet fully pinned, so this is source-revision reproducibility,
not a bit-for-bit hermetic build.

## Validation stages

1. CI build — compile the actual Xen/x86_64 unikernel and upload its binary.
2. Artifact inspection — verify image format, size, SHA-256, and build configuration.
3. Real Xen boot — boot the exact artifact on a Xen host and capture the readiness marker.
4. Lifecycle qualification — create-paused, unpause, observe readiness, destroy, and
   independently confirm domain absence using the Dom0 adapter.
5. Protocol integration — only after stages 1–4, define a bounded worker protocol and
   connect it to task manifests and receipt verification.

## What this does not prove

A successful compile does not prove the guest boots. It does not qualify memory/vCPU
enforcement, networking, storage, grant tables, event channels, console capture, or
teardown under failure. No task-supplied code is executed.

## Current qualification status

- Source build workflow: implemented; awaiting CI result.
- Xen kernel artifact and digest: pending successful build.
- Real Xen boot: requires an actual Xen host; not claimed.
- Dom0 lifecycle integration: not yet implemented.
