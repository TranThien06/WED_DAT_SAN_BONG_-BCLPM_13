from fastapi import APIRouter, Depends, HTTPException
from app.models import FindMatchRequest
from app.database import execute_query
from app.routes.dependencies import get_current_user_id

router = APIRouter(tags=["matchmaking"])

@router.get("/api/find_matches")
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

@router.post("/api/find_matches")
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

@router.put("/api/find_matches/{post_id}/close")
def close_find_match(post_id: int, user = Depends(get_current_user_id)):
    post = execute_query("SELECT customer_id FROM find_match_posts WHERE post_id = ?", (post_id,), fetch_one=True)
    if not post:
        raise HTTPException(status_code=404, detail="Tin không tồn tại")
    if post["customer_id"] != user["user_id"] and user["role"] not in ["MANAGER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="Không có quyền")
        
    execute_query("UPDATE find_match_posts SET status = 'CLOSED' WHERE post_id = ?", (post_id,), commit=True)
    return {"message": "Đã đóng tin ghép kèo thành công"}
