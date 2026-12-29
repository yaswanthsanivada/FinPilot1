# FinPilot Repository Audit

## A. Current architecture

- Streamlit `st.Page` / `st.navigation` shell in `app.py`.
- Four UI pages: Overview, Costing & 3D, Budget & Variance, and Data & Reports.
- SQLite connection and schema setup in `database.py`.
- Pure formulas in `modules/costing.py` and `modules/budgeting.py`.
- CSV/XLSX normalization and Excel/PDF output in `modules/io_reports.py`.
- Central constants in `modules/config.py`.
- Local SQLite database at `FinPilot/data/finpilot.db`.
- Streamlit Community Cloud entry point at `FinPilot/app.py`.

## B. Existing feature inventory

- Product cost and marginal costing calculations.
- Interactive 3D profit surface and 2D CVP chart.
- Budget add, edit, delete, period/category filtering.
- Budget and actual variance display.
- CSV/XLSX import with header aliases and partial-row skipping.
- In-memory Excel/PDF downloads.
- Recent budget and scenario records.

## C. Missing features

- User registration, login, logout, password hashing, roles, and authorization.
- Business/workspace ownership and cross-business data isolation.
- Revenue, operating expense, profitability, inventory, and cash-flow records.
- Production batches and documented costing methods.
- Cost variance, product and department profitability.
- Inventory movement reconciliation and valuation.
- Cash movement workflows and cash-flow forecasting.
- Cost-leakage alerts and grounded AI assistant.
- Scenario comparison and sensitivity workflows.
- Import history, duplicate detection, and transaction preview.
- Audit logs and database backup/recovery documentation.

## D. Financial calculation issues

- Cost variance classification is hardcoded as an expense variance.
- Revenue variance needs the inverse favorable/unfavorable interpretation.
- Zero budgets should be `N/A`, not artificial zero percentages.
- Costing and marginal-costing inputs need explicit negative and missing-value validation.
- Gross profit and contribution are currently separate concepts, but UI wording must keep them explicit.
- Margin of safety uses quantity-minus-break-even-units in some calculator paths; the accounting service should use verified sales quantities and sales values consistently.
- Financial values use floats in database/UI code. Financial calculations should use validated decimal or integer-cent arithmetic where appropriate.

## E. Security issues

- No authentication or role model.
- No business/workspace foreign-key ownership.
- SQLite queries and UI are not currently scoped to a business or user.
- No audit trail for financial mutations.
- No server-side permission checks.
- No secrets configuration for future AI providers.

## F. Database problems

- SQLite is suitable for local deployment but is not durable under free ephemeral hosting.
- The schema is not normalized for the full platform.
- No unique constraints or indexes for core financial entities.
- The current migration mechanism is ad hoc and should become versioned.
- Database writes are not business-isolated.
- Float numeric columns are less suitable than integer minor units or decimal text for financial precision.

## G. Testing gaps

- The existing 11 tests cover basic costing, variance, database CRUD, and import normalization.
- Missing tests cover revenue variance, zero budgets, negative inputs, break-even boundaries, inventory reconciliation, cash movements, data isolation, imports, permissions, and reports.

## H. Recommended migration strategy

1. Preserve existing `budgets` and `scenarios` records through additive migrations.
2. Introduce centralized decimal formula validation.
3. Add business, user, membership, role, and audit tables.
4. Add profitability, inventory, cash, and alert repositories.
5. Add service-layer authorization and workspace scoping.
6. Move PostgreSQL support behind a database adapter while retaining SQLite locally.
7. Add versioned migrations and seed data only as explicitly identified demo data.

## I. Prioritized implementation plan

1. Correct expense/revenue variance and financial boundary validation.
2. Add normalized repositories and migration phases.
3. Implement profitability and core cash/inventory records.
4. Add cost alerts and a provider-independent AI interface.
5. Upgrade scenarios and reporting.
6. Implement authentication, roles, isolation, audit logs, and backups.
7. Run unit, integration, and workflow QA and update deployment documentation.

## Phase 1–4 implementation status

Implemented:

- Audit documentation and migration strategy.
- Expense/revenue-aware variance logic with zero-budget `N/A` percentages.
- Negative cost and stock validation.
- Workspace-scoped budget, scenario, revenue, expense, inventory, and cash repositories.
- Profitability, inventory, cash-flow, and deterministic intelligence services.
- Profitability, inventory, cash-flow, intelligence, and administration UI pages.
- PBKDF2 password hashing and business membership records.
- 21-passing unit tests at the end of the first implementation pass.

Remaining:

- Full PostgreSQL adapter and Alembic migrations.
- Complete FIFO valuation, supplier records, batch/process costing, and stock transfers.
- Service-layer permission enforcement across every mutation.
- AI provider interface and controlled conversational assistant.
- Import history, duplicate detection, and transaction-safe import preview.
- Full PDF/Excel report variants and end-to-end workflow tests.
