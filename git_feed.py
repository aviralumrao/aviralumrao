"""Builds assets/git-feed.svg: a `git log --graph` terminal made from your real recent commits.
Runs in GitHub Actions every few hours (see .github/workflows/git-feed.yml).
Local run:  GH_USER=aviralumrao python tools/git_feed.py
"""
import json, os, sys, urllib.request
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_svgs import build, C

USER = os.environ.get("GH_USER", "aviralumrao")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
COUNT = 8
COLS = [C["g"], C["cy"], C["pu"]]
MAX_CHARS = 86


def fetch():
    url = f"https://api.github.com/search/commits?q=author:{USER}&sort=author-date&order=desc&per_page={COUNT}"
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "git-feed"})
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["items"]


def ago(iso):
    d = datetime.fromisoformat(iso)
    s = int((datetime.now(timezone.utc) - d).total_seconds())
    for size, name in ((86400 * 30, "mo"), (86400 * 7, "w"), (86400, "d"), (3600, "h"), (60, "m")):
        if s >= size:
            return f"{s // size}{name} ago"
    return "just now"


def main():
    try:
        items = fetch()
    except Exception as e:
        print("fetch failed, keeping the old svg:", e)
        return
    if not items:
        print("no commits found, keeping the old svg")
        return
    seen, out = {}, []
    for it in items[:COUNT]:
        repo = it["repository"]["name"]
        idx = seen.setdefault(repo, len(seen)) % len(COLS)
        msg = it["commit"]["message"].split("\n")[0].strip()
        h = it["sha"][:7]
        age = ago(it["commit"]["author"]["date"])
        tag = f"({repo}) "
        room = MAX_CHARS - 6 - 8 - len(tag) - len(age) - 1
        if len(msg) > room:
            msg = msg[: max(room - 3, 10)].rstrip() + "..."
        segs = []
        for c in range(len(COLS)):
            segs += [("*" if c == idx else "|", COLS[c]), (" ", C["w"])]
        segs += [(h + " ", C["og"]), (tag, COLS[idx]), (msg, C["w"]), (" " + age, C["gr"])]
        out.append(segs)
    scenes = [dict(cmd="git log --graph --oneline --all", out=out)]
    os.makedirs("assets", exist_ok=True)
    build("assets/git-feed.svg", f"{USER}@github: ~/git-feed", scenes, speed=0.05)
    print("wrote assets/git-feed.svg with", len(out), "commits")


if __name__ == "__main__":
    main()
