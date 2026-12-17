"""
Full progression balance model, level 1 to the end of Hell, with the game's own formulas:

  numbers   all of them from Assets/Scripts/Core/Balance.cs (parsed, never copied); how many monsters a
            location holds from Tools/layout_counts.csv (dumped from LocationBuilder.Plan).
  hero      HeroStats.Compute: health and attack per level; the passive constellation (SkillTree, 331 stars) bought with one point per level and five at the start (154 at
            the cap of 150), modelled as an invested build (PASSIVE_BUILD); skill levels from tomes (+8% per level).
  gear      7 slots (ItemGen; curves run on p = item level / 2, flat damage / health x10):
            main stat MainValue x (1 + 0.12 x quality), then (int)quality affixes at
            AffixValue x 0.925 (avg roll) x (1 + 0.08 x quality); the forge multiplies every stat of the item
            by 1 + 0.08 x upgrade (Item.UpgradeMult); gems in sockets (Gems: tier 1..5 x TierMult).
  affixes   nothing rolls an item's stats again, so good ones come only from choosing among drops: "picked" is the
            share of an invested hero's affixes that are the ones he wants (PICKED, measured by free_run.py's player);
            a plain one wears whatever dropped (random stats out of ~30).
  monsters  Enemy.Create / ApplyTier / MakeElite with the curves below. One map of 100 locations, monster level
            1..150 (Balance.MapLevel); power tier = that level on the old curve (WorldMapData.PowerTier, 0..198).
            Hard and Hell keep the level and multiply health, damage and rewards (DifficultyHealth, DifficultyDamage, DifficultyReward).
  walk      the hero replays a location while he is more than LAG levels under the next one ("levels").

Three players per checkpoint (the boss of every zone, the hero as the Normal walk left him, on Normal, Hard and Hell):
  plain     wears drops one zone old, mostly lower quality, little forging, few gems, any stats;
  invested  forges, keeps the drops with the stats he wants, fills sockets with gems of the zone's tier  <- the balance target;
  max       Legendary everything, +10, Perfect gems, ideal rolls.
Targets (2026-12-15). Own level, invested hero: a grunt takes 3-4 blows (~1 s) early, 1.2-3 s from level 50 on;
a boss lives 40-75 s. The hero is tougher than the old bands (5000 health from the start). Five levels above is hard, ten is a wall ("gap" table). The hero
arrives at every location at about its monster level (Normal 1..100, Nightmare ..125, Hell ..150).

Run:  python Tools/balance_sim.py            (table)
      python Tools/balance_sim.py fit        (also prints what the monster curve would need per checkpoint)
      python Tools/balance_sim.py fitcurve   (least-squares fit of the monster curves)
      python Tools/balance_sim.py gap        (hero against monsters above his level)
      python Tools/balance_sim.py levels     (hero level per location)
      python Tools/balance_sim.py crystals   (crystal income per location and the revive price)
"""
import csv
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read_balance():
    """Every constant of Core/Balance.cs by name."""
    text = open(os.path.join(ROOT, "Assets/Scripts/Core/Balance.cs"), encoding="utf-8").read()
    out = {n: float(v) for n, v in re.findall(r"(\w+) = (-?[\d.]+)f?(?=[,;])", text)}
    for n, v in re.findall(r"(?:float|int)\[\] (\w+) = \{([^}]*)\}", text):
        out[n] = [float(x.strip().rstrip("f")) for x in v.split(",")]
    return out


B = read_balance()
with open(os.path.join(ROOT, "Tools/layout_counts.csv"), encoding="utf-8") as f:
    COUNTS = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(f)]

# ---------------------------------------------------------------- monster curves (Enemy.ApplyTier)
# health and damage of a monster of power tier t (0..198), relative to tier 0, times the difficulty's multiplier.
# Keep in step with Enemy.ApplyTier.
HEALTH, DAMAGE = B["DifficultyHealth"], B["DifficultyDamage"]   # Normal, Hard, Hell: monsters' health, their damage
REWARD = B["DifficultyReward"]   # and every reward


def level_power(l):   # Balance.LevelPower
    return (1 + B["LevelPowerStep"]) ** max(0, l - B["LevelPowerFrom"])


def mob_level_power(l):   # Balance.MobLevelPower
    return (1 + B["MobLevelPowerStep"]) ** max(0, l - B["LevelPowerFrom"])


