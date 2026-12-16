"""
The best real passive build (Player/SkillTree.cs) for a fight: the star web ported star by star (same ids, links
and the same round-robin of small stars per sector), each star's effect on the numbers balance_sim.py fights with,
then a search over 154 points (five at the start, one per level to 150) from the origin.

Score = log(boss damage per second) + log(effective health): a build that kills the boss twice as fast is worth one
that takes twice the hits. Lifesteal, regeneration, life on kill, movement, reach, mana, cooldowns, magic find and
experience are not counted (the model has no time-in-fight for them); keystones that act only on skills
(Crown's Wrath, Eternal Sovereign, Wind Walker) count nothing, Unbroken and Undying as extra effective health.

Run:  python Tools/tree_build.py [level] [difficulty]     (default 150 and Hell: the last boss)
"""
import math
import sys
from collections import deque

import balance_sim as bs

B = bs.B
SECT = ["fury", "precision", "crown", "bulwark", "vigor", "shadow"]
TIP = 1500.0

# ---------------------------------------------------------------- what the stars give (SkillTree.Minors / Notables / ...)
MINORS = [
    [{"dmg": .02}, {"speed": .02}, {"basic": .03}],
    [{"crit": .008}, {"critm": .04}, {"elite": .02, "boss": .02}],
    [{"skill": .03}, {}, {}, {}],
    [{"health": .02}, {"armor": 1}, {"block": .01}, {"dr": .008}],
    [{"health": .02}, {}, {}, {}, {}],
    [{"dodge": .008}, {}, {}],
]
MINOR_NAMES = [
    ["Sharpened Blade", "Quick Hands", "Chain Mastery"], ["Precise Strikes", "Cruel Edge", "Big Game"],
    ["Royal Technique", "Quick Recovery", "Deep Reserves", "Thrift"], ["Toughness", "Plating", "Parry", "Resolve"],
    ["Vigor", "Mending", "Thirst", "Endurance", "Reaping"], ["Evasive", "Swift Step", "Long Reach"],
]
FORTUNE = [({}, "Learned"), ({}, "Coin Sense"), ({}, "Lucky Find"), ({}, "Long Arms")]
NOTABLES = [
    [("Bloodied Steel", {"dmg": .06}), ("Relentless", {"speed": .06, "dmg": .03}), ("Heavy Hand", {"basic": .12, "dmg": .04}),
     ("Battle Trance", {"speed": .05, "basic": .06}), ("Carnage", {"dmg": .08}), ("Bloodrush", {"dmg": .06})],
    [("Keen Eye", {"crit": .02}), ("Lethal Precision", {"crit": .02, "critm": .10}), ("Hunter's Mark", {"elite": .14}),
     ("Kingslayer", {"boss": .10}), ("Exploit Weakness", {"critm": .18}), ("Sharpened Senses", {"crit": .025, "speed": .02})],
    [("Battle Focus", {"skill": .06}), ("Swift Recovery", {}), ("Rallying Roar", {}), ("Whirling Steel", {"skill": .04}),
     ("Wellspring", {}), ("Frugal Might", {"skill": .04})],
    [("Thick Hide", {"health": .06}), ("Plated", {"armor": 3}), ("Shield Wall", {"block": .04}), ("Stand Firm", {"dr": .03}),
     ("Iron Skin", {"armor": 2, "health": .03}), ("Bastion", {"block": .03, "dr": .02})],
    [("Vitality", {"health": .06}), ("Second Wind", {}), ("Bloodlust", {}), ("Warded", {}), ("Troll Blood", {}),
     ("Hardy", {"health": .05})],
    [("Light Feet", {}), ("Evasion", {"dodge": .025}), ("Wide Arcs", {}), ("Quickblade", {"speed": .05}),
     ("Blur", {"dodge": .02}), ("Reaver", {"dmg": .04})],
]
KEYSTONES = [
    [("executioner", "Executioner", {"execute": 1}), ("thousand_cuts", "Thousand Cuts", {"thousand": 1})],
    [("giant_slayer", "Giant Slayer", {"elite": .25, "boss": .25}), ("deadeye", "Deadeye", {"critm": .6, "deadeye": 1})],
    [("crowns_wrath", "Crown's Wrath", {}), ("sovereign", "Eternal Sovereign", {})],
    [("unbroken", "Unbroken", {"unbroken": 1}), ("iron_fortress", "Iron Fortress", {"armorx": .35})],
    [("undying", "Undying", {"undying": 1}), ("bloodbound", "Bloodbound", {})],
    [("phantom", "Phantom", {"dodge": .06, "phantom": 1}), ("wind_walker", "Wind Walker", {})],
]
GATES = [("Spoils of War", {"dmg": .03}), ("Scholar", {}), ("Treasure Sense", {}), ("Prospector", {}), ("Magpie", {}),
         ("Fortune's Favour", {})]
