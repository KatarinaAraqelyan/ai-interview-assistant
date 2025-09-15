import os
import io
import json
import time
import wave
import queue
import sounddevice as sd
import soundfile as sf
import webrtcvad
import csv
import difflib
from vosk import Model, KaldiRecognizer

# config
OPENAI_KEY = os.getenv("OPENAI_API_KEY")
ELEVEN_KEY = os.getenv("ELEVEN_API_KEY")

client, tts_client = None, None
try:
    from openai import OpenAI
    client = OpenAI(api_key=OPENAI_KEY)
except Exception as e:
    print("⚠️ OpenAI not available:", e)

try:
    from elevenlabs import ElevenLabs
    tts_client = ElevenLabs(api_key=ELEVEN_KEY)
except Exception as e:
    print("⚠️ ElevenLabs not available:", e)

VOSK_MODEL_PATH = "vosk-model-small-en-us-0.15"

# FAQ context
FAQ_CONTEXT = {
    "What’s the cost of the program?": "The program costs $5000, with flexible installment plans.",
    "Do I need a technical background?": "No prior technical background is required, though familiarity with basic computer usage is helpful.",
    "Can I do this part-time?": "Yes, the program is designed to be flexible and can be completed part-time alongside work or studies."
}

# Interview Questions
QUESTIONS = [
    "What is your full name and background?",
    "Why are you interested in joining the program?",
    "What’s your experience with data science or AI?",
    "What are your short-term and long-term goals?",
    "Are you ready to start immediately? If not, when?"
]

if not os.path.exists(VOSK_MODEL_PATH):
    raise FileNotFoundError(f" Vosk model not found at {VOSK_MODEL_PATH}")
model = Model(VOSK_MODEL_PATH)

vad = webrtcvad.Vad(2)

def record_until_silence(filename="answer.wav", max_silence=4, samplerate=16000):
    print("🎤 Recording... Speak now.")
    q = queue.Queue()

    def callback(indata, frames, time_info, status):
        q.put(bytes(indata))

    with sd.RawInputStream(samplerate=samplerate, blocksize=320, dtype="int16",
                           channels=1, callback=callback):
        frames = []
        silence_time = 0
        speaking = False
        start_time = time.time()

        while True:
            data = q.get()
            frames.append(data)

            if vad.is_speech(data, samplerate):
                speaking = True
                silence_time = 0
            else:
                if speaking:
                    silence_time += 0.02

            if silence_time > max_silence:
                break
            if time.time() - start_time > 60:
                break

    wf = wave.open(filename, "wb")
    wf.setnchannels(1)
    wf.setsampwidth(2)
    wf.setframerate(samplerate)
    wf.writeframes(b"".join(frames))
    wf.close()

    print(f" Recording saved: {filename}")
    return filename

def transcribe_audio(filename):
    wf = wave.open(filename, "rb")
    rec = KaldiRecognizer(model, wf.getframerate())
    rec.SetWords(True)
    text = ""
    while True:
        data = wf.readframes(4000)
        if len(data) == 0:
            break
        if rec.AcceptWaveform(data):
            result = json.loads(rec.Result())
            text += " " + result.get("text", "")
    final_res = json.loads(rec.FinalResult())
    text += " " + final_res.get("text", "")
    wf.close()
    return text.strip()

def speak_text(text, voice_id="cjVigY5qzO86Huf0OWal"):
    if not tts_client:
        print("🔊 (TTS disabled) ->", text)
        return
    try:
        audio = tts_client.text_to_speech.convert(
            voice_id=voice_id,
            model_id="eleven_monolingual_v1",
            text=text
        )
        audio_bytes = b"".join(chunk for chunk in audio)
        with sf.SoundFile(io.BytesIO(audio_bytes)) as f:
            data = f.read(dtype="int16")
            sd.play(data, f.samplerate)
            sd.wait()
    except Exception as e:
        print("⚠️ TTS error:", e)
        print("🔊", text)


