#!/usr/bin/env python3
"""TikTok-editor pipeline.

  python3 tt.py prepare    <ruw.mp4> <projectmap> [--mirror] [--lang nl]
      -> norm + takes/stiltes eruit -> cut.mp4, words.json, transcript.txt, takes.json
  (Claude schrijft <projectmap>/storyboard.json, zie README.md)
  python3 tt.py combine    <project> <take1> <take2> ...  -> meerdere takes tot één video
  python3 tt.py fixwords   <project> "juiste tekst"      -> spraakherkenningsfouten verbeteren
  python3 tt.py drop       <project> <van> <tot>  -> stuk (bv. een los woord) uit cut.mp4 knippen
  python3 tt.py tempo      <project> 1.1  -> hele video 10% sneller, toonhoogte van je stem blijft gelijk
  python3 tt.py retime     <project>         -> woordtijden opnieuw strak op de stem leggen (gebeurt al in prepare)
  python3 tt.py assets     <projectmap>      -> 3D-iconen + rechtenvrije foto's uit storyboard.json ophalen
  python3 tt.py person     <projectmap>      -> person.webm (optioneel: cutout voor tekst-achter-persoon)
  python3 tt.py storyboard <projectmap>      -> storyboard.html (preview per beat, ter goedkeuring)
  python3 tt.py keuzemenu  <projectmap>      -> keuzemenu.html uit voorstel.json (Wes klikt effecten aan)
  python3 tt.py render     <projectmap> [--draft]  -> final.mp4
"""
import argparse
import base64
import difflib
import glob
import html
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.join(HERE, "studio")
W, H, FPS = 1080, 1920, 30


def run(cmd, **kw):
    print("+", " ".join(str(c) for c in cmd[:5]), "...", flush=True)
    return subprocess.run(cmd, check=True, **kw)


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         check=True, capture_output=True, text=True).stdout
    return float(out.strip())


