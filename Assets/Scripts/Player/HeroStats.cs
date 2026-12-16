using System.Collections.Generic;
using Uncrowned.Combat;
using Uncrowned.Items;
using UnityEngine;

namespace Uncrowned.Player
{
    /// <summary>
    /// Everything the hero's numbers come from, added up: level, worn gear and skill-tree passives.
    /// Recomputed whenever gear or progress changes; the stage applies it to the hero (ApplyTo) and the
    /// Warrior's skills read it for damage, crits and cooldowns.
    /// </summary>
    public class HeroStats
    {
        public int level;
        public float maxHealth;
        /// <summary>Attack power: skill damage is multiplied by attack / 10.</summary>
        public float attack;
        public float damageMult = 1f;
        public float healthMult = 1f;
        public float armor;
        public float critChance = 0.05f;
        public float critMult = 1.5f;
        public float attackSpeed = 1f;
        public float moveSpeed = 1f;
        public float lifesteal;
        public float manaRegen;
        public float cooldownMult = 1f;
        public float goldFind;
        public float magicFind;
        public float skillDamage, basicDamage, eliteDamage, bossDamage, area;
        public float healthRegen, lifeOnKill, dodge, block, damageReduction, fireRes, frostRes, poisonRes;
        public float manaMax, manaCost, xpBonus, pickup;
        // Crown Shop relics.
        public float echoStrike, abyssalWard, crystalFind;
        public bool rebirth;

        // Skill-tree passives.
        public float executeBonus;
        public float killHeal;
        public float damageTaken = 1f;
        public float warCryBonus;
        public int extraCuts;
        public float ultDamageMult = 1f;
        public float ultCooldownMult = 1f;
        public float finisherMult = 1f;
        public bool finisherCrit, unbroken, undying, cryHeals;
        /// <summary>Share of max health regenerated per second (Mending, Troll Blood); turned into healthRegen in Compute.</summary>
        public float regenPct;
        public float armorMult = 1f;
        /// <summary>Damage to monsters that are neither elite nor boss (Giant Slayer).</summary>
        public float commonDamageMult = 1f;
        /// <summary>Damage of hits that do not crit (Deadeye).</summary>
        public float nonCritMult = 1f;
        public float lifestealMult = 1f;
        public float dodgeCap = 0.4f;
        public float dashCooldownMult = 1f, dashDamageMult = 1f;
        public bool noRegen, phantom;

        /// <summary>The damage multiplier skills use: attack power and % damage together.</summary>
        public float SkillMult => attack / 10f * damageMult;

        /// <summary>Share of incoming damage that armor stops: armor / (armor + 100 + 5 x level).</summary>
        public float ArmorReduction => armor / (armor + 100f + 5f * level);

        static HeroStats current;
        public static HeroStats Current => current ??= Compute();

        static HeroStats()
        {
            Inventory.Changed += () => { current = null; RefreshLiveHero(); };
            HeroProgress.Changed += () => { current = null; RefreshLiveHero(); };
        }

        /// <summary>
        /// The hero in a running location follows new gear and levels at once: maximum health and mana change,
        /// keeping how full they were.
        /// </summary>
        public static void RefreshLiveHero()
        {
            var hp = Core.LevelHero.Player;
            if (hp == null || hp.IsDead) return;
            var st = Current;
            if (!Mathf.Approximately(hp.max, st.maxHealth))
                hp.SetMaxKeepFraction(st.maxHealth);
            var mana = hp.GetComponent<Mana>();
            if (mana != null) { mana.max = 100f + st.manaMax; mana.regenPerSecond = 5f + st.manaRegen; }
        }

