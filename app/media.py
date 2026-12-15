import subprocess as sp, json, math, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont


class Stop(Exception):
    pass


def check(ok, reason):
    if not ok:
        raise Stop(reason)


def probe(path):
    return json.loads(
        sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_streams",
                "-show_format",
                "-of",
                "json",
                path,
            ],
            timeout=30,
        )
    )


def validate(path, d):
    info = probe(path)
    v, a = info["streams"]
    check(
        (
            v["width"],
            v["height"],
            v["codec_name"],
            v["pix_fmt"],
            v["avg_frame_rate"],
            a["codec_name"],
        )
        == (1080, 1920, "h264", "yuv420p", "30/1", "aac"),
        "Stream mismatch",
    )
    check(
        int(v["nb_frames"]) == 30 * d
        and all(abs(float(i["duration"]) - d) < 0.08 for i in [v, a, info["format"]])
        and 10000 < path.stat().st_size < 60000000,
        "Duration or size mismatch",
    )
    sp.run(
        ["ffmpeg", "-v", "error", "-xerror", "-i", path, "-f", "null", "-"],
        check=True,
        timeout=300,
    )


def clock(t, ass):
    n = 100 if ass else 1000
    s, f = divmod(round(n * t), n)
    return f"0:00:{s:02}.{f:02}" if ass else f"00:00:{s:02},{f:03}"


HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Hindi,Noto Sans Devanagari,74,&H00FFFFFF,&H00FFFFFF,&H00140E08,&H80000000,-1,0,0,0,100,100,0,0,1,5,3,2,100,145,400,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""


def subtitles(out, cues):
    font = ImageFont.truetype(
        sp.check_output(
            ["fc-match", "-f", "%{file}", "Noto Sans Devanagari:style=Bold"]
        ).decode(),
        60,
    )
    ass, srt = HEADER, ""
    for i, (start, end, line) in enumerate(cues, 1):
        check(not set("{}\\\n\r") & set(line), "Unsafe subtitle")
        words = line.split()

        def split(k):
            return [" ".join(words[:k]), " ".join(words[k:])]

        lines = min(
            (split(k) for k in range(1, len(words) + 1)),
            key=lambda pair: max(map(font.getlength, pair)),
        )
        check(max(map(font.getlength, lines)) < 795, "Phrase too wide")
        txt = line if font.getlength(line) < 795 else "\n".join(lines)
        srt += f"{i}\n{clock(start,False)} --> {clock(end,False)}\n{txt}\n\n"
        ass += (
            f"Dialogue: 0,{clock(start,True)},{clock(end,True)},Hindi,,0,0,0,,"
            + txt.replace("\n", r"\N")
            + "\n"
        )
    (out / "hi.srt").write_text(srt)
    (out / "hi.ass").write_text(ass)


def wav(path, data, hz):
    with wave.open(str(path), "wb") as w:
        w.setparams((1, 2, hz, 0, "NONE", "NONE"))
        w.writeframes(np.clip(data, -32767, 32767).astype("<i2").tobytes())


def narrate(lines, d, c, out, tmp):
    chunks = []
    for line in lines:
        path = tmp / "line.wav"
        sp.run(
            [
                "espeak-ng",
                "-v",
                "hi+" + ("f3" if c["voice"] == "female" else "m3"),
                "-s",
                str(c["rate"]),
                "-p",
                str(c["pitch"]),
                "-w",
                path,
                "--stdin",
            ],
            input=line.encode(),
            timeout=20,
            check=True,
        )
        with wave.open(str(path)) as w:
            hz = w.getframerate()
            chunks.append(np.frombuffer(w.readframes(w.getnframes()), "<i2"))
    wav(tmp / "raw.wav", np.concatenate(chunks), hz)
    duration = float(probe(tmp / "raw.wav")["format"]["duration"])
    speed = max(1, duration / (d - 0.65))
    if speed > 1.1 or duration < d * 0.70 or len(chunks[0]) / hz / speed > 3.0:
        return duration
    gap = int((d * hz * speed - sum(map(len, chunks)) - 0.25 * hz) / (len(chunks) - 1))
    samples = []
    t = 0
    cues = []
    for i, (line, chunk) in enumerate(zip(lines, chunks)):
        if i:
            samples.append(np.zeros(gap))
            t += gap
        samples.append(chunk)
        cues.append((t / hz / speed, (t + len(chunk)) / hz / speed, line))
        t += len(chunk)
    subtitles(out, cues)
    wav(tmp / "speech.wav", np.concatenate(samples), hz)
    return -speed


def music_source(c):
    track = Path("assets/music/ambient.wav")
    if not c["music"]:
        return {"type": "speech only"}
    if not track.exists():
        return {"type": "original procedural pad"}
    meta = json.loads(track.with_suffix(".json").read_text())
    check(
        meta.get("license") in ("CC0", "Original")
        and meta.get("attribution")
        and meta.get("source"),
        "Missing music rights",
    )
    return meta