# ----------------------------------------------------------------- transcribe
def load_audio(video):
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def transcribe(audio, lang, model="medium", vad=True):
    from faster_whisper import WhisperModel
    m = WhisperModel(model, device="cpu", compute_type="int8")
    segs, _ = m.transcribe(audio, language=lang, word_timestamps=True, beam_size=5, vad_filter=vad,
                           condition_on_previous_text=False)
    out = []
    for s in segs:
        words = [{"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)} for w in (s.words or [])]
        if words:
            out.append({"text": s.text.strip(), "s": words[0]["s"], "e": words[-1]["e"], "words": words})
    return out


# Stem opschonen (vóór knippen en transcriberen): gerommel eruit, ruis eruit (volgt de ruisvloer),
# scherpe s-klanken zachter, iets meer helderheid, en een milde compressor voor een gelijkmatige stem.
# Het eindvolume (-14 LUFS) zet render.mjs na het mixen met de geluidseffecten.
# Afgesteld op Wes' opnames: ruis ~8 dB lager zonder dat de stem "onder water" klinkt (anlmdn s=0.01).
# Wes 2026-11-12: "gewoon een klein beetje zwaarder, maar blijf bij mijn eigen stemgeluid" -> zelfde keten als voorheen
# (versnellen met atempo laten zoals het is; rubberband/warme varianten klonken niet als hem) + +4.5 dB rond 150 Hz, +2 dB low-shelf 110 Hz, 3200 Hz-boost 2→1.5 (2026-11-12: "nog iets dieper, nog iets zwaarder").
VOICE_AF = ("highpass=f=80,anlmdn=s=0.01,"
            "deesser=i=0.4:m=0.5:f=0.5:s=o,bass=f=110:g=2:w=0.6,equalizer=f=150:t=q:w=1.0:g=4.5,equalizer=f=3200:t=q:w=1.2:g=1.5,"
            "acompressor=threshold=-20dB:ratio=2:attack=8:release=150")


def refine_words(words, audio, hop=0.01):
    """Woordtijden van Whisper zitten er soms ~0,1 s naast. Leg ze strak op de stem:
    (1) begin/eind dat in stilte valt schuift naar waar het geluid echt begint/stopt;
    (2) een grens tussen twee aansluitende woorden schuift naar het zachtste punt ertussen (±60 ms)."""
    import numpy as np
    if not words:
        return words
    mask, hop = speech_mask(audio, hop=hop)
    n = int(16000 * hop)
    fr = audio[: len(audio) // n * n].reshape(-1, n)
    db = 20 * np.log10(np.sqrt((fr ** 2).mean(axis=1)) + 1e-9)
    db = np.convolve(db, np.ones(3) / 3, "same")
    N = len(mask)
    out = [dict(w) for w in words]
    for i, w in enumerate(out):
        a, b = int(w["s"] / hop), min(N, int(w["e"] / hop) + 1)
        if b <= a:
            continue
        idx = np.nonzero(mask[a:b])[0]
        if not len(idx):
            continue
        ns, ne = a + idx[0], a + idx[-1] + 1
        lo = int(out[i - 1]["e"] / hop) if i else 0
        k = ns  # klinkt het woord al iets eerder? max 60 ms terug, niet in het vorige woord
        while k - 1 > lo and mask[k - 1] and ns - k < 6:
            k -= 1
        if (ne - k) * hop >= 0.06:
            w["s"], w["e"] = round(k * hop, 3), round(ne * hop, 3)
    for i in range(len(out) - 1):  # aansluitende woorden: grens op het zachtste punt
        x, y = out[i], out[i + 1]
        if y["s"] - x["e"] > 0.05:
            continue
        t = (x["e"] + y["s"]) / 2
        a, b = max(int(x["s"] / hop) + 3, int((t - 0.06) / hop)), min(int(y["e"] / hop) - 3, int((t + 0.06) / hop) + 1)
        if b - a < 2 or b > N:
            continue
        cut = round((a + int(np.argmin(db[a:b]))) * hop, 3)
        if cut - x["s"] >= 0.05 and y["e"] - cut >= 0.05:
            x["e"], y["s"] = cut, cut
    return out


def cmd_drop(a):
    """Een stuk (bv. één verspreken of een los woord) uit cut.mp4 knippen; woorden, knippen en gezicht schuiven mee."""
    cut = os.path.join(a.project, "cut.mp4")
    total = duration(cut)
    t0, t1 = round(a.start * FPS) / FPS, round(a.end * FPS) / FPS
    ranges = [r for r in ([0.0, t0], [t1, total]) if r[1] - r[0] > 0.04]
    tmp = os.path.join(a.project, "cut_drop.mp4")
    script = os.path.join(a.project, "drop_filter.txt")
    open(script, "w").write(cut_filter(ranges, total))
    run(["ffmpeg", "-y", "-v", "error", "-i", cut, "-filter_complex_script", script, "-map", "[v]", "-map", "[a]",
         "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-r", str(FPS), "-c:a", "aac", "-b:a", "256k", tmp])
    os.replace(tmp, cut)
    d = t1 - t0
    wp = os.path.join(a.project, "words.json")
    words = json.load(open(wp))
    keep = [w for w in words if not (w["s"] >= t0 - 0.03 and w["e"] <= t1 + 0.03)]
    gone = [w["w"] for w in words if w not in keep]
    sh = lambda t: round(t if t <= t0 else max(t0, t - d), 3)
    json.dump([{"w": w["w"], "s": sh(w["s"]), "e": sh(w["e"])} for w in keep], open(wp, "w"), ensure_ascii=False, indent=0)
    cf = os.path.join(a.project, "cuts.json")
    cuts = json.load(open(cf))["cuts"] if os.path.exists(cf) else []
    cuts = sorted({round(c if c <= t0 else c - d, 3) for c in cuts if not (t0 < c < t1)} | {round(t0, 3)})
    json.dump({"cuts": cuts}, open(cf, "w"))
    tk = os.path.join(a.project, "takes.json")
    if os.path.exists(tk):
        T = json.load(open(tk)); T.setdefault("drops", []).append([t0, t1, gone]); json.dump(T, open(tk, "w"), ensure_ascii=False, indent=1)
    print(f"{t0:.2f}-{t1:.2f}s eruit ({d:.2f}s): {' '.join(gone) or '(geen heel woord)'}; nieuwe lengte {total - d:.2f}s")
    cmd_layout(argparse.Namespace(project=a.project))


def cmd_tempo(a):
    """Hele video sneller (of trager) zonder dat de klank van je stem verandert: atempo rekt de tijd op,
    de toonhoogte blijft gelijk. Woordtijden, knippen en gezicht schuiven mee. Origineel blijft als cut_tempo1.mp4."""
    cut = os.path.join(a.project, "cut.mp4")
    keep = os.path.join(a.project, "cut_tempo1.mp4")
    if not os.path.exists(keep):
        shutil.copy(cut, keep)
    f = a.factor
    run(["ffmpeg", "-y", "-v", "error", "-i", keep, "-filter_complex", f"[0:v]setpts=PTS/{f},fps={FPS}[v];[0:a]atempo={f}[a]",
         "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-c:a", "aac", "-b:a", "256k", cut])
    for name in ("words.json",):
        wp = os.path.join(a.project, name)
        src = os.path.join(a.project, "words_tempo1.json")
        if not os.path.exists(src):
            shutil.copy(wp, src)
        w = json.load(open(src))
        json.dump([{"w": x["w"], "s": round(x["s"] / f, 3), "e": round(x["e"] / f, 3)} for x in w], open(wp, "w"), ensure_ascii=False, indent=0)
    cf = os.path.join(a.project, "cuts.json")
    if os.path.exists(cf):
        src = os.path.join(a.project, "cuts_tempo1.json")
        if not os.path.exists(src):
            shutil.copy(cf, src)
        json.dump({"cuts": [round(c / f, 3) for c in json.load(open(src))["cuts"]]}, open(cf, "w"))
    print(f"Tempo {f}x: {duration(keep):.1f}s -> {duration(cut):.1f}s (toonhoogte gelijk)")
    cmd_layout(argparse.Namespace(project=a.project))


def cmd_retime(a):
    path = os.path.join(a.project, "words.json")
    words = json.load(open(path))
    audio = load_audio(os.path.join(a.project, "cut.mp4"))
    if has_music(audio):
        print("Muziek gedetecteerd: woordtijden niet aangepast (geluidsniveau onbetrouwbaar)")
        return
    new = refine_words(words, audio)
    moved = [abs(x["s"] - y["s"]) + abs(x["e"] - y["e"]) for x, y in zip(words, new)]
    json.dump(new, open(path, "w"), ensure_ascii=False, indent=0)
    print(f"{sum(m > 0.02 for m in moved)} van {len(new)} woorden bijgesteld (gem. {1000 * sum(moved) / max(1, len(moved)):.0f} ms)")


def norm_text(t):
    return re.sub(r"[^a-z0-9à-ÿ ]", "", t.lower()).split()


def drop_bad_takes(segments, window=30.0):
    """Een zin die later (binnen `window` s) opnieuw wordt ingezet is een mislukte take: houd de laatste."""
    drop = set()
    for i, a in enumerate(segments):
        ta = norm_text(a["text"])
        if len(ta) < 2:
            continue
        # 1% #14: de openingsvraag komt bewust terug op het eind (antwoord) → nooit als mislukte take zien
        if i == 0 and a["text"].strip().endswith("?"):
            continue
        for b in segments[i + 1:]:
            if b["s"] - a["e"] > window:
                break
            tb = norm_text(b["text"])
            head = min(4, len(ta), len(tb))
            same_start = head >= 2 and ta[:head] == tb[:head]
            similar = difflib.SequenceMatcher(None, " ".join(ta), " ".join(tb[: len(ta) + 3])).ratio() > 0.72
            if same_start or similar:
                drop.add(i)
                break
    return [s for i, s in enumerate(segments) if i not in drop], [segments[i] for i in sorted(drop)]


def speech_mask(audio, sr=16000, hop=0.01):
    """Per 10 ms: is hier spraak? Op basis van het geluidsniveau t.o.v. de ruisvloer."""
    import numpy as np
    n = int(sr * hop)
    frames = audio[: len(audio) // n * n].reshape(-1, n)
    db = 20 * np.log10(np.sqrt((frames ** 2).mean(axis=1)) + 1e-9)
    floor = np.percentile(db, 10)
    peak = np.percentile(db, 95)
    thr = max(floor + 10, peak - 32)  # duidelijk boven de ruis = spraak
    soft = floor + 7  # zachte klanken (s, f, uitademing van een woord)
    m = db > thr
    # hysterese: spraak loopt door zolang het nog boven 'soft' zit (max 0.08 s), zo blijven woordeinden heel
    ext = int(0.08 / hop)
    out = m.copy()
    for direction in (1, -1):
        run = 0
        idx = range(len(m)) if direction == 1 else range(len(m) - 1, -1, -1)
        for i in idx:
            if m[i]:
                run = ext
            elif run > 0 and db[i] > soft:
                out[i] = True
                run -= 1
            else:
                run = 0
    return out, hop


def has_music(audio):
    """Muziek onder de video: het geluid zakt (bijna) nooit weg naar de ruisvloer."""
    import numpy as np
    n = 160
    f = audio[: len(audio) // n * n].reshape(-1, n)
    db = 20 * np.log10(np.sqrt((f ** 2).mean(axis=1)) + 1e-9)
    loud = np.percentile(db, 95)
    return float(np.percentile(db, 10)) > loud - 14  # stiltes liggen bij spraak normaal >20 dB lager


# Vulwoorden en verspreken (Wes 2026-11-10, systeemanalyse B1): automatisch eruit, met verslag in de tekstcheck.
FILLERS = re.compile(r"^(e+h+m*|u+h+m*|e+u+h+|hm+|mm+|ps+t+|pf+|tja|eh+m+)[.,!?]*$", re.I)


def _subtract(ranges, cut):
    out = []
    for a0, b0 in ranges:
        if cut[1] <= a0 or cut[0] >= b0:
            out.append([a0, b0]); continue
        if cut[0] > a0 + 0.04:
            out.append([a0, round(cut[0], 4)])
        if cut[1] < b0 - 0.04:
            out.append([round(cut[1], 4), b0])
    return out


def remove_fillers(words, ranges, audio, sr=16000):
    """Haalt herkende vulwoorden (eh, uhm, psst …), dubbel uitgesproken woorden ('de de') en stemgeluid zonder woord
    (een niet-uitgeschreven 'eh' tussen twee woorden) uit de knip-ranges."""
    import numpy as np
    removed, keep = [], []
    rms = lambda t0, t1: float(np.sqrt(np.mean(audio[int(t0 * sr):max(int(t0 * sr) + 1, int(t1 * sr))] ** 2)))
    speech = np.median([rms(w["s"], w["e"]) for w in words]) if words else 0
    for i, w in enumerate(words):
        base = re.sub(r"[^\wéëèï']", "", w["w"].lower())
        nxt = words[i + 1] if i + 1 < len(words) else None
        if FILLERS.match(w["w"].strip()):
            removed.append((w["s"], w["e"], w["w"])); continue
        if nxt and base and base == re.sub(r"[^\wéëèï']", "", nxt["w"].lower()) and len(base) > 1 and nxt["s"] - w["e"] < 0.6:
            removed.append((w["s"], nxt["s"] - 0.02, w["w"] + " (dubbel)")); continue
        keep.append(w)
    # 1% #17 (2027-01-01, buitenopname): wind/regen maakt de pauzes luid → alleen gemompel als het duidelijk boven de ruis zit
    fr = [rms(t / 20, t / 20 + 0.05) for t in range(int(len(audio) / sr * 20))]
    floor = float(np.percentile(fr, 15)) if fr else 0
    windy = speech and floor > 0.12 * speech
    for a_, b_ in zip(keep, keep[1:]):
        g0, g1 = a_["e"] + 0.04, b_["s"] - 0.04
        if windy:  # buiten: een niet-verstaan stuk is vaak een echt woord ("Allemaal") → niet knippen
            continue
        if g1 - g0 > 0.18 and speech and rms(g0, g1) > 0.35 * speech and rms(g0, g1) > 3 * floor:
            removed.append((g0, g1, "(gemompel)"))
    for s0, e0, _ in removed:
        ranges = _subtract(ranges, [s0 - 0.02, e0 + 0.02])
    ranges = [[round(round(x * FPS) / FPS, 4), round(round(y * FPS) / FPS, 4)] for x, y in ranges if y - x > 0.05]
    return keep, ranges, removed


def keep_ranges(words, audio, total, lead=0.03, tail=0.05, max_gap=0.08, word_pad=0.25):
    """Houd alleen stukken waar echt gesproken wordt, en alleen rond herkende woorden
    (dus geen gemompel, kuchjes of mislukte takes). Pauzes > max_gap gaan eruit."""
    import numpy as np
    mask, hop = speech_mask(audio)
    near = np.zeros_like(mask)
    for w in words:  # alleen geluid in de buurt van een woord telt
        near[max(0, int((w["s"] - word_pad) / hop)): int((w["e"] + word_pad) / hop) + 1] = True
    m = mask & near
    # Woordtijden van Whisper zijn ruim; vertrouw op het geluid. Alleen een woord dat
    # helemaal geen hoorbaar geluid heeft (heel zacht) houden we toch (middenstuk).
    for w in words:
        a_, b_ = int(w["s"] / hop), int(w["e"] / hop) + 1
        if not m[a_:b_].any():
            d = b_ - a_
            m[a_ + d // 5: b_ - d // 5] = True
    ranges, i, N = [], 0, len(m)
    while i < N:
        if m[i]:
            j = i
            while j < N and m[j]:
                j += 1
            ranges.append([i * hop, j * hop])
            i = j
        else:
            i += 1
    ranges = [[r[0], r[1]] for r in ranges if r[1] - r[0] >= 0.06]
    out = []
    for a, b in ranges:
        a, b = max(0.0, a - lead), min(total, b + tail)
        if out and a - out[-1][1] < max_gap:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    # op frames afronden, zodat beeld en geluid synchroon blijven
    snap = lambda t: round(round(t * FPS) / FPS, 4)
    out = [[snap(a), snap(b)] for a, b in out]
    return [r for r in out if r[1] > r[0]]


def cut_filter(ranges, total, xf=0.024):
    """ffmpeg-filter: stukken achter elkaar. Het geluid loopt bij elke knip 24 ms in elkaar over (crossfade)
    i.p.v. uit- en weer infaden: geen klik en geen gaatje. Beeld knipt hard en blijft synchroon."""
    h = xf / 2
    n = len(ranges)
    parts = []
    for i, (s, e) in enumerate(ranges):
        # beeld op exacte framenummers knippen (anders valt er per knip soms 1 frame weg en loopt het geluid uit sync)
        sf, ef = round(s * FPS), round(e * FPS)
        s, e = sf / FPS, ef / FPS
        parts.append(f"[0:v]trim=start_frame={sf}:end_frame={ef},setpts=PTS-STARTPTS[v{i}];")
        a0 = max(0.0, s - h) if i > 0 else s
        a1 = min(total, e + h) if i < n - 1 else e
        f = min(0.01, (e - s) / 4)
        edge = (f"afade=t=in:d={f}," if i == 0 else "") + (f"afade=t=out:st={a1 - a0 - f:.4f}:d={f}," if i == n - 1 else "")
        parts.append(f"[0:a]atrim={a0:.6f}:{a1:.6f},asetpts=PTS-STARTPTS,{edge}anull[a{i}];")
    parts.append("".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[v];")
    prev = "a0"
    for i in range(1, n):
        nxt = "a" if i == n - 1 else f"x{i}"
        parts.append(f"[{prev}][a{i}]acrossfade=d={xf}:c1=qsin:c2=qsin[{nxt}];")
        prev = nxt
    if n == 1:
        parts.append("[a0]anull[a];")
    parts[-1] = parts[-1].rstrip(";")
    return "\n".join(parts)


def remap_time(t, ranges):
    """Tijd in het origineel -> tijd in cut.mp4 (in een geknipt stuk: naar de dichtstbijzijnde rand)."""
    off = 0.0
    for a, b in ranges:
        if t < a:
            return off
        if t <= b:
            return off + t - a
        off += b - a
    return off


def remap(words, ranges):
    out = []
    for w in words:
        s, e = remap_time(w["s"], ranges), remap_time(w["e"], ranges)
        if e - s >= 0.02:
            out.append({"w": w["w"], "s": round(s, 3), "e": round(e, 3)})
    return out


def cmd_prepare(a):
    os.makedirs(a.project, exist_ok=True)
    norm = os.path.join(a.project, "norm.mp4")
    vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},setsar=1"
    if a.mirror:
        vf = "hflip," + vf
    af = [] if a.no_voice else ["-af", VOICE_AF]
    if not a.no_stab:
        # lichte stabilisatie (Wes 2026-11-10, C1): kleine trillingen uit de hand weg, ±3% uitsnede
        trf = os.path.join(a.project, "stab.trf")
        run(["ffmpeg", "-y", "-v", "error", "-i", a.input, "-vf", f"vidstabdetect=shakiness=4:accuracy=9:result={trf}", "-f", "null", "-"])
        vf = f"vidstabtransform=input={trf}:smoothing=18:zoom=3:optzoom=0:interpol=bicubic," + vf
    run(["ffmpeg", "-y", "-v", "error", "-i", a.input, "-vf", vf, "-c:v", "libx264", "-crf", "14", "-preset", "fast",
         *af, "-c:a", "aac", "-b:a", "256k", "-ar", "48000", norm])
    total = duration(norm)
    print("Transcriberen...")
    audio = load_audio(norm)
    # knippen op het onbewerkte geluid (de afstelling van het knippen is daarop gemaakt); transcriberen op de schone stem
    cut_audio = load_audio(a.input) if not a.no_voice else audio
    music = has_music(cut_audio)
    if music:
        print("Muziek gedetecteerd: knippen op woorden i.p.v. geluidsniveau, spraakherkenning zonder VAD")
    segs = transcribe(audio, a.lang, model=a.model, vad=not music)
    kept, dropped = drop_bad_takes(segs)
    words = [w for s in kept for w in s["words"]]
    if a.keep_pauses or not words:
        ranges = [[0.0, round(total, 3)]]  # alles houden (bv. poses bij een body check)
    elif music:
        # op woordtijden knippen; muziek maakt het geluidsniveau onbruikbaar
        ranges = []
        for w in words:
            s0, e0 = max(0.0, w["s"] - 0.08), min(total, w["e"] + 0.12)
            if ranges and s0 - ranges[-1][1] < max(a.gap, 0.25):
                ranges[-1][1] = max(ranges[-1][1], e0)
            else:
                ranges.append([s0, e0])
        ranges = [[round(round(x * FPS) / FPS, 4), round(round(y * FPS) / FPS, 4)] for x, y in ranges]
    else:
        ranges = keep_ranges(words, cut_audio, total, max_gap=a.gap)
    if words and not a.keep_fillers and not a.keep_pauses:
        words, ranges, fill = remove_fillers(words, ranges, cut_audio)
        if fill:
            print("Vulwoorden/verspreken eruit: " + ", ".join(f"{t} @{s0:.1f}s" for s0, _, t in fill))
    if getattr(a, "hold", None):  # acties (flesje knijpen, beker omdraaien) heel houden, ook als er niet gepraat wordt
        for span in a.hold.split(","):
            h0, h1 = (float(x) for x in span.split("-"))
            ranges = sorted(ranges + [[round(round(h0 * FPS) / FPS, 4), round(round(min(h1, total) * FPS) / FPS, 4)]])
            merged = []
            for r in ranges:
                if merged and r[0] <= merged[-1][1] + 0.01:
                    merged[-1][1] = max(merged[-1][1], r[1])
                else:
                    merged.append(list(r))
            ranges = merged
        print("Acties heel gehouden: " + a.hold)
    cut_len = sum(b - a_ for a_, b in ranges)
    print(f"Origineel {total:.1f}s -> {cut_len:.1f}s; {len(dropped)} mislukte take(s) en {len(ranges)} stukken")

    script = os.path.join(a.project, "cut_filter.txt")
    open(script, "w").write(cut_filter(ranges, total))
    run(["ffmpeg", "-y", "-v", "error", "-i", norm, "-filter_complex_script", script, "-map", "[v]", "-map", "[a]",
         "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-r", str(FPS), "-c:a", "aac", "-b:a", "256k",
         os.path.join(a.project, "cut.mp4")])

    cw = remap(words, ranges)
    if not music:  # woordtijden strak op de stem (bij muziek is het geluidsniveau onbetrouwbaar)
        cw = refine_words(cw, load_audio(os.path.join(a.project, "cut.mp4")))
    json.dump(cw, open(os.path.join(a.project, "words.json"), "w"), ensure_ascii=False, indent=0)
    # knipmomenten op de nieuwe tijdlijn: render.mjs zoomt om en om iets in zodat een knip niet "springt"
    cuts, off = [], 0.0
    for s0, e0 in ranges[:-1]:
        off += e0 - s0
        cuts.append(round(off, 3))
    json.dump({"cuts": cuts}, open(os.path.join(a.project, "cuts.json"), "w"))
    json.dump({"source": os.path.abspath(a.input), "ranges": ranges,
               "dropped": [{"text": d["text"], "s": d["s"], "e": d["e"]} for d in dropped]},
              open(os.path.join(a.project, "takes.json"), "w"), ensure_ascii=False, indent=1)
    # transcript met tijden op de cut-tijdlijn, per zin
    lines, cur = [], []
    for w in cw:
        cur.append(w)
        if re.search(r"[.!?]$", w["w"]):
            lines.append(cur); cur = []
    if cur:
        lines.append(cur)
    txt = "\n".join(f"[{l[0]['s']:6.2f} - {l[-1]['e']:6.2f}] " + " ".join(x["w"] for x in l) for l in lines)
    open(os.path.join(a.project, "transcript.txt"), "w").write(txt + "\n")
    print(txt)
    try:
        cmd_layout(argparse.Namespace(project=a.project))  # gezicht volgen voor ondertitel-plaatsing
    except Exception as e:
        print("Gezicht volgen mislukt (ondertitels op vaste plek):", e)
    if dropped:
        print("\nEruit geknipt (mislukte takes):")
        for d in dropped:
            print(f"  - {d['text']}")
    os.remove(norm)
    verify_cut(a.project, words, a.lang)
    # sneller tempo als standaard (Wes 2026-11-06: "ons tempo moet sneller"); toonhoogte blijft gelijk
    for stale in ("cut_tempo1.mp4", "words_tempo1.json", "cuts_tempo1.json"):  # oude versie van een eerdere prepare
        if os.path.exists(os.path.join(a.project, stale)):
            os.remove(os.path.join(a.project, stale))
    if a.tempo and abs(a.tempo - 1) > 0.001:
        cmd_tempo(argparse.Namespace(project=a.project, factor=a.tempo))


def verify_cut(project, words, lang="nl"):
    """1% #17: de geknipte video opnieuw laten verstaan (Whisper medium) en melden welke woorden zijn verdwenen."""
    try:
        heard = [w["w"] for s in transcribe(load_audio(os.path.join(project, "cut.mp4")), lang, model="medium") for w in s["words"]]
    except Exception as e:
        print("Controle van de knip mislukt:", e); return
    A = [x for w in words for x in norm_text(w["w"])]; B = [x for w in heard for x in norm_text(w)]
    miss = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        if op == "delete" or (op == "replace" and (i2 - i1) > (j2 - j1)):
            miss.append(" ".join(A[i1:i2]))
    if miss:
        print("LET OP (1% #17): na het knippen mogelijk weg of aangetast: " + " | ".join(miss[:8])
              + " → luister na; zo nodig opnieuw met --keep-fillers")
    else:
        print("Knip gecontroleerd (Whisper medium): alle woorden nog hoorbaar")


# -------------------------------------------------------------------- speedup
def cmd_speedup(a):
    """Kookvideo's e.d.: korte pauzes eruit, lange stukken zonder praten (laten zien) versneld afspelen.
    Werkt op een project dat met --keep-pauses is voorbereid. Origineel blijft als full.mp4."""
    src = os.path.join(a.project, "full.mp4")
    if not os.path.exists(src):
        os.rename(os.path.join(a.project, "cut.mp4"), src)
        shutil.copy(os.path.join(a.project, "words.json"), os.path.join(a.project, "words_full.json"))
    words = json.load(open(os.path.join(a.project, "words_full.json")))
    total = duration(src)
    audio = load_audio(src)
    speech = keep_ranges(words, audio, total)
    snap = lambda t: round(round(t * FPS) / FPS, 4)
    segs, prev = [], 0.0  # [bron_start, bron_eind, snelheid]
    for s0, e0 in speech + [[total, total]]:
        gap = s0 - prev
        if gap > a.min_gap:
            segs.append([snap(prev), snap(s0), a.factor])
        if e0 > s0:
            segs.append([snap(s0), snap(e0), 1.0])
        prev = e0
    segs = [x for x in segs if x[1] - x[0] > 0.05]
    parts, labels = [], []
    for i, (s0, e0, f) in enumerate(segs):
        d = (e0 - s0) / f
        fade = min(0.012, d / 4)
        tempo, rest = [], f
        while rest > 2.0:
            tempo.append("atempo=2.0"); rest /= 2.0
        if rest > 1.001:
            tempo.append(f"atempo={rest:.4f}")
        vol = f",volume={a.volume}" if f > 1 else ""
        parts.append(f"[0:v]trim={s0}:{e0},setpts=(PTS-STARTPTS)/{f}[v{i}];")
        parts.append(f"[0:a]atrim={s0}:{e0},asetpts=PTS-STARTPTS{(',' + ','.join(tempo)) if tempo else ''}{vol},"
                     f"afade=t=in:d={fade:.3f},afade=t=out:st={max(0, d - fade):.3f}:d={fade:.3f}[a{i}];")
        labels.append(f"[v{i}][a{i}]")
    parts.append("".join(labels) + f"concat=n={len(segs)}:v=1:a=1[vc][a];[vc]fps={FPS}[v]")
    script = os.path.join(a.project, "speed_filter.txt")
    open(script, "w").write("\n".join(parts))
    run(["ffmpeg", "-y", "-v", "error", "-i", src, "-filter_complex_script", script, "-map", "[v]", "-map", "[a]",
         "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-c:a", "aac", "-b:a", "256k",
         os.path.join(a.project, "cut.mp4")])
    # woordtijden omrekenen naar de nieuwe tijdlijn
    def mt(t):
        off = 0.0
        for s0, e0, f in segs:
            if t < s0:
                return off
            if t <= e0:
                return off + (t - s0) / f
            off += (e0 - s0) / f
        return off
    nw = [{"w": w["w"], "s": round(mt(w["s"]), 3), "e": round(mt(w["e"]), 3)} for w in words]
    nw = [w for w in nw if w["e"] - w["s"] >= 0.02]
    json.dump(nw, open(os.path.join(a.project, "words.json"), "w"), ensure_ascii=False, indent=0)
    json.dump({"segments": segs, "factor": a.factor}, open(os.path.join(a.project, "speedup.json"), "w"), indent=1)
    cuts = [round(mt(segs[i + 1][0]), 3) for i in range(len(segs) - 1)
            if segs[i + 1][0] - segs[i][1] > 0.01 and segs[i][2] == 1 and segs[i + 1][2] == 1]
    json.dump({"cuts": cuts}, open(os.path.join(a.project, "cuts.json"), "w"))
    new_len = sum((e0 - s0) / f for s0, e0, f in segs)
    sped = [(round(mt(s0), 2), round(mt(e0), 2)) for s0, e0, f in segs if f > 1]
    print(f"Origineel {total:.1f}s -> {new_len:.1f}s; {len(sped)} stukken {a.factor}x versneld op (nieuwe tijden): {sped}")
    cmd_layout(argparse.Namespace(project=a.project))


# --------------------------------------------------------------------- layout
def cmd_layout(a):
    """Waar staat het gezicht? -> layout.json (4x per seconde), voor automatische plaatsing van ondertitels."""
    import cv2
    import numpy as np
    video = os.path.join(a.project, "cut.mp4")
    fps = 4
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", f"fps={fps},scale=540:960,format=gray",
                          "-f", "rawvideo", "-"], check=True, capture_output=True).stdout
    frames = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 960, 540)
    front = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    prof = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_profileface.xml")
    faces = []
    for g in frames:
        g = cv2.equalizeHist(g)
        boxes = list(front.detectMultiScale(g, 1.1, 5, minSize=(60, 60)))
        if not boxes:
            boxes = list(prof.detectMultiScale(g, 1.1, 4, minSize=(60, 60))) + \
                    [(540 - x - w, y, w, h) for x, y, w, h in prof.detectMultiScale(cv2.flip(g, 1), 1.1, 4, minSize=(60, 60))]
        # alleen geloofwaardige gezichten: middelpunt in de bovenste 60%, niet breder dan 60% van het beeld
        boxes = [b for b in boxes if (b[1] + b[3] / 2) < 960 * 0.6 and b[2] < 540 * 0.6]
        faces.append([int(v * 2) for v in max(boxes, key=lambda b: b[2] * b[3])] if boxes else None)
    # uitschieters weg: een "gezicht" waarvan de kin >260 px afwijkt van de mediaan is vrijwel zeker iets anders
    chins = [f[1] + f[3] for f in faces if f]
    if chins:
        med = float(np.median(chins))
        faces = [f if f and abs(f[1] + f[3] - med) < 260 else None for f in faces]
    # gaten opvullen met de dichtstbijzijnde detectie, daarna mediaan over 5 frames tegen springen
    idx = [i for i, f in enumerate(faces) if f]
    if idx:
        faces = [faces[min(idx, key=lambda j: abs(j - i))] for i in range(len(faces))]
        arr = np.array(faces, dtype=float)
        sm = np.array([np.median(arr[max(0, i - 2): i + 3], axis=0) for i in range(len(arr))])
        faces = [[int(v) for v in r] for r in sm]
    json.dump({"fps": fps, "faces": faces}, open(os.path.join(a.project, "layout.json"), "w"))
    found = len(idx)
    print(f"Gezicht gevonden in {found} van {len(frames)} frames"
          + (f"; kin gemiddeld op y={int(np.mean([f[1] + f[3] for f in faces]))}" if found else ""))
    # 1% #16 (2026-12-29, keto): weinig ruimte boven het hoofd (camera te hoog/te dichtbij) → melden
    if found:
        top = float(np.median([f[1] - 0.45 * f[3] for f in faces]))  # ruwe bovenkant hoofd/pet
        wide = float(np.median([f[2] for f in faces]))
        if top < 330 or wide > 520:
            print(f"LET OP (1% #16): weinig ruimte boven je hoofd (bovenkant hoofd ±y {int(top)}, gezicht {int(wide)} px breed)."
                  " Tekst/kaarten klein houden en hoog/opzij zetten. Tip voor de volgende opname: camera op ooghoogte, iets verder weg.")


# ---------------------------------------------------------------------- beats
def cmd_beats(a):
    """Beat van de muziek vinden -> beats.json (tijden in s) voor zooms/pops op de maat."""
    import numpy as np
    audio = load_audio(os.path.join(a.project, "cut.mp4"))
    sr, hop = 16000, 160
    f = audio[: len(audio) // hop * hop].reshape(-1, hop)
    env = np.sqrt((f ** 2).mean(axis=1))
    on = np.maximum(0, np.diff(env, prepend=env[0]))  # alleen stijgingen = aanslagen
    on = np.convolve(on, np.hanning(5), "same")
    on = (on - on.mean()) / (on.std() + 1e-9)
    ac = np.correlate(on, on, "full")[len(on) - 1:]
    lo, hi = int(0.33 * 100), int(1.0 * 100)  # 60–180 BPM
    period = lo + int(np.argmax(ac[lo:hi]))
    phase = int(np.argmax([on[p::period].sum() for p in range(period)]))
    beats = []
    for t in range(phase, len(on), period):  # rond elke verwachte beat de echte piek zoeken
        w0, w1 = max(0, t - 4), min(len(on), t + 5)
        beats.append(round((w0 + int(np.argmax(on[w0:w1]))) / 100, 3))
    bpm = round(6000 / period, 1)
    json.dump({"bpm": bpm, "beats": beats}, open(os.path.join(a.project, "beats.json"), "w"), indent=1)
    print(f"{bpm} BPM, {len(beats)} beats: {beats[:12]}...")


# -------------------------------------------------------------------- combine
def cmd_combine(a):
    """Meerdere voorbereide takes (projectmappen met cut.mp4 + words.json) achter elkaar tot één project."""
    os.makedirs(a.project, exist_ok=True)
    words, offset, lst, cuts = [], 0.0, os.path.join(a.project, "concat.txt"), []
    with open(lst, "w") as fh:
        for src in a.takes:
            if offset:
                cuts.append(round(offset, 3))
            cf = os.path.join(src, "cuts.json")
            if os.path.exists(cf):
                cuts += [round(c + offset, 3) for c in json.load(open(cf))["cuts"]]
            cut = os.path.abspath(os.path.join(src, "cut.mp4"))
            fh.write(f"file '{cut}'\n")
            for w in json.load(open(os.path.join(src, "words.json"))):
                words.append({"w": w["w"], "s": round(w["s"] + offset, 3), "e": round(w["e"] + offset, 3)})
            offset += duration(cut)
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst,
         "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-r", str(FPS), "-c:a", "aac", "-b:a", "256k",
         os.path.join(a.project, "cut.mp4")])
    json.dump(words, open(os.path.join(a.project, "words.json"), "w"), ensure_ascii=False, indent=0)
    json.dump({"cuts": cuts}, open(os.path.join(a.project, "cuts.json"), "w"))
    cmd_layout(argparse.Namespace(project=a.project))
    print(f"Klaar: {len(a.takes)} takes, {offset:.1f}s")


def cmd_fixwords(a):
    """Verbeter de tekst van words.json met een correcte zin (tijden blijven, verschillen worden verdeeld)."""
    path = os.path.join(a.project, "words.json")
    words = json.load(open(path))
    good = a.text.split()
    sm = difflib.SequenceMatcher(None, [norm_text(w["w"])[0] if norm_text(w["w"]) else "" for w in words],
                                 [norm_text(g)[0] if norm_text(g) else "" for g in good], autojunk=False)
    out = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            out += [{"w": good[j1 + k], "s": words[i1 + k]["s"], "e": words[i1 + k]["e"]} for k in range(i2 - i1)]
        elif j2 > j1:
            if i2 > i1:
                s0, e0 = words[i1]["s"], words[i2 - 1]["e"]
            else:  # ingevoegd woord: klein stukje rond de vorige/volgende
                s0 = out[-1]["e"] if out else (words[i1]["s"] if i1 < len(words) else 0)
                e0 = words[i1]["s"] if i1 < len(words) else s0 + 0.3
                if e0 <= s0:
                    e0 = s0 + 0.2
            step = (e0 - s0) / (j2 - j1)
            out += [{"w": good[j], "s": round(s0 + step * (j - j1), 3), "e": round(s0 + step * (j - j1 + 1), 3)} for j in range(j1, j2)]
    json.dump(out, open(path, "w"), ensure_ascii=False, indent=0)
    print(" ".join(f"{w['w']}@{w['s']}" for w in out))


# ------------------------------------------------------------ gebruikte beelden
REGISTER = os.path.join(HERE, "kennis", "gebruikte-beelden.json")


def file_hash(path):
    import hashlib
    return hashlib.sha1(open(path, "rb").read()).hexdigest()[:16]


def load_register():
    return json.load(open(REGISTER)) if os.path.exists(REGISTER) else {"beelden": {}, "iconen": {}}


def used_elsewhere(reg, path, title):
    """Naam van een andere video waarin dit beeld al zat, of None."""
    if not os.path.exists(path):
        return None
    hit = reg["beelden"].get(file_hash(path))
    others = [v for v in (hit or {}).get("videos", []) if v != title]
    return others[0] if others else None


def register_project(project):
    """Na een render: alle beelden en iconen van deze video in het register zetten."""
    sb = json.load(open(os.path.join(project, "storyboard.json")))
    title = sb.get("title", os.path.basename(project))
    reg = load_register()
    for b in sb["beats"]:
        src = b.get("src") if isinstance(b.get("src"), str) else None
        if src and b.get("type") in ("image", "scene", "cutaway") and os.path.exists(os.path.join(project, src)):
            h = file_hash(os.path.join(project, src))
            e = reg["beelden"].setdefault(h, {"omschrijving": b.get("query") or os.path.basename(src), "videos": []})
            if title not in e["videos"]:
                e["videos"].append(title)
        if b.get("type") == "emoji" and b.get("name"):
            v = reg["iconen"].setdefault(b["name"], [])
            if title not in v:
                v.append(title)
    os.makedirs(os.path.dirname(REGISTER), exist_ok=True)
    json.dump(reg, open(REGISTER, "w"), ensure_ascii=False, indent=1)


# --------------------------------------------------------------------- assets
FLUENT = "https://raw.githubusercontent.com/microsoft/fluentui-emoji/main/assets"


def slug(t):
    return re.sub(r"[^a-z0-9]+", "_", t.lower()).strip("_")


def fetch(url, dest):
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r, open(dest, "wb") as fh:
        fh.write(r.read())


def fetch_emoji(name, dest):
    from urllib.parse import quote
    folder = name.strip()[0].upper() + name.strip()[1:].lower()
    base = slug(name)
    for path in (f"{folder}/3D/{base}_3d.png", f"{folder}/Default/3D/{base}_3d_default.png"):
        try:
            fetch(f"{FLUENT}/{quote(path)}", dest)
            return True
        except Exception:
            pass
    return False


UA = "tiktok-editor/1.0 (https://github.com/wesleyvhees/walid-style-proef)"
# Geen tekeningen, prenten, oude scans of AI-plaatjes: Wes wil echte, moderne foto's.
NOT_PHOTO = re.compile(r"drawing|illustrat|engraving|etching|lithograph|painting|sketch|poster|diagram|\bmap\b|clipart|"
                       r"cartoon|\bplate\b.*\(1[0-9]{3}\)|\(1[0-9]{3}\)|\b1[5-9][0-9]{2}\b|\bFLUX\b|AI[- ]generated|"
                       r"stable diffusion|dall-?e|midjourney|render", re.I)


def _get_json(url, label, tries=4, timeout=45, wait=2):
    import time
    import urllib.request
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=timeout) as r:
                return json.load(r)
        except Exception as e:  # o.a. HTTP 500 (Openverse) en 429/lege antwoorden (Commons: te veel tegelijk)
            print(f"  {label}: poging {attempt + 1} mislukt ({str(e)[:60]})", flush=True)
            time.sleep(2 ** attempt * wait)
    return None


def search_openverse(query):
    """Openverse, streng: alleen foto's (geen kunst/tekeningen), CC0/publiek domein, niets ongepasts, groot."""
    from urllib.parse import urlencode
    q = urlencode({"q": query, "license": "cc0,pdm", "category": "photograph", "mature": "false",
                   "size": "large", "page_size": 20})
    d = _get_json(f"https://api.openverse.org/v1/images/?{q}", "Openverse") or {}
    return [{"url": x["url"], "width": x.get("width") or 0, "height": x.get("height") or 0, "title": x.get("title") or "",
             "creator": x.get("creator"), "license": x.get("license"), "source": x.get("foreign_landing_url"),
             "bank": "Openverse"} for x in d.get("results", [])]


def search_pixabay(query):
    """Pixabay (Pixabay-licentie: gratis te gebruiken, geen naamsvermelding nodig). Alleen met PIXABAY_KEY; alleen echte foto's."""
    key = os.environ.get("PIXABAY_KEY")
    if not key:
        return []
    from urllib.parse import urlencode
    q = urlencode({"key": key, "q": query[:100], "image_type": "photo", "safesearch": "true", "per_page": 30,
                   "min_width": 1000, "order": "popular"})
    d = _get_json(f"https://pixabay.com/api/?{q}", "Pixabay") or {}
    return [{"url": x["largeImageURL"], "width": x.get("imageWidth") or 0, "height": x.get("imageHeight") or 0,
             "title": x.get("tags") or "", "creator": x.get("user"), "license": "Pixabay", "source": x.get("pageURL"),
             "bank": "Pixabay"} for x in d.get("hits", []) if not x.get("isAiGenerated") and not re.search(r"\bai\b|generated", x.get("tags") or "", re.I)]


def search_commons(query):
    """Wikimedia Commons (geen sleutel nodig): alleen foto's die vrij zijn zonder naamsvermelding (CC0/publiek domein)."""
    from urllib.parse import urlencode
    q = urlencode({"action": "query", "format": "json", "generator": "search", "gsrnamespace": 6, "gsrlimit": 30,
                   "gsrsearch": f"{query} filetype:bitmap", "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata",
                   "iiurlwidth": 1400})
    # Commons geeft vanaf gedeelde cloud-adressen vaak 429 (te veel verzoeken): langer wachten tussen pogingen
    d = _get_json(f"https://commons.wikimedia.org/w/api.php?{q}", "Commons", tries=5, wait=5) or {}
    out = []
    pages = sorted(d.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 0))
    for p in pages:
        ii = (p.get("imageinfo") or [{}])[0]
        meta = ii.get("extmetadata", {})
        lic = meta.get("LicenseShortName", {}).get("value", "")
        if ii.get("mime") not in ("image/jpeg", "image/png", "image/webp"):
            continue
        if not re.search(r"^(cc0|public domain|pd|no restrictions)", lic.strip(), re.I):
            continue
        out.append({"url": ii.get("thumburl") or ii.get("url"), "width": ii.get("width", 0), "height": ii.get("height", 0),
                    "title": re.sub(r"^File:|\.[a-z]+$", "", p.get("title", ""), flags=re.I),
                    "creator": re.sub(r"<[^>]+>", "", meta.get("Artist", {}).get("value", ""))[:80], "license": lic,
                    "source": ii.get("descriptionurl"), "bank": "Wikimedia Commons"})
    return out


