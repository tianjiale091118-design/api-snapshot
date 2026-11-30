#!/usr/bin/env python3
"""定时把各公开来源抓成 JSON 快照, 写到 data/ 目录, 供推送到公开仓库后给 app 读取。"""
import json, sys, time, urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent / "data"
RELAY = "https://bsky-relay.tianjiale091118.workers.dev"

def get(url, timeout=30):
    import subprocess
    for attempt in range(2):
        p = subprocess.run(["curl", "-s", "-m", str(timeout), "-A", "api-snapshot/1.0", url],
                           capture_output=True)
        if p.returncode == 0 and p.stdout:
            return json.loads(p.stdout.decode("utf-8"))
    raise RuntimeError(f"curl failed rc={p.returncode}")

def save(name, obj):
    (OUT / f"{name}.json").write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
    print("ok", name)

def main():
    ts = int(time.time())
    jobs = [
        ("bsky-search-design", f"{RELAY}/xrpc/app.bsky.feed.searchPosts?q=design&limit=20&sort=top"),
        ("bsky-search-tech", f"{RELAY}/xrpc/app.bsky.feed.searchPosts?q=technology&limit=20&sort=top"),
        ("mastodon-trends", f"{RELAY}/api/mastodon/trends?limit=20"),
        ("lemmy-hot", f"{RELAY}/api/lemmy/posts?sort=Hot&limit=20"),
        ("hn-top", "https://hacker-news.firebaseio.com/v0/topstories.json"),
        ("v2ex-hot", f"{RELAY}/api/v2ex/hot"),
        ("dev-articles", f"{RELAY}/api/dev/articles?per_page=20"),
        ("peertube-videos", f"{RELAY}/api/peertube/videos?count=20"),
        ("openverse-cats", f"{RELAY}/api/openverse/images?q=cat&page_size=20"),
        ("archive-movies", f"{RELAY}/api/archive/search?q=mediatype%3Amovies"),
    ]
    failed = []
    for name, url in jobs:
        try:
            save(name, get(url))
        except Exception as e:
            failed.append((name, str(e)[:100]))
            print("FAIL", name, e)
    # Hacker News 详情单独展开前 20 条
    try:
        ids = get("https://hacker-news.firebaseio.com/v0/topstories.json")[:20]
        items = []
        for i in ids:
            try:
                items.append(get(f"https://hacker-news.firebaseio.com/v0/item/{i}.json"))
            except Exception:
                pass
        save("hn-items", items)
    except Exception as e:
        failed.append(("hn-items", str(e)[:100]))
    save("meta", {"updated_at": ts, "failed": failed})
    return 1 if failed and len(failed) == len(jobs) else 0

if __name__ == "__main__":
    raise SystemExit(main())
