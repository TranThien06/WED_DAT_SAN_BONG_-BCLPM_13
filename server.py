from fastapi import FastAPI, HTTPException, Header, Depends, status
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import hashlib
import sqlite3
import os
from database import get_db_connection, execute_query

app = FastAPI(title="SportField API", description="Hệ thống quản lý đặt sân bóng đá")

# Enable CORS for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

# --- REQUEST SCHEMAS ---
class RegisterRequest(BaseModel):
    full_name: str
    email: str
    phone: str
    password: str
    role: str # CUSTOMER or MANAGER

class LoginRequest(BaseModel):
    email: str
    password: str

class ProfileUpdateRequest(BaseModel):
    full_name: str
    phone: str
    avatar: Optional[str] = None

class BookingServiceItem(BaseModel):
    service_id: int
    quantity: int

class BookingRequest(BaseModel):
    stadium_id: int
    booking_date: str # YYYY-MM-DD
    slot_id: int
    payment_method: str # MOMO, VNPAY, BANKING, CASH
    note: Optional[str] = ""
    services: List[BookingServiceItem] = []

class UpdateBookingStatusRequest(BaseModel):
    status: str # CONFIRMED, COMPLETED, CANCELLED

class ReviewRequest(BaseModel):
    stadium_id: int
    rating: int # 1 to 5
    comment: str

class FindMatchRequest(BaseModel):
    field_id: int
    match_date: str # YYYY-MM-DD
    slot_id: int
    team_name: str
    required_players: int
    content: str

class StadiumCreateRequest(BaseModel):
    stadium_name: str
    province: str
    district: str
    ward: str
    address: str
    description: str
    thumbnail: str

class FieldCreateRequest(BaseModel):
    stadium_id: int
    field_name: str
    type_id: int

class ServiceCreateRequest(BaseModel):
    stadium_id: int
    service_name: str
    price: float
    stock_quantity: int

