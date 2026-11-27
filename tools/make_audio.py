"""Make British-English audio for every word, sentence and passage line in Word Ladder 3000.

Uses Kokoro (free, offline). Safe to stop and run again: finished clips are skipped.
Output: <this folder>\\audio\\<hash>.ogg  and  audio\\index.json
"""
import json, os, re, subprocess, struct, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "audio_work")
OUT = os.path.join(HERE, "audio")
CONTENT = os.path.join(HERE, "lessons_content_200.json")
BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
MODEL, VOICES = "kokoro-v1.0.onnx", "voices-v1.0.bin"
VOICE_LIST = ["bf_emma", "bm_george", "bf_isabella", "bm_lewis"]  # British voices

def ah(s):  # same hash as the app (index.html)
    a, b = 0x811C9DC5, 5381
    u = s.encode("utf-16-le")
    for c in struct.unpack("<%dH" % (len(u) // 2), u):
        a ^= c
        a = (a * 16777619) & 0xFFFFFFFF
        b = (b * 33 + c) & 0xFFFFFFFF
    return "%08x%08x" % (a, b)

SENT = re.compile(r'[^.!?]+[.!?]+["\']?|[^.!?]+$')
def split_sent(t):
    out = []
    for line in re.split(r"\n+", t):
        out += SENT.findall(line) or [line]
    return [s.strip() for s in out if s.strip()]

def collect():
    """Return an ordered list of (text, voice, speed). Same order as the lessons."""
    d = json.load(open(CONTENT, encoding="utf-8"))["lessons"]
    items, seen = [], set()
    def add(text, voice="bf_emma", speed=1.0):
        text = text.strip()
        k = ah(text)
        if text and k not in seen:
            seen.add(k)
            items.append((text, voice, speed))
    add("Hello! I reckon you're making brilliant progress with your English.")
    for n in sorted(d, key=int):
        L = d[n]
        for w in L["words"]:
            add(w, "bf_emma", 0.9)
        for w in L["words"]:
            for s in L["cards"][w].get("ex", []):
                add(s)
        for p in L["passages"]:
            speakers = {}
            for line in re.split(r"\n+", p["text"]):
                m = re.match(r"^([A-Z][a-z]+):", line)
                voice = "bf_emma"
                if m and p["type"] == "conversation":
                    voice = VOICE_LIST[speakers.setdefault(m.group(1), len(speakers) % len(VOICE_LIST))]
                for s in (SENT.findall(line) or [line]):
                    s = s.strip()
                    if s:
                        add(re.sub(r"^[A-Z][a-z]+:\s*", "", s), voice)
    return items

def download(name):
    path = os.path.join(WORK, name)
    if os.path.exists(path) and os.path.getsize(path) > 1_000_000:
        return path
    os.makedirs(WORK, exist_ok=True)
    print("Downloading", name, "(one time only)...")
    tmp = path + ".part"
    def hook(b, bs, total):
        if total > 0 and b % 200 == 0:
            print("  %d%%" % min(100, b * bs * 100 // total), end="\r", flush=True)
    urllib.request.urlretrieve(BASE + name, tmp, hook)
    os.replace(tmp, path)
    print()
    return path

def encoder():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()

def write_ogg(ffmpeg, samples, sr, path):
    import numpy as np
    raw = np.asarray(samples, dtype="float32").tobytes()
    cmd = [ffmpeg, "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-",
           "-c:a", "libopus", "-b:a", "28k", "-application", "audio", path]
    r = subprocess.run(cmd, input=raw, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode(errors="ignore")[:300])

def finish():
    """Run after all workers are finished: writes index.json and packs everything into one zip."""
    import zipfile
    items = collect()
    keys = [ah(t) for t, _, _ in items]
    have = [k for k in keys if os.path.exists(os.path.join(OUT, k + ".ogg")) and os.path.getsize(os.path.join(OUT, k + ".ogg")) > 200]
    json.dump(have, open(os.path.join(OUT, "index.json"), "w"))
    print("Clips ready: %d of %d" % (len(have), len(keys)))
    zp = os.path.join(HERE, "audio_pack.zip")
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_STORED) as z:
        for k in have:
            z.write(os.path.join(OUT, k + ".ogg"), "audio/" + k + ".ogg")
        z.write(os.path.join(OUT, "index.json"), "audio/index.json")
    print("Packed:", zp, "(%d MB)" % (os.path.getsize(zp) // 1048576))
    if len(have) < len(keys):
        print("Some clips are still missing. Run make_audio.bat again, then finish again.")

def main():
    if "--finish" in sys.argv:
        return finish()
    items = collect()
    print("Total clips:", len(items))
    part, nparts = 0, 1
    if "--part" in sys.argv:
        part, nparts = [int(x) for x in sys.argv[sys.argv.index("--part") + 1].split("/")]
        items = items[part::nparts]
        print("Worker %d of %d: %d clips" % (part + 1, nparts, len(items)))
    if "--list" in sys.argv:
        return
    os.makedirs(OUT, exist_ok=True)
    from kokoro_onnx import Kokoro
    model_path, voices_path = download(MODEL), download(VOICES)
    try:
        import onnxruntime as rt
        opts = rt.SessionOptions()
        opts.intra_op_num_threads = max(2, (os.cpu_count() or 8) // nparts)
        sess = rt.InferenceSession(model_path, sess_options=opts, providers=["CPUExecutionProvider"])
        k = Kokoro.from_session(sess, voices_path)
    except Exception as e:
        print("(using default settings)", e)
        k = Kokoro(model_path, voices_path)
    ff = encoder()
    if "--sample" in sys.argv:
        sd = os.path.join(HERE, "samples"); os.makedirs(sd, exist_ok=True)
        line = "Right, so I reckon we should grab a coffee, have a proper chat, and sort the whole thing out. Cheers, mate."
        for v in ["bf_emma", "bm_george", "bm_lewis", "bm_fable"]:
            smp, sr = k.create(line, voice=v, speed=0.95, lang="en-gb")
            write_ogg(ff, smp, sr, os.path.join(sd, v + ".ogg"))
            print("made", v, flush=True)
        print("DONE. Open the folder:", sd)
        return
    done, t0, made = [], time.time(), 0
    def save_index():
        pass
    for i, (text, voice, speed) in enumerate(items):
        key = ah(text)
        path = os.path.join(OUT, key + ".ogg")
        if os.path.exists(path) and os.path.getsize(path) > 200:
            done.append(key)
            continue
        try:
            samples, sr = k.create(text, voice=voice, speed=speed, lang="en-gb")
            write_ogg(ff, samples, sr, path)
            done.append(key)
            made += 1
        except Exception as e:
            print("SKIPPED:", repr(text[:50]), e)
        if made and made % 100 == 0:
            rate = made / (time.time() - t0)
            left = (len(items) - i) / max(rate, 1e-9)
            print("%d / %d clips   about %d min left" % (i + 1, len(items), left / 60), flush=True)
            save_index()
    save_index()
    print("DONE. Clips:", len(done), "of", len(items))

if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc()
        print("\nSomething went wrong. Send a screenshot of this window to Claude.")
        if sys.stdin and sys.stdin.isatty():
            input("Press Enter to close...")
