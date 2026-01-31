import sys
import time
from PyQt5.QtWidgets import QApplication, QSplashScreen, QSystemTrayIcon, QMenu, QAction
from PyQt5.QtGui import QPixmap, QIcon
from PyQt5.QtCore import Qt, QThread
import keylog
import os

# ---------------- Worker Thread ----------------
class ScriptThread(QThread):
    def run(self):
        self.q = keylog.listn()
        while not keylog.stop_program:
            try:
                event = self.q.get(timeout=0.5)
                print("EVENT:", event)
                keylog.send_win_alerts(event)
            except:
                pass

# ---------------- System Tray ----------------
class TrayApp:
    def __init__(self):
        self.tray_icon = QSystemTrayIcon()
        
        # Set an icon (can use your logo)
        if getattr(sys, 'frozen', False):
            base_path = sys._MEIPASS
        else:
            base_path = os.path.dirname(os.path.abspath(__file__))
        icon_path = os.path.join(base_path, "logo.jpg")
        self.tray_icon.setIcon(QIcon(icon_path))

        # Add menu
        menu = QMenu()
        exit_action = QAction("Exit")
        exit_action.triggered.connect(self.exit)
        menu.addAction(exit_action)
        self.tray_icon.setContextMenu(menu)
        
        self.tray_icon.show()

    def exit(self):
        keylog.stop_program = True
        QApplication.quit()

# ---------------- Splash ----------------
def show_splash():
    app = QApplication(sys.argv)

    if getattr(sys, 'frozen', False):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))

    pixmap = QPixmap(os.path.join(base_path, "logo.jpg"))
    splash = QSplashScreen(pixmap, Qt.WindowStaysOnTopHint)
    splash.show()
    app.processEvents()

    # Show splash for 3 seconds
    time.sleep(3)
    
    # Start background script
    script_thread = ScriptThread()
    script_thread.start()
    
    # Initialize system tray
    tray = TrayApp()

    # Close splash screen
    splash.close()

    # Run the app loop (invisible window, only tray)
    sys.exit(app.exec_())

if __name__ == "__main__":
    show_splash()
