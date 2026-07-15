from fastapi import APIRouter, Depends, HTTPException
from app.models import BookingRequest, UpdateBookingStatusRequest
from app.database import execute_query, get_db_connection
from app.routes.dependencies import get_current_user_id

router = APIRouter(tags=["bookings"])

@router.post("/api/bookings")
def create_booking(req: BookingRequest, user = Depends(get_current_user_id)):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # 1. Find an available field in the stadium for the slot and date
        cursor.execute(
            """SELECT field_id, type_id FROM fields 
               WHERE stadium_id = ? AND status = 'AVAILABLE'""", (req.stadium_id,)
        )
        fields = cursor.fetchall()
        if not fields:
            raise HTTPException(status_code=400, detail="Sân bóng không có sân đấu nào hoạt động")
            
        available_field_id = None
        for f in fields:
            fid = f["field_id"]
            cursor.execute(
                """SELECT booking_id FROM bookings 
                   WHERE field_id = ? AND booking_date = ? AND slot_id = ? AND status != 'CANCELLED'""",
                (fid, req.booking_date, req.slot_id)
            )
            booked = cursor.fetchone()
            if not booked:
                available_field_id = fid
                break
                
        if not available_field_id:
            raise HTTPException(status_code=400, detail="Xin lỗi, khung giờ này vừa mới có người đặt. Vui lòng chọn giờ khác.")
            
        # 2. Get pricing for this slot
        cursor.execute("SELECT strftime('%w', ?)", (req.booking_date,))
        day_of_week = int(cursor.fetchone()[0])
        day_type = "WEEKEND" if day_of_week in [0, 6] else "WEEKDAY"
        
        cursor.execute(
            "SELECT price FROM field_prices WHERE field_id = ? AND slot_id = ? AND day_type = ?",
            (available_field_id, req.slot_id, day_type)
        )
        price_row = cursor.fetchone()
        price_slot = 600000.0 if not price_row else price_row["price"]
            
        # 3. Calculate service costs & verify stock
        total_amount = price_slot
        services_to_insert = []
        for s in req.services:
            cursor.execute("SELECT price, stock_quantity, service_name FROM services WHERE service_id = ? AND status = 1", (s.service_id,))
            service = cursor.fetchone()
            if not service:
                raise HTTPException(status_code=400, detail=f"Dịch vụ ID {s.service_id} không tồn tại")
            if service["stock_quantity"] < s.quantity:
                raise HTTPException(status_code=400, detail=f"Dịch vụ {service['service_name']} không đủ hàng trong kho")
                
            total_amount += service["price"] * s.quantity
            services_to_insert.append((s.service_id, s.quantity, service["price"]))
            
        # 4. Insert Booking
        deposit_amount = total_amount * 0.3
        cursor.execute(
            """INSERT INTO bookings (customer_id, field_id, booking_date, slot_id, total_amount, deposit_amount, status, note)
               VALUES (?, ?, ?, ?, ?, ?, 'PENDING', ?)""",
            (user["user_id"], available_field_id, req.booking_date, req.slot_id, total_amount, deposit_amount, req.note)
        )
        booking_id = cursor.lastrowid
        
        # 5. Insert Booking Services & Update Stock
        for service_id, qty, unit_price in services_to_insert:
            cursor.execute(
                "INSERT INTO booking_services (booking_id, service_id, quantity, unit_price) VALUES (?, ?, ?, ?)",
                (booking_id, service_id, qty, unit_price)
            )
            cursor.execute(
                "UPDATE services SET stock_quantity = stock_quantity - ? WHERE service_id = ?",
                (qty, service_id)
            )
            
        # 6. Insert Payment
        payment_status = "SUCCESS" if req.payment_method in ["MOMO", "VNPAY", "BANKING"] else "PENDING"
        trans_code = f"TXN-{booking_id}-{int(total_amount)}"
        cursor.execute(
            """INSERT INTO payments (booking_id, amount, payment_method, transaction_code, payment_status, paid_at)
               VALUES (?, ?, ?, ?, ?, datetime('now'))""",
            (booking_id, total_amount, req.payment_method, trans_code, payment_status)
        )
        
        conn.commit()
        booking_code = f"SF-{booking_id:05d}"
        return {
            "message": "Đặt sân thành công!",
            "booking_id": booking_id,
            "booking_code": booking_code,
            "total_amount": total_amount,
            "deposit_amount": deposit_amount
        }
    except Exception as e:
        conn.rollback()
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=f"Lỗi hệ thống khi đặt sân: {str(e)}")
    finally:
        conn.close()

