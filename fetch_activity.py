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


def fetch(start, end):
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
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [
        {"date": d["date"], "count": d["contributionCount"], "level": LEVELS.get(d["contributionLevel"], 0)}
        for w in cal["weeks"]
        for d in w["contributionDays"]
    ]
    days.sort(key=lambda d: d["date"])
    return {"total": cal["totalContributions"], "days": days}


today = dt.datetime.utcnow().date()
prev_year = today.year - 1

out = {
    "user": USER,
    "last": fetch(today - dt.timedelta(days=364), today),
    str(prev_year): fetch(dt.date(prev_year, 1, 1), dt.date(prev_year, 12, 31)),
}

with open("github-activity.json", "w") as f:
    json.dump(out, f, separators=(",", ":"))

print("Saved:", out["last"]["total"], "contributions in the last year")
