"""
A free player from a new game: no Crown Shop, nothing bought with money. Many random runs through Normal,
Nightmare and Hell, location by location, with the game's drop, gold, crystal, crafting and town prices;
the hero's fighting power comes from balance_sim.py (HeroStats, monster curves), so both stay in step.

What the free player does (a careful player, not a perfect one):
  - starts with the Rusted Blade (Inventory.GiveStarter), 3 healing draughts, no gold;
  - wears the best of what drops (LootTable.Roll: chances, qualities, featured slots, level = min(location, hero));
  - salvages everything else (scrap, crystals, a little gold) and crafts at the Armorer when he has 5 of the
    zone's material, the scrap and the gold (Crafting.Craft: Epic/Legendary/Mythic of the zone's level),
    into whichever slot gains most;
  - spends the rest of his gold at the Enchanter on +1..+10 (TownServices.Upgrade, with the real chances)
    and at the Blacksmith raising old items (RaiseGold), always the step that gains most per gold;
  - sets the gems he finds (Gems.Roll; a wrong kind is shattered for dust, so a gem counts 75%);
  - buys back 2 healing draughts per location; reads every tome into his main skill;
  - never re-rolls stats or prefixes, never buys from the Merchant ("reroll": re-rolls until two of the
    slot's wanted stats are on; it costs the gold the forge needs and comes out weaker).
  - Before a zone boss that is a wall (boss_ttk > WALL_S or fewer than WALL_HITS hits to die) he farms the
    zone's last location again, up to MAX_FARM times: the count of such repeats is the grind the game asks.

Run:  python Tools/free_run.py [runs] [reroll]        (default 200 runs; prints median and the unlucky 10% per zone boss)
"""
import math
import random
import statistics
import sys

import balance_sim as bs

B = bs.B
SLOTS = list(bs.MAIN_STAT)
USEFUL = sorted(set(bs.WANT_OFF + bs.WANT_DEF + ["BossDamage", "EliteDamage", "SkillDamage", "DodgeChance"]))
ALL_STATS = USEFUL + [f"other{i}" for i in range(bs.ALL_RANDOM - len(USEFUL))]   # stats the model does not count
FEATURED = {"1-1": ("weapon", "boots"), "1-2": ("helmet", "amulet"), "1-3": ("ring", "gloves"), "1-4": ("armor", "gloves"),
            "1-5": ("ring", "amulet"), "2-1": ("weapon", "gloves"), "2-2": ("armor", "helmet"), "3-1": ("weapon", "armor"),
            "3-2": ("amulet", "helmet"), "3-3": ("ring", "weapon")}
QUEST_GOLD = [80, 120, 160, 220, 300, 380, 460, 560, 650, 900]       # Quests: main story, Normal only
QUEST_CRYSTALS = [5, 6, 7, 8, 10, 12, 14, 16, 18, 25]
SIDE = {0: (90, 3), 3: (250, 8), 5: (420, 10), 7: (600, 20)}         # side quests by zone (gold, crystals)
WALL_S, WALL_HITS, MAX_FARM = 150.0, 3.0, 40
HARD_S, HARD_HITS = 110.0, 4.0
FORGE = B["UpgradeGold"]   # TownServices.UpgradeGold
REROLL = "reroll" in sys.argv


# ---------------------------------------------------------------- items
def rarity_weights(src, tier, d):   # LootTable.RarityWeights (magic find 0)
    w = bs.base_rarity(tier)
    better = {"elite": 2.5, "boss": 6, "secret": 3, "chest": 1.5}.get(src, 1) * bs.REWARD[d]
    for r in range(1, 6):
        w[r] *= better
    if src == "boss":
        w[0] = w[1] = 0
    return w


def sockets(q, rng):   # Gems.RollSockets
    return [int(rng.random() < .15), int(rng.random() < .5), 1 + int(rng.random() < .35), 2, 2 + int(rng.random() < .4), 1 + int(rng.random() < .5)][q]


def make_item(slot, q, lvl, rng):
    """ItemGen.Make: main stat + (int)quality random affixes out of ~30. A unique counts as Mythic with good stats."""
    unique = q == 5
    n = min(q, 4)
    aff = rng.sample(bs.WANTS[slot], n) if unique else rng.sample(ALL_STATS, n)
    return dict(slot=slot, q=min(q, 4), lvl=lvl, up=0, aff=aff, sock=sockets(q, rng), raised=0, rar=q)


