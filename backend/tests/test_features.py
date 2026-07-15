import pytest

def test_matchmaking_and_reviews_flow(client):
    # 1. Login as Manager to create stadium & field
    mgr_login = client.post(
        "/api/auth/login",
        json={"email": "manager@gmail.com", "password": "123456"}
    )
    mgr_token = mgr_login.json()["token"]

    stadium_res = client.post(
        "/api/manager/stadiums",
        json={
            "stadium_name": "Sân Cáp Kèo FC Cầu Giấy",
            "province": "Hà Nội",
            "district": "Cầu Giấy",
            "ward": "Dịch Vọng",
            "address": "456 Cầu Giấy, Hà Nội",
            "description": "Sân cỏ nhân tạo chất lượng tốt",
            "thumbnail": "https://stadium-image-url.png"
        },
        headers={"Authorization": mgr_token}
    )
    stadium_id = stadium_res.json()["stadium_id"]

    client.post(
        "/api/manager/fields",
        json={
            "stadium_id": stadium_id,
            "field_name": "Sân Nhỏ B1",
            "type_id": 1 # Sân 5
        },
        headers={"Authorization": mgr_token}
    )

    # Get details to fetch field_id
    details_res = client.get(f"/api/stadiums/{stadium_id}")
    field_id = details_res.json()["fields"][0]["field_id"]

    # 2. Login as Customer
    cust_login = client.post(
        "/api/auth/login",
        json={"email": "customer@gmail.com", "password": "123456"}
    )
    cust_token = cust_login.json()["token"]

    # 3. Test Matchmaking Post Creation
    match_post_res = client.post(
        "/api/find_matches",
        json={
            "field_id": field_id,
            "match_date": "2026-07-22",
            "slot_id": 3,
            "team_name": "FC Bách Khoa",
            "required_players": 3,
            "content": "Cần tìm đối đá giao hữu sân 5 trình độ trung bình."
        },
        headers={"Authorization": cust_token}
    )
    assert match_post_res.status_code == 200
    post_id = match_post_res.json()["post_id"]
    assert post_id is not None

    # Verify post is in the open matches list
    matches_list_res = client.get("/api/find_matches")
    assert matches_list_res.status_code == 200
    matches_data = matches_list_res.json()
    post = next(p for p in matches_data if p["post_id"] == post_id)
    assert post["team_name"] == "FC Bách Khoa"
    assert post["required_players"] == 3

    # Try closing the post using another account (should fail or return 403 if unauthenticated/unauthorized)
    # Login as another manager who doesn't own this post
    fake_mgr_login = client.post(
        "/api/auth/login",
        json={"email": "staff@gmail.com", "password": "123456"}
    )
    fake_mgr_token = fake_mgr_login.json()["token"]
    
    close_fail_res = client.put(
        f"/api/find_matches/{post_id}/close",
        headers={"Authorization": fake_mgr_token}
    )
    assert close_fail_res.status_code == 403

    # Close post successfully using owner's token
    close_success_res = client.put(
        f"/api/find_matches/{post_id}/close",
        headers={"Authorization": cust_token}
    )
    assert close_success_res.status_code == 200

    # Verify post is closed (no longer returned in open matches list)
    matches_list_res2 = client.get("/api/find_matches")
    matches_data2 = matches_list_res2.json()
    assert not any(p["post_id"] == post_id for p in matches_data2)

    # 4. Test Reviews Module
    # Submit review
    review_res = client.post(
        "/api/reviews",
        json={
            "stadium_id": stadium_id,
            "rating": 5,
            "comment": "Sân đẹp, phục vụ nước uống lạnh chu đáo!"
        },
        headers={"Authorization": cust_token}
    )
    assert review_res.status_code == 200
    assert review_res.json()["message"] == "Đăng đánh giá công!" or "Đăng đánh giá thành công!" in review_res.json()["message"]

    # Try submitting duplicate review (should fail)
    duplicate_review_res = client.post(
        "/api/reviews",
        json={
            "stadium_id": stadium_id,
            "rating": 4,
            "comment": "Đánh giá lần hai."
        },
        headers={"Authorization": cust_token}
    )
    assert duplicate_review_res.status_code == 400
    assert "đã đánh giá sân bóng này rồi" in duplicate_review_res.json()["detail"]

    # Test invalid rating limits (should fail)
    invalid_review_res = client.post(
        "/api/reviews",
        json={
            "stadium_id": stadium_id,
            "rating": 6,
            "comment": "Đánh giá 6 sao."
        },
        headers={"Authorization": cust_token}
    )
    assert invalid_review_res.status_code == 400
    assert "Đánh giá sao phải từ 1 đến 5" in invalid_review_res.json()["detail"]
