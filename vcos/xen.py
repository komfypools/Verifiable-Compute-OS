"""Narrow Dom0 adapter for administrator-authored Xen domain configs.

This module is deliberately not a guest sandbox. It only wraps a small set of
Xen toolstack operations and never accepts a config supplied by a task.
"""
from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Sequence


_NAME = re.compile(r"^vcos-[a-f0-9]{32}$")


class XenError(RuntimeError):
    pass


@dataclass(frozen=True)
class Domain:
    name: str
    domid: int


class XenXL:
    """Manage disposable domains through xl using a trusted config directory."""

    def __init__(
        self,
        config_root: str | Path,
        *,
        xl_path: str = "/usr/sbin/xl",
        timeout_seconds: float = 15.0,
        runner: Callable[..., subprocess.CompletedProcess] = subprocess.run,
    ) -> None:
        self.config_root = Path(config_root).resolve(strict=True)
        if not self.config_root.is_dir():
            raise ValueError("config_root must be a directory")
        self.xl_path = xl_path
        self.timeout_seconds = timeout_seconds
        self._run = runner

    def _invoke(self, *args: str) -> str:
        try:
            result = self._run(
                [self.xl_path, *args],
                check=False,
                capture_output=True,
                text=True,
                timeout=self.timeout_seconds,
                shell=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise XenError(f"xl command timed out: {args[0]}") from exc
        except OSError as exc:
            raise XenError(f"could not execute xl: {exc}") from exc
        if result.returncode != 0:
            detail = (result.stderr or result.stdout or "").strip()[:500]
            raise XenError(f"xl {args[0]} failed ({result.returncode}): {detail}")
        return (result.stdout or "").strip()

    def _config_path(self, name: str) -> Path:
        if not _NAME.fullmatch(name):
            raise ValueError("domain name must be vcos- followed by 32 lowercase hex characters")
        path = (self.config_root / f"{name}.cfg").resolve(strict=True)
        if path.parent != self.config_root or not path.is_file():
            raise ValueError("domain config must be a regular file directly under config_root")
        return path

    def domid(self, name: str) -> int | None:
        if not _NAME.fullmatch(name):
            raise ValueError("invalid VcOS domain name")
        try:
            output = self._invoke("domid", name)
        except XenError as exc:
            # xl returns non-zero for an absent domain; distinguish that from
            # toolstack failure only by the canonical not-found response.
            message = str(exc).lower()
            if "domain does not exist" in message or "cannot find domain" in message:
                return None
            raise
        try:
            value = int(output)
        except ValueError as exc:
            raise XenError(f"xl returned an invalid domid for {name}") from exc
        if value < 0:
            raise XenError("xl returned a negative domid")
        return value

    def create_paused(self, name: str) -> Domain:
        config = self._config_path(name)
        if self.domid(name) is not None:
            raise XenError(f"domain already exists: {name}")
        self._invoke("create", "-p", str(config))
        domid = self.domid(name)
        if domid is None:
            raise XenError("xl create returned success but domain is not discoverable")
        return Domain(name=name, domid=domid)

    def start(self, domain: Domain) -> None:
        current = self.domid(domain.name)
        if current != domain.domid:
            raise XenError("domain identity changed before unpause")
        self._invoke("unpause", domain.name)

    def destroy(self, domain: Domain) -> None:
        current = self.domid(domain.name)
        if current is None:
            return
        if current != domain.domid:
            raise XenError("domain identity changed before destroy")
        self._invoke("destroy", domain.name)
        if self.domid(domain.name) is not None:
            raise XenError("domain still exists after xl destroy")

    def require_absent(self, name: str) -> None:
        if self.domid(name) is not None:
            raise XenError(f"domain still exists: {name}")
