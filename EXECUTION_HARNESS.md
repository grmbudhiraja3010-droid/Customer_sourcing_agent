# Execution harness

- Write, execute mutations, and delete only within this repository.
- Commit working increments for cohort/schema, agent and MCP tools, adversarial tests, and dashboard.
- Never weaken or delete a failing assertion to make checks pass. Report approved, policy-stopped, and fraud-flagged counts with precise definitions; categories may overlap.
- After three consecutive identical failures, stop retrying and inspect logs and architecture to address the cause.
- Before delivery run the test suite, start the service, check the dashboard and API over HTTP, and inspect one end-to-end borrower trace.

These are project execution rules, not an operating system security boundary. Enforce the filesystem jail through the runner's permissions and working directory.
