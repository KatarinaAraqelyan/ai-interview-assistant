# AI Interview Assistant 🎤🤖

An AI voice interview assistant that asks questions, records your answers, transcribes audio, summarizes responses, and allows follow-up FAQ interactions.

---

## 📦 Installation & Setup

### 1. Clone Repo

```bash
git clone https://github.com/yourusername/ai-interview-assistant.git
cd ai-interview-assistant
```

### 2. Create Virtual Environment

Create a Python virtual environment to manage dependencies:

```bash
python -m venv venv
```

Activate the virtual environment:

* **Mac/Linux:**

```bash
source venv/bin/activate
```

* **Windows:**

```bash
venv\Scripts\activate
```

### 3. Install Requirements

```bash
pip install -r requirements.txt
```

### 4. Download Vosk Model

Download `vosk-model-small-en-us-0.15` from [Vosk Models](https://alphacephei.com/vosk/models) and extract it into the project root:

```
ai-interview-assistant/
  ├── main.py
  ├── vosk-model-small-en-us-0.15/
```

### 5. Set API Keys

Set environment variables before running:

**Mac/Linux (bash/zsh):**

```bash
export OPENAI_API_KEY="your_openai_key"
export ELEVEN_API_KEY="your_elevenlabs_key"
```

**Windows (Powershell):**

```powershell
setx OPENAI_API_KEY "your_openai_key"
setx ELEVEN_API_KEY "your_elevenlabs_key"
```

### 6. Run the Interview Assistant

```bash
python main.py
```

---

## ▶️ Flow

1. The assistant asks **5 interview questions**.
2. You answer **verbally** — it records until silence.
3. Responses are **transcribed and saved**.
4. A **summary JSON/CSV** is generated.
5. You can ask **follow-up FAQ questions**.

---

## 📂 Output Files

* `sessions/interview_<timestamp>.json` → Full transcript
* `sessions/interview_summary_<timestamp>.csv` → Candidate summary
* `faq_<timestamp>.wav` → Saved FAQ audio files

---

## ⚙️ Architecture

* **Input:** Microphone → `sounddevice`
* **Voice Activity Detection (VAD):** `webrtcvad` detects speech vs. silence
* **Automatic Speech Recognition (ASR):** `Vosk` transcribes audio
* **Natural Language Processing (NLP):** OpenAI GPT generates structured summaries
* **Text-to-Speech (TTS):** ElevenLabs reads questions/responses aloud
* **Storage:** JSON + CSV logs of session and summary

---

## 🛠️ Tools & Libraries

* Python 3.10+
* `sounddevice`, `soundfile` → audio recording/playback
* `webrtcvad` → voice activity detection
* `vosk` → speech recognition
* `openai` → GPT-powered summarization
* `elevenlabs` → TTS output
* `difflib`, `csv`, `json` → data handling

---

## 🔑 API Keys

* OpenAI GPT → Summarization
* ElevenLabs → Text-to-speech

---

## 📚 References

* [Vosk Speech Recognition](https://alphacephei.com/vosk/)
* [OpenAI GPT](https://platform.openai.com/)
* [ElevenLabs Text-to-Speech](https://elevenlabs.io/)
* [webrtcvad Python library](https://pypi.org/project/webrtcvad/)
