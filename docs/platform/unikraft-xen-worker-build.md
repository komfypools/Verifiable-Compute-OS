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

## Real Xen host smoke test

The repository includes `tools/xen_host_smoke.py`. It generates a minimal
administrator-owned domain config (one vCPU, 64 MiB by default, no disks, NICs,
or passthrough devices), asks the Dom0 adapter to create the domain paused,
attaches to its Xen console, unpauses it, and requires the exact readiness marker.
It then destroys the domain if it is still present and independently checks
that the domain name is absent.

On a disposable x86_64 Xen Dom0, after downloading and extracting the CI artifact:

```sh
sudo install -d -o root -g root -m 0700 /etc/vcos/xen
sudo python3 tools/xen_host_smoke.py \
  --kernel "$PWD/vcos-worker-xen-x86_64" \
  --config-root /etc/vcos/xen
```

Run from a checkout of this PR so that `vcos/xen.py` is importable. The caller
needs permission to invoke the Xen toolstack. The smoke test is intentionally
a one-shot boot probe: the current worker prints its marker and exits; it is
not yet a persistent task-processing loop. Retain the JSON result and the
Dom0/Xen version information with the test evidence.

## What this does not prove

A successful compile does not prove the guest boots. It does not qualify memory/vCPU
enforcement, networking, storage, grant tables, event channels, console capture, or
teardown under failure. No task-supplied code is executed.

## Current qualification status

- Source build workflow: PASS in GitHub Actions run 53055804728; both the build and Python-test jobs passed.
- Xen kernel artifact: uploaded as artifact ID 18366358386 (70,536-byte ZIP).
- Kernel SHA-256 for that run: `22883dc5f1b708d78cc8a9e92aabdb54711f78db312e06fddfb0f4ba31d66612`.
- Uploaded ZIP SHA-256: `2adafca2aee0922e7f281b135e8b6c27581053b01a406ab56f7e0d0395683eeb`.
- A prior successful build from the same pinned source commits produced a different kernel SHA-256. Bit-for-bit reproducibility is therefore **not established**; the source/toolchain build works, but the build output still needs a nondeterminism investigation.
- Source revisions: catalog-core `2876cda0bfde0442f90ef0a7c7b9f234e5aaa92e`; Unikraft core `e5997419a9663a9595edf4aa57d721f37308fc8c`.
- Real Xen boot: requires an actual Xen host; not claimed.
- Dom0 lifecycle integration: not yet implemented.
