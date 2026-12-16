using System;
using System.Collections.Generic;
using UnityEngine;

namespace Uncrowned.Player
{
    public enum StarKind { Origin, Minor, Notable, Keystone }

    /// <summary>One star of the passive web: where it sits, what it links to, what it gives.</summary>
    public class SkillNode
    {
        public string id, name, desc;
        /// <summary>Its sign in the UI skin (Tools/ArtGen/tree_icons.py); "a+b" for a star that gives two things.</summary>
        public string icon;
        public StarKind kind;
        /// <summary>Sector 0..5 (SkillTree.Branches); -1 for the origin and the Fortune nodes between sectors.</summary>
        public int branch = -1;
        public Vector2 pos;
        public readonly List<string> links = new();
        public Action<HeroStats> apply;
        public bool keystone => kind == StarKind.Keystone;
    }

    /// <summary>
    /// The Warrior's passives as a star web (Darkrise / Path of Exile): a regular six-pointed star, one sector
    /// per direction of growth - FURY (top: damage, attack speed, Sword Chain), PRECISION (crits, elites and
    /// bosses), CROWN (skills, mana, cooldowns), BULWARK (bottom: armor, block, damage reduction), VIGOR (health,
    /// regeneration, lifesteal, resistances), SHADOW (dodge, movement, reach) - and FORTUNE (experience, gold,
    /// magic find, pickup) on the gates and rings between them.
    ///
    /// Every sector is the same shape, turned by 60 degrees: a spoke from the origin through the inner hexagon
    /// (ring 1) and the middle hexagon (ring 2) to a wheel of six stars around its first unique passive
    /// (keystone), then on to the star's point and the second keystone. Two lanes lead from the inner hexagon to
    /// the gates in the star's hollows, and the star's outline - two edges per point - joins the gates to the
    /// point. Two small clusters fill the triangles between. An outer regular hexagon runs through the six points
    /// (a hybrid notable mid-edge), with a Fortune ray from each gate out to it. 331 stars: 270 minor, 48 notable,
    /// 12 keystones and the origin. One point per hero level and five at the start (154 at the cap of 150) buy about 45% of the web;
    /// a star can be learned only next to one already learned, and respec is free.
    /// Values: Docs/Darkrise.md ("Passive constellation"), Tools/balance_sim.py (PASSIVE_BUILD).
    /// </summary>
    public static class SkillTree
    {
        public static readonly string[] Branches = { "FURY", "PRECISION", "CROWN", "BULWARK", "VIGOR", "SHADOW" };
        public const string OriginId = "origin";
        public const int PointsPerLevel = 1;
        /// <summary>Distance from the origin to a star point; the hollows lie at TipRadius / sqrt(3).</summary>
        public const float TipRadius = 1500f;

        public static readonly List<SkillNode> Nodes = new();
        static readonly Dictionary<string, SkillNode> byId = new();

        /// <summary>Armor of one armor star: 3 + a tenth of the hero's level (armor is weighed against 100 + 5 x level).</summary>
        static int ArmorStep => 3 + HeroProgress.Level / 10;

        // ---------------------------------------------------------------- what the stars give

        public struct Fx
        {
            public string name, desc, icon;
            public Action<HeroStats> fx;
            public Fx(string name, string desc, string icon, Action<HeroStats> fx) { this.name = name; this.desc = desc; this.icon = icon; this.fx = fx; }
        }

        static Fx M(string name, string desc, string icon, Action<HeroStats> fx) => new(name, desc, icon, fx);

