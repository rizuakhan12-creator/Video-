import os, sys, time, json, shutil, tempfile
from datetime import datetime, timedelta
from pathlib import Path
from . import media, providers as ai, facebook
from .demo import demo
from .state import Ledger, settings, now
from .media import check, Stop
from .providers import Quota, digest, DISCLOSURE


def packet(out):
    return digest((out / "reel.mp4").read_bytes()), digest(
        (out / "plan.json").read_bytes()
    )


def build(ledger, out, d, mode):
    c = ledger.c
    j = ledger.job
    if mode == "dry-run":
        check(
            all(
                shutil.which(x) for x in ["ffmpeg", "ffprobe", "espeak-ng", "fc-match"]
            ),
            "Missing binaries",
        )
        ledger.save("DRY_RUN")
        return
    test = mode == "test"
    if not test:
        check(
            os.getenv("FREE_ONLY_CONFIRMED") == "true",
            "Verify free-only accounts first",
        )
        if mode == "automatic" and ledger.db.get("provider_hold"):
            raise Quota("Provider paused. Verify quota and run generate-only")
        ledger.limit()
        j["reserved"] = True
        if c["provider"] == "cloudflare":
            ai.Cloudflare(ledger.charge)
        else:
            ai.HubLibrary(ledger.charge)
    ledger.save("GENERATING")
    out.mkdir(exist_ok=False)
    feedback = ""
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        previous = ledger.jobs[:-1]
        for attempt in range(3):
            try:
                p = (
                    demo(d)
                    if test
                    else ai.generate(
                        c,
                        d,
                        os.getenv("TOPIC", "")[:240],
                        ledger.charge,
                        feedback,
                        [x.get("title") for x in previous[-20:]],
                    )
                )
                p["disclosure"] = DISCLOSURE
                prints = ai.fingerprints(p)
                check(
                    test
                    or not any(
                        set(prints).intersection(x.get("prints", [])) for x in previous
                    ),
                    "Repeated content",
                )
                speed = media.narrate(p["narration"], d, c, out, tmp)
                if speed < 0:
                    break
                feedback = f"Measured {speed:.1f}s. Adjust word lengths, count and hook for {d}s"
            except Stop as e:
                if isinstance(e, Quota) or str(e) not in [
                    "Phrase too wide",
                    "Repeated content",
                    "Malformed script",
                    "Invalid Hindi phrases",
                    "Script length",
                    "Invalid scene",
                    "Invalid Hindi metadata",
                    "Duplicate or missing scenes",
                    "Invalid hashtags",
                ]:
                    raise
                feedback = str(e)
        else:
            raise Stop("Script or narration did not fit")
        j.update(title=p["title"], prints=[] if test else prints)
        ledger.save("GENERATING")
        if test:
            pictures = [media.landscape(i) for i in range(len(p["scenes"]))]
        else:
            pictures, j["visuals"] = ai.images(c, p, tmp, ledger.charge, previous)
        p["production"] = {
            "script": "demo" if test else ai.MODEL,
            "audio": media.music_source(c),
            "voice": "eSpeak NG hi " + c["voice"],
            "animation": "simulated camera movement",
        }
        (out / "plan.json").write_text(json.dumps(p, ensure_ascii=False, indent=2))
        ledger.save("RENDERING")
        media.render(pictures, p, d, c, out, tmp, -speed)
        ledger.save("VALIDATING")
        media.validate(out / "reel.mp4", d)
        j["sha"], j["plan"] = packet(out)
        if os.getenv("PUBLIC_COVERS") == "true":
            import base64

            j["cover"] = base64.b64encode((out / "cover.jpg").read_bytes()).decode()
            for old in ledger.jobs[:-12]:
                old.pop("cover", None)
        j.update(rendered=now(), bytes=sum(x.stat().st_size for x in out.iterdir()))
        if mode == "generate-only":
            ledger.db.pop("provider_hold", None)
        ledger.save(
            "AWAITING_APPROVAL" if mode in ["generate-only", "automatic"] else "PREVIEW"
        )


