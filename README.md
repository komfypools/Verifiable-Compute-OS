# VcOS — Verifiable Compute OS

A verifiable execution infrastructure for trusted, isolated, and accountable computation.

**Status:** Architecture foundation. No production implementation is claimed.

VcOS is intended to accept a task with an explicit execution contract, run it in a bounded isolated environment, collect evidence, evaluate declared verification checks, and issue a receipt that states exactly what was and was not verified.

## Working architecture

- **Xen**: proposed Type-1 isolation substrate.
- **Dom0**: privileged control plane; tenant code must never execute here.
- **Unikraft DomU**: proposed initial disposable worker, subject to qualification.
- **Worker runtime**: validates artifacts, enforces task limits, executes, and reports observations.
- **Verifier**: evaluates task-specific checks independently of worker assertions.
- **Receipt service**: binds task, artifacts, policy, environment, observations, verification outcomes, and signatures.
- **Accelerator service**: separately managed; GPU access is denied by default until isolation is qualified.

These are a working baseline, not validated security guarantees.

## Core principles

1. Isolation is a boundary, not a claim.
2. A signed receipt authenticates an assertion; it does not prove correctness.
3. Verification is task-specific and records its assumptions.
4. Workloads receive only explicit capabilities and bounded resources.
5. Disposable workers are the default.
6. LLMs may advise, but never self-authorize privileged actions.
7. Experimental backends remain replaceable behind stable interfaces.

## Documentation

- [Architecture overview](docs/architecture/overview.md)
- [Trust model](docs/architecture/trust-model.md)
- [Execution and receipts](docs/architecture/execution-and-receipts.md)
- [Roadmap](docs/roadmap.md)
- [ADR 0001: Initial architecture](docs/decisions/0001-initial-architecture.md)
- [Engineering decision log](docs/engineering/decision-log.md)

## First milestone

M0 defines the threat model, task manifest, worker lifecycle, receipt schema, verifier contract, and component boundaries. M1 then implements a CPU-only end-to-end vertical slice with a deterministic task, isolated worker, independent oracle, signed receipt, and confirmed teardown.

No GPU sharing, kernel repair, distributed settlement, or broad production-readiness claim belongs in the first milestone.
