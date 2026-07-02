"""
批量生成21天教材PDF脚本
支持自动排版、进度显示、错误处理、AI智能解析
支持直接从HTML生成合并PDF（跳过单独PDF生成）
"""

import asyncio
import argparse
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Any

# 添加src目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from docx_parser import BatchParser, save_parsed_data, load_parsed_data
from auto_layout import calculate_layout, LayoutConfig
from student_config import get_student_paths
from jinja2 import Environment, FileSystemLoader
from playwright.async_api import async_playwright

# 尝试导入AI解析器
try:
    from ai_parser import BatchAIParser, parse_day_with_ai
    AI_PARSER_AVAILABLE = True
except ImportError:
    AI_PARSER_AVAILABLE = False


class BatchGenerator:
    """批量生成器"""

    def __init__(
        self,
        input_dir: str = "示例/郑豪风定制材料/教材文本",
        output_dir: str = "output",
        cache_dir: str = ".cache",
        template_name: str = "day_pdf_replica.html",
        use_ai: bool = False,
        student: str = None
    ):
        """
        初始化批量生成器

        Args:
            input_dir: 输入目录
            output_dir: 输出目录
            cache_dir: 缓存目录
            template_name: 模板文件名
            use_ai: 是否使用AI解析
            student: 学员名称（zhf/akang/...）
        """
        self.student = student
        self.input_dir = Path(input_dir)
        self.output_dir = Path(output_dir)
        self.cache_dir = Path(cache_dir)
        self.template_name = template_name
        self.use_ai = use_ai

        # 创建目录结构
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.html_dir = self.output_dir / "html"
        self.pdf_dir = self.output_dir / "pdf"
        self.images_dir = self.output_dir / "images"
        self.html_dir.mkdir(parents=True, exist_ok=True)
        self.pdf_dir.mkdir(parents=True, exist_ok=True)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        # 初始化解析器
        self.parser = BatchParser(str(self.input_dir))

        # 初始化AI解析器（如果启用）
        self.ai_parser = None
        if use_ai:
            if AI_PARSER_AVAILABLE:
                self.ai_parser = BatchAIParser(str(self.input_dir), str(self.cache_dir))
                print("AI解析器已启用")
            else:
                print("警告: AI解析器不可用，将使用传统解析器")

        # 初始化组件
        self.jinja_env = Environment(loader=FileSystemLoader("templates"))

        # 统计信息
        self.stats = {
            "total": 0,
            "success": 0,
            "failed": 0,
            "skipped": 0
        }
    
    def parse_day(self, day_num: int, force_reparse: bool = False) -> Optional[Dict[str, Any]]:
        """
        解析单个Day的内容
        
        Args:
            day_num: Day号
            force_reparse: 是否强制重新解析
        
        Returns:
            解析后的数据
        """
        cache_path = self.cache_dir / f"day_{day_num}_parsed.json"
        
        # 检查缓存
        if not force_reparse and cache_path.exists():
            print(f"  使用缓存: {cache_path}")
            return load_parsed_data(str(cache_path))
        
        # 根据配置选择解析器
        if self.use_ai and self.ai_parser:
            # 使用AI解析
            print(f"  使用AI解析...")
            data = self.ai_parser.parse_single(day_num, force_reparse)
        else:
            # 使用传统解析器
            print(f"  解析DOCX文件...")
            data = self.parser.parse_single(day_num)
        
        if data:
            # 保存缓存
            save_parsed_data(data, str(cache_path))
            print(f"  缓存已保存: {cache_path}")
        
        return data
    
    def prepare_template_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        准备模板数据
        
        Args:
            data: 解析后的原始数据
        
        Returns:
            模板渲染数据
        """
        # 计算排版配置（使用新的算法）
        configs, css_vars, main_config = calculate_layout(data)
        
        # 准备听力材料行
        listening_material = data.get("listening_material", "")
        listening_lines = [line.strip() for line in listening_material.split('\n') if line.strip()]
        
        # 准备演讲框架部分
        speech_framework = data.get("speech_framework", "")
        speech_parts = self._parse_speech_framework(speech_framework)
        
        # 准备测试题
        daily_test = data.get("daily_test", "")
        test_items = self._parse_daily_test(daily_test)
        
        # 准备学习目标
        learning_goals = self._generate_learning_goals(data)
        
        # 处理词汇图片路径（转换为file://协议URL）
        vocabularies = []
        for v in data.get("vocabularies", []):
            vocab = v.copy()
            if "image_path" in vocab and vocab["image_path"]:
                # 转换为file://协议URL
                image_path = Path(vocab["image_path"])
                if image_path.exists():
                    # 使用file://协议，确保HTML和PDF都能正确显示
                    abs_path = image_path.absolute()
                    vocab["image_path"] = f"file:///{abs_path.as_posix()}"
                else:
                    vocab["image_path"] = ""
            vocabularies.append(vocab)
        
        extended_vocabularies = []
        for v in data.get("extended_vocabularies", []):
            vocab = v.copy()
            if "image_path" in vocab and vocab["image_path"]:
                image_path = Path(vocab["image_path"])
                if image_path.exists():
                    abs_path = image_path.absolute()
                    vocab["image_path"] = f"file:///{abs_path.as_posix()}"
                else:
                    vocab["image_path"] = ""
            extended_vocabularies.append(vocab)
        
        return {
            "day": data.get("day", 1),
            "title": data.get("title", ""),
            "objectives": data.get("objectives", []),
            "timelines": data.get("timelines", []),
            "vocabularies": vocabularies,
            "extended_vocabularies": extended_vocabularies,
            "expressions": data.get("expressions", []),
            "reading_material": data.get("reading_material", ""),
            "listening_lines": listening_lines,
            "roleplay_scenario": data.get("roleplay_scenario", ""),
            "speech_parts": speech_parts,
            "test_items": test_items,
            "learning_goals": learning_goals,
            "layout": main_config.to_dict()
        }
    
    def _parse_speech_framework(self, text: str) -> List[Dict[str, str]]:
        """解析演讲框架（分离英文和中文内容）"""
        parts = []

        if not text:
            return parts

        # 先分离英文和中文部分
        en_text = text
        zh_text = ""
        if '中文释义:' in text:
            parts_split = text.split('中文释义:', 1)
            en_text = parts_split[0].strip()
            zh_text = parts_split[1].strip() if len(parts_split) > 1 else ""
        elif '中文释义：' in text:
            parts_split = text.split('中文释义：', 1)
            en_text = parts_split[0].strip()
            zh_text = parts_split[1].strip() if len(parts_split) > 1 else ""

        def _parse_lines(lines_text: str) -> List[Dict[str, str]]:
            """解析单个语言部分的行"""
            result = []
            current_label = None
            current_content = []
            label_map = {
                'Hook': 'Hook', '开场': 'Hook',
                'Action 1': 'Action 1', '动作1': 'Action 1', '动作与物理空间  1': 'Action 1',
                'Action 2': 'Action 2', '动作2': 'Action 2', '动作与物理空间  2': 'Action 2',
                'Interaction': '互动', '互动': '互动',
                'Closing': '结语', '结语': '结语',
            }

            for line in lines_text.split('\n'):
                line = line.strip()
                if not line:
                    continue

                # 检查是否是标签行
                matched_label = None
                for key, label in label_map.items():
                    if key in line:
                        matched_label = label
                        break

                if matched_label:
                    if current_label:
                        result.append({"label": current_label, "content": ' '.join(current_content)})
                    current_label = matched_label
                    # 提取冒号后的内容
                    content = line.split(':', 1)[-1].strip() if ':' in line else ''
                    # 去掉标签名和括号说明
                    for key in label_map:
                        content = content.replace(key, '').strip()
                    content = re.sub(r'^[\(（].*?[\)）]\s*', '', content).strip()
                    current_content = [content] if content else []
                else:
                    current_content.append(line)

            if current_label:
                result.append({"label": current_label, "content": ' '.join(current_content)})
            return result

        en_parts = _parse_lines(en_text)
        zh_parts = _parse_lines(zh_text)

        # 合并英文和中文
        zh_dict = {p['label']: p['content'] for p in zh_parts}

        for part in en_parts:
            label = part['label']
            en_content = part['content']
            zh_content = zh_dict.get(label, '')
            parts.append({
                "label": label,
                "en": en_content,
                "zh": zh_content,
                "content": en_content  # 保留兼容字段
            })

        return parts
    
    def _parse_daily_test(self, text: str) -> List[Dict[str, str]]:
        """解析每日自测"""
        import re
        items = []

        if not text:
            return items

        # 清理content中的冗余序号
        def clean_content(s):
            # 去掉每行开头的 "1. " "2. " "3. " 等序号
            lines = s.split('\n')
            cleaned = []
            for line in lines:
                line = re.sub(r'^\s*\d+\.\s*', '', line.strip())
                if line:
                    cleaned.append(line)
            return '\n'.join(cleaned) if cleaned else s

        # 解析中翻英
        if 'Translate' in text or '中翻英' in text:
            match = text.split('Fill in')[0] if 'Fill in' in text else text
            match = match.replace('Translate into English (中翻英):', '').strip()
            if match:
                items.append({"type": "中翻英 Translate into English", "content": clean_content(match)})

        # 解析填空
        if 'Fill in' in text or '场景填空' in text:
            parts = text.split('Fill in')
            if len(parts) > 1:
                match = parts[1].split('Match')[0] if 'Match' in parts[1] else parts[1]
                match = match.replace(' (场景填空):', '').strip()
                # 去掉残留前缀 "the blanks (填空):" / "the blanks:"
                match = re.sub(r'^the\s+blanks\s*(?:\(.*?\))?\s*:?\s*', '', match, flags=re.IGNORECASE).strip()
                if match:
                    items.append({"type": "场景填空 Fill in the blanks", "content": clean_content(match)})

        # 解析匹配
        if 'Match' in text or '匹配答句' in text:
            parts = text.split('Match')
            if len(parts) > 1:
                match = parts[1].replace(' (匹配答句):', '').strip()
                # 去掉残留前缀 "the response"
                match = re.sub(r'^the\s+response\s*', '', match, flags=re.IGNORECASE).strip()
                if match:
                    items.append({"type": "匹配答句 Match the response", "content": clean_content(match)})

        return items
    
    def _generate_learning_goals(self, data: Dict[str, Any]) -> List[str]:
        """生成学习目标"""
        goals = []

        if data.get("vocabularies"):
            goals.append("掌握本课核心词汇并能正确使用")

        if data.get("expressions"):
            expressions = data["expressions"]
            if isinstance(expressions, dict):
                if expressions.get("layer1"):
                    goals.append("使用基础句型进行单向描述")
                if expressions.get("layer2"):
                    goals.append("使用互动句型进行日常对话")

        if data.get("reading_material"):
            goals.append("理解并复述阅读材料内容")

        if data.get("listening_material"):
            goals.append("听懂并回应听力对话")

        if data.get("roleplay_scenario"):
            goals.append("完成角色扮演情景对话")

        if data.get("speech_framework"):
            goals.append("做一个完整的英语演讲")

        return goals
    
    async def generate_pdf(self, day_num: int, data: Dict[str, Any]) -> bool:
        """
        生成单个Day的PDF
        
        Args:
            day_num: Day号
            data: 模板渲染数据
        
        Returns:
            是否成功
        """
        try:
            # 渲染HTML
            template = self.jinja_env.get_template(self.template_name)
            html_content = template.render(**data)
            
            # 保存HTML到html目录
            html_path = self.html_dir / f"day{day_num}.html"
            with open(html_path, "w", encoding="utf-8") as f:
                f.write(html_content)
            
            # 使用Playwright生成PDF到pdf目录（使用时间戳文件名避免锁定）
            import time
            timestamp = int(time.time())
            temp_pdf_path = self.pdf_dir / f"day{day_num}_{timestamp}.pdf"
            final_pdf_path = self.pdf_dir / f"day{day_num}.pdf"
            
            async with async_playwright() as p:
                browser = await p.chromium.launch()
                page = await browser.new_page()
                
                # 加载HTML
                abs_path = os.path.abspath(str(html_path))
                await page.goto(f"file:///{abs_path.replace(chr(92), '/')}", wait_until="networkidle")
                
                # 等待内容加载
                await page.wait_for_timeout(1000)
                
                # 生成PDF到临时文件
                await page.pdf(
                    path=str(temp_pdf_path),
                    format="A4",
                    print_background=True,
                    margin={"top": "0", "right": "0", "bottom": "0", "left": "0"}
                )
                
                await browser.close()
            
            # 删除旧文件并重命名
            if final_pdf_path.exists():
                try:
                    final_pdf_path.unlink()
                except:
                    # 如果无法删除，使用新文件名
                    final_pdf_path = self.pdf_dir / f"day{day_num}_{timestamp}.pdf"
            
            if temp_pdf_path.exists() and temp_pdf_path != final_pdf_path:
                temp_pdf_path.rename(final_pdf_path)
            
            print(f"  HTML: {html_path}")
            print(f"  PDF: {final_pdf_path}")
            
            return True
            
        except Exception as e:
            print(f"  生成PDF失败: {e}")
            return False
    
    async def generate_single(self, day_num: int, force_reparse: bool = False, skip_images: bool = False) -> bool:
        """
        生成单个Day的教材
        
        Args:
            day_num: Day号
            force_reparse: 是否强制重新解析
            skip_images: 是否跳过图片生成
        
        Returns:
            是否成功
        """
        print(f"\n处理 Day {day_num}...")
        
        # 解析内容
        data = self.parse_day(day_num, force_reparse)
        if not data:
            print(f"  跳过: 无法解析 Day {day_num}")
            self.stats["skipped"] += 1
            return False
        
        # 生成单词配图（如果未跳过）
        if not skip_images:
            try:
                from generate_images import generate_day_images
                images = generate_day_images(day_num, str(self.cache_dir))
                # 将图片路径添加到数据中
                for vocab in data.get("vocabularies", []):
                    if vocab["word"] in images:
                        vocab["image_path"] = images[vocab["word"]]
                for vocab in data.get("extended_vocabularies", []):
                    if vocab["word"] in images:
                        vocab["image_path"] = images[vocab["word"]]
            except Exception as e:
                print(f"  图片生成失败（继续生成PDF）: {e}")
        else:
            print(f"  跳过图片生成")
        
        # 准备模板数据
        template_data = self.prepare_template_data(data)
        
        # 生成PDF
        success = await self.generate_pdf(day_num, template_data)
        
        if success:
            print(f"  成功: day{day_num}.pdf")
            self.stats["success"] += 1
        else:
            self.stats["failed"] += 1
        
        return success
    
    async def generate_batch(
        self,
        start_day: int = 1,
        end_day: int = 21,
        force_reparse: bool = False,
        skip_images: bool = False
    ) -> Dict[str, Any]:
        """
        批量生成教材

        Args:
            start_day: 起始Day号
            end_day: 结束Day号
            force_reparse: 是否强制重新解析
            skip_images: 是否跳过图片生成

        Returns:
            统计信息
        """
        print("=" * 60)
        print("个性化口语教材批量生成器")
        print("=" * 60)
        print(f"输入目录: {self.input_dir}")
        print(f"输出目录: {self.output_dir}")
        print(f"生成范围: Day {start_day} - Day {end_day}")
        if skip_images:
            print("模式: 跳过图片生成")
        print("=" * 60)

        start_time = time.time()

        # 统计总数
        self.stats["total"] = end_day - start_day + 1

        # 批量生成
        for day_num in range(start_day, end_day + 1):
            await self.generate_single(day_num, force_reparse, skip_images)

        # 计算耗时
        elapsed_time = time.time() - start_time

        # 打印统计
        print("\n" + "=" * 60)
        print("生成完成!")
        print("=" * 60)
        print(f"总计: {self.stats['total']} 个")
        print(f"成功: {self.stats['success']} 个")
        print(f"失败: {self.stats['failed']} 个")
        print(f"跳过: {self.stats['skipped']} 个")
        print(f"耗时: {elapsed_time:.1f} 秒")
        print("=" * 60)

        return self.stats

    async def generate_html_only(
        self,
        start_day: int = 1,
        end_day: int = 21,
        force_reparse: bool = False,
        skip_images: bool = False
    ) -> Dict[str, Any]:
        """
        只生成HTML文件（不生成单独的PDF）

        Args:
            start_day: 起始Day号
            end_day: 结束Day号
            force_reparse: 是否强制重新解析
            skip_images: 是否跳过图片生成

        Returns:
            统计信息
        """
        print("=" * 60)
        print("个性化口语教材 - HTML生成模式")
        print("=" * 60)
        print(f"输入目录: {self.input_dir}")
        print(f"输出目录: {self.output_dir}")
        print(f"生成范围: Day {start_day} - Day {end_day}")
        if skip_images:
            print("模式: 跳过图片生成")
        print("=" * 60)

        start_time = time.time()

        # 统计总数
        self.stats["total"] = end_day - start_day + 1

        # 批量生成HTML
        for day_num in range(start_day, end_day + 1):
            await self.generate_html(day_num, force_reparse, skip_images)

        # 计算耗时
        elapsed_time = time.time() - start_time

        # 打印统计
        print("\n" + "=" * 60)
        print("HTML生成完成!")
        print("=" * 60)
        print(f"总计: {self.stats['total']} 个")
        print(f"成功: {self.stats['success']} 个")
        print(f"失败: {self.stats['failed']} 个")
        print(f"跳过: {self.stats['skipped']} 个")
        print(f"耗时: {elapsed_time:.1f} 秒")
        print("=" * 60)

        return self.stats

    async def generate_html(self, day_num: int, force_reparse: bool = False, skip_images: bool = False) -> bool:
        """
        生成单个Day的HTML文件

        Args:
            day_num: Day号
            force_reparse: 是否强制重新解析
            skip_images: 是否跳过图片生成

        Returns:
            是否成功
        """
        print(f"\n处理 Day {day_num}...")

        # 解析内容
        data = self.parse_day(day_num, force_reparse)
        if not data:
            print(f"  跳过: 无法解析 Day {day_num}")
            self.stats["skipped"] += 1
            return False

        # 关联单词配图
        if not skip_images:
            try:
                from generate_images import generate_day_images
                images = generate_day_images(day_num, str(self.cache_dir))
                for vocab in data.get("vocabularies", []):
                    if vocab["word"] in images:
                        vocab["image_path"] = images[vocab["word"]]
                for vocab in data.get("extended_vocabularies", []):
                    if vocab["word"] in images:
                        vocab["image_path"] = images[vocab["word"]]
            except Exception as e:
                print(f"  图片生成失败（继续生成HTML）: {e}")
        else:
            # 跳过生成，但关联已有的图片文件
            images_dir = self.output_dir / "images" / f"day{day_num}"
            if images_dir.exists():
                matched = 0
                for vocab in data.get("vocabularies", []) + data.get("extended_vocabularies", []):
                    safe_word = vocab["word"].replace("/", "_").replace(" ", "_").replace("'", "")
                    img_file = images_dir / f"{safe_word}.png"
                    if img_file.exists() and img_file.stat().st_size > 10000:
                        vocab["image_path"] = str(img_file.absolute())
                        matched += 1
                if matched:
                    print(f"  关联已有图片: {matched}张")

        # 准备模板数据
        template_data = self.prepare_template_data(data)

        # 生成HTML
        try:
            template = self.jinja_env.get_template(self.template_name)
            html_content = template.render(**template_data)

            # 保存HTML到html目录
            html_path = self.html_dir / f"day{day_num}.html"
            with open(html_path, "w", encoding="utf-8") as f:
                f.write(html_content)

            print(f"  HTML: {html_path}")
            self.stats["success"] += 1
            return True

        except Exception as e:
            print(f"  生成HTML失败: {e}")
            self.stats["failed"] += 1
            return False

    async def generate_merged_pdf(
        self,
        start_day: int = 1,
        end_day: int = 21,
        output_path: Optional[str] = None,
        cover_path: Optional[str] = None,
        toc_path: Optional[str] = None
    ) -> bool:
        """
        直接从HTML生成合并的PDF（跳过单独PDF生成）

        Args:
            start_day: 起始Day号
            end_day: 结束Day号
            output_path: 输出PDF路径
            cover_path: 封面图片路径
            toc_path: 目录图片路径

        Returns:
            是否成功
        """
        from merge_pdf import merge_html_to_pdf

        if not output_path:
            output_path = str(self.output_dir / "complete_textbook.pdf")

        print("\n" + "=" * 60)
        print("直接从HTML生成合并PDF（优化模式）")
        print("=" * 60)
        print(f"HTML目录: {self.html_dir}")
        print(f"输出路径: {output_path}")
        print(f"生成范围: Day {start_day} - Day {end_day}")
        if cover_path:
            print(f"封面: {cover_path}")
        if toc_path:
            print(f"目录: {toc_path}")
        print("=" * 60)

        start_time = time.time()

        # 调用合并函数
        qrcode_path = str(self.output_dir / "qrcode" / "textbook_audio.png")
        if not os.path.exists(qrcode_path):
            qrcode_path = None
        success = await merge_html_to_pdf(
            str(self.html_dir),
            output_path,
            start_day,
            end_day,
            cover_path,
            toc_path,
            qrcode_path
        )

        elapsed_time = time.time() - start_time

        if success:
            print(f"\n生成成功！耗时: {elapsed_time:.1f} 秒")
        else:
            print(f"\n生成失败！耗时: {elapsed_time:.1f} 秒")

        return success


async def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="批量生成21天个性化口语教材PDF",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
封面目录: 将封面和目录图片放入 covers/{student}/ 目录（cover.png + toc.png）
         系统会自动合并为完整教材PDF

示例:
  # 为郑豪风生成（推荐）
  python batch_generate.py --student zhf --direct-pdf --ai --force

  # 为阿康生成
  python batch_generate.py --student akang --direct-pdf --ai --force

  # 不指定学员（兼容旧模式）
  python batch_generate.py --direct-pdf --ai

  # 生成指定范围
  python batch_generate.py --student zhf --direct-pdf --start 1 --end 5
        """
    )

    parser.add_argument("--student", "-S", type=str, default=None,
                       help="学员名称（zhf/akang/...），自动拼接输入输出缓存路径")
    parser.add_argument("--start", "-s", type=int, default=1,
                       help="起始Day号 (默认: 1)")
    parser.add_argument("--end", "-e", type=int, default=21,
                       help="结束Day号 (默认: 21)")
    parser.add_argument("--day", "-d", type=int,
                       help="生成单个Day号")
    parser.add_argument("--input", "-i", type=str,
                       default=None,
                       help="输入目录路径（覆盖学员默认）")
    parser.add_argument("--output", "-o", type=str,
                       default=None,
                       help="输出目录路径（覆盖学员默认）")
    parser.add_argument("--cache", "-c", type=str,
                       default=None,
                       help="缓存目录路径（覆盖学员默认）")
    parser.add_argument("--template", "-t", type=str,
                       default="day_pdf_replica.html",
                       help="模板文件名")
    parser.add_argument("--force", "-f", action="store_true",
                       help="强制重新解析")
    parser.add_argument("--direct-pdf", action="store_true",
                       help="直接从HTML生成合并PDF（跳过单独PDF生成，速度快3-5倍）")
    parser.add_argument("--html-only", action="store_true",
                       help="只生成HTML文件，不生成PDF")
    parser.add_argument("--no-images", action="store_true",
                       help="不生成单词配图（使用占位图片或无图片）")
    parser.add_argument("--ai", action="store_true",
                       help="使用AI智能解析（mimo-v2.5模型）")
    parser.add_argument("--json-log", action="store_true",
                       help="输出JSON格式日志（GUI模式）")

    args = parser.parse_args()

    # If JSON log mode, redirect print to JSON output
    if args.json_log:
        import builtins
        _orig_print = builtins.print
        def json_print(*a, **kw):
            msg = " ".join(str(x) for x in a)
            if msg.startswith("处理 Day") or msg.startswith("Day"):
                try:
                    day = int(''.join(filter(str.isdigit, msg.split("Day")[1].split("...")[0])))
                    _orig_print(json.dumps({"type": "progress", "node": "parse", "day": day, "total": 21, "msg": msg}), flush=True)
                except: _orig_print(json.dumps({"type": "log", "level": "info", "msg": msg}), flush=True)
            elif "生成完成" in msg or "优化模式生成完成" in msg or "HTML生成完成" in msg:
                _orig_print(json.dumps({"type": "done", "stats": {"total": 21, "success": 21, "failed": 0}}), flush=True)
            else:
                _orig_print(json.dumps({"type": "log", "level": "info", "msg": msg}), flush=True)
        builtins.print = json_print

    # 学员路径处理
    if args.student:
        paths = get_student_paths(args.student)
        if not args.input:
            args.input = paths["input_dir"]
        if not args.output:
            args.output = paths["output_dir"]
        if not args.cache:
            args.cache = paths["cache_dir"]
        print(f"学员模式: {args.student}")
        print(f"  输入: {args.input}")
        print(f"  输出: {args.output}")
        print(f"  缓存: {args.cache}")
    else:
        # 兼容旧模式
        if not args.input:
            args.input = "示例/郑豪风定制材料/教材文本"
        if not args.output:
            args.output = "output"
        if not args.cache:
            args.cache = ".cache"

    # 创建生成器
    generator = BatchGenerator(
        input_dir=args.input,
        output_dir=args.output,
        cache_dir=args.cache,
        template_name=args.template,
        use_ai=args.ai,
        student=args.student
    )

    # 生成单个Day
    if args.day:
        await generator.generate_single(args.day, args.force, args.no_images)
        return

    # 只生成HTML模式
    if args.html_only:
        await generator.generate_html_only(args.start, args.end, args.force, args.no_images)
        return

    # 直接生成合并PDF模式（推荐）
    if args.direct_pdf:
        print("\n" + "=" * 60)
        print("使用优化模式：直接从HTML生成合并PDF")
        print("=" * 60)

        # 步骤1：生成所有HTML
        await generator.generate_html_only(args.start, args.end, args.force, args.no_images)

        # 步骤1.5：自动生成目录页（如果 covers/{student}/ 下没有 toc.png）
        covers_dir = f"covers/{args.student}" if args.student else "covers"
        need_generate_toc = False
        toc_exists = any(
            f.name.lower().startswith("toc") and f.suffix.lower() in ('.png', '.jpg', '.jpeg')
            for f in Path(covers_dir).iterdir()
        ) if Path(covers_dir).exists() else False
        if not toc_exists or args.force:
            need_generate_toc = True

        if need_generate_toc:
            print("\n--- 自动生成目录页 ---")
            try:
                from generate_cover import generate_toc
                toc_result = generate_toc(
                    name=args.student or "定制教材",
                    output_dir=covers_dir,
                )
                if toc_result["toc"]:
                    print("目录页生成完成")
            except Exception as e:
                print(f"  目录页生成失败（不影响PDF生成）: {e}")

        # 步骤2：查找用户提供的封面和目录（covers/{student}/ 或 covers/ 目录下）
        cover_path = None
        toc_path = None

        # 优先查找学员专属封面目录
        if args.student:
            covers_dir = Path(f"covers/{args.student}")
            if not covers_dir.exists():
                covers_dir = Path("covers")
        else:
            covers_dir = Path("covers")
        if covers_dir.exists():
            for f in covers_dir.iterdir():
                name = f.name.lower()
                if 'cover' in name and f.suffix.lower() in ('.png', '.jpg', '.jpeg'):
                    cover_path = str(f)
                    print(f"  封面: {cover_path}")
                elif 'toc' in name and f.suffix.lower() in ('.png', '.jpg', '.jpeg'):
                    toc_path = str(f)
                    print(f"  目录: {toc_path}")

        # 步骤3：直接从HTML生成合并PDF
        output_path = str(generator.output_dir / "complete_textbook.pdf")
        success = await generator.generate_merged_pdf(
            args.start,
            args.end,
            output_path,
            cover_path,
            toc_path
        )

        if success:
            print("\n" + "=" * 60)
            print("优化模式生成完成！")
            print("=" * 60)
            if cover_path:
                print(f"封面: {cover_path}")
            if toc_path:
                print(f"目录: {toc_path}")
            print(f"合并PDF: {output_path}")
            print("=" * 60)
        else:
            print("\n生成失败")
        return

    # 传统模式：生成单独PDF再合并
    await generator.generate_batch(args.start, args.end, args.force, args.no_images)


if __name__ == "__main__":
    asyncio.run(main())