@router.get("/api/customer/bookings")
def get_customer_bookings(user = Depends(get_current_user_id)):
    query = """
        SELECT b.*, f.field_name, s.stadium_name, s.stadium_id, s.thumbnail, ts.start_time, ts.end_time,
               p.payment_method, p.payment_status, p.transaction_code,
               (SELECT COUNT(*) FROM reviews r WHERE r.customer_id = b.customer_id AND r.stadium_id = s.stadium_id) as is_reviewed
        FROM bookings b
        JOIN fields f ON b.field_id = f.field_id
        JOIN stadiums s ON f.stadium_id = s.stadium_id
        JOIN time_slots ts ON b.slot_id = ts.slot_id
        LEFT JOIN payments p ON b.booking_id = p.booking_id
        WHERE b.customer_id = ?
        ORDER BY b.booking_date DESC, ts.start_time DESC
    """
    bookings = execute_query(query, (user["user_id"],), fetch_all=True)
    
    result = []
    for b in bookings:
        services = execute_query(
            """SELECT bs.*, s.service_name FROM booking_services bs 
               JOIN services s ON bs.service_id = s.service_id 
               WHERE bs.booking_id = ?""", (b["booking_id"],), fetch_all=True
        )
        b_dict = dict(b)
        b_dict["services"] = services
        result.append(b_dict)
        
    return result

@router.put("/api/bookings/{booking_id}/cancel")
def cancel_booking(booking_id: int, user = Depends(get_current_user_id)):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT customer_id, status FROM bookings WHERE booking_id = ?", (booking_id,))
        b = cursor.fetchone()
        if not b:
            raise HTTPException(status_code=404, detail="Đơn đặt sân không tồn tại")
        if b["customer_id"] != user["user_id"] and user["role"] not in ["MANAGER", "ADMIN"]:
            raise HTTPException(status_code=403, detail="Không có quyền hủy đơn này")
        if b["status"] == "CANCELLED":
            return {"message": "Đơn này đã được hủy trước đó"}
        if b["status"] == "COMPLETED":
            raise HTTPException(status_code=400, detail="Không thể hủy đơn đặt sân đã hoàn thành")
            
        cursor.execute("UPDATE bookings SET status = 'CANCELLED' WHERE booking_id = ?", (booking_id,))
        cursor.execute("UPDATE payments SET payment_status = 'FAILED' WHERE booking_id = ?", (booking_id,))
        
        cursor.execute("SELECT service_id, quantity FROM booking_services WHERE booking_id = ?", (booking_id,))
        b_services = cursor.fetchall()
        for bs in b_services:
            cursor.execute(
                "UPDATE services SET stock_quantity = stock_quantity + ? WHERE service_id = ?",
                (bs["quantity"], bs["service_id"])
            )
            
        conn.commit()
        return {"message": "Đã hủy lịch đặt sân thành công. Hoàn lại kho tiện ích."}
    except Exception as e:
        conn.rollback()
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=f"Lỗi khi hủy: {str(e)}")
    finally:
        conn.close()

# --- MANAGER DASHBOARD ENDPOINTS ---
@router.get("/api/manager/bookings")
def get_manager_bookings(user = Depends(get_current_user_id)):
    if user["role"] != "MANAGER":
        raise HTTPException(status_code=403, detail="Không có quyền quản lý")
        
    query = """
        SELECT b.*, f.field_name, s.stadium_name, ts.start_time, ts.end_time, u.full_name as customer_name, u.phone as customer_phone,
               p.payment_method, p.payment_status
        FROM bookings b
        JOIN fields f ON b.field_id = f.field_id
        JOIN stadiums s ON f.stadium_id = s.stadium_id
        JOIN time_slots ts ON b.slot_id = ts.slot_id
        JOIN users u ON b.customer_id = u.user_id
        LEFT JOIN payments p ON b.booking_id = p.booking_id
        WHERE s.owner_id = ?
        ORDER BY b.booking_date DESC, ts.start_time DESC
    """
    bookings = execute_query(query, (user["user_id"],), fetch_all=True)
    result = []
    for b in bookings:
        services = execute_query(
            """SELECT bs.*, s.service_name FROM booking_services bs 
               JOIN services s ON bs.service_id = s.service_id 
               WHERE bs.booking_id = ?""", (b["booking_id"],), fetch_all=True
        )
        b_dict = dict(b)
        b_dict["services"] = services
        result.append(b_dict)
    return result

