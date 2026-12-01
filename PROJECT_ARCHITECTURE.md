# Project Architecture

Beginner-friendly design overview for the **Automated Identity Lifecycle Management System (JML)**.

---

## 1. Big Picture (In Simple Words)

Think of the system as a **digital HR + IT access desk**:

1. Someone (usually HR) submits a request: hire, transfer, or offboard.
2. An approver reviews it.
3. If approved, an **engine** creates, changes, or removes access.
4. Every action is written to an **audit log**.

Nothing important happens silently. Approvals and logs are first-class design requirements.

```text
┌─────────────┐     ┌──────────────┐     ┌─────────────────────┐     ┌──────────────────┐
│  Web UI     │────▶│  Flask API   │────▶│  JML Services       │────▶│  SQLite Database │
│  (HTML/JS)  │◀────│  Blueprints  │◀────│  (Joiner/Mover/     │◀────│  + Simulated     │
│             │     │  + AuthZ     │     │   Leaver engines)   │     │    Identity Store│
└─────────────┘     └──────────────┘     └─────────────────────┘     └──────────────────┘
                                                    │
                                                    ▼
                                           ┌──────────────────┐
                                           │  Audit / Reports │
                                           └──────────────────┘
```

---

## 2. Architecture Style

We will use a **layered modular monolith**:

- One Flask application (easy to run and demo)
- Clear layers so logic is not mixed into HTML templates
- Easy to explain in interviews
- Ready to grow later (for example, Graph API adapters)

### Layers

| Layer | Responsibility | Example |
|-------|----------------|---------|
| **Presentation** | Pages and forms | Admin dashboard, approval queue |
| **API / Routes** | HTTP endpoints, input intake | `/jml/joiner`, `/approvals/<id>/approve` |
| **Authorization** | Who is allowed to call what | Role checks, ownership checks |
| **Services** | Business rules | Joiner approval → provision access |
| **Data / Models** | Persist information | Employees, requests, audit events |
| **Simulated Identity Store** | Fake “directory” of accounts | Active/inactive accounts, group memberships |

---

## 3. Main Components

### 3.1 Authentication Module
- Login / logout
- Secure session cookies
- Password hashing (never store plain text passwords)

### 3.2 Authorization Module (RBAC)
- Roles such as Admin, HR, Approver, Operator
- Decorators and helpers that block unauthorized actions on the **server side**

### 3.3 Employee Management
- Create and update employee profiles
- Link employees to departments and job roles
- Track employment status: `active`, `pending`, `transferred`, `terminated`

### 3.4 JML Request Module
- Create Joiner / Mover / Leaver requests
- Track request status: `draft`, `pending_approval`, `approved`, `rejected`, `in_progress`, `completed`, `failed`

### 3.5 Approval Management
- Queue of pending requests
- Approve / reject with comments
- Enforce who can approve (for example, manager or admin)

### 3.6 Access Catalog
- Departments
- Job roles
- Access packages (bundles of apps/groups)
- Mapping: department + role → default access package

### 3.7 Provisioning Engine
- After Joiner or Mover approval:
  - Create or update simulated account
  - Assign application entitlements / groups
  - Record task results (success / failure)

### 3.8 Deprovisioning Engine
- After Leaver approval (and for Mover old-access cleanup):
  - Disable account
  - Revoke application access
  - Record task results

### 3.9 Audit Service
- Append-only style logging of security-relevant events
- Who, what, when, on which record, outcome

### 3.10 Dashboards & Reports
- Admin: system health, pending requests, failed provisioning
- HR: employee lifecycle status
- Reports: joiners this month, leavers, access changes, approval SLAs (simple counts first)

---

## 4. Request Lifecycle (Generic)

All JML request types follow the same skeleton:

```text
Create Request → Validate → Submit for Approval → Approve/Reject
       → If Approved: Run Engine Tasks → Mark Completed / Failed → Audit Everything
```

Differences by type:

| Type | Main engine work |
|------|------------------|
| **Joiner** | Create identity + assign starter access |
| **Mover** | Remove old access + assign new access (+ optional role update) |
| **Leaver** | Disable identity + revoke all access |

Detailed steps are in `JML_WORKFLOWS.md`.

