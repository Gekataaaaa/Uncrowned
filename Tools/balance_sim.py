"""
Full progression balance model, level 1 to the end of Hell, with the game's own formulas:

  hero      HeroStats.Compute: base 150 hp + 12/level, attack 10 + 0.3/level; skill-tree passives (SkillTree)
            bought with level - 1 points; skill levels from tomes (WarriorCombat: +8% per level).
  gear      7 slots (ItemGen): main stat MainValue x (1 + 0.12 x quality), then (int)quality affixes at
            AffixValue x 0.925 (avg roll) x (1 + 0.08 x quality); the forge multiplies every stat of the item
            by 1 + 0.08 x upgrade (Item.UpgradeMult); gems in sockets (Gems: tier 1..5 x TierMult).
  enchant   the Enchanter re-rolls the random affixes: an "invested" hero keeps re-rolling until he has
            the stats he wants; a plain one wears whatever dropped (random stats out of ~30).
  monsters  Enemy.Create / ApplyTier / MakeElite with the curves below; tier = location tier (0..99)
            + 50 per difficulty step (WorldMapData.PowerTier); monster / item level = 1 + tier / 2.

Three players per checkpoint (the boss of every zone, on Normal, Nightmare and Hell):
  plain     wears drops one zone old, mostly lower quality, little forging, few gems, never enchants;
  invested  forges, enchants, fills sockets with gems of the zone's tier  <- the balance target;
  max       Legendary everything, +10, Perfect gems, ideal rolls.
Targets for the invested hero: a grunt kills him in ~20-30 hits, an elite in ~12-18, a boss in ~7-10;
he kills a boss in 30-45 s. The plain hero must still be able to win (boss under ~90 s, >= 5 hits),
the maxed one must not one-shot everything (boss >= ~12 s).

Run:  python Tools/balance_sim.py            (table)
      python Tools/balance_sim.py fit        (also prints what the monster curve would need per checkpoint)
      python Tools/balance_sim.py fitcurve   (least-squares fit of the monster curves)
      python Tools/balance_sim.py crystals   (crystal income per location and the revive price)
"""
import sys

# ---------------------------------------------------------------- monster curves (Enemy.ApplyTier)
# health and damage of a monster of tier t (0..149), relative to tier 0, and the flat multiplier for difficulty d.
# Keep in step with Enemy.ApplyTier.
DIFF_HP = [1.0, 2.3, 3.7]
DIFF_DMG = [1.0, 1.65, 2.25]


def monster_hp(t, d):
    return (1 + 0.057 * t + 0.0045 * t * t) * DIFF_HP[d]


def monster_dmg(t, d):
    return (1 + 0.074 * t + 0.0035 * t * t) * DIFF_DMG[d]


GRUNT_HP, BRUTE_HP, BOSS_HP = 40, 160, 2400        # Enemy.Create
GRUNT_DMG, BRUTE_DMG, BOSS_DMG = 13, 26, 42
ELITE_HP, ELITE_DMG = 4.0, 1.8                       # Enemy.MakeElite
XP_PER_TIER = 0.12                                   # Enemy.OnDied
CURVE_BASE, CURVE_POW, MAX_LEVEL = 30.0, 1.7, 50     # HeroProgress

NAMES = ["Normal", "Nightmare", "Hell"]
ZONES = ["1-1", "1-2", "1-3", "1-4", "1-5", "2-1", "2-2", "3-1", "3-2", "3-3"]
COMMON, MAGIC, RARE, EPIC, LEGENDARY = 0, 1, 2, 3, 4


def monster_level(t):
    return 1 + t // 2   # LootTable.MonsterLevel


# ---------------------------------------------------------------- items (ItemGen, Gems)
def main_value(slot, lvl):
    return {"weapon": 6 + lvl * 1.6, "helmet": 10 + lvl * 4, "armor": 6 + lvl * 2.5, "gloves": 3 + lvl * 1.2,
            "boots": 4 + lvl * 0.08, "ring": 2 + lvl * 0.05, "amulet": 8 + lvl * 3}[slot]


MAIN_STAT = {"weapon": "Damage", "helmet": "Health", "armor": "Armor", "gloves": "Armor",
             "boots": "MoveSpeed", "ring": "CritChance", "amulet": "Health"}


def affix_value(stat, lvl):
    return {"Damage": 2 + lvl * 0.6, "DamagePct": 3 + lvl * 0.15, "Health": 8 + lvl * 3, "HealthPct": 3 + lvl * 0.12,
            "Armor": 3 + lvl * 1.5, "CritChance": 1 + lvl * 0.06, "CritDamage": 6 + lvl * 0.4,
            "AttackSpeed": 3 + lvl * 0.1, "SkillDamage": 4 + lvl * 0.2, "BasicDamage": 4 + lvl * 0.2,
            "DamageReduction": 1 + lvl * 0.05, "DodgeChance": 1 + lvl * 0.06, "BlockChance": 1.5 + lvl * 0.08,
            "BossDamage": 5 + lvl * 0.25, "EliteDamage": 5 + lvl * 0.25}.get(stat, 0.0)


