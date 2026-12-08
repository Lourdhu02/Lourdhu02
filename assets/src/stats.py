"""Refreshes stats.json from the GitHub API. Run by .github/workflows/stats.yml.

Needs GITHUB_TOKEN. Reads public data only: followers, public non-fork repositories with
their stars, forks and languages, and the last twelve months of contributions.
"""
from __future__ import annotations

import datetime
import json
import os
import urllib.request
from pathlib import Path

LOGIN = os.environ.get("STATS_LOGIN", "Lourdhu02")
OUT = Path(__file__).parent / "stats.json"

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalPullRequestReviewContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      nodes {
        name
        stargazerCount
        forkCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } }
      }
    }
  }
}
"""


def fetch() -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "profile-readme-stats"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        payload = json.load(res)
    if payload.get("errors"):
        raise SystemExit(f"GitHub API error: {payload['errors']}")
    return payload["data"]["user"]


def shape(user: dict, today: str) -> dict:
    repos = user["repositories"]["nodes"]
    sizes: dict[str, int] = {}
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            sizes[edge["node"]["name"]] = sizes.get(edge["node"]["name"], 0) + edge["size"]
    cc = user["contributionsCollection"]
    days = [[d["date"], d["contributionCount"]] for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    top = sorted(repos, key=lambda r: (-r["stargazerCount"], r["name"].lower()))[:5]
    return {
        "updated": today,
        "login": LOGIN,
        "followers": user["followers"]["totalCount"],
        "repos": user["repositories"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in repos),
        "forks": sum(r["forkCount"] for r in repos),
        "top": [[r["name"], r["stargazerCount"]] for r in top],
        "languages": sorted(sizes.items(), key=lambda kv: -kv[1])[:5],
        "languages_basis": "code size",
        "year": {
            "total": cc["contributionCalendar"]["totalContributions"],
            "commits": cc["totalCommitContributions"],
            "prs": cc["totalPullRequestContributions"],
            "issues": cc["totalIssueContributions"],
            "reviews": cc["totalPullRequestReviewContributions"],
            "days": days,
        },
    }


if __name__ == "__main__":
    data = shape(fetch(), datetime.date.today().isoformat())
    OUT.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    print(f"{LOGIN}: {data['repos']} repos, {data['stars']} stars, {data['year']['total']} contributions")
