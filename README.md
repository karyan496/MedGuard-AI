# 💊 MedGuard.AI

AI-powered medicine expiry detection with OCR, PostgreSQL, and automated SMS alerts via Twilio.

---

## 🧠 How It Works

```
Image Upload → Preprocessing → EasyOCR → Regex Parser → Expiry Date
             → Classification → PostgreSQL → Twilio SMS Alert
```

1. User uploads a photo of a medicine label/blister pack
2. OpenCV preprocesses the image (resize, CLAHE, blue mask, adaptive threshold)
3. EasyOCR extracts text in 2 passes (primary + foil/dot-matrix fallback)
4. Regex parser extracts the expiry date from raw OCR text
5. Expiry is classified as `SAFE`, `NEAR_EXPIRY`, or `EXPIRED`
6. Result is saved to PostgreSQL and an SMS is sent immediately via Twilio
7. A background scheduler runs daily at 9 AM and sends alerts for expiring medicines

---

## 🔧 Tech Stack

| Layer | Tech |
|---|---|
| OCR | EasyOCR + OpenCV |
| Backend | FastAPI |
| Database | PostgreSQL 17 (Docker) |
| Notifications | Twilio Programmable SMS |
| Scheduler | APScheduler (cron) |
| Frontend | Streamlit |
| Containerization | Docker + Docker Compose |

---

## 📁 Project Structure

```
medguard-ai/
│
├── app/
│   ├── config.py                  # Loads .env variables
│   ├── pipelines/
│   │   ├── preprocessing.py       # Image preprocessing (resize, CLAHE, masking)
│   │   ├── regex_parser.py        # Expiry date extraction from OCR text
│   │   └── ocr_pipeline.py        # Full 2-pass EasyOCR pipeline
│   ├── services/
│   │   ├── expiry_service.py      # Core business logic (OCR → DB → SMS)
│   │   └── notification.py        # Twilio SMS templates
│   ├── models/
│   │   └── medicine.py            # SQLAlchemy PostgreSQL model
│   └── utils/
│       ├── date_utils.py          # Parse, classify, days_until_expiry
│       └── logger.py              # Structured logging
│
├── api/
│   ├── routes.py                  # FastAPI endpoints
│   └── schemas.py                 # Pydantic request/response models
│
├── scheduler/
│   └── job.py                     # APScheduler daily cron job
│
├── tests/
│   └── test_core.py               # Unit tests (14 tests)
│
├── streamlit_app.py               # Streamlit UI (5 pages)
├── main.py                        # CLI entry point
├── docker-compose.yml             # PostgreSQL container
├── pyproject.toml                 # Project metadata + dependencies
├── requirements.txt               # pip dependencies
├── .env                           # Your credentials (never commit this)
├── .env.example                   # Credentials template
├── .gitignore
└── README.md
```

---

## 🚀 Setup & Installation

### Prerequisites
- Python 3.10+
- Docker Desktop
- Twilio account (free trial works) → https://console.twilio.com

---

### Step 1 — Clone the repo

```bash
git clone <your-repo-url>
cd medguard-ai
```

---

### Step 2 — Create virtual environment

```bash
uv venv --seed
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # Mac/Linux
```

---

### Step 3 — Install dependencies

```bash
pip install -r requirements.txt
```

---

### Step 4 — Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` with your credentials:

```env
# PostgreSQL (matches docker-compose.yml)
DATABASE_URL=postgresql://postgres:postgres@localhost:5433/medguard

# Twilio — get from https://console.twilio.com
TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=your_auth_token_here
TWILIO_PHONE_NUMBER=+1234567890

# Scheduler
SCHEDULER_HOUR=9
SCHEDULER_MINUTE=0
```

---

### Step 5 — Start PostgreSQL via Docker

```bash
docker-compose up -d
```

This spins up a PostgreSQL 17 container on port `5433` with a persistent volume.

To verify it's running:
```bash
docker ps
```

---

### Step 6 — Run the app

```bash
streamlit run streamlit_app.py
```

Opens at **http://localhost:8501**

Database tables are created automatically on first run.

---

## 🖥️ CLI Commands (main.py)

```bash
python main.py                        # Launch Streamlit app
python main.py migrate                # Create DB tables manually
python main.py check                  # Trigger expiry check + SMS now
python main.py test-ocr <image_path>  # Test OCR on a single image
```

---

## 📱 Notification System

| Trigger | Timing | Message |
|---|---|---|
| Medicine added | Immediately | Confirmation with name, expiry, status |
| Near expiry (≤90 days) | Daily 9 AM | Alert with days remaining |
| Expired | Daily 9 AM | Urgent alert to stop using |

- SMS sent via **Twilio Programmable Messaging**
- Rate limited to **1 SMS per medicine per 23 hours** (no spam)
- Test SMS available in the **🔔 Notifications** page of the app

---

## 🗄️ Database (PostgreSQL)

Managed via Docker Compose. Connect with TablePlus or any PostgreSQL client:

| Field | Value |
|---|---|
| Host | `localhost` |
| Port | `5433` |
| User | `postgres` |
| Password | `postgres` |
| Database | `medguard` |

---

## 🧪 Running Tests

```bash
python tests/test_core.py
```

14 unit tests covering OCR regex parsing and date classification.

---

## 🐳 Docker Commands

```bash
# Start PostgreSQL
docker-compose up -d

# Stop PostgreSQL
docker-compose down

# Stop and delete all data (fresh start)
docker-compose down -v

# View logs
docker-compose logs db
```

---

## 🔐 Environment Variables

| Variable | Description |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string |
| `TWILIO_ACCOUNT_SID` | Twilio Account SID |
| `TWILIO_AUTH_TOKEN` | Twilio Auth Token |
| `TWILIO_PHONE_NUMBER` | Your Twilio phone number (E.164) |
| `SCHEDULER_HOUR` | Hour to run daily check (default: 9) |
| `SCHEDULER_MINUTE` | Minute to run daily check (default: 0) |

**Never commit your `.env` file.** Use `.env.example` as the template.

---

## 💡 Future Improvements

- Dockerfile for the Streamlit app (full containerization)
- Redis queue for async OCR processing
- React frontend with drag-and-drop upload
- Tesseract + EasyOCR ensemble for better accuracy
- Multi-user support with authentication