        /// <summary>The small stars of each sector, handed out in turn along its paths.</summary>
        static readonly Fx[][] Minors =
        {
            new[]   // FURY
            {
                M("Sharpened Blade", "+2% damage", "i_damage", s => s.damageMult += 0.02f),
                M("Quick Hands", "+2% attack speed", "i_speed", s => s.attackSpeed += 0.02f),
                M("Chain Mastery", "+3% Sword Chain damage", "t_chain", s => s.basicDamage += 0.03f),
            },
            new[]   // PRECISION
            {
                M("Precise Strikes", "+0.8% critical chance", "i_crit", s => s.critChance += 0.008f),
                M("Cruel Edge", "+4% critical damage", "t_critdmg", s => s.critMult += 0.04f),
                M("Big Game", "+2% damage to elites and bosses", "i_skull", s => { s.eliteDamage += 0.02f; s.bossDamage += 0.02f; }),
            },
            new[]   // CROWN
            {
                M("Royal Technique", "+3% skill damage", "t_skill", s => s.skillDamage += 0.03f),
                M("Quick Recovery", "Skill cooldowns -1.5%", "i_cooldown", s => s.cooldownMult *= 0.985f),
                M("Deep Reserves", "+8 maximum mana, +0.3 mana per second", "i_mana", s => { s.manaMax += 8f; s.manaRegen += 0.3f; }),
                M("Thrift", "Skills cost 2% less mana", "t_thrift", s => s.manaCost += 0.02f),
            },
            new[]   // BULWARK
            {
                M("Toughness", "+2% maximum health", "i_health", s => s.healthMult += 0.02f),
                M("Plating", "+3 armor, +1 per 10 hero levels", "t_plate", s => s.armor += ArmorStep),
                M("Parry", "+1% block chance", "t_block", s => s.block += 0.01f),
                M("Resolve", "Take 0.8% less damage", "t_resolve", s => s.damageReduction += 0.008f),
            },
            new[]   // VIGOR
            {
                M("Vigor", "+2% maximum health", "i_health", s => s.healthMult += 0.02f),
                M("Mending", "Regenerate 0.15% of maximum health per second", "i_regen", s => s.regenPct += 0.0015f),
                M("Thirst", "+0.3% lifesteal", "i_lifesteal", s => s.lifesteal += 0.003f),
                M("Endurance", "+3% fire, frost and poison resistance", "t_resist", s => { s.fireRes += 0.03f; s.frostRes += 0.03f; s.poisonRes += 0.03f; }),
                M("Reaping", "Each kill heals 0.4% of maximum health", "t_reap", s => s.killHeal += 0.004f),
            },
            new[]   // SHADOW
            {
                M("Evasive", "+0.8% dodge chance", "t_dodge", s => s.dodge += 0.008f),
                M("Swift Step", "+1.5% movement speed", "i_move", s => s.moveSpeed += 0.015f),
                M("Long Reach", "+2.5% attack reach", "t_reach", s => s.area += 0.025f),
            },
        };

        /// <summary>Small stars of the Fortune ring between sectors.</summary>
        static readonly Fx[] FortuneMinors =
        {
            M("Learned", "+2% experience", "i_xp", s => s.xpBonus += 0.02f),
            M("Coin Sense", "+5% gold find", "i_goldfind", s => s.goldFind += 5f),
            M("Lucky Find", "+4% magic find", "i_magicfind", s => s.magicFind += 4f),
            M("Long Arms", "+10% pickup radius", "i_magnet", s => s.pickup += 0.10f),
        };

