# Development Roadmap

Phased plan for building the Automated Identity Lifecycle Management System (JML).

**Status update:** Phases 1–4 application code is implemented. Phase 5 (Graph) remains optional and not started.

---

## Guiding Principles

1. Build a working vertical slice early (login → joiner → approve → provision → audit)
2. Prefer clarity over cleverness
3. Secure defaults from day one (RBAC, CSRF, hashed passwords)
4. Keep Microsoft Graph out of early phases
5. Each phase ends with demoable acceptance criteria

---

## Phase Overview

| Phase | Name | Outcome |
|-------|------|---------|
| 0 | Planning & Design | Documents + agreed architecture (**done**) |
| 1 | Foundation | Flask app skeleton, auth, DB models, seed data (**done**) |
| 2 | Joiner MVP | End-to-end onboarding with approval + provisioning (**done**) |
| 3 | Mover + Leaver | Transfers and offboarding engines (**done**) |
| 4 | Dashboards, Reports, Hardening | Admin/HR UX, reports, security polish, tests (**done**) |
| 5 (Optional) | Microsoft Graph Adapter | Isolated demo-tenant integration (no early use) |

---

## Phase 0 — Planning & Design (Current)

### Deliverables
- [x] `README.md`
- [x] `PROJECT_ARCHITECTURE.md`
- [x] `DATABASE_DESIGN.md`
- [x] `JML_WORKFLOWS.md`
- [x] `SECURITY_DESIGN.md`
- [x] `DEVELOPMENT_ROADMAP.md`

### Exit Criteria
- You review and approve the design
- You explicitly ask to start implementation

---

## Phase 1 — Foundation (Application Skeleton)

### Goals
Create a secure, runnable base with no full JML automation yet.

### Work Items
1. Create folder structure from README proposal
2. Add `requirements.txt` and virtualenv instructions
3. Implement Flask app factory + config via environment variables
4. Set up SQLite + models for core tables
5. Implement login/logout with password hashing
6. Implement RBAC decorators
7. Enable CSRF protection
8. Create seed script (departments, roles, apps, packages, demo users)
9. Basic authenticated home/dashboard placeholders
10. Initial Pytest setup (`test_auth`, `test_rbac`)

### Acceptance Criteria
- App starts locally with `.env`
- Demo users can log in by role
- Unauthorized roles are blocked from admin routes
- Database initializes and seeds cleanly
- No secrets committed to Git

### Demo Script
Login as admin/HR/approver and show different access to placeholder menus.

---

## Phase 2 — Joiner MVP (First Full Lifecycle Slice)

### Goals
Prove the core IAM loop: request → approve → provision → audit.

### Work Items
1. Employee create/list/detail (HR)
2. Access package mapping admin screens (Admin)
3. Joiner request form + validation
4. Approval queue + approve/reject
5. Provisioning engine (create account + grant package)
6. Request detail page with task list
7. Audit events for joiner path
8. Tests for joiner happy path and rejection path

### Acceptance Criteria
- HR can submit joiner request
- Approver can approve/reject
- Approval creates active identity + expected entitlements
- Rejection creates no entitlements
- Audit log shows the story

### Demo Script
Onboard a new Engineering hire and show account + app grants.

---

## Phase 3 — Mover and Leaver

### Goals
Complete the full JML set and prevent access creep / orphan accounts.

### Work Items
1. Mover request form + before/after access preview
2. Access diff calculation (grant/revoke/keep)
3. Mover engine (revoke old → update org fields → grant new)
4. Leaver request form
5. Deprovisioning engine (revoke all → disable account → terminate employee)
6. Guardrails (no grant to disabled accounts; block conflicting open requests)
7. Failed-task visibility + basic retry for operators
8. Tests for mover diff behavior and leaver completeness

### Acceptance Criteria
- Mover removes old-only access and adds new-only access
- Shared access (e.g., Email) remains
- Leaver leaves account disabled with zero active entitlements
- All paths audited

### Demo Script
Use one employee for Joiner → Mover → Leaver story in one sitting.

---

## Phase 4 — Dashboards, Reports, Hardening, Portfolio Polish

### Goals
Make the project interview-ready and operationally clear.

### Work Items
1. Admin dashboard (pending approvals, failed tasks, counts)
2. HR dashboard (employees by status, open requests)
3. Reports page (joiners/movers/leavers by period; access changes)
4. Audit log filter/search
5. UX cleanup (consistent layout, helpful empty states)
6. Expand Pytest coverage (CSRF, RBAC matrix, workflow edge cases)
7. README quickstart + screenshots section
8. Optional simple architecture diagram image in `docs/diagrams/`

### Acceptance Criteria
- Non-technical reviewer can understand demos from dashboards alone
- Security tests pass consistently
- Project documentation matches running behavior

---

## Phase 5 — Optional Microsoft Entra ID / Graph Integration

> Only after Phases 1–4 are solid. Requires your explicit go-ahead and a safe demo tenant.

### Goals
Show cloud IAM integration skills without rewriting the core engine.

### Work Items (High Level)
1. Create adapter interface used by provisioning/deprovisioning engines
2. Implement Local Simulator adapter (already primary)
3. Implement Graph adapter skeleton (auth via env vars)
4. Map local employee ↔ external object id
5. Limited operations in isolated demo tenant (e.g., create guest/test user, disable account) **only with your approval**
6. Feature flag to enable/disable Graph path
7. Extra audit fields for external correlation IDs

### Hard Rules
- No real production tenant changes
- No hardcoded client secrets
- Default mode remains local simulator

### Acceptance Criteria
- System still works fully offline with simulator
- Graph mode documented as optional and isolated

---

## Suggested Milestone Timeline (Flexible)

Assuming part-time portfolio pace:

| Milestone | Approx. Focus |
|-----------|---------------|
| Week 1 | Phase 1 foundation |
| Week 2 | Phase 2 joiner MVP |
| Week 3 | Phase 3 mover + leaver |
| Week 4 | Phase 4 polish + tests + README demo guide |
| Later | Phase 5 optional Graph |

Exact dates are flexible; acceptance criteria matter more than calendar speed.

---

## Definition of Done (Per Feature)

A feature is done only when:

1. It works through the UI for the intended role
2. Backend authorization is enforced
3. Important actions are audited
4. At least one happy-path automated test exists (for core flows)
5. README/docs updated if behavior changed meaningfully

---

## Risk List and Mitigations

| Risk | Mitigation |
|------|------------|
| Scope creep into full IGA product | Stick to JML + approvals + simulator |
| Mixing Project 1 code | Keep this folder fully independent |
| Delayed security | CSRF/RBAC/hashing in Phase 1 |
| Fragile demos | Seed script + scripted demo path |
| Graph complexity too early | Gate behind Phase 5 approval |

---

## Immediate Next Step After Your Approval

When you say to start coding, implementation should begin with **Phase 1 only**:

1. Scaffold the Flask project structure
2. Add dependencies and `.gitignore` / `.env.example`
3. Implement models + auth + RBAC + CSRF
4. Seed demo data
5. Prove login and role separation with Pytest

No Joiner automation coding until Phase 1 acceptance is met, unless you request a faster combined slice.

---

## Approval Gate

Please review:

1. README and folder structure
2. Architecture
3. Database design
4. JML workflows
5. Security design
6. This roadmap

**Reply with approval (and any changes you want)** before application code is written.
