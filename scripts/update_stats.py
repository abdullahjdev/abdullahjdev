"""Refresh the open source section of the profile README."""
import json
import os
import re
import urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone

USER = "abdullahjdev"
START, END = "<!-- oss:start -->", "<!-- oss:end -->"


def search(page):
    url = (
        "https://api.github.com/search/issues?per_page=100&sort=updated"
        f"&page={page}&q=author:{USER}+is:pr+-user:{USER}"
    )
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def main():
    items, page = [], 1
    while True:
        data = search(page)
        items += data["items"]
        if len(items) >= data["total_count"] or not data["items"]:
            break
        page += 1

    year_ago = (datetime.now(timezone.utc) - timedelta(days=365)).strftime("%Y-%m-%dT%H:%M:%SZ")
    merged = [i for i in items if (i["pull_request"].get("merged_at") or "") >= year_ago]
    repo = lambda i: i["repository_url"].split("/repos/")[1]
    projects = Counter(repo(i) for i in merged)
    in_review = sum(i["state"] == "open" for i in items)
    latest = sorted(merged, key=lambda i: i["pull_request"]["merged_at"], reverse=True)[:5]
    proof = f"https://github.com/pulls?q=is%3Apr+author%3A{USER}+is%3Amerged+-user%3A{USER}"

    lines = [
        START,
        f"**[{len(merged)} pull requests merged]({proof}) into {len(projects)} open-source projects"
        f" I don't own, in the last 12 months.** {in_review} more are in review.",
        "",
        "**Contributed to:** "
        + " · ".join(f"[{name}](https://github.com/{name})" for name, _ in projects.most_common(14)),
        "",
        "**Recently merged**",
        "",
    ]
    lines += [f"- [{repo(i)}#{i['number']}]({i['html_url']}): {i['title']}" for i in latest]
    lines += [
        "",
        f"<sub>Updated automatically from the GitHub API · {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC</sub>",
        END,
    ]
    block = "\n".join(lines)

    with open("README.md", encoding="utf-8") as fh:
        readme = fh.read()
    if START in readme:
        readme = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: block, readme, flags=re.S)
    else:
        readme = readme.rstrip("\n") + "\n\n### Open source\n\n" + block + "\n"
    with open("README.md", "w", encoding="utf-8") as fh:
        fh.write(readme)


if __name__ == "__main__":
    main()
