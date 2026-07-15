import pytest

def test_register_success(client):
    # Register customer
    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test User",
            "email": "testuser@gmail.com",
            "phone": "0123456789",
            "password": "password123",
            "role": "CUSTOMER"
        }
    )
    assert response.status_code == 200
    assert response.json()["message"] == "Đăng ký thành công"
    assert "user_id" in response.json()

def test_register_duplicate_email(client):
    # Try register again with same email
    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Another User",
            "email": "testuser@gmail.com",
            "phone": "0987654321",
            "password": "password123",
            "role": "CUSTOMER"
        }
    )
    assert response.status_code == 400
    assert "Email hoặc số điện thoại đã được sử dụng" in response.json()["detail"]

def test_register_invalid_role(client):
    # Try register with role ADMIN (disallowed from public registration)
    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Hack Admin",
            "email": "hackadmin@gmail.com",
            "phone": "0909090909",
            "password": "password123",
            "role": "ADMIN"
        }
    )
    assert response.status_code == 400
    assert "Quyền người dùng không hợp lệ" in response.json()["detail"]

def test_login_success(client):
    # Login with the registered user
    response = client.post(
        "/api/auth/login",
        json={
            "email": "testuser@gmail.com",
            "password": "password123"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "Đăng nhập thành công"
    assert "token" in data
    assert data["user"]["email"] == "testuser@gmail.com"

def test_login_wrong_password(client):
    response = client.post(
        "/api/auth/login",
        json={
            "email": "testuser@gmail.com",
            "password": "wrongpassword"
        }
    )
    assert response.status_code == 400
    assert "Email hoặc mật khẩu không chính xác" in response.json()["detail"]

def test_get_profile_authenticated(client):
    # Perform login to get token
    login_res = client.post(
        "/api/auth/login",
        json={
            "email": "testuser@gmail.com",
            "password": "password123"
        }
    )
    token = login_res.json()["token"]
    
    # Get profile using token
    response = client.get(
        "/api/auth/me",
        headers={"Authorization": token}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "testuser@gmail.com"
    assert data["full_name"] == "Test User"

def test_get_profile_unauthenticated(client):
    response = client.get("/api/auth/me")
    assert response.status_code == 401
    assert "Chưa đăng nhập" in response.json()["detail"]

def test_update_profile(client):
    # Login to get token
    login_res = client.post(
        "/api/auth/login",
        json={
            "email": "testuser@gmail.com",
            "password": "password123"
        }
    )
    token = login_res.json()["token"]
    
    # Update profile info
    update_res = client.put(
        "/api/auth/me",
        json={
            "full_name": "Updated Name",
            "phone": "0123456788",
            "avatar": "https://avatar.url"
        },
        headers={"Authorization": token}
    )
    assert update_res.status_code == 200
    assert update_res.json()["message"] == "Cập nhật thông tin thành công"
    
    # Fetch profile again to verify
    me_res = client.get(
        "/api/auth/me",
        headers={"Authorization": token}
    )
    assert me_res.status_code == 200
    assert me_res.json()["full_name"] == "Updated Name"
    assert me_res.json()["phone"] == "0123456788"
