"""Scuffle free poster: posts due items from posts/queue/*.json to Facebook Page and Instagram.

Each queue file looks like:
{
  "time": "2026-12-15T12:00:00-06:00",
  "platforms": ["facebook", "instagram"],
  "text": "Caption text",
  "image": "social/week1/p2.jpg"     # path in this repo (public), or a full https URL
  (or "video": "social/videos1/v1.mp4" for a Facebook video post)
}
Posted results are written to posts/posted.json so nothing posts twice.
"""
import datetime as dt, glob, json, os, sys, time, urllib.parse, urllib.request

API = "https://graph.facebook.com/" + os.environ.get("GRAPH_VERSION", "v25.0")
TOKEN = os.environ.get("META_PAGE_TOKEN", "")
PAGE_ID = os.environ.get("FB_PAGE_ID") or "1457333647460666"  # Scuffle TCG Page
IG_ID = os.environ.get("IG_USER_ID", "")
REPO = os.environ.get("GITHUB_REPOSITORY", "jumponturtles/scuffle-media")
BRANCH = os.environ.get("RAW_BRANCH", "main")
DRY = os.environ.get("DRY_RUN") == "1"
LOG = "posts/posted.json"


def call(path, params):
    if DRY:
        print("DRY", path, {k: v for k, v in params.items() if k != "access_token"})
        return {"id": "dry"}
    data = urllib.parse.urlencode({**params, "access_token": TOKEN}).encode()
    req = urllib.request.Request(f"{API}/{path}", data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{path}: {e.code} {e.read().decode()[:400]}")


def image_url(p):
    return p if p.startswith("http") else f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/{p}"


def post_facebook(item):
    if item.get("video"):
        return call(f"{PAGE_ID}/videos", {"file_url": image_url(item["video"]), "description": item["text"]})["id"]
    if item.get("image"):
        return call(f"{PAGE_ID}/photos", {"url": image_url(item["image"]), "message": item["text"]})["id"]
    return call(f"{PAGE_ID}/feed", {"message": item["text"]})["id"]


def post_instagram(item):
    if not item.get("image"):
        raise RuntimeError("Instagram needs an image")
    c = call(f"{IG_ID}/media", {"image_url": image_url(item["image"]), "caption": item["text"]})["id"]
    for _ in range(10):  # media container can take a moment
        try:
            return call(f"{IG_ID}/media_publish", {"creation_id": c})["id"]
        except RuntimeError as e:
            if "9007" not in str(e) and "not ready" not in str(e).lower():
                raise
            time.sleep(6)
    raise RuntimeError("Instagram container never became ready")


def to_page_token():
    """Accept either a Page token or a (long-lived) user token; swap a user token for the Page's token."""
    global TOKEN, IG_ID
    try:
        dq = urllib.parse.urlencode({"input_token": TOKEN, "access_token": TOKEN})
        with urllib.request.urlopen(f"{API}/debug_token?{dq}", timeout=60) as r:
            d = json.load(r).get("data", {})
        exp = d.get("expires_at", 0)
        print("Token type:", d.get("type"), "| expires:", "never" if not exp else dt.datetime.fromtimestamp(exp, dt.timezone.utc).isoformat())
    except Exception as e:
        print("Token check skipped:", str(e)[:200])
    q = urllib.parse.urlencode({"fields": "access_token,instagram_business_account", "access_token": TOKEN})
    try:
        with urllib.request.urlopen(f"{API}/{PAGE_ID}?{q}", timeout=60) as r:
            info = json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"token check: {e.code} {e.read().decode()[:400]}")
    if info.get("access_token"):
        TOKEN = info["access_token"]
    if not IG_ID and info.get("instagram_business_account"):
        IG_ID = info["instagram_business_account"]["id"]


def main():
    if not DRY and not TOKEN:
        print("META_PAGE_TOKEN is not set yet, nothing to do.")
        return
    if not DRY:
        to_page_token()
    log = json.load(open(LOG)) if os.path.exists(LOG) else {}
    now = dt.datetime.now(dt.timezone.utc)
    failed = False
    for f in sorted(glob.glob("posts/queue/*.json")):
        name = os.path.basename(f)
        item = json.load(open(f))
        when = dt.datetime.fromisoformat(item["time"])
        if when > now:
            continue
        done = log.setdefault(name, {})
        for plat in item.get("platforms", ["facebook", "instagram"]):
            if plat in done and not str(done[plat]).startswith("ERROR"):
                continue
            try:
                pid = {"facebook": post_facebook, "instagram": post_instagram}[plat](item)
                done[plat] = pid
                print(f"posted {name} to {plat}: {pid}")
            except Exception as e:
                done[plat] = f"ERROR {e}"[:500]
                print(f"FAILED {name} on {plat}: {e}")
                failed = True
    if not DRY:
        json.dump(log, open(LOG, "w"), indent=2, sort_keys=True)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
