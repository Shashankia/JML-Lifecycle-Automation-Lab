def test_hr_cannot_open_admin_catalog(client, login):
    login(client, "hr.user", "Hr123!")
    response = client.get("/admin/catalog")
    assert response.status_code == 403


def test_viewer_role_approver_cannot_create_joiner(client, login):
    login(client, "approver", "Approver123!")
    response = client.get("/jml/joiner")
    assert response.status_code == 403


def test_unauthenticated_employees_redirects(client):
    response = client.get("/employees/")
    assert response.status_code in (302, 401)
    assert "/login" in response.headers.get("Location", "")


def test_approver_cannot_access_audit(client, login):
    login(client, "approver", "Approver123!")
    response = client.get("/audit/")
    assert response.status_code == 403