        /// <summary>Six notables per sector: inner hexagon, middle hexagon, left and right star edge, left and right cluster.</summary>
        static readonly Fx[][] Notables =
        {
            new[]
            {
                M("Bloodied Steel", "+6% damage", "i_damage", s => s.damageMult += 0.06f),
                M("Relentless", "+6% attack speed, +3% damage", "i_speed+i_damage", s => { s.attackSpeed += 0.06f; s.damageMult += 0.03f; }),
                M("Heavy Hand", "+12% Sword Chain damage, +4% damage", "t_chain+i_damage", s => { s.basicDamage += 0.12f; s.damageMult += 0.04f; }),
                M("Battle Trance", "+5% attack speed, +6% Sword Chain damage", "i_speed+t_chain", s => { s.attackSpeed += 0.05f; s.basicDamage += 0.06f; }),
                M("Carnage", "+8% damage, +4% attack reach", "i_damage+t_reach", s => { s.damageMult += 0.08f; s.area += 0.04f; }),
                M("Bloodrush", "+6% damage, +0.5% lifesteal", "i_damage+i_lifesteal", s => { s.damageMult += 0.06f; s.lifesteal += 0.005f; }),
            },
            new[]
            {
                M("Keen Eye", "+2% critical chance", "i_crit", s => s.critChance += 0.02f),
                M("Lethal Precision", "+2% critical chance, +10% critical damage", "i_crit+t_critdmg", s => { s.critChance += 0.02f; s.critMult += 0.10f; }),
                M("Hunter's Mark", "+14% damage to elites", "i_skull", s => s.eliteDamage += 0.14f),
                M("Kingslayer", "+10% damage to bosses", "i_skull", s => s.bossDamage += 0.10f),
                M("Exploit Weakness", "+18% critical damage", "t_critdmg", s => s.critMult += 0.18f),
                M("Sharpened Senses", "+2.5% critical chance, +2% attack speed", "i_crit+i_speed", s => { s.critChance += 0.025f; s.attackSpeed += 0.02f; }),
            },
            new[]
            {
                M("Battle Focus", "+6% skill damage, +0.5 mana per second", "t_skill+i_mana", s => { s.skillDamage += 0.06f; s.manaRegen += 0.5f; }),
                M("Swift Recovery", "Skill cooldowns -5%", "i_cooldown", s => s.cooldownMult *= 0.95f),
                M("Rallying Roar", "War Cry lasts 2 s longer", "t_roar", s => s.warCryBonus += 2f),
                M("Whirling Steel", "Sweeping Arc cuts once more, +4% skill damage", "t_whirl+t_skill", s => { s.extraCuts += 1; s.skillDamage += 0.04f; }),
                M("Wellspring", "+25 maximum mana, +1 mana per second", "i_mana", s => { s.manaMax += 25f; s.manaRegen += 1f; }),
                M("Frugal Might", "Skills cost 8% less mana, +4% skill damage", "t_thrift+t_skill", s => { s.manaCost += 0.08f; s.skillDamage += 0.04f; }),
            },
            new[]
            {
                M("Thick Hide", "+6% maximum health", "i_health", s => s.healthMult += 0.06f),
                M("Plated", "+9 armor, +3 per 10 hero levels", "t_plate", s => s.armor += 3 * ArmorStep),
                M("Shield Wall", "+4% block chance", "t_block", s => s.block += 0.04f),
                M("Stand Firm", "Take 3% less damage", "t_resolve", s => s.damageReduction += 0.03f),
                M("Iron Skin", "+6 armor, +2 per 10 hero levels; +3% maximum health", "t_plate+i_health", s => { s.armor += 2 * ArmorStep; s.healthMult += 0.03f; }),
                M("Bastion", "+3% block chance, take 2% less damage", "t_block+t_resolve", s => { s.block += 0.03f; s.damageReduction += 0.02f; }),
            },
            new[]
            {
                M("Vitality", "+6% maximum health", "i_health", s => s.healthMult += 0.06f),
                M("Second Wind", "Each kill heals 1.5% of maximum health", "t_reap", s => s.killHeal += 0.015f),
                M("Bloodlust", "+1% lifesteal", "i_lifesteal", s => s.lifesteal += 0.01f),
                M("Warded", "+10% fire, frost and poison resistance", "t_resist", s => { s.fireRes += 0.1f; s.frostRes += 0.1f; s.poisonRes += 0.1f; }),
                M("Troll Blood", "Regenerate 0.5% of maximum health per second", "i_regen", s => s.regenPct += 0.005f),
                M("Hardy", "+5% maximum health, +5% resistances", "i_health+t_resist", s => { s.healthMult += 0.05f; s.fireRes += 0.05f; s.frostRes += 0.05f; s.poisonRes += 0.05f; }),
            },
            new[]
            {
                M("Light Feet", "+4% movement speed", "i_move", s => s.moveSpeed += 0.04f),
                M("Evasion", "+2.5% dodge chance", "t_dodge", s => s.dodge += 0.025f),
                M("Wide Arcs", "+8% attack reach", "t_reach", s => s.area += 0.08f),
                M("Quickblade", "+5% attack speed, +2% movement speed", "i_speed+i_move", s => { s.attackSpeed += 0.05f; s.moveSpeed += 0.02f; }),
                M("Blur", "+2% dodge chance, +3% movement speed", "t_dodge+i_move", s => { s.dodge += 0.02f; s.moveSpeed += 0.03f; }),
                M("Reaver", "+6% attack reach, +4% damage", "t_reach+i_damage", s => { s.area += 0.06f; s.damageMult += 0.04f; }),
            },
        };

