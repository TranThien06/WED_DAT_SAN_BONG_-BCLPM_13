from fastapi import APIRouter, Depends, HTTPException
from app.models import ReviewRequest
from app.database import execute_query
from app.routes.dependencies import get_current_user_id

router = APIRouter(tags=["reviews"])

@router.post("/api/reviews")
def write_review(req: ReviewRequest, user = Depends(get_current_user_id)):
    if req.rating < 1 or req.rating > 5:
        raise HTTPException(status_code=400, detail="Đánh giá sao phải từ 1 đến 5")
        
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
