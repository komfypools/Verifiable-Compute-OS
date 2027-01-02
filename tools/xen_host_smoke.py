#!/usr/bin/env python3
"""Boot the VCOS Unikraft PV worker on a real Xen host and verify its console marker.

Run as a Dom0 account permitted to use xl. This is an integration test, not a
production worker supervisor.
"""
from __future__ import annotations

import argparse
import json
import os
import pty
import select
import shutil
import signal
import stat
import subprocess
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vcos.xen import Domain, XenXL  # noqa: E402

READY = b"VCOS_WORKER_READY protocol=1"


def run_checked(argv: list[str], timeout: float = 15.0) -> str:
    result = subprocess.run(
        argv, check=False, capture_output=True, text=True,
        timeout=timeout, shell=False,
    )
    if result.returncode:
        raise RuntimeError(
            f"{' '.join(argv)} failed ({result.returncode}): "
            f"{(result.stderr or result.stdout).strip()[:1000]}"
        )
    return result.stdout.strip()


def make_config(name: str, kernel: Path, memory_mib: int, vcpus: int) -> str:
    # Explicit PV mode: this candidate does not require VT-x/AMD-V.
    # No disks, NICs, passthrough devices, or task-controlled xl directives.
    return (
        f'name = "{name}"\n'
        'type = "pv"\n'
        f'kernel = "{kernel}"\n'
        f'memory = {memory_mib}\n'
        f'vcpus = {vcpus}\n'
        'on_crash = "destroy"\n'
        'on_reboot = "destroy"\n'
    )


def capture_ready(xl_path: str, name: str, timeout: float) -> bytes:
    master, slave = pty.openpty()
    proc = subprocess.Popen(
        [xl_path, "console", name],
        stdin=slave, stdout=slave, stderr=slave,
        close_fds=True, start_new_session=True,
    )
    os.close(slave)
    captured = bytearray()
    deadline = time.monotonic() + timeout
    try:
        time.sleep(0.25)
        if proc.poll() is not None:
            raise RuntimeError("xl console exited before guest unpause")
        while time.monotonic() < deadline:
            ready, _, _ = select.select([master], [], [], min(0.25, deadline - time.monotonic()))
            if ready:
                try:
                    chunk = os.read(master, 4096)
                except OSError:
                    chunk = b""
                if chunk:
                    captured.extend(chunk)
                    if READY in captured:
                        return bytes(captured)
            if proc.poll() is not None and not ready:
                break
        raise TimeoutError(
            f"guest did not emit readiness marker within {timeout}s; "
            f"console output={bytes(captured[-4000:])!r}"
        )
    finally:
        if proc.poll() is None:
            proc.send_signal(signal.SIGINT)
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=2)
        os.close(master)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kernel", required=True, type=Path)
    parser.add_argument("--config-root", default="/etc/vcos/xen", type=Path)
    parser.add_argument("--xl", default="/usr/sbin/xl")
    parser.add_argument("--timeout", type=float, default=15.0)
    parser.add_argument("--memory-mib", type=int, default=64)
    parser.add_argument("--vcpus", type=int, default=1)
    args = parser.parse_args()

    kernel = args.kernel.resolve(strict=True)
    if not kernel.is_file():
        parser.error("--kernel must name a regular file")
    if args.timeout <= 0 or args.memory_mib < 16 or args.vcpus != 1:
        parser.error("timeout must be positive, memory at least 16 MiB, and vcpus exactly 1")

    config_root = args.config_root.resolve(strict=True)
    if not config_root.is_dir():
        parser.error("--config-root must be an existing directory")
    if config_root.stat().st_mode & (stat.S_IWGRP | stat.S_IWOTH):
        parser.error("--config-root must not be group- or world-writable")

    xl_path = shutil.which(args.xl) or args.xl
    xl_info = run_checked([xl_path, "info"])
    name = "vcos-" + uuid.uuid4().hex
    config_path = config_root / f"{name}.cfg"
    config_path.write_text(make_config(name, kernel, args.memory_mib, args.vcpus), encoding="utf-8")
    config_path.chmod(0o600)

    adapter = XenXL(config_root, xl_path=xl_path)
    domain: Domain | None = None
    passed_data: dict[str, object] | None = None
    try:
        domain = adapter.create_paused(name)
        console_result: dict[str, bytes] = {}
        import threading
        error: list[BaseException] = []

        def read_console() -> None:
            try:
                console_result["output"] = capture_ready(xl_path, name, args.timeout)
            except BaseException as exc:
                error.append(exc)

        reader = threading.Thread(target=read_console, daemon=True)
        reader.start()
        time.sleep(0.5)
        adapter.start(domain)
        reader.join(args.timeout + 3)
        if reader.is_alive():
            raise TimeoutError("console reader did not terminate")
        if error:
            raise error[0]
        if READY not in console_result.get("output", b""):
            raise RuntimeError("readiness marker missing from console output")
        # The guest must still be alive after announcing readiness. A worker
        # that prints and exits would not qualify the destroy lifecycle.
        running_domid = adapter.domid(name)
        if running_domid != domain.domid:
            raise RuntimeError(
                f"guest did not remain alive after readiness: expected domid "
                f"{domain.domid}, observed {running_domid}"
            )
        output = console_result["output"].decode("utf-8", errors="replace")

        # A PASS record is not emitted until teardown and independent absence
        # verification have both succeeded.
        adapter.destroy(domain)
        adapter.require_absent(name)
        passed_data = {
            "result": "PASS",
            "domain": name,
            "domid_at_create": domain.domid,
            "domid_after_readiness": running_domid,
            "guest_mode": "pv",
            "marker": READY.decode(),
            "console_tail": output[-2000:],
            "xl_info": xl_info,
            "kernel": str(kernel),
            "lifecycle": [
                "created_paused",
                "unpaused",
                "readiness_observed",
                "same_domid_still_running",
                "destroyed",
                "absence_confirmed",
            ],
        }
    finally:
        if domain is not None:
            # Idempotent if the normal teardown above already succeeded.
            adapter.destroy(domain)
            adapter.require_absent(name)
        config_path.unlink(missing_ok=True)

    if passed_data is None:
        raise RuntimeError("smoke test ended without a qualification result")
    print(json.dumps(passed_data, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