        /// <summary>
        /// The hero's numbers with the gear he wears; or, for comparing, with `wear` put on in its slot (what was
        /// there comes off) or with the item in slot `takeOff` removed.
        /// </summary>
        public static HeroStats Compute(Item wear = null, Slot? takeOff = null)
        {
            var s = new HeroStats { level = HeroProgress.Level };
            // Big numbers (Docs/Darkrise.md, "Balance"): x10 the old scale.
            s.maxHealth = Core.Balance.HeroHealth + Core.Balance.HeroHealthPerLevel * (s.level - 1);
            s.attack = Core.Balance.HeroAttack + Core.Balance.HeroAttackPerLevel * (s.level - 1);
            s.healthRegen = Core.Balance.HeroRegen;
            float pctHealth = 0, pctDamage = 0;
            var gear = new List<Item>();
            foreach (var it in Inventory.AllEquipped)
                if ((wear == null || it.slot != wear.slot) && it.slot != takeOff) gear.Add(it);
            if (wear != null) gear.Add(wear);
            foreach (var it in gear)
            {
                var rolls = new List<StatRoll>();
                foreach (var raw in it.stats) rolls.Add(new StatRoll(raw.stat, raw.value * it.UpgradeMult));   // forge levels
                if (it.gems != null) foreach (var g in it.gems) rolls.Add(new StatRoll(Gems.Info(g.kind).stat, Gems.Value(g)));   // socketed gems
                rolls.AddRange(ItemPrefixes.Stats(it));
                foreach (var r in rolls)
                {
                    switch (r.stat)
                    {
                        case Stat.Damage: s.attack += r.value * Core.Balance.GearDamageShare; break;
                        case Stat.DamagePct: pctDamage += r.value / 100f; break;
                        case Stat.Health: s.maxHealth += r.value; break;
                        case Stat.HealthPct: pctHealth += r.value / 100f; break;
                        case Stat.Armor: s.armor += r.value; break;
                        case Stat.CritChance: s.critChance += r.value / 100f; break;
                        case Stat.CritDamage: s.critMult += r.value / 100f; break;
                        case Stat.AttackSpeed: s.attackSpeed += r.value / 100f; break;
                        case Stat.MoveSpeed: s.moveSpeed += r.value / 100f; break;
                        case Stat.Lifesteal: s.lifesteal += r.value / 100f; break;
                        case Stat.ManaRegen: s.manaRegen += r.value; break;
                        case Stat.CooldownReduction: s.cooldownMult *= 1f - r.value / 100f; break;
                        case Stat.GoldFind: s.goldFind += r.value; break;
                        case Stat.MagicFind: s.magicFind += r.value; break;
                        case Stat.SkillDamage: s.skillDamage += r.value / 100f; break;
                        case Stat.BasicDamage: s.basicDamage += r.value / 100f; break;
                        case Stat.EliteDamage: s.eliteDamage += r.value / 100f; break;
                        case Stat.BossDamage: s.bossDamage += r.value / 100f; break;
                        case Stat.AreaRadius: s.area += r.value / 100f; break;
                        case Stat.HealthRegen: s.healthRegen += r.value; break;
                        case Stat.LifeOnKill: s.lifeOnKill += r.value; break;
                        case Stat.DodgeChance: s.dodge += r.value / 100f; break;
                        case Stat.BlockChance: s.block += r.value / 100f; break;
                        case Stat.DamageReduction: s.damageReduction += r.value / 100f; break;
                        case Stat.FireResist: s.fireRes += r.value / 100f; break;
                        case Stat.FrostResist: s.frostRes += r.value / 100f; break;
                        case Stat.PoisonResist: s.poisonRes += r.value / 100f; break;
                        case Stat.ManaMax: s.manaMax += r.value; break;
                        case Stat.ManaCostReduction: s.manaCost += r.value / 100f; break;
                        case Stat.XpBonus: s.xpBonus += r.value / 100f; break;
                        case Stat.PickupRadius: s.pickup += r.value / 100f; break;
                        case Stat.EchoStrike: s.echoStrike += r.value / 100f; break;
                        case Stat.AbyssalWard: s.abyssalWard += r.value / 100f; break;
                        case Stat.Rebirth: s.rebirth = true; break;
                        case Stat.CrystalFind: s.crystalFind += r.value / 100f; break;
                    }
                }
            }
            s.damageMult += pctDamage;
            s.healthMult += pctHealth;
            SkillTree.ApplyAll(s);
            // The same growth the monsters get (Balance.LevelPower), so a level is worth as much late as early.
            s.damageMult = Mathf.Max(s.damageMult, 0.2f); s.healthMult = Mathf.Max(s.healthMult, 0.2f);   // prefixes take away too
            s.armor = Mathf.Max(s.armor, 0f);
            s.attackSpeed = Mathf.Max(s.attackSpeed, 0.5f);
            s.healthRegen = Mathf.Max(s.healthRegen, 0f);
            s.maxHealth = Mathf.Max(s.maxHealth, 0.1f * Core.Balance.HeroHealth);   // Aurelian's Crown takes 1.9K: never to zero
            float lp = Core.Balance.LevelPower(s.level);
            s.attack *= lp;
            s.lifeOnKill *= lp;
            s.healthRegen *= lp;
            s.maxHealth = Mathf.Round(s.maxHealth * s.healthMult * lp);
            s.armor *= s.armorMult;
            s.lifesteal *= s.lifestealMult;
            s.healthRegen = s.noRegen ? 0f : s.healthRegen + s.regenPct * s.maxHealth;
            s.critChance = Mathf.Clamp(s.critChance, 0f, 0.75f);
            s.cooldownMult = Mathf.Max(s.cooldownMult, 0.4f);
            s.moveSpeed = Mathf.Clamp(s.moveSpeed, 0.7f, 1.6f);
            // Caps that keep the hero mortal.
            s.dodge = Mathf.Min(s.dodge, s.dodgeCap);
            s.block = Mathf.Min(s.block, 0.5f);
            s.damageReduction = Mathf.Min(s.damageReduction, 0.5f);
            s.fireRes = Mathf.Min(s.fireRes, 0.75f); s.frostRes = Mathf.Min(s.frostRes, 0.75f); s.poisonRes = Mathf.Min(s.poisonRes, 0.75f);
            s.manaCost = Mathf.Min(s.manaCost, 0.5f);
            s.area = Mathf.Min(s.area, 0.6f);
            s.echoStrike = Mathf.Min(s.echoStrike, 0.5f);
            s.abyssalWard = Mathf.Min(s.abyssalWard, 0.5f);
            return s;
        }