def photo_candidates(query, folder, n=9):
    """Rechtenvrije foto's uit Pixabay (met PIXABAY_KEY) + Wikimedia Commons + Openverse (CC0 / publiek domein) -> folder/0.jpg.. + sheet.jpg."""
    os.makedirs(folder, exist_ok=True)
    # Pixabay eerst (beste moderne foto's, Wes 2026-11-04), daarna Commons en Openverse
    pix = search_pixabay(query)
    # genoeg Pixabay-foto's? Dan Commons overslaan (geeft vanaf cloud-adressen vaak 429 en wacht dan lang)
    banks = [b for b in ([pix] if len(pix) >= 2 * n else [pix, search_commons(query), search_openverse(query)]) if b] or [[]]
    results, seen = [], set()
    for i in range(max(len(x) for x in banks) if any(banks) else 0):  # om en om, zodat je uit beide banken kunt kiezen
        for bank in banks:
            if i < len(bank) and bank[i]["url"] not in seen:
                seen.add(bank[i]["url"]); results.append(bank[i])
    results = [x for x in results if x["width"] >= 900 and x["height"] >= 600 and 0.5 <= x["width"] / max(1, x["height"]) <= 2.2
               and not NOT_PHOTO.search(x["title"] or "")]
    found = []
    for res in results:
        if len(found) >= n:
            break
        dest = os.path.join(folder, f"{len(found)}.jpg")
        try:
            fetch(res["url"], dest + ".tmp")
            run(["ffmpeg", "-y", "-v", "error", "-i", dest + ".tmp", "-vf", "scale='min(1200,iw)':-2", "-q:v", "3", dest])
            os.remove(dest + ".tmp")
            found.append({k: res.get(k) for k in ("title", "creator", "license", "source", "bank")})
        except Exception:
            if os.path.exists(dest + ".tmp"):
                os.remove(dest + ".tmp")
    if found:
        ins = sum((["-i", os.path.join(folder, f"{i}.jpg")] for i in range(len(found))), [])
        scaled = "".join(f"[{i}]scale=360:270:force_original_aspect_ratio=increase,crop=360:270,"
                         f"drawtext=text='{i}':x=12:y=8:fontsize=40:fontcolor=white:borderw=3[s{i}];" for i in range(len(found)))
        run(["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex",
             scaled + "".join(f"[s{i}]" for i in range(len(found))) + f"xstack=inputs={len(found)}:layout="
             + "|".join(f"{(i % 3) * 360}_{(i // 3) * 270}" for i in range(len(found))) + ":fill=black" if len(found) > 1
             else scaled + "[s0]null", "-frames:v", "1", os.path.join(folder, "sheet.jpg")])
    if found:  # alleen onthouden als er iets gevonden is (anders volgende keer opnieuw zoeken)
        json.dump(found, open(os.path.join(folder, "credits.json"), "w"), ensure_ascii=False, indent=1)
    return found


