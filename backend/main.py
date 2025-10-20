import os
from dotenv import load_dotenv

# Load environment variables FIRST before importing other modules
load_dotenv()

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, JSONResponse
from pydantic import BaseModel
import openai
from openai import OpenAI
import agent
import database as db
import io
import base64
from pathlib import Path

# Initialize OpenAI client
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Initialize database
db.init_database()

# Create FastAPI app
app = FastAPI(title="Amenity Booking Voice Agent")

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request/Response models
class TextMessage(BaseModel):
    message: str


class TextResponse(BaseModel):
    response: str


@app.get("/")
async def root():
    return {
        "service": "Amenity Booking Voice Agent",
        "version": "1.0.0",
        "status": "running",
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


@app.post("/chat/text")
async def chat_text(message: TextMessage):
    """
    Process text message and return text response.
    Useful for testing without voice.
    """
    try:
        conversation_agent = agent.get_agent()
        response = conversation_agent.process_message(message.message)
        return TextResponse(response=response)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/chat/voice")
async def chat_voice(audio: UploadFile = File(...)):
    """
    Process voice input and return voice output.
    1. Transcribe audio (STT) using Whisper
    2. Process with LLM agent
    3. Convert response to speech (TTS)
    """
    try:
        # Read audio file
        audio_data = await audio.read()

        # 1. Speech-to-Text using Whisper
        transcript = client.audio.transcriptions.create(
            model="whisper-1", file=("audio.webm", audio_data, "audio/webm")
        )

        user_message = transcript.text
        print(f"[USER TRANSCRIPT]: {user_message}")

        # 2. Process with agent
        conversation_agent = agent.get_agent()
        response_text = conversation_agent.process_message(user_message)
        print(f"[AGENT RESPONSE]: {response_text}")

        # 3. Text-to-Speech
        tts_response = client.audio.speech.create(
            model="tts-1",
            voice="nova",  # Options: alloy, echo, fable, onyx, nova, shimmer
            input=response_text,
            response_format="mp3",
        )

        # Return audio stream
        audio_stream = io.BytesIO(tts_response.content)

        # Remove newlines and extra whitespace from text for headers
        user_message_clean = " ".join(user_message.split())
        response_text_clean = " ".join(response_text.split())

        # Encode to base64 to handle non-ASCII characters in headers
        transcript_b64 = base64.b64encode(user_message_clean.encode("utf-8")).decode(
            "ascii"
        )
        response_b64 = base64.b64encode(response_text_clean.encode("utf-8")).decode(
            "ascii"
        )

        return StreamingResponse(
            audio_stream,
            media_type="audio/mpeg",
            headers={
                "X-Transcript": transcript_b64,
                "X-Response-Text": response_b64,
                "X-Encoding": "base64",
            },
        )

    except Exception as e:
        print(f"Error in chat_voice: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/transcribe")
async def transcribe_audio(audio: UploadFile = File(...)):
    """
    Transcribe audio file to text using Whisper.
    """
    try:
        audio_data = await audio.read()

        transcript = client.audio.transcriptions.create(
            model="whisper-1", file=("audio.webm", audio_data, "audio/webm")
        )

        return {"text": transcript.text}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/synthesize")
async def synthesize_speech(message: TextMessage):
    """
    Convert text to speech using OpenAI TTS.
    """
    try:
        response = client.audio.speech.create(
            model="tts-1", voice="nova", input=message.message, response_format="mp3"
        )

        audio_stream = io.BytesIO(response.content)

        return StreamingResponse(audio_stream, media_type="audio/mpeg")

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/reset")
async def reset_conversation():
    """
    Reset the conversation state.
    """
    agent.reset_agent()
    return {"status": "conversation reset"}


@app.get("/amenities")
async def get_amenities():
    """
    Get list of all amenities.
    """
    amenities = db.get_amenities()
    return {"amenities": amenities}


@app.get("/bookings/{resident_name}")
async def get_bookings(resident_name: str):
    """
    Get all bookings for a resident.
    """
    bookings = db.get_bookings_by_resident(resident_name)
    return {"bookings": bookings}


@app.get("/stats")
async def get_stats():
    """
    Get system statistics.
    """
    conversation_agent = agent.get_agent()
    return {
        "conversation_length": len(conversation_agent.conversation_history),
        "total_amenities": len(db.get_amenities()),
    }


if __name__ == "__main__":
    import uvicorn

    print("Starting Amenity Booking Voice Agent...")
    print("API will be available at http://localhost:8000")
    print("Docs available at http://localhost:8000/docs")
    uvicorn.run(app, host="0.0.0.0", port=8000)
