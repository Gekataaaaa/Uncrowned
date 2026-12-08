namespace Uncrowned.Core
{
    /// <summary>
    /// The balance numbers in one place. Tools/balance_sim.py reads this file (name = value), so the model always
    /// uses what the game uses: change a number here, run the model, look at the table.
    /// </summary>
    public static class Balance
    {
        // ---- hero (HeroStats.Compute)
        public const float HeroHealth = 2000f, HeroHealthPerLevel = 25f;
        public const float HeroAttack = 80f, HeroAttackPerLevel = 1.2f;
        /// <summary>Share of an item's damage roll that becomes attack power.</summary>
        public const float GearDamageShare = 0.42f;

        // ---- monsters (Enemy.Create): health and damage at tier 0
        public const float GruntHealth = 800f, BruteHealth = 3200f, BossHealth = 28000f;
        public const float GruntDamage = 260f, BruteDamage = 520f, BossDamage = 330f;
        public const float EliteHealthMult = 4f, EliteDamageMult = 1.8f;

        // Growth with the tier t: 1 + A t + B t^2, then the difficulty's multiplier (Enemy.ApplyTier).
        public const float MobHealthA = 0.06f, MobHealthB = 0.0105f;
        public const float MobDamageA = 0.1f, MobDamageB = 0.0042f;
        public static readonly float[] DifficultyHealth = { 1f, 1.2f, 1.25f };
        public static readonly float[] DifficultyDamage = { 1f, 0.85f, 0.75f };
        /// <summary>The same two for bosses.</summary>
        public static readonly float[] BossDifficultyHealth = { 1f, 1.3f, 1.65f };
        public static readonly float[] BossDifficultyDamage = { 1f, 0.9f, 0.65f };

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
        public const float GruntWindup = 0.35f, BruteWindup = 0.55f, BossWindup = 0.6f;
        /// <summary>Seconds between swings (after the wind-up).</summary>
        public const float MobCooldown = 0.9f, BossCooldown = 0.65f;
        public const float AggroRange = 15f;
        /// <summary>Seconds between a flyer's volleys.</summary>
        public const float FlyerShotMin = 1.6f, FlyerShotMax = 2.2f;
        /// <summary>Share of its damage each ball of a flyer's volley deals.</summary>
        public const float FlyerShotDamage = 0.3f;

        // ---- bosses: seconds between special moves (BossMoves), normal and below half health; King Aurelian's pauses
        public const float BossMoveMin = 2.3f, BossMoveMax = 3.2f, BossMoveRageMin = 1.3f, BossMoveRageMax = 2f;
        /// <summary>Telegraphs are this much shorter than before, still long enough to step out.</summary>
        public const float BossTelegraph = 0.85f;
        public const float KingPause = 0.5f, KingPauseRage = 0.25f, KingGuardEvery = 6f;
        /// <summary>Distance switch (Docs/BossAttacks.md): melee moves up to BossNear, ranged from BossFar, either in between;
        /// a hero who stays far for BossKiteTime gets a ranged move at once. Each move waits BossMoveCooldown before it repeats.</summary>
        public const float BossNear = 4f, BossFar = 7f, BossKiteTime = 3f, BossMoveCooldown = 6f;
        /// <summary>A move's hit as a share of the boss's swing: light, mid, heavy.</summary>
        public const float BossHitLight = 1.2f, BossHitMid = 1.3f, BossHitHeavy = 1.5f;
        /// <summary>What the moves do to the hero: seconds of root, stun, slow (and how slow), blind; pull speed; burning floor.</summary>
        public const float BossRootTime = 1f, BossStunTime = 0.6f, BossSlowTime = 1.5f, BossSlow = 0.5f, BossBlindTime = 2f;
        public const float BossPullSpeed = 3.5f, BossFireTime = 3f, BossFireDps = 0.3f;
        /// <summary>Mother of Murmurs heals this share of her health per Embrace; Halvard's guard lasts BossGuardTime and lets BossGuardBlock through.</summary>
        public const float BossEmbraceHeal = 0.04f, BossGuardTime = 1.5f, BossGuardBlock = 0.1f, BossEchoDelay = 1f;

        // ---- drop chances (LootTable, Gems, Crafting, SkillBooks); each difficulty step adds DropPerDifficulty to the gear ones
        public const float DropMonster = 0.015f, DropBrute = 0.06f, DropElite = 0.4f, DropChest = 0.35f;
        public const float DropPerDifficulty = 0.4f;
        /// <summary>Share of dropped gear (not uniques) that comes with a prefix (ItemPrefixes).</summary>
        public const float PrefixChance = 0.22f;
        public const float GemMonster = 0.01f, GemBrute = 0.04f, GemElite = 0.25f;
        public const float MaterialMonster = 0.05f, MaterialBrute = 0.12f;
        public const float TomeMonster = 0.004f;

        // ---- abyss crystals: income is kept near what revives and the Enchanter's +5..+10 cost, so they stay worth something
        /// <summary>Crystals from salvaging an item, by quality (Common, Rare, Epic, Legendary, Mythic, Unique as the player sees them).</summary>
        public static readonly int[] SalvageCrystals = { 0, 0, 1, 1, 3, 5 };
        /// <summary>Crystals in a hidden chest (a plain chest gives 1 in 30% of cases).</summary>
        public const int SecretChestCrystals = 1;

        /// <summary>The price of a revive grows by this factor per zone (DeathScreen.Price): about two locations pay for one.</summary>
        public const float RevivePriceGrowth = 1.05f;

        // ---- the Blacksmith raises an item's level: RaiseGold x (level + 5) x quality, times RaiseGrowth for every level this
        // item was raised already, so in the end a fresh find is cheaper than the old favourite (TownServices.RaiseGold)
        public const float RaiseGold = 8f, RaiseGrowth = 1.1f;

        /// <summary>The Enchanter's +1..+10: UpgradeGold x (level + 5) x (upgrade + 1) x quality (TownServices.UpgradeGold).</summary>
        public const float UpgradeGold = 10f;

        // ---- experience (Enemy.OnDied, HeroProgress.XpToNext)
        public const float GruntXp = 5f, BruteXp = 15f, BossXp = 150f, EliteXpMult = 4f;
        /// <summary>Monster experience grows by this share per monster level.</summary>
        public const float XpPerTier = 0.06f;
        /// <summary>And by this share per difficulty step.</summary>
        public const float XpPerDifficulty = 1f;
        /// <summary>Experience to the next level: LevelXp x (1 + XpPerTier x (L - 1)) x a grind factor that starts at GrindFrom.</summary>
        public const float LevelXp = 500f;
        public const int GrindFrom = 90;
        public const float GrindPerLevel = 0.2f;

        public static int XpToNext(int level) => UnityEngine.Mathf.RoundToInt(LevelXp * (1f + XpPerTier * (level - 1)) * CrowdXp(level) * EarlyXp(level) * (1f + GrindPerLevel * UnityEngine.Mathf.Max(0, level - GrindFrom)));

        /// <summary>Later locations hold more monsters: the level costs more in step.</summary>
        public const float CrowdPerLevel = 0.012f;
        static float CrowdXp(int level) => 1f + CrowdPerLevel * (level - 1);

        /// <summary>The first levels come fast: level 1 costs this share, rising evenly to the full price at EarlyUntil.</summary>
        public const float EarlyShare = 0.4f, EarlyUntil = 55f;
        static float EarlyXp(int level) => UnityEngine.Mathf.Lerp(EarlyShare, 1f, (level - 1) / (EarlyUntil - 1f));
    }
}
