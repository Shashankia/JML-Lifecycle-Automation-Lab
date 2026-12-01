# Database Design

Beginner-friendly SQLite schema plan for the JML Identity Lifecycle Management System.

---

## 1. Design Goals

- Store people, access rules, requests, approvals, and audit history
- Support Joiner, Mover, and Leaver workflows end to end
- Keep relationships clear and explainable in interviews
- Prefer simple, normalized tables over clever complexity
- Use SQLite for local demos; design so PostgreSQL migration later is possible

---

## 2. Entity Overview (Plain English)

| Concept | Meaning |
|---------|---------|
| **User** | Someone who can log into this web app (Admin, HR, Approver, etc.) |
| **Employee** | A workforce identity record being managed by JML |
| **Department** | Org unit (HR, Finance, Engineering, …) |
| **Job Role** | Job title/function used for access packaging |
| **Application** | A system people get access to (Email, VPN, HRIS, …) — simulated |
| **Access Package** | Bundle of applications/groups given to a department/role |
| **JML Request** | A Joiner, Mover, or Leaver ticket |
| **Approval** | Decision record on a request |
| **Identity Account** | Simulated directory account |
| **Entitlement** | Simulated app/group membership on an account |
| **Provisioning Task** | One automated step (create account, grant app, revoke app, …) |
| **Audit Event** | Security/history log entry |

---

## 3. Relationship Diagram (Text)

```text
departments ─────────┐
                     ├──< employees >──── identity_accounts ──< identity_entitlements >── applications
job_roles ───────────┘         │
                               │
users (app login) ─────────────┼── create/approve ── jml_requests ──< approvals
                               │                         │
access_packages ──< package_items >── applications       │
       │                                                 │
department_role_access (dept + role → package)           │
                                                         └──< provisioning_tasks

audit_events (references users / requests / employees as needed)
```

---

## 4. Tables and Fields

> Field types are SQLite-friendly. `INTEGER` boolean flags use `0/1`. Timestamps are ISO-8601 text or datetime.

### 4.1 `users` — Application login accounts

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | Auto-increment |
| username | TEXT UNIQUE NOT NULL | Login name |
| email | TEXT UNIQUE NOT NULL | |
| password_hash | TEXT NOT NULL | Never store plain passwords |
| full_name | TEXT NOT NULL | |
| role | TEXT NOT NULL | `admin`, `hr`, `approver`, `operator` |
| is_active | INTEGER NOT NULL DEFAULT 1 | Soft disable |
| created_at | TEXT NOT NULL | |
| last_login_at | TEXT NULL | |

**Indexes:** `username`, `email`, `role`

---

### 4.2 `departments`

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | |
| code | TEXT UNIQUE NOT NULL | e.g. `ENG`, `FIN` |
| name | TEXT NOT NULL | |
| description | TEXT NULL | |
| is_active | INTEGER NOT NULL DEFAULT 1 | |
| created_at | TEXT NOT NULL | |

---

### 4.3 `job_roles`

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | |
| code | TEXT UNIQUE NOT NULL | e.g. `ANALYST`, `MANAGER` |
| name | TEXT NOT NULL | |
| description | TEXT NULL | |
| is_active | INTEGER NOT NULL DEFAULT 1 | |
| created_at | TEXT NOT NULL | |

---

### 4.4 `employees` — Workforce records

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | |
| employee_number | TEXT UNIQUE NOT NULL | Business ID |
| first_name | TEXT NOT NULL | |
| last_name | TEXT NOT NULL | |
| work_email | TEXT UNIQUE NOT NULL | Target corporate email |
| department_id | INTEGER FK → departments.id | Current department |
| job_role_id | INTEGER FK → job_roles.id | Current job role |
| manager_user_id | INTEGER NULL FK → users.id | Approver linkage (optional) |
| employment_status | TEXT NOT NULL | `pending`, `active`, `on_leave`, `terminated` |
| hire_date | TEXT NULL | |
| termination_date | TEXT NULL | |
| created_at | TEXT NOT NULL | |
| updated_at | TEXT NOT NULL | |

