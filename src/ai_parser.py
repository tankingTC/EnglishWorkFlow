"""
AI智能解析模块
使用mimo-v2.5模型智能解析docx内容，生成结构化JSON
"""

import os
import json
import re
import requests
import docx
from typing import Dict, List, Any, Optional
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


class AIParser:
    """AI智能解析器"""
    
    def __init__(self):
        self.api_key = os.getenv("MIMO_API_KEY")
        self.api_base = os.getenv("MIMO_API_BASE", "https://token-plan-cn.xiaomimimo.com/v1")
        self.model = os.getenv("MIMO_MODEL", "mimo-v2.5")
        
        if not self.api_key:
            raise ValueError("请在.env文件中配置MIMO_API_KEY")
    
    def parse_docx(self, file_path: str) -> Dict[str, Any]:
        """
        解析DOCX文件
        
        Args:
            file_path: DOCX文件路径
        
        Returns:
            解析后的数据字典
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        # 读取docx内容
        doc = docx.Document(file_path)
        paragraphs = []
        for para in doc.paragraphs:
            text = para.text.strip()
            if text:
                paragraphs.append(text)
        
        text_content = "\n".join(paragraphs)
        
        # 提取Day号
        day_num = self._extract_day_number(text_content, file_path)
        
        # 使用AI解析
        result = self._parse_with_ai(text_content, day_num)
        
        return result
    
    def _extract_day_number(self, text: str, file_path: str) -> int:
        """提取Day号（支持 Day1、Day 1、D1 等格式）"""
        # 从文本中提取
        match = re.search(r'(?:Day|D)\s*(\d+)', text, re.IGNORECASE)
        if match:
            return int(match.group(1))

        # 从文件名提取
        filename = os.path.basename(file_path)
        match = re.search(r'(?:Day|D)\s*(\d+)', filename, re.IGNORECASE)
        if match:
            return int(match.group(1))

        return 1
    
    def _parse_with_ai(self, text_content: str, day_num: int) -> Dict[str, Any]:
        """
        使用AI解析内容
        """
        prompt = self._build_prompt(text_content, day_num)
        
        # 调用API
        response_text = self._call_api(prompt)
        
        if not response_text:
            print(f"  API返回为空")
            return self._get_default_structure(day_num)
        
        # 解析JSON
        try:
            # 尝试提取JSON部分
            json_str = self._extract_json(response_text)
            result = json.loads(json_str)
            
            # 确保day字段正确
            result["day"] = day_num
            
            return result
            
        except json.JSONDecodeError as e:
            print(f"  JSON解析失败: {e}")
            print(f"  问题位置: 第{e.lineno}行，第{e.colno}列")
            
            # 保存原始响应用于调试
            debug_path = Path(self.cache_dir if hasattr(self, 'cache_dir') else '.cache') / f"day_{day_num}_ai_response.txt"
            try:
                with open(debug_path, "w", encoding="utf-8") as f:
                    f.write(response_text)
                print(f"  原始响应已保存到: {debug_path}")
            except:
                pass
            
            # 尝试修复JSON
            try:
                fixed_json = self._fix_json(json_str)
                result = json.loads(fixed_json)
                result["day"] = day_num
                return result
            except:
                print(f"  JSON修复失败")
                return self._get_default_structure(day_num)
    
    def _extract_json(self, text: str) -> str:
        """从响应中提取JSON"""
        # 尝试找到JSON块
        json_match = re.search(r'```json\s*([\s\S]*?)\s*```', text)
        if json_match:
            return json_match.group(1).strip()
        
        # 尝试找到大括号包裹的内容
        json_match = re.search(r'\{[\s\S]*\}', text)
        if json_match:
            return json_match.group(0)
        
        return text
    
    def _fix_json(self, json_str: str) -> str:
        """尝试修复常见的JSON格式问题"""
        # 移除尾部逗号
        json_str = re.sub(r',\s*}', '}', json_str)
        json_str = re.sub(r',\s*]', ']', json_str)
        
        # 修复未转义的引号
        # 这是一个简化版本，实际可能需要更复杂的处理
        
        return json_str
    
    def _build_prompt(self, text_content: str, day_num: int) -> str:
        """构建提示词"""
        return f"""请将以下英语教材内容解析为JSON格式。

