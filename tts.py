"""Kokoro voice + Whisper word timings -> voice.wav, words.json
usage: python tts.py [voice] [speed]   (run inside the project folder; target pace 3.3 words/s)"""
import os, sys, json, wave, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
ROOT = os.getcwd()
TTS = "C:/Users/91798/OneDrive/Desktop/youtube/Invention Explainer/lift_video/tts/"
voice = sys.argv[1] if len(sys.argv) > 1 else 'am_puck'
speed = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
lines = [l.strip() for l in open('script.txt', encoding='utf-8') if l.strip()]
k = Kokoro(TTS + 'kokoro-v1.0.onnx', TTS + 'voices-v1.0.bin')
out = []
for i, l in enumerate(lines):
    a, sr = k.create(l, voice=voice, speed=speed, lang='en-us')
    idx = np.where(np.abs(a) > 0.01)[0]; a = a[max(0, idx[0]-200):idx[-1]+300]
    out.append(a); out.append(np.zeros(int((0.14 if i < len(lines)-1 else 0.05) * sr), np.float32))
v = np.concatenate(out); sf.write('voice.wav', v, sr)
from faster_whisper import WhisperModel
m = WhisperModel("small.en", device="cpu", compute_type="int8")
v16 = np.interp(np.arange(int(len(v)*16000/sr))/16000, np.arange(len(v))/sr, v).astype(np.float32)
segs, _ = m.transcribe(v16, word_timestamps=True, initial_prompt=" ".join(lines))
words = [{'w': w.word.strip(), 's': round(w.start, 3), 'e': round(w.end, 3)} for s in segs for w in s.words]
json.dump(words, open('words.json', 'w'), indent=0)
print(round(len(v)/sr, 2), 's,', len(words), 'words,', round(len(words)/(len(v)/sr), 2), 'words/s (target 3.3)'); print(' '.join(f"{w['w']}@{w['s']}" for w in words))