def answer_faq(question):
    qkeys = list(FAQ_CONTEXT.keys())
    match = difflib.get_close_matches(question, qkeys, n=1, cutoff=0.4)
    if match:
        return FAQ_CONTEXT[match[0]]
    return "I don’t know the answer to that."

def fallback_summary(responses):
    summary = {
        "name": "",
        "background": "",
        "interest": "",
        "experience": "",
        "goals": "",
        "readiness": ""
    }
    for r in responses:
        q, a = r["question"].lower(), r["answer"]
        if "name" in q:
            summary["name"] = a
            summary["background"] = a
        elif "interested" in q:
            summary["interest"] = a
        elif "experience" in q:
            summary["experience"] = a
        elif "goals" in q:
            summary["goals"] = a
        elif "ready" in q:
            summary["readiness"] = a
    return summary

# main Interview Flow
def run_interview():
    session = {
        "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "responses": []
    }

    for q in QUESTIONS:
        speak_text(q)
        print("🤖 Q:", q)

        answer = ""
        while not answer or len(answer.split()) < 3:
            filename = record_until_silence()
            answer = transcribe_audio(filename)
            print("📝 You said:", repr(answer))
            if len(answer.split()) < 3:
                speak_text("I didn’t catch that clearly. Could you repeat?")

        session["responses"].append({
            "question": q,
            "answer": answer,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        })

    session["ended_at"] = time.strftime("%Y-%m-%d %H:%M:%S")

    # Save transcript JSON
    os.makedirs("sessions", exist_ok=True)
    json_file = f"sessions/interview_{int(time.time())}.json"
    with open(json_file, "w") as f:
        json.dump(session, f, indent=2)
    print(f"📂 Session saved to {json_file}")

    # Summarization
    summary_dict = {}

    try:
        if client:
            qa_pairs = "\n".join([f"Q: {r['question']}\nA: {r['answer']}" for r in session["responses"]])
            summary_prompt = f"""
            You are an assistant. Given this interview transcript:
            {qa_pairs}

            Summarize the candidate’s answers in JSON with fields:
            - name
            - background
            - interest
            - experience
            - goals
            - readiness
            """

            summary = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": summary_prompt}]
            )
            summary_text = summary.choices[0].message.content
            print("\n📊 Summary:\n", summary_text)

            # Try to parse JSON
            try:
                summary_dict = json.loads(summary_text)
            except Exception:
                print("⚠️ Could not parse LLM JSON, skipping CSV export.")

        else:
            raise RuntimeError("OpenAI not available")

    except Exception as e:
        print("⚠️ Summary failed:", e)
        summary_dict = fallback_summary(session["responses"])
        print("\n📊 Fallback Summary:\n", json.dumps(summary_dict, indent=2))

    # Save summary to CSV
    if summary_dict:
        csv_file = f"sessions/interview_summary_{int(time.time())}.csv"
        with open(csv_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=summary_dict.keys())
            writer.writeheader()
            writer.writerow(summary_dict)
        print(f"📂 Summary CSV saved to {csv_file}")
    else:
        print("⚠️ No summary data to save.")

    # FAQ Q&A Loop
    print("\n You can now ask follow-up questions (say 'quit' to exit).")
    speak_text("You can now ask follow-up questions. Say quit to exit.")

    while True:
        try:
            fn_q = record_until_silence(filename=f"faq_{int(time.time())}.wav", max_silence=3.0)
            user_q = transcribe_audio(fn_q)
            print("You asked:", repr(user_q))

            if not user_q or user_q.lower() in ("quit", "exit", "stop", "thank you"):
                print("👋 Ending FAQ session.")
                speak_text("Thank you. Goodbye.")
                break

            answer = answer_faq(user_q)
            print("🤖 Answer:", answer)
            speak_text(answer)

        except KeyboardInterrupt:
            print("👋 Session interrupted.")
            break

if __name__ == "__main__":
    run_interview()
