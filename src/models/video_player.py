import cv2
import os
from pathlib import Path


class VideoPlayer:
    """视频播放器核心类"""

    SUPPORTED_FORMATS = {'.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv', '.webm'}

    def __init__(self):
        self.video_path = None
        self.cap = None
        self.current_frame = 0
        self.total_frames = 0
        self.fps = 30
        self.width = 0
        self.height = 0
        self.is_playing = False

    def load_video(self, video_path):
        """
        加载视频文件

        Args:
            video_path: 视频文件完整路径

        Returns:
            bool: 加载成功返回True，失败返回False
        """
        if not os.path.isfile(video_path):
            return False

        # 关闭之前的视频
        if self.cap is not None:
            self.cap.release()

        self.cap = cv2.VideoCapture(video_path)

        if not self.cap.isOpened():
            return False

        self.video_path = video_path
        self.total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.fps = self.cap.get(cv2.CAP_PROP_FPS)
        self.width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        self.current_frame = 0
        self.is_playing = False

        return True

    def get_frame(self):
        """
        获取当前帧并前进到下一帧

        Returns:
            tuple: (frame, success) - 返回帧数据和是否成功
                  frame: numpy数组 (BGR格式)
                  success: bool值
        """
        if self.cap is None or not self.cap.isOpened():
            return None, False

        ret, frame = self.cap.read()

        if ret:
            self.current_frame = int(self.cap.get(cv2.CAP_PROP_POS_FRAMES))

        return frame, ret

    def get_current_frame(self):
        """
        获取当前帧但不前进到下一帧

        Returns:
            tuple: (frame, success) - 返回帧数据和是否成功
                  frame: numpy数组 (BGR格式)
                  success: bool值
        """
        if self.cap is None or not self.cap.isOpened():
            return None, False

        # 保存当前位置
        current_pos = self.cap.get(cv2.CAP_PROP_POS_FRAMES)
        
        # 读取帧
        ret, frame = self.cap.read()
        
        # 恢复到原来的位置
        if ret:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, current_pos)
            # 不更新current_frame，保持seek_to_frame设置的值

        return frame, ret

    def seek_to_frame(self, frame_num):
        """
        跳转到指定帧

        Args:
            frame_num: 目标帧数

        Returns:
            bool: 操作是否成功
        """
        if self.cap is None or not self.cap.isOpened():
            return False

        frame_num = max(0, min(frame_num, self.total_frames - 1))
        # 直接设置到目标帧
        self.cap.set(cv2.CAP_PROP_POS_FRAMES, frame_num)
        # 更新current_frame
        self.current_frame = frame_num

        return True

    def next_frame(self):
        """获取下一帧"""
        return self.get_frame()

    def get_frame_interval(self):
        """
        获取帧间隔（毫秒）
        用于设置定时器

        Returns:
            int: 帧间隔（毫秒）
        """
        if self.fps > 0:
            return int(1000 / self.fps)
        return 33  # 默认30fps

    def release(self):
        """释放视频资源"""
        if self.cap is not None:
            self.cap.release()
            self.cap = None

    @staticmethod
    def get_supported_videos(folder_path):
        """
        获取文件夹中所有支持的视频文件

        Args:
            folder_path: 文件夹路径

        Returns:
            list: 文件路径列表（仅文件名）
        """
        try:
            video_files = []
            for file_path in os.listdir(folder_path):
                full_path = os.path.join(folder_path, file_path)
                if os.path.isfile(full_path):
                    _, ext = os.path.splitext(file_path)
                    if ext.lower() in VideoPlayer.SUPPORTED_FORMATS:
                        video_files.append(file_path)

            return sorted(video_files)
        except Exception as e:
            print(f"Error reading folder: {e}")
            return []
