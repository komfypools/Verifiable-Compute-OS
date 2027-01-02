# Unikraft Xen worker build qualification

## Purpose

This is the first minimal VCOS worker candidate. It is built from the official
Unikraft `catalog-core/c-hello` application and the pinned Unikraft core source,
with the app entry point replaced by VCOS's readiness-only worker:

`VCOS_WORKER_READY protocol=1`

The worker remains alive after printing readiness, using Unikraft's scheduler
sleep between iterations to avoid busy-spinning. It does not depend on POSIX
`sleep()`, which is not provided by the selected Unikraft nolibc configuration.
It is still not connected to task execution, receipts, or the Dom0 adapter.

## Guest mode: Xen PV

The pinned catalog-core `c-hello/.scripts/defconfig/xen.x86_64` selects
`CONFIG_PLAT_XEN=y` and `CONFIG_ARCH_X86_64=y`. The generated configuration
for the successful build also contains `CONFIG_XEN_PV=y`; HVM-lite is not
enabled. CI asserts the effective generated settings as well as the pinned
Kconfig defaults. The candidate is therefore a **64-bit Xen PV guest**, not
HVM/PVH.

PV guests do not require Intel VT-x / AMD-V. This does not guarantee that an
older desktop can run Xen as Dom0: host CPU, firmware, chipset, boot mode, and
the selected Xen release still require qualification.

## Why this uses the source build

The first KraftKit image attempt successfully built the static root filesystem, but
packaging failed because the published `base:latest` runtime had no `xen/x86_64`
variant. The project therefore uses the upstream catalog-core source build path.

## Build definition

- Upstream application: `unikraft/catalog-core/c-hello`
- Platform/architecture: Xen / x86_64 / PV
- Catalog-core commit: `2876cda0bfde0442f90ef0a7c7b9f234e5aaa92e`
- Unikraft core commit: `e5997419a9663a9595edf4aa57d721f37308fc8c`
- App source: `unikraft-worker/worker.c`
- Build output: `vcos-worker-xen-x86_64`
- CI artifact includes the kernel, generated Kconfig, SHA-256 manifest, and source commit IDs.

These source commits are pinned in CI. The Ubuntu runner image and apt package
versions are not yet fully pinned, so this is source-revision reproducibility,
not a bit-for-bit hermetic build.

## Validation stages

1. CI build — compile the actual Xen/x86_64 unikernel.
2. Artifact inspection — verify image format, size, SHA-256, embedded marker,
   and effective PV configuration.
3. Real Xen boot — boot the exact artifact on a Xen host and capture readiness.
4. Lifecycle qualification — create-paused, unpause, observe readiness, destroy,
   and independently confirm domain absence using the Dom0 adapter.
5. Protocol integration — only after stages 1–4, define a bounded worker protocol
   and connect it to task manifests and receipt verification.

## Real Xen host smoke test

The repository includes `tools/xen_host_smoke.py`. It generates a minimal
administrator-owned **PV** domain config (one vCPU, 64 MiB by default, no disks,
NICs, or passthrough devices), asks the Dom0 adapter to create the domain paused,
attaches to its Xen console, unpauses it, and requires the exact readiness marker.
It then confirms the domain is still present under the same domid after readiness,
destroys it, and independently checks that the domain name is absent.

On a disposable x86_64 Xen Dom0, after downloading and extracting the CI artifact:

```sh
sudo install -d -o root -g root -m 0700 /etc/vcos/xen
sudo python3 tools/xen_host_smoke.py \
  --kernel "$PWD/vcos-worker-xen-x86_64" \
  --config-root /etc/vcos/xen
```

Run from a checkout of this PR so that `vcos/xen.py` is importable. The caller
needs permission to invoke the Xen toolstack. A manually dispatched workflow,
`.github/workflows/xen-host-smoke.yml`, can run the same test on a dedicated
self-hosted runner labelled `xen-dom0`; it downloads an artifact from a prior
successful build run and preserves JSON evidence. Register only a disposable,
trusted Xen Dom0 for that label, and never run untrusted pull-request code on
this privileged runner.

## Current qualification status

- CI run [53233221311](https://github.com/komfypools/Verifiable-Compute-OS/actions/runs/53233221311): both Python tests and the Unikraft Xen worker build passed.
- Artifact ID: `18438713136`; binary SHA-256:
  `689f06f86ae7d503736f4f0bc2e33eb8375d7153032384726727343dcd5e452b`.
- CI inspected the output as ELF64 little-endian x86-64 `ET_EXEC`, confirmed
  a `.note.Xen` section, and found the embedded readiness marker.
- The downloaded artifact's generated config independently confirmed
  `CONFIG_XEN_PV=y`, `CONFIG_PLAT_XEN=y`, and `CONFIG_ARCH_X86_64=y`.
- CI run [53234317818](https://github.com/komfypools/Verifiable-Compute-OS/actions/runs/53234317818)
  passed both jobs after adding explicit effective-PV assertions and a relative-path
  checksum manifest. Artifact ID: `18439093084`; checksum verification passed after
  downloading and extracting the artifact. Binary SHA-256:
  `245eba63c2dacbeeb54dbfe4190b5c3a91003e3cc7d74be7dfffc376985d8e36`.
- The real-host smoke harness was tightened so it emits a PASS record only after
  destroy and independent domain-absence verification succeed. Earlier code printed
  PASS before its `finally` cleanup, which could have produced misleading success
  output if teardown failed. This correction is awaiting CI.
- Earlier builds from identical pinned source revisions produced different
  kernel digests. Bit-for-bit reproducibility remains **unproven**.
- Real Xen boot and Dom0 lifecycle: not yet qualified; no physical Xen host
  is connected to the project.
- Worker status: idle readiness/lifecycle probe only, not a task executor.
