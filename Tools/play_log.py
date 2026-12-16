"""
Reads the game's play logs (Assets/Scripts/Core/PlayLog.cs) and shows how long people play and where they stop.

Every folder that holds .jsonl files counts as one player, so put each tester's PlayLog folder under a name of its own:
  logs/anna/*.jsonl, logs/boris/*.jsonl

Prints the median play time (time with the game in focus), then a row per location: how many reached it, cleared it,
fell there and how often, how many stopped there for good, and the median minutes spent; then what kills most.

Run:  python Tools/play_log.py                 (this machine's own logs, the editor's sessions included)
      python Tools/play_log.py logs            (the testers' folders; editor sessions are left out)
      python Tools/play_log.py check           (runs the numbers on a made-up log)
"""
import json
import os
import sys
from collections import Counter, defaultdict
from statistics import median

OWN = os.path.expanduser("~/AppData/LocalLow/DefaultCompany/Uncrowned/PlayLog")


def load(root, editor):
    """{player: [session, ...]}, a session being its events in order."""
    players = defaultdict(list)
    for folder, _, files in os.walk(root):
        for f in sorted(files):
            if not f.endswith(".jsonl"):
                continue
            rows = []
            with open(os.path.join(folder, f), encoding="utf-8") as h:
                for line in h:
                    try:
                        rows.append(json.loads(line))
                    except ValueError:
                        pass   # a line cut short by a crash
            if rows and (editor or "editor" not in (rows[0].get("info") or "")):
                players[os.path.relpath(folder, root)].append(rows)
    return players


def played(rows):
    """Seconds with the game in focus, and the same per location."""
    total, per, away = 0.0, Counter(), False
    for a, b in zip(rows, rows[1:]):
        if a["ev"] == "away":
            away = True
        elif a["ev"] == "back":
            away = False
        if away:
            continue
        dt = max(0.0, b["t"] - a["t"])
        total += dt
        if a.get("loc") and a["ev"] != "leave":
            per[a["loc"]] += dt
    return total, per


def place(loc):
    """Sorts 1-2#10 after 1-2#9."""
    zone, _, n = loc.partition("#")
    return zone, int(n or 0)


def report(players):
    if not players:
        return "No play logs found."
    times, sessions = [], []
    reached, cleared, fell, deaths, stopped, minutes, killers = (defaultdict(set), defaultdict(set), defaultdict(set), Counter(), Counter(), defaultdict(list), Counter())
    for who, logs in players.items():
        mine, spent, end = 0.0, Counter(), None
        for rows in logs:
            t, per = played(rows)
            mine += t
            spent += per
            sessions.append(t)
            for r in rows:
                loc = r.get("loc")
                if not loc:
                    continue
                reached[loc].add(who)
                end = (loc, r.get("state") == "Cleared")
                if r["ev"] == "clear":
                    cleared[loc].add(who)
                if r["ev"] == "death":
                    fell[loc].add(who)
                    deaths[loc] += 1
                    killers[(r.get("by") or "?", r.get("move") or "?")] += 1
        times.append(mine)
        if end:
            stopped[end[0] + (" (cleared)" if end[1] else "")] += 1
        for loc, s in spent.items():
            minutes[loc].append(s / 60)
    out = [f"players {len(players)}, sessions {len(sessions)}",
           f"median play time {median(times) / 60:.0f} min, median session {median(sessions) / 60:.0f} min", "",
           f"{'location':10} {'reached':>7} {'cleared':>7} {'fell':>5} {'deaths':>6} {'stopped':>7} {'after it':>8} {'minutes':>7}"]
    for loc in sorted(reached, key=place):
        m = median(minutes[loc]) if minutes[loc] else 0
        out.append(f"{loc:10} {len(reached[loc]):7} {len(cleared[loc]):7} {len(fell[loc]):5} {deaths[loc]:6} {stopped[loc]:7} {stopped[loc + ' (cleared)']:8} {m:7.1f}")
    if killers:
        out += ["", "what kills"] + [f"{n:4}  {by}: {move}" for (by, move), n in killers.most_common(12)]
    if len(players) < 20:
        out += ["", f"Only {len(players)} player(s): the medians will jump around until there are about 20."]
    return "\n".join(out)


def check():
    def ev(e, t, loc="", state="Road", **k):
        return dict(ev=e, t=t, loc=loc, state=state, **k)
    a = [ev("start", 0, info="1.0"), ev("enter", 10, "1-1#1"), ev("death", 70, "1-1#1", by="gloomling", move="Pounce"), ev("away", 100, "1-1#1"),
         ev("back", 700, "1-1#1"), ev("clear", 760, "1-1#1", "Cleared"), ev("leave", 770, "1-1#1", "Cleared"), ev("enter", 775, "1-1#2"), ev("quit", 835, "1-1#2")]
    total, per = played(a)
    assert total == 235, total                        # 835 s less 600 s in another window
    assert per == {"1-1#1": 160, "1-1#2": 60}, per     # and not the 5 s of the screen between the two
    text = report({"a": [a]})
    assert "median play time 4 min" in text and "gloomling: Pounce" in text, text
    assert sorted(["1-1#10", "1-1#9", "1-2#1"], key=place) == ["1-1#9", "1-1#10", "1-2#1"]
    print(text, "\n\nok")


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else None
    if arg == "check":
        check()
    else:
        print(report(load(arg or OWN, editor=arg is None)))
