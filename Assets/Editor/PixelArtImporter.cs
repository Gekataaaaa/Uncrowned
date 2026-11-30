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
            bool backdropLayer = file is "0_sky" or "1_far" or "1_back" or "2_mid";
            ti.isReadable = assetPath.Contains("/Mobs/") || backdropLayer;

            var settings = new TextureImporterSettings();
            ti.ReadTextureSettings(settings);
            settings.spriteMeshType = SpriteMeshType.FullRect;
            if (assetPath.Contains("/Hero/knight_"))
            {
                // Little Fantasy knight: 112x64 frames, body centred on x=54, feet 8 px above the bottom.
                settings.spriteAlignment = (int)SpriteAlignment.Custom;
                settings.spritePivot = new Vector2(54f / 112f, 8f / 64f);
            }
            else if (assetPath.Contains("/UI/"))
            {
                settings.spriteAlignment = (int)SpriteAlignment.Center;
            }
            else
            {
                settings.spriteAlignment = (int)SpriteAlignment.BottomCenter; // feet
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
    }
}