def cmd_assets(a):
    path = os.path.join(a.project, "storyboard.json")
    sb = json.load(open(path))
    adir = os.path.join(a.project, "assets")
    os.makedirs(adir, exist_ok=True)
    credits = {}
    reg = load_register()
    title = sb.get("title", os.path.basename(a.project))
    names = [b["name"] for b in sb["beats"] if b.get("type") == "emoji" and b.get("name")]
    for n in sorted(set(x for x in names if names.count(x) > 1)):
        print(f"  ⚠ icoon '{n}' komt {names.count(n)}× voor in deze video: wissel af")
    for b in sb["beats"]:
        src = b.get("src") if isinstance(b.get("src"), str) else None
        if src and not b.get("query") and b.get("type") in ("image", "scene", "cutaway"):
            other = used_elsewhere(reg, os.path.join(a.project, src), title)
            if other:
                print(f"  ⚠ {src} zat al in '{other}': gebruik een ander beeld")
    for b in sb["beats"]:
        if b.get("type") == "emoji" and b.get("name"):
            rel = f"assets/emoji_{slug(b['name'])}.png"
            if not os.path.exists(os.path.join(a.project, rel)):
                ok = fetch_emoji(b["name"], os.path.join(a.project, rel))
                print(("✓ " if ok else "✗ niet gevonden: ") + b["name"])
                if not ok:
                    continue
            b["src"] = rel
        if b.get("type") in ("image", "scene", "cutaway") and b.get("query"):
            folder = os.path.join(adir, "kandidaten", slug(b["query"]))
            cj = os.path.join(folder, "credits.json")
            found = json.load(open(cj)) if os.path.exists(cj) else photo_candidates(b["query"], folder)
            if not found:
                print("✗ geen foto: " + b["query"])
                continue
            if "pick" in b:
                pick = min(int(b["pick"]), len(found) - 1)
            else:  # eerste kandidaat die nog in geen enkele andere video zat
                pick = next((i for i in range(len(found))
                             if not used_elsewhere(reg, os.path.join(folder, f"{i}.jpg"), title)), 0)
            rel = f"assets/kandidaten/{slug(b['query'])}/{pick}.jpg"
            other = used_elsewhere(reg, os.path.join(a.project, rel), title)
            if other:
                print(f"  ⚠ deze foto zat al in '{other}': kies een andere (pick) of zoekterm")
            b["src"] = rel
            credits[rel] = found[pick]
            print(f"✓ {b['query']}: keuze {pick} van {len(found)} (overzicht: {os.path.join(folder, 'sheet.jpg')})")
    json.dump(sb, open(path, "w"), ensure_ascii=False, indent=1)
    if credits:
        cpath = os.path.join(a.project, "credits.json")
        old = json.load(open(cpath)) if os.path.exists(cpath) else {}
        old.update(credits)
        json.dump(old, open(cpath, "w"), ensure_ascii=False, indent=1)


# --------------------------------------------------------------------- person
# effecten die de uitsnede van de persoon nodig hebben (Nieuwe effect template)
PERSON_TYPES = ("orbit", "couchwall", "uiworld", "framebreak", "greenscreen", "papercut", "doodle", "vertigo", "cover", "glass")


def behind_ranges(sb, pad=0.2):
    return [(b["start"] - pad, b["end"] + pad) for b in sb["beats"]
            if (b.get("type") == "title" and b.get("behind")) or (b.get("type") == "scene" and b.get("mode") == "cutout")
            or b.get("type") in PERSON_TYPES]


