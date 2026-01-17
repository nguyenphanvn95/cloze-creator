"""
Cloze Creator Addon for Anki
Tạo thẻ cloze từ thẻ hiện có trong browser
"""

from aqt import mw
from aqt.gui_hooks import browser_menus_did_init

print("=== Cloze Creator: Starting to load ===")

try:
    from .main import ClozeCreatorAddon
    
    # Tạo instance của addon
    addon = None
    
    def init_addon():
        global addon
        if not addon:
            addon = ClozeCreatorAddon()
            print("=== Cloze Creator: Addon instance created ===")
        return addon
    
    def setup_browser_menu(browser):
        """Setup menu cho browser"""
        print(f"=== Cloze Creator: Setting up browser menu for {browser} ===")
        try:
            addon_instance = init_addon()
            if addon_instance:
                addon_instance.setup_browser_menu(browser)
                print("=== Cloze Creator: Browser menu setup completed ===")
        except Exception as e:
            print(f"Cloze Creator - Error setting up browser menu: {e}")
            import traceback
            traceback.print_exc()
    
    # Đăng ký hook
    browser_menus_did_init.append(setup_browser_menu)
    
    # Khởi tạo addon khi load
    if mw:
        init_addon()
        print("=== Cloze Creator: Addon loaded successfully ===")
        
except Exception as e:
    print(f"=== Cloze Creator: ERROR loading addon: {e} ===")
    import traceback
    traceback.print_exc()