HYBRIDS = [("Assassin", {"dmg": .04, "crit": .015}), ("Arcane Edge", {"critm": .10, "skill": .04}), ("Steady Will", {"health": .04}),
           ("Ironblood", {"health": .04, "block": .02}), ("Wanderer", {"health": .04}), ("Whirlwind", {"speed": .04})]

# ---------------------------------------------------------------- the shape (SkillTree static constructor)
NODES, LINKS, POS = {}, {}, {}
minor_turn = [0] * 6
fortune_turn = [0]


def add(i, name, kind, fx, pos):
    NODES[i] = dict(name=name, kind=kind, fx=fx)
    LINKS[i] = set()
    POS[i] = pos


def link(a, b):
    LINKS[a].add(b)
    LINKS[b].add(a)


def P(s, u, v):
    a = math.radians(90 - 60 * s)
    ax = (math.cos(a), math.sin(a))
    ac = (-ax[1], ax[0])
    return (ax[0] * u + ac[0] * v, ax[1] * u + ac[1] * v)


def lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def minor(s, i, pos):
    k = minor_turn[s] % len(MINORS[s])
    minor_turn[s] += 1
    add(i, MINOR_NAMES[s][k], "minor", MINORS[s][k], pos)
    return i


def fortune(i, pos):
    fx, name = FORTUNE[fortune_turn[0] % len(FORTUNE)]
    fortune_turn[0] += 1
    add(i, name, "minor", fx, pos)
    return i


def notable(s, k, i, pos):
    name, fx = NOTABLES[s][k]
    add(i, name, "notable", fx, pos)
    return i


def keystone(s, k, pos):
    i, name, fx = KEYSTONES[s][k]
    add(i, name, "keystone", fx, pos)
    return i


def chain(s, a, b, ts, prefix, notable_at, nk=0):
    prev = a
    for n, t in enumerate(ts, 1):
        pos = lerp(POS[a], POS[b], t)
        i = notable(s, nk, prefix + str(n), pos) if n == notable_at else minor(s, prefix + str(n), pos)
        link(prev, i)
        prev = i
    link(prev, b)


add("origin", "The Exiled Prince", "origin", {}, (0, 0))
hollow = TIP / math.sqrt(3)
gu = (hollow * math.cos(math.radians(30)), hollow * math.sin(math.radians(30)))
for s in range(6):
    add(f"gate{s}", GATES[s][0], "notable", GATES[s][1], P(s, gu[0], -gu[1]))
for s in range(6):   # Sector
    p = SECT[s]
    s1 = minor(s, f"{p}_s1", P(s, 150, 0)); link("origin", s1)
    s2 = notable(s, 0, f"{p}_s2", P(s, 300, 0)); link(s1, s2)
    s3 = minor(s, f"{p}_s3", P(s, 440, 0)); link(s2, s3)
    s4 = notable(s, 1, f"{p}_s4", P(s, 580, 0)); link(s3, s4)
    s5 = minor(s, f"{p}_s5", P(s, 720, 0)); link(s4, s5)
    s6 = minor(s, f"{p}_s6", P(s, 850, 0)); link(s5, s6)
    w = []
    for k in range(6):
        a = math.radians(180 + 60 * k)
        w.append(minor(s, f"{p}_w{k}", P(s, 1070 + 125 * math.cos(a), 125 * math.sin(a))))
    for k in range(6):
        link(w[k], w[(k + 1) % 6])
    link(s6, w[0])
    link(w[3], keystone(s, 0, P(s, 1070, 0)))
    t1 = minor(s, f"{p}_t1", P(s, 1320, 0)); link(w[3], t1)
    link(t1, keystone(s, 1, P(s, TIP, 0)))
LANE = [0.2, 0.4, 0.62]
EDGE = [1 / 7, 2 / 7, 3 / 7, 4 / 7, 5 / 7, 6 / 7 * 0.97]
for s in range(6):   # Lanes
    p = SECT[s]
    gl, gr, tip = f"gate{(s + 5) % 6}", f"gate{s}", KEYSTONES[s][1][0]
    chain(s, f"{p}_s2", gl, LANE, f"{p}_ll", -1)
    chain(s, f"{p}_s2", gr, LANE, f"{p}_lr", -1)
    chain(s, gl, tip, EDGE, f"{p}_el", 3, 2)
    chain(s, gr, tip, EDGE, f"{p}_er", 3, 3)
