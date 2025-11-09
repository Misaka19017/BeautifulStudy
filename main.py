# main.py

import sys
from PyQt6.QtWidgets import QApplication
from frontend import MainWindow
from backend import TeachingResourceSystem

if __name__ == "__main__":
    api_key = "your_dashscope_api_key_here"  # 替换为实际API Key
    system = TeachingResourceSystem(api_key)
    
    app = QApplication(sys.argv)
    window = MainWindow(system)
    window.show()
    sys.exit(app.exec())