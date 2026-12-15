import json, os, subprocess, tempfile, time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from .providers import check, Quota, redact

IST = timezone(timedelta(hours=5, minutes=30))


def now():
    return datetime.now(IST).isoformat(timespec="seconds")


def settings():
    c = json.loads(Path("config/settings.json").read_text())
    for key, lo, hi in [
        ("daily", 1, 2),
        ("monthly", 1, 62),
        ("images", 8, 12),
        ("api_daily", 1, 100),
        ("api_monthly", 1, 3100),
        ("retention", 1, 5),
        ("pitch", 1, 99),
        ("rate", 110, 200),
        ("volume", 0.2, 2),
    ]:
        check(
            type(c[key]) in ([int, float] if key == "volume" else [int])
            and lo <= c[key] <= hi,
            "Invalid " + key,
        )
    check(
        c["voice"] in ["female", "male"]
        and c["provider"] in ["cloudflare", "hf-library"]
        and c["categories"]
        and all(type(c[k]) == bool for k in ["approval", "music", "subtitles"]),
        "Invalid configuration",
    )
    return c


def git(*args, env=None):
    return subprocess.check_output(
        ["git", *args], env=env, text=True, timeout=50
    ).strip()


DB = Path("data/history.json")
REF = "refs/heads/studio-state"


def sync():
    refs = git("ls-remote", "origin", REF)
    if refs:
        git("fetch", "--depth=1", "origin", REF)
        DB.write_text(git("show", "FETCH_HEAD:data/history.json"))
        Path(".parent").write_text(git("rev-parse", "FETCH_HEAD"))
    else:
        Path(".parent").write_text("")


def persist(db):
    text = json.dumps(db, ensure_ascii=False, separators=(",", ":"))
    check(text == redact(text), "Secret in metadata")
    DB.with_suffix(".tmp").write_text(text)
    DB.with_suffix(".tmp").replace(DB)
    if os.getenv("STUDIO_SYNC") != "true":
        return
    parent = Path(".parent").read_text().strip()
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=tmp + "/index")
        git("add", "-f", str(DB), env=env)
        tree = git("write-tree", env=env)
        rev = git(
            "commit-tree",
            tree,
            *(["-p", parent] if parent else []),
            "-m",
            "Studio status",
            env=env
        )
        git("push", "origin", rev + ":" + REF)
        Path(".parent").write_text(rev)


class Ledger:
    def __init__(self, c):
        self.db = json.loads(DB.read_text())
        self.c = c
        self.jobs = self.db["jobs"]
        self.started = time.monotonic()

    def save(self, status, reason=""):
        j = self.job
        j.update(
            status=status,
            updated=now(),
            reason=redact(reason),
            runtime_s=int(time.monotonic() - self.started),
        )
        if status == "PUBLISHED":
            j["published"] = now()
        print(
            json.dumps(dict(job=j["id"], status=status, reason=j["reason"])), flush=True
        )
        persist(self.db)

    def limit(self, api=False):
        day = now()[:10]
        for length, key in [(10, "daily"), (7, "monthly")]:
            prefix = day[:length]
            used = (
                sum(v for k, v in self.db["requests"].items() if k.startswith(prefix))
                if api
                else sum(
                    j.get("reserved", False)
                    for j in self.jobs
                    if j["created"].startswith(prefix)
                )
            )
            if used >= self.c[("api_" if api else "") + key]:
                raise Quota(key + " " + ("API" if api else "video") + " limit reached")

    def charge(self):
        self.limit(True)
        day = now()[:10]
        counts = self.db["requests"]
        counts[day] = counts.get(day, 0) + 1
        persist(self.db)


def dashboard():
    db = json.loads(DB.read_text())
    c = settings()
    keys = "id created updated status reason title published link bytes runtime_s facebook rendered mode cover".split()
    public = [{k: j[k] for k in keys if k in j} for j in db["jobs"][-100:]]
    Path("dashboard/status.json").write_text(
        json.dumps(
            dict(
                jobs=public,
                requests=db["requests"],
                daily=c["daily"],
                scheduled=os.getenv("SCHEDULE_ENABLED") == "true"
                and os.getenv("EMERGENCY_STOP") != "true",
                automatic=os.getenv("AUTO_PUBLISH") == "true"
                and not c["approval"]
                and os.getenv("META_CONFIRMED") == "true",
                provider=c["provider"],
                api_daily=c["api_daily"],
                updated=now(),
                repo=os.getenv("GITHUB_REPOSITORY", "rizuakhan12-creator/Video-"),
            )
        )
    )


if __name__ == "__main__":
    sync()
    dashboard()