def score(tmp, d, c):
    if c["music"] and Path("assets/music/ambient.wav").exists():
        music_source(c)
        sp.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-stream_loop",
                "-1",
                "-i",
                "assets/music/ambient.wav",
                "-t",
                str(d),
                "-af",
                "loudnorm=I=-30:TP=-4:LRA=9",
                "-ar",
                "24000",
                "-ac",
                "1",
                tmp / "pad.wav",
            ],
            check=True,
            timeout=90,
        )
        return
    t = np.arange(d * 24000) / 24000
    y = np.zeros_like(t)
    for i, f in enumerate([146.83, 220, 277.18, 329.63, 440, 554.36]):
        y += (
            1050
            / (1 + i * 0.3)
            * np.sin(2 * np.pi * f * t + 0.25 * np.sin(t))
            * np.sin(0.29 * t + i) ** 2
        )
    wav(tmp / "pad.wav", y if c["music"] else y * 0, 24000)


def landscape(index):
    rng = np.random.default_rng(78 + index)
    y, x = np.mgrid[:1024, :576]
    sun = 145 + index * 59 % 320
    r = np.hypot(x - sun, y - 340)
    sky = np.stack([26 + 0.25 * y, 26 + 0.19 * y, 68 + 0.12 * y], 2) + np.exp(
        -r[:, :, None] / 105
    ) * [180, 95, 55]
    sky[r < 54] = [255, 239, 185]
    for layer in range(6):
        peaks = np.interp(x[0], np.linspace(0, 575, 18), rng.random(18) * 115)
        ridge = (
            430
            + layer * 60
            - peaks
            + 92 * np.cos((x - 290) / 110)
            + rng.normal(0, 2, x.shape)
        )
        mask = y > ridge
        sky[mask] = np.array([118, 96, 138]) - layer * np.array([21, 12, 17])
    for row in range(735, 1024):
        sky[row] = np.roll(sky[1469 - row], int(rng.normal(0, 7)), axis=0) * 0.74 + [
            4,
            7,
            19,
        ]
    sky += rng.normal(0, 2, (1024, 576, 1))
    return Image.fromarray(sky.clip(0, 255).astype("uint8")).resize((1080, 1920))


def frame(img, u, m):
    w, h = img.size
    z = 0.91 + 0.065 * (u if m in ["pull", "left", "up"] else 1 - u)
    x = (w - w * z) * (u if m == "right" else 1 - u if m == "left" else 0.5)
    y = (h - h * z) * (u if m == "down" else 1 - u if m == "up" else 0.5)
    return img.resize(
        (1080, 1920), Image.Resampling.BILINEAR, (x, y, x + w * z, y + h * z)
    )


def render(images, plan, d, c, out, tmp, speed):
    score(tmp, d, c)
    audio = f"[1:a]atempo={speed},loudnorm=I=-17:TP=-2:LRA=9,volume={c['volume']},apad,atrim=duration={d},asplit[voice][key];[2:a]afade=in:d=2,afade=out:st={d-3}:d=3[pad];[pad][key]sidechaincompress=threshold=0.02:ratio=5:release=400[bed];[voice][bed]amix=normalize=0:duration=first,loudnorm=I=-16:TP=-1.5:LRA=10[mix]"
    movie = out / "reel.mp4"
    video = "ass=hi.ass:shaping=complex" if c["subtitles"] else "null"
    cmd = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        "1080x1920",
        "-framerate",
        "30",
        "-i",
        "-",
        "-i",
        (tmp / "speech.wav").resolve(),
        "-i",
        (tmp / "pad.wav").resolve(),
        "-filter_complex",
        audio,
        "-map",
        "0:v",
        "-map",
        "[mix]",
        "-vf",
        video,
        "-c:v",
        "libx264",
        "-threads",
        "3",
        "-preset",
        "veryfast",
        "-b:v",
        "5M",
        "-maxrate",
        "6M",
        "-bufsize",
        "10M",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-ar",
        "48000",
        "-b:a",
        "160k",
        "-t",
        str(d),
        "-movflags",
        "+faststart",
        "reel.mp4",
    ]
    images[0].resize((270, 480)).save(out / "cover.jpg")
    with sp.Popen(cmd, cwd=out, stdin=sp.PIPE) as p:
        try:
            for n in range(30 * d):
                i, u = divmod(n * len(images) / (30 * d), 1)
                i = int(i)
                pic = frame(images[i], u, plan["scenes"][i]["motion"])
                fade = u * 30 * d / len(images) / 14
                if i and fade < 1:
                    pic = Image.blend(last, pic, fade * fade * (3 - 2 * fade))
                if (n + 1) * len(images) // (30 * d) > i:
                    last = pic.copy()
                draw = ImageDraw.Draw(pic, "RGBA")
                for j in range(42):
                    x = (j * 193 + 27 * math.sin(n / 70 + j)) % 1080
                    y = (j * 557 - n * (0.45 + j % 4 * 0.15)) % 1920
                    draw.ellipse(
                        (x, y, x + 4, y + 4),
                        (255, 225, 156, round(65 + 55 * math.sin(j + n / 27))),
                    )
                for j in range(8):
                    y = 895 + j * 24 + 26 * math.sin(n / 64 + j * 0.3)
                    draw.ellipse(
                        (-200 + int(130 * math.sin(n / 130)), y, 1100, y + 125),
                        (255, 225, 193, 3),
                    )
                if "water" in plan["scenes"][i]["prompt"].lower():
                    for j in range(22):
                        x = 500 + 175 * math.sin(j * 48 + n / 65)
                        y = 1410 + j * 16 + 4 * math.sin(j + n / 10)
                        draw.line((x, y, x + 42, y), fill=(250, 220, 160, 31), width=2)
                p.stdin.write(pic.tobytes())
        finally:
            p.stdin.close()
        check(p.wait() == 0, "Encoding failed")
