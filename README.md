# 🏢 Amenity Booking Voice Agent

A voice-enabled AI agent for booking building amenities (gym, pool, community room, etc.) built with OpenAI GPT-4o, Whisper, and FastAPI.

## Screen Recorded Video: https://youtu.be/9wnkSdx3bgU

## 📋 Overview

This proof-of-concept demonstrates a conversational AI system that allows residents to book building amenities through natural voice interaction. The system handles:

- Natural language understanding of booking requests
- Speech-to-text transcription
- Intelligent conversation management with state tracking
- Tool calling for availability checking and booking creation
- Text-to-speech responses
- Error handling and conversational recovery

## 🎯 Job to be Done

**"As a resident, I want to reserve building amenities by voice so that I can secure access while multitasking or when apps are inconvenient."**

### Why Voice?

- **Hands-free operation**: Book while cooking, exercising, or commuting
- **Accessibility**: Easier for elderly residents or those with limited tech literacy
- **Speed**: Faster than navigating multiple app screens
- **Universal access**: Works with any phone, no app download required
- **Multitasking**: Make bookings without interrupting current activities

## 🏗️ Architecture

```
┌─────────────┐
│   Browser   │ (Web Audio API)
└──────┬──────┘
       │
       │ Audio Stream
       ▼
┌─────────────┐
│   FastAPI   │ (Backend Server)
│   Backend   │
└──────┬──────┘
       │
       ├──► OpenAI Whisper (STT)
       │
       ├──► GPT-4o-mini (LLM + Function Calling)
       │    └──► Tool Execution
       │         ├─ check_availability()
       │         ├─ create_booking()
       │         ├─ list_amenities()
       │         └─ get_my_bookings()
       │
       ├──► SQLite Database
       │
       └──► OpenAI TTS (Text-to-Speech)
```

## 🛠️ Technology Stack

### Core Technologies

- **LLM**: OpenAI GPT-4o-mini (cost-effective, function calling support)
- **STT**: OpenAI Whisper API (high accuracy, multilingual)
- **TTS**: OpenAI TTS API (natural voice synthesis)
- **Backend**: FastAPI (async Python web framework)
- **Database**: SQLite (lightweight, file-based)
- **Frontend**: Vanilla JavaScript with Web Audio API

### Key Features

- **Function Calling**: Structured tool execution for booking operations
- **State Management**: Tracks conversation context and user information
- **Error Handling**: Graceful recovery from invalid inputs
- **Real-time Processing**: Async audio streaming and processing

## 📦 Installation

### Prerequisites

- Python 3.9+
- OpenAI API key ($5 free credit available)
- Modern web browser (Chrome, Firefox, Safari, Edge)

### Step 1: Clone/Download the Project

```bash
cd amenity-voice-agent
```

### Step 2: Set Up Backend

```bash
cd backend

# Create virtual environment (recommended)
python -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate
# On Windows:
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Step 3: Configure API Keys

1. Get your OpenAI API key:

   - Go to https://platform.openai.com/signup
   - Create an account (you get $5 free credit)
   - Navigate to API Keys section
   - Create a new secret key

2. Create `.env` file:

```bash
# Copy the example file
cp ../.env.example .env

# Edit .env and add your API key
# .env should contain:
OPENAI_API_KEY=sk-your-actual-api-key-here
BUILDING_NAME=Sunset Towers
RESIDENT_PHONE=+1234567890
```

### Step 4: Initialize Database

```bash
python database.py
```

Expected output:

```
Database initialized at ../data/bookings.db
Available amenities:
  - Gym: Fully equipped fitness center
  - Pool: Outdoor heated pool
  - Community Room: Large event space
  - BBQ Area: Outdoor grilling station
  - Guest Suite: Overnight accommodation
```

### Step 5: Start Backend Server

```bash
python main.py
```

Expected output:

```
Starting Amenity Booking Voice Agent...
INFO:     Started server process
INFO:     Uvicorn running on http://0.0.0.0:8000
```

Keep this terminal open!

### Step 6: Open Frontend

1. Open a new terminal
2. Navigate to the frontend folder:

```bash
cd ../frontend
```

3. Start a simple HTTP server:

```bash
# Python 3
python -m http.server 8080

# Or if you have Node.js:
npx serve .
```

4. Open your browser and go to:
   - `http://localhost:8080` (if using Python)
   - Or whatever port your server shows

## 🎮 Usage

### Making a Booking

1. Click "Start Recording"
2. Speak your request:

   - "I want to book the gym tomorrow at 7pm"
   - "Book the pool for tonight at 8"
   - "Reserve the community room for Friday at 2pm"

3. The agent will:
   - Transcribe your speech
   - Check availability
   - Ask for your name and unit (if not provided)
   - Confirm details
   - Create the booking
   - Respond with voice confirmation

### Example Conversations

**Simple Booking:**

```
User: "Book the gym for tomorrow at 7pm"
Agent: "I'd be happy to help! Let me check availability...
        Great news! The gym is available tomorrow at 7 PM.
        May I have your name and unit number?"
User: "Sarah Chen, unit 304"
Agent: "Perfect! Just to confirm - booking the gym for tomorrow,
        October 19th at 7:00 PM for 2 hours. Is that correct?"
User: "Yes"
Agent: "All set! Your gym booking is confirmed.
        You're reserved from 7:00 to 9:00 PM."
```

**Handling Unavailability:**

```
User: "I need the pool tonight at 6"
Agent: "Let me check that for you... Unfortunately, the pool
        is already booked at 6 PM tonight. I can offer you
        8 PM tonight or 6 PM tomorrow. Which works better?"
User: "Tomorrow at 6 works"
Agent: "Great! May I have your name and unit number?"
```

## 🧪 Testing

### Manual Testing Scenarios

1. **Happy Path**: Book an available amenity
2. **Conflict Handling**: Try to book an occupied time slot
3. **Ambiguous Input**: Say "book gym tonight" (tests time parsing)
4. **Information Gathering**: Say "book gym" without details
5. **Cancellation**: "Cancel my booking" or "What are my bookings?"

### API Testing (Optional)

You can test the API directly using the interactive docs:

1. Go to `http://localhost:8000/docs`
2. Use `/amenities` to see all available amenities
3. Use `/bookings/{resident_name}` to check bookings


### 🚀 Future Enhancements

- [ ] Twilio integration for phone calls
- [ ] SMS confirmations
- [ ] Calendar sync (Google Calendar, iCal)
- [ ] Multi-user conflict resolution
- [ ] Payment processing integration
- [ ] Recurring bookings
- [ ] Guest pass generation
- [ ] Amenity usage analytics
- [ ] Push notifications
- [ ] Multi-language support

## 🔧 Troubleshooting

### Issue: "Cannot connect to backend"

- **Solution**: Make sure backend is running on port 8000
- Check: `curl http://localhost:8000/health`

### Issue: "Microphone access denied"

- **Solution**: Enable microphone permissions in browser settings
- Chrome: Settings → Privacy and Security → Site Settings → Microphone

### Issue: "OpenAI API error"

- **Solution**: Check your API key in `.env`
- Verify you have credits: https://platform.openai.com/usage

### Issue: "Module not found"

- **Solution**: Make sure virtual environment is activated
- Run: `pip install -r requirements.txt` again

### Issue: "Database locked"

- **Solution**: Close any other processes accessing the database
- Delete `data/bookings.db` and reinitialize with `python database.py`


