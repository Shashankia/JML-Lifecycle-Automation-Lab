# JML Workflows

Step-by-step **Joiner**, **Mover**, and **Leaver** designs in beginner-friendly language.

JML = **Joiner / Mover / Leaver** — the three classic identity lifecycle events every IAM program must handle.

---

## Shared Workflow Skeleton

Every request type uses the same safety pattern:

```text
1. Create request (HR / authorized role)
2. Validate input and business rules
3. Submit for approval
4. Approver decides (approve / reject)
5. If approved → run automation engine tasks
6. Update employee + identity store
7. Write audit events at each important step
8. Show final status on dashboards / reports
```

**Rule of thumb:** No permanent access change without an approved request (except carefully controlled Admin break-glass actions, if added later and fully audited).

---

## Status Model (All Request Types)

| Status | Meaning |
|--------|---------|
| `draft` | Saved but not submitted |
| `pending_approval` | Waiting in approval queue |
| `approved` | Approved; automation not finished yet |
| `rejected` | Denied; no access changes |
| `in_progress` | Provisioning / deprovisioning tasks running |
| `completed` | All required tasks succeeded |
| `failed` | One or more required tasks failed; needs review |
| `cancelled` | Withdrawn before completion |

---

## 1. JOINER Workflow (New Employee Onboarding)

### Business Goal
A new hire gets an identity and the **minimum** access needed for their department and job role — only after approval.

### Actors
- **HR:** Creates and submits joiner request
- **Approver / Manager:** Approves or rejects
- **System (Provisioning Engine):** Creates account and grants access package
- **Admin / Operator:** Investigates failures

### Step-by-Step

1. **HR opens “New Joiner” form**
   - Enters: name, work email, employee number, department, job role, hire date, manager, reason
2. **System validates**
   - Required fields present
   - Email / employee number not already used
   - Department and job role exist and are active
   - Default access package mapping exists for department + role
3. **Request saved**
   - Employee record may be created with status `pending`
   - JML request type = `joiner`, status = `pending_approval`
   - Audit: `JOINER_REQUEST_CREATED`
4. **Approver reviews**
   - Sees proposed identity + proposed access package contents
5. **Decision**
   - **Reject:** status `rejected`; employee remains not active; audit `JOINER_REJECTED`
   - **Approve:** status `approved` → immediately moves to `in_progress`; audit `JOINER_APPROVED`
6. **Provisioning Engine tasks**
   - Create `identity_account` (status `active`)
   - Set employee `employment_status = active`
   - For each app in access package: create `grant_entitlement` task and grant it
   - Mark each task success/failure
7. **Completion**
   - If all required tasks succeed → request `completed`
   - If any required task fails → request `failed` (partial grants remain visible for cleanup)
   - Audit: `JOINER_COMPLETED` or `JOINER_FAILED`

### Joiner Sequence (Text)

```text
HR                Approver              Provisioning Engine           DB / Identity Store
│                    │                         │                           │
│ Create Joiner ─────▶                         │                           │
│                    │                         │◀── save pending request ──│
│                    │ Review + Approve ───────▶                           │
│                    │                         │── create account ─────────▶
│                    │                         │── grant package apps ─────▶
│                    │                         │── write audit/tasks ──────▶
│◀────────────── completed / failed status ────│                           │
```

### Joiner Acceptance Checks
- Unapproved joiner cannot receive entitlements
- Approved joiner receives only mapped package access (least privilege baseline)
- Duplicate email/employee number blocked
- Full audit trail exists

---

## 2. MOVER Workflow (Department / Role Change)

### Business Goal
When someone changes team or job, **old access is removed** and **new access is assigned** in a controlled way so leftover privileges do not accumulate (“access creep”).

### Actors
- **HR** (or authorized Manager): Creates mover request
- **Approver:** Approves transfer/role change
- **System:** Revokes old package entitlements, grants new ones, updates employee org fields

### Step-by-Step

1. **Create Mover request** for an `active` employee
   - Select new department and/or new job role
   - Effective date + reason
2. **System validates**
   - Employee is active
   - At least one of department/role actually changes
   - Target department/role active
   - New access package mapping exists
3. **Compute access diff (important IAM concept)**
   - **Current entitlements** (from identity store)
   - **Old package** (based on current dept/role)
   - **New package** (based on target dept/role)
   - Entitlements to **revoke** = in old set but not in new set
   - Entitlements to **grant** = in new set but not in old set
   - Entitlements to **keep** = intersection
4. **Submit for approval** with a clear before/after access preview
5. **Approver decision**
   - Reject → no changes
   - Approve → `in_progress`
6. **Mover engine tasks (order matters)**
   1. Revoke entitlements marked for removal
   2. Update employee department/job role
   3. Grant new entitlements
   4. Record task results
7. **Completion / failure** handling same pattern as Joiner
8. **Audit events**
   - `MOVER_REQUEST_CREATED`
   - `MOVER_APPROVED` / `MOVER_REJECTED`
   - `ENTITLEMENT_REVOKED` / `ENTITLEMENT_GRANTED`
   - `MOVER_COMPLETED` / `MOVER_FAILED`

### Why Revoke-Before-Grant?

For many enterprise controls, removing standing access first reduces the window where a user holds both old and new privileged access. For this project:

