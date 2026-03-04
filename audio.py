import sounddevice as sd
import numpy as np
import wave
import subprocess
import sys

SAMPLE_RATE = 16000
CHANNELS = 1

class JarvisAudio:
    def __init__(self):
        print("[Audio] Initializing Microphone & Speakers...")

    def listen(self):
        print("[Audio] Listening... (Speak now)")
        duration = 5
        recording = sd.rec(
            int(duration * SAMPLE_RATE),
            samplerate=SAMPLE_RATE,
            channels=CHANNELS,
            dtype='float32'
        )
        sd.wait()
        print("[Audio] Finished recording.")
        filename = "/tmp/jarvis_input.wav"
        self._save_wav(filename, recording)
        return filename

    def transcribe(self, audio_path):
        import whisper
        # ✅ tiny model — 4x faster than base, good enough for commands
        model = whisper.load_model("tiny")
        result = model.transcribe(audio_path, fp16=False, language="en")
        return result["text"].strip()

    def speak(self, text):
        print(f"[Audio] Jarvis says: {text}")
        subprocess.run(f'say "{text}"', shell=True)

    def _save_wav(self, filename, data):
        data = (data * 32767).astype(np.int16)
        with wave.open(filename, 'w') as wf:
            wf.setnchannels(CHANNELS)
            wf.setsampwidth(2)
            wf.setframerate(SAMPLE_RATE)
            wf.writeframes(data.tobytes())


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(1)
    cmd = sys.argv[1]
    engine = JarvisAudio()

    if cmd == "listen":
        path = engine.listen()
        print(f"RESULT:{path}")

    elif cmd == "transcribe":
        audio_path = sys.argv[2]
        result_path = "/tmp/jarvis_transcript.txt"
        text = engine.transcribe(audio_path)
        # ✅ Write to file instead of stdout — avoids Whisper log noise burying RESULT
        with open(result_path, "w") as f:
            f.write(text)
        print(f"RESULT:{result_path}")

    elif cmd == "speak":
        text = " ".join(sys.argv[2:])
        engine.speak(text)
