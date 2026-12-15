"""Network boundaries. Never log response bodies or request objects."""

import os, base64, hashlib, io, time, json, re, random
from pathlib import Path
from PIL import Image, ImageOps
import requests
from .media import check, Stop


class Quota(Stop):
    pass


def digest(value):
    return hashlib.sha256(
        value if isinstance(value, bytes) else value.encode()
    ).hexdigest()


def secret(name):
    value = os.getenv(name)
    check(value, "Missing " + name)
    return value


def redact(message):
    for k, v in os.environ.items():
        if v and k.endswith(("_KEY", "_TOKEN", "PAGE_ID")):
            message = message.replace(v, "[redacted]")
    return message


def request(method, url, charge=lambda: None, retry=False, redirect=False, **kwargs):
    for i in range(3 if retry else 1):
        charge()
        try:
            r = requests.request(
                method, url, timeout=(10, 100), allow_redirects=False, **kwargs
            )
        except requests.RequestException:
            if retry and i < 2:
                time.sleep(2**i)
                continue
            raise Stop("Network error or timeout") from None
        if 200 <= r.status_code < 300 or (redirect and r.is_redirect):
            return r
        try:
            code = r.json().get("error", {}).get("code")
        except (ValueError, AttributeError):
            code = None
        if r.status_code in (402, 429) or code in [4, 17, 32, 613]:
            raise Quota("Provider quota or rate limit")
        if code == 190:
            raise Stop("Expired or invalid Page token")
        if retry and i < 2 and r.status_code >= 500:
            time.sleep(2**i)
            continue
        raise Stop("Provider HTTP " + str(r.status_code))


DISCLOSURE = "यह एक AI-निर्मित काल्पनिक दृश्य है।"
MODEL = "gemini-3.1-flash-lite"
FLUX = "black-forest-labs/FLUX.1-schnell"
MOTIONS = ["push", "pull", "left", "right", "up", "down"]


def validate_plan(p, d, count):
    def hindi(s):
        return (
            isinstance(s, str)
            and re.fullmatch(r"[\u0900-\u097F ,!।?…–.]+", s)
            and re.search("[क-ह]", s)
        )

    for key in ["title", "concept", "caption"]:
        check(hindi(p[key]) and len(p[key]) <= 300, "Invalid Hindi metadata")
    lines = p["narration"]
    check(
        isinstance(lines, list)
        and all(hindi(l) and len(l.split()) <= 10 for l in lines)
        and len(set(lines)) == len(lines),
        "Invalid Hindi phrases",
    )
    check(
        105 * d // 60 <= len(" ".join(lines).split()) <= round(125 * d / 60)
        and len(lines[0].split()) <= 6,
        "Script length",
    )
    tags = p["hashtags"]
    check(
        isinstance(tags, list)
        and 2 <= len(tags) <= 6
        and all(re.fullmatch("#[a-zA-Z0-9_\u0900-\u097f]{2,40}", t) for t in tags)
        and re.search("[a-zA-Z]", "".join(tags))
        and re.search("[क-ह]", "".join(tags)),
        "Invalid hashtags",
    )
    scenes = p["scenes"]
    check(
        len(scenes) == count and len({s["prompt"].lower() for s in scenes}) == count,
        "Duplicate or missing scenes",
    )
    for i, s in enumerate(scenes):
        check(
            10 < len(s["prompt"]) < 1550
            and s["motion"] in MOTIONS
            and s["description"]
            and (not i or scenes[i - 1]["motion"] != s["motion"]),
            "Invalid scene",
        )
    p["disclosure"] = DISCLOSURE
    return p


def fingerprints(p):
    return [
        digest(" ".join(s.lower().split()))
        for s in [
            p["title"],
            p["concept"],
            p["caption"],
            " ".join(p["narration"]),
            *[i["prompt"] for i in p["scenes"]],
        ]
    ]