# ---------------------------------------------------------------- seo / script / cover (systeemanalyse 2026-11-10)
def norm_tag(t):
    """Hashtag/trefwoord netjes: kleine letters, accenten weg (ë→e), geen spaties of leestekens."""
    import unicodedata
    t = unicodedata.normalize("NFKD", t.strip().lstrip("#").lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", t)


def cmd_hashtags(a):
    for t in a.tags:
        n = "#" + norm_tag(t)
        print(n if n == t.strip().lower() else f"{n}   (was: {t})")


def cmd_scriptcheck(a):
    """Vergelijk wat Wes zei (words.json) met het script uit de scriptbank en meld alleen de afwijkingen."""
    import difflib
    bank = json.load(open(os.path.join(HERE, "scripts", f"{a.serie}.json")))
    it = next((x for x in bank if x["dag"] == a.dag), None)
    if not it:
        sys.exit(f"Dag {a.dag} niet in scripts/{a.serie}.json")
    clean = lambda ws: [re.sub(r"[^\wéëèï']", "", w.lower()) for w in ws if re.sub(r"[^\wéëèï']", "", w)]
    said = clean(w["w"] for w in json.load(open(os.path.join(a.project, "words.json"))))
    script = clean(" ".join(it["tekst"]).split())
    sm = difflib.SequenceMatcher(a=script, b=said, autojunk=False)
    diffs = [(op, " ".join(script[i1:i2]), " ".join(said[j1:j2])) for op, i1, i2, j1, j2 in sm.get_opcodes() if op != "equal"]
    print(f"Script-check dag {a.dag}: {round(sm.ratio() * 100)}% gelijk")
    for op, sc, sa in diffs:
        print({"replace": f"  script '{sc}' → gezegd '{sa}'", "delete": f"  niet gezegd: '{sc}'", "insert": f"  extra gezegd: '{sa}'"}[op])


def cmd_voorraadcheck(a):
    """1% #7 (Wes 2026-12-17): vergelijk wat Wes zei met het script uit scripts/voorraad.md (bv. K4, A3, C1).
    Meldt per afwijking wat er anders is, met tijd en seconden, zodat meteen duidelijk is wat eruit kan."""
    import difflib
    md = open(os.path.join(HERE, "scripts", "voorraad.md")).read()
    secs = [m for m in re.finditer(r"^### " + re.escape(a.code) + r" ·.*$", md, re.M)]
    blok = None
    for m in reversed(secs):  # nieuwste versie met een codeblok wint
        nxt = re.search(r"^#{2,3} ", md[m.end():], re.M)
        body = md[m.end(): m.end() + nxt.start()] if nxt else md[m.end():]
        cb = re.search(r"```\n(.*?)```", body, re.S)
        if cb:
            blok = (m.group(0), cb.group(1)); break
    if not blok:
        sys.exit(f"{a.code} met script niet gevonden in scripts/voorraad.md")
    lines, act = [], False
    for l in blok[1].splitlines():  # ▶ ACTIE-regels en hun ingesprongen vervolgregel zijn geen tekst
        if l.strip().startswith("▶"): act = True; continue
        if act and l.startswith((" ", "\t")): continue
        act = False
        if l.strip(): lines.append(l)
    key = lambda w: re.sub(r"[^\wéëèïö']", "", w.lower())
    script = [key(w) for w in " ".join(lines).split() if key(w)]
    W = [w for w in json.load(open(os.path.join(a.project, "words.json"))) if key(w["w"])]
    said = [key(w["w"]) for w in W]
    sm = difflib.SequenceMatcher(a=script, b=said, autojunk=False)
    print(f"Voorraad-check {blok[0][4:]}\n  {round(sm.ratio() * 100)}% gelijk · script {len(script)} woorden, gezegd {len(said)}")
    vraag = lines[0].strip().endswith("?") if lines else False  # 1% #14: open vraag als hook
    if not vraag:
        print(f"  ⚠ eerste zin '{lines[0].strip() if lines else ''}' is geen open vraag (1% #14): antwoord pas in de laatste 3 s")
    if len(script) > (75 if vraag else 45):
        print(f"  ⚠ script {len(script)} woorden ≈ {len(script) / 3.2:.0f} s: standaard 10–15 s (±45 woorden), vraag-video max 25 s (±75 woorden) (1% #12/#14)")
    # 1% #18 (2027-01-01, analyse "script in reverse"): elk script vooraf een gewenste reactie en een "so what"
    meta = md[md.index(blok[0]):]; meta = meta[: (re.search(r"^#{2,3} ", meta[3:], re.M) or re.search(r"\Z", meta)).start() + 3]
    if not re.search(r"Reactie die ik wil:", meta): print("  ⚠ geen 'Reactie die ik wil:' bij dit script (1% #18): welke comment wil je uitlokken?")
    if not re.search(r"So what:", meta): print("  ⚠ geen 'So what:' bij dit script (1% #18): wat doet de kijker morgen anders?")
    extra = 0.0
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            continue
        sc, sa = " ".join(script[i1:i2]), " ".join(said[j1:j2])
        t = f"@{W[j1]['s']:.1f}s, {W[j2 - 1]['e'] - W[j1]['s']:.1f}s" if j2 > j1 else ""
        if op in ("insert", "replace") and j2 > j1:
            extra += W[j2 - 1]["e"] - W[j1]["s"]
        print({"replace": f"  anders: script '{sc}' → gezegd '{sa}' ({t})", "delete": f"  niet gezegd: '{sc}'",
               "insert": f"  extra gezegd: '{sa}' ({t}) → kandidaat om te knippen"}[op])
    if W:
        print(f"  lengte gesproken {W[-1]['e']:.1f}s, waarvan {extra:.1f}s afwijkend/extra")


def cmd_hookfirst(a):
    """1% #5 (Wes 2026-12-02: "start de video met het hoogtepunt, daarna de uitleg"): knip het stuk [start, end] uit cut.mp4
    naar het begin (koude opening). Woorden, knippen en gezicht (layout.json) schuiven mee. Origineel blijft als *_voor_hookfirst."""
    P = a.project
    cut = os.path.join(P, "cut.mp4"); D = duration(cut)
    s0, s1 = a.start, a.end
    segs = [(s0, s1)] + [(x, y) for x, y in ((0.0, s0), (s1, D)) if y - x > 0.05]
    for f in ("cut.mp4", "words.json", "cuts.json", "layout.json"):
        if os.path.exists(os.path.join(P, f)):
            shutil.copy(os.path.join(P, f), os.path.join(P, f.replace(".", "_voor_hookfirst.", 1)))
    fc = []
    for i, (x, y) in enumerate(segs):
        L = y - x
        fc.append(f"[0:v]trim={x}:{y},setpts=PTS-STARTPTS[v{i}]")
        fc.append(f"[0:a]atrim={x}:{y},asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st={max(0, L - 0.015):.3f}:d=0.015[a{i}]")
    fc.append("".join(f"[v{i}][a{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=1[v][a]")
    src = os.path.join(P, "cut_voor_hookfirst.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-i", src, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]",
         "-c:v", "libx264", "-crf", "12", "-preset", "fast", "-r", str(FPS), "-c:a", "aac", "-b:a", "256k", cut])
    offs, o = [], 0.0
    for x, y in segs:
        offs.append(o); o += y - x
    W = json.load(open(os.path.join(P, "words_voor_hookfirst.json"))); nw = []
    for (x, y), off in zip(segs, offs):
        for w in W:
            if x <= (w["s"] + w["e"]) / 2 < y:
                nw.append({"w": w["w"], "s": round(max(w["s"], x) - x + off, 3), "e": round(min(w["e"], y) - x + off, 3)})
    if nw:
        nw[0]["w"] = nw[0]["w"][:1].upper() + nw[0]["w"][1:]
    json.dump(nw, open(os.path.join(P, "words.json"), "w"), ensure_ascii=False, indent=0)
    cf = os.path.join(P, "cuts_voor_hookfirst.json")
    nc = {round(v, 3) for v in offs[1:]}
    if os.path.exists(cf):
        for c in json.load(open(cf))["cuts"]:
            for (x, y), off in zip(segs, offs):
                if x < c < y and all(abs(c - x + off - v) > 0.3 for v in nc):
                    nc.add(round(c - x + off, 3))
    json.dump({"cuts": sorted(v for v in nc if v > 0.1)}, open(os.path.join(P, "cuts.json"), "w"))
    lf = os.path.join(P, "layout_voor_hookfirst.json")
    if os.path.exists(lf):
        L = json.load(open(lf)); f, lfps = L["faces"], L.get("fps", 4); nf, k = [], 0
        while k / lfps < o:
            t = k / lfps
            for (x, y), off in zip(segs, offs):
                if off <= t < off + (y - x):
                    src_t = x + t - off; break
            nf.append(f[min(len(f) - 1, int(round(src_t * lfps)))] if f else None); k += 1
        L["faces"] = nf; json.dump(L, open(os.path.join(P, "layout.json"), "w"))
    print(f"Hoogtepunt {s0:.2f}-{s1:.2f} s naar voren; nieuwe volgorde (bron-s): {segs}; tijdsverschuiving per stuk: {[round(v, 2) for v in offs]}")
    print("Let op: beat-tijden in storyboard.json zelf omrekenen (stuk 2 schuift +lengte hoogtepunt, stuk 3 blijft).")


def cmd_hookcheck(a):
    """1% #3 (2026-12-01): controleer in de scriptbank of elke hook in beeld max 5 woorden heeft (vóór Wes opneemt)."""
    files = a.files or sorted(glob.glob(os.path.join(HERE, "scripts", "*.md")))
    bad = 0
    for f in files:
        txt = open(f).read()
        kop = ""
        for line in txt.splitlines():
            if line.startswith("#"):
                kop = line.strip("# ").strip()
            for m in re.finditer(r'[Hh]ook(?: in beeld)?[^"\n]*?"([^"]+)"', line):
                n = len(re.sub(r"[\[\]*]", "", m.group(1)).split())
                if n > 5 and "opgenomen" not in kop and "AFGEKEURD" not in kop and "geplaatst" not in kop and "vervallen" not in kop:
                    bad += 1
                    print(f"{os.path.basename(f)} · {kop[:60]} · hook \"{m.group(1)}\" = {n} woorden (max 5)")
    print("Hookcheck: alles max 5 woorden" if not bad else f"Hookcheck: {bad} te lang")


