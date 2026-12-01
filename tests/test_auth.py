def test_login_page(client):
    response = client.get("/login")
    assert response.status_code == 200
    assert b"JML Lifecycle" in response.data


def test_login_success_and_logout(client, login):
    response = login(client, "admin", "Admin123!")
    assert response.status_code == 200
    assert b"Admin dashboard" in response.data

    logout = client.post("/logout", follow_redirects=True)
    assert logout.status_code == 200
    assert b"Sign in" in logout.data or b"JML Lifecycle" in logout.data


def test_bad_login_rejected(client, login):
    response = login(client, "admin", "wrong-password")
    assert b"Invalid username or password" in response.data
