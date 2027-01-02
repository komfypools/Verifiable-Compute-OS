# Physical Xen host preparation (Debian 13)

**Status:** preparation guide; not an installer and not yet hardware-qualified.

This guide prepares the older HP desktop as a dedicated VCOS Xen test host. The intended installation wipes its system disk, but do not start the destructive installation until the read-only hardware preflight has been captured and reviewed.

## Hardware: what is actually required?

There are two distinct Xen guest modes:

- **PV (paravirtualized):** does not require Intel VT-x / AMD-V. It does require a supported 64-bit x86 CPU and a compatible PV guest kernel.
- **HVM/PVH:** uses hardware-assisted virtualization and requires VT-x / AMD-V to be present and enabled. PVH is the preferred modern mode when supported.

The current pinned Unikraft x86_64 Xen platform configuration has Kconfig defaults that select Xen PV when `XEN_HVMLITE` is not enabled. That is encouraging for older hardware, but it is not yet proof that the exact artifact built by VCOS is configured for PV. The CI build must preserve and inspect its generated `.config`, and the real host smoke test must prove the boot mode.

For a useful development host, also record CPU model/core count, RAM, disk model/capacity, firmware mode, NIC, and whether the firmware exposes virtualization extensions. 8 GiB RAM is enough for the first minimal boot/lifecycle qualification, but it will constrain concurrent guests and larger Dom0 workloads.

## Stage 0 — non-destructive hardware survey

1. Download an official Debian 13 amd64 live image from <https://www.debian.org/CD/live/>.
2. Write it to a USB stick with a trusted image writer such as Rufus.
3. Boot the HP from USB and choose the live session. Do **not** start the installer.
4. Connect Ethernet if available.
5. In a terminal, clone the VCOS repository and run:

```sh
git clone --branch vcos/unikraft-xen-lab https://github.com/komfypools/Verifiable-Compute-OS.git
cd Verifiable-Compute-OS
sudo bash tools/xen_host_preflight.sh
```

The script is read-only. It reports architecture, both Intel `vmx` and AMD `svm` flags, memory, disks, firmware mode, and system/board information where available. Save its output. A missing flag is not proof that the CPU lacks the feature: it may be disabled in firmware, and the other vendor's flag is not applicable. For this initial PV guest, VT-x/AMD-V is not required. The host itself must still be supported by the selected Xen release.

## Stage 1 — install Debian Dom0

Proceed only after reviewing the survey and confirming the target disk. The installer will erase the selected disk.

- Use the current Debian 13 (Trixie) amd64 installer.
- Select the dedicated system disk and use guided whole-disk partitioning.
- Install a minimal system; select SSH server and standard system utilities. A desktop environment is unnecessary.
- Configure a reliable hostname and a non-root administrative account.
- Prefer wired Ethernet for the initial setup.
- Keep the machine physically accessible during first boot and Xen configuration.

After Debian boots, install Xen from Debian's repository:

```sh
sudo apt update
sudo apt full-upgrade
sudo apt install xen-system-amd64
```

Reboot and select the Xen hypervisor entry in GRUB if it is not selected automatically. Confirm that Dom0 is running under Xen:

```sh
xl info
xl list
xl dmesg | grep -Ei 'vmx|svm|HVM|PVH'
```

Debian's `xen-system-amd64` metapackage installs the Xen hypervisor and administrative toolstack. The exact Xen version follows the Debian 13 security repository at installation time.

## Stage 2 — VCOS host qualification

Only after `xl info` works:

1. Create the protected Xen config directory: `sudo install -d -o root -g root -m 0700 /etc/vcos/xen`.
2. Download the exact `vcos-worker-xen-x86_64` artifact from a successful VCOS CI run.
3. Verify the downloaded artifact against the SHA-256 manifest.
4. From a checkout of this branch, run the real host smoke test as documented in [unikraft-xen-worker-build.md](unikraft-xen-worker-build.md).
5. Preserve the JSON smoke-test evidence, Xen/Dom0 versions, host preflight output, and artifact digest.

A successful compile is not a successful boot. Do not claim guest isolation, resource enforcement, or production readiness until the corresponding qualification tests pass.

## Fallback decisions

- **VT-x/AMD-V present but disabled:** enable it in BIOS/UEFI if possible. This is useful for future HVM/PVH guests, but not required for the current PV worker.
- **VT-x/AMD-V absent or unavailable:** if the CPU is 64-bit and the selected Xen release supports the platform, continue qualifying the explicit PV worker. Do not infer Xen host compatibility solely from the guest's PV mode.
- **CPU is not 64-bit or cannot boot the selected Xen release:** this machine is not a viable x86_64 Xen Dom0 host. Keep developing the toolstack and PV/HVM artifacts in CI, and use another compatible desktop/server for runtime qualification.
- **Only 8 GiB RAM:** continue with one minimal worker at a time; defer concurrency and memory-pressure qualification.

## Safety

The preflight script does not partition, format, mount, install, or modify firmware. The Debian installation is destructive to the selected target disk. Verify disk identity and backups before confirming whole-disk partitioning.
