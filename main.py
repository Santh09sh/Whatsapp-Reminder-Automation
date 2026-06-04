import os
import webbrowser
import threading
from contextlib import asynccontextmanager
from datetime import datetime, timezone, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from dotenv import load_dotenv
from supabase import create_client, Client as SupabaseClient
from twilio.rest import Client as TwilioClient

# Load environment variables
load_dotenv()

# Environment Variables
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")
TWILIO_ACCOUNT_SID = os.environ.get("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN")
TWILIO_WHATSAPP_NUMBER = os.environ.get("TWILIO_WHATSAPP_NUMBER")

if not all([SUPABASE_URL, SUPABASE_KEY, TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_WHATSAPP_NUMBER]):
    raise ValueError("Missing one or more required environment variables.")

# Initialize Supabase client
supabase: SupabaseClient = create_client(SUPABASE_URL, SUPABASE_KEY)

def process_reminders():
    try:
        now = datetime.now(timezone.utc)
        window_start = now + timedelta(minutes=55)
        window_end = now + timedelta(minutes=65)

        response = supabase.table("appointments") \
            .select("*") \
            .eq("reminder_sent", False) \
            .gte("time_utc", window_start.isoformat()) \
            .lte("time_utc", window_end.isoformat()) \
            .execute()
        
        appointments = response.data
        if not appointments:
            return
            
        twilio_client = TwilioClient(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        sender = TWILIO_WHATSAPP_NUMBER if TWILIO_WHATSAPP_NUMBER.startswith("whatsapp:") else f"whatsapp:{TWILIO_WHATSAPP_NUMBER}"

        for appt in appointments:
            receiver = appt["phone"] if appt["phone"].startswith("whatsapp:") else f"whatsapp:{appt['phone']}"
            time_utc = appt["time_utc"]
            
            message_body = f"⏰ *Quick Reminder!*\n\nYou have an appointment coming up at 🗓️ *{appt['time_utc']}*. \n\nSee you soon! 🚀"
            
            twilio_client.messages.create(
                body=message_body,
                from_=sender,
                to=receiver
            )
            
            supabase.table("appointments").update({"reminder_sent": True}).eq("id", appt["id"]).execute()
    except Exception as e:
        print(f"Error in process_reminders: {e}")

scheduler = BackgroundScheduler()
scheduler.add_job(process_reminders, 'interval', minutes=1)
scheduler.start()

@asynccontextmanager
async def lifespan(app: FastAPI):
    threading.Timer(1.0, lambda: webbrowser.open("http://127.0.0.1:8000/")).start()
    yield

app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class Appointment(BaseModel):
    name: str
    phone: str
    time_local: str

@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

@app.get("/appointments")
def get_appointments():
    try:
        response = supabase.table("appointments").select("*").order("time_utc", desc=False).execute()
        return {"status": "success", "data": response.data}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/appointments")
def create_appointment(appointment: Appointment):
    try:
        # Parse time_local and convert it strictly to UTC
        dt_local = datetime.fromisoformat(appointment.time_local)
        if dt_local.tzinfo is None:
            dt_local = dt_local.astimezone()
        dt_utc = dt_local.astimezone(timezone.utc)
        time_utc_str = dt_utc.isoformat()

        # Insert a new record into the 'appointments' Supabase table
        record = {
            "name": appointment.name,
            "phone": appointment.phone,
            "time_utc": time_utc_str,
            "status": "pending",
            "reminder_sent": False
        }
        response = supabase.table("appointments").insert(record).execute()
        inserted_row = response.data

        # Initialize the Twilio client
        twilio_client = TwilioClient(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)

        # Ensure both the sender and receiver phone numbers are prefixed with 'whatsapp:'
        sender = TWILIO_WHATSAPP_NUMBER if TWILIO_WHATSAPP_NUMBER.startswith("whatsapp:") else f"whatsapp:{TWILIO_WHATSAPP_NUMBER}"
        receiver = appointment.phone if appointment.phone.startswith("whatsapp:") else f"whatsapp:{appointment.phone}"

        # Send a WhatsApp message
        message_body = f"✅ *Booking Confirmed!*\n\nHello {appointment.name}, your appointment is locked in for 🗓️ *{dt_local.strftime('%Y-%m-%d %I:%M %p')}*. \n\nWe look forward to seeing you! 👋"
        message = twilio_client.messages.create(
            body=message_body,
            from_=sender,
            to=receiver
        )

        return {
            "status": "success",
            "message_sid": message.sid,
            "data": inserted_row
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Mount the frontend directory to serve the static HTML files
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
