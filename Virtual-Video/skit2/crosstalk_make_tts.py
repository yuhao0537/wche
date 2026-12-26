# -*- coding: utf-8 -*-
"""相声短片配音：读 crosstalk_script.json → edge-tts 逐句合成（支持逐句 rate 覆盖）→ lines_tts.json"""
import asyncio
import json
import os
import re
import subprocess

import edge_tts

HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(HERE, "audio")
os.makedirs(AUDIO, exist_ok=True)


def probe_dur(path):
    try:
        out = subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
            stderr=subprocess.DEVNULL, timeout=30)
        return float(out.decode().strip())
    except Exception:
        out = subprocess.run(["ffmpeg", "-i", path], capture_output=True, text=True)
        m = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", out.stderr)
        return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


async def synth(script):
    sem = asyncio.Semaphore(3)

    async def one(ln):
        ch = script["characters"][ln["who"]]
        mp3 = os.path.join(AUDIO, ln["id"] + ".mp3")
        async with sem:
            last = None
            for attempt in range(4):
                try:
                    comm = edge_tts.Communicate(ln["text"], ch["voice"],
                                                rate=ln.get("rate", ch.get("rate", "+0%")),
                                                pitch=ln.get("pitch", ch.get("pitch", "+0Hz")),
                                                receive_timeout=90, max_retries=2)
                    await comm.save(mp3)
                    if os.path.exists(mp3) and os.path.getsize(mp3) > 2000:
                        return mp3
                except Exception as e:
                    last = e
                    await asyncio.sleep(1.5 * (attempt + 1))
            raise last if last else RuntimeError("tts failed " + ln["id"])
    await asyncio.gather(*[one(ln) for ln in script["lines"]])


def main():
    script = json.load(open(os.path.join(HERE, "crosstalk_script.json"), encoding="utf-8"))
    asyncio.run(synth(script))
    out = []
    for ln in script["lines"]:
        mp3 = os.path.join(AUDIO, ln["id"] + ".mp3")
        d = probe_dur(mp3)
        out.append({"id": ln["id"], "who": ln["who"], "text": ln["text"], "mp3": mp3, "duration": round(d, 3)})
        print(f"TTS {ln['id']} {ln['who']} dur={d:.2f}s  {ln['text'][:16]}")
    json.dump(out, open(os.path.join(AUDIO, "lines_tts.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("TOTAL_SPEECH", round(sum(x["duration"] for x in out), 2))


if __name__ == "__main__":
    main()
