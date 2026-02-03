from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse
from app.services.llm_service import LLMService
from app.services.stt_service import STTService
from app.services.tts_service import TTSService
import shutil
import os
import datetime

app = FastAPI()

llm = LLMService()
stt = STTService()
tts = TTSService()

BASE_DATA_DIR = "data"
os.makedirs(BASE_DATA_DIR, exist_ok=True)

@app.post("/start_interview")
async def start_interview(interview_type: str = Form(...)):
    # 1. Create Unique Session Folder
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    sanitized_type = interview_type.replace(" ", "_").lower()
    session_id = f"{timestamp}_{sanitized_type}"
    
    session_dir = os.path.join(BASE_DATA_DIR, session_id)
    audio_dir = os.path.join(session_dir, "audio")
    os.makedirs(audio_dir, exist_ok=True)
    
    # 2. Initialize Transcript File
    transcript_path = os.path.join(session_dir, "transcript.txt")
    with open(transcript_path, "w") as f:
        f.write(f"Interview Log: {interview_type}\nDate: {timestamp}\n{'-'*40}\n\n")

    # 3. Generate Intro
    text = llm.initialize_session(interview_type)
    
    # 4. Save Audio & Update Transcript
    audio_filename = await tts.generate_audio(text, audio_dir)
    
    with open(transcript_path, "a") as f:
        f.write(f"AI: {text}\n\n")

    return {
        "text": text, 
        "audio_filename": audio_filename, 
        "session_id": session_id
    }

@app.post("/process_interaction")
async def process_interaction(
    file: UploadFile = File(...), 
    session_id: str = Form(...)
):
    # Setup Paths
    session_dir = os.path.join(BASE_DATA_DIR, session_id)
    audio_dir = os.path.join(session_dir, "audio")
    transcript_path = os.path.join(session_dir, "transcript.txt")

    if not os.path.exists(session_dir):
        raise HTTPException(status_code=404, detail="Session not found")

    # 1. Save User Audio
    user_filename = f"user_{datetime.datetime.now().strftime('%H%M%S')}.wav"
    user_audio_path = os.path.join(audio_dir, user_filename)
    
    with open(user_audio_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # 2. STT
    user_text = await stt.transcribe(user_audio_path)
    
    # 3. LLM
    ai_text = llm.get_response(user_text)

    # 4. TTS
    ai_filename = await tts.generate_audio(ai_text, audio_dir)

    # 5. Update Transcript
    with open(transcript_path, "a") as f:
        f.write(f"User: {user_text}\n")
        f.write(f"AI: {ai_text}\n\n")

    return {
        "user_transcription": user_text,
        "ai_response": ai_text,
        "audio_filename": ai_filename
    }

@app.get("/audio/{session_id}/{filename}")
async def get_audio(session_id: str, filename: str):
    path = os.path.join(BASE_DATA_DIR, session_id, "audio", filename)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(path)

@app.post("/end_interview")
async def end_interview(session_id: str = Form(...)):
    grading = llm.grade_interview()
    
    # Append grading to transcript
    session_dir = os.path.join(BASE_DATA_DIR, session_id)
    transcript_path = os.path.join(session_dir, "transcript.txt")
    
    if os.path.exists(transcript_path):
        with open(transcript_path, "a") as f:
            f.write(f"\n{'-'*40}\nGRADING REPORT:\n{grading}\n")

    return {"grading": grading}