def approve(ledger, out, action):
    j = ledger.job
    check(j["status"] not in ["REJECTED", "PUBLISHED", "PREVIEW"], "Closed job")
    if action == "reject":
        check(not j.get("attempted"), "Upload already initiated")
        ledger.save("REJECTED")
        return
    check(j["mode"] in ["generate-only", "automatic"] and "sha" in j, "Not publishable")
    if action == "auto":
        if ledger.c["approval"] or os.getenv("AUTO_PUBLISH") != "true":
            return
        check(
            j["mode"] == "automatic" and j["id"] == os.getenv("GITHUB_RUN_ID"),
            "Wrong auto job",
        )
    else:
        check(action == "publish-approved-video", "Approval required")
    check(
        os.getenv("META_CONFIRMED") == "true", "Verify permissions and public sharing"
    )
    if not j.get("video_id"):
        check(not j.get("attempted"), "Ambiguous initialization. Check Page")
        cutoff = (datetime.fromisoformat(now()) - timedelta(days=1)).isoformat(
            timespec="seconds"
        )
        check(
            sum(x.get("upload_started", "") >= cutoff for x in ledger.jobs) < 30,
            "Meta rolling upload cap",
        )
        check(packet(out) == (j["sha"], j["plan"]), "Artifact mismatch")
        media.validate(out / "reel.mp4", j["seconds"])
        check(
            not any(
                x is not j and x.get("sha") == j["sha"] and x.get("attempted")
                for x in ledger.jobs
            ),
            "Duplicate upload",
        )
        p = json.loads((out / "plan.json").read_text())
        j["upload_started"] = now()
        desc = p["caption"] + "\n\n" + DISCLOSURE + "\n\n" + " ".join(p["hashtags"])
    else:
        desc = ""
    facebook.publish(j, out / "reel.mp4", desc, ledger.save)


def main():
    check(os.getenv("EMERGENCY_STOP", "false") == "false", "Emergency stop")
    mode = os.getenv("MODE", "test")
    d = int(os.getenv("SECONDS_VIDEO", "60"))
    check(d in [15, 30, 60], "Invalid duration")
    ledger = Ledger(settings())
    for key in ["voice", "style"]:
        if os.getenv(key.upper()):
            ledger.c[key] = os.getenv(key.upper())[:100]
    check(ledger.c["voice"] in ["male", "female"], "Invalid voice")
    out = Path("output")
    key = os.getenv("JOB_ID") or os.getenv("GITHUB_RUN_ID") or str(time.time_ns())
    job = next((j for j in ledger.jobs if j["id"] == key), None)
    publish = mode in ("auto", "publish-approved-video", "reject")
    if publish:
        check(
            job
            and job["status"]
            in ["AWAITING_APPROVAL", "UPLOADING", "FAILED", "QUOTA_EXHAUSTED"],
            "No open job",
        )
    else:
        check(
            mode in ("dry-run", "test", "generate-only", "automatic", "preview-only")
            and not job,
            "Invalid mode or existing job",
        )
        job = dict(id=key, created=now(), mode=mode, seconds=d)
        ledger.jobs.append(job)
    ledger.job = job
    try:
        if publish:
            approve(ledger, out, mode)
        else:
            ledger.save("PENDING")
            build(ledger, out, d, mode)
    except Exception as e:
        if not publish and isinstance(e, Quota) and str(e).startswith("Provider"):
            ledger.db["provider_hold"] = True
        ledger.save(
            "QUOTA_EXHAUSTED" if isinstance(e, Quota) else "FAILED",
            str(e) if isinstance(e, Stop) else type(e).__name__,
        )
        return 1
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        print(
            ai.redact(str(e)) if isinstance(e, Stop) else type(e).__name__,
            file=sys.stderr,
        )
        sys.exit(1)
