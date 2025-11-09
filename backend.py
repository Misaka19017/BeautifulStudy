# backend.py

import os
from abc import ABC, abstractmethod
from typing import List, Any
from dashscope import Generation, ImageSynthesis  # 假设使用DashScope SDK调用Qwen模型
from pptx import Presentation  # 使用python-pptx生成PPT，需要pip install python-pptx
from pptx.util import Inches
import requests  # 用于下载图像

# 数据类：LessonPlan
class LessonPlan:
    def __init__(self, title: str, content: str):
        self.title = title
        self.content = content

# 数据类：Image
class Image:
    def __init__(self, url: str, description: str):
        self.url = url
        self.description = description

# 数据类：PPT
class PPT:
    def __init__(self, lesson_plan: LessonPlan, images: List[Image], extra_text: str = ""):
        self.lesson_plan = lesson_plan
        self.images = images
        self.extra_text = extra_text  # 新增：补充文本
        self.slides = []  # 可以扩展为实际幻灯片列表，但这里简化为保存路径
        self.file_path = None

    def save(self, file_path: str):
        prs = Presentation()
        # 添加标题页
        title_slide_layout = prs.slide_layouts[0]
        slide = prs.slides.add_slide(title_slide_layout)
        title = slide.shapes.title
        title.text = self.lesson_plan.title

        # 自动切割内容并分页
        content_parts = self._split_content(self.lesson_plan.content)
        image_index = 0
        for i, part in enumerate(content_parts):
            # 添加内容页
            bullet_slide_layout = prs.slide_layouts[1]
            slide = prs.slides.add_slide(bullet_slide_layout)
            shapes = slide.shapes
            title_shape = shapes.title
            title_shape.text = f"内容 {i+1}"  # 汉化并编号
            body_shape = shapes.placeholders[1]
            tf = body_shape.text_frame
            tf.text = part

            # 每1-2页插入一张图片（如果有剩余图片）
            if (i % 2 == 0 or i % 2 == 1) and image_index < len(self.images):  # 每页或每两页一张，灵活调整
                img = self.images[image_index]
                img_path = self._download_image(img.url)
                left = Inches(7)  # 放置在右侧
                top = Inches(1)
                pic = slide.shapes.add_picture(img_path, left, top, width=Inches(3))
                os.remove(img_path)  # 清理临时文件
                image_index += 1

        # 如果有补充文本，添加额外页
        if self.extra_text:
            slide = prs.slides.add_slide(prs.slide_layouts[1])
            shapes = slide.shapes
            title_shape = shapes.title
            title_shape.text = "补充内容"
            body_shape = shapes.placeholders[1]
            tf = body_shape.text_frame
            tf.text = self.extra_text

        # 如果还有剩余图片，添加专用图像页
        while image_index < len(self.images):
            img = self.images[image_index]
            img_path = self._download_image(img.url)
            slide = prs.slides.add_slide(prs.slide_layouts[5])  # 空白布局
            left = top = Inches(1)
            pic = slide.shapes.add_picture(img_path, left, top, width=Inches(6))
            os.remove(img_path)
            image_index += 1

        prs.save(file_path)
        self.file_path = file_path

    def _split_content(self, content: str) -> List[str]:
        # 简单分割：按段落分，每部分限200字
        paragraphs = content.split('\n\n')
        parts = []
        current_part = ""
        for para in paragraphs:
            if len(current_part) + len(para) > 200:
                if current_part:
                    parts.append(current_part.strip())
                current_part = para
            else:
                current_part += "\n\n" + para if current_part else para
        if current_part:
            parts.append(current_part.strip())
        return parts

    def _download_image(self, url: str) -> str:
        response = requests.get(url)
        if response.status_code == 200:
            img_path = "temp_image.png"
            with open(img_path, 'wb') as f:
                f.write(response.content)
            return img_path
        else:
            raise Exception("图像下载失败")  # 汉化异常

# 接口：Generator
class Generator(ABC):
    @abstractmethod
    def generate(self, input: str) -> Any:
        pass

# MultimodalAPI：封装Qwen API调用
class MultimodalAPI:
    def __init__(self, api_key: str):
        os.environ['DASHSCOPE_API_KEY'] = api_key  # 设置API Key

    def generate_text(self, prompt: str) -> str:
        response = Generation.call(
            model='qwen-max',  # 假设使用Qwen-Max模型
            prompt=prompt,
            max_tokens=1000
        )
        if response.status_code == 200:
            return response.output.text
        else:
            raise Exception(f"文本生成失败: {response.message}")  # 汉化

    def generate_image(self, prompt: str) -> Image:
        response = ImageSynthesis.call(
            model='wanx-v1',  # 阿里云图像生成模型
            prompt=prompt,
            n=1  # 生成一张图像
        )
        if response.status_code == 200:
            url = response.output.results[0].url
            return Image(url=url, description=prompt)
        else:
            raise Exception(f"图像生成失败: {response.message}")  # 汉化

# LessonPlanGenerator：实现Generator
class LessonPlanGenerator(Generator):
    def __init__(self, api: MultimodalAPI):
        self.api = api

    def generate(self, input: str) -> LessonPlan:
        prompt = f"为主题生成备课稿：{input}。包括标题和详细内容。"  # 汉化提示
        content = self.api.generate_text(prompt)
        title = input.capitalize() + " 备课稿"  # 汉化
        return LessonPlan(title=title, content=content)

# ImageGenerator：实现Generator
class ImageGenerator(Generator):
    def __init__(self, api: MultimodalAPI):
        self.api = api

    def generate(self, description: str) -> Image:
        return self.api.generate_image(description)

# PPTGenerator：实现Generator
class PPTGenerator(Generator):
    def __init__(self, lesson_plan_gen: LessonPlanGenerator, image_gen: ImageGenerator):
        self.lesson_plan_gen = lesson_plan_gen
        self.image_gen = image_gen

    def generate(self, input: str, extra_text: str = "") -> PPT:
        # 先生成LessonPlan
        lesson_plan = self.lesson_plan_gen.generate(input)
        
        # 基于内容生成多张图片（e.g., 按段落数生成，假设最多3-5张）
        content_parts = lesson_plan.content.split('\n\n')  # 粗略分段
        images = []
        for i, part in enumerate(content_parts[:5]):  # 限5张避免过多
            image_desc = f"{lesson_plan.title} 的插图 {i+1}：基于 '{part[:50]}...'"  # 汉化并基于部分内容
            image = self.image_gen.generate(image_desc)
            images.append(image)
        
        # 创建PPT，传入补充文本
        ppt = PPT(lesson_plan=lesson_plan, images=images, extra_text=extra_text)
        return ppt

# TeachingResourceSystem：系统入口
class TeachingResourceSystem:
    def __init__(self, api_key: str):
        self.api = MultimodalAPI(api_key)
        self.lesson_plan_gen = LessonPlanGenerator(self.api)
        self.image_gen = ImageGenerator(self.api)
        self.ppt_gen = PPTGenerator(self.lesson_plan_gen, self.image_gen)

    def create_lesson_plan(self, input: str) -> LessonPlan:
        return self.lesson_plan_gen.generate(input)

    def generate_image(self, description: str) -> Image:
        return self.image_gen.generate(description)

    def generate_ppt(self, input: str, extra_text: str = "") -> PPT:
        ppt = self.ppt_gen.generate(input, extra_text)
        file_path = f"{input.replace(' ', '_')}.pptx"
        ppt.save(file_path)  # 保存到文件
        return ppt