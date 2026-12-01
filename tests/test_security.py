def test_audit_mutations_rejected(client, login):
    login(client, "admin", "Admin123!")
    response = client.delete("/audit/")
    assert response.status_code == 405


def test_operator_cannot_approve(client, login):
    login(client, "operator", "Operator123!")
    response = client.get("/approvals/")
    assert response.status_code == 403