        /// <summary>Two unique passives per sector: the wheel's heart, then the star's point.</summary>
        static readonly (string id, Fx fx)[][] Keystones =
        {
            new[]
            {
                ("executioner", M("Executioner", "Enemies below 30% health take +50% damage from you.", "k_executioner", s => s.executeBonus += 0.5f)),
                ("thousand_cuts", M("Thousand Cuts", "The third hit of Sword Chain deals 50% more damage and always crits.", "k_thousand_cuts", s => { s.finisherMult *= 1.5f; s.finisherCrit = true; })),
            },
            new[]
            {
                ("giant_slayer", M("Giant Slayer", "+25% damage to elites and bosses, but 10% less to ordinary monsters.", "k_giant_slayer", s => { s.eliteDamage += 0.25f; s.bossDamage += 0.25f; s.commonDamageMult *= 0.9f; })),
                ("deadeye", M("Deadeye", "+60% critical damage, but hits that do not crit deal 20% less.", "k_deadeye", s => { s.critMult += 0.6f; s.nonCritMult *= 0.8f; })),
            },
            new[]
            {
                ("crowns_wrath", M("Crown's Wrath", "Crown's Judgement slams for double damage and recharges 30% faster.", "k_crowns_wrath", s => { s.ultDamageMult *= 2f; s.ultCooldownMult *= 0.7f; })),
                ("sovereign", M("Eternal Sovereign", "War Cry also heals 20% of maximum health and restores 30 mana.", "k_sovereign", s => s.cryHeals = true)),
            },
            new[]
            {
                ("unbroken", M("Unbroken", "Below 35% health: take 40% less damage and deal 20% more.", "k_unbroken", s => s.unbroken = true)),
                ("iron_fortress", M("Iron Fortress", "+35% armor, but 8% slower movement.", "k_iron_fortress", s => { s.armorMult += 0.35f; s.moveSpeed -= 0.08f; })),
            },
            new[]
            {
                ("undying", M("Undying", "Once per location, a killing blow leaves you at 1 health and heals 30% over a moment.", "k_undying", s => s.undying = true)),
                ("bloodbound", M("Bloodbound", "Lifesteal is doubled, but health no longer regenerates on its own.", "k_bloodbound", s => { s.lifestealMult *= 2f; s.noRegen = true; })),
            },
            new[]
            {
                ("phantom", M("Phantom", "+6% dodge chance and the dodge cap rises from 40% to 50%; every dodge restores 5 mana.", "k_phantom", s => { s.dodge += 0.06f; s.dodgeCap = 0.5f; s.phantom = true; })),
                ("wind_walker", M("Wind Walker", "Dash recharges 40% faster and deals double damage.", "k_wind_walker", s => { s.dashCooldownMult *= 0.6f; s.dashDamageMult *= 2f; })),
            },
        };

        /// <summary>The gates in the star's hollows, between sector s and s + 1.</summary>
        static readonly Fx[] Gates =
        {
            M("Spoils of War", "+20% gold find, +3% damage", "i_goldfind+i_damage", s => { s.goldFind += 20f; s.damageMult += 0.03f; }),
            M("Scholar", "+10% experience", "i_xp", s => s.xpBonus += 0.10f),
            M("Treasure Sense", "+15% magic find", "i_magicfind", s => s.magicFind += 15f),
            M("Prospector", "+12% gold find, +8% magic find", "i_goldfind+i_magicfind", s => { s.goldFind += 12f; s.magicFind += 8f; }),
            M("Magpie", "+40% pickup radius, +10% gold find", "i_magnet+i_goldfind", s => { s.pickup += 0.4f; s.goldFind += 10f; }),
            M("Fortune's Favour", "+8% magic find, +5% experience", "i_magicfind+i_xp", s => { s.magicFind += 8f; s.xpBonus += 0.05f; }),
        };

        // ---------------------------------------------------------------- the shape

        static readonly int[] minorTurn = new int[6];
        static int fortuneTurn;

