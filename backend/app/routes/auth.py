from fastapi import APIRouter, Depends, HTTPException
from app.models import RegisterRequest, LoginRequest, ProfileUpdateRequest
from app.database import execute_query
from app.routes.dependencies import get_current_user_id
import hashlib

router = APIRouter(prefix="/api/auth", tags=["auth"])

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

@router.post("/register")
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

@router.post("/login")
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

@router.get("/me")
def get_me(user = Depends(get_current_user_id)):
    user_info = execute_query(
        "SELECT user_id, full_name, email, phone, role, avatar FROM users WHERE user_id = ?",
        (user["user_id"],),
        fetch_one=True
    )
    return user_info

@router.put("/me")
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
