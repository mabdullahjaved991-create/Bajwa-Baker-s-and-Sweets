import os
import json
import uuid
import streamlit as st
from groq import Groq
from dotenv import load_dotenv
from streamlit_mic_recorder import mic_recorder

load_dotenv()

st.set_page_config(page_title="Bajwa Bakery & Sweets - Toba", page_icon="🧁", layout="wide")

st.markdown("""
    <style>
        .block-container { padding-bottom: 170px; }
        div[data-testid="stChatInput"] { position: fixed; bottom: 20px; z-index: 99; }
        .mic-wrapper {
            position: fixed;
            bottom: 90px;
            left: 50%;
            transform: translateX(-50%);
            z-index: 1000;
            background-color: white;
            padding: 5px 15px;
            border-radius: 30px;
            box-shadow: 0px 2px 10px rgba(0,0,0,0.1);
        }
    </style>
""", unsafe_allow_html=True)

DATA_DIR = "chat_sessions"
if not os.path.exists(DATA_DIR):
    os.makedirs(DATA_DIR)

def save_session(session_id, messages):
    with open(f"{DATA_DIR}/{session_id}.json", "w") as f:
        json.dump(messages, f)

def load_session(session_id):
    path = f"{DATA_DIR}/{session_id}.json"
    if os.path.exists(path):
        with open(path, "r") as f:
            return json.load(f)
    return []

def list_sessions():
    files = os.listdir(DATA_DIR)
    files.sort(key=lambda x: os.path.getmtime(os.path.join(DATA_DIR, x)), reverse=True)
    return [f.replace(".json", "") for f in files if f.endswith(".json")]

if "current_session_id" not in st.session_state:
    st.session_state.current_session_id = str(uuid.uuid4())
    st.session_state.messages = []

if "last_audio_id" not in st.session_state:
    st.session_state.last_audio_id = None

# STRICT TOBA TEK SINGH INSTRUCTIONS
system_instruction = """
You are the Manager of 'BAJWA BAKERY & SWEETS'. 
STRICT LOCATION: Jhang Road, Near Shahbaz Chowk, TOBA TEK SINGH. 
NEVER mention Multan or any other city. You are exclusively located in Toba Tek Singh.

Respond ONLY in English. Use a polite and professional tone. 
Provide prices and descriptions for all items in Rs.

MENU:
1. PREMIUM CAKES & PASTRIES:
- Chocolate Fudge / Red Velvet / Fruit Cake: Rs. 1000 - 1500 per Lb.
- Pastries (Chocolate, Pineapple, Lotus): Rs. 150 - 450 per Pc.

2. TRADITIONAL SWEETS & HALWAS:
- Rasgulla (Special Soft & Spongy): Rs. 1000 per KG.
- Multani Sohan Halwa (Pure Desi Ghee & Dry Fruits): Rs. 1600 per KG.
- Gajar Ka Halwa (Seasonal Special): Rs. 1200 per KG.
- Habshi Halwa: Rs. 1400 per KG.
- Gulab Jamun / White Barfi / Patisa: Rs. 1100 - 1300 per KG.

3. BISCUITS, RUS & KHULA VARIETY:
- Special Almond & Pista Cookies: Rs. 1200/kg.
- Khula (Loose) Zeera & Egg Biscuits: Rs. 850 - 950/kg.
- Premium Cake Rus: Rs. 900/kg.
- Candy Rus (Round & Crispy): Rs. 750/kg.
- Finger Rus: Rs. 800/kg.

4. SAVORIES & SNACKS:
- Chicken Patties (Large): Rs. 80.
- Chicken Tikka Pizza Slice: Rs. 250.
- Chicken Spring Roll: Rs. 120.
- Club Sandwich (Fresh): Rs. 250.
- Chicken Shami Burger: Rs. 180.
- Vegetable Samosa: Rs. 40.
- Potato Chips (Freshly Fried): Rs. 150 per pack.

5. COLD DRINKS & REFRESHMENTS:
- All Sizes (Regular to 2.25L): Rs. 70 - 280.
- Fresh Juices & Milkshakes: Rs. 250 - 400.
"""

with st.sidebar:
    st.title("📜 Chat History")
    if st.button("➕ New Chat", use_container_width=True):
        st.session_state.current_session_id = str(uuid.uuid4())
        st.session_state.messages = []
        st.rerun()
    st.write("---")
    for s_id in list_sessions():
        saved_msgs = load_session(s_id)
        user_msgs = [m['content'] for m in saved_msgs if m['role'] == 'user']
        title = user_msgs[0][:25] + "..." if user_msgs else "New Chat"
        if st.button(f"💬 {title}", key=f"hist_{s_id}", use_container_width=True):
            st.session_state.current_session_id = s_id
            st.session_state.messages = saved_msgs
            st.rerun()

st.title("🧁 BAJWA BAKERY & SWEETS")
st.markdown("#### *Authentic Taste of Toba Tek Singh*")

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = None

with st.container():
    st.markdown('<div class="mic-wrapper">', unsafe_allow_html=True)
    audio = mic_recorder(
        start_prompt="🎤 Click to Speak", 
        stop_prompt="🛑 Stop & Send", 
        key='bakery_mic_recorder_v2'
    )
    st.markdown('</div>', unsafe_allow_html=True)

text_input = st.chat_input("Ask about our Toba Tek Singh branch...")

api_key = os.getenv("groq_api") or st.secrets.get("groq_api")
client = Groq(api_key=api_key)

if audio and audio['id'] != st.session_state.last_audio_id:
    st.session_state.last_audio_id = audio['id']
    try:
        transcription = client.audio.transcriptions.create(
            file=("audio.wav", audio['bytes']),
            model="whisper-large-v3-turbo",
            response_format="text",
        )
        if transcription:
            prompt = transcription
    except Exception as e:
        st.error(f"Mic Error: {e}")

if text_input:
    prompt = text_input

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    try:
        response = client.chat.completions.create(
            messages=[{"role": "system", "content": system_instruction}] + st.session_state.messages,
            model="llama-3.1-8b-instant"
        )
        reply = response.choices[0].message.content
        st.session_state.messages.append({"role": "assistant", "content": reply})
        save_session(st.session_state.current_session_id, st.session_state.messages)
        st.rerun()
    except Exception as e:
        st.error(f"Error: {e}")