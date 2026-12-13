#!/usr/bin/env python3
"""
Sike TTS batch generator for Gemini TTS.

STATUS: UNTESTED against the live API. It was syntax-checked only (13 Dec 2026).
Run the 3-chunk test first and listen before trusting it.

Setup:
    pip install google-genai
    set GEMINI_API_KEY=your_key        (Windows PowerShell: $env:GEMINI_API_KEY="your_key")

Script file format (plain text, UTF-8). Each chunk starts with a header line:
    === 01_puzzle ===
    Text of the first chunk...
    === 02_system_a ===
    Text of the next chunk...

Usage:
    python sike_tts.py script_tts.txt                 generate all missing chunks
    python sike_tts.py script_tts.txt --only 03_strain_a 05_hardcase
    python sike_tts.py script_tts.txt --force         regenerate everything
    python sike_tts.py script_tts.txt --dry-run       show chunks and word counts only
"""
import argparse
import base64
import csv
import hashlib
import json
import os
import re
import sys
import time
import wave
from pathlib import Path

# ----------------------------------------------------------------------------
# CONFIG: change settings here only. Keep them identical across videos.
# ----------------------------------------------------------------------------
CONFIG = {
    # Model ID seen in Google's Firebase and Google Cloud docs via search on
    # 13 Dec 2026. Confirm in the official docs before first use.
    "model": "gemini-3.8-flash-tts",
    "voice": "Charon",  # pick with the voice test, then never change it
    "style": (
        "Read as a calm, precise narrator of a factual video about infrastructure. "
        "Curious, not dramatic. Steady pace, about 150 words per minute. "
        "Neutral international English. Clear on numbers and place names. "
        "Short natural pauses at full stops. No vocal fry, no excitement, no whisper."
    ),
    # How the style reaches the model:
    #   "prefix" = style text is placed before the script text (documented for the
    #              2.5 generation models).
    #   "none"   = send the script text only.
    # WARNING (NOT VERIFIED): reports say the 3.8 models read the text field aloud
    # exactly, and take style from a separate 'speech_metadata' field. If you hear
    # the style sentence spoken in your audio, set this to "none" and add the style
    # the way the current official sample shows. I could not open that sample.
    "style_mode": "prefix",
    "sample_rate": 24000,   # Hz, used only if the API returns raw PCM
    "channels": 1,
    "sample_width": 2,      # bytes (16-bit)
    "seconds_between_requests": 22,   # about 3 requests a minute on the free tier
    "max_retries": 4,
    "max_words_per_chunk": 320,
    "out_dir": "audio",
    "pronunciations": "pronunciations.csv",  # columns: written,spoken
}
# ----------------------------------------------------------------------------

HEADER = re.compile(r"^===\s*([A-Za-z0-9_\-]+)\s*===\s*$")


def read_chunks(path):
    chunks, name, lines = [], None, []
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        m = HEADER.match(raw.strip())
        if m:
            if name is not None:
                chunks.append((name, "\n".join(lines).strip()))
            name, lines = m.group(1), []
        elif name is not None:
            lines.append(raw)
    if name is not None:
        chunks.append((name, "\n".join(lines).strip()))
    if not chunks:
        sys.exit("No chunks found. Each chunk needs a header like: === 01_puzzle ===")
    names = [n for n, _ in chunks]
    dupes = {n for n in names if names.count(n) > 1}
    if dupes:
        sys.exit("Duplicate chunk names: " + ", ".join(sorted(dupes)))
    return [(n, t) for n, t in chunks if t]


def load_pronunciations(path):
    pairs = []
    p = Path(path)
    if not p.exists():
        return pairs
    with p.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            w, s = (row.get("written") or "").strip(), (row.get("spoken") or "").strip()
            if w and s:
                pairs.append((w, s))
    pairs.sort(key=lambda x: -len(x[0]))  # longest first
    return pairs


def apply_pronunciations(text, pairs):
    for written, spoken in pairs:
        text = re.sub(r"(?<!\w)" + re.escape(written) + r"(?!\w)", spoken, text)
    return text


def build_prompt(text):
    if CONFIG["style_mode"] == "prefix":
        return CONFIG["style"] + "\n\n" + text
    return text


def extract_audio(response):
    for cand in getattr(response, "candidates", None) or []:
        content = getattr(cand, "content", None)
        for part in getattr(content, "parts", None) or []:
            inline = getattr(part, "inline_data", None)
            data = getattr(inline, "data", None)
            if data:
                if isinstance(data, str):
                    data = base64.b64decode(data)
                return data
    return None


def save_wav(data, path):
    """Write audio. Handles a ready-made WAV (RIFF) or raw PCM."""
    if data[:4] == b"RIFF":
        Path(path).write_bytes(data)
    else:
        with wave.open(str(path), "wb") as w:
            w.setnchannels(CONFIG["channels"])
            w.setsampwidth(CONFIG["sample_width"])
            w.setframerate(CONFIG["sample_rate"])
            w.writeframes(data)
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / float(w.getframerate())


