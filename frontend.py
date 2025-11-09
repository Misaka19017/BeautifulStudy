# frontend.py

import sys
from PyQt6.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QTextEdit, QMessageBox, QProgressBar, QTextEdit as QExtraTextEdit
from PyQt6.QtGui import QPixmap, QImage
from PyQt6.QtCore import Qt, QThread, pyqtSignal
import requests  # 用于下载图像显示
import os

from backend import TeachingResourceSystem, LessonPlan, Image, PPT  # 从backend导入必要类

class GenerationThread(QThread):
    result_signal = pyqtSignal(object, str)  # result, type
    error_signal = pyqtSignal(str)

    def __init__(self, system, request_type, input_text, extra_text=""):
        super().__init__()
        self.system = system
        self.request_type = request_type
        self.input_text = input_text
        self.extra_text = extra_text  # 新增：补充文本

    def run(self):
        try:
            if self.request_type == "lesson_plan":
                result = self.system.create_lesson_plan(self.input_text)
            elif self.request_type == "image":
                result = self.system.generate_image(self.input_text)
            elif self.request_type == "ppt":
                result = self.system.generate_ppt(self.input_text, self.extra_text)
            else:
                raise ValueError("无效的请求类型")  # 汉化
            self.result_signal.emit(result, self.request_type)
        except Exception as e:
            self.error_signal.emit(str(e))

class MainWindow(QMainWindow):
    def __init__(self, system):
        super().__init__()
        self.system = system
        self.setWindowTitle("数字化教学资源制作系统")  # 汉化
        self.setGeometry(100, 100, 800, 600)
        
        # 中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 布局
        main_layout = QVBoxLayout()
        central_widget.setLayout(main_layout)
        
        # 输入区
        input_layout = QHBoxLayout()
        self.input_label = QLabel("输入主题/描述：")  # 汉化
        self.input_text = QLineEdit()
        input_layout.addWidget(self.input_label)
        input_layout.addWidget(self.input_text)
        main_layout.addLayout(input_layout)
        
        # 新增：补充文本区（仅用于PPT）
        extra_layout = QHBoxLayout()
        self.extra_label = QLabel("补充文本（可选，用于PPT）：")  # 新增汉化
        self.extra_text = QExtraTextEdit()  # 使用QTextEdit支持多行
        self.extra_text.setFixedHeight(50)  # 限制高度
        extra_layout.addWidget(self.extra_label)
        extra_layout.addWidget(self.extra_text)
        main_layout.addLayout(extra_layout)
        
        # 按钮区
        button_layout = QHBoxLayout()
        self.lesson_btn = QPushButton("创建备课稿")  # 汉化
        self.image_btn = QPushButton("生成图片")  # 汉化
        self.ppt_btn = QPushButton("生成PPT")  # 汉化
        self.lesson_btn.clicked.connect(self.on_lesson_clicked)
        self.image_btn.clicked.connect(self.on_image_clicked)
        self.ppt_btn.clicked.connect(self.on_ppt_clicked)
        button_layout.addWidget(self.lesson_btn)
        button_layout.addWidget(self.image_btn)
        button_layout.addWidget(self.ppt_btn)
        main_layout.addLayout(button_layout)
        
        # 结果显示区
        self.result_text = QTextEdit()
        self.result_text.setReadOnly(True)
        main_layout.addWidget(self.result_text)
        
        # 图像显示区
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(self.image_label)
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)  # 不确定模式
        self.progress_bar.hide()
        main_layout.addWidget(self.progress_bar)
        
        # 样式：稍优美一点（保持原样）

    def start_generation(self, request_type):
        input_text = self.input_text.text().strip()
        if not input_text:
            QMessageBox.warning(self, "输入错误", "请输入主题或描述。")  # 汉化
            return
        extra_text = self.extra_text.toPlainText().strip() if request_type == "ppt" else ""  # 只在PPT时使用
        self.result_text.clear()
        self.image_label.clear()
        self.progress_bar.show()
        self.thread = GenerationThread(self.system, request_type, input_text, extra_text)
        self.thread.result_signal.connect(self.handle_result)
        self.thread.error_signal.connect(self.handle_error)
        self.thread.start()

    def on_lesson_clicked(self):
        self.start_generation("lesson_plan")

    def on_image_clicked(self):
        self.start_generation("image")

    def on_ppt_clicked(self):
        self.start_generation("ppt")

    def handle_result(self, result, request_type):
        self.progress_bar.hide()
        if request_type == "lesson_plan":
            self.result_text.setText(f"标题：{result.title}\n\n内容：\n{result.content}")  # 汉化
            QMessageBox.information(self, "成功", "备课稿生成成功！")  # 汉化
        elif request_type == "image":
            self.result_text.setText(f"描述：{result.description}\nURL：{result.url}")  # 汉化
            # 下载并显示图像
            response = requests.get(result.url)
            if response.status_code == 200:
                image = QImage.fromData(response.content)
                pixmap = QPixmap.fromImage(image)
                self.image_label.setPixmap(pixmap.scaled(400, 400, Qt.AspectRatioMode.KeepAspectRatio))
            QMessageBox.information(self, "成功", "图片生成成功！")  # 汉化
        elif request_type == "ppt":
            self.result_text.setText(f"PPT 已生成并保存至：{result.file_path}")  # 汉化
            # 自动打开默认PPT应用
            os.startfile(result.file_path)  # Windows下有效；其他平台可调整为subprocess.call(['open', file_path]) 等
            QMessageBox.information(self, "成功", "PPT生成成功！")  # 汉化

    def handle_error(self, error_msg):
        self.progress_bar.hide()
        QMessageBox.critical(self, "错误", error_msg)  # 汉化标题