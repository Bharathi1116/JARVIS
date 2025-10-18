"""
JARVIS-LIKE VOICE ASSISTANT (Beginner → Advanced Ready)
-------------------------------------------------------
Features:
- Wake-less continuous listening with clear feedback
- Time & date
- Wikipedia quick answer
- YouTube play (song/video)
- Web search / open websites
- Open desktop apps (Windows/macOS/Linux examples)
- WhatsApp chat/call (opens WhatsApp Web to contact)
- Basic jokes
- Simple remember/recall notes
- Optional: Weather (OpenWeatherMap) — set API key
- Clean command routing & easy to extend

Dependencies (install with pip):
  pip install speechrecognition pyttsx3 wikipedia pywhatkit pyjokes requests
  # Microphone driver
  pip install pyaudio
  # If PyAudio fails on Windows:
  pip install pipwin && pipwin install pyaudio

Notes:
- True WhatsApp voice/video calls cannot be initiated by public APIs.
  This opens the WhatsApp Web chat with the contact to let you click the call button.
- For weather: put your OpenWeatherMap API key in the WEATHER_API_KEY variable below.
- Customize CONTACTS and APPS maps as you like.
"""

from __future__ import annotations
import os
import re
import time
import platform
import datetime as dt
import webbrowser
from typing import Dict, Callable, Optional, List

import speech_recognition as sr
import pyttsx3
import wikipedia
import pywhatkit
import pyjokes
import requests

# --------------------------- CONFIG ---------------------------------
VOICE_RATE = 180  # words per minute
VOICE_FEMALE = True  # set False to use male voice (if available)
ASSISTANT_NAME = "jarvis"  # name you address in casual commands

# Optional: add OpenWeatherMap API key to enable weather
WEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY", "")  # or paste key here as a string
DEFAULT_CITY = "Hyderabad"  # fallback city for weather

# Map simple names to phone numbers in international format
CONTACTS: Dict[str, str] = {
    "mom": "+911234567890",
    "dad": "+919876543210",
    # Add more: "alice": "+911112223334",
}

# Map app names to launch commands per OS (adjust to your system)
APPS: Dict[str, Dict[str, str]] = {
    "notepad": {
        "Windows": "notepad.exe",
        "Darwin": "open -a TextEdit",
        "Linux": "gedit"
    },
    "calculator": {
        "Windows": "calc.exe",
        "Darwin": "open -a Calculator",
        "Linux": "gnome-calculator"
    },
}

WEBSITES: Dict[str, str] = {
    "google": "https://www.google.com",
    "youtube": "https://www.youtube.com",
    "github": "https://github.com",
    "whatsapp": "https://web.whatsapp.com",
}

# --------------------------- SPEECH I/O ------------------------------
engine = pyttsx3.init()
voices = engine.getProperty("voices")
engine.setProperty("rate", VOICE_RATE)
if VOICE_FEMALE and len(voices) > 1:
    engine.setProperty("voice", voices[1].id)
else:
    engine.setProperty("voice", voices[0].id)


def speak(text: str) -> None:
    print(f"\nAssistant: {text}")
    engine.say(text)
    engine.runAndWait()


recognizer = sr.Recognizer()
recognizer.energy_threshold = 300  # baseline; tweak if needed
recognizer.dynamic_energy_threshold = True


def listen(timeout: Optional[float] = None, phrase_time_limit: Optional[float] = None) -> str:
    """Capture audio from microphone and return lowercased text, or empty string on failure."""
    with sr.Microphone() as source:
        print("🎤 Listening...")
        audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
    try:
        text = recognizer.recognize_google(audio, language="en-IN")
        print("You:", text)
        return text.lower().strip()
    except sr.UnknownValueError:
        return ""
    except sr.RequestError:
        speak("Speech service unavailable right now.")
        return ""


# --------------------------- HELPERS --------------------------------

def now_time() -> str:
    return dt.datetime.now().strftime("%I:%M %p")


def now_date() -> str:
    return dt.datetime.now().strftime("%d %B %Y")


def open_app(app_name: str) -> bool:
    system = platform.system()
    app_map = APPS.get(app_name)
    if not app_map:
        return False
    cmd = app_map.get(system)
    if not cmd:
        return False
    try:
        os.system(cmd)
        return True
    except Exception:
        return False


def open_site(name_or_url: str) -> None:
    url = WEBSITES.get(name_or_url, name_or_url)
    if not url.startswith("http"):
        url = f"https://{url}"
    webbrowser.open(url)


def quick_search(query: str) -> None:
    # Open Google results; pywhatkit.search can also be used
    speak(f"Searching for {query}")
    webbrowser.open(f"https://www.google.com/search?q={query.replace(' ', '+')}")


def youtube_play(query: str) -> None:
    speak(f"Playing {query} on YouTube")
    pywhatkit.playonyt(query)


def wikipedia_summary(topic: str, sentences: int = 2) -> Optional[str]:
    try:
        return wikipedia.summary(topic, sentences=sentences)
    except Exception:
        return None


def open_whatsapp_to(number_e164: str) -> None:
    # Opens chat; you can then click call button manually
    webbrowser.open(f"https://wa.me/{number_e164}")


def get_weather(city: str) -> Optional[str]:
    if not WEATHER_API_KEY:
        return None
    try:
        url = (
            "https://api.openweathermap.org/data/2.5/weather?q="
            f"{city}&appid={WEATHER_API_KEY}&units=metric"
        )
        data = requests.get(url, timeout=8).json()
        if data.get("cod") != 200:
            return None
        temp = data["main"]["temp"]
        desc = data["weather"][0]["description"]
        feels = data["main"].get("feels_like")
        return f"{city} is {temp:.0f}°C, {desc}. Feels like {feels:.0f}°C."
    except Exception:
        return None