def generate(client, types, text):
    cfg = types.GenerateContentConfig(
        response_modalities=["AUDIO"],
        speech_config=types.SpeechConfig(
            voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=CONFIG["voice"])
            )
        ),
    )
    return client.models.generate_content(model=CONFIG["model"], contents=build_prompt(text), config=cfg)


def main():
    ap = argparse.ArgumentParser(description="Generate Gemini TTS audio from a chunked script.")
    ap.add_argument("script")
    ap.add_argument("--only", nargs="*", default=None, help="chunk names to (re)generate")
    ap.add_argument("--force", action="store_true", help="regenerate even if the file exists")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    chunks = read_chunks(args.script)
    pairs = load_pronunciations(CONFIG["pronunciations"])
    out = Path(CONFIG["out_dir"])
    out.mkdir(parents=True, exist_ok=True)
    manifest_path = out / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}

    if args.only:
        unknown = set(args.only) - {n for n, _ in chunks}
        if unknown:
            sys.exit("Unknown chunk names: " + ", ".join(sorted(unknown)))

    todo = []
    for name, text in chunks:
        spoken = apply_pronunciations(text, pairs)
        words = len(spoken.split())
        digest = hashlib.sha256((spoken + json.dumps(CONFIG, sort_keys=True)).encode("utf-8")).hexdigest()[:16]
        target = out / (name + ".wav")
        if words > CONFIG["max_words_per_chunk"]:
            print("WARNING %s has %d words (limit %d). Split it." % (name, words, CONFIG["max_words_per_chunk"]))
        if args.only is not None:
            needed = name in args.only
        else:
            needed = args.force or not target.exists() or manifest.get(name, {}).get("hash") != digest
        print("%-22s %4d words  %s" % (name, words, "GENERATE" if needed else "skip (unchanged)"))
        if needed:
            todo.append((name, spoken, words, digest, target))

    print("\n%d of %d chunks to generate. Model %s, voice %s." % (len(todo), len(chunks), CONFIG["model"], CONFIG["voice"]))
    if args.dry_run or not todo:
        return

    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        sys.exit("Set the GEMINI_API_KEY environment variable first.")
    try:
        from google import genai
        from google.genai import types
    except ImportError:
        sys.exit("Missing library. Run: pip install google-genai")
    client = genai.Client(api_key=key)

    failed = []
    for i, (name, spoken, words, digest, target) in enumerate(todo):
        ok = False
        for attempt in range(1, CONFIG["max_retries"] + 1):
            try:
                data = extract_audio(generate(client, types, spoken))
                if not data:
                    raise RuntimeError("response contained no audio")
                tmp = target.with_suffix(".tmp.wav")
                seconds = save_wav(data, tmp)
                if seconds < 1.0:
                    raise RuntimeError("audio shorter than 1 second")
                tmp.replace(target)
                wpm = words / (seconds / 60.0)
                manifest[name] = {"hash": digest, "seconds": round(seconds, 2), "words": words,
                                  "wpm": round(wpm, 1), "model": CONFIG["model"], "voice": CONFIG["voice"],
                                  "made": time.strftime("%Y-%m-%d %H:%M:%S")}
                manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
                flag = "  <-- check pace" if not 125 <= wpm <= 175 else ""
                print("OK   %-22s %6.1f s  %5.1f wpm%s" % (name, seconds, wpm, flag))
                ok = True
                break
            except Exception as e:  # network, quota and API errors all land here
                msg = str(e)
                low = msg.lower()
                print("FAIL %-22s attempt %d: %s" % (name, attempt, msg[:200]))
                if "per day" in low or "perday" in low or "daily" in low:
                    print("\nDaily quota appears to be used up. Stop here. Run the same command "
                          "again after the quota resets; finished chunks are skipped.")
                    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
                    sys.exit(2)
                if "429" in msg or "resource_exhausted" in low or "quota" in low:
                    wait = 65 * attempt
                elif any(code in msg for code in ("500", "502", "503", "504")) or "timeout" in low:
                    wait = 20 * attempt
                elif "400" in msg or "404" in msg or "permission" in low or "api key" in low:
                    print("This error will not fix itself (bad model name, key or request). Stopping.")
                    sys.exit(1)
                else:
                    wait = 15 * attempt
                if attempt < CONFIG["max_retries"]:
                    print("     waiting %d s before retry" % wait)
                    time.sleep(wait)
        if not ok:
            failed.append(name)
        if i < len(todo) - 1:
            time.sleep(CONFIG["seconds_between_requests"])

    total = sum(v["seconds"] for v in manifest.values())
    print("\nDone. Audio on disk: %.1f minutes across %d chunks." % (total / 60.0, len(manifest)))
    if failed:
        print("FAILED: " + " ".join(failed))
        print("Retry with: python sike_tts.py %s --only %s" % (args.script, " ".join(failed)))
        sys.exit(1)


if __name__ == "__main__":
    main()
