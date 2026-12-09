import glob, json, sys
from faster_whisper import WhisperModel
m = WhisperModel("small.en", device="cpu", compute_type="int8")
out = {}
for f in sorted(glob.glob(sys.argv[1] + "/*.mp4")):
    segs, _ = m.transcribe(f, word_timestamps=True, vad_filter=False)
    out[f.split('/')[-1]] = [[round(w.start, 2), round(w.end, 2), w.word] for s in segs for w in s.words]
json.dump(out, open(sys.argv[2], "w"), indent=1)
