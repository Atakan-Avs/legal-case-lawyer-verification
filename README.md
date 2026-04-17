# 🧑‍⚖️ Legal Case - Lawyer Verification System

This project is a backend-focused system designed to verify lawyers registered in Turkish Bar Associations.

It provides an automated and scalable solution for validating user-submitted bar registration data, with fallback to manual review via Slack.

---

## 📌 Problem

Users submit:
- Bar Association (e.g. "Aydın Barosu")
- Registration Number (e.g. "12345")

The system must:
- Verify the lawyer via the official Turkish Bar website
- Return accurate lawyer information
- Handle multiple parallel requests efficiently
- Provide a fallback when automation fails (captcha / blocking)

---

## 💡 Solution

This system implements:

- ⚡ Fast API-based request handling
- 🔄 Background processing with Celery & Redis
- 🧠 Automatic verification using scraping
- 🛑 Manual review fallback when automation fails
- 💬 Slack integration for human approval
- 🔁 Real-time frontend status updates via polling

---

## 🏗️ Architecture


User Request
↓
FastAPI API
↓
Celery Queue (Redis)
↓
Worker Process
↓
├── Auto Scraper → SUCCESS → Return Result
└── FAIL → Manual Review (Slack)
↓
Slack Approve / Reject
↓
Frontend Polling → Updated Status


---

## 🛠️ Tech Stack

- **Backend:** FastAPI
- **Queue:** Celery + Redis
- **Database:** PostgreSQL
- **ORM:** SQLAlchemy
- **Scraping:** Playwright / Requests (depending on config)
- **Integration:** Slack (Webhooks + Interactions)
- **Frontend (Demo):** HTML + JavaScript (Polling)
- **Containerization:** Docker & Docker Compose

---

## ⚙️ Features

### ✅ Automated Verification
- Scrapes lawyer data from official source
- Returns:
  - Full Name
  - Bar Name
  - Registration Number
  - Status

### 🔄 Parallel Processing
- Uses queue system (Celery)
- Handles concurrent requests efficiently

### 🛑 Manual Review System
- Automatically triggered when:
  - Captcha detected
  - Cloudflare blocking
  - Scraper fails

### 💬 Slack Integration
- Sends tasks to Slack
- Provides:
  - Approve button
  - Reject button
- Updates message after action

### 📡 Real-Time Status Updates
- Frontend polls API
- Displays:
  - Processing
  - Manual Review
  - Approved
  - Rejected

---

## 🖥️ Demo Flow

1. User submits bar + registration number
2. Request is queued immediately
3. System attempts automatic verification
4. If blocked → sent to Slack
5. Admin approves/rejects via Slack
6. Frontend updates automatically

---

## 🔧 Configuration

### `.env` example


FAST_MANUAL_REVIEW=true
SLACK_ENABLED=true
SLACK_WEBHOOK_URL=your_webhook
SLACK_BOT_TOKEN=your_token


### Fast Manual Mode

If enabled:


FAST_MANUAL_REVIEW=true


- Skips scraping
- Sends directly to Slack
- Provides faster demo/testing experience

---

## 🚀 Running the Project

### With Docker


docker compose up --build


Then open:


http://127.0.0.1:8000


---

## 📡 API Endpoints

### Create Search


POST /api/v1/search


Body:

```json
{
  "baro": "Aydın Barosu",
  "sicil_no": "12345"
}
Check Status

GET /api/v1/search/{task\_id}

Manual Queue

GET /api/v1/admin/manual-queue

🧠 Design Decisions
Queue-based architecture → prevents blocking API
Manual fallback → ensures reliability under captcha/blocks
Slack integration → enables human-in-the-loop system
Polling UI → simple and effective real-time updates
📈 Possible Improvements
WebSocket instead of polling
Rate limiting per user
Retry strategy with exponential backoff
UI upgrade (React frontend)
Logging & monitoring (Prometheus/Grafana)
👨‍💻 Author

Developed as a backend-focused case study project demonstrating:

System design thinking
Asynchronous processing
Integration with external services
Production-like architecture
📬 Notes

This project is designed as a real-world scalable solution, not just a simple script.

It focuses on:

Reliability
Performance
Maintainability