        /// <summary>Health, mana regen and walk speed of a freshly built hero; skills read the rest live.</summary>
        public void ApplyTo(GameObject hero)
        {
            var hp = hero.GetComponent<Health>();
            hp.SetMax(maxHealth);
            var mana = hero.GetComponent<Mana>();
            if (mana != null) { mana.regenPerSecond = 5f + manaRegen; mana.SetMax(100f + manaMax); }
            var pc = hero.GetComponent<PlayerController>();
            if (pc != null) pc.speed *= moveSpeed;
            hp.incoming = IncomingDamage;
            if (undying) hero.AddComponent<UndyingPassive>();
        }

        /// <summary>Dodge, block, armor, damage reduction, Stand Firm and Unbroken on every hit the hero takes.</summary>
        float IncomingDamage(Health hp, float amount)
        {
            if (Random.value < dodge)
            {
                DamageText(hp, "Dodge");
                if (phantom && hp.TryGetComponent<Mana>(out var m)) m.Restore(5f);   // Phantom
                return 0f;
            }
            if (Random.value < block) { amount *= 0.5f; DamageText(hp, "Block"); }
            amount *= (1f - ArmorReduction) * damageTaken * (1f - damageReduction);
            if (unbroken && hp.Current < hp.max * 0.35f) amount *= 0.6f;
            if (WarriorCombat.Live != null) amount = WarriorCombat.Live.Absorb(amount);   // War Cry, Iron Will
            if (abyssalWard > 0 && hp.TryGetComponent<Mana>(out var mana)) mana.Restore(amount * abyssalWard);
            return amount;
        }

