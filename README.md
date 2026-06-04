📱 WhatsApp Appointment Reminder System
A full-stack, automated appointment booking and reminder system built for scale and reliability.

🎥 Watch the 2-Minute End-to-End Demo Here

🏗️ Architecture
[HTML/JS Frontend] → POST /appointments → [FastAPI Backend]
↓

[Supabase DB]

↑

[Twilio API] ← triggers message ← [APScheduler] (runs every 1 min)

📝 Project Overview
For this system, I built a lightweight, vanilla HTML/JS frontend and a FastAPI Python backend to ensure fast, reliable performance. Data flows from the web form to the FastAPI endpoints, which immediately convert all local times to UTC before saving the record into a PostgreSQL database hosted on Supabase. Upon successful insertion, the backend triggers the Twilio API to send an immediate WhatsApp confirmation to the customer.

To handle the bonus requirement, I integrated APScheduler into the backend, which runs a background job every minute to query Supabase for any unreminded appointments occurring within the next 55 to 65 minutes. If it finds one, it sends the automated reminder and updates the database flag to prevent duplicate texts. The hardest part to solve was ensuring absolute timezone accuracy between the browser's local time and the database; standardizing on UTC in the backend prevented the scheduler from firing reminders at the wrong time.

🚀 How to Run Locally
Clone the repository.

Install dependencies: pip install -r requirements.txt

Create a .env file in the root directory with the following keys:

SUPABASE_URL

SUPABASE_KEY

TWILIO_ACCOUNT_SID

TWILIO_AUTH_TOKEN

TWILIO_WHATSAPP_NUMBER

Run the server: uvicorn main:app --reload

Open frontend/index.html in your browser.

Time spent: Approximately 10 hours (including architecture planning, UI/UX enhancements, and documentation).
