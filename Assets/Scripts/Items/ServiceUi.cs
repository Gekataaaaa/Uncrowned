using Uncrowned.UI;
using UnityEngine;

namespace Uncrowned.Items
{
    /// <summary>
    /// Opens and closes the window of a town service (talk to the NPC with E). Every service has the same
    /// three-column layout (TownWindow): its own panel on the left, the worn gear in the middle, the inventory on
    /// the right. This host picks the window, keeps "is a service open" for the menus, and closes on E.
    /// </summary>
    public class ServiceUi : MonoBehaviour
    {
        static ServiceUi open;
        public static bool IsOpen => open != null;

        public static void Open(Service s)
        {
            Close();
            InventoryUi.Close();
            SkillTreeUi.Close();
            SkillsUi.Close();
            open = new GameObject("Service UI").AddComponent<ServiceUi>();
            switch (s)
            {
                case Service.Forge: open.gameObject.AddComponent<ForgeUi>(); break;
                case Service.Enchanter: open.gameObject.AddComponent<EnchanterUi>(); break;
                case Service.Salvage: open.gameObject.AddComponent<SalvageUi>(); break;
                case Service.Shop: open.gameObject.AddComponent<MerchantUi>(); break;
                case Service.Artisan: open.gameObject.AddComponent<ArtisanUi>(); break;
                case Service.Craft: open.gameObject.AddComponent<ArmorerUi>(); break;
                default: open.gameObject.AddComponent<StashUi>(); break;
            }
        }

        public static void Close()
        {
            if (open != null) Destroy(open.gameObject);
            open = null;
        }

        public static string Title(Service s) => s switch
        {
            Service.Forge => "THE FORGE",
            Service.Enchanter => "THE ENCHANTER",
            Service.Salvage => "ALTAR OF SALVAGE",
            Service.Shop => "THE MERCHANT",
            Service.Artisan => "THE ARTISAN",
            Service.Craft => "THE ARMORER",
            _ => "THE STASH",
        };

        int openedFrame = -1;

        /// <summary>E (the key that opened it) closes the window, as Esc and the cross do.</summary>
        void Update()
        {
            if (openedFrame < 0) openedFrame = Time.frameCount;
            var kb = UnityEngine.InputSystem.Keyboard.current;
            if (kb == null || Time.frameCount == openedFrame || !kb.eKey.wasPressedThisFrame) return;
            GameMenus.ConsumedFrame = Time.frameCount;
            Close();
        }

        void OnDestroy()
        {
            if (open == this) open = null;
        }
    }
}