@router.put("/api/manager/bookings/{booking_id}")
def update_booking_status(booking_id: int, req: UpdateBookingStatusRequest, user = Depends(get_current_user_id)):
    if user["role"] != "MANAGER":
        raise HTTPException(status_code=403, detail="Không có quyền quản lý")
        
    if req.status not in ["CONFIRMED", "COMPLETED", "CANCELLED"]:
        raise HTTPException(status_code=400, detail="Trạng thái không hợp lệ")
        
    stadium_owner = execute_query(
        """SELECT s.owner_id FROM bookings b 
           JOIN fields f ON b.field_id = f.field_id
           JOIN stadiums s ON f.stadium_id = s.stadium_id
           WHERE b.booking_id = ?""", (booking_id,), fetch_one=True
    )
    if not stadium_owner or stadium_owner["owner_id"] != user["user_id"]:
        raise HTTPException(status_code=403, detail="Không có quyền cập nhật đơn này")
        
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE bookings SET status = ? WHERE booking_id = ?", (req.status, booking_id))
        
        if req.status in ["COMPLETED", "CONFIRMED"]:
            cursor.execute("UPDATE payments SET payment_status = 'SUCCESS' WHERE booking_id = ?", (booking_id,))
        elif req.status == "CANCELLED":
            cursor.execute("UPDATE payments SET payment_status = 'FAILED' WHERE booking_id = ?", (booking_id,))
            cursor.execute("SELECT service_id, quantity FROM booking_services WHERE booking_id = ?", (booking_id,))
            b_services = cursor.fetchall()
            for bs in b_services:
                cursor.execute(
                    "UPDATE services SET stock_quantity = stock_quantity + ? WHERE service_id = ?",
                    (bs["quantity"], bs["service_id"])
                )
        conn.commit()
        return {"message": f"Cập nhật trạng thái thành {req.status} thành công"}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@router.get("/api/manager/reports")
def get_manager_reports(user = Depends(get_current_user_id)):
    if user["role"] != "MANAGER":
        raise HTTPException(status_code=403, detail="Không có quyền quản lý")
        
    total_rev = execute_query(
        """SELECT SUM(b.total_amount) as total FROM bookings b 
           JOIN fields f ON b.field_id = f.field_id
           JOIN stadiums s ON f.stadium_id = s.stadium_id
           WHERE s.owner_id = ? AND b.status = 'COMPLETED'""", (user["user_id"],), fetch_one=True
    )
    revenue = total_rev["total"] if total_rev["total"] else 0.0

    status_counts = execute_query(
        """SELECT b.status, COUNT(*) as count FROM bookings b
           JOIN fields f ON b.field_id = f.field_id
           JOIN stadiums s ON f.stadium_id = s.stadium_id
           WHERE s.owner_id = ?
           GROUP BY b.status""", (user["user_id"],), fetch_all=True
    )

    monthly_rev = execute_query(
        """SELECT strftime('%Y-%m', b.booking_date) as month, SUM(b.total_amount) as total 
           FROM bookings b
           JOIN fields f ON b.field_id = f.field_id
           JOIN stadiums s ON f.stadium_id = s.stadium_id
           WHERE s.owner_id = ? AND b.status = 'COMPLETED'
           GROUP BY month ORDER BY month ASC LIMIT 6""", (user["user_id"],), fetch_all=True
    )

    field_usage = execute_query(
        """SELECT f.field_name, COUNT(b.booking_id) as booking_count
           FROM fields f
           LEFT JOIN bookings b ON f.field_id = b.field_id AND b.status != 'CANCELLED'
           JOIN stadiums s ON f.stadium_id = s.stadium_id
           WHERE s.owner_id = ?
           GROUP BY f.field_id""", (user["user_id"],), fetch_all=True
    )

    return {
        "revenue": revenue,
        "status_counts": {r["status"]: r["count"] for r in status_counts},
        "monthly_revenue": monthly_rev,
        "field_usage": field_usage
    }
