import os
import shutil
from fastapi import FastAPI, UploadFile, File, Form, Depends, HTTPException
from sqlalchemy.orm import Session

from app.models.medicine import create_tables, get_db, Medicine
from app.services.expiry_service import (
    process_image_and_save, get_all_medicines, delete_medicine
)
from app.utils.date_utils import days_until_expiry
from api.schemas import AddMedicineResult, MedicineResponse
from scheduler.job import start_scheduler

app = FastAPI(
    title="MedGuard.AI API",
    description="AI-powered medicine expiry detection",
    version="1.0.0"
)

UPLOAD_DIR = "data/input"
os.makedirs(UPLOAD_DIR, exist_ok=True)


@app.on_event("startup")
def on_startup():
    create_tables()
    start_scheduler()


@app.get("/")
def root():
    return {"message": "MedGuard.AI is running 💊"}


@app.post("/medicines/", response_model=AddMedicineResult)
async def add_medicine(
    file:            UploadFile = File(...),
    medicine_name:   str        = Form(...),
    user_phone:      str        = Form(...),
    batch_number:    str        = Form(None),
    notes:           str        = Form(None),
    db:              Session    = Depends(get_db),
):
    """
    Upload a medicine image + metadata.
    Runs OCR, saves to DB, sends immediate SMS.
    """
    save_path = os.path.join(UPLOAD_DIR, file.filename)
    with open(save_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    result = process_image_and_save(
        image_path    = save_path,
        medicine_name = medicine_name,
        user_phone    = user_phone,
        batch_number  = batch_number,
        notes         = notes,
        db            = db,
    )
    return result


@app.get("/medicines/", response_model=list[MedicineResponse])
def list_medicines(db: Session = Depends(get_db)):
    medicines = get_all_medicines(db)
    result = []
    for m in medicines:
        result.append(MedicineResponse(
            id           = m.id,
            name         = m.name,
            batch_number = m.batch_number,
            expiry_str   = m.expiry_str,
            expiry_date  = m.expiry_date.strftime("%b %Y") if m.expiry_date else None,
            status       = m.status,
            days_left    = days_until_expiry(m.expiry_date),
            user_phone   = m.user_phone,
            added_at     = m.added_at,
        ))
    return result


@app.delete("/medicines/{medicine_id}")
def remove_medicine(medicine_id: int, db: Session = Depends(get_db)):
    success = delete_medicine(medicine_id, db)
    if not success:
        raise HTTPException(status_code=404, detail="Medicine not found")
    return {"message": f"Medicine {medicine_id} deleted"}


@app.post("/check-now/")
def trigger_check():
    """Manually trigger the daily expiry check (for testing)."""
    from app.services.expiry_service import run_daily_expiry_check
    run_daily_expiry_check()
    return {"message": "Expiry check triggered"}