        static SkillTree()
        {
            Add(new SkillNode { id = OriginId, name = "The Exiled Prince", desc = "Where every path begins. A point comes with every level.", kind = StarKind.Origin, icon = "k_origin" });

            float hollow = TipRadius / Mathf.Sqrt(3f);
            var gateUV = new Vector2(hollow * Mathf.Cos(30f * Mathf.Deg2Rad), hollow * Mathf.Sin(30f * Mathf.Deg2Rad));
            for (int s = 0; s < 6; s++) Add(Gate(s, P(s, gateUV.x, -gateUV.y)));

            for (int s = 0; s < 6; s++) Sector(s);
            for (int s = 0; s < 6; s++) Lanes(s);
            for (int s = 0; s < 6; s++) Rims(s);
            for (int s = 0; s < 6; s++) Outer(s);
        }

        /// <summary>A point in sector s: u along its axis (outwards), v across it (to the left, anticlockwise).</summary>
        static Vector2 P(int s, float u, float v)
        {
            float a = (90f - 60f * s) * Mathf.Deg2Rad;
            var ax = new Vector2(Mathf.Cos(a), Mathf.Sin(a));
            var across = new Vector2(-ax.y, ax.x);
            return ax * u + across * v;
        }

        static string Sid(int s) => Branches[s].ToLowerInvariant();

        static SkillNode Gate(int s, Vector2 pos) => new()
        {
            id = $"gate{s}", name = Gates[s].name, desc = Gates[s].desc, icon = Gates[s].icon, kind = StarKind.Notable, pos = pos, apply = Gates[s].fx,
        };

        static SkillNode Minor(int s, string id, Vector2 pos)
        {
            var pool = Minors[s];
            var f = pool[minorTurn[s]++ % pool.Length];
            return Add(new SkillNode { id = id, name = f.name, desc = f.desc, icon = f.icon, kind = StarKind.Minor, branch = s, pos = pos, apply = f.fx });
        }

        static SkillNode FortuneMinor(string id, Vector2 pos)
        {
            var f = FortuneMinors[fortuneTurn++ % FortuneMinors.Length];
            return Add(new SkillNode { id = id, name = f.name, desc = f.desc, icon = f.icon, kind = StarKind.Minor, pos = pos, apply = f.fx });
        }

        static SkillNode Notable(int s, int i, string id, Vector2 pos)
        {
            var f = Notables[s][i];
            return Add(new SkillNode { id = id, name = f.name, desc = f.desc, icon = f.icon, kind = StarKind.Notable, branch = s, pos = pos, apply = f.fx });
        }

        static SkillNode Keystone(int s, int i, Vector2 pos)
        {
            var (id, f) = Keystones[s][i];
            return Add(new SkillNode { id = id, name = f.name, desc = f.desc, icon = f.icon, kind = StarKind.Keystone, branch = s, pos = pos, apply = f.fx });
        }

        /// <summary>The spoke, the wheel with its keystone, the point with the other one.</summary>
        static void Sector(int s)
        {
            string p = Sid(s);
            var s1 = Minor(s, $"{p}_s1", P(s, 150, 0));
            Link(OriginId, s1.id);
            var s2 = Notable(s, 0, $"{p}_s2", P(s, 300, 0));
            Link(s1.id, s2.id);
            var s3 = Minor(s, $"{p}_s3", P(s, 440, 0)); Link(s2.id, s3.id);
            var s4 = Notable(s, 1, $"{p}_s4", P(s, 580, 0)); Link(s3.id, s4.id);
            var s5 = Minor(s, $"{p}_s5", P(s, 720, 0)); Link(s4.id, s5.id);
            var s6 = Minor(s, $"{p}_s6", P(s, 850, 0)); Link(s5.id, s6.id);

            // The wheel: six stars round the first keystone, entered from below, left through the top.
            const float C = 1070f, R = 125f;
            var w = new string[6];
            for (int k = 0; k < 6; k++)
            {
                float a = (180f + 60f * k) * Mathf.Deg2Rad;
                w[k] = Minor(s, $"{p}_w{k}", P(s, C + R * Mathf.Cos(a), R * Mathf.Sin(a))).id;
            }
            for (int k = 0; k < 6; k++) Link(w[k], w[(k + 1) % 6]);
            Link(s6.id, w[0]);
            Link(w[3], Keystone(s, 0, P(s, C, 0)).id);
            var t1 = Minor(s, $"{p}_t1", P(s, 1320, 0)); Link(w[3], t1.id);
            Link(t1.id, Keystone(s, 1, P(s, TipRadius, 0)).id);
        }