        /// <summary>The stat list of the inventory screen: icon (Resources/Art/UI/i_*), name, value.</summary>
        public (string icon, string label, string value)[] Rows() => new[]
        {
            ("", "OFFENCE", ""),
            ("i_damage", "Attack power", $"{UI.UiKit.Num(attack)}  (x{SkillMult:0.0})"),
            ("i_damage", "Damage", $"+{(damageMult - 1) * 100:0}%"),
            ("i_damage", "Sword Chain damage", $"+{basicDamage * 100:0}%"),
            ("i_damage", "Skill damage", $"+{skillDamage * 100:0}%"),
            ("i_skull", "Damage to elites", $"+{eliteDamage * 100:0}%"),
            ("i_skull", "Damage to bosses", $"+{bossDamage * 100:0}%"),
            ("i_crit", "Critical chance", $"{critChance * 100:0.#}%"),
            ("i_crit", "Critical damage", $"x{critMult:0.00}"),
            ("i_speed", "Attack speed", $"{attackSpeed * 100:0}%"),
            ("i_crit", "Attack reach", $"+{area * 100:0}%"),
            ("i_lifesteal", "Lifesteal", $"{lifesteal * 100:0.#}%"),
            ("", "DEFENCE", ""),
            ("i_health", "Health", UI.UiKit.Num(maxHealth)),
            ("i_health", "Health regen", $"{UI.UiKit.Num(healthRegen)}/s"),
            ("i_health", "Health per kill", UI.UiKit.Num(lifeOnKill + killHeal * maxHealth)),
            ("i_armor", "Armor", $"{armor:0}  (-{ArmorReduction * 100:0}%)"),
            ("i_armor", "Damage reduction", $"{(1 - (1 - damageReduction) * damageTaken) * 100:0.#}%"),
            ("i_move", "Dodge chance", $"{dodge * 100:0.#}%"),
            ("i_armor", "Block chance", $"{block * 100:0.#}%"),
            ("i_crit", "Fire resistance", $"{fireRes * 100:0}%"),
            ("i_regen", "Frost resistance", $"{frostRes * 100:0}%"),
            ("i_lifesteal", "Poison resistance", $"{poisonRes * 100:0}%"),
            ("", "UTILITY", ""),
            ("i_move", "Movement", $"{moveSpeed * 100:0}%"),
            ("i_cooldown", "Cooldowns", $"{cooldownMult * 100:0}%"),
            ("i_mana", "Maximum mana", $"{100 + manaMax:0}"),
            ("i_regen", "Mana regen", $"{5 + manaRegen:0.#}/s"),
            ("i_mana", "Mana cost", $"-{manaCost * 100:0}%"),
            ("i_xp", "Experience", $"+{xpBonus * 100:0}%"),
            ("i_goldfind", "Gold find", $"+{goldFind:0}%"),
            ("i_magicfind", "Magic find", $"+{magicFind:0}%"),
            ("i_gold", "Pickup radius", $"+{pickup * 100:0}%"),
            ("i_crystal", "Crystals found", $"+{crystalFind * 100:0}%"),
        };

        /// <summary>
        /// One number for how hard the hero hits (Sword Chain and skills alike, crits and attack speed included):
        /// only for comparing gear, as a percentage change.
        /// </summary>
        public float PowerIndex => SkillMult * (1f + 0.5f * basicDamage + 0.5f * skillDamage) * (1f + Mathf.Min(critChance, 0.75f) * (critMult - 1f))
                                   * attackSpeed * (1f + 0.15f * (eliteDamage + bossDamage));

        /// <summary>Effective health: how much raw damage it takes to kill the hero (armor, reduction, dodge, block).</summary>
        public float Toughness => maxHealth / Mathf.Max(0.05f, (1f - ArmorReduction) * damageTaken * (1f - damageReduction) * (1f - dodge) * (1f - 0.5f * block));

        static void DamageText(Health hp, string what) => Core.DamageNumber.SpawnText(hp.transform.position, what, new Color(0.8f, 0.85f, 1f));

        public string Describe()
        {
            return $"Level {level}\n" +
                   $"Health  {maxHealth:0}\n" +
                   $"Attack  {attack:0.#}   (x{SkillMult:0.00} skill damage)\n" +
                   $"Armor  {armor:0}   (-{ArmorReduction * 100:0}% damage)\n" +
                   $"Critical  {critChance * 100:0.#}%   x{critMult:0.00}\n" +
                   $"Attack speed  {attackSpeed * 100:0}%\n" +
                   $"Movement  {moveSpeed * 100:0}%\n" +
                   $"Lifesteal  {lifesteal * 100:0.#}%\n" +
                   $"Mana regen  {5 + manaRegen:0.#}/s\n" +
                   $"Cooldowns  {cooldownMult * 100:0}%\n" +
                   $"Gold find  +{goldFind:0}%   Magic find  +{magicFind:0}%";
        }
    }

    /// <summary>Undying (Bulwark keystone): once per location a killing blow leaves the hero at 1 health.</summary>
    public class UndyingPassive : MonoBehaviour
    {
        bool used;

        void Start() => GetComponent<Health>().preventDeath = TryPrevent;

        bool TryPrevent(Health hp)
        {
            if (used) return false;
            used = true;
            StartCoroutine(HealOverTime(hp));
            UI.Hud.Toast("Undying!");
            return true;
        }

        System.Collections.IEnumerator HealOverTime(Health hp)
        {
            for (int i = 0; i < 10; i++)
            {
                hp.Heal(hp.max * 0.03f);
                yield return new WaitForSeconds(0.1f);
            }
        }
    }
}
