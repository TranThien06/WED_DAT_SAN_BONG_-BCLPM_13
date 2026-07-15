import pytest

def test_full_booking_flow(client):
    # 1. Login as manager to obtain manager authorization token
    mgr_login = client.post(
        "/api/auth/login",
        json={"email": "manager@gmail.com", "password": "123456"}
    )
    assert mgr_login.status_code == 200
    mgr_token = mgr_login.json()["token"]

    # 2. Create stadium
    stadium_res = client.post(
        "/api/manager/stadiums",
        json={
            "stadium_name": "Sân Vận Động Test Cầu Giấy",
            "province": "Hà Nội",
            "district": "Cầu Giấy",
            "ward": "Dịch Vọng",
            "address": "123 Cầu Giấy, Hà Nội",
            "description": "Sân cỏ nhân tạo chất lượng cực cao",
            "thumbnail": "https://stadium-image-url.png"
        },
        headers={"Authorization": mgr_token}
    )
    assert stadium_res.status_code == 200
    stadium_id = stadium_res.json()["stadium_id"]
    assert stadium_id is not None

    # 3. Create a field (pitch size 7, type_id=2)
    field_res = client.post(
        "/api/manager/fields",
        json={
            "stadium_id": stadium_id,
            "field_name": "Sân Nhỏ A1",
            "type_id": 2
        },
        headers={"Authorization": mgr_token}
    )
    assert field_res.status_code == 200
    assert field_res.json()["message"] == "Thêm sân bóng nhỏ và tạo bảng giá thành công!"

    # 4. Create a service (water bottles, stock = 100)
    service_res = client.post(
        "/api/manager/services",
        json={
            "stadium_id": stadium_id,
            "service_name": "Nước khoáng Lavie",
            "price": 10000.0,
            "stock_quantity": 100
        },
        headers={"Authorization": mgr_token}
    )
    assert service_res.status_code == 200

    # 5. Fetch stadium details to get service_id
    details_res = client.get(f"/api/stadiums/{stadium_id}")
    assert details_res.status_code == 200
    details_data = details_res.json()
    assert len(details_data["fields"]) == 1
    assert len(details_data["services"]) == 1
    service_id = details_data["services"][0]["service_id"]

    # 6. Login as customer
    cust_login = client.post(
        "/api/auth/login",
        json={"email": "customer@gmail.com", "password": "123456"}
    )
    assert cust_login.status_code == 200
    cust_token = cust_login.json()["token"]

    # 7. Check slots availability for tomorrow (assume WEEKDAY date e.g. 2026-07-20)
    test_date = "2026-07-20"
    slots_res = client.get(f"/api/stadiums/{stadium_id}/slots?date={test_date}")
    assert slots_res.status_code == 200
    slots_data = slots_res.json()
    assert len(slots_data) > 0
    
    # Assert slot_id=4 is initially available with count 1
    slot_4 = next(s for s in slots_data if s["id"] == 4)
    assert slot_4["isBooked"] is False
    assert slot_4["available_fields_count"] == 1

    # 8. Place a booking for slot_id=4 with 2 water bottles
    booking_res = client.post(
        "/api/bookings",
        json={
            "stadium_id": stadium_id,
            "booking_date": test_date,
            "slot_id": 4,
            "payment_method": "CASH",
            "note": "Nhờ chuẩn bị áo pitch",
            "services": [{"service_id": service_id, "quantity": 2}]
        },
        headers={"Authorization": cust_token}
    )
    assert booking_res.status_code == 200
    booking_data = booking_res.json()
    assert booking_data["message"] == "Đặt sân thành công!"
    booking_id = booking_data["booking_id"]

    # 9. Verify slot 4 is now fully booked (available fields count is 0)
    slots_res2 = client.get(f"/api/stadiums/{stadium_id}/slots?date={test_date}")
    slots_data2 = slots_res2.json()
    slot_4_after = next(s for s in slots_data2 if s["id"] == 4)
    assert slot_4_after["isBooked"] is True
    assert slot_4_after["available_fields_count"] == 0

    # 10. Attempt to double-book the same slot (should fail)
    fail_booking_res = client.post(
        "/api/bookings",
        json={
            "stadium_id": stadium_id,
            "booking_date": test_date,
            "slot_id": 4,
            "payment_method": "CASH",
            "note": "Double book test",
            "services": []
        },
        headers={"Authorization": cust_token}
    )
    assert fail_booking_res.status_code == 400
    assert "khung giờ này vừa mới có người đặt" in fail_booking_res.json()["detail"]

    # 11. Cancel the booking
    cancel_res = client.put(
        f"/api/bookings/{booking_id}/cancel",
        headers={"Authorization": cust_token}
    )
    assert cancel_res.status_code == 200

    # 12. Verify slot 4 is open again
    slots_res3 = client.get(f"/api/stadiums/{stadium_id}/slots?date={test_date}")
    slots_data3 = slots_res3.json()
    slot_4_final = next(s for s in slots_data3 if s["id"] == 4)
    assert slot_4_final["isBooked"] is False
    assert slot_4_final["available_fields_count"] == 1