def item_stats(it, gem_tiers):
    um = 1 + 0.08 * it["up"]
    out = {bs.MAIN_STAT[it["slot"]]: bs.main_value(it["slot"], it["lvl"]) * (1 + 0.12 * it["q"]) * um}
    roll = 0.925 * (1 + 0.08 * it["q"])
    for s in it["aff"]:
        out[s] = out.get(s, 0) + bs.affix_value(s, it["lvl"]) * roll * um
    gs, per = bs.GEM_FOR[it["slot"]]
    for t in gem_tiers[:it["sock"]]:
        out[gs] = out.get(gs, 0) + 0.75 * per * bs.TIER_MULT[t - 1]
    return out


def sell_rarity(it):
    return it["rar"]


# ---------------------------------------------------------------- the run
class Run:
    def __init__(self, seed):
        self.rng = random.Random(seed)
        self.level, self.xp = 1, 0.0
        self.gold, self.crystals, self.scrap = 0, 0, 0
        self.gems = []          # tiers, best first when set
        self.tome_pts, self.skill = 0, 1
        self.mats = 0
        self.zone_seen = -1
        starter = dict(slot="weapon", q=0, lvl=1, up=0, aff=[], sock=0, raised=0, rar=0)
        self.eq = {"weapon": starter}
        self.spent = dict(upgrade=0, raise_=0, craft=0, reroll=0, potions=0)
        self.farm = 0
        self.cry = dict(elite=0, boss=0, chest=0, secret=0, salvage=0, quest=0, spent_forge=0)

    # power of the hero with a given equipment
    def gear(self, eq):
        tiers = sorted(self.gems, reverse=True)
        tot, k = {}, 0
        for s in SLOTS:
            it = eq.get(s)
            if not it:
                continue
            st = item_stats(it, tiers[k:k + it["sock"]])
            k += it["sock"]
            for a, v in st.items():
                tot[a] = tot.get(a, 0) + v
        return tot

    def power(self, eq):
        dps, _, hp, taken = bs.hero(self.level, self.gear(eq), self.skill)
        return math.log(dps) + math.log(hp / taken)

    def offer(self, it):
        """Wear it if it makes the hero stronger, otherwise salvage it."""
        if it["lvl"] > self.level:
            return self.salvage(it)
        old = self.eq.get(it["slot"])
        trial = dict(self.eq)
        trial[it["slot"]] = it
        if old is None or self.power(trial) > self.power(self.eq):
            self.eq = trial
            if old:
                self.salvage(old)
        else:
            self.salvage(it)

    def salvage(self, it):   # TownServices.Salvage*
        c = int(B["SalvageCrystals"][it["rar"]]) + it["up"] // 2
        self.crystals += c
        self.cry["salvage"] += c
        self.gold += 2 + it["lvl"] // 2
        self.scrap += 3 + it["lvl"] // 3 + it["rar"] * 2 + it["up"]

    def empty(self, at):   # LootTable.EmptySlots, in the first EarlyDropLocations locations
        return [s for s in SLOTS if s not in self.eq] if at < B["EarlyDropLocations"] else []

    def drop(self, src, zone, tier, d, at=99):
        ml = bs.monster_level(tier)
        lvl = min(ml, self.level)
        n = 2 + self.rng.randrange(2) if src == "boss" else 1
        for _ in range(n):
            q = random_pick(rarity_weights(src, tier, d), self.rng)
            feat = FEATURED[zone]
            w = [3 if s in feat else 1 for s in SLOTS]
            empty = self.empty(at)
            slot = self.rng.choice(empty) if empty else self.rng.choices(SLOTS, w)[0]
            self.offer(make_item(slot, q, lvl, self.rng))

    def location(self, d, z, loc):
        t = bs.power_tier(z * 10 + loc, d)
        zone = bs.ZONES[z]
        c = bs.COUNTS[z * 10 + loc]
        boss = loc == 9
        dm = bs.REWARD[d]
        r = self.rng
        mobs = int(c["grunts"] + c["ambush"] + c["portal"])
        elites, brutes = int(round(c["elites"])), int(round(c["brutes"]))
        value = 1 + t // 6                                            # Enemy.OnDied coins
        self.gold += value * (2 * mobs + 4 * brutes + 8 * elites + (40 if boss else 0))
        self.gold += value * (8 * int(round(c["chests"])) + 16 * int(round(c["secrets"])))
        ce, cb = sum(1 + r.randrange(2) for _ in range(elites)), (5 + r.randrange(4) if boss else 0)
        cc, cs = sum(r.random() < .3 for _ in range(int(round(c["chests"])))), int(B["SecretChestCrystals"]) * int(round(c["secrets"]))
        cm = bs.crystal_mult(t, d)                                    # Balance.Crystals
        ce, cb, cc, cs = (int(v * cm + r.random()) for v in (ce, cb, cc, cs))
        self.crystals += ce + cb + cc + cs
        for k, v in (("elite", ce), ("boss", cb), ("chest", cc), ("secret", cs)):
            self.cry[k] += v
        # items
        for src, cnt, p in (("monster", mobs - elites, B["DropMonster"]), ("brute", brutes, B["DropBrute"]),
                            ("elite", elites, B["DropElite"]), ("chest", int(round(c["chests"])), B["DropChest"]),
                            ("secret", int(round(c["secrets"])), 1.0)):
            for _ in range(cnt):
                at = z * 10 + loc
                chance = min(1, p * dm * (B["EarlyDropMult"] if at < B["EarlyDropLocations"] else 1))   # LootTable.DropChance
                if r.random() < max(chance, B["DressDropChance"] if self.empty(at) else 0):
                    self.drop(src, zone, t, d, at)
        if boss:
            self.drop("boss", zone, t, d)
        # gems, materials, tomes
        ml = bs.monster_level(t)
        for cnt, p in ((mobs - elites, B["GemMonster"]), (brutes, B["GemBrute"]), (elites, B["GemElite"]), (int(boss), 1)):
            for _ in range(cnt):
                if r.random() < p:
                    self.gems.append(max(1, min(5, 1 + ml // 26 + (r.random() < .15) - (r.random() < .3))))
        if z != self.zone_seen:
            self.mats, self.zone_seen = 0, z                        # each zone has its own material
        self.mats += sum(r.random() < B["MaterialMonster"] for _ in range(mobs - elites)) + sum(r.random() < B["MaterialBrute"] for _ in range(brutes))
        self.mats += sum(2 + r.randrange(2) for _ in range(elites)) + (5 if boss else 0)
        kind = lambda: r.choices((1, 3, 8), B["TomeKind"])[0]          # SkillBooks.RollKind: Minor / Greater / Ancient
        self.tome_pts += sum(kind() for _ in range(mobs - elites) if r.random() < B["TomeMonster"]) + sum(kind() for _ in range(elites) if r.random() < .15)
        self.tome_pts += sum(r.random() < .3 for _ in range(int(round(c["secrets"]))))
        if boss:
            self.tome_pts += 8 if r.random() < .3 else 3
        # experience (Enemy.OnDied)
        self.xp += bs.xp_for(z * 10 + loc, boss, d)
        while self.level < bs.MAX_LEVEL and self.xp >= bs.xp_to_next(self.level):
            self.xp -= bs.xp_to_next(self.level)
            self.level += 1
        if boss and d == 0:
            self.gold += QUEST_GOLD[z]
            self.crystals += QUEST_CRYSTALS[z]
            self.cry["quest"] += QUEST_CRYSTALS[z] + (SIDE[z][1] if z in SIDE else 0)
            if z in SIDE:
                self.gold += SIDE[z][0]
                self.crystals += SIDE[z][1]
        # two healing draughts bought back
        pot = 2 * round(8 + 1.5 * self.level)
        self.gold -= pot
        self.spent["potions"] += pot
        self.town(d, z)

    def town(self, d, z):
        # skill tomes into the main skill (SkillBooks.Cost)
        while self.skill < 10 and self.tome_pts >= 1 + self.skill * (self.skill - 1) // 2:
            self.tome_pts -= 1 + self.skill * (self.skill - 1) // 2
            self.skill += 1
        # crafting (Crafting.Craft) into the slot that gains most
        zl = bs.monster_level(bs.power_tier(z * 10 + 9, d))
        while self.mats >= 5 and self.scrap >= 20 + zl and self.gold >= 100 + 20 * zl and zl <= self.level:
            self.mats -= 5
            self.scrap -= 20 + zl
            self.gold -= 100 + 20 * zl
            self.spent["craft"] += 100 + 20 * zl
            q = 2 + random_pick([60, 30, 10], self.rng)
            base = self.power(self.eq)
            best, gain = None, -1
            for s in SLOTS:
                it = make_item(s, q, zl, self.rng)
                trial = dict(self.eq)
                trial[s] = it
                g = self.power(trial) - base
                if g > gain:
                    best, gain = it, g
            self.offer(best)
        # re-roll stats (TownServices.Enchant) until at least two of the slot's wanted stats are on the item
        if REROLL:
            for s, it in self.eq.items():
                want = min(it["q"], 2)
                tries = 0
                while it["rar"] in (1, 2, 3, 4) and sum(a in bs.WANTS[s] for a in it["aff"]) < want and tries < 40:
                    cost, cry = 10 * it["lvl"] + 20, 1 + it["rar"]
                    if self.gold < cost or self.crystals < cry:
                        break
                    self.gold -= cost
                    self.crystals -= cry
                    self.spent["reroll"] += cost
                    it = dict(it, aff=self.rng.sample(ALL_STATS, it["q"]))
                    self.eq[s] = it
                    tries += 1
        # forge and raise: the best gain per gold, while gold lasts
        while True:
            base = self.power(self.eq)
            best = None
            for s, it in self.eq.items():
                if it["up"] < 10:
                    cost = FORGE * (it["lvl"] + 5) * (it["up"] + 1) * (1 + it["rar"] * 0.3)
                    cry = 0 if it["up"] < 4 else it["up"] - 2
                    chance = 1 if it["up"] < 5 else [.8, .65, .5, .35, .25][min(it["up"] - 5, 4)]
                    if cost <= self.gold and cry <= self.crystals:
                        trial = dict(self.eq)
                        trial[s] = dict(it, up=it["up"] + 1)
                        ratio = (self.power(trial) - base) * chance / cost
                        if best is None or ratio > best[0]:
                            best = (ratio, "up", s, cost, cry, chance)
                room = self.level - it["lvl"]
                if room >= 3:
                    n = min(room, 10)
                    cost = sum(B["RaiseGold"] * (it["lvl"] + i + 5) * (1 + it["rar"] * 0.3) * B["RaiseGrowth"] ** (it["raised"] + i) for i in range(n))
                    if cost <= self.gold:
                        trial = dict(self.eq)
                        trial[s] = dict(it, lvl=it["lvl"] + n, raised=it["raised"] + n)
                        ratio = (self.power(trial) - base) / cost
                        if best is None or ratio > best[0]:
                            best = (ratio, "raise", s, cost, n, 1)
            if best is None or best[0] <= 0:
                break
            _, kind, s, cost, extra, chance = best
            cost = int(round(cost))
            self.gold -= cost
            if kind == "up":
                self.crystals -= extra
                self.cry["spent_forge"] += extra
                self.spent["upgrade"] += cost
                if self.rng.random() < chance:
                    self.eq[s] = dict(self.eq[s], up=self.eq[s]["up"] + 1)
            else:
                self.spent["raise_"] += cost
                self.eq[s] = dict(self.eq[s], lvl=self.eq[s]["lvl"] + extra, raised=self.eq[s]["raised"] + extra)

    def fight(self, d, z, loc=9):
        t = bs.power_tier(z * 10 + loc, d)
        dps, boss_dps, hp, taken = bs.hero(self.level, self.gear(self.eq), self.skill)
        md = bs.monster_dmg(t, d)
        return dict(level=self.level, ml=bs.monster_level(t),
                    grunt_ttk=bs.GRUNT_HP * bs.monster_hp(t, d) / dps,
                    grunt_hits=hp / (bs.GRUNT_DMG * md * taken),
                    boss_ttk=bs.BOSS_HP * bs.monster_hp(t, d, True) / boss_dps,
                    boss_hits=hp / (bs.BOSS_DMG * bs.monster_dmg(t, d, True) * taken),
                    gear=self.eq_summary(), gold=self.gold, crystals=self.crystals, skill=self.skill)

    def eq_summary(self):
        its = [self.eq.get(s) for s in SLOTS]
        worn = [i for i in its if i]
        return dict(slots=len(worn), q=sum(i["q"] for i in worn) / 7, up=sum(i["up"] for i in worn) / 7,
                    lvl=sum(i["lvl"] for i in worn) / max(1, len(worn)))


def random_pick(w, rng):
    return rng.choices(range(len(w)), w)[0]


def wall(f):
    return f["boss_ttk"] > WALL_S or f["boss_hits"] < WALL_HITS


def play(seed):
    """One way over the map on Normal: a location is played again while the hero is more than bs.LAG levels under the
    next one (at most bs.MAX_PASSES times), and the zone's last location before a boss that is a wall. Rows: each zone
    boss as he meets it on Normal, Hard and Hell."""
    run = Run(seed)
    rows = []
    for z in range(10):
        replays = 0
        for loc in range(9):
            run.location(0, z, loc)
            nxt, passes = bs.map_level(z * 10 + loc + 1), 1
            while run.level < nxt - bs.LAG and passes < bs.MAX_PASSES:
                run.location(0, z, loc)
                passes += 1
                replays += 1
        farmed = 0
        while wall(run.fight(0, z)) and farmed < MAX_FARM:
            run.location(0, z, 8)
            farmed += 1
        for d in range(3):
            f = run.fight(d, z)
            f["farm"], f["replays"] = farmed, replays
            rows.append(f)
        run.location(0, z, 9)
    return rows, run


def main():
    n = next((int(a) for a in sys.argv[1:] if a.isdigit()), 200)
    runs = [play(s) for s in range(n)]
    print(f"free player, {n} runs. Before each zone boss: median (unlucky 10%)."
          f"  farm = repeats of the zone's last location needed (wall: boss > {WALL_S:.0f} s or < {WALL_HITS:.0f} hits)")
    print("diff      zone mlvl  lvl  slots  q   +up  skill | grunt s  hits | boss s          hits        | farm        | ok")
    for i in range(30):
        z, d = divmod(i, 3)
        fs = [r[0][i] for r in runs]

        def med(k):
            return statistics.median(f[k] for f in fs)

        def p(k, hi):   # the unlucky tail: the 10% worst
            v = sorted(f[k] for f in fs)
            return v[int(len(v) * 0.9)] if hi else v[int(len(v) * 0.1)]
        hard = med("boss_ttk") > HARD_S or med("boss_hits") < HARD_HITS
        mark = "WALL" if med("farm") > 0 else "hard" if hard else "ok"
        g = [f["gear"] for f in fs]
        print(f"{bs.NAMES[d]:9} {bs.ZONES[z]:4} {fs[0]['ml']:4} {med('level'):4.0f}  {statistics.median(x['slots'] for x in g):4.0f}"
              f" {statistics.median(x['q'] for x in g):4.1f} {statistics.median(x['up'] for x in g):4.1f}  {med('skill'):4.0f} |"
              f" {med('grunt_ttk'):6.2f} {med('grunt_hits'):5.1f} | {med('boss_ttk'):6.1f} ({p('boss_ttk', True):6.1f}) {med('boss_hits'):4.1f} ({p('boss_hits', False):4.1f}) |"
              f" {med('farm'):4.0f} ({p('farm', True):3.0f})  | {mark}" + (f"   replays {med('replays'):.0f}" if d == 0 else ""))
    last = [r[1] for r in runs]
    sp = {k: statistics.median(r.spent[k] for r in last) for k in last[0].spent}
    print("\nmedian gold spent over the game: " + ", ".join(f"{k.rstrip('_')} {v:,.0f}" for k, v in sp.items())
          + f";  crystals left {statistics.median(r.crystals for r in last):,.0f}")
    print("median crystals over the game by source: " + ", ".join(f"{k} {statistics.median(r.cry[k] for r in last):,.0f}" for k in last[0].cry))


if __name__ == "__main__":
    main()
