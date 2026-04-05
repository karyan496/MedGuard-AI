import os
from dotenv import load_dotenv

load_dotenv()

# Database
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:password@localhost:5432/medguard")

# Twilio
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN  = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_PHONE       = os.getenv("TWILIO_PHONE_NUMBER")

# Scheduler
SCHEDULER_HOUR   = int(os.getenv("SCHEDULER_HOUR", 9))
SCHEDULER_MINUTE = int(os.getenv("SCHEDULER_MINUTE", 0))

# App
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
APP_ENV   = os.getenv("APP_ENV", "development")
