import glob, json, subprocess, sys
import numpy as np
from faster_whisper import WhisperModel
m = WhisperModel("small.en", device="cpu", compute_type="int8")
out = {}
for f in sorted(glob.glob(sys.argv[1] + "/*.mp4")):
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    audio = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768.0
    segs, _ = m.transcribe(audio, word_timestamps=True)
    out[f.split('/')[-1]] = [[round(w.start, 2), round(w.end, 2), w.word] for s in segs for w in s.words]
json.dump(out, open(sys.argv[2], "w"), indent=1)
