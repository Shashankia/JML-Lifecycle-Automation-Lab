# JML Lifecycle Automation Lab

A practical Identity and Access Management (IAM) project that demonstrates employee identity lifecycle management through **Joiner, Mover, and Leaver (JML)** workflows.

The application demonstrates how employee onboarding, role or department changes, offboarding, approval workflows, access provisioning, and audit logging can be managed through a centralized identity automation system.

> **Honesty note:** This is a local portfolio/lab system, not a production IGA platform. Microsoft Graph / Entra ID integration is not enabled.

---

## Project Overview

The JML Lifecycle Automation Lab simulates an enterprise IAM environment where employee identity changes follow structured workflows and approval processes.

It focuses on automating identity lifecycle operations while maintaining visibility into employee records, provisioning activities, and audit history.

---

## Screenshots — JML Workflow

### Login

![Login](docs/screenshots/01-login.png)

### Admin dashboard

![Admin dashboard](docs/screenshots/02-admin-dashboard.png)

### Joiner — request submitted

![Joiner request](docs/screenshots/05-joiner-request-submitted.png)

### Employees after provisioning

![Employees](docs/screenshots/10-employees-list.png)

### Mover — approval queue

![Mover approval](docs/screenshots/15-mover-approval-queue.png)

### Leaver — approval decision

![Leaver approval](docs/screenshots/25-leaver-approval.png)

### Audit log

![Audit log](docs/screenshots/30-audit-log.png)

Additional workflow screenshots are available under [`docs/screenshots/`](docs/screenshots/).

---

## Key Features

### 1. Joiner – Employee Onboarding
- Create new employee records.
- Capture employee number, name, work email, department, job role, and hire date.
- Assign an approver to onboarding requests.
- Submit requests for approval.
- Execute account creation and entitlement provisioning tasks after approval.

### 2. Mover – Employee Role or Department Changes
- Initiate employee transfer or role-change requests.
- Update department and job role.
- Route requests through the approval workflow.
- Support access updates based on employee changes.

### 3. Leaver – Employee Offboarding
- Initiate employee offboarding requests.
- Process employee separation workflows.
- Support account deactivation and access revocation.
- Maintain an audit trail of offboarding activities.

### 4. Approval Management
- Dedicated approval workflow.
- Separate requester and approver activities.
- Track request status.
- Support approval-based lifecycle operations.

### 5. Employee Management
- View employee records.
- Track department, job role, and employment status.
- Manage employee lifecycle information.

### 6. Provisioning Tasks
- Account creation tasks.
- Entitlement assignment tasks.
- Access-related provisioning operations.
- Track task execution status and results.

### 7. Audit Logging
- Track lifecycle activities.
- Record approval and provisioning events.
- Review operation results.
- Maintain visibility into identity-related changes.

---

## Application Modules

- Admin
- HR
- Joiner
- Mover
- Leaver
- Approvals
- Employees
- Requests
- Reports
- Audit
- Access Catalog

---

## Technology Stack

- Python
- Flask, Flask-SQLAlchemy, Flask-Login, Flask-WTF
- HTML, CSS (Jinja2 templates)
- SQLite (local simulated directory + app data)
- Pytest

---

## Quick start

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python run.py
```

Open: `http://127.0.0.1:5001`

### Demo users (local lab only)

| Username | Password | Role |
|----------|----------|------|
| `admin` | `Admin123!` | Admin |
| `hr.user` | `Hr123!` | HR |
| `approver` | `Approver123!` | Approver |
| `operator` | `Operator123!` | Operator |

Passwords are hashed at seed time. Change them before any shared demo.

### Tests

```powershell
pytest
```

---

## Sample JML Workflow

```text
JOINER
  |
  v
Create Employee Request
  |
  v
Approver Review
  |
  v
Approval
  |
  v
Account Creation
  |
  v
Entitlement Provisioning
  |
  v
Audit Logging
```

```text
MOVER
  |
  v
Employee Change Request
  |
  v
Approver Review
  |
  v
Approval
  |
  v
Access Update
  |
  v
Audit Logging
```

```text
LEAVER
  |
  v
Offboarding Request
  |
  v
Approval / Authorization
  |
  v
Account Deactivation
  |
  v
Access Revocation
  |
  v
Audit Logging
```

---

## Testing Performed

The following functional workflows were manually tested:

| Test Scenario | Result |
|---|---|
| Admin login | Passed |
| Joiner request creation | Passed |
| Joiner approval | Passed |
| Account provisioning | Passed |
| Entitlement assignment | Passed |
| Mover request and approval | Passed |
| Employee record update | Passed |
| Leaver workflow | Passed |
| Audit log verification | Passed |

*Note: Functional testing results do not independently establish production-grade security. Authorization and security testing should be documented separately.*

---

## IAM Concepts Demonstrated

- Identity Lifecycle Management
- Joiner-Mover-Leaver (JML)
- Role-Based Access Control (RBAC)
- Identity Provisioning
- Access Entitlement Management
- Approval Workflows
- Least Privilege
- Audit Logging
- Employee Offboarding

---

## Learning Outcomes

Through this project, I gained practical exposure to:

- Understanding employee identity lifecycle workflows.
- Managing employee onboarding, transfers, and offboarding.
- Understanding approval-based access management.
- Tracking account provisioning and entitlement operations.
- Understanding the importance of audit trails in IAM environments.

---

## Future Improvements

- Integrate Microsoft Entra ID / Microsoft Graph API for cloud provisioning.
- Add multi-stage approvals and email notifications.
- Expand automated security and access-review reporting.
- Production hardening (HTTPS termination, secret vault, rate limits).

---

## Disclaimer

This project is developed for educational and IAM portfolio purposes. It is a lab simulation and should not be considered production-ready without additional security assessment, testing, and hardening.
