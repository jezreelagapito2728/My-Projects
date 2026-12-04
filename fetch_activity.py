import datetime as dt
import json
import os
import urllib.request

TOKEN = os.environ["GH_TOKEN"]
USER = os.environ.get("GH_USER", "jezreelagapito2728")

QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      totalCommitContributions
      totalIssueContributions
      totalPullRequestContributions
      totalPullRequestReviewContributions
      commitContributionsByRepository(maxRepositories: 100) {
        repository { nameWithOwner url isPrivate }
        contributions { totalCount }
      }
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount contributionLevel } }
      }
    }
  }
}
"""

LEVELS = {
    "NONE": 0,
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4,
}


def fetch_year(year, today):
    start = dt.date(year, 1, 1)
    end = min(dt.date(year, 12, 31), today)
    body = json.dumps({
        "query": QUERY,
        "variables": {
            "login": USER,
            "from": start.strftime("%Y-%m-%dT00:00:00Z"),
            "to": end.strftime("%Y-%m-%dT23:59:59Z"),
        },
    }).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={
            "Authorization": "bearer " + TOKEN,
            "Content-Type": "application/json",
            "User-Agent": "portfolio-activity-script",
        },
    )
    with urllib.request.urlopen(req) as res:
        data = json.load(res)
    if data.get("errors"):
        raise SystemExit(json.dumps(data["errors"]))

    col = data["data"]["user"]["contributionsCollection"]
    cal = col["contributionCalendar"]
    days = [
        {"date": d["date"], "count": d["contributionCount"], "level": LEVELS.get(d["contributionLevel"], 0)}
        for w in cal["weeks"]
        for d in w["contributionDays"]
        if d["date"].startswith(str(year))
    ]
    days.sort(key=lambda d: d["date"])

    repos = sorted(
        col["commitContributionsByRepository"],
        key=lambda r: r["contributions"]["totalCount"],
        reverse=True,
    )
    # Private repository names are never written to the file; they are only counted.
    public = [
        {"name": r["repository"]["nameWithOwner"], "url": r["repository"]["url"]}
        for r in repos
        if not r["repository"]["isPrivate"]
    ]
    private_count = sum(1 for r in repos if r["repository"]["isPrivate"])

    return {
        "total": cal["totalContributions"],
        "days": days,
        "commits": col["totalCommitContributions"],
        "issues": col["totalIssueContributions"],
        "prs": col["totalPullRequestContributions"],
        "reviews": col["totalPullRequestReviewContributions"],
        "repos": public,
        "privateRepos": private_count,
    }


today = dt.datetime.utcnow().date()
out = {"user": USER}
for year in (today.year, today.year - 1):
    out[str(year)] = fetch_year(year, today)

with open("github-activity.json", "w") as f:
    json.dump(out, f, separators=(",", ":"))

print("Saved:", {k: v["total"] for k, v in out.items() if k != "user"})
