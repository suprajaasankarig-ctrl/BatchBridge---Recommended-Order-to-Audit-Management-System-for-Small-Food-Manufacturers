# Next session tasks

Last successfully completed phase: excerpt-derived MVP and benchmark scenario implemented; automated tests and live local endpoint smoke checks passed.

1. Read the original seven-page PDF, especially sections 1–5. Reconcile the assumed master data, opening balances, state/GST rules, benchmark inputs, output figures, and page references in `REQUIREMENTS_TRACEABILITY.md`.
2. Obtain the original BatchBridge repository if this directory was not intended to start empty. Compare all source files before merging or replacing anything.
3. Confirm or revise the weighted-average costing and overhead rules against the brief; update expected cost and tests.
4. Implement posted-invoice credit-note cancellation and complete audit coverage for edits if required by the original statement.
5. Add master record edit/archive screens, supplier management, full role-by-role end-to-end tests, and report date filters/ageing buckets as required.
6. Run the project from a clean machine/setup using README steps; update the manifest and completion report with fresh evidence.
7. If submission is required, publish to a public repository with meaningful history, record the <=8 minute mobile/admin demo, and provide a hosted link if available.

Current verified test command: `python -m unittest discover -s tests -v` (10 passing tests). Current local start: `python -m app.seed --reset` followed by `python -m app.server`.
