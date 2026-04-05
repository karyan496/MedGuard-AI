import os
from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session

from app.pipelines.ocr_pipeline import run_ocr_pipeline
from app.models.medicine import Medicine, SessionLocal
from app.utils.date_utils import parse_expiry_string, classify_expiry, days_until_expiry
from app.services.notification import (
    notify_medicine_added, notify_near_expiry, notify_expired
)
from app.utils.logger import get_logger

logger = get_logger(__name__)

TEMP_DIR = "data/input"
os.makedirs(TEMP_DIR, exist_ok=True)


def process_image_and_save(
    image_path: str,
    medicine_name: str,
    user_phone: str,
    batch_number: Optional[str] = None,
    notes: Optional[str] = None,
    db: Optional[Session] = None,
) -> dict:
    """
    Full pipeline:
      1. Run OCR on the image
      2. Parse + classify expiry date
      3. Save to PostgreSQL
      4. Send immediate SMS notification
    """
    close_db = False
    if db is None:
        db = SessionLocal()
        close_db = True

    try:
        # Step 1: OCR
        expiry_str = run_ocr_pipeline(image_path)

        # Step 2: Parse & classify
        expiry_date = parse_expiry_string(expiry_str) if expiry_str else None
        status      = classify_expiry(expiry_date)
        days_left   = days_until_expiry(expiry_date)

        # Step 3: Persist to DB
        med = Medicine(
            name         = medicine_name,
            batch_number = batch_number,
            expiry_str   = expiry_str or "NOT DETECTED",
            expiry_date  = expiry_date,
            status       = status,
            image_path   = image_path,
            user_phone   = user_phone,
            notes        = notes,
            added_at     = datetime.utcnow(),
        )
        db.add(med)
        db.commit()
        db.refresh(med)
        logger.info(f"Saved medicine id={med.id} name={med.name} status={med.status}")

        # Step 4: Immediate SMS on addition
        if expiry_str:
            notify_medicine_added(user_phone, medicine_name, expiry_str, status)
        else:
            from app.services.notification import send_sms
            send_sms(
                user_phone,
                f"💊 MedGuard.AI — '{medicine_name}' added, but expiry date "
                f"could not be detected from the image. Please verify manually."
            )

        return {
            "id":          med.id,
            "name":        med.name,
            "expiry_str":  med.expiry_str,
            "expiry_date": expiry_date.strftime("%b %Y") if expiry_date else None,
            "status":      status,
            "days_left":   days_left,
        }

    except Exception as e:
        db.rollback()
        logger.error(f"Error in process_image_and_save: {e}")
        raise
    finally:
        if close_db:
            db.close()


def run_daily_expiry_check():
    """
    Called by the scheduler every day at the configured time.
    Scans all medicines in DB and sends SMS for NEAR_EXPIRY / EXPIRED.
    Rate-limited: max 1 SMS per medicine per 24h.
    """
    db = SessionLocal()
    try:
        medicines = db.query(Medicine).all()
        now = datetime.utcnow()
        notified = 0

        for med in medicines:
            # Re-classify in case time has passed
            new_status = classify_expiry(med.expiry_date)
            if med.status != new_status:
                med.status = new_status
                db.commit()

            # Rate-limit: skip if we already notified today
            if med.last_notified:
                hours_since = (now - med.last_notified).total_seconds() / 3600
                if hours_since < 23:
                    continue

            if new_status == "NEAR_EXPIRY":
                days_left = days_until_expiry(med.expiry_date)
                notify_near_expiry(med.user_phone, med.name, med.expiry_str, days_left)
                med.last_notified = now
                db.commit()
                notified += 1

            elif new_status == "EXPIRED":
                notify_expired(med.user_phone, med.name, med.expiry_str)
                med.last_notified = now
                db.commit()
                notified += 1

        logger.info(f"Daily check complete — {len(medicines)} medicines, {notified} SMS sent")

    except Exception as e:
        logger.error(f"Daily check failed: {e}")
    finally:
        db.close()


def get_all_medicines(db: Session) -> list:
    return db.query(Medicine).order_by(Medicine.added_at.desc()).all()


def delete_medicine(medicine_id: int, db: Session) -> bool:
    med = db.query(Medicine).filter(Medicine.id == medicine_id).first()
    if not med:
        return False
    db.delete(med)
    db.commit()
    return True