要求：
1. 提取10个模块的内容
2. 每个模块都要有英文和中文
3. 如果中文缺失，请根据英文内容补充翻译
4. Layer 2的口语表达要有完整的问句-答句结构（每个问句对应4种答句：Agree/Reject/Discuss/Advance）
5. 确保所有字段都有值，如果原文没有就合理补充

输入内容：
{text_content}

请输出严格的JSON格式，不要包含其他说明文字：

{{
    "day": {day_num},
    "title": "Day {day_num}: 主题标题（中英文）",
    "objectives": [
        {{
            "objective": "英文教学目标",
            "objective_zh": "中文教学目标"
        }}
    ],
    "timelines": [
        {{
            "time": "8:00 a.m.",
            "activity": "英文活动描述",
            "activity_zh": "中文活动描述"
        }}
    ],
    "vocabularies": [
        {{
            "word": "英文单词",
            "meaning": "中文释义",
            "prompt": "图片生成提示词（如：a modern apartment）"
        }}
    ],
    "extended_vocabularies": [
        {{
            "word": "英文单词",
            "meaning": "中文释义",
            "prompt": "位置描述（如：on the right side of the bed）"
        }}
    ],
    "expressions": {{
        "layer1": [
            {{
                "structure": "I need to + [Action]",
                "structure_zh": "我需要...",
                "examples": [
                    {{
                        "sentence": "英文例句",
                        "translation": "中文翻译"
                    }}
                ]
            }}
        ],
        "layer2": [
            {{
                "structure": "What do you want for + [Meals]?",
                "structure_zh": "你想吃什么...？",
                "context": {{
                    "sentence": "英文问句情景",
                    "translation": "中文翻译"
                }},
                "answers": [
                    {{
                        "type": "Agree",
                        "type_zh": "肯定同意",
                        "sentence": "英文答句",
                        "translation": "中文翻译"
                    }},
                    {{
                        "type": "Reject",
                        "type_zh": "委婉拒绝",
                        "sentence": "英文答句",
                        "translation": "中文翻译"
                    }},
                    {{
                        "type": "Discuss",
                        "type_zh": "讨论建议",
                        "sentence": "英文答句",
                        "translation": "中文翻译"
                    }},
                    {{
                        "type": "Advance",
                        "type_zh": "推进话题",
                        "sentence": "英文答句",
                        "translation": "中文翻译"
                    }}
                ],
                "extra_examples": [
                    {{
                        "sentence": "英文额外例子",
                        "translation": "中文翻译"
                    }}
                ]
            }}
        ]
    }},
    "reading_material": "英文阅读材料\\n中文释义: 中文阅读材料",
    "listening_material": "英文听力对话\\n中文释义:\\n中文听力对话",
    "roleplay_scenario": "英文角色扮演场景\\n中文: 中文角色扮演场景",
    "speech_framework": "Hook: 英文内容\\nAction 1: 英文内容\\nAction 2: 英文内容\\nInteraction: 英文内容\\nClosing: 英文内容\\n中文释义:\\nHook: 中文内容\\nAction 1: 中文内容\\nAction 2: 中文内容\\nInteraction: 中文内容\\nClosing: 中文内容",
    "daily_test": "1. Translate into English (中翻英): 中文句子\\n2. Fill in the blanks (填空): 英文句子 ________ (中文提示)\\n3. Match the response (匹配答句): 英文问句？(中文翻译)"
}}"""
    
    def _call_api(self, prompt: str) -> str:
        """调用mimo API"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "你是一个专业的英语教材解析助手。请严格按照要求的JSON格式输出，不要包含任何其他说明文字。"
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.1,
            "max_tokens": 8192
        }
        
        try:
            response = requests.post(
                f"{self.api_base}/chat/completions",
                headers=headers,
                json=data,
                timeout=120
            )
            
            if response.status_code == 200:
                result = response.json()
                return result["choices"][0]["message"]["content"]
            else:
                print(f"  API调用失败: {response.status_code}")
                print(f"  错误信息: {response.text[:200]}")
                return ""
                
        except Exception as e:
            print(f"  API调用异常: {e}")
            return ""
    
    def _get_default_structure(self, day_num: int) -> Dict[str, Any]:
        """获取默认结构"""
        return {
            "day": day_num,
            "title": f"Day {day_num}",
            "objectives": [{"objective": "", "objective_zh": ""}],
            "timelines": [],
            "vocabularies": [],
            "extended_vocabularies": [],
            "expressions": {
                "layer1": [],
                "layer2": []
            },
            "reading_material": "",
            "listening_material": "",
            "roleplay_scenario": "",
            "speech_framework": "",
            "daily_test": ""
        }


