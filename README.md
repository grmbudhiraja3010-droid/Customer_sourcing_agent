# Customer Sourcing Sandbox

The primary use case is customer sourcing. The 90/10 co-lending calculation is an optional illustrative comparison. The direct-sourcing scenario assumes costs and funnel counts; its calculated savings and yield are not measured results.

The overview charts compare assumed acquisition costs and show counts that can overlap. Open **Borrower journey** to see a decision, reasons, recommended next action, permissions, integrity review, affordability, contact status and readiness. The technical event record and policy references are under the expandable audit section. The model and cost outputs are scenario estimates, not evidence of a real campaign impact.

The adversarial bottleneck tests in `tests/test_bottlenecks.py` cover missing AA and bureau permissions, forged policy citations, false prequalification after a statement mismatch, incorrect verification readiness, and an affordability threshold boundary. Run them with `python -m unittest discover -s tests -p test_bottlenecks.py -v`. They are designed to expose failures; passing them is not a claim of production readiness.

The borrower workflow runs a deterministic critic with up to three corrections and a fail-closed outcome if issues remain. The strategy comparison reruns the same synthetic cohort at a proposed FOIR threshold and reports differences in prequalification. It does not update live lender policy or demonstrate conversion lift. The policy corpus includes clearly identified fictional demo rules and a sample rate card alongside public references; it is not a comprehensive legal or bank policy knowledge base.

A local, zero-PII **decision-support prototype** for testing a bank/NBFC lead sourcing journey on synthetic Indian borrower profiles. It runs without third-party packages, cloud keys, external model calls, or real AA/GST/bureau/WhatsApp connections.

## What it demonstrates

- A deterministic, auditable state-machine workflow: synthetic intent → explicit-consent gate → integrity/fraud checks → cash-flow and policy triage → outreach suppression/draft → readiness checklist → bounded safety review.
- A 1,000-profile default cohort with exact seeded scenario mix: 18% prime, 35% borderline, 30% policy-reject, 17% adversarial. It includes messy profiles across Ludhiana, Mohali, Indore, Surat, Coimbatore, Pune and Delhi. These are generated assumptions, not observed Indian credit data.
- Synthetic anomalies: opening/closing mismatches, high related-party GST ratios, repeated NACH bounces, PAN/Aadhaar name mismatch, missing AA/GST consent, DND, duplicate attribution, multi-lender DSA submissions, incomplete documents and prompt-injection replies. Anomalies also occur outside the adversarial class.
- Co-lending economics with **90% bank / 10% partner principal participation**. Interest, estimated loss and funding cost are allocated pro-rata; CAC, sourcing fee, estimated bank hurdle, and partner yield are reported separately. 90/10 does not mean campaign-spend split.
- Local policy retrieval with source links and paragraph references; small summarized passages are included for demonstration. The source is the authority, not this prototype.
- A JSON-RPC stdio MCP server exposes cohort summary, borrower trace, and policy search tools.
- A responsive dashboard connected to the local API, including funnel, co-lending economics, trace, source-quality signals, evidence-derived recommendations, policy search and same-cohort FOIR simulation.

## Run locally

Requires Python 3.10+; there are no pip dependencies.

```powershell
cd E:\Final_AIP_Project\BA_for_msme\Customer_sourcing
python scripts\generate_cohort.py
python -m unittest discover -s tests -v
python -m eval.run_eval
python -m src.sourcing.app
```

Open **http://127.0.0.1:8765/**. API endpoints: `/api/health`, `/api/summary`, `/api/borrowers`, `/api/borrowers/SYN-000001/trace`, `/api/recommendations`, `/api/policy/search?q=explicit%20consent`, and `POST /api/simulate`.

The same Python server serves both the dashboard and API; no separate frontend server is required. Use the four dashboard tabs for the portfolio overview, individual borrower journey, sourcing opportunities, and policy scenarios. The journey displays each workflow stage and its audit evidence.

The CSV generator writes `data/synthetic_cohort.csv`; evaluation writes `reports/cohort_evaluation.json`. Both are generated outputs and ignored by Git.

## MCP server

Run from the repository root with `python scripts\mcp_server.py`. It speaks newline-delimited JSON-RPC over stdio (initialize, tools/list, tools/call). Tools include `cohort_summary`, `borrower_trace`, consent-gated `mock_aa_cashflow`, `mock_gst_lookup`, `mock_bureau_check`, `whatsapp_preview` (preview/suppression only), and `policy_search`. The mock India-Stack tools never access production services. Configure this command in an MCP client as a local stdio server; do not expose it to the network.

Example initialize request:

```json
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"local-test","version":"1"}}}
```

## Three demo scenarios

Use the borrower dropdown in the **Live Agent Trace** panel. It selects available examples by generated profile attributes; IDs are stable for the default seed but are discoverable from `/api/borrowers`.

1. **Eligible/prequalified example:** select the first clean `auto_prequalified_demo`. The panel shows the 90/10 illustrative allocation and a readiness checklist. This is not an approval or sanction.
2. **Tampered statement rejection/review:** select a lead whose flags include `STATEMENT_BALANCE_MISMATCH`. The integrity agent reports the reconciliation difference; policy triage stops it for manual review.
3. **Strategy recommendation:** inspect the source and city panels. Each recommendation states its measured denominator/evidence and a proposed experiment. The simulator lets you change the FOIR threshold and compare this generated cohort again; it makes no conversion-lift claim.

For the exact default-seed IDs shown in the UI, run `python scripts\demo_scenarios.py`; it prints one clean prequalification/readiness example, one statement-mismatch case, and one prompt-injection case. The strategy view is cohort-level and appears in the same dashboard.

## Synthetic evaluation and limits

`python -m eval.run_eval` reports precision/recall against the generator's scenario label and counts of flags. The label is not a default/repayment outcome; consequently those metrics only measure alignment with generator rules. It is not model validation. A cohort test should not be interpreted as a prediction of real-world approval, fraud, conversion, CAC, NPA or yield.

The decision engine is intentionally deterministic and rule-based. The “agents” are separate auditable workflow stages, not autonomous credit officers and not LLM personas. The RAG corpus is a small retrieval demo, not an exhaustive legal knowledge base. MCP tools expose only synthetic/local information. No message is sent; DND or missing marketing consent suppresses drafting. No Video-KYC, KFS issuance, credit bureau lookup, account aggregation, GSTN, CIBIL, DigiLocker or WhatsApp connection occurs. No borrower is sanctioned.

Before any real deployment, the lender and counsel must validate the applicable RBI co-lending and digital lending rules, KFS, DPDP obligations, AA consent artefacts, data minimisation/residency, TRAI contact controls, credit policy, fair-lending impact, model governance, security, auditability and vendor oversight. Do not put real PII or financial statements in this sandbox.

## Policy references

- RBI, [Reserve Bank of India (Digital Lending) Directions, 2025](https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=12848)
- RBI, [NBFC - Account Aggregator Directions](https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=10598)
- RBI, [Key Facts Statement for Loans & Advances](https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=12618)
- MeitY, [Digital Personal Data Protection framework](https://www.meity.gov.in/data-protection-framework)
- TRAI, [Telecom Commercial Communications](https://www.trai.gov.in/consumer-info/telecom-commercial-communications)

These references provide research starting points. This application is not legal advice or evidence of compliance.