---

## 5. Simulated Identity Store (Important Concept)

In early phases we **do not** call Microsoft Graph.

Instead we keep a local “directory” in SQLite tables, for example:

- `identity_accounts` — username, status (`active` / `disabled`)
- `identity_entitlements` — which apps/groups an account has

This lets us practice real IAM ideas (provision / deprovision) safely without touching real cloud accounts.

Later (optional phase), a **Graph Adapter** can replace or sit beside this simulator.

```text
Provisioning Engine
        │
        ├──▶ Local Simulator Adapter  (Phase 1–4)
        │
        └──▶ Microsoft Graph Adapter  (Future phase only)
```

---

## 6. Frontend Architecture

- Server-rendered pages with **Jinja2** templates (simple and reliable for portfolio demos)
- Shared `base.html` layout (nav, flash messages, CSRF token)
- Small amounts of JavaScript for UX (confirm dialogs, filters)
- Separate CSS for clean dashboards (professional, not flashy)

Suggested main screens:

1. Login
2. Admin Dashboard
3. HR Dashboard
4. Employee List / Detail
5. Create Joiner / Mover / Leaver Request
6. Approval Queue
7. Request Detail (timeline of tasks)
8. Audit Log Viewer
9. Reports

---

## 7. Backend Application Factory Pattern

Flask will use an **app factory**:

- `create_app()` builds the app
- Config comes from environment variables
- Blueprints register routes
- Extensions (DB, CSRF, login manager) initialize once

Benefits:

- Easier testing (create app with test config)
- Cleaner configuration
- Industry-standard Flask style

---

## 8. Data Flow Example (Joiner)

```text
HR user fills Joiner form
        │
        ▼
Flask route validates input + CSRF + role=HR
        │
        ▼
joiner_service.create_request(...)
        │
        ▼
Request saved as pending_approval + audit event
        │
        ▼
Approver opens Approval Queue and approves
        │
        ▼
approval_service.approve(...)
        │
        ▼
provisioning_engine.run_joiner_tasks(...)
   - create identity_account
   - assign department access package
   - write provisioning_task rows
        │
        ▼
Request marked completed + audit events
```

---

## 9. Error Handling Philosophy

- Validation errors → show friendly messages, do not process
- Authorization failures → HTTP 403, log attempt
- Provisioning task failure → mark task failed, keep request visible for retry/investigation
- Unexpected errors → log details server-side; show generic message to user

Never expose stack traces or secrets in the browser.

---

## 10. Testing Architecture

Pytest will cover:

- Authentication and session behavior
- RBAC denial cases
- Joiner / Mover / Leaver happy paths
- Rejection paths
- CSRF rejection for unsafe methods
- Audit events created for key actions

Tests use a temporary SQLite database so real demo data is never damaged.

---

## 11. Future Extension Points (Design Now, Build Later)

| Extension | How architecture supports it |
|-----------|------------------------------|
| Microsoft Graph provisioning | Adapter interface behind provisioning engine |
| Email notifications | Notification service hooked after approval events |
| Manager self-service | Extra blueprint + permissions |
| REST API for automation | Separate API blueprint with token auth (later) |
| Multi-company / tenants | Add `tenant_id` columns when needed |

We design seams early so Phase 5+ does not require a rewrite.

---

## 12. Non-Goals for Core Architecture

- Not a full enterprise IGA product (SailPoint/Saviynt replacement)
- Not real-time sync with every SaaS app
- Not production multi-region deployment
- Not live Entra mutations in early phases

The goal is a **credible, secure, demoable JML system** that proves IAM engineering thinking.

---

## 13. Summary

| Design Choice | Why |
|---------------|-----|
| Modular monolith | Easy to run, explain, and test |
| Service layer | Keeps business rules out of routes |
| Simulated identity store | Safe practice of provision/deprovision |
| Shared request + approval model | Consistent JML handling |
| Audit everywhere | Interview-ready compliance story |
| Adapter seam for Graph | Future integration without redesign |

See also: `DATABASE_DESIGN.md`, `JML_WORKFLOWS.md`, `SECURITY_DESIGN.md`, `DEVELOPMENT_ROADMAP.md`.
