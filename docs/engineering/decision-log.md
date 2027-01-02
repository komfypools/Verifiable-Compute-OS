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

## 2027-01-01 — Keep the Xen PV qualification guest alive

- **Question / hypothesis:** A readiness-only guest that exits immediately is insufficient to exercise the destroy lifecycle of a running domain.
- **Context:** Unikraft Xen x86_64 PV worker; pinned catalog-core and Unikraft source revisions; CI run 53219423804 passed the Python tests and Xen worker build.
- **What was attempted:** Change the worker to print its readiness marker once, then remain idle using one-second sleeps. Extend the real-host smoke harness to verify that the same domain ID remains present after readiness and before destroy. Improve preflight output to report both Intel `vmx` and AMD `svm` flags without treating one vendor's absent flag as a failure.
- **Commands / configuration:** CI runs `bash -n tools/xen_host_preflight.sh`, `python -m unittest discover -s tests -v`, and builds the pinned Unikraft Xen x86_64 artifact.
- **Observed result:** Source changes committed for CI validation; no physical Xen host is attached, so guest boot and lifecycle remain unqualified until the host smoke test is run.
- **Decision:** Keep the worker persistent but deliberately idle. Do not add task execution or receipt integration before real boot/lifecycle evidence.
- **Follow-up:** Run the new artifact on the dedicated Debian/Xen Dom0 host; capture readiness, confirm stable domid, destroy, and verify absence.
- **Confidence:** Source/build tests pending for this increment; real-host behavior untested.
