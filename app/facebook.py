import re, time
from urllib.parse import urlsplit
from .providers import request, secret, check, Stop

GRAPH = "https://graph.facebook.com/v27.0/"


def publish(job, path, description, save):
    page = secret("FACEBOOK_PAGE_ID")
    check(page.isdigit(), "Invalid Page ID")
    auth = {"Authorization": "OAuth " + secret("FACEBOOK_PAGE_ACCESS_TOKEN")}

    def api(method, route, **kw):
        return request(
            method, GRAPH + route, headers=auth, retry=method == "GET", **kw
        ).json()

    check(
        api("GET", "me", params={"fields": "id"}).get("id") == page, "Wrong Page token"
    )
    job["facebook"] = "Page verified"
    endpoint = page + "/video_reels"
    if not job.get("video_id"):
        job["attempted"] = True
        save("UPLOADING")
        start = api("POST", endpoint, json={"upload_phase": "start"})
        vid = str(start["video_id"])
        url = start["upload_url"]
        parts = urlsplit(url)
        check(
            vid.isdigit()
            and parts.scheme == "https"
            and parts.netloc == "rupload.facebook.com"
            and parts.path.endswith("/" + vid),
            "Invalid upload destination",
        )
        job["video_id"] = vid
        save("UPLOADING")
        with path.open("rb") as stream:
            transfer = request(
                "POST",
                url,
                headers={
                    **auth,
                    "offset": "0",
                    "file_size": str(path.stat().st_size),
                    "Content-Type": "application/octet-stream",
                },
                data=stream,
            )
            check(transfer.json().get("success") is True, "Upload refused")
        job["finish_requested"] = True
        save("UPLOADING")
        try:
            result = api(
                "POST",
                endpoint,
                json={
                    "upload_phase": "finish",
                    "video_state": "PUBLISHED",
                    "video_id": vid,
                    "description": description,
                },
            )
            check(result.get("success") is True, "Finish refused")
        except Stop as e:
            if str(e) != "Network error or timeout":
                raise
    vid = job["video_id"]
    for i in range(12):
        if i:
            time.sleep(10)
        state = api("GET", vid, params={"fields": "status"})["status"]
        phase = state.get("publishing_phase", {})
        check(
            state.get("video_status") not in ("error", "expired", "upload_failed")
            and phase.get("status") != "error",
            "Meta processing failed",
        )
        if (
            phase.get("publish_status") == "published"
            and phase.get("status") == "completed"
        ):
            job["facebook"] = "Published"
            job["publish_time"] = phase.get("publish_time")
            job["link"] = "https://www.facebook.com/reel/" + vid
            save("PUBLISHED")
            return
    raise Stop("Publication unconfirmed. Recheck existing ID")