        /// <summary>
        /// Lanes to the gates, the star's outline, ring 1 (inner hexagon) and ring 2 (middle hexagon, which crosses
        /// the lanes at their second star), and the two clusters.
        /// </summary>
        static void Lanes(int s)
        {
            string p = Sid(s);
            string gl = $"gate{(s + 5) % 6}", gr = $"gate{s}";
            string tip = Keystones[s][1].id;
            Chain(s, $"{p}_s2", gl, LaneT, $"{p}_ll", -1);
            Chain(s, $"{p}_s2", gr, LaneT, $"{p}_lr", -1);
            Chain(s, gl, tip, EdgeT, $"{p}_el", 3, notable: 2);
            Chain(s, gr, tip, EdgeT, $"{p}_er", 3, notable: 3);
        }

        static void Rims(int s)
        {
            string p = Sid(s), next = Sid((s + 1) % 6);
            // Ring 1: two stars on the edge from this sector's s2 to the next one's.
            var a = byId[$"{p}_s2"].pos; var b = byId[$"{next}_s2"].pos;
            var r1 = Minor(s, $"{p}_r1", Vector2.Lerp(a, b, 1 / 3f));
            var r2 = Minor((s + 1) % 6, $"{p}_r2", Vector2.Lerp(a, b, 2 / 3f));
            Link($"{p}_s2", r1.id); Link(r1.id, r2.id); Link(r2.id, $"{next}_s2");
            // Ring 2: s4 - star - right lane's 2nd star - fortune star - next sector's left lane 2nd star - star - next s4.
            var m1 = Minor(s, $"{p}_m1", Vector2.Lerp(byId[$"{p}_s4"].pos, byId[$"{p}_lr2"].pos, 0.5f));
            Link($"{p}_s4", m1.id); Link(m1.id, $"{p}_lr2");
            var mid = FortuneMinor($"ring{s}", Vector2.Lerp(byId[$"{p}_lr2"].pos, byId[$"{next}_ll2"].pos, 0.5f));
            Link($"{p}_lr2", mid.id); Link(mid.id, $"{next}_ll2");
            var m2 = Minor((s + 1) % 6, $"{next}_m2", Vector2.Lerp(byId[$"{next}_s4"].pos, byId[$"{next}_ll2"].pos, 0.5f));
            Link($"{next}_s4", m2.id); Link(m2.id, $"{next}_ll2");
            // Clusters: lane end -> star -> notable -> star -> wheel side; the notable also touches the edge.
            for (int side = 0; side < 2; side++)
            {
                float sg = side == 0 ? 1f : -1f;
                string c = side == 0 ? "l" : "r";
                var ca = Minor(s, $"{p}_c{c}a", P(s, 780, sg * 220));
                var cn = Notable(s, 4 + side, $"{p}_c{c}", P(s, 900, sg * 250));
                var cb = Minor(s, $"{p}_c{c}b", P(s, 955, sg * 180));
                Link($"{p}_l{c}3", ca.id); Link(ca.id, cn.id); Link(cn.id, cb.id);
                Link(cb.id, $"{p}_w{(side == 0 ? 5 : 1)}");
                Link(cn.id, $"{p}_e{c}2");
            }
        }

        /// <summary>Notables in the middle of the outer hexagon's edges, between sector s and s + 1: a bit of both.</summary>
        static readonly Fx[] Hybrids =
        {
            M("Assassin", "+4% damage, +1.5% critical chance", "i_damage+i_crit", s => { s.damageMult += 0.04f; s.critChance += 0.015f; }),
            M("Arcane Edge", "+10% critical damage, +4% skill damage", "t_critdmg+t_skill", s => { s.critMult += 0.10f; s.skillDamage += 0.04f; }),
            M("Steady Will", "+4% maximum health, +0.8 mana per second", "i_health+i_mana", s => { s.healthMult += 0.04f; s.manaRegen += 0.8f; }),
            M("Ironblood", "+4% maximum health, +2% block chance", "i_health+t_block", s => { s.healthMult += 0.04f; s.block += 0.02f; }),
            M("Wanderer", "+4% maximum health, +3% movement speed", "i_health+i_move", s => { s.healthMult += 0.04f; s.moveSpeed += 0.03f; }),
            M("Whirlwind", "+4% attack speed, +4% attack reach", "i_speed+t_reach", s => { s.attackSpeed += 0.04f; s.area += 0.04f; }),
        };

