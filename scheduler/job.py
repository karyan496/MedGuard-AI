from apscheduler.schedulers.background import BackgroundScheduler
from app.config import SCHEDULER_HOUR, SCHEDULER_MINUTE
from app.services.expiry_service import run_daily_expiry_check
from app.utils.logger import get_logger

logger = get_logger(__name__)

_scheduler = None


def start_scheduler():
    """
    Start the background scheduler.
    Runs run_daily_expiry_check() every day at SCHEDULER_HOUR:SCHEDULER_MINUTE.

    How it works:
    ─────────────────────────────────────────────────────────
    APScheduler runs in a background thread — it doesn't block your app.
    Every day at 9:00 AM (configurable in .env), it:
      1. Fetches all medicines from PostgreSQL
      2. Checks each one's expiry date
      3. Sends SMS via Twilio for NEAR_EXPIRY or EXPIRED medicines
      4. Rate-limits: skips if already notified within 23 hours
    ─────────────────────────────────────────────────────────
    """
    global _scheduler
    if _scheduler and _scheduler.running:
        return

    _scheduler = BackgroundScheduler()
    _scheduler.add_job(
        run_daily_expiry_check,
        trigger="cron",
        hour=SCHEDULER_HOUR,
        minute=SCHEDULER_MINUTE,
        id="daily_expiry_check",
        replace_existing=True,
    )
    _scheduler.start()
    logger.info(
        f"Scheduler started — daily expiry check at {SCHEDULER_HOUR:02d}:{SCHEDULER_MINUTE:02d} UTC"
    )


def stop_scheduler():
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped")