**Indexes:** `employee_number`, `department_id`, `employment_status`

---

### 4.5 `applications` — Simulated target systems

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | |
| code | TEXT UNIQUE NOT NULL | e.g. `EMAIL`, `VPN`, `HRIS` |
| name | TEXT NOT NULL | |
| description | TEXT NULL | |
| sensitivity | TEXT NOT NULL DEFAULT `standard` | `standard`, `privileged` |
| is_active | INTEGER NOT NULL DEFAULT 1 | |

---

### 4.6 `access_packages` — Bundles of access

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | |
| code | TEXT UNIQUE NOT NULL | e.g. `ENG_DEFAULT` |
| name | TEXT NOT NULL | |
| description | TEXT NULL | |
| is_active | INTEGER NOT NULL DEFAULT 1 | |

---

### 4.7 `access_package_items` — Package contents

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | |
| access_package_id | INTEGER FK → access_packages.id | |
| application_id | INTEGER FK → applications.id | |
| access_level | TEXT NOT NULL DEFAULT `user` | e.g. `user`, `read`, `admin` |

**Unique:** (`access_package_id`, `application_id`)

---

### 4.8 `department_role_access` — Default package mapping

This table answers: “When someone joins Engineering as Analyst, what access do they get?”

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | |
| department_id | INTEGER FK → departments.id | |
| job_role_id | INTEGER FK → job_roles.id | |
| access_package_id | INTEGER FK → access_packages.id | |
| is_default | INTEGER NOT NULL DEFAULT 1 | |

**Unique:** (`department_id`, `job_role_id`)

---

### 4.9 `jml_requests` — Core lifecycle tickets

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | |
| request_type | TEXT NOT NULL | `joiner`, `mover`, `leaver` |
| status | TEXT NOT NULL | See status list below |
| employee_id | INTEGER NULL FK → employees.id | Null only if joiner creates employee later; prefer linking early |
| requested_by_user_id | INTEGER FK → users.id | |
| assigned_approver_user_id | INTEGER NULL FK → users.id | |
| effective_date | TEXT NULL | When change should apply |
| reason | TEXT NULL | Business justification |
| joiner_payload_json | TEXT NULL | Snapshot of proposed hire fields |
| mover_from_department_id | INTEGER NULL FK | |
| mover_to_department_id | INTEGER NULL FK | |
| mover_from_job_role_id | INTEGER NULL FK | |
| mover_to_job_role_id | INTEGER NULL FK | |
| leaver_last_working_day | TEXT NULL | |
| created_at | TEXT NOT NULL | |
| updated_at | TEXT NOT NULL | |
| completed_at | TEXT NULL | |

**Request status values:**

- `draft`
- `pending_approval`
- `approved`
- `rejected`
- `in_progress`
- `completed`
- `failed`
- `cancelled`

**Indexes:** `request_type`, `status`, `employee_id`, `created_at`

---

### 4.10 `approvals`

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | |
| jml_request_id | INTEGER FK → jml_requests.id | |
| approver_user_id | INTEGER FK → users.id | |
| decision | TEXT NOT NULL | `approved`, `rejected` |
| comments | TEXT NULL | |
| decided_at | TEXT NOT NULL | |

---

### 4.11 `identity_accounts` — Simulated directory accounts

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | |
| employee_id | INTEGER UNIQUE FK → employees.id | One primary account per employee in v1 |
| username | TEXT UNIQUE NOT NULL | |
| display_name | TEXT NOT NULL | |
| account_status | TEXT NOT NULL | `pending`, `active`, `disabled` |
| created_at | TEXT NOT NULL | |
| disabled_at | TEXT NULL | |
| last_provisioned_at | TEXT NULL | |

---

### 4.12 `identity_entitlements` — Simulated granted access

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | |
| identity_account_id | INTEGER FK → identity_accounts.id | |
| application_id | INTEGER FK → applications.id | |
| access_level | TEXT NOT NULL | |
| status | TEXT NOT NULL | `active`, `revoked` |
| granted_at | TEXT NOT NULL | |
| revoked_at | TEXT NULL | |
| source_request_id | INTEGER NULL FK → jml_requests.id | Why it was granted |

