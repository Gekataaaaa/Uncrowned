using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering.Universal;
using Uncrowned.Core;

namespace Uncrowned.Enemies
{
    /// <summary>
    /// Real light carried by the monsters that burn, glow or stare: it moves with them and lights the ground,
    /// the walls and the hero around them (their art no longer has glows painted in, Tools/ArtGen glow()).
    /// Fire flickers, ghosts, eyes and gold breathe slowly.
    /// </summary>
    public static class MobLights
    {
        enum Kind { Fire, Breath }

        static readonly Color Fire = new(1f, 0.55f, 0.25f), Ember = new(1f, 0.45f, 0.2f), Ghost = new(0.7f, 0.55f, 1f),
            Teal = new(0.45f, 0.95f, 0.9f), Gold = new(1f, 0.85f, 0.45f), EyeRed = new(1f, 0.25f, 0.35f), Violet = new(0.7f, 0.4f, 1f);

        // look -> colour, radius, intensity, height of the light on the body (0 feet .. 1 top), how it moves
        static readonly Dictionary<string, (Color c, float r, float i, float y, Kind k)> Table = new()
        {
            ["cinder_wolf"] = (Fire, 2.2f, 0.5f, 0.6f, Kind.Fire),
            ["ash_wraith"] = (Ember, 2f, 0.45f, 0.6f, Kind.Fire),
            ["scorched_deserter"] = (Ember, 1.6f, 0.35f, 0.5f, Kind.Fire),
            ["ember_treant"] = (Ember, 3f, 0.6f, 0.6f, Kind.Fire),
            ["ashen_stag"] = (Fire, 3.6f, 0.65f, 0.7f, Kind.Fire),
            ["eye_zealot"] = (Fire, 1.8f, 0.4f, 0.5f, Kind.Fire),
            ["despair_wisp"] = (Ghost, 2.2f, 0.5f, 0.5f, Kind.Breath),
            ["hollow_legionnaire"] = (Teal, 1.8f, 0.35f, 0.7f, Kind.Breath),
            ["weeping_sentinel"] = (Teal, 1.8f, 0.35f, 0.75f, Kind.Breath),
            ["echo_bat"] = (Teal, 1.5f, 0.3f, 0.5f, Kind.Breath),
            ["echo_wyrm"] = (Teal, 3f, 0.45f, 0.6f, Kind.Breath),
            ["mother_of_murmurs"] = (Violet, 3.2f, 0.5f, 0.6f, Kind.Breath),
            ["watcher_sigil"] = (Gold, 2.4f, 0.55f, 0.5f, Kind.Breath),
            ["high_seer"] = (Gold, 2.2f, 0.45f, 0.7f, Kind.Breath),
            ["king_aurelian"] = (Gold, 3.6f, 0.6f, 0.75f, Kind.Breath),
            ["lidless_eye"] = (EyeRed, 1.6f, 0.45f, 0.5f, Kind.Breath),
            ["sovereign_floating_eye"] = (EyeRed, 1.6f, 0.45f, 0.5f, Kind.Breath),
            ["eye_courtier"] = (EyeRed, 1.4f, 0.3f, 0.75f, Kind.Breath),
            ["eyeless_sovereign"] = (Violet, 4.5f, 0.6f, 0.6f, Kind.Breath),
        };

        /// <summary>The table's intensities times this: in the dark zones a light of 0.5 hardly shows on dark sprites.</summary>
        const float Boost = 1.9f;

        /// <summary>Adds the look's light to a monster whose body is `size` tall with its centre at the root.</summary>
        public static void Attach(Transform mob, string look, Vector2 size)
        {
            if (!Table.TryGetValue(look, out var t)) return;
            var go = new GameObject("Mob Light");
            go.transform.SetParent(mob, false);
            go.transform.localPosition = new Vector3(0, -size.y / 2f + size.y * t.y, 0);
            var l = go.AddComponent<Light2D>();
            l.lightType = Light2D.LightType.Point;
            l.color = t.c;
            l.intensity = t.i * Boost;
            l.pointLightOuterRadius = t.r;
            l.pointLightInnerRadius = 0f;
            l.falloffIntensity = 0.8f;
            if (t.k == Kind.Fire) go.AddComponent<Flicker>().baseIntensity = t.i * Boost;
            else
            {
                var p = go.AddComponent<Core.Pulse>();
                p.baseIntensity = t.i * Boost;
                p.speed = 1.6f;
            }
        }
    }
}
