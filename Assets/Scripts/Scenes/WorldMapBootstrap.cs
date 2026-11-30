using System.Collections.Generic;
using Uncrowned.Core;
using Uncrowned.Items;
using Uncrowned.Player;
using Uncrowned.UI;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace Uncrowned.Scenes
{
    /// <summary>
    /// The big world map (Darkrise-style): the whole climb from the bottom of the Abyss to Etheraion as one
    /// picture (Resources/Art/WorldMap/Big, made by Tools/ArtGen/big_map.py) with all 100 locations on a
    /// branching road. Drag with the mouse (or WASD / arrows) to look around, wheel to zoom, click a location
    /// to see it and what drops there, Enter to play it. Locked regions sit under fog.
    /// </summary>
    public class WorldMapBootstrap : MonoBehaviour
    {
        const float MinZoom = 2f, MaxZoom = 6f;

        RectTransform viewport, content;
        float zoom = 4f;
        Text regionHeader, infoRegion, infoTitle, infoBody, infoStatus, infoLoot;
        Button enterButton, riftButton;
        MapLoc selected;
        RectTransform marker;
        readonly Dictionary<string, Image> nodeImages = new();

        /// <summary>
        /// Opened from inside a location (M / Esc): the map shows over the paused game and closes back into it;
        /// only Travel leaves the location.
        /// </summary>
        public bool overlay;
        static WorldMapBootstrap openOverlay;
        int openedFrame;
        public static bool OverlayOpen => openOverlay != null;
        /// <summary>Frame the overlay was closed by a key, so the location does not reopen it with the same press.</summary>
        public static int LastClosedFrame = -1;

        public static void OpenOverlay()
        {
            if (openOverlay != null) return;
            InventoryUi.Close();
            SkillTreeUi.Close();
            SkillsUi.Close();
            var go = new GameObject("World Map Overlay");
            openOverlay = go.AddComponent<WorldMapBootstrap>();
            openOverlay.overlay = true;
            openOverlay.openedFrame = Time.frameCount;
        }

        public static void CloseOverlay()
        {
            if (openOverlay != null) Destroy(openOverlay.gameObject);
            openOverlay = null;
        }

        void OnDestroy() { if (openOverlay == this) openOverlay = null; }

        void Start()
        {
            if (!overlay) MenuCamera.Setup(new Color(0.04f, 0.03f, 0.06f));
            var root = UiKit.Canvas("World Map", overlay ? 480 : 0);
            root.SetParent(transform, false);

            // Viewport: the whole screen; the map content inside it is panned and zoomed.
            var vpImg = UiKit.Fill(root, "Viewport", new Color(0.03f, 0.02f, 0.05f));
            viewport = vpImg.rectTransform;
            viewport.gameObject.AddComponent<RectMask2D>();
            var drag = viewport.gameObject.AddComponent<MapDrag>();
            drag.map = this;

            var mapImg = UiKit.Image(viewport, "Map", Color.white, new Vector2(0, 1), Vector2.zero, MapLayout.ArtSize, ArtKit.Sprite("WorldMap/Big/map"));
            content = mapImg.rectTransform;
            content.pivot = new Vector2(0, 1);
            mapImg.raycastTarget = false;

            BuildRoads();
            BuildFog();
            foreach (var n in MapLayout.Nodes) BuildNode(n);
            var markerImg = UiKit.Image(content, "Hero Marker", Color.white, new Vector2(0, 1), Vector2.zero, new Vector2(11, 13), ArtKit.Sprite("WorldMap/Icons/hero_marker"));
            marker = markerImg.rectTransform;
            marker.pivot = new Vector2(0.5f, 0f);
            markerImg.raycastTarget = false;

            // Region name of what is in view, top centre.
            regionHeader = UiKit.Banner(root, "", new Vector2(0.5f, 1), new Vector2(-300, -205), 640, 28);

            BuildPanel(root);
            if (overlay)
            {
                UiKit.Button(root, "Back (M)", new Vector2(0, 1), new Vector2(140, -50), new Vector2(220, 56), CloseOverlay, 22);
                UiKit.CloseButton(root, new Vector2(1, 1), new Vector2(-60, -50), CloseOverlay);
            }
            else
                UiKit.Button(root, "Main Menu", new Vector2(0, 1), new Vector2(140, -50), new Vector2(220, 56),
                    () => SceneTransition.Load(GameState.MainMenuScene), 22);
            UiKit.Button(root, "Inventory (I)", new Vector2(0, 1), new Vector2(390, -50), new Vector2(240, 56), () => InventoryUi.Toggle(), 22);
            UiKit.Button(root, "Passives (K)", new Vector2(0, 1), new Vector2(620, -50), new Vector2(200, 56), () => SkillTreeUi.Toggle(), 22);
            UiKit.Button(root, "Shop", new Vector2(0, 1), new Vector2(810, -50), new Vector2(160, 56), ShopUi.Open, 22);
            // Difficulty: its own map progress, stronger monsters, better loot. Opens after the king falls.
            if (!overlay)
                for (int d = 0; d < GameState.DifficultyNames.Length; d++)
                {
                    int dd = d;
                    bool open = d <= GameState.MaxDifficulty;
                    var b = UiKit.Button(root, open ? GameState.DifficultyNames[d] : GameState.DifficultyNames[d] + " (locked)", new Vector2(0.5f, 1),
                        new Vector2(-330 + d * 190, -130), new Vector2(180, 50), () =>
                        {
                            GameState.Difficulty = dd;
                            SceneTransition.Load(GameState.WorldMapScene);
                        }, 18);
                    b.interactable = open && d != GameState.Difficulty;
                    if (d == GameState.Difficulty) b.GetComponentInChildren<Text>().color = new Color(1f, 0.55f, 0.45f);
                }
            // Purse, top-left under the buttons.
            var purse = UiKit.Inset(root, "Purse", new Vector2(0, 1), new Vector2(260, -120), new Vector2(480, 48));
            UiKit.Image(purse.transform, "Gold", Color.white, new Vector2(0, 0.5f), new Vector2(30, 0), new Vector2(30, 30), UiKit.Skin("i_gold")).raycastTarget = false;
            UiKit.Text(purse.transform, GameState.Gold.ToString("N0"), 24, new Vector2(0, 0.5f), new Vector2(130, 0), new Vector2(160, 40), TextAnchor.MiddleLeft, new Color(0.93f, 0.85f, 0.47f));
            UiKit.Image(purse.transform, "Crystals", Color.white, new Vector2(0, 0.5f), new Vector2(250, 0), new Vector2(30, 30), UiKit.Skin("i_crystal")).raycastTarget = false;
            UiKit.Text(purse.transform, GameState.Crystals.ToString("N0"), 24, new Vector2(0, 0.5f), new Vector2(350, 0), new Vector2(160, 40), TextAnchor.MiddleLeft, new Color(0.82f, 0.66f, 1f));
            TextPlate.Add(UiKit.Text(root, "Drag - move the map   ·   Wheel - zoom   ·   Click - pick a location   ·   Enter - play", 20,
                new Vector2(0.5f, 0), new Vector2(-280, 30), new Vector2(1200, 30), color: UiKit.Muted));

            bool inTown = WorldMapData.Get(GameState.CurrentStageId)?.kind == NodeKind.Town;
            var start = MapLayout.Get(inTown ? GameState.CurrentStageId + "#0" : GameState.CurrentLocationId)
                        ?? MapLayout.Get("1-1#1");
            ApplyZoom(zoom, null);
            CenterOn(start);
            Select(start);
            PlaceMarker(start);
        }

        void BuildPanel(Transform root)
        {
            var panel = UiKit.Frame(root, "Info", new Vector2(1, 0.5f), new Vector2(-300, 0), new Vector2(560, 1000));
            var p = panel.transform;
            infoRegion = UiKit.Text(p, "", 22, new Vector2(0.5f, 1), new Vector2(0, -44), new Vector2(500, 36), color: UiKit.Muted);
            infoTitle = UiKit.Text(p, "", 34, new Vector2(0.5f, 1), new Vector2(0, -110), new Vector2(510, 90), color: UiKit.Gold);
            infoTitle.fontStyle = FontStyle.Bold;
            infoTitle.font = UiKit.TitleFont;
            UiKit.Divider(p, new Vector2(0.5f, 1), new Vector2(0, -152), 480);
            UiKit.Inset(p, "Loot Inset", new Vector2(0.5f, 1), new Vector2(0, -520), new Vector2(520, 400));
            infoBody = UiKit.Text(p, "", 22, new Vector2(0.5f, 1), new Vector2(0, -243), new Vector2(490, 150), TextAnchor.UpperLeft);
            UiKit.Text(p, "LOOT", 22, new Vector2(0.5f, 1), new Vector2(0, -335), new Vector2(490, 30), TextAnchor.UpperLeft, UiKit.Muted);
            infoLoot = UiKit.Text(p, "", 20, new Vector2(0.5f, 1), new Vector2(0, -530), new Vector2(490, 360), TextAnchor.UpperLeft);
            infoLoot.supportRichText = true;
            infoStatus = UiKit.Text(p, "", 22, new Vector2(0.5f, 0), new Vector2(0, 170), new Vector2(490, 40), color: UiKit.Muted);
            enterButton = UiKit.Button(p, "Enter", new Vector2(0.5f, 0), new Vector2(-122, 95), new Vector2(250, 72), Enter);
            // Abyssal Rift: a timed run of a cleared location with two modifiers (Core/Rift.cs).
            riftButton = UiKit.Button(p, "Abyssal Rift", new Vector2(0.5f, 0), new Vector2(132, 95), new Vector2(250, 72), EnterRift, 24);
            riftButton.GetComponent<UnityEngine.UI.Image>().color = new Color(0.85f, 0.7f, 1f);
        }

        // ---------------------------------------------------------------- map contents

        static Vector2 At(MapLoc n) => new(n.px.x, -n.px.y);

        bool Unlocked(MapLoc n)
        {
            if (n.IsTown) return WorldMapData.Get(n.zone) is { } t && WorldMapData.IsUnlocked(t);
            var zone = WorldMapData.Get(n.zone);
            return zone != null && WorldMapData.IsLocationUnlocked(zone, n.index);
        }

        bool Cleared(MapLoc n) => !n.IsTown && GameState.IsCleared(n.Id);

        /// <summary>Dotted road from every location back to each one it opens from; gold once open.</summary>
        void BuildRoads()
        {
            var open = ArtKit.Sprite("WorldMap/Icons/path_dot_open");
            var shut = ArtKit.Sprite("WorldMap/Icons/path_dot_locked");
            foreach (var n in MapLayout.Nodes)
                foreach (var pid in n.parents)
                {
                    var p = MapLayout.Get(pid);
                    if (p == null) continue;
                    Vector2 a = At(p), b = At(n);
                    int steps = Mathf.Max(1, Mathf.FloorToInt((b - a).magnitude / 4f));
                    var dot = Unlocked(n) ? open : shut;
                    for (int i = 1; i < steps; i++)
                    {
                        var img = UiKit.Image(content, "Road", Color.white, new Vector2(0, 1), Vector2.Lerp(a, b, i / (float)steps), Vector2.one, dot);
                        img.raycastTarget = false;
                    }
                }
        }

        /// <summary>Dark veil over every region whose first zone is still locked.</summary>
        void BuildFog()
        {
            for (int r = 0; r < WorldMapData.Regions.Length; r++)
            {
                MapNode first = null;
                foreach (var z in WorldMapData.Nodes)
                    if (z.region == r && z.kind != NodeKind.Town) { first = z; break; }
                if (first == null || WorldMapData.IsUnlocked(first)) continue;
                var (y0, y1) = MapLayout.RegionSpan(r);
                var fog = UiKit.Image(content, "Fog " + r, new Color(0.04f, 0.03f, 0.07f, 0.72f), new Vector2(0, 1),
                    new Vector2(MapLayout.ArtSize.x / 2f, -(y0 + y1) / 2f), new Vector2(MapLayout.ArtSize.x, y1 - y0));
                fog.raycastTarget = false;
            }
        }

        string IconFor(MapLoc n)
        {
            if (n.IsTown) return "node_town";
            if (n.IsBoss) return n.zone == "etheraion" ? "node_castle" : "node_boss";
            return "node_stage_" + (Cleared(n) ? "cleared" : Unlocked(n) ? "open" : "locked");
        }

        void BuildNode(MapLoc n)
        {
            var sprite = ArtKit.Sprite("WorldMap/Icons/" + IconFor(n));
            var size = sprite != null ? sprite.rect.size : new Vector2(9, 9);
            var img = UiKit.Image(content, "Node " + n.Id, Color.white, new Vector2(0, 1), At(n), size, sprite);
            if (n.IsBoss && n.zone == "etheraion") img.rectTransform.pivot = new Vector2(0.5f, 4.5f / 29f);
            else if (n.IsBoss) img.rectTransform.pivot = new Vector2(0.5f, 6.5f / 15f);
            // Locked lairs and the town keep their own icon, greyed out.
            if ((n.IsBoss || n.IsTown) && !Unlocked(n)) img.color = new Color(0.45f, 0.42f, 0.55f);
            else if (n.IsBoss && Cleared(n)) img.color = new Color(0.75f, 0.7f, 0.8f);
            img.gameObject.AddComponent<Button>().onClick.AddListener(() => Select(n));
            nodeImages[n.Id] = img;
        }

        void PlaceMarker(MapLoc n)
        {
            if (n == null) return;
            marker.anchoredPosition = At(n) + new Vector2(0, n.IsBoss ? 9 : 5);
        }

        // ---------------------------------------------------------------- pan and zoom

        public void Pan(Vector2 screenDelta)
        {
            // UI units on the canvas -> content moves by the same amount.
            content.anchoredPosition += screenDelta / RootScale;
            Clamp();
        }

        public void ZoomAt(float steps, Vector2 screenPos)
        {
            float z = Mathf.Clamp(zoom + steps, MinZoom, MaxZoom);
            if (Mathf.Approximately(z, zoom)) return;
            ApplyZoom(z, screenPos);
        }

        float RootScale => viewport.lossyScale.x > 0 ? viewport.lossyScale.x : 1f;

        void ApplyZoom(float z, Vector2? screenPos)
        {
            // Keep the map point under the cursor where it is.
            Vector2 local = Vector2.zero;
            if (screenPos.HasValue)
                RectTransformUtility.ScreenPointToLocalPointInRectangle(viewport, screenPos.Value, null, out local);
            Vector2 vpTopLeft = new(viewport.rect.xMin, viewport.rect.yMax);
            Vector2 pointer = local - vpTopLeft;   // relative to the viewport's top-left
            Vector2 mapPoint = (pointer - content.anchoredPosition) / zoom;
            zoom = z;
            content.localScale = new Vector3(zoom, zoom, 1);
            if (screenPos.HasValue) content.anchoredPosition = pointer - mapPoint * zoom;
            Clamp();
        }

        void CenterOn(MapLoc n)
        {
            if (n == null) return;
            // The info panel covers the right 600 units: centre in what is left.
            float visibleW = viewport.rect.width - 600f;
            content.anchoredPosition = new Vector2(visibleW / 2f - n.px.x * zoom, -(viewport.rect.height / 2f - n.px.y * zoom));
            Clamp();
        }

        void Clamp()
        {
            float w = MapLayout.ArtSize.x * zoom, h = MapLayout.ArtSize.y * zoom;
            float vw = viewport.rect.width, vh = viewport.rect.height;
            var p = content.anchoredPosition;
            // Leave room for the panel on the right so the right edge of the map can come out from under it.
            float minX = Mathf.Min(0, vw - 600f - w), maxX = Mathf.Max(0, vw - 600f - w) / 2f;
            p.x = w + 600f < vw ? (vw - 600f - w) / 2f : Mathf.Clamp(p.x, minX, maxX);
            p.y = h < vh ? -(vh - h) / 2f : Mathf.Clamp(p.y, 0, h - vh);
            content.anchoredPosition = p;
        }

        void Update()
        {
            // Region in the middle of the view.
            float centreY = (content.anchoredPosition.y + viewport.rect.height / 2f) / zoom;
            regionHeader.text = WorldMapData.Regions[MapLayout.RegionAt(centreY)].ToUpperInvariant();

            if (selected != null && nodeImages.TryGetValue(selected.Id, out var sel))
                sel.rectTransform.localScale = Vector3.one * (1.3f + Mathf.Sin(Time.unscaledTime * 5f) * 0.12f);   // the map may sit over a paused location

            if (SceneTransition.Busy) return;
            // In a location the stage reads I / K / Esc for the menus (GameMenus); on the map scene, this does.
            if (overlay ? (InventoryUi.IsOpen || SkillTreeUi.IsOpen || SkillsUi.IsOpen) : GameMenus.Handle()) return;
            var kb = Keyboard.current;
            if (kb == null) return;
            if (overlay)
            {
                // Not with the key that opened it, nor with an Esc that just closed the inventory.
                int f = Time.frameCount;
                if (f > openedFrame && f != GameMenus.ConsumedFrame && (kb.escapeKey.wasPressedThisFrame || kb.mKey.wasPressedThisFrame))
                {
                    LastClosedFrame = f;
                    CloseOverlay();
                    return;
                }
            }
            else if (kb.escapeKey.wasPressedThisFrame) SceneTransition.Load(GameState.MainMenuScene);
            if (kb.enterKey.wasPressedThisFrame && enterButton.interactable) Enter();
            Vector2 move = Vector2.zero;
            if (kb.aKey.isPressed || kb.leftArrowKey.isPressed) move.x += 1;
            if (kb.dKey.isPressed || kb.rightArrowKey.isPressed) move.x -= 1;
            if (kb.wKey.isPressed || kb.upArrowKey.isPressed) move.y -= 1;
            if (kb.sKey.isPressed || kb.downArrowKey.isPressed) move.y += 1;
            if (move != Vector2.zero) Pan(move * 900f * Time.unscaledDeltaTime * RootScale);
        }

        // ---------------------------------------------------------------- selection

        void Select(MapLoc n)
        {
            if (selected != null && nodeImages.TryGetValue(selected.Id, out var old)) old.rectTransform.localScale = Vector3.one;
            selected = n;
            if (n == null) return;

            if (n.IsTown)
            {
                var town = WorldMapData.Get(n.zone);
                infoRegion.text = WorldMapData.Regions[town.region].ToUpperInvariant();
                infoTitle.text = town.title.Replace("  ", " ");
                infoBody.text = town.description;
                infoLoot.text = "Town: rest, the forge and the merchant. No monsters.";
                bool open = Unlocked(n);
                infoStatus.text = open ? "A safe place to rest" : "Locked - defeat the boss of " + WorldMapData.Get(town.requires)?.title + " first";
                enterButton.interactable = open;
                riftButton.interactable = false;
                return;
            }

            var zone = WorldMapData.Get(n.zone);
            bool unlocked = Unlocked(n);
            infoRegion.text = WorldMapData.Regions[zone.region].ToUpperInvariant();
            infoTitle.text = WorldMapData.LocationName(zone, n.index);
            int tier = WorldMapData.PowerTier(n.zone, n.index);
            infoBody.text = (n.IsBoss ? "Boss lair: " + StageTheme.For(n.zone).bossName + ".\n" : "") + zone.description
                            + $"\n<color=#b8a8d8>Monster level {LootTable.MonsterLevel(tier)}</color>";
            infoBody.supportRichText = true;
            infoLoot.text = LootTable.Preview(n.zone, n.index);

            if (!WorldMapData.IsUnlocked(zone)) infoStatus.text = "Locked - clear " + WorldMapData.Get(zone.requires)?.title.Replace("  ", " ") + " first";
            else if (!unlocked) infoStatus.text = "Locked - clear a location next to it first";
            else if (Cleared(n))
            {
                float best = Rift.Best(n.zone, n.index);
                infoStatus.text = n.IsBoss ? "Cleared - farm it again"
                    : "Cleared  ·  best rift time " + (best > 0 ? Rift.Clock(best) : "-");
            }
            else infoStatus.text = "Not cleared";
            enterButton.interactable = unlocked && zone.playable;
            riftButton.interactable = unlocked && zone.playable && !n.IsBoss && Cleared(n);
        }

        void EnterRift()
        {
            if (selected == null || !riftButton.interactable) return;
            Rift.Begin(selected.zone, selected.index);
            Time.timeScale = 1f;
            GameState.CurrentStageId = selected.zone;
            GameState.CurrentLocation = selected.index;
            SceneTransition.LoadLocation(WorldMapData.Get(selected.zone), selected.index);
        }

        void Enter()
        {
            if (selected == null || !enterButton.interactable) return;
            Time.timeScale = 1f;   // the location under the overlay was paused
            if (selected.IsTown)
            {
                GameState.CurrentStageId = selected.zone;
                SceneTransition.Load(WorldMapData.Get(selected.zone));
                return;
            }
            GameState.CurrentStageId = selected.zone;
            GameState.CurrentLocation = selected.index;
            SceneTransition.LoadLocation(WorldMapData.Get(selected.zone), selected.index);
        }
    }

    /// <summary>Mouse drag and wheel on the map viewport (drags that start on a node also move the map).</summary>
    public class MapDrag : MonoBehaviour, IDragHandler, IScrollHandler
    {
        public WorldMapBootstrap map;
        public void OnDrag(PointerEventData e) => map.Pan(e.delta);
        public void OnScroll(PointerEventData e) => map.ZoomAt(Mathf.Sign(e.scrollDelta.y), e.position);
    }
}
