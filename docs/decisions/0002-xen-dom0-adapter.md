# ADR 0002: Keep Xen toolstack authority in a narrow Dom0 adapter

- **Status:** Accepted for prototype
- **Date:** 2026-12-30

## Context

VcOS requires disposable Xen domains but must not expose general Dom0 authority to task workers or tenant manifests. The first integration seam should be small, testable, and replaceable.

## Decision

Introduce a dedicated adapter around a small allowlist of Xen `xl` lifecycle commands. It accepts only administrator-authored config files from a trusted directory. It creates domains paused, verifies domain identity before unpause and destroy, uses finite command timeouts, and confirms domain absence after destroy.

## Consequences

- Task manifests cannot select arbitrary Xen configuration or execute arbitrary toolstack commands.
- The adapter can be unit-tested with a fake runner without pretending to test Xen.
- A privileged service boundary and OS-level permissions are still required; this Python module itself is not a privilege sandbox.
- Exact guest configuration and Unikraft boot mode remain open until qualified on a real Xen host.