# ----------------------- MEMORY (simple notes) -----------------------
MEMO: List[str] = []


# ----------------------- COMMAND ROUTER ------------------------------
CommandHandler = Callable[[str], bool]


def handle_time(cmd: str) -> bool:
    if any(k in cmd for k in ["what's the time", "time is it", "time"]):
        speak(f"The time is {now_time()}")
        return True
    return False


def handle_date(cmd: str) -> bool:
    if any(k in cmd for k in ["what's the date", "date today", "date"]):
        speak(f"Today's date is {now_date()}")
        return True
    return False


def handle_youtube(cmd: str) -> bool:
    m = re.search(r"(?:play|youtube) (.+)", cmd)
    if m:
        query = m.group(1).strip()
        youtube_play(query)
        return True
    return False


def handle_wiki(cmd: str) -> bool:
    if "wikipedia" in cmd:
        topic = cmd.replace("wikipedia", "").strip()
        if not topic:
            speak("What should I search on Wikipedia?")
            topic = listen()
        if topic:
            info = wikipedia_summary(topic, sentences=2)
            if info:
                speak(info)
            else:
                speak("Sorry, I couldn't fetch that right now.")
        return True
    return False


def handle_open_site(cmd: str) -> bool:
    m = re.search(r"open (.+)", cmd)
    if m:
        target = m.group(1).strip()
        # If it's a known site keyword or looks like a URL
        if target in WEBSITES or "." in target:
            speak(f"Opening {target}")
            open_site(target)
            return True
        # Maybe it's an app instead
    return False


def handle_open_app(cmd: str) -> bool:
    m = re.search(r"open (.+)", cmd)
    if m:
        target = m.group(1).strip()
        if open_app(target):
            speak(f"Opening {target}")
            return True
    return False


def handle_whatsapp_call(cmd: str) -> bool:
    # supports: "whatsapp call mom" or "call mom on whatsapp"
    m = re.search(r"whatsapp call (.+)", cmd)
    n = re.search(r"call (.+) on whatsapp", cmd)
    person = None
    if m:
        person = m.group(1).strip()
    elif n:
        person = n.group(1).strip()

    if person:
        # Normalize contact key
        key = person.lower()
        number = CONTACTS.get(key)
        if number:
            speak(f"Opening WhatsApp chat with {person}")
            open_whatsapp_to(number)
        else:
            speak("I don't have that contact saved. Say the number including country code.")
            number_spoken = listen()
            number_spoken = number_spoken.replace(" ", "")
            if number_spoken.startswith("+") and number_spoken[1:].isdigit():
                open_whatsapp_to(number_spoken)
                speak("Opening chat.")
            else:
                speak("That doesn't sound like a valid number.")
        return True
    return False


def handle_search(cmd: str) -> bool:
    m = re.search(r"search (?:for )?(.+)", cmd)
    if m:
        query = m.group(1).strip()
        quick_search(query)
        return True
    return False


def handle_joke(cmd: str) -> bool:
    if "joke" in cmd:
        joke = pyjokes.get_joke()
        speak(joke)
        return True
    return False


def handle_remember(cmd: str) -> bool:
    m = re.search(r"remember that (.+)", cmd)
    if m:
        note = m.group(1).strip()
        MEMO.append(note)
        speak("Got it. I'll remember that.")
        return True
    if "what did i ask you to remember" in cmd or "what do you remember" in cmd:
        if MEMO:
            speak("You asked me to remember: " + "; ".join(MEMO))
        else:
            speak("You haven't asked me to remember anything yet.")
        return True
    return False


def handle_weather(cmd: str) -> bool:
    if any(k in cmd for k in ["weather", "temperature"]):
        city_match = re.search(r"(?:in|at) ([a-zA-Z ]+)$", cmd)
        city = city_match.group(1).strip() if city_match else DEFAULT_CITY
        report = get_weather(city)
        if report:
            speak(report)
        else:
            if not WEATHER_API_KEY:
                speak("Weather is not set up. Add your OpenWeather API key in the code.")
            else:
                speak("Sorry, I couldn't fetch the weather right now.")
        return True
    return False


def handle_greetings(cmd: str) -> bool:
    if any(k in cmd for k in ["hello", "hi ", "hey "]):
        speak("Hello! How can I help you?")
        return True
    if f"hey {ASSISTANT_NAME}" in cmd:
        speak("I'm here. What can I do for you?")
        return True
    return False


HANDLERS: List[CommandHandler] = [
    handle_greetings,
    handle_time,
    handle_date,
    handle_weather,
    handle_wiki,
    handle_youtube,
    handle_search,
    handle_open_site,
    handle_open_app,
    handle_whatsapp_call,
    handle_remember,
    handle_joke,
]


# --------------------------- MAIN LOOP -------------------------------

def run_once() -> None:
    cmd = listen()
    if not cmd:
        return
    # Allow addressing by name: "jarvis, ..."
    if cmd.startswith(ASSISTANT_NAME + ","):
        cmd = cmd[len(ASSISTANT_NAME) + 1 :].strip()
    # Route command
    for h in HANDLERS:
        if h(cmd):
            break
    else:
        speak("Sorry, I didn't catch that. You can say: play song, open notepad, wikipedia Python, weather in Delhi, whatsapp call mom, or remember that ...")


if __name__ == "__main__":
    speak("Hello, I'm ready.")
    while True:
        try:
            run_once()
        except KeyboardInterrupt:
            speak("Goodbye!")
            break
        except Exception as e:
            print("Error:", e)
            # don't crash the loop
            time.sleep(0.5)