# What an enchanting player re-rolls toward, per slot (best first).
WANT_OFF = ["DamagePct", "CritDamage", "CritChance", "BasicDamage", "AttackSpeed"]
WANT_DEF = ["HealthPct", "Health", "Armor", "DamageReduction", "BlockChance"]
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
    return max(1, min(5, 1 + ml // 13))   # Gems.Roll (most common tier)


def gear(lvl, quality, upgrade, enchant, gem_t, gem_fill):
    """Summed stats of 7 items of item level lvl. A fractional quality is a mix (2.5 = half Rare, half Epic)."""
    lo = int(quality)
    if quality > lo:
        a, b = gear_q(lvl, lo, upgrade, enchant, gem_t, gem_fill), gear_q(lvl, lo + 1, upgrade, enchant, gem_t, gem_fill)
        f = quality - lo
        return {k: a.get(k, 0) * (1 - f) + b.get(k, 0) * f for k in set(a) | set(b)}
    return gear_q(lvl, lo, upgrade, enchant, gem_t, gem_fill)


def gear_q(lvl, quality, upgrade, enchant, gem_t, gem_fill):
    tot = {}

    def add(s, v):
        tot[s] = tot.get(s, 0) + v

    um = 1 + 0.08 * upgrade
    for slot in MAIN_STAT:
        add(MAIN_STAT[slot], main_value(slot, lvl) * (1 + 0.12 * min(quality, 4)) * um)
        roll = 0.925 * (1 + 0.08 * quality)
        if enchant:
            for s in WANTS[slot][:quality]:
                add(s, affix_value(s, lvl) * roll * enchant * um)
        else:   # random stats: each affix is any of ~30, so each useful stat shows up 1/30 of the time
            for s in set(WANT_OFF + WANT_DEF + ["BossDamage", "EliteDamage", "SkillDamage", "DodgeChance"]):
                add(s, quality / ALL_RANDOM * affix_value(s, lvl) * roll * um)
        if gem_t > 0:
            gs, per = GEM_FOR[slot]
            add(gs, SOCKETS[quality] * gem_fill * per * TIER_MULT[gem_t - 1])
    return tot


# ---------------------------------------------------------------- the hero (HeroStats.Compute, SkillTree)
PASSIVE_ORDER = [  # what a player buys, in order, with the level each row opens (SkillTree.RowLevels)
    # 66 points in the tree, 49 at level 50: Blade and Bulwark finished, Crown begun (keystones need 15 / 20
    # points in their branch, SkillTree.KeystonePoints).
    ("honed_edge", 5, 2), ("thick_hide", 5, 2), ("brutal", 5, 5), ("plated", 5, 5), ("savage", 5, 10),
    ("second_wind", 5, 10), ("bloodlust", 5, 15), ("stand_firm", 5, 15), ("executioner", 1, 25), ("unbroken", 1, 25),
    ("thousand_cuts", 1, 35), ("undying", 1, 35), ("focus", 5, 2)]


def passives(level):
    pts, ranks = level - 1, {}
    for nid, mx, req in PASSIVE_ORDER:
        if level < req:
            continue
        r = min(mx, pts)
        ranks[nid] = r
        pts -= r
    return ranks


def hero(level, g, skill_lv):
    r = passives(level)
    attack = 10 + 0.3 * (level - 1) + 0.5 * g.get("Damage", 0)
    dmg = 1 + g.get("DamagePct", 0) / 100 + 0.04 * r.get("honed_edge", 0)
    crit = min(0.75, 0.05 + g.get("CritChance", 0) / 100 + 0.03 * r.get("brutal", 0))
    crit_mult = 1.5 + g.get("CritDamage", 0) / 100 + 0.10 * r.get("savage", 0)
    speed = 1 + g.get("AttackSpeed", 0) / 100
    basic = 1 + g.get("BasicDamage", 0) / 100
    combo = (10 + 10 + 16) / (3 * 0.28)            # WarriorCombat: three hits ~0.84 s at 100% speed
    dps = combo * (1 + 0.08 * (skill_lv - 1)) * basic * attack / 10 * dmg * (1 + crit * (crit_mult - 1)) * speed
    boss_dps = dps * (1 + g.get("BossDamage", 0) / 100)

    hp = (150 + 12 * (level - 1) + g.get("Health", 0)) * (1 + g.get("HealthPct", 0) / 100 + 0.04 * r.get("thick_hide", 0))
    armor = g.get("Armor", 0) + (5 + level // 2) * r.get("plated", 0)
    red = armor / (armor + 100 + 10 * level)
    taken = (1 - red) * (1 - 0.03 * r.get("stand_firm", 0)) * (1 - min(0.5, g.get("DamageReduction", 0) / 100))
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
    """(item level, quality, upgrade, enchant strength, gem tier, gem fill) at checkpoint stage 0..29.
    Gear is kept between checkpoints: on a new difficulty the hero still wears his best old items until the
    drops catch up (a level-50 hero wears anything: Item.RequiredLevel is capped at 50)."""
    if kind == "plain":
        il = max(1, ml - 5)
        q = ramp(stage, [(0, 1.2), (9, 2.3), (19, 2.8), (29, 3.2)])
        up = round(ramp(stage, [(0, 0), (9, 3), (19, 4), (29, 5)]))
        gems = (max(1, gem_tier(ml) - 1), 0.5)
        ench = 0
    elif kind == "invested":
        il = ml
        q = ramp(stage, [(0, 2.0), (9, 3.0), (19, 3.6), (29, 4.0)])
        up = round(ramp(stage, [(0, 2), (9, 5), (19, 7), (29, 8)]))
        gems = (gem_tier(ml), 1.0)
        ench = 1.0
    else:
        il, q, up, gems, ench = ml, LEGENDARY, 10, (5, 1.0), 1.1
    il = max(il, BEST_IL.get((kind, stage - 1), 0))
    BEST_IL[(kind, stage)] = il
    return il, q, up, ench, gems[0], gems[1]


def checkpoints():
    """Hero level along the way (XP curve and monster XP from the location count model), per zone boss."""
    level, xp = 1, 0.0
    out = []
    for d in range(3):
        for z in range(10):
            for loc in range(1, 11):
                t = z * 10 + loc - 1 + 50 * d
                xp += xp_for(t, loc == 10) * (1 + 0.5 * d)
                while level < MAX_LEVEL and xp >= xp_to_next(level):
                    xp -= xp_to_next(level)
                    level += 1
            out.append((d, z, z * 10 + 9 + 50 * d, level))
    return out


def xp_to_next(l):
    return round(CURVE_BASE * l ** CURVE_POW)


def enemies_in(t, boss):
    t0 = t % 50 if t >= 100 else t   # layouts follow the location tier, not the difficulty
    sections = 3 if boss else min(14, 6 + t0 // 12)
    group = 3 + (3 + t0 // 25) / 2
    grunts = sections * (group - 0.5) * 0.85
    brutes = sections * (0.15 + t0 * 0.006) * 0.8
    if not boss and t0 >= 1:
        waves = 3 if t0 > 50 else 2
        grunts += min(2, 1 + t0 // 40) * 0.5 * waves * (3 + t0 // 30)
        grunts += sections * 0.3 * 0.3 * (2 + t0 // 30)
    elites = sections * (0.06 + t0 * 0.003)
    return grunts, brutes, elites


def xp_for(t, boss):
    g, b, e = enemies_in(t, boss)
    k = 1 + t * XP_PER_TIER
    xp = (g * 5 + b * 15 + e * 5 * 4) * k
    if boss:
        xp += 150 * k
    return xp


def row(kind, d, z, t, level, stage):
    ml = monster_level(t)
    il, q, up, ench, gt, gf = profile(kind, stage, ml)
    skill_lv = min(10, 1 + stage)
    dps, boss_dps, hp, taken = hero(level, gear(il, q, up, ench, gt, gf), skill_lv)
    mh, md = monster_hp(t, d), monster_dmg(t, d)
    hits = lambda dmg: hp / max(1e-6, dmg * md * taken)
    return dict(grunt_ttk=GRUNT_HP * mh / dps, elite_ttk=GRUNT_HP * ELITE_HP * mh / dps, boss_ttk=BOSS_HP * mh / boss_dps,
                grunt_hits=hits(GRUNT_DMG), elite_hits=hits(GRUNT_DMG * ELITE_DMG), boss_hits=hits(BOSS_DMG),
                dps=dps, hp=hp, il=il, q="CMREL"[round(q)], up=up)


def fit_curves():
    """Least squares (in log space) of the monster curves to what the invested hero needs at every
    checkpoint: boss dies in 37.5 s, boss kills him in 8.5 hits."""
    cps = list(enumerate(checkpoints()))
    need_hp, need_dmg = [], []
    for stage, (d, z, t, level) in cps:
        a = row("invested", d, z, t, level, stage)
        need_hp.append((t, d, monster_hp(t, d) * 37.5 / a["boss_ttk"]))
        need_dmg.append((t, d, monster_dmg(t, d) * a["boss_hits"] / 8.5))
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
# Average per location of each zone, from LocationBuilder.Plan (10 locations each): chests, secret chests,
# grunts, brutes, elites in groups, ambush enemies, portal enemies.
LAYOUT = {"1-1": (0.8, 0.9, 17.5, 0.9, 0.6, 3.6, 1.2), "1-2": (0.9, 0.9, 19.2, 1.9, 0.5, 4.2, 1.0),
          "1-3": (1.1, 0.9, 24.9, 2.5, 0.7, 4.2, 0.8), "1-4": (0.9, 0.9, 27.8, 2.4, 1.4, 4.0, 0.9),
          "1-5": (1.2, 0.9, 28.6, 4.5, 2.0, 7.2, 1.2), "2-1": (0.9, 0.9, 31.8, 4.5, 1.9, 13.2, 2.7),
          "2-2": (1.6, 0.9, 33.5, 7.8, 1.8, 18.0, 2.8), "3-1": (1.9, 0.9, 41.1, 8.2, 2.8, 10.5, 2.8),
          "3-2": (1.3, 0.9, 42.9, 11.5, 3.1, 16.5, 2.4), "3-3": (1.5, 0.9, 42.0, 13.5, 4.1, 23.4, 5.0)}
BASE_RARITY = [70, 22, 6.5, 1.3, 0.2, 0.12]   # LootTable.BaseRarity
SALVAGE_CRYSTALS = [0, 1, 2, 4, 8, 12]         # TownServices.SalvageCrystals


def salvage_avg(better, tier, d, boss=False):
    w = BASE_RARITY[:]
    for r in range(1, 6):
        w[r] *= better * (1 + d) * ((1 + tier * 0.02) if r >= 3 else 1)
    if boss:
        w[0] = w[1] = 0
    return sum(a * b for a, b in zip(w, SALVAGE_CRYSTALS)) / sum(w)


def crystals_per_location(zone, d):
    """Crystals one location pays on average: drops (elites 1-2, boss 5-8, chests) + salvaging every item."""
    ch, se, g, b, e, am, po = LAYOUT[zone]
    t = ZONES.index(zone) * 10 + 5 + 50 * d
    dm = 1 + 0.4 * d
    drops = e * 1.5 + ch * 0.3 + se * 3 + 6.5 / 10
    items = [((g + am + po) * min(1, 0.07 * dm), 1, False), (b * min(1, 0.18 * dm), 1, False),
             (e * min(1, 0.7 * dm) * 1.3, 2.5, False), (ch * min(1, 0.6 * dm), 1.5, False), (se * 1.5, 3, False), (2.5 / 10, 6, True)]
    return drops + sum(n * salvage_avg(m, t, d, bo) for n, m, bo in items)


def revive_price(z, d):
    """DeathScreen.Price for the middle of zone z (location tier z*10+5), first revive of a visit."""
    return round([7, 9, 11][d] * 1.13 ** ((z * 10 + 5) / 10))


def crystals():
    print("crystals per location (drops + salvage) vs the price of a revive (DeathScreen.Price)")
    for d in range(3):
        print(f"{NAMES[d]:9} " + "  ".join(f"{z} {crystals_per_location(z, d):4.1f}/{revive_price(i, d):<3}" for i, z in enumerate(ZONES)))


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "crystals":
        crystals()
        return
    if len(sys.argv) > 1 and sys.argv[1] == "fitcurve":
        fit_curves()
        return
    fit = len(sys.argv) > 1 and sys.argv[1] == "fit"
    print("hero: invested (forge, enchant, gems)  |  plain / max boss time and boss hits for contrast")
    print("diff      zone  mlvl  lvl  gear      | grunt  elite   boss  | hits: grunt elite boss | plain boss s/hits | max boss s/hits")
    for stage, (d, z, t, level) in enumerate(checkpoints()):
        a, p, m = (row(k, d, z, t, level, stage) for k in ("invested", "plain", "max"))
        print(f"{NAMES[d]:9} {ZONES[z]:5} {monster_level(t):4} {level:4}  {a['q']}{a['il']:>3}+{a['up']:<2}  |"
              f" {a['grunt_ttk']:5.2f}s {a['elite_ttk']:5.2f}s {a['boss_ttk']:5.1f}s |"
              f" {a['grunt_hits']:7.0f} {a['elite_hits']:5.0f} {a['boss_hits']:4.1f} |"
              f" {p['boss_ttk']:7.1f}s {p['boss_hits']:5.1f}  | {m['boss_ttk']:6.1f}s {m['boss_hits']:5.1f}"
              + (f"   fit hp x{37.5 / a['boss_ttk']:.2f} dmg x{a['boss_hits'] / 8.5:.2f}" if fit else ""))
    need = sum(xp_to_next(l) for l in range(1, MAX_LEVEL))
    total = sum(xp_for(t, loc == 10) for t in range(100) for loc in [t % 10 + 1])
    print(f"\nXP: one Normal clear {total:,.0f}; level 1->50 needs {need:,.0f}")


if __name__ == "__main__":
    main()