def cmd_cover(a):
    """Coverbeeld voor het profielraster (Wes 2026-11-10, D1): scherpste frame met gezicht uit de eerste seconden,
    titel groot in het midden (TikTok-raster toont het midden 3:4), serie + dag in een pil. -> <project>/cover.jpg"""
    import cv2
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
    # scherpste beeld: uit de originele opname (ruw.mp4, geen zoom/compressie van het knippen), anders cut.mp4
    raw = os.path.join(a.project, "ruw.mp4")
    vid = raw if os.path.exists(raw) else os.path.join(a.project, "cut.mp4")
    cap = cv2.VideoCapture(vid)
    det = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    best, score = None, -1
    times = [a.at] if getattr(a, "at", None) is not None else np.arange(0.2, min(duration(vid), 30.0), 0.2)
    for t in times:  # --at <s in ruw.mp4>: zelf het moment kiezen (bv. als het scherpste beeld een rare gezichtsuitdrukking heeft)
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, fr = cap.read()
        if not ok:
            continue
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        faces = det.detectMultiScale(g, 1.2, 5, minSize=(200, 200))
        if not len(faces):
            continue
        x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
        sharp = cv2.Laplacian(g[y:y + h, x:x + w], cv2.CV_64F).var() * min(1.0, w / 380)  # scherp én groot genoeg
        if sharp > score:
            best, score = fr, sharp
    if getattr(a, "at", None) is not None:  # exact frame via ffmpeg (OpenCV-seek is onnauwkeurig bij telefoonvideo's)
        tmp = os.path.join(a.project, "_cover_at.png")
        run(["ffmpeg", "-y", "-v", "error", "-ss", str(a.at), "-i", vid, "-frames:v", "1", tmp])
        best = cv2.imread(tmp); os.remove(tmp)
    if best is None:
        cap.set(cv2.CAP_PROP_POS_MSEC, 500); _, best = cap.read()
    img = Image.fromarray(cv2.cvtColor(best, cv2.COLOR_BGR2RGB)).convert("RGB")
    if img.size != (W, H):
        img = ImageOps.fit(img, (W, H), Image.LANCZOS)
    img = img.filter(ImageFilter.UnsharpMask(radius=1.6, percent=90, threshold=2))
    if a.zwartwit:
        from PIL import ImageOps, ImageEnhance
        img = ImageEnhance.Contrast(ImageOps.grayscale(img).convert("RGB")).enhance(1.22)
    # donkere gradient achter de titel voor leesbaarheid
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for i in range(760):
        d.line([(0, 1000 + i), (W, 1000 + i)], fill=(0, 0, 0, int(170 * (1 - abs(i - 380) / 380))))
    img = Image.alpha_composite(img.convert("RGBA"), ov)
    fonts = os.path.join(STUDIO, "public", "fonts")
    font = os.path.join(fonts, a.font) if a.font else None
    if not font or not os.path.exists(font):
        cands = [f for f in os.listdir(fonts) if re.search(r"(black|heavy|extrabold|bold)", f, re.I) and f.endswith((".ttf", ".otf"))]
        font = os.path.join(fonts, sorted(cands)[0]) if cands else None
    # 1% #9 (2026-12-23): [accent] zoals in de hook -> kernwoord groen op de cover, haakjes nooit letterlijk
    acc = {re.sub(r"[^\w]", "", w_) for seg in re.findall(r"\[([^\]]+)\]", a.title.upper()) for w_ in seg.split()}
    title = re.sub(r"[\[\]]", "", a.title.upper())
    if re.search(r"[ÉÈËÊ]", title):
        print("  ⚠ accent op de E in de covertitel (Wes 2026-12-23: nooit streepjes op de e) → schrijf zonder accent")
    size = 150
    while size > 70:
        F = ImageFont.truetype(font, size) if font else ImageFont.load_default()
        if font and "Variable" in font:
            try:
                F.set_variation_by_axes([32, 900])
            except Exception:
                pass
        lines, cur = [], ""
        if "|" in title:  # eigen regelafbreking: "GEEN ZIN?|DOE DIT" (2026-12-01, geen losse woorden op een regel)
            lines = [l.strip() for l in title.split("|")]
            if all(d.textlength(l, font=F) <= W - 140 for l in lines):
                break
            size -= 8
            continue
        for w_ in title.split():
            test = (cur + " " + w_).strip()
            if d.textlength(test, font=F) > W - 140 and cur:
                lines.append(cur); cur = w_
            else:
                cur = test
        lines.append(cur)
        if len(lines) <= 3 and all(d.textlength(l, font=F) <= W - 140 for l in lines):  # ook een lang los woord moet passen
            break
        size -= 8
    d = ImageDraw.Draw(img)
    lh = int(size * 1.02); y0 = 1330 - lh * len(lines) // 2  # onder het gezicht, binnen het 3:4-midden van het raster
    for i, l in enumerate(lines):
        tw = d.textlength(l, font=F); x = (W - tw) / 2
        for j, w_ in enumerate(l.split()):
            col = (163, 180, 98) if re.sub(r"[^\w]", "", w_) in acc else (255, 255, 255)
            d.text((x, y0 + i * lh), w_, font=F, fill=col, stroke_width=max(4, size // 18), stroke_fill=(0, 0, 0))
            x += d.textlength(w_ + " ", font=F)
    if a.sub:
        fsz = 42
        Fs = ImageFont.truetype(os.path.join(fonts, "DMMono-Regular.ttf"), fsz)
        while d.textlength(a.sub.upper(), font=Fs) > W - 160 and fsz > 22:  # lange serietitel past altijd op één regel
            fsz -= 2; Fs = ImageFont.truetype(os.path.join(fonts, "DMMono-Regular.ttf"), fsz)
        sw = d.textlength(a.sub.upper(), font=Fs)
        bx0, by0 = (W - sw) / 2 - 30, y0 + lh * len(lines) + 30
        d.rounded_rectangle([bx0, by0, bx0 + sw + 60, by0 + fsz + 36], 39, fill=(10, 10, 10), outline=(163, 180, 98), width=3)
        d.text((bx0 + 30, by0 + 14), a.sub.upper(), font=Fs, fill=(255, 255, 255))
    out = os.path.join(a.project, "cover.jpg")
    img.convert("RGB").save(out, quality=96, subsampling=0)
    print("Cover:", out)


def cmd_facelock(a):
    """Virtuele camera die je gezicht rustig volgt (Wes 2026-11-10: wandelvideo, 'mijn gezicht vertrekt, de camera beweegt').
    Gezicht per frame zoeken (YuNet), pad gladstrijken (±1,2 s), licht inzoomen en het beeld zo verschuiven dat je gezicht
    stil op dezelfde plek blijft. Vervangt cut.mp4 (origineel blijft als cut_los.mp4)."""
    import cv2
    import numpy as np
    model = os.path.expanduser("~/.cache/yunet/yunet.onnx")
    if not os.path.exists(model):
        os.makedirs(os.path.dirname(model), exist_ok=True)
        fetch("https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx", model)
    src = os.path.join(a.project, "cut_los.mp4")
    if not os.path.exists(src):
        os.rename(os.path.join(a.project, "cut.mp4"), src)
    cap = cv2.VideoCapture(src)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); fps = cap.get(cv2.CAP_PROP_FPS) or FPS
    det = cv2.FaceDetectorYN.create(model, "", (540, 960), 0.6, 0.3, 5000)
    cx, cy, fs = np.full(n, np.nan), np.full(n, np.nan), np.full(n, np.nan)
    for i in range(n):
        ok, fr = cap.read()
        if not ok:
            break
        if i % 2:
            continue
        _, faces = det.detect(cv2.resize(fr, (540, 960)))
        if faces is not None and len(faces):
            x, y, w, h = max(faces, key=lambda f: f[2] * f[3])[:4] * 2
            cx[i], cy[i], fs[i] = x + w / 2, y + h / 2, h
    idx = np.arange(n); good = ~np.isnan(cx)
    print(f"Gezicht gevonden in {good.sum()} van {(n + 1) // 2} gecontroleerde frames")
    if good.sum() < 5:
        os.rename(src, os.path.join(a.project, "cut.mp4")); print("Te weinig gezicht: niets veranderd"); return
    for arr in (cx, cy, fs):
        arr[:] = np.interp(idx, idx[good], arr[good])
    k = max(3, int(fps * a.smooth)) | 1
    ker = np.exp(-0.5 * (np.linspace(-2.5, 2.5, k)) ** 2); ker /= ker.sum()
    sm = lambda v: np.convolve(np.pad(v, k // 2, mode="edge"), ker, mode="valid")
    cx, cy, fs = sm(cx), sm(cy), sm(fs)
    z = a.zoom
    tx_, ty_ = a.x, a.y  # doelplek van het gezichtsmidden op het scherm
    tmp = os.path.join(a.project, "facelock_v.mp4")
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
                            "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    cap = cv2.VideoCapture(src)
    track = []
    for i in range(n):
        ok, fr = cap.read()
        if not ok:
            break
        # verschuiving zodat (cx,cy)*z op de doelplek komt, begrensd zodat er nooit een zwarte rand ontstaat
        ox = min(0, max(W - W * z, tx_ - cx[i] * z)); oy = min(0, max(H - H * z, ty_ - cy[i] * z))
        M = np.float32([[z, 0, ox], [0, z, oy]])
        track.append((cx[i] * z + ox, cy[i] * z + oy, fs[i] * z))
        enc.stdin.write(cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT).tobytes())
    enc.stdin.close(); enc.wait()
    run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-i", src, "-map", "0:v", "-map", "1:a", "-c", "copy", "-shortest", os.path.join(a.project, "cut.mp4")])
    os.remove(tmp)
    print(f"Gezicht vastgezet: zoom {z}, gladstrijken {a.smooth}s")
    # gezichtsposities op de nieuwe beelden (4 per seconde) voor ondertitels en eindcontrole; YuNet vindt meer dan Haar
    lay = []
    for j in range(int(len(track) / fps * 4) + 1):
        i = min(len(track) - 1, int(j * fps / 4))
        x_, y_, h_ = track[i]
        w_ = h_ * 1.0
        lay.append([int(x_ - w_ / 2), int(y_ - h_ * 0.55), int(w_), int(h_ * 1.05)])
    json.dump({"fps": 4, "faces": lay}, open(os.path.join(a.project, "layout.json"), "w"))
    print(f"Layout: {len(lay)} gezichtsposities")


def cmd_mini(a):
    """Eigen foto -> uitgeknipt figuurtje (in kleur, geen rand, Wes 2026-11-10) als vierkante PNG voor een emoji-beat.
    Gebruik in storyboard: {"type": "emoji", "src": "assets/mini_<naam>.png", "size": 680, "toestaan": true}."""
    from rembg import remove, new_session
    from PIL import Image, ImageFilter, ImageOps
    # BiRefNet: veel strakkere randen dan u2net (Wes 2026-11-10: "veel scherper, nu wazige zooi"); valt terug op isnet
    try:
        sess = new_session("birefnet-portrait")
    except Exception:
        sess = new_session("isnet-general-use")
    os.makedirs(os.path.join(a.project, "assets"), exist_ok=True)
    for f in a.fotos:
        im = Image.open(f).convert("RGB")
        cut = remove(im, session=sess)
        cut = cut.crop(cut.getbbox())
        rgb = ImageOps.grayscale(cut.convert("RGB")) if a.zwartwit else cut.convert("RGB")  # standaard kleur (Wes 2026-11-10)
        rgb = (ImageOps.autocontrast(rgb, cutoff=1) if a.zwartwit else rgb).convert("RGB")
        # verscherpen: telefoonfoto's (vaak WhatsApp-kwaliteit) ogen anders wazig als klein figuurtje
        rgb = rgb.filter(ImageFilter.UnsharpMask(radius=2, percent=140, threshold=2)).filter(ImageFilter.UnsharpMask(radius=0.8, percent=80, threshold=0))
        out = Image.merge("RGBA", (*rgb.split(), cut.split()[3]))
        w, h = out.size
        S = max(w, h) + 20
        sq = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        sq.paste(out, ((S - w) // 2, (S - h) // 2), out)
        sq.thumbnail((1600, 1600), Image.LANCZOS)
        dest = os.path.join(a.project, "assets", "mini_" + slug(os.path.splitext(os.path.basename(f))[0]) + ".png")
        sq.save(dest)
        print("✓", dest)


def face_at(lay, t):
    """Gezichtsvak (x, y, w, h) uit layout.json op tijd t, of None."""
    if not lay or not lay.get("faces"):
        return None
    f = lay["faces"][min(len(lay["faces"]) - 1, max(0, int(round(t * lay.get("fps", 4)))))]
    return f if f and len(f) == 4 and f[2] > 0 else None


def refine_alpha(m, gray, face=None):
    """Uitknip-masker strak maken (Wes 2026-11-18: "greenscreen moet echt veel beter"):
    halfdoorzichtige 'spookrand' (hoofdsteun/stoel achter je) weg, randen langs het echte beeld (guided filter),
    en boven de ogen alleen binnen de vorm van hoofd + muts."""
    import cv2
    import numpy as np
    h, w = m.shape
    a = np.clip((m - 0.62) / 0.2, 0, 1)
    lim = cv2.dilate((a > 0.05).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(np.float32)
    def gf(I, p, r, eps):
        mI, mp = cv2.boxFilter(I, -1, (r, r)), cv2.boxFilter(p, -1, (r, r))
        A = (cv2.boxFilter(I * p, -1, (r, r)) - mI * mp) / (cv2.boxFilter(I * I, -1, (r, r)) - mI * mI + eps)
        B = mp - A * mI
        return cv2.boxFilter(A, -1, (r, r)) * I + cv2.boxFilter(B, -1, (r, r))
    sm = (w // 2, h // 2)
    g = gf(cv2.resize(gray, sm, interpolation=cv2.INTER_AREA), cv2.resize(a, sm, interpolation=cv2.INTER_AREA), 7, 2e-4)
    a = np.clip(cv2.resize(g, (w, h), interpolation=cv2.INTER_LINEAR), 0, 1) * lim
    if face:
        x, y, fw, fh = face
        Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
        d = ((X - (x + fw / 2)) / (fw * 0.56)) ** 2 + ((Y - (y + fh * 0.12)) / (fh * 0.78)) ** 2
        ell = np.clip((1.08 - d) / 0.16, 0, 1)
        band = np.clip((y + fh * 0.45 - Y) / 30, 0, 1)
        a = a * (1 - band * (1 - ell))
    return cv2.GaussianBlur(a, (0, 0), 0.7)


def cmd_person(a):
    import numpy as np
    from PIL import Image, ImageFilter
    from rembg import new_session, remove
    sb = json.load(open(os.path.join(a.project, "storyboard.json")))
    video = os.path.join(a.project, sb.get("video", "cut.mp4"))
    rngs = behind_ranges(sb)
    n_frames = int(round(duration(video) * FPS))
    need = [i for i in range(n_frames) if any(s <= i / FPS <= e for s, e in rngs)]
    print(f"Persoon uitknippen in {len(need)} van {n_frames} frames...")
    mdir = os.path.join(a.project, "masks")
    shutil.rmtree(mdir, ignore_errors=True)
    os.makedirs(mdir)
    fdir = os.path.join(a.project, "frames_tmp")
    shutil.rmtree(fdir, ignore_errors=True)
    os.makedirs(fdir)
    run(["ffmpeg", "-v", "error", "-i", video, os.path.join(fdir, "%05d.png")])  # volle resolutie (scherpere randen)
    session = new_session(a.model)
    lp = os.path.join(a.project, "layout.json")
    lay = json.load(open(lp)) if os.path.exists(lp) else None
    black = Image.new("L", (W, H), 0)
    prev = None
    needset = set(need)
    for i in range(n_frames):
        out = os.path.join(mdir, f"{i:05d}.png")
        src = os.path.join(fdir, f"{i + 1:05d}.png")
        if i in needset and os.path.exists(src):
            rgb = Image.open(src).convert("RGB")
            m = np.asarray(remove(rgb, session=session, only_mask=True), dtype=np.float32) / 255
            m = refine_alpha(m, np.asarray(rgb.convert("L"), dtype=np.float32) / 255, face_at(lay, i / FPS))
            if prev is not None and (i - 1) in needset:
                m = 0.7 * m + 0.3 * prev  # rustiger randen tussen frames
            prev = m
            Image.fromarray(np.clip(m * 255, 0, 255).astype("uint8")).save(out)
            if len(need) > 20 and need.index(i) % 30 == 0:
                print(f"  {need.index(i)}/{len(need)}", flush=True)
        else:
            prev = None
            black.save(out)
    # Vertigo: achtergrond zonder persoon ("clean plate"), per frame ingevuld (OpenCV inpaint) waar het effect zit
    vr = [(b["start"] - 0.1, b["end"] + 0.1) for b in sb["beats"] if b.get("type") == "vertigo"]
    if vr:
        import cv2
        pdir = os.path.join(a.project, "plate_tmp")
        shutil.rmtree(pdir, ignore_errors=True)
        os.makedirs(pdir)
        kern = np.ones((25, 25), np.uint8)
        for i in range(n_frames):
            src = os.path.join(fdir, f"{i + 1:05d}.png")
            if not os.path.exists(src):
                break
            img = cv2.imread(src)
            if any(s <= i / FPS <= e for s, e in vr):
                m = cv2.imread(os.path.join(mdir, f"{i:05d}.png"), cv2.IMREAD_GRAYSCALE)
                m = cv2.dilate((m > 40).astype(np.uint8) * 255, kern)
                img = cv2.inpaint(img, m, 7, cv2.INPAINT_TELEA)
                img = cv2.GaussianBlur(img, (0, 0), 1.2)
            cv2.imwrite(os.path.join(pdir, f"{i:05d}.png"), img)
        run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", os.path.join(pdir, "%05d.png"),
             "-vf", f"scale={W}:{H}:flags=bicubic", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
             os.path.join(a.project, "plate.mp4")])
        shutil.rmtree(pdir)
        sb["plate"] = "plate.mp4"
        print("Achtergrond zonder persoon (vertigo): plate.mp4")
    shutil.rmtree(fdir)
    out = os.path.join(a.project, "person.webm")
    run(["ffmpeg", "-y", "-v", "error", "-i", video, "-framerate", str(FPS), "-i", os.path.join(mdir, "%05d.png"),
         "-filter_complex", f"[1:v]scale={W}:{H}:flags=bicubic,format=gray[m];[0:v][m]alphamerge,format=yuva420p[v]",
         "-map", "[v]", "-an", "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-auto-alt-ref", "0",
         "-b:v", "0", "-crf", "16", "-deadline", "good", "-cpu-used", "4", "-row-mt", "1", out])
    sb["person"] = "person.webm"
    json.dump(sb, open(os.path.join(a.project, "storyboard.json"), "w"), ensure_ascii=False, indent=1)
    print("Klaar:", out)


# ----------------------------------------------------------------- storyboard
DESCRIBE = {
    "title": lambda b: ("Titel " + ("achter de persoon" if b.get("behind") else "over beeld")
                        + (", effen achtergrond" if b.get("background") == "solid" else "")),
    "words": lambda b: "Grote woorden over beeld",
    "prompt": lambda b: f"Typend kaartje: “{b.get('text')}”" + (f" → ✓ {b.get('doneText')}" if b.get("doneAt") else ""),
    "follow": lambda b: f"Volg-kaart {b.get('handle')}",
    "comment": lambda b: f"Reactie-kaart: {b.get('headline')}",
    "images": lambda b: f"{len(b.get('src', []))} zwevende beelden",
    "pop": lambda b: f"Tekst popt op: “{b.get('text')}” ({b.get('look', 'sticker')})",
    "emoji": lambda b: f"3D-icoon popt op: {b.get('name')}",
    "scene": lambda b: ("Jij uitgeknipt voor" if b.get("mode") == "cutout" else "Jij in kader voor") + f" beeld: {b.get('query') or b.get('src')}",
    "cutaway": lambda b: f"Cutaway schermvullend: {b.get('query') or b.get('src')}" + (f" — “{b['label']}”" if b.get("label") else ""),
    "hook": lambda b: f"Hook-titel: “{b.get('text')}”" + (f" ({b['sub']})" if b.get("sub") else ""),
    "volgstempel": lambda b: "Volg-stempel: Wes.Built-profielkaart slaat neer",
    "orbit": lambda b: f"Orbit: {len(b.get('images', []))} kaartjes draaien om je heen",
    "couchwall": lambda b: "Couch wall: muur van screenshots achter je",
    "uiworld": lambda b: f"UI world: app-scherm, getypt: {b.get('text', '')}",
    "framebreak": lambda b: "Frame break: video in een kader, jij breekt eruit",
    "digitalzoom": lambda b: f"Digitale zoom naar {b.get('to', 1.7)}x",
    "phone": lambda b: f"Telefoon schuift in: {b.get('title', '')}" + (f", knop '{b['button']}'" if b.get("button") else ""),
    "headlines": lambda b: "Krantenkoppen: " + ", ".join(i["text"] for i in b.get("items", [])),
    "zoomcut": lambda b: f"Zoom-through overgang op {b.get('at', b['start']):.1f}s",
    "linechart": lambda b: f"Lijngrafiek tekent zich ({len(b.get('values', []))} punten)" + (f", label {b['label']}" if b.get("label") else ""),
    "pullback": lambda b: "Pull-back: video in een app-venster met voortgang",
    "greenscreen": lambda b: "Green screen: jij voor een donker vlak, clip als scherm",
    "papercut": lambda b: f"Paper cut: papieren uitsnede + knipletters {b.get('title', '')}",
    "doodle": lambda b: "Doodle boil: getekende lijn om je heen + krabbels",
    "vertigo": lambda b: "Vertigo: achtergrond zoomt, jij blijft even groot",
    "cover": lambda b: f"Cover story: {b.get('masthead', '')} achter je hoofd",
    "glass": lambda b: f"Glazen 3D-letters: {b.get('text', '')}",
    "checklist": lambda b: f"Checklist {b.get('title', '')}: " + ", ".join(f"✓ {i['text']} ({i['at']:.1f}s)" for i in b.get("items", [])),
    "meter": lambda b: f"Meter ({b.get('kind', 'battery')}): {b.get('label', '')}",
    "persona": lambda b: f"Kijker-stem: close-up + label '{b.get('label', 'jij')}'",
    "chart": lambda b: f"Data-kaart: {b.get('title', '')} ({len(b.get('rows', []))} rijen)",
    "image": lambda b: f"Foto popt op: {b.get('query') or b.get('src')}" + (f" — “{b['label']}”" if b.get("label") else ""),
}


TEXT_TYPES = ("pop", "words", "hook", "title")
VISUAL_TYPES = ("scene", "cutaway", "image", "emoji", "chart", "images", "prompt", "follow", "comment", "meter", "volgstempel", "checklist",
                "orbit", "couchwall", "uiworld", "framebreak", "digitalzoom", "phone", "headlines", "zoomcut", "linechart", "pullback",
                "greenscreen", "papercut", "doodle", "vertigo", "cover", "glass")
SFX_NL = {"pop": "pop", "whoosh": "whoosh", "ding": "ding", "click": "klik", "boom": "boem", "riser": "riser"}


def sentences(words):
    out, cur = [], []
    for w in words:
        cur.append(w)
        if re.search(r"[.!?]$", w["w"]) or (len(cur) >= 9 and re.search(r",$", w["w"])):
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return out


def beat_text(b):
    if b["type"] in ("words", "title"):
        return " / ".join(l["text"] for l in b.get("lines", []))
    if b["type"] == "hook":
        return b["text"].replace("*", "") + (f" ({b['sub']})" if b.get("sub") else "")
    return b.get("text", "")


def cmd_storyboard(a):
    """Tijdlijn & Montage-Instructieblad: per zin wat er gebeurt, met preview."""
    sb = json.load(open(os.path.join(a.project, "storyboard.json")))
    words = sb.get("words") or json.load(open(os.path.join(a.project, "words.json")))
    total = duration(os.path.join(a.project, sb.get("video", "cut.mp4")))
    beats = sorted(sb["beats"], key=lambda b: b["start"])
    sents = sentences(words)
    bounds = [(s[0]["s"], (sents[i + 1][0]["s"] if i + 1 < len(sents) else total)) for i, s in enumerate(sents)]
    # preview: midden van de zin, of het eerste visuele effect erin
    times = []
    for (s0, s1) in bounds:
        vis = [b for b in beats if s0 <= b["start"] < s1 and b["type"] in VISUAL_TYPES + TEXT_TYPES]
        t = vis[0]["start"] + min(0.5, (vis[0]["end"] - vis[0]["start"]) * 0.5) if vis else (s0 + s1) / 2
        times.append(round(min(t, total - 0.05), 2))
    shutil.rmtree(os.path.join(a.project, "stills"), ignore_errors=True)
    run(["node", os.path.join(STUDIO, "render.mjs"), a.project, "--stills", ",".join(map(str, times))], cwd=STUDIO)
    # uitgebreid: één still per effect
    fx = [b for b in beats if b["type"] in VISUAL_TYPES + TEXT_TYPES + ("persona", "volgstempel")]
    fx_times = [round(min(total - 0.05, b["start"] + min(0.45, (b["end"] - b["start"]) * 0.5)), 2) for b in fx]
    todo = sorted(set(fx_times) - set(times))
    if todo:
        run(["node", os.path.join(STUDIO, "render.mjs"), a.project, "--stills", ",".join(map(str, todo))], cwd=STUDIO)
    hl = {re.sub(r"[^a-z0-9à-ÿ]", "", h.lower()) for h in sb.get("captions", {}).get("highlight", [])}
    zooms = sb.get("zooms", [])
    rows = []
    for (s0, s1), sent, t in zip(bounds, sents, times):
        png = os.path.join(a.project, "stills", f"still_{t}.png")
        jpg = png.replace(".png", ".jpg")
        run(["ffmpeg", "-y", "-v", "error", "-i", png, "-vf", "scale=300:-1", "-q:v", "4", jpg])
        img = base64.b64encode(open(jpg, "rb").read()).decode()
        inb = [b for b in beats if s0 <= b["start"] < s1]
        said = " ".join(
            f"<mark>{html.escape(w['w'])}</mark>" if re.sub(r"[^a-z0-9à-ÿ]", "", w["w"].lower()) in hl else html.escape(w["w"])
            for w in sent)
        cuts = [f"{z['start']:.1f}s {'punch-zoom' if z.get('ease') == 'punch' else 'langzame zoom'} → {int(round(z.get('to', 1.08) * 100))}%"
                for z in zooms if s0 <= z["start"] < s1]
        if s0 == bounds[0][0]:
            cuts.insert(0, "Hard begin, geen intro")
        texts = [f"{b['start']:.1f}s {html.escape(beat_text(b))} <small>({b.get('look', b['type'])})</small>"
                 for b in inb if b["type"] in TEXT_TYPES]
        vis = [f"{b['start']:.1f}–{b['end']:.1f}s {html.escape(DESCRIBE.get(b['type'], lambda _: b['type'])(b))}"
               for b in inb if b["type"] in VISUAL_TYPES]
        sfx = [f"{b['start']:.1f}s " + " + ".join(SFX_NL.get(x, x) for x in (b["sfx"] if isinstance(b["sfx"], list) else [b["sfx"]]))
               for b in inb if b.get("sfx")]
        notes = [html.escape(b["note"]) for b in inb if b.get("note")]
        cell = lambda xs: "<br>".join(xs) if xs else '<span class="dim">—</span>'
        rows.append(f"""<tr>
<td class="tc"><img src="data:image/jpeg;base64,{img}" alt=""><b>{s0:05.2f}</b><span class="dim">→ {s1:05.2f}</span></td>
<td><p class="said">{said}</p>{('<p class="why">' + ' · '.join(notes) + '</p>') if notes else ''}</td>
<td>{cell(cuts)}</td><td>{cell(texts)}</td><td>{cell(vis)}</td><td>{cell(sfx)}</td></tr>""")
    fxrows = []
    for b, t in zip(fx, fx_times):
        png = os.path.join(a.project, "stills", f"still_{t}.png")
        jpg = png.replace(".png", "_fx.jpg")
        run(["ffmpeg", "-y", "-v", "error", "-i", png, "-vf", "scale=240:-1", "-q:v", "5", jpg])
        img = base64.b64encode(open(jpg, "rb").read()).decode()
        sfxs = b.get("sfx"); sfxs = (sfxs if isinstance(sfxs, list) else [sfxs]) if sfxs else []
        wat = beat_text(b) or DESCRIBE.get(b["type"], lambda _: b["type"])(b)
        fxrows.append(f"""<article class="fx"><img src="data:image/jpeg;base64,{img}" alt=""><div>
<div class="tc"><b>{b['start']:05.2f}</b> → {b['end']:05.2f} · {html.escape(b['type'])}{(' / ' + html.escape(b['look'])) if b.get('look') else ''}</div>
<p class="said">{html.escape(wat)}</p>
<p class="why">{'Geluid: ' + html.escape(' + '.join(SFX_NL.get(x, x) for x in sfxs)) if sfxs else 'Geen geluid'}{(' · ' + html.escape(b['note'])) if b.get('note') else ''}</p></div></article>""")
    n_vis = sum(1 for b in beats if b["type"] in VISUAL_TYPES + TEXT_TYPES)
    page = f"""<title>Montageblad {html.escape(sb.get('title', ''))}</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link href="https://fonts.googleapis.com/css2?family=DM+Mono&family=Inter:wght@400;600;900&display=swap" rel="stylesheet">
<style>
:root{{--bg:#111112;--panel:#1C1C1E;--ink:#FFFFFF;--muted:#A1A1A6;--accent:#FFC93C;--line:rgba(255,255,255,.12);color-scheme:dark}}
@media (prefers-color-scheme: light){{:root:not([data-theme="dark"]){{--bg:#FAFAF7;--panel:#F0EFEA;--ink:#111112;--muted:#5E5E63;--accent:#9A6E00;--line:rgba(0,0,0,.1);color-scheme:light}}}}
:root[data-theme="light"]{{--bg:#FAFAF7;--panel:#F0EFEA;--ink:#111112;--muted:#5E5E63;--accent:#9A6E00;--line:rgba(0,0,0,.1);color-scheme:light}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.45 Inter,system-ui,sans-serif;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}}
main{{max-width:1200px;margin:0 auto;padding-block:28px 64px}}
h1{{text-wrap:balance}}td.tc{{font-variant-numeric:tabular-nums}}
.k{{font-family:'DM Mono',monospace;font-size:12px;letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}}
h1{{font-weight:900;letter-spacing:-.04em;font-size:clamp(32px,7vw,56px);line-height:1;margin:.25em 0 .35em}}
.sum{{display:flex;flex-wrap:wrap;gap:6px 18px;margin-bottom:22px}}
table{{width:100%;border-collapse:collapse}}th{{text-align:left;font-family:'DM Mono',monospace;font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:var(--muted);font-weight:400;padding:8px 10px;border-bottom:1px solid var(--line)}}
td{{vertical-align:top;padding:14px 10px;border-bottom:1px solid var(--line);font-size:14px}}
td.tc{{width:110px;font-family:'DM Mono',monospace;font-size:12px}}td.tc img{{width:96px;border-radius:8px;display:block;margin-bottom:6px}}td.tc b{{display:block;color:var(--accent);font-weight:400}}
.said{{font-weight:600;font-size:16px;margin:0}}mark{{background:none;color:var(--accent)}}.why{{color:var(--muted);font-size:13px;margin:.4em 0 0}}
small,.dim{{color:var(--muted)}}
.next{{margin-top:28px;padding:18px;border-radius:14px;background:var(--panel)}}
h2.sub{{font-weight:900;letter-spacing:-.03em;font-size:28px;margin:40px 0 14px}}
.fxgrid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:12px}}
.fx{{display:grid;grid-template-columns:90px 1fr;gap:12px;padding:10px;border:1px solid var(--line);border-radius:12px;background:var(--panel);min-width:0}}
.fx img{{width:90px;border-radius:8px;display:block}}.fx .said{{font-size:15px}}
@media (max-width:820px){{thead{{display:none}}tr{{display:grid;grid-template-columns:110px 1fr;border-bottom:1px solid var(--line);padding:12px 0}}td{{border:0;padding:4px 8px}}td.tc{{grid-row:span 5}}
td:nth-child(3)::before{{content:"Cuts & pacing";}}td:nth-child(4)::before{{content:"Tekst-overlays";}}td:nth-child(5)::before{{content:"B-roll & visueel";}}td:nth-child(6)::before{{content:"Audio FX";}}
td:nth-child(n+3)::before{{display:block;font-family:'DM Mono',monospace;font-size:10px;letter-spacing:.1em;text-transform:uppercase;color:var(--muted)}}}}
</style><main>
<div class="k">Tijdlijn &amp; montage-instructieblad · nog niet gerenderd</div>
<h1>{html.escape(sb.get('title', 'Video'))}</h1>
<div class="sum k"><span>Stijl: {html.escape(sb.get('style', 'grip'))}</span><span>Lengte: {total:.1f}s</span>
<span>{n_vis} effecten · gem. elke {total / max(1, n_vis):.1f}s iets nieuws</span><span>{len(zooms)} zooms</span></div>
<table><thead><tr><th>Tijdstip</th><th>Wat je zegt</th><th>Cuts &amp; pacing</th><th>Tekst-overlays (keywords)</th><th>B-roll &amp; visuele effecten</th><th>Audio FX</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table>
<h2 class="sub">Alle effecten op volgorde ({len(fx)})</h2>
<div class="fxgrid">{''.join(fxrows)}</div>
<div class="next"><div class="k">Aanpassen?</div><p>Zeg het in één zin, bijvoorbeeld: “maak het moody”, “strakker knippen”, “grotere ondertitels”, “meer achtergronden” of “andere hook”.</p></div>
</main>"""
    out = os.path.join(a.project, "storyboard.html")
    open(out, "w").write(page)
    print("Klaar:", out)


def cmd_keuzemenu(a):
    """voorstel.json -> keuzemenu.html: per zin de voorgestelde effecten als aanklikbare kaartjes (Artifact met db).
    Wes klikt, ik lees de keuzes terug uit het db-document keuzes/<project>."""
    v = json.load(open(os.path.join(a.project, "voorstel.json")))
    thumbs = os.path.join(HERE, "kennis", "menu", "thumbs")

    def b64(path, w):
        tmp = os.path.join(a.project, ".km.jpg")
        run(["ffmpeg", "-y", "-v", "error", "-i", path, "-vf", f"scale={w}:-2", "-q:v", "6", tmp])
        out = "data:image/jpeg;base64," + base64.b64encode(open(tmp, "rb").read()).decode()
        os.remove(tmp)
        return out
    for blok in v.get("groepen", []) + v.get("momenten", []):
        if blok.get("still"):
            sp = os.path.join(a.project, blok["still"])
            blok["still"] = b64(sp, 200) if os.path.exists(sp) else None
        for o in blok.get("opties", []):
            img = o.get("img")
            if img and os.path.exists(os.path.join(a.project, img)):
                o["img"] = b64(os.path.join(a.project, img), 420 if o.get("wide") else 120)
            elif o.get("code") and os.path.exists(os.path.join(thumbs, o["code"] + ".jpg")):
                o["img"] = "data:image/jpeg;base64," + base64.b64encode(open(os.path.join(thumbs, o["code"] + ".jpg"), "rb").read()).decode()
            else:
                o.pop("img", None)
    page = open(os.path.join(HERE, "kennis", "menu", "keuzemenu.html")).read()
    data = json.dumps(v, ensure_ascii=False).replace("</", "<\\/")
    out = os.path.join(a.project, "keuzemenu.html")
    open(out, "w").write(page.replace("/*__DATA__*/", data))
    print("Klaar:", out, f"({os.path.getsize(out) // 1024} KB)")


def cmd_render(a):
    out = a.out or os.path.join(a.project, "final.mp4")
    extra = ["--draft"] if a.draft else []
    run(["node", os.path.join(STUDIO, "render.mjs"), os.path.abspath(a.project), os.path.abspath(out), *extra], cwd=STUDIO)
    if not a.draft:
        register_project(a.project)
        print("Beelden en iconen geregistreerd in kennis/gebruikte-beelden.json")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("prepare"); c.add_argument("input"); c.add_argument("project")
    c.add_argument("--mirror", action="store_true", help="beeld spiegelen (standaard uit; alleen op verzoek)")
    c.add_argument("--gap", type=float, default=0.06, help="pauzes langer dan dit (s) worden geknipt; kleiner = strakker")
    c.add_argument("--tempo", type=float, default=1.1, help="hele video sneller (toonhoogte gelijk); 1 = origineel tempo")
    c.add_argument("--keep-pauses", action="store_true", help="niets wegknippen (poses, muziekmomenten)")
    c.add_argument("--keep-fillers", action="store_true", help="vulwoorden (eh, uhm) en dubbele woorden laten staan")
    c.add_argument("--no-stab", action="store_true", help="geen beeldstabilisatie")
    c.add_argument("--hold", help="stukken uit de ruwe video die heel moeten blijven (acties zonder praten), bv. 0.6-1.2,8.6-10.8")
    c.add_argument("--model", default="medium", help="Whisper-model: medium (standaard, nauwkeurig) of small (sneller)")
    c.add_argument("--no-voice", action="store_true", help="stem niet opschonen (ruis/s-klanken/compressor)")
    c.add_argument("--lang", default="nl"); c.set_defaults(fn=cmd_prepare)
    c = sub.add_parser("speedup", help="pauzes eruit + lange stille stukken versneld (kookvideo's)")
    c.add_argument("project"); c.add_argument("--factor", type=float, default=3.0)
    c.add_argument("--min-gap", type=float, default=1.5, help="stiltes langer dan dit worden versneld i.p.v. geknipt")
    c.add_argument("--volume", type=float, default=0.35, help="volume van versnelde stukken")
    c.set_defaults(fn=cmd_speedup)
    c = sub.add_parser("layout", help="gezicht volgen voor automatische plaatsing"); c.add_argument("project"); c.set_defaults(fn=cmd_layout)
    c = sub.add_parser("beats", help="beat van de muziek vinden"); c.add_argument("project"); c.set_defaults(fn=cmd_beats)
    c = sub.add_parser("combine", help="takes achter elkaar tot één project")
    c.add_argument("project"); c.add_argument("takes", nargs="+"); c.set_defaults(fn=cmd_combine)
    c = sub.add_parser("fixwords", help="tekst van words.json verbeteren")
    c.add_argument("project"); c.add_argument("text"); c.set_defaults(fn=cmd_fixwords)
    c = sub.add_parser("drop", help="stuk uit cut.mp4 knippen (bv. een los woord)")
    c.add_argument("project"); c.add_argument("start", type=float); c.add_argument("end", type=float); c.set_defaults(fn=cmd_drop)
    c = sub.add_parser("tempo", help="hele video sneller zonder dat je stem anders klinkt")
    c.add_argument("project"); c.add_argument("factor", type=float); c.set_defaults(fn=cmd_tempo)
    c = sub.add_parser("retime", help="woordtijden strak op de stem leggen"); c.add_argument("project"); c.set_defaults(fn=cmd_retime)
    c = sub.add_parser("assets"); c.add_argument("project"); c.set_defaults(fn=cmd_assets)
    c = sub.add_parser("person"); c.add_argument("project")
    c.add_argument("--model", default="isnet-general-use", help="isnet-general-use (standaard), birefnet-general-lite (beste, traag), u2net_human_seg (snel)"); c.set_defaults(fn=cmd_person)
    c = sub.add_parser("mini", help="eigen foto's -> uitgeknipte figuurtjes (assets/mini_*.png)"); c.add_argument("project"); c.add_argument("fotos", nargs="+"); c.add_argument("--zwartwit", action="store_true"); c.set_defaults(fn=cmd_mini)
    c = sub.add_parser("hashtags", help="hashtags/trefwoorden normaliseren (accenten, spaties)"); c.add_argument("tags", nargs="+"); c.set_defaults(fn=cmd_hashtags)
    c = sub.add_parser("scriptcheck", help="gesproken tekst vs scriptbank"); c.add_argument("project"); c.add_argument("serie"); c.add_argument("dag", type=int); c.set_defaults(fn=cmd_scriptcheck)
    c = sub.add_parser("voorraadcheck", help="gesproken tekst vs script in scripts/voorraad.md (bv. K4)"); c.add_argument("project"); c.add_argument("code"); c.set_defaults(fn=cmd_voorraadcheck)
    c = sub.add_parser("hookfirst", help="hoogtepunt naar het begin knippen (koude opening)"); c.add_argument("project"); c.add_argument("start", type=float); c.add_argument("end", type=float); c.set_defaults(fn=cmd_hookfirst)
    c = sub.add_parser("hookcheck", help="hooks in de scriptbank max 5 woorden"); c.add_argument("files", nargs="*"); c.set_defaults(fn=cmd_hookcheck)
    c = sub.add_parser("cover", help="coverbeeld voor het profiel"); c.add_argument("project"); c.add_argument("--title", required=True); c.add_argument("--sub"); c.add_argument("--font"); c.add_argument("--zwartwit", action="store_true"); c.add_argument("--at", type=float, help="tijd in ruw.mp4"); c.set_defaults(fn=cmd_cover)
    c = sub.add_parser("facelock", help="virtuele camera die je gezicht rustig volgt (wandel/uit de hand)"); c.add_argument("project"); c.add_argument("--zoom", type=float, default=1.18); c.add_argument("--smooth", type=float, default=1.2); c.add_argument("--x", type=float, default=540); c.add_argument("--y", type=float, default=760); c.set_defaults(fn=cmd_facelock)
    c = sub.add_parser("storyboard"); c.add_argument("project"); c.set_defaults(fn=cmd_storyboard)
    c = sub.add_parser("keuzemenu", help="voorstel.json -> aanklikbaar keuzemenu (keuzemenu.html)"); c.add_argument("project"); c.set_defaults(fn=cmd_keuzemenu)
    c = sub.add_parser("render"); c.add_argument("project"); c.add_argument("--out")
    c.add_argument("--draft", action="store_true"); c.set_defaults(fn=cmd_render)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
