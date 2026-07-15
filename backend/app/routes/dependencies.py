from fastapi import Header, HTTPException
from typing import Optional
from app.database import execute_query

def get_current_user_id(authorization: Optional[str] = Header(None)):
    """Validates token from Authorization header and returns user details if active."""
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
