# Test evidence and Evidence Intelligence

Moved out of `SKILL.md` to keep the always-loaded instructions short. Read this when importing test results, reviewing evidence freshness, or verifying an audit handoff.

## Collect existing test evidence (opt-in)

```bash
python -m projectmirror audit /path/to/repo --spec /path/to/approved-requirements.md \
  --approved-spec --mode deep --junit /path/to/junit.xml
# Add --test-map /path/to/reviewed-test-mapping.json ONLY after reviewing exact criterion links and revision.
```

JUnit XML is imported **without executing tests**. Without a reviewed mapping file, it stays in `junit-candidates.json` and cannot produce verification claims. Mapping IDs and stated revision are checked; the tool cannot attest when the test ran or whether its assertions prove the criterion. See `docs/guides/junit-evidence.md` in a source checkout. Never treat generated candidate links as reviewed requirement mappings. See `docs/getting-started.md` and `docs/guides/audit-modes.md` when using the source checkout.

## Evidence Intelligence (v0.5 development preview)

Audits now also write **evidence passports, an investigation queue, assumption debt, explicit specification conflicts, freshness metadata, readiness status, and a review-only approval draft**. These are summaries of available data, **not newly observed behavior or permission to run tests**. A `--changed-path src/file.py` audit can produce a limited possible-impact preview from manually reviewed links. A `--journeys path/to/journeys.json` argument imports user-supplied journey steps linked only to existing observations; no browser runs.

The audit's `audit-handoff.json` contains SHA-256 hashes of its output artifacts; `python -m projectmirror verify-handoff --out /path/to/audit` verifies byte integrity only, not the origin or authority of a result. Use a fresh output directory for each audit; reusing an old report folder is rejected to prevent mixed-revision evidence.

See `docs/guides/evidence-intelligence.md` and `docs/ROADMAP_NEXT.md` in the source repository. Features such as auto-running Playwright, signed approvals, cross-repository contracts, and mutation testing are **future work**.
