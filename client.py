import requests
import sounddevice as sd
import soundfile as sf
import numpy as np
import queue
import sys
import time

# --- Configuration ---
API_URL = "http://127.0.0.1:8000"
SAMPLE_RATE = 16000
CHANNELS = 1

# VAD Parameters
SILENCE_DURATION = 2.0    
SPEECH_THRESHOLD_MULTIPLIER = 2.0
INTERVIEW_DURATION_LIMIT = 20 * 60  # <--- 20 Minutes in seconds

# --- Globals ---
audio_queue = queue.Queue()

def play_audio(session_id, filename):
    """Downloads and plays audio using the new session-based path."""
    if not filename: return
    
    # Update URL to include session_id
    url = f"{API_URL}/audio/{session_id}/{filename}"
    
    try:
        r = requests.get(url)
        temp_file = "temp_incoming.wav"
        with open(temp_file, "wb") as f:
            f.write(r.content)
            
        data, fs = sf.read(temp_file)
        sd.play(data, fs)
        sd.wait()
    except Exception as e:
        print(f"[!] Error playing audio: {e}")

def calibrate_noise(duration=1.0):
    print("Adjusting microphone sensitivity... (please stay quiet)")
    recording = sd.rec(int(duration * SAMPLE_RATE), samplerate=SAMPLE_RATE, channels=CHANNELS)
    sd.wait()
    rms = np.sqrt(np.mean(recording**2))
    threshold = max(rms * SPEECH_THRESHOLD_MULTIPLIER, 0.005) 
    print(f"Threshold set to: {threshold:.4f}")
    return threshold

def record_audio_vad(threshold):
    print("\n🎤 Listening... (Speak now)")
    with audio_queue.mutex:
        audio_queue.queue.clear()
    recording = []
    silent_chunks = 0
    is_speaking = False
    has_spoken_at_least_once = False
    block_duration = 0.1 
    block_size = int(SAMPLE_RATE * block_duration)
    max_silent_blocks = int(SILENCE_DURATION / block_duration)

    def callback(indata, frames, time, status):
        audio_queue.put(indata.copy())

    with sd.InputStream(samplerate=SAMPLE_RATE, channels=CHANNELS, blocksize=block_size, callback=callback):
        while True:
            chunk = audio_queue.get()
            recording.append(chunk)
            rms = np.sqrt(np.mean(chunk**2))
            if rms > threshold:
                is_speaking = True
                has_spoken_at_least_once = True
                silent_chunks = 0 
                sys.stdout.write("█") 
                sys.stdout.flush()
            else:
                if is_speaking:
                    silent_chunks += 1
                    sys.stdout.write(".") 
                    sys.stdout.flush()
            if has_spoken_at_least_once and silent_chunks > max_silent_blocks:
                print("\n🛑 Silence detected. Sending response...")
                break
            if len(recording) * block_duration > 15.0 and not has_spoken_at_least_once:
                 print("\n🛑 No speech detected for 15s. Stopping.")
                 break
    audio_data = np.concatenate(recording, axis=0)
    filename = "temp_input.wav"
    sf.write(filename, audio_data, SAMPLE_RATE)
    return filename

def main():

    print("=== AI Mock Interview Platform ===")
    threshold = calibrate_noise()

    print("1. Root Cause Analysis") # Changed names to match keys
    print("2. Product Metrics")
    print("3. Guesstimates")
    print("4. Product Improvement")
    print("5. Product Design")
    
    choice = input("Select interview type (1-5): ")
    
    # EXACT KEYS from questions.py
    types = {
        "1": "Root Cause Analysis",
        "2": "Product Metrics",
        "3": "Guesstimates",
        "4": "Product Improvement",
        "5": "Product Design"
    }
    
    interview_type = types.get(choice, "Root Cause Analysis") # Default fallback

    print(f"\n🚀 Starting {interview_type} Interview...")
    try:
        res = requests.post(f"{API_URL}/start_interview", data={"interview_type": interview_type})
        data = res.json()
        
        # Capture Session ID
        session_id = data['session_id']
        
        print(f"\n🤖 AI: {data['text']}")
        play_audio(session_id, data['audio_filename'])
    except Exception as e:
        print(f"Server error: {e}")
        return

    # --- TRACKER START ---
    start_time = time.time()
    
    # 2. Conversation Loop
    while True:
        # --- TIME CHECK ---
        elapsed = time.time() - start_time
        if elapsed > INTERVIEW_DURATION_LIMIT:
            print(f"\n⏰ Time limit reached ({int(INTERVIEW_DURATION_LIMIT/60)} mins). Wrapping up...")
            break

        user_audio_file = record_audio_vad(threshold)
        
        with open(user_audio_file, "rb") as f:
            # Send session_id with the file
            files = {"file": (user_audio_file, f, "audio/wav")}
            data_payload = {"session_id": session_id} 
            
            try:
                res = requests.post(f"{API_URL}/process_interaction", files=files, data=data_payload)
                res_data = res.json()
                
                user_text = res_data.get('user_transcription', '')
                ai_text = res_data.get('ai_response', '')
                
                print(f"\n👤 You: {user_text}")
                print(f"🤖 AI: {ai_text}")
                
                play_audio(session_id, res_data['audio_filename'])
                
                if "interview done" in ai_text.lower():
                    print("\n✅ Interview Completed.")
                    break
                    
                if "end interview" in user_text.lower():
                    break
                    
            except Exception as e:
                print(f"Error processing audio: {e}")
                break

    # 3. Grading
    print("\n📝 Generating Feedback...")
    try:
        # Pass session_id for grading
        res = requests.post(f"{API_URL}/end_interview", data={"session_id": session_id})
        print("\n" + "="*40)
        print(res.json()['grading'])
        print("="*40 + "\n")
        print(f"Transcript saved to: data/{session_id}/transcript.txt")
    except Exception as e:
        print(f"Error fetching grading: {e}")

if __name__ == "__main__":
    main()