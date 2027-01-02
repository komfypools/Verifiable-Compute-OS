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
- **Context:** Unikraft Xen x86_64 PV worker; pinned catalog-core and Unikraft source revisions.
- **What was attempted:** Change the worker to print its readiness marker once, then remain idle using one-second sleeps. Extend the real-host smoke harness to verify that the same domain ID remains present after readiness and before destroy. Improve preflight output to report both Intel `vmx` and AMD `svm` flags.
- **Observed result:** Worker source and host smoke harness were added. At this stage no physical Xen host was attached, so guest boot and lifecycle remained unqualified.
- **Decision:** Keep the worker persistent but deliberately idle. Do not add task execution or receipt integration before real boot/lifecycle evidence.
- **Confidence:** Build and host behavior not yet qualified at this stage.

## 2027-01-02 — Replace unsupported POSIX sleep with Unikraft scheduler sleep

- **Question / hypothesis:** The selected Unikraft nolibc configuration does not provide POSIX `sleep()`; use the scheduler's blocking sleep API instead.
- **Context:** Pinned Unikraft core `e5997419a9663a9595edf4aa57d721f37308fc8c`; CI run 53220027821.
- **What was attempted:** Inspect the pinned upstream scheduler header and use `uk_sched_thread_sleep(1000000000ULL)`.
- **Observed result:** The first CI attempt failed at compile time on implicit declaration of `sleep`. The corrected scheduler API compiled successfully. A later CI assertion failed because it did not tolerate leading whitespace in a Kconfig default line; that assertion was corrected.
- **Decision:** Use the Unikraft scheduler sleep API, not a POSIX compatibility layer or busy-spin loop.
- **Evidence:** [Corrected worker build CI](https://github.com/komfypools/Verifiable-Compute-OS/actions/runs/53233221311), commit `be2d871d95c38e22d826e8ae8b411bd295e68f2d`.
- **Follow-up:** Build and Python test jobs both passed. The ELF is 64-bit x86-64, includes `.note.Xen`, and embeds the readiness marker. Binary SHA-256: `689f06f86ae7d503736f4f0bc2e33eb8375d7153032384726727343dcd5e452b`. Downloaded artifact configuration includes `CONFIG_XEN_PV=y`.
- **Limits:** No real Xen Dom0 boot or lifecycle test has run. Build success does not prove runtime compatibility, isolation, or resource enforcement.
- **Confidence:** Source build and artifact inspection reproduced; real-host boot untested.

## 2027-01-02 — Assert effective PV mode and portable artifact digest

- **Question / hypothesis:** Checking Kconfig defaults alone does not prove the generated build actually selected PV; checksum manifests should not embed ephemeral runner paths.
- **Context:** Successful artifact from CI run 53233221311, branch commit `be2d871d95c38e22d826e8ae8b411bd295e68f2d`.
- **What was attempted:** Add CI assertions for `CONFIG_XEN_PV=y` and reject `CONFIG_XEN_HVMLITE=y` in the generated `.config`. Generate `SHA256SUMS` from within the artifact directory so the manifest records a relative filename.
- **Observed result:** The downloaded artifact's `.config` already contains `CONFIG_XEN_PV=y`; the earlier workflow had not explicitly asserted it. The earlier checksum manifest included an absolute ephemeral runner path.
- **Decision:** Make the effective configuration assertion and relative checksum path part of the next CI build.
- **Follow-up:** Run CI on the new commit and verify the artifact manifest.
- **Confidence:** Defects observed in the downloaded artifact; correction pending CI.

## 2027-01-02 — Verify the PV artifact and make smoke-test PASS teardown-dependent

- **Question / hypothesis:** The effective generated guest mode and artifact digest must be independently verifiable; a smoke test must not print PASS before teardown succeeds.
- **Context:** Branch head `f68dacbb3670bce7ce0473525fa8712ff8ac3ece`; CI run 53234317818.
- **Observed result:** Both CI jobs passed. Downloaded artifact ID 18439093084. Its generated config contains `CONFIG_PLAT_XEN=y`, `CONFIG_ARCH_X86_64=y`, and `CONFIG_XEN_PV=y`. The portable `SHA256SUMS` entry verified against the extracted kernel; SHA-256 `245eba63c2dacbeeb54dbfe4190b5c3a91003e3cc7d74be7dfffc376985d8e36`.
- **Failure / root cause:** The host smoke harness printed a PASS JSON record before its `finally` block destroyed the guest. If teardown then failed, the workflow would fail but the output would already contain a misleading PASS.
- **Decision:** Move PASS emission after explicit destroy and independent absence verification. Keep idempotent cleanup in `finally` for exceptional paths.
- **Follow-up:** Run CI on this correction; actual Xen host execution remains required.
- **Confidence:** Artifact configuration and digest independently verified; smoke-harness correction pending CI.
