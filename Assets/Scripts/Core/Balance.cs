namespace Uncrowned.Core
{
    /// <summary>
    /// The balance numbers in one place. Tools/balance_sim.py reads this file (name = value), so the model always
    /// uses what the game uses: change a number here, run the model, look at the table.
    /// </summary>
    public static class Balance
    {
        // ---- hero (HeroStats.Compute)
        public const float HeroHealth = 5000f, HeroHealthPerLevel = 25f;
        /// <summary>Health back every second at level 1, before gear and passives; grows with LevelPower.</summary>
        public const float HeroRegen = 2f;
        /// <summary>Resting (HeroStatus): after RestDelay seconds without taking or dealing a hit the hero gets back RestRegen of
        /// his maximum health a second, until the next hit either way. Bloodbound turns it off (2026-12-15).</summary>
        public const float RestDelay = 5f, RestRegen = 0.1f;
        /// <summary>Passive points a new hero has at level 1, on top of one per level.</summary>
        public const int StartPoints = 5;
        public const float HeroAttack = 80f, HeroAttackPerLevel = 1.2f;
        /// <summary>Share of an item's damage roll that becomes attack power.</summary>
        public const float GearDamageShare = 0.42f;

        // ---- monsters (Enemy.Create): health and damage at tier 0
        public const float GruntHealth = 800f, BruteHealth = 3200f, BossHealth = 18200f;   // bosses 2026-12-15: -35% (was 28000)
        /// <summary>Grunts and brutes hit 1.3 times softer, twice on 2026-12-09 (260/520 -> 200/400 -> 154/308); bosses untouched.</summary>
        public const float GruntDamage = 154f, BruteDamage = 308f, BossDamage = 330f;
        public const float EliteHealthMult = 4f, EliteDamageMult = 1.8f;

        // Growth with the power tier t (WorldMapData.PowerTier, 0..198): 1 + A t + B t^2, then the difficulty's multiplier (Enemy.ApplyTier).
        public const float MobHealthA = 0.06f, MobHealthB = 0.0105f;
        /// <summary>
        /// Grunts and brutes (not bosses) have this share of their health at level 1, rising evenly to all of it at level
        /// MobHealthFull: a grunt falls to 3-4 blows early and is at its full toughness from there on (2026-12-16: 50, was 150).
        /// </summary>
        public const float MobHealthEarly = 0.42f, MobHealthFull = 50f;
        public static float MobHealthShare(int level) => UnityEngine.Mathf.Lerp(MobHealthEarly, 1f, (level - 1) / (MobHealthFull - 1f));
        public const float MobDamageA = 0.1f, MobDamageB = 0.0042f;
        /// <summary>Every monster's health and damage on top (2026-12-09): the real passive tree (Tools/tree_build.py) is
        /// far stronger than the averaged one the curves were fitted to; the tree was cut a little, the monsters raised a little.</summary>
        public const float MobHealthBoost = 1.3f, MobDamageBoost = 1.1f;
        /// <summary>
        /// Bosses live longer on top (2026-12-09: boss fights should be long; a dodge roll is coming): BossHealthBoost up
        /// to level BossBoostFrom, down evenly to BossHealthBoostLate at BossBoostUntil and after, so a free player late
        /// in the map is not made to farm before every boss (Tools/free_run.py).
        /// </summary>
        public const float BossHealthBoost = 1.5f, BossHealthBoostLate = 1.1f, BossBoostFrom = 40f, BossBoostUntil = 80f;
        public static float BossBoost(int level) =>
            UnityEngine.Mathf.Lerp(BossHealthBoost, BossHealthBoostLate, (level - BossBoostFrom) / (BossBoostUntil - BossBoostFrom));
        /// <summary>
        /// From level HighFrom monsters hit softer, evenly down to these shares at level 150 (bosses HighBossDamage): the
        /// levels 100..150 were tuned for a third playthrough, now one map has them (Tools/free_run.py).
        /// </summary>
        public const float HighFrom = 60f, HighDamage = 0.45f, HighBossDamage = 0.4f;
        public static float HighDamageMult(int level, bool boss)
        {
            float k = UnityEngine.Mathf.Clamp01((level - HighFrom) / (150f - HighFrom));
            return UnityEngine.Mathf.Lerp(1f, boss ? HighBossDamage : HighDamage, k);
        }

        // ---- the map and the difficulties
        /// <summary>
        /// Monster level of a map location (tier 0..99): one level a location up to tier MapLevelFlat, then the steps grow
        /// to two and three, so the last location is level 150 (MapLevelExtra levels more than one a location).
        /// </summary>
        public const float MapLevelFlat = 50f, MapLevelExtra = 50f;
        public static int MapLevel(int tier)
        {
            float over = UnityEngine.Mathf.Max(0f, tier - MapLevelFlat) / (99f - MapLevelFlat);
            return UnityEngine.Mathf.RoundToInt(1f + tier + MapLevelExtra * over * over);
        }
        /// <summary>Normal, Hard, Hell (picked per run on the map): monsters' health, their damage, and every reward
        /// (drop chances, better qualities, gold, crystals, experience) are multiplied by these. Monster level stays.</summary>
        public static readonly float[] DifficultyHealth = { 1f, 1.5f, 2.5f };
        public static readonly float[] DifficultyDamage = { 1f, 1.5f, 2f };
        public static readonly float[] DifficultyReward = { 1f, 1.5f, 2.5f };
        public static float Toughness => DifficultyHealth[GameState.Difficulty];
        public static float Strength => DifficultyDamage[GameState.Difficulty];
        public static float Reward => DifficultyReward[GameState.Difficulty];
        /// <summary>Chance of an abyss key from any monster (Hell takes GameState.HellKeys per run).</summary>
        public const float KeyMonster = 0.05f;

        /// <summary>
        /// From this level on every level makes the hero (attack, health) and the monsters (health, damage) this much
        /// stronger, compounded. The monsters' step is a little bigger (high levels get harder), and ten levels above the hero they are a wall.
        /// </summary>
        public const float LevelPowerFrom = 20f, LevelPowerStep = 0.035f, MobLevelPowerStep = 0.04f;
        public static float LevelPower(int level) => Power(LevelPowerStep, level);
        public static float MobLevelPower(int level) => Power(MobLevelPowerStep, level);
        static float Power(float step, int level) => UnityEngine.Mathf.Pow(1f + step, UnityEngine.Mathf.Max(0f, level - LevelPowerFrom));

        // ---- how monsters fight
        public const float GruntSpeed = 3f, BruteSpeed = 2.2f, BossSpeed = 1.9f;
        public const float GruntWindup = 0.35f, BruteWindup = 0.55f, BossWindup = 0.8f;   // boss 2026-12-15: was 0.6
        public const float GruntReach = 1.2f, BruteReach = 1.8f;
        /// <summary>Seconds between swings (after the wind-up).</summary>
        public const float MobCooldown = 0.9f, BossCooldown = 1.5f;   // boss 2026-12-15: was 0.65
        public const float AggroRange = 15f;
        /// <summary>The calm start of Act I's locations (StageDirector): nobody stands nearer to the way in than CalmFrom, and those
        /// before CalmUntil notice the hero only from CalmAggro. So he starts the first fight himself (2026-12-17; Act I only).</summary>
        public const float CalmFrom = 16f, CalmUntil = 30f, CalmAggro = 7f;
        /// <summary>Seconds between a flyer's volleys.</summary>
        public const float FlyerShotMin = 2.08f, FlyerShotMax = 2.86f;   // 1.3 times slower (2026-12-09; was 1.6..2.2)
        /// <summary>Share of its damage each ball of a flyer's volley deals: the three balls together are one melee hit.</summary>
        public const float FlyerShotDamage = 1f / 3f;
        /// <summary>A flyer shoots only from further than this; nearer it comes down (at FlyerSinkSpeed at most) and bites.</summary>
        public const float FlyerShootFrom = 5f, FlyerSinkSpeed = 1.5f;

        /// <summary>
        /// Of all the monsters of one kind only Casters at a time use the attacks that reach further than this (its volley and
        /// its MobMoves attack); the rest come in and hit. (2026-12-17: two of a kind, was one.)
        /// The turn passes on when the caster dies or is left further behind than AggroRange.
        /// </summary>
        public const float RangedFrom = 3f;
        public const int Casters = 2;

        // ---- bosses: seconds between special moves (BossMoves), normal and below half health; King Aurelian's pauses
        // 2026-12-09: moves 1.3 times more often, twice (was 2.3-3.2 / 1.3-2 s, each move again after 6 s)
        // 2026-12-10: 1.3 times more often again (was 1.36-1.89 / 0.77-1.18 s)
        public const float BossMoveMin = 1.05f, BossMoveMax = 1.45f, BossMoveRageMin = 0.59f, BossMoveRageMax = 0.91f;
        /// <summary>Telegraphs are this much shorter than before, still long enough to step out.</summary>
        public const float BossTelegraph = 0.85f;
        /// <summary>Size of the bosses' area moves: BossMoves rings, fronts, strikes and their spacing; King Aurelian's Smash, Sweep
        /// and Edict (its eye and pillar are drawn 1.5 wide by Tools/ArtGen/king_fx.py). 2026-12-10: 1.5 (was 1).</summary>
        public const float BossAoe = 1.5f;
        /// <summary>King Aurelian's pause after each move; 2026-12-10: 1.3 times shorter (was 0.5 / 0.25 s).</summary>
        public const float KingPause = 0.38f, KingPauseRage = 0.19f, KingGuardEvery = 6f;
        /// <summary>A zone boss picks its area moves (rings, strikes from above, spells, Bone Spit, Burrow) this many times
        /// as often as the others among the moves that fit the distance (2026-12-10).</summary>
        public const int BossAoeWeight = 2;
        /// <summary>King Aurelian in his old armour (phase 2, below half health) takes this share of every hit: armour +20%.</summary>
        public const float KingArmourTaken = 0.8f;
        /// <summary>King Aurelian's Mirror Dome (phase 1): first KingReflectFirst s into the fight, then KingReflectCooldown s
        /// after the last cast has ended; the dome stands exactly KingReflectTime s, he takes no damage under it and every
        /// blow on it costs the hero KingReflectCost of his max health.</summary>
        public const float KingReflectFirst = 12f, KingReflectCooldown = 20f, KingReflectTime = 5f, KingReflectCost = 0.05f;
        /// <summary>Distance switch (Docs/BossAttacks.md): melee moves up to BossNear, ranged from BossFar, either in between;
        /// a hero who stays far for BossKiteTime gets a ranged move at once. Each move waits BossMoveCooldown before it repeats.</summary>
        public const float BossNear = 4f, BossFar = 7f, BossKiteTime = 3f, BossMoveCooldown = 2.7f;   // 2026-12-10: was 3.5
        /// <summary>The High Seer's Blink brings him out this far from the hero, still on the screen (2026-12-17: was the far wall,
        /// up to two screens away).</summary>
        public const float BossBlink = 7f;
        /// <summary>A move's hit as a share of the boss's swing: light, mid, heavy.</summary>
        public const float BossHitLight = 1.2f, BossHitMid = 1.3f, BossHitHeavy = 1.5f;
        /// <summary>What the moves do to the hero: seconds of root, stun, slow (and how slow), blind; pull speed; burning floor.</summary>
        public const float BossRootTime = 1f, BossStunTime = 0.6f, BossSlowTime = 1.5f, BossSlow = 0.5f, BossBlindTime = 2f;
        public const float BossPullSpeed = 3.5f, BossFireTime = 3f, BossFireDps = 0.3f;
        /// <summary>Mother of Murmurs heals this share of her health per Embrace; Halvard's guard lasts BossGuardTime and lets BossGuardBlock through.</summary>
        public const float BossEmbraceHeal = 0.04f, BossGuardTime = 1.5f, BossGuardBlock = 0.1f, BossEchoDelay = 1f;

        // ---- drop chances (LootTable, Gems, Crafting, SkillBooks), all times the difficulty's Reward
        public const float DropMonster = 0.015f, DropBrute = 0.06f, DropElite = 0.4f, DropChest = 0.35f;
        /// <summary>The map's first EarlyDropLocations locations drop gear EarlyDropMult times as often (any quality), so a new hero dresses quickly.</summary>
        public const int EarlyDropLocations = 5;
        public const float EarlyDropMult = 1.4f;
        /// <summary>In those locations, while the hero has nothing for some slot, every monster drops gear at least this often
        /// and the drop is for an empty slot: he leaves the first location dressed (2026-12-15).</summary>
        public const float DressDropChance = 0.35f;
        /// <summary>Share of dropped gear (not uniques) that comes with a prefix (ItemPrefixes).</summary>
        public const float PrefixChance = 0.22f;
        public const float GemMonster = 0.01f, GemBrute = 0.04f, GemElite = 0.25f;
        public const float MaterialMonster = 0.05f, MaterialBrute = 0.12f;
        public const float TomeMonster = 0.004f;
        /// <summary>A tome dropped by a monster or an elite is Minor, Greater or Ancient with these chances.</summary>
        public static readonly float[] TomeKind = { 0.5f, 0.35f, 0.15f };

        // ---- quality of dropped gear (LootTable.RarityWeights): weights of Common, Rare, Epic, Legendary, Mythic, Unique
        // (as the player sees them) at the map's first location (level 1) and its last (level 150), in between in step;
        // elites, bosses, chests, magic find and the difficulty then raise every quality above Common on top.
        public static readonly float[] RarityFirst = { 70f, 22f, 6.5f, 1.3f, 0.3f, 0.2f };
        public static readonly float[] RarityLast = { 30f, 28f, 25f, 11f, 4f, 2f };

        // ---- abyss crystals: income is kept near what revives and the Enchanter's +5..+10 cost, so they stay worth something
        /// <summary>Crystals from salvaging an item, by quality (Common, Rare, Epic, Legendary, Mythic, Unique as the player sees them).</summary>
        public static readonly int[] SalvageCrystals = { 0, 0, 1, 1, 3, 5 };
        /// <summary>Crystals in a hidden chest (a plain chest gives 1 in 30% of cases).</summary>
        public const int SecretChestCrystals = 1;
        /// <summary>Crystals from monsters and chests grow by this share per power tier (x1.4 at the last location), then times the difficulty's Reward; better drops add more through salvage.</summary>
        public const float CrystalPerTier = 0.002f;
        /// <summary>`n` crystals grown for the tier, rounded at random so the average stays exact.</summary>
        public static int Crystals(int n, int tier)
        {
            float v = n * (1f + CrystalPerTier * tier) * Reward;
            int whole = (int)v;
            return whole + (UnityEngine.Random.value < v - whole ? 1 : 0);
        }

        /// <summary>The price of a revive grows by this factor per zone (DeathScreen.Price): about two locations pay for one.</summary>
        public const float RevivePriceGrowth = 1.05f;

        // ---- the Blacksmith raises an item's level: RaiseGold x (level + 5) x quality, times RaiseGrowth for every level this
        // item was raised already, so in the end a fresh find is cheaper than the old favourite (TownServices.RaiseGold)
        public const float RaiseGold = 8f, RaiseGrowth = 1.1f;

        /// <summary>The Enchanter's +1..+10: UpgradeGold x (level + 5) x (upgrade + 1) x quality (TownServices.UpgradeGold).</summary>
        public const float UpgradeGold = 10f;

        // ---- experience (Enemy.OnDied, HeroProgress.XpToNext)
        public const float GruntXp = 5f, BruteXp = 15f, BossXp = 150f, EliteXpMult = 4f;
        /// <summary>Monster experience grows by this share per power tier.</summary>
        public const float XpPerTier = 0.06f;
        /// <summary>
        /// On top, everything in experience (monsters, quests, the price of a level) grows by this share per level, compounded.
        /// On locations of the hero's level nothing changes; those 10 levels below give about half of it, 40 below next to
        /// nothing, so no one levels on weak monsters (2026-12-17: a level-90 hero got a quarter of a level from 1-1 in Hell).
        /// </summary>
        public const float XpGrowth = 0.07f;
        public static float XpPower(int level) => UnityEngine.Mathf.Pow(1f + XpGrowth, level - 1);
        /// <summary>A monster above the hero's level gives this much more experience per level of difference, XpAboveMax more at
        /// most: late in the map, where locations step two and three levels, going on pays better than repeating (2026-12-17).</summary>
        public const float XpAbove = 0.2f, XpAboveMax = 1f;
        /// <summary>What a monster's experience is multiplied by for its level and the hero's.</summary>
        public static float MonsterXp(int level, int hero) => XpPower(level) * (1f + UnityEngine.Mathf.Clamp(XpAbove * (level - hero), 0f, XpAboveMax));
        /// <summary>
        /// Experience to the next level: about what one Normal pass of the location of that monster level gives
        /// (LevelXp x the tier's growth x its crowd), so a level costs one location up to the middle of the map and two
        /// to three toward its end, where the levels come two and three a location (Tools/balance_sim.py levels).
        /// </summary>
        public const float LevelXp = 480f;

        public static int XpToNext(int level) => UnityEngine.Mathf.RoundToInt(LevelXp * (1f + XpPerTier * TierOfLevel(level)) * CrowdXp(level) * EarlyXp(level) * XpPower(level));

        /// <summary>Power tier of a monster level (WorldMapData.PowerTier): one a level up to 100, then two.</summary>
        public static int TierOfLevel(int level) => level <= 100 ? level - 1 : 100 + 2 * (level - 101);

        /// <summary>The first map location with monsters of this level (or above).</summary>
        public static int LocationOfLevel(int level)
        {
            for (int t = 0; t < 100; t++) if (MapLevel(t) >= level) return t;
            return 99;
        }

        /// <summary>Later locations hold more monsters: the level costs more in step.</summary>
        public const float CrowdPerLevel = 0.012f;
        static float CrowdXp(int level) => 1f + CrowdPerLevel * LocationOfLevel(level);

        /// <summary>The first levels come a little faster: level 1 costs this share, rising evenly to the full price at EarlyUntil.</summary>
        public const float EarlyShare = 0.7f, EarlyUntil = 40f;
        static float EarlyXp(int level) => UnityEngine.Mathf.Lerp(EarlyShare, 1f, (level - 1) / (EarlyUntil - 1f));
    }
}
