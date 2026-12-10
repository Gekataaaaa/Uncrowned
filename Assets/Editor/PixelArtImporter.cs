using UnityEditor;
using UnityEngine;

namespace Uncrowned.EditorTools
{
    /// <summary>
    /// Import settings for everything under Assets/Resources/Art: crisp pixel sprites at 16 PPU.
    /// Character frames pivot at the feet; weapons pivot at the grip.
    /// </summary>
    public class PixelArtImporter : AssetPostprocessor
    {
        public const int PixelsPerUnit = 16;

        void OnPreprocessTexture()
        {
            if (!assetPath.StartsWith("Assets/Resources/Art/")) return;

            var ti = (TextureImporter)assetImporter;
            ti.textureType = TextureImporterType.Sprite;
            ti.spriteImportMode = SpriteImportMode.Single;
            ti.spritePixelsPerUnit = PixelsPerUnit;
            // Painted art (the menu's key art) is smooth; everything else is crisp pixels.
            ti.filterMode = assetPath.Contains("/Menu/") ? FilterMode.Bilinear : FilterMode.Point;
            ti.textureCompression = TextureImporterCompression.Uncompressed;
            ti.mipmapEnabled = false;
            ti.alphaIsTransparency = true;
            // Empowered monsters are repainted at runtime (EliteAffixes.Recolor), which reads the pixels.
            // Backdrop layers too: ArtKit measures how bright they are and dims the bright ones (BackdropTint).
            string file = System.IO.Path.GetFileNameWithoutExtension(assetPath);
            bool backdropLayer = file is "0_sky" or "1_far" or "1_back" or "1_back_in" or "2_mid";
            // Ground tiles and mass art: TerrainMass fills a location's whole relief from them.
            ti.isReadable = assetPath.Contains("/Mobs/") || backdropLayer || file is "ground_tile" or "mass_cap" or "mass_body";
            if (backdropLayer) ti.maxTextureSize = 8192;   // Etheraion's rooms are several screens wide (halls_rooms.py)

            var settings = new TextureImporterSettings();
            ti.ReadTextureSettings(settings);
            settings.spriteMeshType = SpriteMeshType.FullRect;
            if (assetPath.Contains("/Hero/knight_"))
            {
                // Little Fantasy knight: 112x64 frames, body centred on x=54, feet 8 px above the bottom.
                settings.spriteAlignment = (int)SpriteAlignment.Custom;
                settings.spritePivot = new Vector2(54f / 112f, 8f / 64f);
            }
            else if (assetPath.Contains("/UI/") || assetPath.Contains("/Bosses/Fx/"))   // boss projectiles and circles turn round their middle
            {
                settings.spriteAlignment = (int)SpriteAlignment.Center;
            }
            else
            {
                settings.spriteAlignment = (int)SpriteAlignment.BottomCenter; // feet
                // Scenery stands on its lowest opaque pixel, not on the bottom of the picture: some props are drawn
                // with empty rows under their feet (crystals 9-11 px, banners), which made them hover.
                if (IsScenery(assetPath) && !backdropLayer)
                {
                    int empty = EmptyBottomRows(assetPath, out int h);
                    if (empty > 0 && empty < h)
                    {
                        settings.spriteAlignment = (int)SpriteAlignment.Custom;
                        settings.spritePivot = new Vector2(0.5f, empty / (float)h);
                    }
                }
            }
            ti.SetTextureSettings(settings);

            // UI skin pieces named "<name>_9s<N>" are 9-sliced with an N px border (Tools/ArtGen/ui_skin.py).
            var m = System.Text.RegularExpressions.Regex.Match(System.IO.Path.GetFileNameWithoutExtension(assetPath), @"_9s(\d+)$");
            if (m.Success)
            {
                float b = float.Parse(m.Groups[1].Value);
                ti.spriteBorder = new Vector4(b, b, b, b);
            }
        }

        static bool IsScenery(string path) =>
            path.Contains("/Art/Backgrounds/") || path.Contains("/Art/Town/") || path.Contains("/Art/Towns/") || path.Contains("/Art/Transitions/");

        /// <summary>Fully transparent rows at the bottom of the PNG on disk (and its height).</summary>
        static int EmptyBottomRows(string path, out int height)
        {
            height = 0;
            var tex = new Texture2D(2, 2);
            try
            {
                if (!tex.LoadImage(System.IO.File.ReadAllBytes(path))) return 0;
                height = tex.height;
                var px = tex.GetPixels32();   // row 0 is the bottom
                for (int y = 0; y < tex.height; y++)
                    for (int x = 0; x < tex.width; x++)
                        if (px[y * tex.width + x].a > 8) return y;
                return 0;
            }
            finally { Object.DestroyImmediate(tex); }
        }
    }
}
