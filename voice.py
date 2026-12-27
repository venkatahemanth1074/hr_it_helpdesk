import base64
import os
import tempfile

import numpy as np
import pyttsx3
import sounddevice as sd
import soundfile as sf
from dotenv import load_dotenv
from openai import OpenAI

from agent import ask

load_dotenv()

SAMPLE_RATE = 16000

stt_client = OpenAI(
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    api_key=os.environ["GEMINI_API_KEY"],
)

# Hint to the transcriber about the vocabulary we expect
TRANSCRIBE_PROMPT = (
    "Transcribe this audio exactly. Reply with only the spoken words, nothing else. "
    "Employee IDs look like the letter E followed by three digits, for example E102 or E111. "
    "Write employee IDs as E plus digits. Write numbers as digits, for example 300 rather than three hundred."
)


def record():
    """Record until the user presses Enter again. Returns the path of a WAV file."""
    frames = []

    def callback(indata, frame_count, time_info, status):
        frames.append(indata.copy())

    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="int16", callback=callback):
        print("Recording... speak your question, then press Enter to stop.")
        input()

    if not frames:
        return None
    audio = np.concatenate(frames)
    path = os.path.join(tempfile.gettempdir(), "question.wav")
    sf.write(path, audio, SAMPLE_RATE)
    return path


def transcribe(wav_path):
    """Convert the recording to text by sending the audio to Gemini as a chat message."""
    with open(wav_path, "rb") as f:
        audio_b64 = base64.b64encode(f.read()).decode("utf-8")

    response = stt_client.chat.completions.create(
        model="gemini-2.5-flash",
        temperature=0,
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": TRANSCRIBE_PROMPT},
                    {"type": "input_audio", "input_audio": {"data": audio_b64, "format": "wav"}},
                ],
            }
        ],
    )
    return (response.choices[0].message.content or "").strip()


def speak(text):
    """Read the answer aloud with a Windows voice."""
    engine = pyttsx3.init()
    engine.say(text)
    engine.runAndWait()


def main():
    print("Voice helpdesk.")
    while True:
        command = input("\nPress Enter to speak, or type q and Enter to quit: ")
        if command.strip().lower() == "q":
            break
        if command.strip():
            print("Just press Enter to start speaking. Don't type the question.")
            continue

        wav = record()
        if wav is None:
            print("No audio recorded.")
            continue

        question = transcribe(wav)
        print(f"You said: {question}")
        if not question:
            print("I did not catch that. Try again.")
            continue

        answer = ask(question)
        print(f"Answer: {answer}")
        speak(answer)


if __name__ == "__main__":
    main()