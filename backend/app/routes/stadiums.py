from fastapi import APIRouter, Depends, HTTPException
from app.models import StadiumCreateRequest, FieldCreateRequest, ServiceCreateRequest
from app.database import execute_query, get_db_connection
from app.routes.dependencies import get_current_user_id

router = APIRouter(tags=["stadiums"])

@router.get("/api/locations")
def get_locations():
    return execute_query("SELECT DISTINCT district FROM locations", fetch_all=True)

@router.get("/api/stadiums")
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
    
    result = []
    for s in stadiums:
        price = s["min_price"] if s["min_price"] else 300000.0
        hourly_price = price / 1.5
        if hourly_price <= max_price:
            stadium_fields = execute_query(
                "SELECT DISTINCT ft.player_count FROM fields f JOIN field_types ft ON f.type_id = ft.type_id WHERE f.stadium_id = ?",
                (s["stadium_id"],), fetch_all=True
            )
            types_list = [f["player_count"] for f in stadium_fields]
            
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

@router.get("/api/stadiums/{stadium_id}")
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

@router.get("/api/time_slots")
def get_time_slots():
    return execute_query("SELECT * FROM time_slots", fetch_all=True)

@router.get("/api/stadiums/{stadium_id}/slots")
def get_stadium_slots_availability(stadium_id: int, date: str):
    fields = execute_query(
        "SELECT field_id, field_name, type_id FROM fields WHERE stadium_id = ? AND status = 'AVAILABLE'",
        (stadium_id,), fetch_all=True
    )
    if not fields:
        return []

    bookings = execute_query(
        """SELECT b.slot_id, b.field_id FROM bookings b 
           JOIN fields f ON b.field_id = f.field_id 
           WHERE f.stadium_id = ? AND b.booking_date = ? AND b.status != 'CANCELLED'""",
        (stadium_id, date), fetch_all=True
    )
    
    booked_slots = {}
    for b in bookings:
        booked_slots.setdefault(b["field_id"], set()).add(b["slot_id"])

    slots = execute_query("SELECT * FROM time_slots", fetch_all=True)
    
    slot_modifiers = {1: 0.8, 2: 1.0, 3: 1.0, 4: 1.3, 5: 1.3, 6: 1.1, 7: 0.8}
    slot_names = {1: "Sáng sớm", 2: "Sáng", 3: "Chiều", 4: "Giờ Vàng 1 🔥", 5: "Giờ Vàng 2 🔥", 6: "Tối", 7: "Đêm muộn"}
    is_peaks = {1: False, 2: False, 3: False, 4: True, 5: True, 6: False, 7: False}

    result = []
    for s in slots:
        slot_id = s["slot_id"]
        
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

# --- MANAGER STADIUMS ENDPOINTS ---
@router.get("/api/manager/stadiums")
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

@router.post("/api/manager/stadiums")
def manager_create_stadium(req: StadiumCreateRequest, user = Depends(get_current_user_id)):
    if user["role"] != "MANAGER":
        raise HTTPException(status_code=403, detail="Không có quyền quản lý")
        
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT location_id FROM locations WHERE province = ? AND district = ? AND ward = ?", (req.province, req.district, req.ward))
        loc = cursor.fetchone()
        if not loc:
            cursor.execute("INSERT INTO locations (province, district, ward) VALUES (?, ?, ?)", (req.province, req.district, req.ward))
            location_id = cursor.lastrowid
        else:
            location_id = loc["location_id"]
            
        cursor.execute(
            """INSERT INTO stadiums (owner_id, location_id, stadium_name, address, description, thumbnail, approval_status, status)
               VALUES (?, ?, ?, ?, ?, ?, 'APPROVED', 'ACTIVE')""", 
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

@router.post("/api/manager/fields")
def manager_create_field(req: FieldCreateRequest, user = Depends(get_current_user_id)):
    if user["role"] != "MANAGER":
        raise HTTPException(status_code=403, detail="Không có quyền quản lý")
        
    stadium = execute_query("SELECT owner_id FROM stadiums WHERE stadium_id = ?", (req.stadium_id,), fetch_one=True)
    if not stadium or stadium["owner_id"] != user["user_id"]:
        raise HTTPException(status_code=403, detail="Bạn không sở hữu cụm sân này")
        
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO fields (stadium_id, type_id, field_name, status) VALUES (?, ?, ?, 'AVAILABLE')",
            (req.stadium_id, req.type_id, req.field_name)
        )
        field_id = cursor.lastrowid
        
        price_bases = {1: 525000.0, 2: 675000.0, 3: 1275000.0}
        base_price = price_bases.get(req.type_id, 675000.0)
        
        price_mods = [0.8, 1.0, 1.0, 1.3, 1.3, 1.1, 0.8]
        for slot_idx, mod in enumerate(price_mods):
            slot_id = slot_idx + 1
            cursor.execute(
                "INSERT INTO field_prices (field_id, slot_id, day_type, price) VALUES (?, ?, 'WEEKDAY', ?)",
                (field_id, slot_id, base_price * mod)
            )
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

@router.post("/api/manager/services")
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
