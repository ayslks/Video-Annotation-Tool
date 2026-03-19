import json
import os


class AnnotationManager:
    """标注管理器，负责标注数据的加载和保存"""

    def load_annotations(self, video_path):
        """
        加载标注数据

        Args:
            video_path: 视频文件路径

        Returns:
            list: 标注数据列表
        """
        # 标注文件路径
        annotation_file = os.path.splitext(video_path)[0] + '.json'

        if os.path.exists(annotation_file):
            try:
                with open(annotation_file, 'r', encoding='utf-8') as f:
                    annotations = json.load(f)
                return annotations
            except Exception as e:
                print(f"加载标注失败: {e}")
                return []
        else:
            return []

    def save_annotations(self, video_path, annotations):
        """
        保存标注数据

        Args:
            video_path: 视频文件路径
            annotations: 标注数据列表

        Returns:
            bool: 保存是否成功
        """
        if not video_path:
            return False

        # 标注文件路径
        annotation_file = os.path.splitext(video_path)[0] + '.json'

        try:
            with open(annotation_file, 'w', encoding='utf-8') as f:
                json.dump(annotations, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"保存标注失败: {e}")
            return False