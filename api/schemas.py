from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class MedicineResponse(BaseModel):
    id:          int
    name:        str
    batch_number: Optional[str]
    expiry_str:  str
    expiry_date: Optional[str]
    status:      str
    days_left:   Optional[int]
    user_phone:  str
    added_at:    datetime

    class Config:
        from_attributes = True


class AddMedicineResult(BaseModel):
    id:          int
    name:        str
    expiry_str:  str
    expiry_date: Optional[str]
    status:      str
    days_left:   Optional[int]