class BatchAIParser:
    """批量AI解析器"""
    
    def __init__(self, input_dir: str, cache_dir: str = ".cache"):
        self.input_dir = Path(input_dir)
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.parser = AIParser()
    
    def find_docx_files(self) -> List[Path]:
        """查找目录下所有DOCX文件"""
        docx_files = []
        for file in self.input_dir.glob("*.docx"):
            docx_files.append(file)
        docx_files.sort(key=lambda x: self._extract_day_from_filename(x.name))
        return docx_files
    
    def _extract_day_from_filename(self, filename: str) -> int:
        """从文件名提取Day号（支持 Day1、Day 1、D1 等格式）"""
        match = re.search(r'(?:Day|D)\s*(\d+)', filename, re.IGNORECASE)
        if match:
            return int(match.group(1))
        return 0
    
    def parse_single(self, day_num: int, force_reparse: bool = False) -> Optional[Dict[str, Any]]:
        """
        解析单个Day
        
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
            with open(cache_path, "r", encoding="utf-8") as f:
                return json.load(f)
        
        # 查找文件
        docx_files = self.find_docx_files()
        target_file = None
        
        for file in docx_files:
            file_day = self._extract_day_from_filename(file.name)
            if file_day == day_num:
                target_file = file
                break
        
        if not target_file:
            print(f"  未找到 Day {day_num} 的文件")
            return None
        
        # AI解析
        print(f"  AI解析: {target_file.name}")
        try:
            data = self.parser.parse_docx(str(target_file))
            
            # 保存缓存
            with open(cache_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            print(f"  解析完成，已保存缓存")
            return data
            
        except Exception as e:
            print(f"  解析失败: {e}")
            return None
    
    def parse_all(self, start_day: int = 1, end_day: int = 21, force_reparse: bool = False) -> Dict[int, Dict[str, Any]]:
        """
        批量解析
        """
        results = {}
        
        for day_num in range(start_day, end_day + 1):
            print(f"\n处理 Day {day_num}...")
            data = self.parse_single(day_num, force_reparse)
            if data:
                results[day_num] = data
        
        return results


def parse_day_with_ai(day_num: int, input_dir: str = "示例/郑豪风定制材料/教材文本", cache_dir: str = ".cache", force_reparse: bool = False) -> Optional[Dict[str, Any]]:
    """
    使用AI解析单个Day的便捷函数
    """
    parser = BatchAIParser(input_dir, cache_dir)
    return parser.parse_single(day_num, force_reparse)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="AI智能解析DOCX教材")
    parser.add_argument("--day", "-d", type=int, help="解析指定Day号")
    parser.add_argument("--start", "-s", type=int, default=1, help="起始Day号")
    parser.add_argument("--end", "-e", type=int, default=21, help="结束Day号")
    parser.add_argument("--input", "-i", type=str, default="示例/郑豪风定制材料/教材文本", help="输入目录")
    parser.add_argument("--output", "-o", type=str, default=".cache", help="输出目录")
    parser.add_argument("--force", "-f", action="store_true", help="强制重新解析")
    
    args = parser.parse_args()
    
    batch_parser = BatchAIParser(args.input, args.output)
    
    if args.day:
        batch_parser.parse_single(args.day, args.force)
    else:
        batch_parser.parse_all(args.start, args.end, args.force)