- Default policy: **revoke removed items first, then grant new items**
- Document this as an intentional security design choice

### Mover Acceptance Checks
- Old department-only apps are revoked
- New department apps are granted
- Unchanged shared apps (e.g., Email) remain active
- Employee org fields match the new assignment after completion

---

## 3. LEAVER Workflow (Offboarding)

### Business Goal
When employment ends, access must stop quickly and completely. Orphaned active accounts are a top real-world IAM risk.

### Actors
- **HR:** Initiates leaver request
- **Approver:** Confirms offboarding
- **Deprovisioning Engine:** Disables account and revokes access
- **Admin:** Confirms no remaining active entitlements

### Step-by-Step

1. **Create Leaver request** for an active (or on_leave) employee
   - Last working day / effective date
   - Reason (resignation, termination, contract end, etc.)
2. **Validate**
   - Employee not already `terminated`
   - No conflicting open joiner/mover in progress (block or warn — recommend **block**)
3. **Approval**
   - Approver confirms identity and date
4. **Deprovisioning Engine tasks (order matters)**
   1. Revoke all active entitlements
   2. Disable identity account (`account_status = disabled`)
   3. Set employee `employment_status = terminated` and `termination_date`
   4. Mark tasks complete
5. **Post-check**
   - Zero active entitlements remain
   - Account is disabled
6. **Audit**
   - `LEAVER_REQUEST_CREATED`
   - `LEAVER_APPROVED` / `LEAVER_REJECTED`
   - `ENTITLEMENT_REVOKED` (per app or summarized)
   - `ACCOUNT_DISABLED`
   - `LEAVER_COMPLETED` / `LEAVER_FAILED`

### Leaver Sequence (Text)

```text
HR → pending_approval → Approver approves → Deprovisioning Engine
      → revoke apps → disable account → mark employee terminated → audit → completed
```

### Leaver Acceptance Checks
- Disabled accounts cannot receive new grants
- All app access revoked
- Employee status terminated
- Action is fully auditable

---

## 4. Approval Workflow (Cross-Cutting)

### Happy Path
1. Request enters `pending_approval`
2. Approver opens queue (only allowed roles)
3. Approver views details + access impact
4. Approver approves with optional comment
5. Engine starts automatically

### Rejection Path
1. Approver rejects with comment
2. Status `rejected`
3. No provisioning/deprovisioning mutations
4. HR can create a new corrected request

### Controls
- Only users with `approver` or `admin` role can decide (final rule set in Security Design)
- Optional: assigned approver must match `assigned_approver_user_id`
- Self-approval disabled by default

---

## 5. Provisioning vs Deprovisioning Engines

| Engine | Used By | Main Jobs |
|--------|---------|-----------|
| **Provisioning Engine** | Joiner; Mover (grants) | Create/enable account, grant entitlements |
| **Deprovisioning Engine** | Leaver; Mover (revokes) | Revoke entitlements, disable account |

Both engines should:

- Create explicit `provisioning_tasks` rows (even for deprovision actions)
- Be idempotent where practical (running twice should not corrupt state)
- Write clear task messages for demos and troubleshooting

---

## 6. Failure and Retry Philosophy

Examples of failures:

- Missing access package mapping at runtime
- Attempt to grant to disabled account
- Database constraint conflict

Design response:

1. Mark the specific task `failed`
2. Mark request `failed` if required tasks failed
3. Keep partial state visible
4. Allow Admin/Operator to **retry failed tasks** after fixing root cause (Phase 3+)
5. Always audit failures

---

## 7. Dashboard Views Tied to Workflows

### HR Dashboard
- Open joiner/mover/leaver requests
- Employees by status
- Upcoming effective dates

### Approver Queue
- Items waiting for decision
- Aging / oldest first

### Admin / Operator
- Failed tasks
- Completed JML volume
- Accounts disabled this week

### Audit / Reports
- Joiners completed this month
- Movers with privileged app changes
- Leavers with confirmation that access is zero

---

## 8. Example End-to-End Demo Script (For Portfolio)

1. Login as HR → create Joiner for “Alex Engineer” in Engineering
2. Login as Approver → approve
3. Show Alex account active with Email + VPN + Source Code
4. Create Mover: Engineering → Finance Analyst
5. Approve → show Source Code revoked, Finance ERP granted, Email kept
6. Create Leaver for Alex
7. Approve → show account disabled and all entitlements revoked
8. Open Audit Log and walk through the story

This single story demonstrates the entire IAM lifecycle.

---

## 9. Out of Scope for Early Workflow Phases

- Real Microsoft Entra user creation
- Real mailbox provisioning
- Multi-stage approvals (can be added later)
- Automatic HRIS file ingest
- Time-based future scheduling daemon (can start with manual “effective date” fields and run-now behavior)

---

## 10. Summary

| Workflow | Creates | Changes | Removes | Key Risk Controlled |
|----------|---------|---------|---------|---------------------|
| Joiner | Account + starter access | — | — | Unauthorized onboarding |
| Mover | New access | Dept/role | Old access | Access creep |
| Leaver | — | Status terminated | Account + all access | Orphan accounts |

Together, these workflows are the heart of the project and map directly to real IAM Engineer responsibilities.
