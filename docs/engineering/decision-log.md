# Engineering decision and evidence log

This log records experiments, architectural decisions, failures, assumptions, versions, commands, evidence, and root causes. It is separate from marketing or milestone status.

## Entry template

### YYYY-MM-DD — Short title

- **Question / hypothesis:**
- **Context and versions:**
- **What was attempted:**
- **Commands / configuration:**
- **Observed result:**
- **Evidence:** links, logs, test outputs, measurements, commit IDs
- **Failure / root cause:**
- **Decision:**
- **Follow-up:**
- **Confidence:** untested / exploratory / reproduced / qualified

## 2026-12-30 — Repository foundation

- **Question / hypothesis:** Establish an architecture-first baseline before implementation.
- **Context:** New public repository; main initially contained only a starter README.
- **Attempt:** Add architecture overview, trust model, execution/receipt concepts, roadmap, and initial ADR.
- **Observed result:** Documentation foundation committed to main; no runtime behavior validated.
- **Decision:** Use Xen + Dom0 + disposable Unikraft DomU as the proposed baseline, subject to qualification gates.
- **Follow-up:** Define concrete manifest and receipt schemas, then implement a CPU-only vertical slice.
- **Confidence:** Architectural proposal only.

## Evidence discipline

- Record exact repository commit and dependency versions.
- Preserve reproducible commands and configuration.
- Separate observed facts from interpretation.
- Preserve negative results and failed attempts.
- State what each test does not establish.
- Never turn a benchmark into a security claim.
- Never turn a successful demo into a production-readiness claim.