        /// <summary>
        /// The outer hexagon through the six star points (seven stars per edge, a hybrid notable in the middle)
        /// and a Fortune ray from each gate out to the middle of its edge.
        /// </summary>
        static void Outer(int s)
        {
            int n = (s + 1) % 6;
            var a = byId[Keystones[s][1].id].pos; var b = byId[Keystones[n][1].id].pos;
            string prev = Keystones[s][1].id, mid = null;
            for (int i = 1; i <= 7; i++)
            {
                var pos = Vector2.Lerp(a, b, i / 8f);
                SkillNode node;
                if (i == 4)
                {
                    var f = Hybrids[s];
                    node = Add(new SkillNode { id = $"hex{s}", name = f.name, desc = f.desc, icon = f.icon, kind = StarKind.Notable, pos = pos, apply = f.fx });
                    mid = node.id;
                }
                else node = Minor(i < 4 ? s : n, $"{Sid(s)}_x{i}", pos);
                Link(prev, node.id);
                prev = node.id;
            }
            Link(prev, Keystones[n][1].id);
            // Ray: gate -> three Fortune stars -> the hybrid.
            var g = byId[$"gate{s}"].pos; var m = byId[mid].pos;
            prev = $"gate{s}";
            for (int i = 1; i <= 3; i++)
            {
                var node = FortuneMinor($"ray{s}_{i}", Vector2.Lerp(g, m, i / 4f));
                Link(prev, node.id);
                prev = node.id;
            }
            Link(prev, mid);
        }

        /// <summary>Lanes: the second star lies where ring 2 crosses (0.4); the last keeps clear of the gate.</summary>
        static readonly float[] LaneT = { 0.2f, 0.4f, 0.62f };
        static readonly float[] EdgeT = { 1 / 7f, 2 / 7f, 3 / 7f, 4 / 7f, 5 / 7f, 6 / 7f * 0.97f };

        /// <summary>Stars at fractions t of the straight line from a to b; the `notableAt`-th (1-based) is notable `notable`.</summary>
        static void Chain(int s, string a, string b, float[] t, string prefix, int notableAt, int notable = 0)
        {
            var pa = byId[a].pos; var pb = byId[b].pos;
            string prev = a;
            for (int i = 1; i <= t.Length; i++)
            {
                var pos = Vector2.Lerp(pa, pb, t[i - 1]);
                var node = i == notableAt ? Notable(s, notable, prefix + i, pos) : Minor(s, prefix + i, pos);
                Link(prev, node.id);
                prev = node.id;
            }
            Link(prev, b);
        }

        static SkillNode Add(SkillNode n) { Nodes.Add(n); byId[n.id] = n; return n; }

        static void Link(string a, string b)
        {
            if (byId[a].links.Contains(b)) return;
            byId[a].links.Add(b);
            byId[b].links.Add(a);
        }

        public static SkillNode Get(string id) => id != null && byId.TryGetValue(id, out var n) ? n : null;

        public static bool Learned(SkillNode n) => n.kind == StarKind.Origin || HeroProgress.Rank(n.id) > 0;

        /// <summary>Next to a learned node (or the origin).</summary>
        public static bool Reachable(SkillNode n)
        {
            foreach (var l in n.links) if (Learned(byId[l])) return true;
            return false;
        }

        public static bool CanRaise(SkillNode n) =>
            n != null && n.kind != StarKind.Origin && !Learned(n) && HeroProgress.FreePoints > 0 && Reachable(n);

        /// <summary>Why a node can't be learned ("" when it can, or it is learned).</summary>
        public static string Lock(SkillNode n)
        {
            if (Learned(n)) return "";
            if (!Reachable(n)) return "Learn a node next to it first";
            if (HeroProgress.FreePoints <= 0) return "No points left - one comes with every level";
            return "";
        }

        public static void ApplyAll(HeroStats s)
        {
            foreach (var n in Nodes)
                if (n.apply != null && n.kind != StarKind.Origin && HeroProgress.Rank(n.id) > 0) n.apply(s);
        }

        public static int Count(StarKind k)
        {
            int c = 0;
            foreach (var n in Nodes) if (n.kind == k) c++;
            return c;
        }
    }
}