# --- AUTH HELPER ---
def get_current_user_id(authorization: Optional[str] = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Chưa đăng nhập")
    try:
        user_id = int(authorization.split(" ")[1])
        # Verify user exists
        user = execute_query("SELECT user_id, role, status FROM users WHERE user_id = ?", (user_id,), fetch_one=True)
        if not user:
            raise HTTPException(status_code=401, detail="Tài khoản không tồn tại")
        if user["status"] == "BLOCKED":
            raise HTTPException(status_code=403, detail="Tài khoản đã bị khóa")
        return user
    except ValueError:
        raise HTTPException(status_code=401, detail="Mã token không hợp lệ")

# --- AUTH ENDPOINTS ---
@app.post("/api/auth/register")
def register(req: RegisterRequest):
    if req.role not in ['CUSTOMER', 'MANAGER']:
        raise HTTPException(status_code=400, detail="Quyền người dùng không hợp lệ")
    
    # Check duplicate email/phone
    dup = execute_query("SELECT user_id FROM users WHERE email = ? OR phone = ?", (req.email, req.phone), fetch_one=True)
    if dup:
        raise HTTPException(status_code=400, detail="Email hoặc số điện thoại đã được sử dụng")
    
    avatar = "https://images.unsplash.com/photo-1535713875002-d1d0cf377fde?auto=format&fit=crop&w=150&q=80"
    pw_hash = hash_password(req.password)
    
    try:
        user_id = execute_query(
            "INSERT INTO users (full_name, email, phone, password_hash, avatar, role, status) VALUES (?, ?, ?, ?, ?, ?, 'ACTIVE')",
            (req.full_name, req.email, req.phone, pw_hash, avatar, req.role),
            commit=True
        )
        return {"message": "Đăng ký thành công", "user_id": user_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi đăng ký: {str(e)}")

@app.post("/api/auth/login")
def login(req: LoginRequest):
    pw_hash = hash_password(req.password)
    user = execute_query(
        "SELECT user_id, full_name, email, phone, role, avatar, status FROM users WHERE email = ? AND password_hash = ?",
        (req.email, pw_hash),
        fetch_one=True
    )
    if not user:
        raise HTTPException(status_code=400, detail="Email hoặc mật khẩu không chính xác")
    if user["status"] == "BLOCKED":
        raise HTTPException(status_code=403, detail="Tài khoản đã bị khóa")
    
    # Custom token is Bearer <user_id>
    return {
        "message": "Đăng nhập thành công",
        "token": f"Bearer {user['user_id']}",
        "user": {
            "user_id": user["user_id"],
            "full_name": user["full_name"],
            "email": user["email"],
            "phone": user["phone"],
            "role": user["role"],
            "avatar": user["avatar"]
        }
    }

@app.get("/api/auth/me")
def get_me(user = Depends(get_current_user_id)):
    user_info = execute_query(
        "SELECT user_id, full_name, email, phone, role, avatar FROM users WHERE user_id = ?",
        (user["user_id"],),
        fetch_one=True
    )
    return user_info

@app.put("/api/auth/me")
def update_profile(req: ProfileUpdateRequest, user = Depends(get_current_user_id)):
    try:
        avatar_val = req.avatar if req.avatar else "https://images.unsplash.com/photo-1535713875002-d1d0cf377fde?auto=format&fit=crop&w=150&q=80"
        execute_query(
            "UPDATE users SET full_name = ?, phone = ?, avatar = ? WHERE user_id = ?",
            (req.full_name, req.phone, avatar_val, user["user_id"]),
            commit=True
        )
        return {"message": "Cập nhật thông tin thành công"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi cập nhật: {str(e)}")

# --- SEARCH & PITCH LISTING ENDPOINTS ---
@app.get("/api/locations")
def get_locations():
    return execute_query("SELECT DISTINCT district FROM locations", fetch_all=True)

@app.get("/api/stadiums")
def get_stadiums(area: str = "all", type: str = "all", max_price: float = 2000000.0):
    query = """
        SELECT DISTINCT s.*, l.province, l.district, l.ward,
               (SELECT AVG(rating) FROM reviews r WHERE r.stadium_id = s.stadium_id) as rating,
               (SELECT COUNT(review_id) FROM reviews r WHERE r.stadium_id = s.stadium_id) as reviews_count,
               (SELECT MIN(fp.price) FROM fields f JOIN field_prices fp ON f.field_id = fp.field_id WHERE f.stadium_id = s.stadium_id) as min_price
        FROM stadiums s
        JOIN locations l ON s.location_id = l.location_id
        JOIN fields f ON s.stadium_id = f.stadium_id
        JOIN field_types ft ON f.type_id = ft.type_id
        WHERE s.approval_status = 'APPROVED' AND s.status = 'ACTIVE'
    """
    params = []
    
    if area != "all":
        query += " AND l.district = ?"
        params.append(area)
        
    if type != "all":
        query += " AND ft.player_count = ?"
        params.append(int(type))

    stadiums = execute_query(query, params, fetch_all=True)
    
    # Filter by price and build dynamic features
    result = []
    for s in stadiums:
        price = s["min_price"] if s["min_price"] else 300000.0
        # Convert base hourly price (which database has for 90 mins slot)
        hourly_price = price / 1.5
        if hourly_price <= max_price:
            # Sân 5, 7, 11 features
            stadium_fields = execute_query(
                "SELECT DISTINCT ft.player_count FROM fields f JOIN field_types ft ON f.type_id = ft.type_id WHERE f.stadium_id = ?",
                (s["stadium_id"],), fetch_all=True
            )
            types_list = [f["player_count"] for f in stadium_fields]
            
            # Simple average rating fallback
            avg_rating = round(s["rating"], 1) if s["rating"] else 4.5
            reviews = s["reviews_count"] if s["reviews_count"] else 0
            
            result.append({
                "id": s["stadium_id"],
                "name": s["stadium_name"],
                "area": s["district"],
                "address": s["address"],
                "description": s["description"],
                "price": round(hourly_price), # Base price / hour
                "rating": avg_rating,
                "reviews": reviews,
                "image": s["thumbnail"],
                "types": types_list,
                "features": ["Cỏ nhân tạo chuẩn FIFA", "Đèn chiếu sáng chống lóa", "Khu đậu xe rộng rãi", "Wifi & nước mát"]
            })
            
    return result

@app.get("/api/stadiums/{stadium_id}")
def get_stadium_details(stadium_id: int):
    stadium = execute_query(
        """SELECT s.*, l.province, l.district, l.ward 
           FROM stadiums s JOIN locations l ON s.location_id = l.location_id 
           WHERE s.stadium_id = ?""", (stadium_id,), fetch_one=True
    )
    if not stadium:
        raise HTTPException(status_code=404, detail="Sân bóng không tồn tại")
        
    fields = execute_query(
        "SELECT f.*, ft.type_name, ft.player_count FROM fields f JOIN field_types ft ON f.type_id = ft.type_id WHERE f.stadium_id = ?",
        (stadium_id,), fetch_all=True
    )
    services = execute_query(
        "SELECT * FROM services WHERE stadium_id = ? AND status = 1", (stadium_id,), fetch_all=True
    )
    reviews = execute_query(
        "SELECT r.*, u.full_name, u.avatar FROM reviews r JOIN users u ON r.customer_id = u.user_id WHERE r.stadium_id = ? ORDER BY r.created_at DESC",
        (stadium_id,), fetch_all=True
    )
    
    return {
        "stadium": stadium,
        "fields": fields,
        "services": services,
        "reviews": reviews
    }

# --- SLOTS AVAILABILITY ---
@app.get("/api/time_slots")
def get_time_slots():
    return execute_query("SELECT * FROM time_slots", fetch_all=True)

@app.get("/api/stadiums/{stadium_id}/slots")
def get_stadium_slots_availability(stadium_id: int, date: str):
    # 1. Get all fields of the stadium
    fields = execute_query(
        "SELECT field_id, field_name, type_id FROM fields WHERE stadium_id = ? AND status = 'AVAILABLE'",
        (stadium_id,), fetch_all=True
    )
    if not fields:
        return []

    # 2. Get all bookings on this date for this stadium
    bookings = execute_query(
        """SELECT b.slot_id, b.field_id FROM bookings b 
           JOIN fields f ON b.field_id = f.field_id 
           WHERE f.stadium_id = ? AND b.booking_date = ? AND b.status != 'CANCELLED'""",
        (stadium_id, date), fetch_all=True
    )
    
    # Create booking lookup (field_id -> set of slot_ids)
    booked_slots = {}
    for b in bookings:
        booked_slots.setdefault(b["field_id"], set()).add(b["slot_id"])

    # 3. Load all standard slots
    slots = execute_query("SELECT * FROM time_slots", fetch_all=True)
    
    # 4. Determine availability
    # In SQLite database, field_prices are defined per slot. Let's load the prices for slot modifications
    # Slot templates in app.js have modifiers: 0.8, 1.0, 1.0, 1.3, 1.3, 1.1, 0.8. We'll return these modifiers.
    slot_modifiers = {1: 0.8, 2: 1.0, 3: 1.0, 4: 1.3, 5: 1.3, 6: 1.1, 7: 0.8}
    slot_names = {1: "Sáng sớm", 2: "Sáng", 3: "Chiều", 4: "Giờ Vàng 1 🔥", 5: "Giờ Vàng 2 🔥", 6: "Tối", 7: "Đêm muộn"}
    is_peaks = {1: False, 2: False, 3: False, 4: True, 5: True, 6: False, 7: False}

    result = []
    for s in slots:
        slot_id = s["slot_id"]
        
        # Check if there is at least one field of the stadium where this slot is NOT booked
        available_fields = []
        for f in fields:
            fid = f["field_id"]
            if fid not in booked_slots or slot_id not in booked_slots[fid]:
                available_fields.append(f)
                
        is_booked = len(available_fields) == 0
        
        result.append({
            "id": slot_id,
            "start": s["start_time"],
            "end": s["end_time"],
            "name": slot_names.get(slot_id, "Trong ngày"),
            "priceMod": slot_modifiers.get(slot_id, 1.0),
            "isPeak": is_peaks.get(slot_id, False),
            "isBooked": is_booked,
            "available_fields_count": len(available_fields)
        })
        
    return result

# --- BOOKING TRANSACTION ---
@app.post("/api/bookings")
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
        # Check if it's weekend
        # A simple check: check day of week for booking_date (YYYY-MM-DD)
        # SQLite has strftime('%w', date) where 0 is Sunday, 6 is Saturday.
        cursor.execute("SELECT strftime('%w', ?)", (req.booking_date,))
        day_of_week = int(cursor.fetchone()[0])
        day_type = "WEEKEND" if day_of_week in [0, 6] else "WEEKDAY"
        
        cursor.execute(
            "SELECT price FROM field_prices WHERE field_id = ? AND slot_id = ? AND day_type = ?",
            (available_field_id, req.slot_id, day_type)
        )
        price_row = cursor.fetchone()
        if not price_row:
            # Fallback default price calculation: 400k/hour = 600k/90min
            price_slot = 600000.0
        else:
            price_slot = price_row["price"]
            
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
        deposit_amount = total_amount * 0.3 # 30% deposit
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
            
        # 6. Insert Payment (Simulated success for online, cash is pending)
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

# --- CUSTOMER PANEL ---
@app.get("/api/customer/bookings")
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
    
    # Load services for each booking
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

@app.put("/api/bookings/{booking_id}/cancel")
def cancel_booking(booking_id: int, user = Depends(get_current_user_id)):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Check ownership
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
            
        # Cancel booking
        cursor.execute("UPDATE bookings SET status = 'CANCELLED' WHERE booking_id = ?", (booking_id,))
        
        # Cancel payment
        cursor.execute("UPDATE payments SET payment_status = 'FAILED' WHERE booking_id = ?", (booking_id,))
        
        # Restore service inventory stock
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

# --- REVIEWS ---
@app.post("/api/reviews")
def write_review(req: ReviewRequest, user = Depends(get_current_user_id)):
    if req.rating < 1 or req.rating > 5:
        raise HTTPException(status_code=400, detail="Đánh giá sao phải từ 1 đến 5")
        
    # Check if user already reviewed this stadium
    exist = execute_query(
        "SELECT review_id FROM reviews WHERE customer_id = ? AND stadium_id = ?",
        (user["user_id"], req.stadium_id), fetch_one=True
    )
    if exist:
        raise HTTPException(status_code=400, detail="Bạn đã đánh giá sân bóng này rồi")
        
    try:
        execute_query(
            "INSERT INTO reviews (customer_id, stadium_id, rating, comment) VALUES (?, ?, ?, ?)",
            (user["user_id"], req.stadium_id, req.rating, req.comment), commit=True
        )
        return {"message": "Đăng đánh giá thành công!"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# --- FIND MATCHMAKING ENDPOINTS ---
@app.get("/api/find_matches")
def get_find_matches():
    query = """
        SELECT p.*, u.full_name, u.avatar, u.phone, s.stadium_name, ts.start_time, ts.end_time, ft.type_name
        FROM find_match_posts p
        JOIN users u ON p.customer_id = u.user_id
        JOIN fields f ON p.field_id = f.field_id
        JOIN stadiums s ON f.stadium_id = s.stadium_id
        JOIN time_slots ts ON p.slot_id = ts.slot_id
        JOIN field_types ft ON f.type_id = ft.type_id
        WHERE p.status = 'OPEN'
        ORDER BY p.match_date ASC, p.created_at DESC
    """
    return execute_query(query, fetch_all=True)

@app.post("/api/find_matches")
def create_find_match(req: FindMatchRequest, user = Depends(get_current_user_id)):
    try:
        post_id = execute_query(
            """INSERT INTO find_match_posts (customer_id, field_id, match_date, slot_id, team_name, required_players, content, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, 'OPEN')""",
            (user["user_id"], req.field_id, req.match_date, req.slot_id, req.team_name, req.required_players, req.content),
            commit=True
        )
        return {"message": "Đăng tin ghép đội thành công!", "post_id": post_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/find_matches/{post_id}/close")
def close_find_match(post_id: int, user = Depends(get_current_user_id)):
    post = execute_query("SELECT customer_id FROM find_match_posts WHERE post_id = ?", (post_id,), fetch_one=True)
    if not post:
        raise HTTPException(status_code=404, detail="Tin không tồn tại")
    if post["customer_id"] != user["user_id"] and user["role"] not in ["MANAGER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="Không có quyền")
        
    execute_query("UPDATE find_match_posts SET status = 'CLOSED' WHERE post_id = ?", (post_id,), commit=True)
    return {"message": "Đã đóng tin ghép kèo thành công"}

# --- MANAGER DASHBOARD ENDPOINTS ---
@app.get("/api/manager/bookings")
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

@app.put("/api/manager/bookings/{booking_id}")
def update_booking_status(booking_id: int, req: UpdateBookingStatusRequest, user = Depends(get_current_user_id)):
    if user["role"] != "MANAGER":
        raise HTTPException(status_code=403, detail="Không có quyền quản lý")
        
    if req.status not in ["CONFIRMED", "COMPLETED", "CANCELLED"]:
        raise HTTPException(status_code=400, detail="Trạng thái không hợp lệ")
        
    # Check if stadium belongs to manager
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
        
        # Update payment status
        if req.status == "COMPLETED" or req.status == "CONFIRMED":
            cursor.execute("UPDATE payments SET payment_status = 'SUCCESS' WHERE booking_id = ?", (booking_id,))
        elif req.status == "CANCELLED":
            cursor.execute("UPDATE payments SET payment_status = 'FAILED' WHERE booking_id = ?", (booking_id,))
            # Restore stocks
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

@app.get("/api/manager/stadiums")
def get_manager_stadiums(user = Depends(get_current_user_id)):
    if user["role"] != "MANAGER":
        raise HTTPException(status_code=403, detail="Không có quyền quản lý")
        
    stadiums = execute_query(
        "SELECT * FROM stadiums WHERE owner_id = ?", (user["user_id"],), fetch_all=True
    )
    result = []
    for s in stadiums:
        fields = execute_query(
            "SELECT f.*, ft.type_name, ft.player_count FROM fields f JOIN field_types ft ON f.type_id = ft.type_id WHERE f.stadium_id = ?",
            (s["stadium_id"],), fetch_all=True
        )
        services = execute_query(
            "SELECT * FROM services WHERE stadium_id = ?", (s["stadium_id"],), fetch_all=True
        )
        s_dict = dict(s)
        s_dict["fields"] = fields
        s_dict["services"] = services
        result.append(s_dict)
    return result

@app.post("/api/manager/stadiums")
def manager_create_stadium(req: StadiumCreateRequest, user = Depends(get_current_user_id)):
    if user["role"] != "MANAGER":
        raise HTTPException(status_code=403, detail="Không có quyền quản lý")
        
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Check location, create if not exists
        cursor.execute("SELECT location_id FROM locations WHERE province = ? AND district = ? AND ward = ?", (req.province, req.district, req.ward))
        loc = cursor.fetchone()
        if not loc:
            cursor.execute("INSERT INTO locations (province, district, ward) VALUES (?, ?, ?)", (req.province, req.district, req.ward))
            location_id = cursor.lastrowid
        else:
            location_id = loc["location_id"]
            
        cursor.execute(
            """INSERT INTO stadiums (owner_id, location_id, stadium_name, address, description, thumbnail, approval_status, status)
               VALUES (?, ?, ?, ?, ?, ?, 'APPROVED', 'ACTIVE')""", # Auto approved for testing
            (user["user_id"], location_id, req.stadium_name, req.address, req.description, req.thumbnail)
        )
        stadium_id = cursor.lastrowid
        conn.commit()
        return {"message": "Tạo cụm sân bóng thành công!", "stadium_id": stadium_id}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@app.post("/api/manager/fields")
def manager_create_field(req: FieldCreateRequest, user = Depends(get_current_user_id)):
    if user["role"] != "MANAGER":
        raise HTTPException(status_code=403, detail="Không có quyền quản lý")
        
    # Check stadium ownership
    stadium = execute_query("SELECT owner_id FROM stadiums WHERE stadium_id = ?", (req.stadium_id,), fetch_one=True)
    if not stadium or stadium["owner_id"] != user["user_id"]:
        raise HTTPException(status_code=403, detail="Bạn không sở hữu cụm sân này")
        
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Create field
        cursor.execute(
            "INSERT INTO fields (stadium_id, type_id, field_name, status) VALUES (?, ?, ?, 'AVAILABLE')",
            (req.stadium_id, req.type_id, req.field_name)
        )
        field_id = cursor.lastrowid
        
        # Configure field prices
        # Default price base on field type
        # Sân 5: 350k/h -> 525k/90min. Sân 7: 450k/h -> 675k/90min. Sân 11: 850k/h -> 1275k/90min
        price_bases = {1: 525000.0, 2: 675000.0, 3: 1275000.0}
        base_price = price_bases.get(req.type_id, 675000.0)
        
        price_mods = [0.8, 1.0, 1.0, 1.3, 1.3, 1.1, 0.8]
        for slot_idx, mod in enumerate(price_mods):
            slot_id = slot_idx + 1
            # Weekday
            cursor.execute(
                "INSERT INTO field_prices (field_id, slot_id, day_type, price) VALUES (?, ?, 'WEEKDAY', ?)",
                (field_id, slot_id, base_price * mod)
            )
            # Weekend
            cursor.execute(
                "INSERT INTO field_prices (field_id, slot_id, day_type, price) VALUES (?, ?, 'WEEKEND', ?)",
                (field_id, slot_id, base_price * mod * 1.10)
            )
        conn.commit()
        return {"message": "Thêm sân bóng nhỏ và tạo bảng giá thành công!"}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@app.post("/api/manager/services")
def manager_create_service(req: ServiceCreateRequest, user = Depends(get_current_user_id)):
    if user["role"] != "MANAGER":
        raise HTTPException(status_code=403, detail="Không có quyền quản lý")
        
    stadium = execute_query("SELECT owner_id FROM stadiums WHERE stadium_id = ?", (req.stadium_id,), fetch_one=True)
    if not stadium or stadium["owner_id"] != user["user_id"]:
        raise HTTPException(status_code=403, detail="Bạn không sở hữu cụm sân này")
        
    try:
        execute_query(
            "INSERT INTO services (stadium_id, service_name, price, stock_quantity, status) VALUES (?, ?, ?, ?, 1)",
            (req.stadium_id, req.service_name, req.price, req.stock_quantity), commit=True
        )
        return {"message": "Thêm dịch vụ tiện ích thành công!"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/manager/reports")
def get_manager_reports(user = Depends(get_current_user_id)):
    if user["role"] != "MANAGER":
        raise HTTPException(status_code=403, detail="Không có quyền quản lý")
        
    # 1. Total revenue
    total_rev = execute_query(
        """SELECT SUM(b.total_amount) as total FROM bookings b 
           JOIN fields f ON b.field_id = f.field_id
           JOIN stadiums s ON f.stadium_id = s.stadium_id
           WHERE s.owner_id = ? AND b.status = 'COMPLETED'""", (user["user_id"],), fetch_one=True
    )
    revenue = total_rev["total"] if total_rev["total"] else 0.0

    # 2. Bookings count by status
    status_counts = execute_query(
        """SELECT b.status, COUNT(*) as count FROM bookings b
           JOIN fields f ON b.field_id = f.field_id
           JOIN stadiums s ON f.stadium_id = s.stadium_id
           WHERE s.owner_id = ?
           GROUP BY b.status""", (user["user_id"],), fetch_all=True
    )

    # 3. Monthly revenue (simulated based on dates in bookings)
    monthly_rev = execute_query(
        """SELECT strftime('%Y-%m', b.booking_date) as month, SUM(b.total_amount) as total 
           FROM bookings b
           JOIN fields f ON b.field_id = f.field_id
           JOIN stadiums s ON f.stadium_id = s.stadium_id
           WHERE s.owner_id = ? AND b.status = 'COMPLETED'
           GROUP BY month ORDER BY month ASC LIMIT 6""", (user["user_id"],), fetch_all=True
    )

    # 4. Usage rate of fields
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

# --- SYSTEM ADMIN DASHBOARD ---
@app.get("/api/admin/users")
def admin_get_users(user = Depends(get_current_user_id)):
    if user["role"] != "ADMIN":
        raise HTTPException(status_code=403, detail="Yêu cầu quyền admin")
    return execute_query("SELECT user_id, full_name, email, phone, role, status, created_at FROM users", fetch_all=True)

@app.put("/api/admin/users/{user_id}/status")
def admin_update_user_status(user_id: int, req: BaseModel, user = Depends(get_current_user_id)):
    # req is just a placeholder, we toggle status
    if user["role"] != "ADMIN":
        raise HTTPException(status_code=403, detail="Yêu cầu quyền admin")
    
    current = execute_query("SELECT status FROM users WHERE user_id = ?", (user_id,), fetch_one=True)
    if not current:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng")
        
    new_status = "BLOCKED" if current["status"] == "ACTIVE" else "ACTIVE"
    execute_query("UPDATE users SET status = ? WHERE user_id = ?", (new_status, user_id), commit=True)
    return {"message": f"Đã chuyển trạng thái người dùng thành {new_status}"}

# --- STATIC FILES ---
# Mount the parent web directory for serving index.html, style.css, app.js
web_dir = os.path.dirname(__file__)
app.mount("/static", StaticFiles(directory=web_dir), name="static")

@app.get("/")
def read_root():
    from fastapi.responses import FileResponse
    return FileResponse(os.path.join(web_dir, "index.html"))

# Fallbacks for other static files requested at root
@app.get("/style.css")
def get_css():
    from fastapi.responses import FileResponse
    return FileResponse(os.path.join(web_dir, "style.css"))

@app.get("/app.js")
def get_js():
    from fastapi.responses import FileResponse
    return FileResponse(os.path.join(web_dir, "app.js"))

if __name__ == "__main__":
    import uvicorn
    # In python, the file will be run directly
    uvicorn.run("server:app", host="127.0.0.1", port=8000, reload=True)
