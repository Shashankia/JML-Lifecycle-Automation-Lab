# Security Design

Security controls for the Automated Identity Lifecycle Management System (JML), explained in beginner-friendly language.

This project must demonstrate that an IAM engineer thinks about **identity, access, and audit** — not only features.

---

## 1. Security Objectives

| Objective | Meaning in this project |
|-----------|-------------------------|
| **Confidentiality** | Only authorized roles see employee/request data |
| **Integrity** | Access changes happen only through approved workflows |
| **Accountability** | Every important action is attributable via audit logs |
| **Least privilege** | Users and employees get only the access they need |
| **Defense in depth** | UI checks alone are never enough; backend enforces rules |

---

## 2. Threat Model (Lightweight)

### Assets to Protect
- Login credentials and session cookies
- Employee personal/work data
- Approval decisions
- Identity account state and entitlements
- Audit logs (attackers love to delete evidence)
- App secrets (Flask `SECRET_KEY`, future API keys)

### Main Threats and Mitigations

| Threat | Example | Mitigation |
|--------|---------|------------|
| Stolen password | Credential stuffing | Password hashing (Werkzeug/bcrypt), account disable flag |
| Session hijack | Cookie theft | Secure cookie flags, HttpOnly, SameSite |
| CSRF | Hidden “approve” call from another site | Flask-WTF CSRF tokens on state-changing requests |
| Privilege escalation | HR calling admin-only URL | Server-side RBAC decorators on every sensitive route |
| Tampered input | SQL/HTML injection in forms | Parameterized ORM queries, validation, output escaping |
| Unauthorized provisioning | Direct engine call without approval | Engines callable only from approved workflow paths |
| Audit erasure | Delete logs to hide misuse | No delete API for audits; append-only app logic |
| Secret leakage | API keys in Git | `.env` + `.gitignore`; `.env.example` only |
| Access creep | Mover without revoke | Mover workflow computes revoke set first |

> Note: This is a portfolio/local system. We still implement controls as if reviewers will inspect the code.

---

## 3. Authentication Design

### Login
- Username + password form
- Passwords stored as **one-way hashes** only
- Failed login attempts logged (without recording the password)

### Sessions
- Server-side session managed by Flask
- `SECRET_KEY` loaded from environment variable (never hardcoded)
- Cookie settings (when running in hardened/demo-secure mode):
  - `HttpOnly=True` (JavaScript cannot read cookie)
  - `SameSite=Lax` (basic CSRF helper)
  - `Secure=True` when HTTPS is enabled

### Logout
- Clears session
- Audit event `USER_LOGOUT`

### Account State
- `users.is_active=0` blocks login even with correct password

---

## 4. Authorization Design (RBAC)

### Application Roles

| Role | Capabilities (planned) |
|------|------------------------|
| **admin** | Full configuration, all dashboards, retry failed tasks, manage users |
| **hr** | Create/manage employees; create JML requests; view HR dashboards |
| **approver** | View assigned/pending approvals; approve/reject |
| **operator** | View provisioning task outcomes; retry failed technical tasks; limited employee read |

### Enforcement Rules
1. Check role on the **server** for every sensitive route
2. Do not rely on hiding buttons in HTML
3. Prefer a shared decorator style:
   - `@login_required`
   - `@role_required("admin", "hr")`
4. Object-level checks where needed:
   - Approver may only act on `pending_approval` requests
   - Optional: only the assigned approver may decide

### Least Privilege for Workforce Access
- Default entitlements come from department + role mapping
- No “give all apps” shortcut in normal Joiner flow
- Privileged applications marked `sensitivity=privileged` and highlighted in approval UI

---

## 5. CSRF Protection

- Enable CSRF globally for form posts and state-changing actions
- Include CSRF token in all forms
- Reject missing/invalid tokens
- APIs (if added later) use a separate auth strategy; browser forms always use CSRF

---

## 6. Input Validation

Validate early in routes/services:

- Required fields
- Length limits
- Email format
- Allowed enum values (`request_type`, `status`, roles)
- Foreign key existence (department/role IDs must be real)
- Date sanity (e.g., termination not before hire)

Never trust client-side JavaScript validation alone.

### Output Safety
- Use Jinja2 auto-escaping (default) to reduce XSS risk
- Do not mark untrusted content as `|safe`

---

## 7. Secrets Management

| Secret | Storage |
|--------|---------|
| Flask `SECRET_KEY` | Environment variable / `.env` (gitignored) |
| Future Graph client secret | Environment variable only |
| Demo passwords | Seed script hashes them; README uses placeholders |

Provide `.env.example`:

```text
FLASK_ENV=development
SECRET_KEY=change-me-to-a-long-random-value
DATABASE_URL=sqlite:///data/jml.db
```

Never commit real `.env` files.

---

## 8. Audit Trail Design

### What Must Be Audited
- Login success/failure
- Logout
- Create/update employee
- Create/submit JML request
- Approve/reject
- Each provisioning/deprovisioning task result
- Role/permission administration changes
- Authorization denials on sensitive actions

### Audit Record Contents
- When
- Who (actor)
- Action name
- Target entity
- Outcome (`success`, `denied`, `failure`)
- Non-sensitive details JSON

### Audit Protections
- No end-user UI to edit/delete audit rows
- Admin can view/export only
- Keep messages free of passwords, tokens, raw secrets

---

## 9. Workflow Security Controls

### Joiner
- Cannot provision without approval
- Blocks duplicate identities
- Grants only mapped package

### Mover
- Requires approval before entitlement changes
- Revokes removed access (anti-creep control)
- Shows before/after access to approver

### Leaver
- Requires approval
- Disables account + revokes all entitlements
- Blocks new grants to disabled accounts

### Separation of Duties (Simple Version)
- Requester and approver should be different users by default
- Admin override (if allowed later) must be explicitly audited as override

---

## 10. Secure Session & Route Hardening Checklist

During implementation, verify:

- [ ] Anonymous users redirected to login for protected pages
- [ ] Wrong role receives 403 (not 200 with empty page only)
- [ ] CSRF fails closed
- [ ] Password hashes never logged
- [ ] Error pages do not leak stack traces in non-debug mode
- [ ] Database file not publicly downloadable via static routes
- [ ] `.git` / `.env` not served

---

## 11. Testing Security (Pytest)

Planned security tests:

1. Unauthenticated access to admin/HR routes → redirect or 401/403
2. HR cannot reach admin-only configuration endpoints
3. Approver cannot approve with invalid CSRF token
4. Self-approval blocked
5. Leaver disables account and leaves zero active entitlements
6. Mover removes old department privileged app
7. Audit event written on approve and on denied authorization

Security tests are part of “done,” not an afterthought.

---

## 12. Future Microsoft Graph Security Notes (Not Implemented Now)

When Graph integration is added in a later phase:

- Use app registration with **least-privilege Graph permissions**
- Store tenant ID / client ID / client secret in environment variables
- Prefer certificate-based auth if moving beyond demo secrets
- Never create/delete real users without an explicit isolated demo tenant and written approval
- Log Graph request IDs in audit details (no access tokens)

Early phases use the **simulated identity store** only.

---

## 13. Security Design Summary

This system treats JML as a privileged business process:

1. Authenticate strongly enough for a demo-grade web app
2. Authorize every sensitive action with RBAC
3. Protect state changes with CSRF + validation
4. Change access only through approved workflows
5. Record an audit trail suitable for investigation and interviews

That combination is what hiring managers expect from an IAM-oriented portfolio project.
