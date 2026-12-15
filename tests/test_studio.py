from pathlib import Path
import json, shutil
from unittest.mock import Mock
import pytest, requests, yaml
from app import media, facebook, state, providers as ai, main
from app.demo import demo


@pytest.fixture
def studio(monkeypatch, tmp_path):
    for folder in ("data", "config"):
        shutil.copytree(folder, tmp_path / folder)
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("STUDIO_SYNC", raising=False)
    monkeypatch.setenv("GITHUB_RUN_ID", "999")
    monkeypatch.setenv("MODE", "test")
    monkeypatch.setenv("SECONDS_VIDEO", "15")
    return tmp_path


def test_config(studio):
    c = state.settings()
    c["daily"] = 50
    Path("config/settings.json").write_text(json.dumps(c))
    with pytest.raises(media.Stop):
        state.settings()


def test_workflows():
    for f in Path(".github").rglob("*.yml"):
        assert yaml.safe_load(f.read_text())


def test_plan():
    p = demo(60)
    for s in p["scenes"]:
        s["description"] = "lake"
    ai.validate_plan(p, 60, 8)
    p["scenes"][1]["prompt"] = p["scenes"][0]["prompt"]
    with pytest.raises(media.Stop):
        ai.validate_plan(p, 60, 8)
    p["narration"] = ["English"]
    with pytest.raises(media.Stop):
        ai.validate_plan(p, 60, 8)


def test_quota(studio):
    ledger = state.Ledger(state.settings())
    ledger.c["api_daily"] = 1
    ledger.charge()
    with pytest.raises(ai.Quota):
        ledger.charge()
    ledger.jobs.extend([dict(reserved=True, created=state.now())] * 2)
    with pytest.raises(ai.Quota):
        ledger.limit()


def test_redaction(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "dummykey")
    assert "dummykey" not in ai.redact("error dummykey")


def test_network(monkeypatch):
    req = Mock(return_value=Mock(status_code=429, json=lambda: {}))
    monkeypatch.setattr(requests, "request", req)
    with pytest.raises(ai.Quota):
        ai.request("GET", "https://example.org", retry=True)
    assert req.call_count == 1
    req.return_value = Mock(status_code=400, json=lambda: {"error": {"code": 190}})
    with pytest.raises(media.Stop, match="Expired"):
        ai.request("GET", "https://example.org")


def test_duplicate():
    image = media.landscape(0)
    assert ai.fingerprint(image) == ai.fingerprint(image.copy())
    assert ai.fingerprint(image) != ai.fingerprint(media.landscape(2))


def test_caption(studio):
    media.subtitles(studio, [(0, 2.3, "प्रकृति और क्षितिज")])
    assert "क्षितिज" in Path("hi.ass").read_text()
    assert "00:00:02,300" in Path("hi.srt").read_text()
    with pytest.raises(media.Stop):
        media.subtitles(studio, [(0, 2, "{bad}")])


def test_facebook(studio, monkeypatch):
    monkeypatch.setenv("FACEBOOK_PAGE_ACCESS_TOKEN", "fake")
    monkeypatch.setenv("FACEBOOK_PAGE_ID", "1234")

    def response(**kw):
        return Mock(json=lambda: kw)

    me = response(id="1234")
    done = response(
        status={
            "publishing_phase": {"publish_status": "published", "status": "completed"}
        }
    )
    req = Mock(
        side_effect=[
            me,
            response(
                video_id="567",
                upload_url="https://rupload.facebook.com/video-upload/567",
            ),
            response(success=True),
            media.Stop("Network error or timeout"),
            done,
            me,
            done,
        ]
    )
    monkeypatch.setattr(facebook, "request", req)
    job = {}
    steps = []
    facebook.publish(job, state.DB, "example", steps.append)
    assert steps[-1] == "PUBLISHED" and job["video_id"] == "567"
    facebook.publish(job, state.DB, "", steps.append)
    assert sum(c.args[0] == "POST" for c in req.call_args_list) == 3


def test_unconfirmed(studio, monkeypatch):
    monkeypatch.setenv("FACEBOOK_PAGE_ACCESS_TOKEN", "fake")
    monkeypatch.setenv("FACEBOOK_PAGE_ID", "1234")
    monkeypatch.setattr(facebook.time, "sleep", lambda _: None)
    monkeypatch.setattr(
        facebook,
        "request",
        lambda *a, **kw: Mock(
            json=lambda: {"id": "1234", "status": {"video_status": "ready"}}
        ),
    )
    saved = []
    with pytest.raises(media.Stop, match="unconfirmed"):
        facebook.publish({"video_id": "12"}, state.DB, "", saved.append)
    assert not saved


def test_render(studio):
    assert main.main() == 0
    v = Path("output/reel.mp4")
    info = media.probe(v)
    assert info["streams"][1]["codec_name"] == "aac"
    assert abs(float(info["format"]["duration"]) - 15) < 0.05
    with pytest.raises(media.Stop):
        media.validate(v, 60)
    with pytest.raises(media.Stop):
        main.main()
    assert "PREVIEW" in state.DB.read_text()


def test_off_by_default(studio, monkeypatch):
    monkeypatch.setenv("MODE", "automatic")
    monkeypatch.delenv("FREE_ONLY_CONFIRMED", raising=False)
    assert main.main() == 1
    assert "FAILED" in state.DB.read_text()


def test_state_roundtrip(studio, monkeypatch):
    import subprocess

    remote = studio / "remote.git"
    subprocess.run(["git", "init", "--bare", str(remote)], check=True)
    state.git("init", "-b", "main")
    state.git("config", "user.name", "test")
    state.git("config", "user.email", "test@example.org")
    state.git("remote", "add", "origin", str(remote))
    monkeypatch.setenv("STUDIO_SYNC", "true")
    state.sync()
    state.persist({"jobs": [{"id": "one"}]})
    state.persist({"jobs": [{"id": "two"}]})
    state.DB.write_text("{}")
    state.sync()
    assert json.loads(state.DB.read_text())["jobs"][0]["id"] == "two"
    assert (
        state.git("ls-tree", "-r", "--name-only", "FETCH_HEAD") == "data/history.json"
    )


def test_length(studio):
    for seconds in (15, 30, 60):
        result = media.narrate(
            demo(seconds)["narration"], seconds, state.settings(), studio, studio
        )
        assert -1.1 <= result <= -1
        assert (
            float(media.probe(studio / "speech.wav")["format"]["duration"]) / (-result)
            <= seconds
        )


def test_artifact_tampering(studio):
    ledger = state.Ledger(state.settings())
    ledger.job = dict(
        status="AWAITING_APPROVAL", mode="generate-only", sha="abc", plan="abc"
    )
    (studio / "plan.json").write_text("{}")
    (studio / "reel.mp4").write_bytes(b"tampered")
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("META_CONFIRMED", "true")
        with pytest.raises(media.Stop, match="Artifact mismatch"):
            main.approve(ledger, studio, "publish-approved-video")