def map_level(loc):   # Balance.MapLevel: monster level of map location loc (0..99)
    over = max(0, loc - B["MapLevelFlat"]) / (99 - B["MapLevelFlat"])
    return int(1 + loc + B["MapLevelExtra"] * over * over + 0.5)


def power_tier(loc, d=0):   # WorldMapData.PowerTier: the same on every difficulty
    return tier_of_level(map_level(loc))


def boss_boost(level):   # Balance.BossBoost
    k = min(1, max(0, (level - B["BossBoostFrom"]) / (B["BossBoostUntil"] - B["BossBoostFrom"])))
    return B["BossHealthBoost"] + (B["BossHealthBoostLate"] - B["BossHealthBoost"]) * k


def mob_health_share(level):   # Balance.MobHealthShare: grunts and brutes are softer early
    return B["MobHealthEarly"] + (1 - B["MobHealthEarly"]) * min(1, (level - 1) / (B["MobHealthFull"] - 1))


def monster_hp(t, d, boss=False):
    return mob_level_power(monster_level(t)) * (1 + B["MobHealthA"] * t + B["MobHealthB"] * t * t) * HEALTH[d] * B["MobHealthBoost"] * (boss_boost(monster_level(t)) if boss else mob_health_share(monster_level(t)))


def high_damage(level, boss=False):   # Balance.HighDamage: softer hits from HighFrom up to level 150
    k = min(1, max(0, (level - B["HighFrom"]) / (MAX_LEVEL - B["HighFrom"])))
    return 1 + ((B["HighBossDamage"] if boss else B["HighDamage"]) - 1) * k


def monster_dmg(t, d, boss=False):
    return high_damage(monster_level(t), boss) * mob_level_power(monster_level(t)) * (1 + B["MobDamageA"] * t + B["MobDamageB"] * t * t) * DAMAGE[d] * B["MobDamageBoost"]


GRUNT_HP, BRUTE_HP, BOSS_HP = B["GruntHealth"], B["BruteHealth"], B["BossHealth"]     # Enemy.Create
GRUNT_DMG, BRUTE_DMG, BOSS_DMG = B["GruntDamage"], B["BruteDamage"], B["BossDamage"]
ELITE_HP, ELITE_DMG = B["EliteHealthMult"], B["EliteDamageMult"]                       # Enemy.MakeElite
MAX_LEVEL = 150

NAMES = ["Normal", "Hard", "Hell"]
ZONES = ["1-1", "1-2", "1-3", "1-4", "1-5", "2-1", "2-2", "3-1", "3-2", "3-3"]
COMMON, MAGIC, RARE, EPIC, LEGENDARY = 0, 1, 2, 3, 4


