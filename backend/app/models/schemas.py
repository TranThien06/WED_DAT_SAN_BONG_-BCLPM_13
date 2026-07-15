from pydantic import BaseModel
from typing import List, Optional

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