for s in range(6):   # Rims
    p, nx = SECT[s], SECT[(s + 1) % 6]
    a, b = POS[f"{p}_s2"], POS[f"{nx}_s2"]
    r1 = minor(s, f"{p}_r1", lerp(a, b, 1 / 3)); r2 = minor((s + 1) % 6, f"{p}_r2", lerp(a, b, 2 / 3))
    link(f"{p}_s2", r1); link(r1, r2); link(r2, f"{nx}_s2")
    m1 = minor(s, f"{p}_m1", lerp(POS[f"{p}_s4"], POS[f"{p}_lr2"], .5)); link(f"{p}_s4", m1); link(m1, f"{p}_lr2")
    mid = fortune(f"ring{s}", lerp(POS[f"{p}_lr2"], POS[f"{nx}_ll2"], .5)); link(f"{p}_lr2", mid); link(mid, f"{nx}_ll2")
    m2 = minor((s + 1) % 6, f"{nx}_m2", lerp(POS[f"{nx}_s4"], POS[f"{nx}_ll2"], .5)); link(f"{nx}_s4", m2); link(m2, f"{nx}_ll2")
    for side in range(2):
        sg, c = (1, "l") if side == 0 else (-1, "r")
        ca = minor(s, f"{p}_c{c}a", P(s, 780, sg * 220))
        cn = notable(s, 4 + side, f"{p}_c{c}", P(s, 900, sg * 250))
        cb = minor(s, f"{p}_c{c}b", P(s, 955, sg * 180))
        link(f"{p}_l{c}3", ca); link(ca, cn); link(cn, cb)
        link(cb, f"{p}_w{5 if side == 0 else 1}")
        link(cn, f"{p}_e{c}2")
for s in range(6):   # Outer
    n = (s + 1) % 6
    a, b = POS[KEYSTONES[s][1][0]], POS[KEYSTONES[n][1][0]]
    prev, mid = KEYSTONES[s][1][0], None
    for i in range(1, 8):
        pos = lerp(a, b, i / 8)
        if i == 4:
            add(f"hex{s}", HYBRIDS[s][0], "notable", HYBRIDS[s][1], pos)
            node = mid = f"hex{s}"
        else:
            node = minor(s if i < 4 else n, f"{SECT[s]}_x{i}", pos)
        link(prev, node)
        prev = node
    link(prev, KEYSTONES[n][1][0])
    prev = f"gate{s}"
    for i in range(1, 4):
        node = fortune(f"ray{s}_{i}", lerp(POS[f"gate{s}"], POS[mid], i / 4))
        link(prev, node)
        prev = node
    link(prev, mid)

assert len(NODES) == 331, len(NODES)


# ---------------------------------------------------------------- the fight (balance_sim.hero with real passives)
def total(build):
    t = {}
    for i in build:
        for k, v in NODES[i]["fx"].items():
            t[k] = t.get(k, 0) + v
    return t


