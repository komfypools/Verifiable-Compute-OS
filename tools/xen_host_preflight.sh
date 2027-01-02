#!/usr/bin/env bash
# Read-only VCOS Xen host inventory. Safe to run from a Debian live session.
set -u

section() { printf '\n===== %s =====\n' "$1"; }

section "System"
date -Is 2>/dev/null || date
uname -a
printf 'Architecture: '; uname -m
printf 'Virtualization environment: '
if command -v systemd-detect-virt >/dev/null 2>&1; then
  systemd-detect-virt 2>/dev/null || true
else
  printf 'systemd-detect-virt unavailable\n'
fi

section "CPU and Xen host mode"
if command -v lscpu >/dev/null 2>&1; then lscpu; else cat /proc/cpuinfo; fi
if [ "$(getconf LONG_BIT 2>/dev/null || echo unknown)" = "64" ]; then
  echo "Userspace ABI: 64-bit"
else
  echo "Userspace ABI: not confirmed as 64-bit"
fi
if grep -qw vmx /proc/cpuinfo; then
  echo "Intel VT-x flag: PRESENT (visible to this OS)"
else
  echo "Intel VT-x flag: NOT VISIBLE (not applicable on AMD; may be absent or firmware-disabled on Intel)"
fi
if grep -qw svm /proc/cpuinfo; then
  echo "AMD-V flag: PRESENT (visible to this OS)"
else
  echo "AMD-V flag: NOT VISIBLE (not applicable on Intel; may be absent or firmware-disabled on AMD)"
fi
if grep -qw hypervisor /proc/cpuinfo; then
  echo "CPU reports a hypervisor-present flag; this may be a VM rather than bare metal."
fi

section "Memory"
grep -E '^(MemTotal|MemAvailable|SwapTotal):' /proc/meminfo || true

section "Storage (read-only inventory)"
if command -v lsblk >/dev/null 2>&1; then
  lsblk -e 7 -o NAME,SIZE,MODEL,TYPE,ROTA,TRAN,FSTYPE,MOUNTPOINTS
else
  echo "lsblk unavailable"
fi

section "Firmware"
if [ -d /sys/firmware/efi ]; then
  echo "Booted in UEFI mode"
else
  echo "Booted in legacy BIOS mode (or EFI variables unavailable)"
fi
if command -v dmidecode >/dev/null 2>&1; then
  if [ "$(id -u)" -eq 0 ]; then
    dmidecode -t system -t baseboard -t bios 2>/dev/null || true
  else
    echo "Run as root to read DMI system/board/BIOS details."
  fi
else
  echo "dmidecode unavailable; install it in the live session if board details are needed."
fi

section "Network"
if command -v ip >/dev/null 2>&1; then
  ip -brief link
  ip -brief address
fi

section "Read-only guarantee"
echo "This script performs inventory only. It does not write disks, change firmware, or install packages."
