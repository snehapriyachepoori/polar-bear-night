"""voice_place.py - the voice-over, written AFTER the screenplay, placed INTO the scenes (picture times are fixed).
Each line starts at its own time inside its scene; silences are on purpose (the SNAP, the flare burst).
usage (laptop, light work, no rendering):  python voice_place.py [voice=am_michael] [speed=1.0]
-> voice.wav (90 s), words.json (word times on the film clock, for the centre captions), script.txt
Warns if a line runs into the next one or past its scene."""
import os, sys, json
import numpy as np, soundfile as sf

LINES = [  # (start s, text)  - calm narrator speaking to "you"; short, so the pictures breathe
    (0.3, "The biggest hunter on land."),
    (2.0, "And it's doing nothing. For hours."),
    (6.7, "Seals breathe air, through holes in the ice."),
    (10.1, "It sniffs out the right one, and waits."),
    (12.6, "And the fox waits too."),
    (14.3, "Forty kilometres an hour, but only for seconds."),
    (17.4, "Its body is a heater."),
    (19.5, "Hollow hairs. Black skin. Ten centimetres of fat."),
    (22.6, "So it rests a lot."),
    (24.3, "At night it sleeps. Its nose doesn't."),
    (27.2, "And tonight, the wind carries something new."),
    (32.2, "That's you. Cooking outside your tent."),
    (34.6, "Wrong."),
    (36.3, "Cook far away, downwind. Lock your food away from your bed."),
    (40.2, "A quick selfie without a glove?"),
    (42.4, "At minus forty, bare skin can freeze in minutes."),
    (45.6, "Dress in layers, like the bear."),
    (48.2, "Tents leak heat. Snow doesn't."),
    (50.8, "Dig the door lower than your bed."),
    (54.6, "Cold air sinks into the tunnel. Warm air stays with you."),
    (58.2, "Morning. Huge footprints."),
    (61.6, "Don't run."),
    (63.2, "It's twice as fast."),
    (64.4, "Stand still. Call your group. Look big. Be loud."),
    (69.5, "A flare, between you and the bear."),
    (72.3, "Give it space, and it goes back to its life."),
    (75.2, "Waiting, patiently, for the next seal."),
    (82.3, "Polar bears attack people only one to three times a year."),
    (86.1, "Because of rules like these."),
    (87.9, "So, could you survive one night?"),
]
END = 90.0
TTS = "C:/Users/91798/OneDrive/Desktop/youtube/Invention Explainer/lift_video/tts/"

if __name__ == '__main__':
    voice = sys.argv[1] if len(sys.argv) > 1 else 'am_michael'
    speed = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
    open('script.txt', 'w', encoding='utf-8').write('\n'.join(f'{t:5.1f}  {x}' for t, x in LINES) + '\n')
    from kokoro_onnx import Kokoro
    k = Kokoro(TTS + 'kokoro-v1.0.onnx', TTS + 'voices-v1.0.bin')
    sr = 24000; buf = np.zeros(int((END + 1) * sr), np.float32); placed = []; free_at = 0.0
    for i, (t0, text) in enumerate(LINES):
        a, sr_ = k.create(text, voice=voice, speed=speed, lang='en-us')
        assert sr_ == sr
        idx = np.where(np.abs(a) > 0.01)[0]; a = a[max(0, idx[0] - 120):idx[-1] + 240]
        start = max(t0, free_at + 0.12)
        if start > t0 + 0.05: print(f'WARN line {i} pushed {start - t0:.2f}s late: {text}')
        dur = len(a) / sr; nxt = LINES[i + 1][0] if i + 1 < len(LINES) else END
        if start + dur > nxt: print(f'WARN line {i} ({dur:.2f}s) runs {start + dur - nxt:.2f}s into the next cue: {text}')
        j = int(start * sr); buf[j:j + len(a)] += a[:len(buf) - j]
        placed.append((start, dur, text)); free_at = start + dur
    buf = buf[:int(END * sr)]
    sf.write('voice.wav', buf, sr)
    # word times: Whisper on each placed line (accurate, and already on the film clock)
    from faster_whisper import WhisperModel
    m = WhisperModel("small.en", device="cpu", compute_type="int8")
    words = []
    for start, dur, text in placed:
        seg = buf[int(start * sr):int((start + dur) * sr)]
        x16 = np.interp(np.arange(int(len(seg) * 16000 / sr)) / 16000, np.arange(len(seg)) / sr, seg).astype(np.float32)
        segs, _ = m.transcribe(x16, word_timestamps=True, initial_prompt=text)
        for s_ in segs:
            for w in s_.words:
                words.append({'w': w.word.strip(), 's': round(start + w.start, 3), 'e': round(start + w.end, 3)})
    json.dump(words, open('words.json', 'w'), indent=0)
    print(f'voice.wav {END:.0f}s, {len(words)} words, speech {sum(d for _, d, _ in placed):.1f}s')
    for s, d, x in placed: print(f'  {s:5.2f}-{s + d:5.2f}  {x}')
