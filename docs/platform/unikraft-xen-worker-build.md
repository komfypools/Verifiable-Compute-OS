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

- Source build workflow: PASS in GitHub Actions run 53055635631.
- Xen kernel artifact: built and uploaded as artifact ID 18366674586 (70,535-byte ZIP).
- Kernel SHA-256: `02d81eebca9cb9953caf6242401940a3097b30c4a8d3ea2c1b62a32ec542d425`.
- Uploaded ZIP SHA-256: `93ece613105cff5475a32001aadac449dc87edd90bc6cb5de82f9254e862484d`.
- Source revisions: catalog-core `2876cda0bfde0442f90ef0a7c7b9f234e5aaa92e`; Unikraft core `e5997419a9663a9595edf4aa57d721f37308fc8c`.
- Real Xen boot: requires an actual Xen host; not claimed.
- Dom0 lifecycle integration: not yet implemented.
