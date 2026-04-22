import time
import os
from fastapi import FastAPI
from pydantic import BaseModel
from langdetect import detect
from openai import OpenAI

# Initialize OpenAI client (secure)
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Create FastAPI app
app = FastAPI()

# =========================
# 🟢 HEALTH CHECK (IMPORTANT FOR RENDER)
# =========================
@app.get("/")
def home():
    return {"message": "AI Agent is running 🚀"}


# =========================
# 🧠 MEMORY SYSTEM
# =========================
memory_store = {}

def get_memory(user_id):
    return memory_store.get(user_id, {
        "history": [],
        "language": "en"
    })

def save_memory(user_id, message, lang):
    if user_id not in memory_store:
        memory_store[user_id] = {"history": [], "language": lang}
    
    memory_store[user_id]["history"].append(message)
    memory_store[user_id]["language"] = lang


# =========================
# 📅 APPOINTMENT SYSTEM
# =========================
appointments = []

def check_availability(doctor, time_slot):
    for appt in appointments:
        if appt["doctor"] == doctor and appt["time"] == time_slot:
            return False
    return True

def book_appointment(user, doctor, time_slot):
    if not check_availability(doctor, time_slot):
        return f"❌ Slot not available for {doctor} at {time_slot}"
    
    appointments.append({
        "user": user,
        "doctor": doctor,
        "time": time_slot
    })
    
    return f"✅ Appointment booked with {doctor} at {time_slot}"


# =========================
# 🛠 TOOL HANDLER
# =========================
def handle_tools(user_text, user_id):
    text = user_text.lower()

    if "book" in text:
        return book_appointment(user_id, "Dr. Sharma", "5 PM")

    if "cancel" in text:
        return "❌ Appointment cancelled"

    if "reschedule" in text:
        return "🔄 Appointment rescheduled"

    return None


# =========================
# 📥 REQUEST MODEL
# =========================
class RequestModel(BaseModel):
    user_id: str
    text: str


# =========================
# 🚀 MAIN API ENDPOINT
# =========================
@app.post("/chat")
def chat(req: RequestModel):
    start_time = time.time()

    user_text = req.text
    user_id = req.user_id

    # 🌐 Language detection
    try:
        lang = detect(user_text)
    except:
        lang = "en"

    # Allow only supported languages
    supported_langs = ["en", "hi", "ta", "te"]
    if lang not in supported_langs:
        lang = "en"

    # 🧠 Get memory
    memory = get_memory(user_id)

    # ⚡ TOOL FIRST (fast response)
    tool_response = handle_tools(user_text, user_id)

    if tool_response:
        final_response = tool_response
    else:
        # 🤖 LLM response
        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a helpful healthcare appointment assistant."},
                    {"role": "user", "content": user_text}
                ]
            )
            final_response = response.choices[0].message.content
        except Exception as e:
            print("🔥 OPENAI ERROR:", e)
            final_response = "⚠️ AI service temporarily unavailable"

    # 🌐 Multilingual response
    if lang == "hi":
        final_response = "यह आपका उत्तर है: " + final_response
    elif lang == "ta":
        final_response = "இது உங்கள் பதில்: " + final_response
    elif lang == "te":
        final_response = "ఇది మీ సమాధానం: " + final_response

    # 💾 Save memory
    save_memory(user_id, user_text, lang)

    latency = round(time.time() - start_time, 2)

    return {
        "response": final_response,
        "language": lang,
        "latency": latency,
        "appointments": appointments
    }


# =========================
# ▶️ RUN SERVER (LOCAL ONLY)
# =========================
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)