def monster_level(t):
    return min(MAX_LEVEL, 1 + t if t < 100 else 101 + (t - 100) // 2)   # LootTable.MonsterLevel


# ---------------------------------------------------------------- items (ItemGen, Gems)
BIG = 10   # LootTable.Big: flat damage and health


def main_value(slot, level):
    lvl = level / 2
    return {"weapon": (6 + lvl * 1.6) * BIG, "helmet": (10 + lvl * 4) * BIG, "armor": 6 + lvl * 2.5, "gloves": 3 + lvl * 1.2,
            "boots": 4 + lvl * 0.08, "ring": 2 + lvl * 0.05, "amulet": (8 + lvl * 3) * BIG}[slot]


MAIN_STAT = {"weapon": "Damage", "helmet": "Health", "armor": "Armor", "gloves": "Armor",
             "boots": "MoveSpeed", "ring": "CritChance", "amulet": "Health"}


def affix_value(stat, level):
    lvl = level / 2
    return {"Damage": (2 + lvl * 0.6) * BIG, "DamagePct": 3 + lvl * 0.15, "Health": (8 + lvl * 3) * BIG, "HealthPct": 3 + lvl * 0.12,
            "Armor": 3 + lvl * 1.5, "CritChance": 1 + lvl * 0.06, "CritDamage": 6 + lvl * 0.4,
            "AttackSpeed": 3 + lvl * 0.1, "SkillDamage": 4 + lvl * 0.2, "BasicDamage": 4 + lvl * 0.2,
            "DamageReduction": 1 + lvl * 0.05, "DodgeChance": 1 + lvl * 0.06, "BlockChance": 1.5 + lvl * 0.08,
            "BossDamage": 5 + lvl * 0.25, "EliteDamage": 5 + lvl * 0.25}.get(stat, 0.0)


# What a choosing player looks for, per slot (best first), and how much of it he wears by checkpoint stage.
WANT_OFF = ["DamagePct", "CritDamage", "CritChance", "BasicDamage", "AttackSpeed"]
WANT_DEF = ["HealthPct", "Health", "Armor", "DamageReduction", "BlockChance"]
PICKED = [(0, 0.28), (9, 0.46), (19, 0.54), (29, 0.69)]
WANTS = {"weapon": WANT_OFF, "ring": WANT_OFF, "amulet": ["DamagePct", "CritDamage", "HealthPct", "CritChance", "Health"],
         "gloves": ["CritChance", "AttackSpeed", "Armor", "DamagePct", "Health"],
         "helmet": WANT_DEF, "armor": WANT_DEF, "boots": ["Health", "HealthPct", "Armor", "DodgeChance", "DamageReduction"]}
ALL_RANDOM = 30   # random affixes come out of ~30 stats

# Gems (Gems.Info, TierMult) and which one goes where.
TIER_MULT = [1, 2, 3.5, 5.5, 8]
GEM_FOR = {"weapon": ("DamagePct", 2.5), "helmet": ("HealthPct", 2.0), "armor": ("HealthPct", 2.0),
           "gloves": ("Armor", 8.0), "boots": ("Armor", 8.0), "ring": ("CritChance", 1.0), "amulet": ("CritChance", 1.0)}
SOCKETS = {COMMON: 0.15, MAGIC: 0.5, RARE: 1.35, EPIC: 2, LEGENDARY: 2.4}


def gem_tier(ml):
    return max(1, min(5, 1 + ml // 26))   # Gems.Roll (most common tier)


def gear(lvl, quality, upgrade, picked, gem_t, gem_fill):
    """Summed stats of 7 items of item level lvl. A fractional quality is a mix (2.5 = half Rare, half Epic)."""
    lo = int(quality)
    if quality > lo:
        a, b = gear_q(lvl, lo, upgrade, picked, gem_t, gem_fill), gear_q(lvl, lo + 1, upgrade, picked, gem_t, gem_fill)
        f = quality - lo
        return {k: a.get(k, 0) * (1 - f) + b.get(k, 0) * f for k in set(a) | set(b)}
    return gear_q(lvl, lo, upgrade, picked, gem_t, gem_fill)


def gear_q(lvl, quality, upgrade, picked, gem_t, gem_fill):
    tot = {}

    def add(s, v):
        tot[s] = tot.get(s, 0) + v

    um = 1 + 0.08 * upgrade
    for slot in MAIN_STAT:
        add(MAIN_STAT[slot], main_value(slot, lvl) * (1 + 0.12 * min(quality, 4)) * um)
        roll = 0.925 * (1 + 0.08 * quality)
        for s in WANTS[slot][:quality]:
            add(s, affix_value(s, lvl) * roll * picked * um)
        if picked < 1:   # the rest is random: each affix is any of ~30, so each useful stat shows up 1/30 of the time
            for s in set(WANT_OFF + WANT_DEF + ["BossDamage", "EliteDamage", "SkillDamage", "DodgeChance"]):
                add(s, (1 - picked) * quality / ALL_RANDOM * affix_value(s, lvl) * roll * um)
        if gem_t > 0:
            gs, per = GEM_FOR[slot]
            add(gs, SOCKETS[quality] * gem_fill * per * TIER_MULT[gem_t - 1])
    return tot


# ---------------------------------------------------------------- the hero (HeroStats.Compute, SkillTree)
# The passive constellation (SkillTree): one point per level. An invested build spends ~60% of its points in
# offence (FURY / PRECISION: damage, attack speed, crits) and ~40% in defence (BULWARK / VIGOR: health, armor,
# damage reduction); a notable comes about every sixth star and is worth ~3 small ones, so a point averages
# NOTABLE_GAIN small stars. Keystones on the way: Executioner (+50% below 30% health, ~+8% over a fight).
PASSIVE_BUILD = {"offence": 0.6, "defence": 0.4}
NOTABLE_GAIN = 1.3


def passives(level):
    pts = level - 1 + B["StartPoints"]
    o, d = pts * PASSIVE_BUILD["offence"] * NOTABLE_GAIN, pts * PASSIVE_BUILD["defence"] * NOTABLE_GAIN
    return dict(dmg=0.02 * 0.4 * o, crit=0.008 * 0.2 * o, crit_mult=0.04 * 0.2 * o, speed=0.02 * 0.2 * o,
                execute=1.08 if pts * PASSIVE_BUILD["offence"] >= 11 else 1.0,
                health=0.02 * 0.5 * d, dr=0.008 * 0.25 * d, armor=(3 + level // 10) * 0.25 * d)


def hero(level, g, skill_lv):
    r = passives(level)
    attack = B["HeroAttack"] + B["HeroAttackPerLevel"] * (level - 1) + B["GearDamageShare"] * g.get("Damage", 0)
    dmg = 1 + g.get("DamagePct", 0) / 100 + r["dmg"]
    crit = min(0.75, 0.05 + g.get("CritChance", 0) / 100 + r["crit"])
    crit_mult = 1.5 + g.get("CritDamage", 0) / 100 + r["crit_mult"]
    speed = 1 + g.get("AttackSpeed", 0) / 100 + r["speed"]
    basic = 1 + g.get("BasicDamage", 0) / 100
    combo = (10 + 10 + 16) / (3 * 0.28)            # WarriorCombat: three hits ~0.84 s at 100% speed
    dps = combo * (1 + 0.08 * (skill_lv - 1)) * basic * attack / 10 * dmg * (1 + crit * (crit_mult - 1)) * speed * r["execute"]
    dps *= level_power(level)
    boss_dps = dps * (1 + g.get("BossDamage", 0) / 100)

    hp = (B["HeroHealth"] + B["HeroHealthPerLevel"] * (level - 1) + g.get("Health", 0)) * (1 + g.get("HealthPct", 0) / 100 + r["health"])
    hp *= level_power(level)
    armor = g.get("Armor", 0) + r["armor"]
    red = armor / (armor + 100 + 5 * level)
    taken = (1 - red) * (1 - min(0.5, g.get("DamageReduction", 0) / 100 + r["dr"]))
    taken *= (1 - min(0.4, g.get("DodgeChance", 0) / 100)) * (1 - 0.5 * min(0.5, g.get("BlockChance", 0) / 100))
    return dps, boss_dps, hp, taken


# ---------------------------------------------------------------- the three players
def ramp(stage, points):
    """Piecewise-linear value over the 30 checkpoints: points = [(stage, value), ...]."""
    for (s0, v0), (s1, v1) in zip(points, points[1:]):
        if s0 <= stage <= s1:
            return v0 + (v1 - v0) * (stage - s0) / max(1, s1 - s0)
    return points[-1][1]


BEST_IL = {}


def profile(kind, stage, ml):
    """(item level, quality, upgrade, picked share, gem tier, gem fill) at checkpoint stage 0..29.
    Gear is kept between checkpoints: on a new difficulty the hero still wears his best old items until the
    drops catch up; an item needs its own level (Item.RequiredLevel)."""
    if kind == "plain":
        il = max(1, ml - 10)
        q = ramp(stage, [(0, 1.2), (9, 2.3), (19, 2.8), (29, 3.2)])
        up = round(ramp(stage, [(0, 0), (9, 3), (19, 4), (29, 5)]))
        gems = (max(1, gem_tier(ml) - 1), 0.5)
        picked = 0
    elif kind == "invested":
        il = ml
        q = ramp(stage, [(0, 2.0), (9, 3.0), (19, 3.6), (29, 4.0)])
        up = round(ramp(stage, [(0, 2), (9, 5), (19, 7), (29, 8)]))
        gems = (gem_tier(ml), 1.0)
        picked = ramp(stage, PICKED)
    else:
        il, q, up, gems, picked = ml, LEGENDARY, 10, (5, 1.0), 1.1
    il = max([il] + [v for (k, st), v in BEST_IL.items() if k == kind and st < stage])
    il = min(il, HERO_LEVEL.get(stage, MAX_LEVEL))   # nothing drops above the hero's level (LootTable.DropLevel)
    BEST_IL[(kind, stage)] = il
    return il, q, up, picked, gems[0], gems[1]


HERO_LEVEL = {}


# The hero replays a location (on Normal) while he is more than LAG levels under the next one, at most MAX_PASSES times.
LAG, MAX_PASSES = 1, 4


def earn(level, xp, loc, boss, d=0):
    """The hero after one pass of a location: in 40 bits, since a monster above his level pays more (Balance.MonsterXp)."""
    for _ in range(40):
        above = min(B["XpAboveMax"], max(0, B["XpAbove"] * (map_level(loc) - level)))
        xp += xp_for(loc, boss, d) / 40 * (1 + above)
        while level < MAX_LEVEL and xp >= xp_to_next(level):
            xp -= xp_to_next(level)
            level += 1
    return level, xp


def walk():
    """One way over the map: (location, monster level, hero level on arrival, passes of it) for each of the 100."""
    level, xp, out = 1, 0.0, []
    for loc in range(100):
        arrive, passes = level, 0
        nxt = map_level(min(99, loc + 1))
        while passes == 0 or (level < nxt - LAG and passes < MAX_PASSES):
            level, xp = earn(level, xp, loc, loc % 10 == 9)
            passes += 1
        out.append((loc, map_level(loc), arrive, passes))
    return out, level


def checkpoints():
    """Every zone boss on the three difficulties, the hero as the Normal walk left him (checkpoint stage 0..29 for the gear ramps)."""
    w, _ = walk()
    out = []
    for d in range(3):
        for z in range(10):
            stage = round(z * 29 / 9)
            HERO_LEVEL[stage] = w[z * 10 + 9][2]
            out.append((d, z, power_tier(z * 10 + 9), w[z * 10 + 9][2], stage))
    return out


def tier_of_level(l):   # Balance.TierOfLevel
    return l - 1 if l <= 100 else 100 + 2 * (l - 101)


def location_of_level(l):   # Balance.LocationOfLevel
    return next((t for t in range(100) if map_level(t) >= l), 99)


def xp_power(l):   # Balance.XpPower: monsters' experience and the price of a level alike
    return (1 + B["XpGrowth"]) ** (l - 1)


def xp_to_next(l):   # Balance.XpToNext
    return round(B["LevelXp"] * (1 + B["XpPerTier"] * tier_of_level(l)) * (1 + B["CrowdPerLevel"] * location_of_level(l))
                 * min(1, B["EarlyShare"] + (1 - B["EarlyShare"]) * (l - 1) / (B["EarlyUntil"] - 1)) * xp_power(l))


def xp_for(loc, boss, d=0):   # Enemy.OnDied, StageDirector.Start (an extra elite in 15% x difficulty of the groups)
    t = power_tier(loc, d)
    c = COUNTS[loc]
    k = 1 + t * B["XpPerTier"]
    xp = (c["grunts"] + c["ambush"] + c["portal"]) * B["GruntXp"] + c["brutes"] * B["BruteXp"]
    xp += c["elites"] * B["GruntXp"] * (B["EliteXpMult"] - 1)
    if boss:
        xp += B["BossXp"]
    return xp * k * REWARD[d] * xp_power(monster_level(t))


def row(kind, d, z, t, level, stage):
    ml = monster_level(t)
    il, q, up, ench, gt, gf = profile(kind, stage, ml)
    skill_lv = min(10, 1 + stage)
    dps, boss_dps, hp, taken = hero(level, gear(il, q, up, ench, gt, gf), skill_lv)
    mh, md = monster_hp(t, d), monster_dmg(t, d)
    hits = lambda dmg: hp / max(1e-6, dmg * md * taken)
    return dict(grunt_ttk=GRUNT_HP * mh / dps, elite_ttk=GRUNT_HP * ELITE_HP * mh / dps, boss_ttk=BOSS_HP * monster_hp(t, d, True) / boss_dps,
                grunt_hits=hits(GRUNT_DMG), elite_hits=hits(GRUNT_DMG * ELITE_DMG), boss_hits=hits(BOSS_DMG) * md / monster_dmg(t, d, True),
                dps=dps, hp=hp, il=il, q="CMREL"[round(q)], up=up, hit=dps * 0.28)


TARGET_BOSS_S, TARGET_BOSS_HITS = 75.0, 7.0


def fit_curves():
    """Least squares (in log space) of the monster curves to what the invested hero needs at every
    checkpoint: boss dies in TARGET_BOSS_S, boss kills him in TARGET_BOSS_HITS hits."""
    cps = checkpoints()
    need_hp, need_dmg = [], []
    for d, z, t, level, stage in cps:
        a = row("invested", d, z, t, level, stage)
        need_hp.append((t, d, monster_hp(t, d, True) * TARGET_BOSS_S / a["boss_ttk"]))
        need_dmg.append((t, d, monster_dmg(t, d, True) * a["boss_hits"] / TARGET_BOSS_HITS))
    import math

    def fit(data, start):
        def err(p):
            a, b, k1, k2 = p
            e = 0
            for t, d, v in data:
                m = (1 + a * t + b * t * t) * (1, k1, k2)[d]
                if m <= 0:
                    return 1e9
                e += (math.log(m) - math.log(v)) ** 2
            return e
        p, step = list(start), [0.02, 0.0002, 0.2, 0.2]
        best = err(p)
        for _ in range(4000):
            improved = False
            for i in range(4):
                for sgn in (1, -1):
                    q = p[:]
                    q[i] += sgn * step[i]
                    e = err(q)
                    if e < best:
                        best, p, improved = e, q, True
            if not improved:
                step = [x * 0.5 for x in step]
                if max(step) < 1e-7:
                    break
        return p, best
    for name, data, start in (("health", need_hp, (0.1, 0.0009, 1.15, 1.3)), ("damage", need_dmg, (0.06, 0.0006, 1.1, 1.2))):
        (a, b, k1, k2), e = fit(data, start)
        print(f"{name}: (1 + {a:.4f} t + {b:.6f} t^2) x [1, {k1:.3f}, {k2:.3f}][difficulty]   (log error {e:.3f})")


# ---------------------------------------------------------------- crystals and the price of a revive
# Average per location of each zone: chests, secret chests, grunts, brutes, elites, ambush, portal enemies.
LAYOUT = {z: tuple(sum(c[k] for c in COUNTS[i * 10:i * 10 + 10]) / 10 for k in ("chests", "secrets", "grunts", "brutes", "elites", "ambush", "portal"))
          for i, z in enumerate(ZONES)}
def base_rarity(tier):   # LootTable.RarityWeights: Balance.RarityFirst -> RarityLast, monster level 1 -> 150
    k = min(1, max(0, (monster_level(tier) - 1) / (MAX_LEVEL - 1)))
    return [a + (b - a) * k for a, b in zip(B["RarityFirst"], B["RarityLast"])]


def crystal_mult(tier, d=0):   # Balance.Crystals
    return (1 + B["CrystalPerTier"] * tier) * REWARD[d]


SALVAGE_CRYSTALS = B["SalvageCrystals"]         # TownServices.SalvageCrystals


def salvage_avg(better, tier, d, boss=False):
    w = base_rarity(tier)
    for r in range(1, 6):
        w[r] *= better * REWARD[d]
    if boss:
        w[0] = w[1] = 0
    return sum(a * b for a, b in zip(w, SALVAGE_CRYSTALS)) / sum(w)


def crystals_per_location(zone, d):
    """Crystals one location pays on average: drops (elites 1-2, boss 5-8, chests) + salvaging every item."""
    ch, se, g, b, e, am, po = LAYOUT[zone]
    t = power_tier(ZONES.index(zone) * 10 + 5, d)
    dm = REWARD[d]
    drops = (e * 1.5 + ch * 0.3 + se * B["SecretChestCrystals"] + 6.5 / 10) * crystal_mult(t, d)
    items = [((g + am + po) * min(1, B["DropMonster"] * dm), 1, False), (b * min(1, B["DropBrute"] * dm), 1, False),
             (e * min(1, B["DropElite"] * dm), 2.5, False), (ch * min(1, B["DropChest"] * dm), 1.5, False), (se, 3, False), (2.5 / 10, 6, True)]
    return drops + sum(n * salvage_avg(m, t, d, bo) for n, m, bo in items)


def revive_price(z, d):
    """DeathScreen.Price for the middle of zone z (location tier z*10+5), first revive of a visit."""
    return round(7 * REWARD[d] * B["RevivePriceGrowth"] ** ((z * 10 + 5) / 10))


def crystals():
    print("crystals per location (drops + salvage) vs the price of a revive (DeathScreen.Price)")
    for d in range(3):
        print(f"{NAMES[d]:9} " + "  ".join(f"{z} {crystals_per_location(z, d):4.1f}/{revive_price(i, d):<3}" for i, z in enumerate(ZONES)))


def gap():
    """An invested hero of level L (gear of his level) against monsters of level L + g on Normal."""
    print("hero of level L, monsters of L+g: seconds to kill a grunt / hits the grunt needs")
    print("  L   " + "".join(f"     g={g:+3}    " for g in (-2, 0, 2, 5, 10, 17)))
    for L in (1, 5, 13, 20, 30, 45, 60, 80):
        s = min(9, L // 10)
        q, up = ramp(s, [(0, 2.0), (9, 3.0)]), round(ramp(s, [(0, 2), (9, 5)]))
        dps, _, hp, taken = hero(L, gear(L, q, up, 1.0, gem_tier(L), 1.0), min(10, 1 + s))
        cells = []
        for g in (-2, 0, 2, 5, 10, 17):
            t = max(0, L + g - 1)
            cells.append(f"{GRUNT_HP * monster_hp(t, 0) / dps:5.1f}s/{hp / (GRUNT_DMG * monster_dmg(t, 0) * taken):4.1f}h ")
        print(f"{L:4}  " + " ".join(cells))


def levels():
    """Monster level, hero level on arrival and passes, location by location (walk)."""
    w, end = walk()
    print(f"location: monster level / hero on arrival / passes (Normal; replays while more than {LAG} under the next location)")
    for z in range(10):
        print(f"{ZONES[z]:4} " + "  ".join(f"{ml:3}/{lv:3}/{p}" for _, ml, lv, p in w[z * 10:z * 10 + 10]))
    print(f"passes {sum(p for *_, p in w)} for 100 locations, most on one {max(p for *_, p in w)}; hero level at the end {end}")


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "gap":
        gap()
        return
    if len(sys.argv) > 1 and sys.argv[1] == "levels":
        levels()
        return
    if len(sys.argv) > 1 and sys.argv[1] == "crystals":
        crystals()
        return
    if len(sys.argv) > 1 and sys.argv[1] == "fitcurve":
        fit_curves()
        return
    fit = len(sys.argv) > 1 and sys.argv[1] == "fit"
    print("hero: invested (forge, chosen drops, gems)  |  plain / max boss time and boss hits for contrast")
    print("diff      zone  mlvl  lvl  gear      | grunt  elite   boss  | hits: grunt elite boss | plain boss s/hits | max boss s/hits")
    for d, z, t, level, stage in checkpoints():
        a, p, m = (row(k, d, z, t, level, stage) for k in ("invested", "plain", "max"))
        print(f"{NAMES[d]:9} {ZONES[z]:5} {monster_level(t):4} {level:4}  {a['q']}{a['il']:>3}+{a['up']:<2}  |"
              f" {a['grunt_ttk']:5.2f}s {a['elite_ttk']:5.2f}s {a['boss_ttk']:5.1f}s |"
              f" {a['grunt_hits']:7.0f} {a['elite_hits']:5.0f} {a['boss_hits']:4.1f} |"
              f" {p['boss_ttk']:7.1f}s {p['boss_hits']:5.1f}  | {m['boss_ttk']:6.1f}s {m['boss_hits']:5.1f}"
              + f"  | hit {a['hit']:>7,.0f}  hp {a['hp']:>9,.0f}  boss {BOSS_HP * monster_hp(t, d, True):>12,.0f}"
              + (f"   fit hp x{TARGET_BOSS_S / a['boss_ttk']:.2f} dmg x{a['boss_hits'] / TARGET_BOSS_HITS:.2f}" if fit else ""))
    need = sum(xp_to_next(l) for l in range(1, MAX_LEVEL))
    total = sum(xp_for(t, t % 10 == 9) for t in range(100))
    w, end = walk()
    print(f"\nXP: one Normal clear {total:,.0f}; level 1->{MAX_LEVEL} needs {need:,.0f}; the walk takes {sum(p for *_, p in w)} passes, ends at {end}")


if __name__ == "__main__":
    main()
