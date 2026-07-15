from fastapi import APIRouter, Depends, HTTPException
from app.database import execute_query
from app.routes.dependencies import get_current_user_id

router = APIRouter(prefix="/api/admin", tags=["admin"])

@router.get("/users")
def admin_get_users(user = Depends(get_current_user_id)):
    if user["role"] != "ADMIN":
        raise HTTPException(status_code=403, detail="Yêu cầu quyền admin")
    return execute_query("SELECT user_id, full_name, email, phone, role, status, created_at FROM users", fetch_all=True)

@router.put("/users/{user_id}/status")
def admin_update_user_status(user_id: int, user = Depends(get_current_user_id)):
    if user["role"] != "ADMIN":
        raise HTTPException(status_code=403, detail="Yêu cầu quyền admin")
    
    current = execute_query("SELECT status FROM users WHERE user_id = ?", (user_id,), fetch_one=True)
    if not current:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng")
        
    new_status = "BLOCKED" if current["status"] == "ACTIVE" else "ACTIVE"
    execute_query("UPDATE users SET status = ? WHERE user_id = ?", (new_status, user_id), commit=True)
    return {"message": f"Đã chuyển trạng thái người dùng thành {new_status}"}