def hero(level, g, skill_lv, build):
    p = total(build)
    attack = B["HeroAttack"] + B["HeroAttackPerLevel"] * (level - 1) + B["GearDamageShare"] * g.get("Damage", 0)
    dmg = 1 + g.get("DamagePct", 0) / 100 + p.get("dmg", 0)
    crit = min(0.75, 0.05 + g.get("CritChance", 0) / 100 + p.get("crit", 0))
    cm = 1.5 + g.get("CritDamage", 0) / 100 + p.get("critm", 0)
    nc = 0.8 if p.get("deadeye") else 1.0
    avg = crit * cm + (1 - crit) * nc
    speed = 1 + g.get("AttackSpeed", 0) / 100 + p.get("speed", 0)
    basic = 1 + g.get("BasicDamage", 0) / 100 + p.get("basic", 0)
    finisher = 16 * (1.5 * cm if p.get("thousand") else avg)          # Thousand Cuts: +50%, always a crit
    combo = (20 * avg + finisher) / (3 * 0.28)
    execute = 1.08 if p.get("execute") else 1.0
    dps = combo * (1 + 0.08 * (skill_lv - 1)) * basic * attack / 10 * dmg * speed * execute * bs.level_power(level)
    boss_dps = dps * (1 + g.get("BossDamage", 0) / 100 + p.get("boss", 0))

    hp = (B["HeroHealth"] + B["HeroHealthPerLevel"] * (level - 1) + g.get("Health", 0)) * (1 + g.get("HealthPct", 0) / 100 + p.get("health", 0))
    hp *= bs.level_power(level)
    armor = (g.get("Armor", 0) + p.get("armor", 0) * (3 + level // 10)) * (1 + p.get("armorx", 0))
    red = armor / (armor + 100 + 5 * level)
    cap = 0.5 if p.get("phantom") else 0.4
    taken = (1 - red) * (1 - min(0.5, g.get("DamageReduction", 0) / 100 + p.get("dr", 0)))
    taken *= (1 - min(cap, g.get("DodgeChance", 0) / 100 + p.get("dodge", 0))) * (1 - 0.5 * min(0.5, g.get("BlockChance", 0) / 100 + p.get("block", 0)))
    ehp = hp / taken
    if p.get("unbroken"):
        ehp *= 0.65 + 0.35 / 0.6                                     # the last 35% of health taken at 60%
    if p.get("undying"):
        ehp *= 1.3                                                   # once a location: back up with 30%
    return boss_dps, ehp


def score(build, ctx):
    bd, ehp = hero(ctx["level"], ctx["gear"], 10, build)
    return math.log(bd) + math.log(ehp)


# ---------------------------------------------------------------- the search
def paths_from(build, limit):
    """Shortest new paths (lists of unlearned stars) from the build to every star within `limit` steps."""
    seen, out = {}, {}
    q = deque()
    for i in build:
        for n in LINKS[i]:
            if n not in build and n not in seen:
                seen[n] = [n]
                q.append(n)
    while q:
        i = q.popleft()
        out[i] = seen[i]
        if len(seen[i]) >= limit:
            continue
        for n in LINKS[i]:
            if n not in build and n not in seen:
                seen[n] = seen[i] + [n]
                q.append(n)
    return out


def grow(build, points, ctx):
    while len(build) - 1 < points:
        base, best = score(build, ctx), None
        left = points - (len(build) - 1)
        for target, path in paths_from(build, min(12, left)).items():
            gain = (score(build | set(path), ctx) - base) / len(path)
            if best is None or gain > best[0]:
                best = (gain, path)
        if best is None:
            break
        build |= set(best[1])
    return build


def connected(build):
    seen, q = {"origin"}, deque(["origin"])
    while q:
        for n in LINKS[q.popleft()]:
            if n in build and n not in seen:
                seen.add(n)
                q.append(n)
    return len(seen) == len(build)


def improve(build, points, ctx, rounds=300):
    """Take out the star that costs least (keeping the web whole), spend the point again; stop when nothing helps."""
    for _ in range(rounds):
        base = score(build, ctx)
        cands = []
        for i in build - {"origin"}:
            b = build - {i}
            if connected(b):
                cands.append((base - score(b, ctx), i))
        cands.sort()
        moved = False
        for loss, i in cands[:12]:
            trial = grow(build - {i}, points, ctx)
            if score(trial, ctx) > base + 1e-9:
                build, moved = trial, True
                break
        if not moved:
            break
    return build


def best_build(level=150, d=2, points=None):
    points = level - 1 + int(B["StartPoints"]) if points is None else points
    ctx = dict(level=level, gear=bs.gear(level, bs.LEGENDARY, 10, 1.1, 5, 1.0))
    build = grow({"origin"}, points, ctx)
    return improve(build, points, ctx), ctx


def report(level, d):
    build, ctx = best_build(level, d)
    t = bs.power_tier(99) if level >= 150 else bs.tier_of_level(level)
    g = ctx["gear"]
    bd, ehp = hero(level, g, 10, build)
    boss_hp = bs.BOSS_HP * bs.monster_hp(t, d, True)
    boss_hit = bs.BOSS_DMG * bs.monster_dmg(t, d, True)
    old_dps, old_bdps, old_hp, old_taken = bs.hero(level, g, 10)
    print(f"max hero, level {level}, {len(build) - 1} points, against the {bs.NAMES[d]} boss of level {bs.monster_level(t)}")
    print(f"  real best tree:  boss {boss_hp / bd:5.1f} s, dies in {ehp / boss_hit:4.1f} boss hits")
    print(f"  averaged model:  boss {boss_hp / old_bdps:5.1f} s, dies in {old_hp / old_taken / boss_hit:4.1f} boss hits")
    p = total(build)
    print("  totals: " + ", ".join(f"{k} {v:+.3g}" for k, v in sorted(p.items())))
    keys = [NODES[i]["name"] for i in build if NODES[i]["kind"] == "keystone"]
    notes = [NODES[i]["name"] for i in build if NODES[i]["kind"] == "notable"]
    by = {}
    for i in build:
        if i == "origin":
            continue
        s = next((x.upper() for x in SECT if i.startswith(x)), "FORTUNE/HYBRID")
        by[s] = by.get(s, 0) + 1
    print("  keystones: " + ", ".join(keys))
    print("  notables:  " + ", ".join(notes))
    print("  points by sector: " + ", ".join(f"{k} {v}" for k, v in sorted(by.items(), key=lambda x: -x[1])))
    return build


if __name__ == "__main__":
    lv = int(sys.argv[1]) if len(sys.argv) > 1 else 150
    dd = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    report(lv, dd)
