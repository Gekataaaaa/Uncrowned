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
        const float MaxZoom = 6f;
        /// <summary>Screen width the location panel covers on the right (the map's plain art runs on under it).</summary>
        const float PanelCover = 680f;
        /// <summary>The zoom at which the whole road of a zone fits left of the panel; the map never zooms out past it.</summary>
        float FitZoom => Mathf.Max(1f, (viewport.rect.width - PanelCover) / MapLayout.RoadWidth);
        float lastViewW;
        /// <summary>Where to centre while the canvas settles to its real size (it may not have it at Start).</summary>
        MapLoc centreOn;
        /// <summary>Frames the view keeps re-centring on centreOn; a drag or the wheel ends it at once.</summary>
        int settleFrames = 15;

        RectTransform viewport, content;
        float zoom = 2f;
        Text regionHeader, infoTitle, infoBody, infoStatus, infoLoot, infoLevel, lootHead;
        RectTransform preview, lootCells;
        ScrollRect lootScroll;
        Button enterButton;
        /// <summary>Difficulty picked in the location window for the next run (GameState.Enter takes it, and Hell's keys).</summary>
        readonly Button[] difficultyButtons = new Button[3];
        readonly Text[] difficultyNotes = new Text[3];
        /// <summary>Normal, Hard, Hell: the skulls on the plates and the marks under a stop.</summary>
        static readonly Color[] DifficultyColors = { new(0.66f, 0.96f, 0.94f), new(1f, 0.67f, 0.31f), new(1f, 0.35f, 0.35f) };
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

            BuildFog();
            BuildRoads();
            foreach (var n in MapLayout.Nodes) BuildNode(n);
            var markerImg = UiKit.Image(content, "Hero Marker", Color.white, new Vector2(0, 1), Vector2.zero, new Vector2(11, 13), ArtKit.Sprite("WorldMap/Icons/hero_marker"));
            marker = markerImg.rectTransform;
            marker.pivot = new Vector2(0.5f, 0f);
            markerImg.raycastTarget = false;

            // Region name of what is in view, top centre.
            regionHeader = UiKit.Banner(root, "", new Vector2(0.5f, 1), new Vector2(-PanelCover / 2f, -52), 640, 28);

            BuildPanel(root);
            // No buttons or purse on the map: Esc (pause menu / back), I, K and M work from the keyboard.
            if (overlay) UiKit.CloseButton(root, new Vector2(1, 1), new Vector2(-60, -50), CloseOverlay);
            var hint = UiKit.Text(root, "Drag - move the map   |   Wheel - zoom   |   Enter - play   |   I - inventory   |   K - passives   |   " + (overlay ? "M - back" : "Esc - menu"), 20,
                new Vector2(0.5f, 0), new Vector2(-PanelCover / 2f, 30), new Vector2(1200, 30), color: UiKit.Muted);
            hint.horizontalOverflow = HorizontalWrapMode.Overflow;   // one line, at any UI scale step
            TextPlate.Add(hint);

            bool inTown = WorldMapData.Get(GameState.CurrentStageId)?.kind == NodeKind.Town;
            var start = MapLayout.Get(inTown ? GameState.CurrentStageId + "#0" : GameState.CurrentLocationId)
                        ?? MapLayout.Get("1-1#1");
            lastViewW = viewport.rect.width;
            centreOn = start;
            ApplyZoom(FitZoom, null);
            CenterOn(start);
            Select(start);
            PlaceMarker(start);
        }

        void BuildPanel(Transform root)
        {
            var panel = UiKit.Frame(root, "Info", new Vector2(1, 0.5f), new Vector2(-PanelCover / 2f, 0), new Vector2(PanelCover - 40, 1000));
            var p = panel.transform;
            // From the top: the place itself, its name, what it is, what it is worth going to for; at the bottom the
            // difficulty, the status and Enter.
            const float Col = PanelCover - 100;
            var top = new Vector2(0.5f, 1);
            preview = UiKit.Image(p, "Preview", new Color(0.02f, 0.04f, 0.05f), top, new Vector2(0, -158), new Vector2(592, 268)).rectTransform;
            preview.gameObject.AddComponent<RectMask2D>();
            UiKit.Sliced(UiKit.Image(p, "Preview Rim", Color.white, top, new Vector2(0, -158), new Vector2(604, 280)), "tile_frame_9s4").raycastTarget = false;
            infoTitle = UiKit.Banner(p, "", top, new Vector2(0, -306), 560, 32);
            infoBody = UiKit.Text(p, "", 28, top, new Vector2(0, -398), new Vector2(Col, 80));   // three lines of the big size
            infoBody.horizontalOverflow = HorizontalWrapMode.Wrap;
            infoBody.resizeTextForBestFit = true;   // the longer descriptions take the smaller size
            infoBody.resizeTextMaxSize = 28;
            infoBody.resizeTextMinSize = 16;
            infoBody.color = UiKit.Muted;
            lootHead = UiKit.Text(p, "WHAT THEY KEEP", 18, top, new Vector2(-Col / 4f, -462), new Vector2(Col / 2f, 26), TextAnchor.MiddleLeft, UiKit.Accent);
            infoLevel = UiKit.Text(p, "", 18, top, new Vector2(Col / 4f, -462), new Vector2(Col / 2f, 26), TextAnchor.MiddleRight);
            // Scrolls by wheel or drag; the window shows one row and the top of the next, so it reads as a list.
            var view = UiKit.Image(p, "Loot View", Color.clear, top, new Vector2(0, -550), new Vector2(592, LootView));
            view.gameObject.AddComponent<RectMask2D>();
            lootCells = UiKit.Rect(view.transform, "Loot Cells", top, Vector2.zero, new Vector2(592, LootView));
            lootCells.pivot = top;
            lootScroll = view.gameObject.AddComponent<ScrollRect>();
            lootScroll.content = lootCells;
            lootScroll.horizontal = false;
            lootScroll.movementType = ScrollRect.MovementType.Clamped;
            lootScroll.inertia = false;   // no coasting: the wheel moves it slowly and it stops at once
            lootScroll.scrollSensitivity = 5;   // x6 from the input module: 30 px a notch, a quarter of a row
            var track = UiKit.Image(p, "Loot Track", new Color(0.05f, 0.09f, 0.11f), top, new Vector2(296, -550), new Vector2(8, LootView));
            var thumb = UiKit.Image(track.transform, "Thumb", UiKit.Accent, new Vector2(0.5f, 0.5f), Vector2.zero, Vector2.zero);
            var bar = track.gameObject.AddComponent<Scrollbar>();
            bar.handleRect = thumb.rectTransform;
            bar.targetGraphic = thumb;
            bar.direction = Scrollbar.Direction.BottomToTop;
            lootScroll.verticalScrollbar = bar;
            lootScroll.verticalScrollbarVisibility = ScrollRect.ScrollbarVisibility.AutoHide;
            infoLoot = UiKit.Text(p, "", 18, top, new Vector2(0, -652), new Vector2(Col + 20, 60));
            infoLoot.supportRichText = true;
            for (int d = 0; d < difficultyButtons.Length; d++)
            {
                int dd = d;
                var b = difficultyButtons[d] = UiKit.Button(p, "", new Vector2(0.5f, 0), new Vector2(-199 + d * 199, 234), new Vector2(188, 120), () => PickDifficulty(dd), 32);
                b.transition = Selectable.Transition.None;   // ShowDifficulty picks the plate: the chosen one is lit
                var name = b.GetComponentInChildren<Text>();
                name.rectTransform.sizeDelta = new Vector2(172, 40);
                name.rectTransform.anchoredPosition = new Vector2(0, -8);
                for (int k = 0; k <= d; k++)
                {
                    var skull = UiKit.Image(b.transform, "Skull", DifficultyColors[d], new Vector2(0.5f, 1), new Vector2(-18 * d + k * 36, -26), new Vector2(28, 28), UiKit.Skin("i_skull"));
                    skull.raycastTarget = false;
                }
                difficultyNotes[d] = UiKit.Text(b.transform, "", 16, new Vector2(0.5f, 0), new Vector2(0, 21), new Vector2(176, 24));
            }
            infoStatus = UiKit.Text(p, "", 22, new Vector2(0.5f, 0), new Vector2(0, 144), new Vector2(Col, 40), color: UiKit.Muted);
            enterButton = UiKit.Button(p, "Enter", new Vector2(0.5f, 0), new Vector2(0, 76), new Vector2(400, 84), Enter, 32);
        }

        const float LootView = 142, LootRow = 124;
        const int LootColumns = 5;

        /// <summary>Fills the grid of drops and puts it back to its top row.</summary>
        void ShowLoot(System.Collections.Generic.List<(string icon, string name, Color color)> loot)
        {
            foreach (Transform c in lootCells) Destroy(c.gameObject);
            int rows = (loot.Count + LootColumns - 1) / LootColumns;
            lootCells.sizeDelta = new Vector2(592, Mathf.Max(LootView, rows * LootRow));
            lootScroll.StopMovement();
            lootCells.anchoredPosition = Vector2.zero;
            for (int i = 0; i < loot.Count; i++)
            {
                int inRow = rows == 1 ? loot.Count : LootColumns;   // a short list is centred
                LootCell(new Vector2((i % LootColumns - (inRow - 1) / 2f) * 114f - (rows > 1 ? 6 : 0), -42 - i / LootColumns * LootRow), loot[i].icon, loot[i].name, loot[i].color);
            }
        }

        /// <summary>One thing that drops here: its icon in a cell of its colour, its name under it.</summary>
        void LootCell(Vector2 at, string icon, string name, Color color)
        {
            const float size = 80;
            var top = new Vector2(0.5f, 1);
            var cell = UiKit.Sliced(UiKit.Image(lootCells, "Cell", color, top, at, new Vector2(size, size)), "slot_9s4");
            cell.raycastTarget = false;
            UiKit.CellFill(cell.transform, color, size);
            var img = UiKit.Image(cell.transform, "Icon", Color.white, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(48, 48), ArtKit.Sprite(icon));
            img.preserveAspect = true;
            img.raycastTarget = false;
            var t = UiKit.Text(lootCells, name.Length > 14 ? name.Replace("-", "-\n") : name, 16, top, at + new Vector2(0, -62), new Vector2(110, 36), TextAnchor.UpperCenter, Color.Lerp(color, Color.white, 0.35f));
            t.horizontalOverflow = HorizontalWrapMode.Wrap;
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

        /// <summary>
        /// Zones not open yet are drawn 2x darker (a black veil of 1/2). Built before the roads and the stops,
        /// so those stay as bright as they are.
        /// </summary>
        void BuildFog()
        {
            foreach (var z in WorldMapData.Nodes)
            {
                if (z.kind == NodeKind.Town || WorldMapData.IsUnlocked(z) || MapLayout.ZoneSpan(z.id) is not { } span) continue;
                var fog = UiKit.Image(content, "Fog " + z.id, new Color(0, 0, 0, 1f - 1f / 2f), new Vector2(0, 1),
                    new Vector2(MapLayout.ArtSize.x / 2f, -(span.y0 + span.y1) / 2f), new Vector2(MapLayout.ArtSize.x, span.y1 - span.y0));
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
            // Which difficulties are behind it: a mark each, dark until it is cleared there.
            if (!Cleared(n)) return;
            for (int d = 0; d < DifficultyColors.Length; d++)
                UiKit.Image(content, "Mark", GameState.IsClearedOn(n.Id, d) ? DifficultyColors[d] : new Color(0.25f, 0.32f, 0.35f), new Vector2(0, 1),
                    At(n) + new Vector2((d - 1) * 6, n.IsBoss ? -11 : -9), new Vector2(7, 7), UiKit.Skin("map_pip")).raycastTarget = false;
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
            settleFrames = 0;
            content.anchoredPosition += screenDelta / RootScale;
            Clamp();
        }

        public void ZoomAt(float steps, Vector2 screenPos)
        {
            settleFrames = 0;
            float z = Mathf.Clamp(zoom + steps, FitZoom, MaxZoom);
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
            // The info panel covers the right of the screen: centre in what is left.
            float visibleW = viewport.rect.width - PanelCover;
            content.anchoredPosition = new Vector2(visibleW / 2f - n.px.x * zoom, -(viewport.rect.height / 2f - n.px.y * zoom));
            Clamp();
        }

        void Clamp()
        {
            float w = MapLayout.ArtSize.x * zoom, h = MapLayout.ArtSize.y * zoom;
            float vw = viewport.rect.width, vh = viewport.rect.height;
            var p = content.anchoredPosition;
            // The map's left edge stays at the screen's left edge; its plain right part runs on under the panel.
            // At the fit zoom the whole road is in view: nothing to pan sideways.
            p.x = zoom <= FitZoom + 0.001f ? 0 : Mathf.Clamp(p.x, Mathf.Min(0, vw - w), 0);
            p.y = h < vh ? -(vh - h) / 2f : Mathf.Clamp(p.y, 0, h - vh);
            content.anchoredPosition = p;
        }

        void Update()
        {
            // First frames: the canvas may still be getting its size, so stay on the start location.
            if (settleFrames > 0 && centreOn != null)
            {
                settleFrames--;
                lastViewW = viewport.rect.width;
                ApplyZoom(FitZoom, null);
                CenterOn(centreOn);
            }
            // Later the window or the UI scale step changed: a map at the fit zoom (or now below it) follows
            // the new fit, keeping the map point in the middle of the visible part where it is.
            else if (!Mathf.Approximately(viewport.rect.width, lastViewW))
            {
                float oldFit = Mathf.Max(1f, (lastViewW - PanelCover) / MapLayout.RoadWidth);
                lastViewW = viewport.rect.width;
                Vector2 mid = new((lastViewW - PanelCover) / 2f, -viewport.rect.height / 2f);
                Vector2 point = (mid - content.anchoredPosition) / zoom;
                if (zoom < FitZoom || Mathf.Approximately(zoom, oldFit)) ApplyZoom(FitZoom, null);
                content.anchoredPosition = mid - point * zoom;
                Clamp();
            }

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
            else if (kb.escapeKey.wasPressedThisFrame && Time.frameCount != GameMenus.ConsumedFrame) { PauseMenu.Open(); return; }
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

            LocationPreview.Build(preview, n.zone, n.IsTown ? 0 : n.index, Unlocked(n));

            if (n.IsTown)
            {
                var town = WorldMapData.Get(n.zone);
                infoTitle.text = town.title.Replace("  ", " ");
                infoBody.text = town.description;
                lootHead.text = infoLevel.text = "";
                ShowLoot(new());
                infoLoot.text = "Town: rest, the forge and the merchant. No monsters.";
                bool open = Unlocked(n);
                var gate = MapLayout.Get(WorldMapData.TownGate(town) ?? "");
                infoStatus.text = open ? "A safe place to rest"
                    : "Locked - clear " + (gate != null ? WorldMapData.LocationName(WorldMapData.Get(gate.zone), gate.index) : "the road to it") + " first";
                enterButton.interactable = open;
                ShowDifficulty(false);
                return;
            }

            var zone = WorldMapData.Get(n.zone);
            bool unlocked = Unlocked(n);
            infoTitle.text = WorldMapData.LocationName(zone, n.index);
            infoBody.text = n.IsBoss ? $"The lair of {Plain(StageTheme.For(n.zone).bossName)}. {zone.description}" : zone.description;
            lootHead.text = n.IsBoss ? "WHAT THE BOSS KEEPS" : "WHAT THEY KEEP";
            infoLevel.text = $"monster level {LootTable.MonsterLevel(WorldMapData.PowerTier(n.zone, n.index))}";
            infoLoot.text = LootTable.Summary(n.zone, n.index);
            ShowLoot(LootTable.Drops(n.zone, n.index));

            if (!WorldMapData.IsUnlocked(zone)) infoStatus.text = "Locked - clear " + WorldMapData.Get(zone.requires)?.title.Replace("  ", " ") + " first";
            else if (!unlocked) infoStatus.text = "Locked - clear a location next to it first";
            else infoStatus.text = Cleared(n) ? (n.IsBoss ? "Cleared - farm it again" : "Cleared") : "Not cleared";
            enterButton.interactable = unlocked && zone.playable;
            ShowDifficulty(true);
        }

        /// <summary>A boss's name inside a sentence: no capital "The", no title after a comma.</summary>
        static string Plain(string boss)
        {
            boss = boss.Split(',')[0];
            return boss.StartsWith("The ") ? "the " + boss[4..] : boss;
        }

        void PickDifficulty(int d)
        {
            GameState.Difficulty = d;   // only the preview: the keys are taken on entry
            Select(selected);
        }

        /// <summary>The three buttons: the picked one lit, Hell with the keys it needs; the loot preview follows the pick.</summary>
        void ShowDifficulty(bool show)
        {
            for (int d = 0; d < difficultyButtons.Length; d++)
            {
                var b = difficultyButtons[d];
                b.gameObject.SetActive(show);
                if (!show) continue;
                bool picked = d == GameState.Difficulty, cleared = GameState.IsClearedOn(selected.Id, d), shortOfKeys = d == 2 && GameState.Keys < GameState.HellKeys;
                b.GetComponent<Image>().sprite = UiKit.Skin(picked ? "button_hover_9s5" : "button_down_9s5");
                var label = b.GetComponentInChildren<Text>();
                label.text = GameState.DifficultyNames[d];
                label.color = picked ? DifficultyColors[d] : UiKit.Muted;
                difficultyNotes[d].text = d == 2 ? $"{GameState.Keys} / {GameState.HellKeys} keys" : cleared ? "cleared" : d == 1 ? "richer loot" : "";
                difficultyNotes[d].color = shortOfKeys ? new Color(1f, 0.46f, 0.43f) : picked ? Color.white : UiKit.Dim;
            }
        }

        /// <summary>Takes the picked difficulty (Hell's keys); false with a message if the keys are short.</summary>
        bool PayDifficulty()
        {
            if (GameState.Enter(GameState.Difficulty)) return true;
            infoStatus.text = $"<color=#ff7a7a>Hell needs {GameState.HellKeys} abyss keys, you have {GameState.Keys}. Monsters drop them.</color>";
            infoStatus.supportRichText = true;
            return false;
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
            if (!PayDifficulty()) return;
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