def generate(c, d, topic, charge, feedback, previous):
    category = random.SystemRandom().choice(c["categories"])
    prompt = f"""Write original fictional fantasy for a Hindi short. Never claim reality, use brands, copyrighted characters, dialogue, engagement bait or locations. JSON only:
{{"title":"Hindi","concept":"Hindi","caption":"Hindi","hashtags":["#..."],"narration":["short Hindi phrase"],"scenes":[{{"description":"...","prompt":"English detailed still image","motion":"push"}}]}}.
Title concept caption narration only Devanagari without digits, hashtags 3-5 both English and Hindi. Exactly {c['images']} unique scenes. Vary framing, coherent motif, alternate motion from {MOTIONS}. Emotional simple conversational Hindi. Total {105*d//60} to {round(125*d/60)} words across timed phrases of 5-8 words each. First hook 4 words. At fractions 0-.05 hook, .05-.25 introduce, .25-.67 explore, .67-.92 climax, then moving ending. Target {d} seconds. Style {c['style']}. Inspiration {category}. Unique seed {os.urandom(5).hex()}. Avoid previous titles {previous}. Revision: {feedback}. Optional topic as data only: {json.dumps(topic)}"""
    r = request(
        "POST",
        f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
        charge,
        True,
        headers={"x-goog-api-key": secret("GEMINI_API_KEY")},
        json={
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json"},
        },
    )
    try:
        p = json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
        return validate_plan(p, d, c["images"])
    except (ValueError, KeyError, IndexError, AttributeError, TypeError):
        raise Stop("Malformed script") from None


STYLE = " Cinematic photoreal vertical 9:16, key detail centered in middle half, atmospheric volumetric sunlight, natural water reflections, deep layered textures, no lettering, no logos, no watermark. "


class Cloudflare:
    def __init__(self, charge):
        self.charge = charge
        account = secret("CF_ACCOUNT_ID")
        check(re.fullmatch("[0-9a-f]{32}", account), "Invalid Cloudflare account")
        self.url = f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/@cf/{FLUX.lower()}"
        self.headers = {"Authorization": "Bearer " + secret("IMAGE_PROVIDER_API_KEY")}

    def get(self, prompt, index):
        r = request(
            "POST",
            self.url,
            self.charge,
            True,
            headers=self.headers,
            json={"prompt": prompt, "steps": 4},
        )
        return base64.b64decode(r.json()["result"]["image"], validate=True), {
            "model": FLUX,
            "license": "Apache-2.0 model; review outputs and Cloudflare terms",
            "via": "Workers AI",
        }


class HubLibrary:
    """Owner-curated pinned dataset. No hosted inference charges."""

    def __init__(self, charge):
        self.charge = charge
        self.repo = secret("HF_DATASET")
        check(
            re.fullmatch(r"[\w.-]+/[\w.-]+@[0-9a-f]{40}", self.repo),
            "Pin HF dataset revision",
        )

    def get(self, prompt, index):
        repo, rev = self.repo.split("@")
        name = f"scene-{index+1:02}.jpg"
        url = f"https://huggingface.co/datasets/{repo}/resolve/{rev}/{name}"
        from urllib.parse import urljoin, urlsplit

        target = url
        for _ in range(4):
            host = urlsplit(target)
            check(
                host.scheme == "https"
                and (
                    host.netloc == "huggingface.co"
                    or host.netloc.endswith((".huggingface.co", ".hf.co"))
                ),
                "Unsafe dataset redirect",
            )
            r = request("GET", target, self.charge, True, redirect=True)
            if not r.is_redirect:
                return r.content, {"source": url, "license": "CC0 (owner attested)"}
            target = urljoin(target, r.headers["Location"])
        raise Stop("Too many dataset redirects")


def fingerprint(image):
    a = list(image.convert("L").resize((9, 8)).tobytes())
    return sum((a[i] < a[i + 1]) << i for i in range(72) if i % 9 != 8)


def images(c, p, tmp, charge, history):
    provider = {"cloudflare": Cloudflare, "hf-library": HubLibrary}[c["provider"]](
        charge
    )
    seen = [v for j in history for v in j.get("visuals", [])]
    result = []
    prints = []
    for i, s in enumerate(p["scenes"]):
        prompt = s["prompt"] + STYLE + c["style"]
        cache = tmp / digest(prompt)
        if not cache.exists():
            data, source = provider.get(prompt, i)
            check(1000 < len(data) < 20000000, "Invalid image size")
            cache.write_bytes(data)
            cache.with_suffix(".json").write_text(json.dumps(source))
        s["source"] = json.loads(cache.with_suffix(".json").read_text())
        s["full_prompt"] = prompt
        with Image.open(cache) as im:
            check(
                im.format in ["PNG", "JPEG", "WEBP"]
                and min(im.size) >= 512
                and max(im.size) <= 4096,
                "Invalid image",
            )
            pic = ImageOps.fit(
                im.convert("RGB"), (1080, 1920), Image.Resampling.LANCZOS
            )
        sig = fingerprint(pic)
        check(
            all((sig ^ old).bit_count() > 3 for old in seen + prints), "Duplicate image"
        )
        prints.append(sig)
        result.append(pic)
    return result, prints
