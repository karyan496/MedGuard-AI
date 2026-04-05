import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.models.medicine import create_tables
from app.services.expiry_service import run_daily_expiry_check
from app.utils.logger import get_logger

logger = get_logger(__name__)


def main():
    """
    CLI entry point for MedGuard.AI.

    Usage:
        python main.py              → starts the Streamlit app
        python main.py migrate      → creates DB tables
        python main.py check        → runs expiry check manually
        python main.py test-ocr <image_path>  → test OCR on an image
    """
    args = sys.argv[1:]

    if not args:
        # Default: launch Streamlit
        logger.info("Starting MedGuard.AI Streamlit app...")
        os.system("streamlit run streamlit_app.py")

    elif args[0] == "migrate":
        logger.info("Running database migrations...")
        create_tables()
        logger.info("✅ Tables created successfully!")

    elif args[0] == "check":
        logger.info("Running manual expiry check...")
        run_daily_expiry_check()
        logger.info("✅ Expiry check complete!")

    elif args[0] == "test-ocr" and len(args) > 1:
        image_path = args[1]
        logger.info(f"Testing OCR on: {image_path}")
        from app.pipelines.ocr_pipeline import run_ocr_pipeline
        result = run_ocr_pipeline(image_path)
        print(f"\n✅ Detected expiry: {result or 'Not found'}")

    else:
        print("""
MedGuard.AI — Usage:

  python main.py                        Start Streamlit app
  python main.py migrate                Create database tables
  python main.py check                  Run expiry check now
  python main.py test-ocr <image>       Test OCR on an image
        """)


if __name__ == "__main__":
    main()