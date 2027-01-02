# Unikraft Xen worker build qualification

## Purpose

This is the first minimal VCOS worker candidate. It is built from the official
Unikraft `catalog-core/c-hello` application and the pinned Unikraft core source,
with the app entry point replaced by VCOS's readiness-only worker:

`VCOS_WORKER_READY protocol=1`

The worker remains alive after printing readiness, using Unikraft's scheduler sleep between iterations to avoid
busy-spinning. The worker does not depend on POSIX `sleep()`, which is not
provided by the selected Unikraft nolibc configuration. It is still not connected to task execution, receipts, or the Dom0 adapter.

## Guest mode: explicit Xen PV

The pinned catalog-core `c-hello/.scripts/defconfig/xen.x86_64` selects
`CONFIG_PLAT_XEN=y` and `CONFIG_ARCH_X86_64=y`. In the pinned Unikraft core,
the x86 Kconfig defaults `XEN_HVMLITE` off and `XEN_PV` on. The resulting
candidate is therefore intended to be a **64-bit Xen PV guest**, not HVM/PVH.

PV guests do not require Intel VT-x / AMD-V. HVM and PVH guests do require
hardware-assisted virtualization. CI now checks the generated configuration,
and the real-host smoke harness explicitly requests `type = "pv"` so the
host test does not silently depend on HVM/PVH support.

This makes an older 64-bit desktop a plausible qualification host even if its
CPU lacks VT-x. It is not a guarantee: Xen 4.20 host compatibility and the
actual PV boot/lifecycle still need to be proven on the machine.

## Why this uses the source build

The first KraftKit image attempt successfully built the static root filesystem, but
packaging failed because the published `base:latest` runtime had no `xen/x86_64`
variant. The project therefore uses the upstream catalog-core first-principles Xen
build path rather than assuming a runtime image exists for the target.

## Build definition

- Upstream application: `unikraft/catalog-core/c-hello`
- Platform/architecture: Xen / x86_64 / PV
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
2. Artifact inspection — verify image format, size, SHA-256, and assert PV configuration.
3. Real Xen boot — boot the exact artifact on a Xen host and capture the readiness marker.
4. Lifecycle qualification — create-paused, unpause, observe readiness, destroy, and
   independently confirm domain absence using the Dom0 adapter.
5. Protocol integration — only after stages 1–4, define a bounded worker protocol and
   connect it to task manifests and receipt verification.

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
successful build run and preserves the JSON evidence. Register only a disposable,
trusted Xen Dom0 for that label, and never run untrusted pull-request code on this
privileged runner. The smoke test is a persistent-idle-worker boot/lifecycle probe: the worker
prints its marker and remains alive, but it is not yet a task-processing loop. Retain the JSON result and Dom0/Xen version information
with the test evidence.

## What this does not prove

A successful compile does not prove the guest boots. It does not qualify memory/vCPU
enforcement, networking, storage, grant tables, event channels, console capture, or
teardown under failure. No task-supplied code is executed.

## Current qualification status

- Source build and Python tests: PASS in GitHub Actions run 53062669856.
- Artifact: [vcos-worker-xen-x86_64](https://github.com/komfypools/Verifiable-Compute-OS/actions/runs/53062669856/artifacts/18369664396), artifact ID 18369664396.
- Kernel SHA-256: `8b077379be8a13facdbbe5d49ed43bb4d66807db2a85987593bce01160add7a0`.
- CI inspected the output as ELF64 little-endian x86-64 `ET_EXEC`, confirmed a `.note.Xen` section, and found the embedded readiness marker.
- CI run 53219423804 passed both the Python test job and Xen worker build job.
  The generated PV mode is checked against the pinned Unikraft Kconfig defaults.
- Earlier successful builds from identical pinned source revisions produced different kernel digests. Bit-for-bit reproducibility remains **unproven**.
- Real Xen boot: requires an actual Xen host; not claimed.
- Dom0 lifecycle integration: not yet implemented.
