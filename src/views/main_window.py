import sys
import os
import cv2
import json
from pathlib import Path

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QListWidget, QListWidgetItem, QLabel, QSlider, QLineEdit,
    QFileDialog, QMessageBox, QInputDialog, QGridLayout
)
from PyQt5.QtCore import Qt, QTimer, QSize
from PyQt5.QtGui import QImage, QPixmap, QFont, QColor, QPainter

from models.video_player import VideoPlayer
from utils.annotation_manager import AnnotationManager


class VideoPlayerApp(QMainWindow):
    """主应用程序窗口"""

    def __init__(self):
        super().__init__()
        self.video_player = VideoPlayer()
        self.annotation_manager = AnnotationManager()
        self.video_folder = None
        self.video_files = []
        self.current_video_index = -1

        # 标注相关
        self.annotations = []  # 存储标注数据
        self.current_annotation = None  # 当前正在编辑的标注
        self.annotation_mode = False  # 是否处于标注模式

        # 标签相关
        self.labels = []  # 存储标签列表
        self.current_label_index = -1  # 当前选中的标签索引
        self.custom_output_path = None  # 自定义输出路径

        # 定时器用于播放
        self.play_timer = QTimer()
        self.play_timer.timeout.connect(self.update_frame)

        # UI初始化
        self.init_ui()

        # 窗口设置
        self.setWindowTitle("视频播放器 - 精彩瞬间标注工具")
        self.setGeometry(100, 100, 1400, 800)
        
        # 安装事件过滤器，确保捕获所有键盘事件
        self.installEventFilter(self)

    def init_ui(self):
        """初始化用户界面"""
        # 创建中央Widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # 主布局
        main_layout = QVBoxLayout()

        # ===== 顶部按钮区 =====
        button_layout = QHBoxLayout()

        self.import_btn = QPushButton("导入视频文件夹")
        self.import_btn.clicked.connect(self.import_folder)
        button_layout.addWidget(self.import_btn)

        self.play_pause_btn = QPushButton("播放")
        self.play_pause_btn.clicked.connect(self.toggle_play)
        self.play_pause_btn.setEnabled(False)
        button_layout.addWidget(self.play_pause_btn)

        self.stop_btn = QPushButton("停止")
        self.stop_btn.clicked.connect(self.stop_playback)
        self.stop_btn.setEnabled(False)
        button_layout.addWidget(self.stop_btn)

        # 标注控制按钮
        self.save_annotation_btn = QPushButton("保存标注")
        self.save_annotation_btn.clicked.connect(self.save_annotation)
        self.save_annotation_btn.setEnabled(False)
        button_layout.addWidget(self.save_annotation_btn)

        self.cancel_annotation_btn = QPushButton("取消标注")
        self.cancel_annotation_btn.clicked.connect(self.cancel_annotation)
        self.cancel_annotation_btn.setEnabled(False)
        button_layout.addWidget(self.cancel_annotation_btn)

        # 输出路径设置
        self.set_output_btn = QPushButton("设置输出路径")
        self.set_output_btn.clicked.connect(self.set_custom_output_path)
        button_layout.addWidget(self.set_output_btn)

        button_layout.addStretch()

        main_layout.addLayout(button_layout)

        # ===== 中间区域：视频列表 + 播放画面 + 标注列表 =====
        content_layout = QHBoxLayout()

        # 左侧：视频列表
        left_layout = QVBoxLayout()
        left_label = QLabel("视频列表")
        left_label.setFont(QFont("SimHei", 10, QFont.Bold))
        left_layout.addWidget(left_label)

        self.video_list = QListWidget()
        self.video_list.itemClicked.connect(self.on_video_selected)
        left_layout.addWidget(self.video_list)

        # 创建容器Widget来放置左侧布局
        left_widget = QWidget()
        left_widget.setLayout(left_layout)
        left_widget.setMinimumWidth(200)

        # 中间：播放画面
        center_layout = QVBoxLayout()
        center_label = QLabel("视频播放")
        center_label.setFont(QFont("SimHei", 10, QFont.Bold))
        center_layout.addWidget(center_label)

        self.video_display = QLabel()
        self.video_display.setStyleSheet("background-color: black;")
        self.video_display.setAlignment(Qt.AlignCenter)
        self.video_display.setMinimumSize(800, 600)
        center_layout.addWidget(self.video_display)

        # 标注控制区
        annotation_control_layout = QHBoxLayout()
        
        # 标签管理
        label_manage_layout = QHBoxLayout()
        label_manage_layout.addWidget(QLabel("标签:"))
        
        self.label_input = QLineEdit()
        self.label_input.setPlaceholderText("输入标签名称")
        label_manage_layout.addWidget(self.label_input)
        
        self.load_labels_btn = QPushButton("加载标签")
        self.load_labels_btn.clicked.connect(self.load_labels)
        label_manage_layout.addWidget(self.load_labels_btn)
        
        self.prev_label_btn = QPushButton("上一个")
        self.prev_label_btn.clicked.connect(self.prev_label)
        self.prev_label_btn.setEnabled(False)
        label_manage_layout.addWidget(self.prev_label_btn)
        
        self.next_label_btn = QPushButton("下一个")
        self.next_label_btn.clicked.connect(self.next_label)
        self.next_label_btn.setEnabled(False)
        label_manage_layout.addWidget(self.next_label_btn)
        
        annotation_control_layout.addLayout(label_manage_layout)

        # 标记帧输入框
        frame_input_layout = QHBoxLayout()
        
        frame_input_layout.addWidget(QLabel("起始帧:"))
        self.start_frame_input = QLineEdit()
        self.start_frame_input.setPlaceholderText("0")
        self.start_frame_input.setFixedWidth(80)
        frame_input_layout.addWidget(self.start_frame_input)
        
        frame_input_layout.addWidget(QLabel("关键帧:"))
        self.key_frame_input = QLineEdit()
        self.key_frame_input.setPlaceholderText("0")
        self.key_frame_input.setFixedWidth(80)
        frame_input_layout.addWidget(self.key_frame_input)
        
        frame_input_layout.addWidget(QLabel("结束帧:"))
        self.end_frame_input = QLineEdit()
        self.end_frame_input.setPlaceholderText("0")
        self.end_frame_input.setFixedWidth(80)
        frame_input_layout.addWidget(self.end_frame_input)
        
        annotation_control_layout.addLayout(frame_input_layout)

        center_layout.addLayout(annotation_control_layout)

        # 创建容器Widget来放置中间布局
        center_widget = QWidget()
        center_widget.setLayout(center_layout)

        # 右侧：标注列表
        right_layout = QVBoxLayout()
        right_label = QLabel("标注列表")
        right_label.setFont(QFont("SimHei", 10, QFont.Bold))
        right_layout.addWidget(right_label)

        self.annotation_list = QListWidget()
        self.annotation_list.itemClicked.connect(self.on_annotation_selected)
        right_layout.addWidget(self.annotation_list)

        # 标注操作按钮
        annotation_btn_layout = QHBoxLayout()
        
        self.delete_annotation_btn = QPushButton("删除标注")
        self.delete_annotation_btn.clicked.connect(self.delete_annotation)
        self.delete_annotation_btn.setEnabled(False)
        annotation_btn_layout.addWidget(self.delete_annotation_btn)

        self.export_segment_btn = QPushButton("导出片段")
        self.export_segment_btn.clicked.connect(self.export_segment)
        self.export_segment_btn.setEnabled(False)
        annotation_btn_layout.addWidget(self.export_segment_btn)

        right_layout.addLayout(annotation_btn_layout)

        # 创建容器Widget来放置右侧布局
        right_widget = QWidget()
        right_widget.setLayout(right_layout)
        right_widget.setMinimumWidth(250)

        # 添加到内容布局
        content_layout.addWidget(left_widget, 1)
        content_layout.addWidget(center_widget, 2)
        content_layout.addWidget(right_widget, 1)

        main_layout.addLayout(content_layout, 1)

        # ===== 底部控制区 =====
        control_layout = QVBoxLayout()

        # 进度条
        slider_h_layout = QHBoxLayout()

        self.progress_slider = QSlider(Qt.Horizontal)
        self.progress_slider.setMinimum(0)
        self.progress_slider.setMaximum(0)
        self.progress_slider.sliderMoved.connect(self.on_slider_moved)
        self.progress_slider.setEnabled(False)

        slider_h_layout.addWidget(QLabel("进度:"))
        slider_h_layout.addWidget(self.progress_slider)

        self.frame_label = QLabel("0 / 0")
        self.frame_label.setMinimumWidth(100)
        slider_h_layout.addWidget(self.frame_label)

        control_layout.addLayout(slider_h_layout)

        # 统计信息
        self.stats_label = QLabel("标注统计: 0 个标注")
        control_layout.addWidget(self.stats_label)

        main_layout.addLayout(control_layout)

        central_widget.setLayout(main_layout)
        
        # 为所有可能获取焦点的控件安装事件过滤器
        self._install_event_filters(central_widget)

    def import_folder(self):
        """导入视频文件夹"""
        folder = QFileDialog.getExistingDirectory(
            self,
            "选择包含视频的文件夹",
            ""
        )

        if folder:
            self.video_folder = folder
            self.load_video_list()

    def load_video_list(self):
        """加载视频文件列表"""
        if not self.video_folder:
            return

        self.video_files = VideoPlayer.get_supported_videos(self.video_folder)
        self.video_list.clear()

        if self.video_files:
            for video_file in self.video_files:
                self.video_list.addItem(video_file)
            QMessageBox.information(
                self,
                "成功",
                f"已加载 {len(self.video_files)} 个视频文件"
            )
        else:
            QMessageBox.warning(
                self,
                "警告",
                "文件夹中未找到支持的视频文件"
            )

    def on_video_selected(self, item):
        """视频选中事件"""
        video_name = item.text()
        self.current_video_index = self.video_files.index(video_name)

        # 停止播放
        self.stop_playback()

        # 加载视频
        video_path = os.path.join(self.video_folder, video_name)

        if self.video_player.load_video(video_path):
            self.play_pause_btn.setEnabled(True)
            self.stop_btn.setEnabled(True)
            self.progress_slider.setEnabled(True)

            # 加载标注数据
            self.annotations = self.annotation_manager.load_annotations(video_path)

            # 自动开始标注
            self.start_annotation()

            # 更新进度条范围
            self.progress_slider.setMaximum(
                self.video_player.total_frames - 1
            )
            self.progress_slider.setValue(0)

            # 显示第一帧
            self.display_frame()
            self.update_frame_label()
            self.update_stats()
        else:
            QMessageBox.critical(
                self,
                "错误",
                f"无法加载视频: {video_name}"
            )

    def toggle_play(self):
        """切换播放/暂停"""
        if self.video_player.cap is None:
            return

        if self.video_player.is_playing:
            # 暂停
            self.play_timer.stop()
            self.video_player.is_playing = False
            self.play_pause_btn.setText("播放")
        else:
            # 播放
            if self.video_player.current_frame >= self.video_player.total_frames - 1:
                # 如果已播放到末尾，重新开始
                self.video_player.seek_to_frame(0)

            interval = self.video_player.get_frame_interval()
            self.play_timer.start(interval)
            self.video_player.is_playing = True
            self.play_pause_btn.setText("暂停")

    def stop_playback(self):
        """停止播放"""
        self.play_timer.stop()
        self.video_player.is_playing = False

        if self.video_player.cap is not None:
            self.video_player.seek_to_frame(0)
            self.display_frame()
            self.update_frame_label()

        self.play_pause_btn.setText("播放")

    def update_frame(self):
        """定时器回调：更新一帧"""
        frame, ret = self.video_player.next_frame()

        if not ret:
            # 视频播放完毕
            self.play_timer.stop()
            self.video_player.is_playing = False
            self.play_pause_btn.setText("播放")
            return

        self.display_frame(frame)
        self.progress_slider.blockSignals(True)
        self.progress_slider.setValue(self.video_player.current_frame)
        self.progress_slider.blockSignals(False)
        self.update_frame_label()

    def display_frame(self, frame=None):
        """显示视频帧"""
        if frame is None:
            # 获取当前帧但不前进
            frame, ret = self.video_player.get_current_frame()
            if not ret:
                return

        # 转换BGR到RGB
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        # 获取显示区域大小
        display_width = self.video_display.width()
        display_height = self.video_display.height()

        # 计算缩放比例（保持宽高比）
        frame_height, frame_width = frame_rgb.shape[:2]
        scale = min(display_width / frame_width, display_height / frame_height)

        new_width = int(frame_width * scale)
        new_height = int(frame_height * scale)

        # 缩放帧
        resized_frame = cv2.resize(
            frame_rgb,
            (new_width, new_height),
            interpolation=cv2.INTER_LINEAR
        )

        # 转换为QImage
        h, w, c = resized_frame.shape
        bytes_per_line = 3 * w
        qt_image = QImage(
            resized_frame.data,
            w, h,
            bytes_per_line,
            QImage.Format_RGB888
        )

        # 显示在Label上
        pixmap = QPixmap.fromImage(qt_image)
        self.video_display.setPixmap(pixmap)

    def update_frame_label(self):
        """更新帧数标签"""
        current = self.video_player.current_frame
        total = self.video_player.total_frames
        self.frame_label.setText(f"{current} / {total}")

    def on_slider_moved(self, position):
        """进度条移动事件"""
        was_playing = self.video_player.is_playing

        if was_playing:
            self.play_timer.stop()
            self.video_player.is_playing = False

        # 跳转到指定帧
        self.video_player.seek_to_frame(position)
        self.display_frame()
        self.update_frame_label()

        if was_playing:
            # 继续播放
            interval = self.video_player.get_frame_interval()
            self.play_timer.start(interval)
            self.video_player.is_playing = True

    def resizeEvent(self, event):
        """窗口缩放事件"""
        super().resizeEvent(event)

        # 如果有视频在显示，重新显示当前帧以适应新窗口大小
        if self.video_player.cap is not None and not self.video_player.is_playing:
            self.display_frame()

    def start_annotation(self):
        """开始标注"""
        self.annotation_mode = True
        self.current_annotation = {
            'label': '',
            'start_frame': -1,
            'key_frame': -1,
            'end_frame': -1
        }
        
        # 启用标注控制按钮
        self.save_annotation_btn.setEnabled(True)
        self.cancel_annotation_btn.setEnabled(True)
        self.label_input.setEnabled(True)
        self.start_frame_input.setEnabled(True)
        self.key_frame_input.setEnabled(True)
        self.end_frame_input.setEnabled(True)
        
        # 启用标签切换按钮
        if self.labels:
            self.prev_label_btn.setEnabled(True)
            self.next_label_btn.setEnabled(True)

    def mark_start_frame(self):
        """标记起始帧"""
        if self.current_annotation is not None:
            self.current_annotation['start_frame'] = self.video_player.current_frame
            self.start_frame_input.setText(str(self.video_player.current_frame))

    def mark_key_frame(self):
        """标记关键帧"""
        if self.current_annotation is not None:
            self.current_annotation['key_frame'] = self.video_player.current_frame
            self.key_frame_input.setText(str(self.video_player.current_frame))

    def mark_end_frame(self):
        """标记结束帧"""
        if self.current_annotation is not None:
            self.current_annotation['end_frame'] = self.video_player.current_frame
            self.end_frame_input.setText(str(self.video_player.current_frame))

    def save_annotation(self):
        """保存标注"""
        if self.current_annotation is None:
            return

        # 获取标签
        label = self.label_input.text().strip()
        if not label:
            QMessageBox.warning(self, "警告", "请输入标签名称")
            return

        # 检查是否标记了所有帧
        if (self.current_annotation['start_frame'] == -1 or 
            self.current_annotation['key_frame'] == -1 or 
            self.current_annotation['end_frame'] == -1):
            QMessageBox.warning(self, "警告", "请标记起始帧、关键帧和结束帧")
            return

        # 检查帧顺序
        if (self.current_annotation['start_frame'] > self.current_annotation['key_frame'] or 
            self.current_annotation['key_frame'] > self.current_annotation['end_frame']):
            QMessageBox.warning(self, "警告", "帧顺序不正确")
            return

        # 设置标签
        self.current_annotation['label'] = label

        # 保存当前标签
        current_label = label

        # 添加到标注列表
        self.annotations.append(self.current_annotation)

        # 保存标注到文件
        if self.video_player.video_path:
            self.annotation_manager.save_annotations(self.video_player.video_path, self.annotations)

        # 更新标注列表
        self.update_annotation_list()
        self.update_stats()

        # 重新开始标注，但保持当前标签
        self.annotation_mode = True
        self.current_annotation = {
            'label': current_label,
            'start_frame': -1,
            'key_frame': -1,
            'end_frame': -1
        }
        
        # 保持标签输入框内容
        self.label_input.setText(current_label)
        
        # 清空帧输入框
        self.start_frame_input.clear()
        self.key_frame_input.clear()
        self.end_frame_input.clear()

        QMessageBox.information(self, "成功", "标注已保存")

    def cancel_annotation(self):
        """取消标注"""
        self.annotation_mode = False
        self.current_annotation = None

        # 禁用标注控制按钮
        self.save_annotation_btn.setEnabled(False)
        self.cancel_annotation_btn.setEnabled(False)
        self.label_input.setEnabled(False)
        self.start_frame_input.setEnabled(False)
        self.key_frame_input.setEnabled(False)
        self.end_frame_input.setEnabled(False)
        
        # 清空输入框
        self.label_input.clear()
        self.start_frame_input.clear()
        self.key_frame_input.clear()
        self.end_frame_input.clear()

    def update_annotation_list(self):
        """更新标注列表"""
        self.annotation_list.clear()

        for i, annotation in enumerate(self.annotations):
            item_text = f"{i+1}. {annotation['label']} (帧: {annotation['start_frame']}-{annotation['end_frame']})"
            item = QListWidgetItem(item_text)
            item.setData(Qt.UserRole, i)
            self.annotation_list.addItem(item)

        # 启用/禁用相关按钮
        if self.annotations:
            self.delete_annotation_btn.setEnabled(True)
            self.export_segment_btn.setEnabled(True)
        else:
            self.delete_annotation_btn.setEnabled(False)
            self.export_segment_btn.setEnabled(False)

    def on_annotation_selected(self, item):
        """选择标注"""
        annotation_index = item.data(Qt.UserRole)
        if annotation_index is not None:
            annotation = self.annotations[annotation_index]
            # 跳转到关键帧
            self.video_player.seek_to_frame(annotation['key_frame'])
            self.display_frame()
            self.update_frame_label()

    def delete_annotation(self):
        """删除标注"""
        selected_items = self.annotation_list.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "警告", "请选择要删除的标注")
            return

        if QMessageBox.question(self, "确认", "确定要删除选中的标注吗?",
                               QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            for item in selected_items:
                annotation_index = item.data(Qt.UserRole)
                if annotation_index is not None:
                    del self.annotations[annotation_index]

            # 保存标注
            if self.video_player.video_path:
                self.annotation_manager.save_annotations(self.video_player.video_path, self.annotations)
            # 更新标注列表
            self.update_annotation_list()
            self.update_stats()
            QMessageBox.information(self, "成功", "标注已删除")

    def update_stats(self):
        """更新统计信息"""
        total = len(self.annotations)
        # 统计各标签类型的数量
        label_counts = {}
        for annotation in self.annotations:
            label = annotation['label']
            label_counts[label] = label_counts.get(label, 0) + 1

        stats_text = f"标注统计: {total} 个标注"
        if label_counts:
            stats_text += " | " + ", ".join([f"{k}: {v}" for k, v in label_counts.items()])

        self.stats_label.setText(stats_text)

    def export_segment(self):
        """导出视频片段"""
        selected_items = self.annotation_list.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "警告", "请选择要导出的标注")
            return

        for item in selected_items:
            annotation_index = item.data(Qt.UserRole)
            if annotation_index is not None:
                annotation = self.annotations[annotation_index]
                self._export_video_segment(annotation)

    def _export_video_segment(self, annotation):
        """导出视频片段"""
        if not self.video_player.video_path:
            return

        # 导出文件夹
        if self.custom_output_path:
            export_folder = self.custom_output_path
        else:
            export_folder = os.path.join(os.path.dirname(self.video_player.video_path), "exports")
        os.makedirs(export_folder, exist_ok=True)

        # 导出文件名
        video_name = os.path.basename(self.video_player.video_path)
        video_name_no_ext = os.path.splitext(video_name)[0]
        export_filename = f"{video_name_no_ext}_{annotation['label']}_{annotation['start_frame']}-{annotation['end_frame']}.mp4"
        export_path = os.path.join(export_folder, export_filename)

        # 打开视频
        cap = cv2.VideoCapture(self.video_player.video_path)
        if not cap.isOpened():
            QMessageBox.critical(self, "错误", "无法打开视频文件")
            return

        # 获取视频信息
        fps = cap.get(cv2.CAP_PROP_FPS)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

        # 创建编码器
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(export_path, fourcc, fps, (width, height))

        # 跳转到起始帧
        cap.set(cv2.CAP_PROP_POS_FRAMES, annotation['start_frame'])

        # 读取并写入帧
        current_frame = annotation['start_frame']
        while current_frame <= annotation['end_frame']:
            ret, frame = cap.read()
            if not ret:
                break
            out.write(frame)
            current_frame += 1

        # 释放资源
        cap.release()
        out.release()

        QMessageBox.information(self, "成功", f"视频片段已导出到: {export_path}")

    def load_labels(self):
        """加载标签文件"""
        # 选择label.txt文件
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择标签文件",
            self.video_folder or "",
            "文本文件 (*.txt)"
        )

        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    self.labels = [line.strip() for line in f if line.strip()]
                
                if self.labels:
                    self.current_label_index = 0
                    self.label_input.setText(self.labels[0])
                    # 启用标签切换按钮
                    self.prev_label_btn.setEnabled(True)
                    self.next_label_btn.setEnabled(True)
                    QMessageBox.information(self, "成功", f"已加载 {len(self.labels)} 个标签")
                else:
                    QMessageBox.warning(self, "警告", "标签文件为空")
            except Exception as e:
                print(f"加载标签失败: {e}")
                QMessageBox.warning(self, "警告", "加载标签失败")

    def prev_label(self):
        """切换到上一个标签"""
        if self.labels and self.current_label_index > 0:
            self.current_label_index -= 1
            self.label_input.setText(self.labels[self.current_label_index])

    def next_label(self):
        """切换到下一个标签"""
        if self.labels and self.current_label_index < len(self.labels) - 1:
            self.current_label_index += 1
            self.label_input.setText(self.labels[self.current_label_index])

    def set_custom_output_path(self):
        """设置自定义输出路径"""
        folder = QFileDialog.getExistingDirectory(
            self,
            "选择输出文件夹",
            self.video_folder or ""
        )

        if folder:
            self.custom_output_path = folder
            QMessageBox.information(self, "成功", f"已设置输出路径: {folder}")

    def keyPressEvent(self, event):
        """键盘事件处理"""
        key = event.key()

        # 播放控制
        if key == Qt.Key_Space:
            self.toggle_play()
        elif key == Qt.Key_Escape:
            self.stop_playback()

        # 帧导航
        elif key == Qt.Key_Right:
            # 下一帧
            self.video_player.seek_to_frame(self.video_player.current_frame + 1)
            self.display_frame()
            self.progress_slider.blockSignals(True)
            self.progress_slider.setValue(self.video_player.current_frame)
            self.progress_slider.blockSignals(False)
            self.update_frame_label()
        elif key == Qt.Key_Left:
            # 上一帧
            self.video_player.seek_to_frame(self.video_player.current_frame - 1)
            self.display_frame()
            self.progress_slider.blockSignals(True)
            self.progress_slider.setValue(self.video_player.current_frame)
            self.progress_slider.blockSignals(False)
            self.update_frame_label()

        # 标签切换
        elif key == Qt.Key_Up:
            # 上一个标签
            self.prev_label()
        elif key == Qt.Key_Down:
            # 下一个标签
            self.next_label()

        # 标注控制
        elif key == Qt.Key_S:
            # 开始标注
            self.start_annotation()
        elif key == Qt.Key_1:
            # 标记起始帧
            self.mark_start_frame()
        elif key == Qt.Key_2:
            # 标记关键帧
            self.mark_key_frame()
        elif key == Qt.Key_3:
            # 标记结束帧
            self.mark_end_frame()
        elif key == Qt.Key_Enter or key == Qt.Key_Return:
            # 保存标注
            self.save_annotation()
        elif key == Qt.Key_Delete:
            # 删除标注
            self.delete_annotation()

        # 视频片段导出
        elif key == Qt.Key_E:
            # 导出片段
            self.export_segment()
        elif key == Qt.Key_O:
            # 设置输出路径
            self.set_custom_output_path()

    def eventFilter(self, obj, event):
        """事件过滤器，用于捕获所有键盘事件"""
        if event.type() == event.KeyPress:
            # 将键盘事件传递给主窗口的keyPressEvent方法
            self.keyPressEvent(event)
            # 返回True表示事件已处理
            return True
        return super().eventFilter(obj, event)

    def _install_event_filters(self, widget):
        """递归为所有子控件安装事件过滤器"""
        widget.installEventFilter(self)
        for child in widget.children():
            if hasattr(child, 'children'):
                self._install_event_filters(child)

    def closeEvent(self, event):
        """窗口关闭事件"""
        self.play_timer.stop()
        self.video_player.release()
        event.accept()