**Unique active entitlement:** enforce in service logic (one active row per account+app)

---

### 4.13 `provisioning_tasks`

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | |
| jml_request_id | INTEGER FK → jml_requests.id | |
| task_type | TEXT NOT NULL | See task types below |
| target_application_id | INTEGER NULL FK | |
| status | TEXT NOT NULL | `pending`, `running`, `success`, `failed`, `skipped` |
| message | TEXT NULL | Human-readable result |
| started_at | TEXT NULL | |
| finished_at | TEXT NULL | |
| attempt_count | INTEGER NOT NULL DEFAULT 0 | |

**Task types (examples):**

- `create_account`
- `enable_account`
- `disable_account`
- `grant_entitlement`
- `revoke_entitlement`
- `update_department`
- `update_job_role`
- `notify_complete` (optional stub)

---

### 4.14 `audit_events`

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | |
| event_time | TEXT NOT NULL | |
| actor_user_id | INTEGER NULL FK → users.id | Null for system jobs |
| action | TEXT NOT NULL | e.g. `REQUEST_CREATED`, `REQUEST_APPROVED` |
| entity_type | TEXT NOT NULL | e.g. `jml_request`, `employee`, `identity_account` |
| entity_id | INTEGER NULL | |
| details_json | TEXT NULL | Extra context (no secrets) |
| ip_address | TEXT NULL | If available from request |
| outcome | TEXT NOT NULL | `success`, `denied`, `failure` |

**Indexes:** `event_time`, `actor_user_id`, `action`, `entity_type`

Audit rows should be **append-only** in application logic (no update/delete UI).

---

## 5. Sample Seed Data Ideas (Demo Story)

### Departments
- Human Resources (`HR`)
- Engineering (`ENG`)
- Finance (`FIN`)
- Sales (`SAL`)

### Job Roles
- Analyst
- Engineer
- Manager
- Director

### Applications
- Corporate Email
- VPN
- HRIS Self-Service
- Finance ERP (privileged / Finance only)
- Source Code Repo (Engineering)

### Access Packages
- `ENG_DEFAULT` → Email, VPN, Source Code Repo
- `FIN_DEFAULT` → Email, VPN, Finance ERP
- `HR_DEFAULT` → Email, VPN, HRIS
- `SAL_DEFAULT` → Email, VPN

### Demo Users
- `admin` / Admin
- `hr.user` / HR
- `manager.eng` / Approver
- `iam.ops` / Operator

---

## 6. Integrity Rules (Enforce in Services)

1. Cannot approve your own request (configurable; recommended default).
2. Joiner cannot complete without a mapped access package (or explicit override by Admin).
3. Mover must specify at least one change (department and/or job role).
4. Leaver only allowed for employees not already `terminated`.
5. Do not grant new entitlements to `disabled` accounts.
6. Revoking access marks entitlements `revoked` rather than hard-deleting history.
7. Password hashes and session secrets never appear in `audit_events.details_json`.

---

## 7. Why SQLite Is Enough for This Portfolio Phase

| Pros | Considerations |
|------|----------------|
| Zero install friction for demos | Single-writer; fine for local demo |
| Easy backup (copy one file) | Not for multi-server production scale |
| Great for Pytest temp DBs | Move to PostgreSQL later if needed |

Schema naming and foreign keys are kept standard so migration tools can move to PostgreSQL later without redesigning concepts.

---

## 8. Future Graph Integration Note (Not Built Now)

When Microsoft Graph is added later, we may add tables such as:

- `external_identity_links` (local employee ↔ Entra object ID)
- `sync_jobs` / `sync_results`

Early phases intentionally omit these so the core JML engine stays clear.

---

## 9. Summary

The database is built around three pillars:

1. **Who the person is** (`employees`, departments, roles)
2. **What access they should have** (packages and mappings)
3. **How access changes safely** (requests → approvals → tasks → audit)

This model directly supports Joiner, Mover, and Leaver without needing live cloud directories in the first milestones.
