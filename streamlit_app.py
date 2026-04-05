import os
import sys
import shutil
import tempfile
from datetime import datetime

# ── Bootstrap path so local imports work when running streamlit directly ──
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import streamlit as st
from PIL import Image

# ── Page config (MUST be first Streamlit call) ────────────────────────────
st.set_page_config(
    page_title="MedGuard.AI",
    page_icon="💊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Lazy DB + service imports (after path fix) ────────────────────────────
from app.models.medicine import create_tables, SessionLocal
from app.services.expiry_service import (
    process_image_and_save,
    get_all_medicines,
    delete_medicine,
    run_daily_expiry_check,
)
from app.utils.date_utils import days_until_expiry, classify_expiry
from scheduler.job import start_scheduler

# ── One-time initialization ───────────────────────────────────────────────
@st.cache_resource
def init():
    create_tables()
    start_scheduler()
    return True

init()

UPLOAD_DIR = "data/input"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# ═══════════════════════════════════════════════════════════════════════════
# CUSTOM CSS
# ═══════════════════════════════════════════════════════════════════════════
st.markdown("""
<style>
    .main-header {
        font-size: 2.4rem;
        font-weight: 800;
        color: #1a1a2e;
        text-align: center;
        margin-bottom: 0.2rem;
    }
    .sub-header {
        font-size: 1rem;
        color: #666;
        text-align: center;
        margin-bottom: 2rem;
    }
    .status-safe {
        background: #d4edda; color: #155724;
        padding: 6px 14px; border-radius: 20px;
        font-weight: 700; font-size: 0.85rem;
        display: inline-block;
    }
    .status-near {
        background: #fff3cd; color: #856404;
        padding: 6px 14px; border-radius: 20px;
        font-weight: 700; font-size: 0.85rem;
        display: inline-block;
    }
    .status-expired {
        background: #f8d7da; color: #721c24;
        padding: 6px 14px; border-radius: 20px;
        font-weight: 700; font-size: 0.85rem;
        display: inline-block;
    }
    .status-unknown {
        background: #e2e3e5; color: #383d41;
        padding: 6px 14px; border-radius: 20px;
        font-weight: 700; font-size: 0.85rem;
        display: inline-block;
    }
    .metric-card {
        background: #f8f9fa;
        border-radius: 12px;
        padding: 1.2rem 1rem;
        text-align: center;
        border: 1px solid #dee2e6;
    }
    .metric-number {
        font-size: 2rem;
        font-weight: 800;
        margin: 0;
    }
    .metric-label {
        font-size: 0.85rem;
        color: #666;
        margin: 0;
    }
    .medicine-card {
        background: white;
        border-radius: 12px;
        padding: 1.2rem;
        border: 1px solid #dee2e6;
        margin-bottom: 1rem;
        box-shadow: 0 1px 4px rgba(0,0,0,0.06);
    }
    .info-box {
        background: #e8f4f8;
        border-left: 4px solid #17a2b8;
        padding: 1rem 1.2rem;
        border-radius: 0 8px 8px 0;
        margin: 1rem 0;
        font-size: 0.9rem;
        color: #0c5460;
    }
</style>
""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ═══════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.image("https://img.icons8.com/color/96/pill.png", width=60)
    st.title("MedGuard.AI")
    st.caption("AI-powered medicine expiry tracker")
    st.divider()

    page = st.radio(
        "Navigate",
        ["🏠 Dashboard", "➕ Add Medicine", "📋 My Medicines", "🔔 Notifications", "ℹ️ How It Works"],
        label_visibility="collapsed"
    )

    st.divider()
    st.markdown("**⚙️ Quick Actions**")
    if st.button("🔍 Run Expiry Check Now", use_container_width=True):
        with st.spinner("Checking all medicines..."):
            run_daily_expiry_check()
        st.success("✅ Check complete! SMS sent for alerts.")


# ═══════════════════════════════════════════════════════════════════════════
# HELPER: STATUS BADGE
# ═══════════════════════════════════════════════════════════════════════════
def status_badge(status: str) -> str:
    css = {
        "SAFE":        ("status-safe",    "✅ SAFE"),
        "NEAR_EXPIRY": ("status-near",    "⚠️ NEAR EXPIRY"),
        "EXPIRED":     ("status-expired", "🚨 EXPIRED"),
    }.get(status, ("status-unknown", "❓ UNKNOWN"))
    return f'<span class="{css[0]}">{css[1]}</span>'


def get_db_session():
    return SessionLocal()


# ═══════════════════════════════════════════════════════════════════════════
# PAGE: DASHBOARD
# ═══════════════════════════════════════════════════════════════════════════
if page == "🏠 Dashboard":
    st.markdown('<p class="main-header">💊 MedGuard.AI</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">AI-powered medicine expiry detection & SMS alerts</p>', unsafe_allow_html=True)

    db = get_db_session()
    medicines = get_all_medicines(db)
    db.close()

    total       = len(medicines)
    safe        = sum(1 for m in medicines if m.status == "SAFE")
    near_expiry = sum(1 for m in medicines if m.status == "NEAR_EXPIRY")
    expired     = sum(1 for m in medicines if m.status == "EXPIRED")

    c1, c2, c3, c4 = st.columns(4)
    for col, num, label, color in [
        (c1, total,       "Total Medicines", "#1a1a2e"),
        (c2, safe,        "✅ Safe",          "#28a745"),
        (c3, near_expiry, "⚠️ Near Expiry",  "#ffc107"),
        (c4, expired,     "🚨 Expired",       "#dc3545"),
    ]:
        with col:
            st.markdown(f"""
            <div class="metric-card">
                <p class="metric-number" style="color:{color}">{num}</p>
                <p class="metric-label">{label}</p>
            </div>
            """, unsafe_allow_html=True)

    st.divider()

    # Alerts section
    alerts = [m for m in medicines if m.status in ("NEAR_EXPIRY", "EXPIRED")]
    if alerts:
        st.subheader("🔔 Active Alerts")
        for m in alerts:
            days = days_until_expiry(m.expiry_date)
            if m.status == "EXPIRED":
                st.error(f"🚨 **{m.name}** — EXPIRED ({m.expiry_str}). Do not use!")
            else:
                st.warning(f"⚠️ **{m.name}** — expires in **{days} days** ({m.expiry_str})")
    else:
        if total > 0:
            st.success("✅ All your medicines are within safe expiry dates!")
        else:
            st.info("No medicines tracked yet. Go to **➕ Add Medicine** to get started.")

    # Recent additions
    if medicines:
        st.divider()
        st.subheader("🕒 Recently Added")
        for m in medicines[:5]:
            days = days_until_expiry(m.expiry_date)
            cols = st.columns([3, 2, 2, 1])
            cols[0].write(f"**{m.name}**")
            cols[1].write(m.expiry_str)
            cols[2].markdown(status_badge(m.status), unsafe_allow_html=True)
            cols[3].write(f"{days}d" if days is not None else "—")


# ═══════════════════════════════════════════════════════════════════════════
# PAGE: ADD MEDICINE
# ═══════════════════════════════════════════════════════════════════════════
elif page == "➕ Add Medicine":
    st.title("➕ Add Medicine")
    st.markdown("""
    <div class="info-box">
        Upload a clear photo of your medicine's label or blister pack.
        Our AI will extract the expiry date and send you an SMS confirmation.
    </div>
    """, unsafe_allow_html=True)

    with st.form("add_medicine_form"):
        col1, col2 = st.columns(2)

        with col1:
            medicine_name = st.text_input("Medicine Name *", placeholder="e.g. Paracetamol 500mg")
            user_phone    = st.text_input(
                "Your Phone Number *",
                placeholder="+919876543210 (E.164 format with country code)"
            )
            batch_number  = st.text_input("Batch Number (optional)", placeholder="e.g. B2024001")

        with col2:
            uploaded_file = st.file_uploader(
                "Upload Medicine Image *",
                type=["jpg", "jpeg", "png", "webp"],
                help="Photo of the medicine label / blister pack showing expiry date"
            )
            notes = st.text_area("Notes (optional)", placeholder="e.g. Keep refrigerated", height=100)

        submitted = st.form_submit_button("🔍 Detect & Save", use_container_width=True, type="primary")

    if submitted:
        if not medicine_name.strip():
            st.error("Please enter the medicine name.")
        elif not user_phone.strip():
            st.error("Please enter your phone number.")
        elif uploaded_file is None:
            st.error("Please upload a medicine image.")
        else:
            # Save uploaded file temporarily
            suffix = os.path.splitext(uploaded_file.name)[1]
            tmp_path = os.path.join(UPLOAD_DIR, f"upload_{int(datetime.utcnow().timestamp())}{suffix}")
            with open(tmp_path, "wb") as f:
                f.write(uploaded_file.read())

            # Show preview
            st.image(tmp_path, caption="Uploaded Image", width=300)

            with st.spinner("🔍 Running OCR pipeline..."):
                try:
                    result = process_image_and_save(
                        image_path    = tmp_path,
                        medicine_name = medicine_name.strip(),
                        user_phone    = user_phone.strip(),
                        batch_number  = batch_number.strip() or None,
                        notes         = notes.strip() or None,
                    )
                    st.success("✅ Medicine added successfully!")
                    st.balloons()

                    r1, r2, r3 = st.columns(3)
                    r1.metric("Expiry Date", result["expiry_str"])
                    r2.metric("Status", result["status"])
                    r3.metric("Days Remaining", result["days_left"] if result["days_left"] is not None else "—")

                    st.info(f"📱 SMS confirmation sent to **{user_phone}**")

                except Exception as e:
                    st.error(f"Error processing image: {e}")


# ═══════════════════════════════════════════════════════════════════════════
# PAGE: MY MEDICINES
# ═══════════════════════════════════════════════════════════════════════════
elif page == "📋 My Medicines":
    st.title("📋 My Medicines")

    # Filter controls
    col1, col2 = st.columns([2, 1])
    filter_phone  = col1.text_input("Filter by phone number", placeholder="Leave empty to show all")
    filter_status = col2.selectbox("Filter by status", ["All", "SAFE", "NEAR_EXPIRY", "EXPIRED"])

    db = get_db_session()
    medicines = get_all_medicines(db)
    db.close()

    # Apply filters
    if filter_phone.strip():
        medicines = [m for m in medicines if filter_phone.strip() in m.user_phone]
    if filter_status != "All":
        medicines = [m for m in medicines if m.status == filter_status]

    if not medicines:
        st.info("No medicines found. Add one using the **➕ Add Medicine** page.")
    else:
        st.caption(f"Showing {len(medicines)} medicine(s)")

        for m in medicines:
            days = days_until_expiry(m.expiry_date)
            with st.container():
                st.markdown('<div class="medicine-card">', unsafe_allow_html=True)
                cols = st.columns([3, 2, 2, 2, 1])

                cols[0].markdown(f"**{m.name}**" + (f"\n\n`{m.batch_number}`" if m.batch_number else ""))
                cols[1].write(f"📅 {m.expiry_str}")
                cols[2].markdown(status_badge(m.status), unsafe_allow_html=True)
                cols[3].write(f"⏳ {days} days left" if days is not None else "—")

                if cols[4].button("🗑️", key=f"del_{m.id}", help="Delete this medicine"):
                    db2 = get_db_session()
                    delete_medicine(m.id, db2)
                    db2.close()
                    st.rerun()

                if m.notes:
                    st.caption(f"📝 {m.notes}")

                st.markdown('</div>', unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════
# PAGE: NOTIFICATIONS
# ═══════════════════════════════════════════════════════════════════════════
elif page == "🔔 Notifications":
    st.title("🔔 Notification System")

    st.markdown("""
    <div class="info-box">
        MedGuard.AI sends SMS alerts via <strong>Twilio</strong>.
        All messages are sent to the phone number you provide when adding a medicine.
    </div>
    """, unsafe_allow_html=True)

    st.subheader("📱 When Do You Get SMS Alerts?")

    events = [
        ("➕ Medicine Added",    "Immediately",       "Confirmation SMS with name, expiry, and status."),
        ("⚠️ Near Expiry",       "Daily at 9:00 AM",  "Alert when ≤ 90 days remain before expiry."),
        ("🚨 Expired Medicine",  "Daily at 9:00 AM",  "Urgent alert when expiry date has passed."),
    ]
    for icon_label, timing, desc in events:
        c1, c2, c3 = st.columns([2, 2, 4])
        c1.markdown(f"**{icon_label}**")
        c2.write(timing)
        c3.write(desc)
        st.divider()

    st.subheader("🔧 Rate Limiting")
    st.write(
        "To avoid spam, each medicine is limited to **one SMS per 23 hours** "
        "during the daily check. The 'Add Medicine' confirmation is always sent immediately."
    )

    st.subheader("⚙️ Scheduler Status")
    from scheduler.job import _scheduler
    if _scheduler and _scheduler.running:
        st.success("✅ Scheduler is **running**")
        jobs = _scheduler.get_jobs()
        for job in jobs:
            st.caption(f"Job: `{job.id}` — Next run: `{job.next_run_time}`")
    else:
        st.error("❌ Scheduler is not running")

    st.divider()
    st.subheader("🧪 Test Notification")
    test_phone = st.text_input("Send test SMS to:", placeholder="+919876543210")
    if st.button("📤 Send Test SMS"):
        if test_phone.strip():
            from app.services.notification import send_sms
            sid = send_sms(
                test_phone.strip(),
                "💊 MedGuard.AI — Test notification. Your SMS alerts are working correctly! 🎉"
            )
            if sid:
                st.success(f"✅ Test SMS sent! (SID: {sid})")
            else:
                st.error("❌ SMS failed. Check your Twilio credentials in .env")
        else:
            st.warning("Enter a phone number first.")


# ═══════════════════════════════════════════════════════════════════════════
# PAGE: HOW IT WORKS
# ═══════════════════════════════════════════════════════════════════════════
elif page == "ℹ️ How It Works":
    st.title("ℹ️ How MedGuard.AI Works")

    st.markdown("""
    ### 🔬 OCR Pipeline

    1. **Image Upload** — User uploads photo of medicine label/blister pack
    2. **Resize** — Image upscaled 1.7× for better OCR accuracy
    3. **Blue Mask** — HSV color masking isolates blue-tinted text (common on medicine strips)
    4. **CLAHE Enhancement** — Contrast Limited Adaptive Histogram Equalization boosts text clarity
    5. **EasyOCR Pass 1** — OCR on enhanced masked crop
    6. **Fallback** — If Pass 1 fails, adaptive thresholding for foil/dot-matrix prints
    7. **Regex Parser** — Extracts expiry date from raw OCR text using pattern matching

    ---

    ### 🗄️ Database (PostgreSQL)

    All medicines are stored with:
    - Name, batch number, notes
    - Raw expiry string (e.g. `JAN 2026`)
    - Parsed expiry datetime
    - Status (`SAFE` / `NEAR_EXPIRY` / `EXPIRED`)
    - User phone number
    - `last_notified` timestamp (for rate limiting)

    ---

    ### 📱 Notifications (Twilio SMS)

    - **Immediate** confirmation when medicine is added
    - **Daily scheduler** (APScheduler) runs at 9 AM UTC
    - Checks every medicine in DB
    - Sends SMS for NEAR_EXPIRY (≤ 90 days) and EXPIRED
    - Rate-limited to 1 SMS per medicine per 23 hours

    ---

    ### 🔧 Tech Stack

    | Component | Tech |
    |---|---|
    | OCR | EasyOCR + OpenCV |
    | Regex | Python `re` module |
    | Database | PostgreSQL + SQLAlchemy |
    | Notifications | Twilio Programmable SMS |
    | Scheduler | APScheduler (cron trigger) |
    | Frontend | Streamlit |
    | API | FastAPI |
    """)
