"""
DOCX解析器模块 v3
完整提取中英文搭配内容，支持口语表达的完整结构
"""

import os
import re
import json
import docx
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path


def _clean_bullet(text: str) -> str:
    """清除行首的bullet符号、编号和多余空格"""
    import re
    text = text.strip()
    # 去除 • ● ◦ ▪ 等bullet符号
    text = re.sub(r'^[•●◦▪‣⁃]\s*', '', text)
    # 去除数字编号 "1. " "2. " 等
    text = re.sub(r'^\d+[\.\)]\s*', '', text)
    # 去除 "o  " 等子项标记
    text = re.sub(r'^o\s+', '', text)
    return text.strip()


class DocxParser:
    """DOCX文件解析器 v3"""
    
    def parse_file(self, file_path: str) -> Dict[str, Any]:
        """
        解析单个DOCX文件
        
        Args:
            file_path: DOCX文件路径
        
        Returns:
            解析后的数据字典
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        doc = docx.Document(file_path)
        
        # 提取所有段落文本
        paragraphs = []
        for para in doc.paragraphs:
            text = para.text.strip()
            if text:
                paragraphs.append(text)
        
        # 提取Day号
        day_num = self._extract_day_number(paragraphs, file_path)
        
        # 提取标题
        title = self._extract_title(paragraphs)
        
        # 解析各模块
        objectives = self._extract_objectives(paragraphs)
        timelines = self._extract_timelines(paragraphs)
        vocabularies = self._extract_vocabularies(paragraphs)
        extended_vocabularies = self._extract_extended_vocabularies(paragraphs)
        expressions = self._extract_expressions_v3(paragraphs)  # 使用新方法
        reading_material = self._extract_reading_material(paragraphs)
        listening_material = self._extract_listening_material(paragraphs)
        roleplay_scenario = self._extract_roleplay_scenario(paragraphs)
        speech_framework = self._extract_speech_framework(paragraphs)
        daily_test = self._extract_daily_test(paragraphs)
        
        return {
            "day": day_num,
            "title": title,
            "objectives": objectives,
            "timelines": timelines,
            "vocabularies": vocabularies,
            "extended_vocabularies": extended_vocabularies,
            "expressions": expressions,
            "reading_material": reading_material,
            "listening_material": listening_material,
            "roleplay_scenario": roleplay_scenario,
            "speech_framework": speech_framework,
            "daily_test": daily_test
        }
    
    def _extract_day_number(self, paragraphs: List[str], file_path: str) -> int:
        """提取Day号（支持 Day1、Day 1、D1 等格式）"""
        for text in paragraphs:
            match = re.search(r'(?:Day|D)\s*(\d+)', text, re.IGNORECASE)
            if match:
                return int(match.group(1))

        filename = os.path.basename(file_path)
        match = re.search(r'(?:Day|D)\s*(\d+)', filename, re.IGNORECASE)
        if match:
            return int(match.group(1))

        return 1
    
    def _extract_title(self, paragraphs: List[str]) -> str:
        """提取标题（中英文）"""
        for text in paragraphs:
            match = re.search(r'Day\s*\d+[:\s]+(.+)', text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return ""
    
    def _extract_objectives(self, paragraphs: List[str]) -> List[Dict[str, str]]:
        """提取教学目标（中英文）"""
        objectives = []
        
        module_idx = None
        for i, text in enumerate(paragraphs):
            if 'Module 1' in text and 'Teaching Objectives' in text:
                module_idx = i
                break
        
        if module_idx is None:
            return [{"objective": "", "objective_zh": ""}]
        
        en_objective = ""
        zh_objective = ""
        in_english = False
        in_chinese = False

        for i in range(module_idx + 1, min(module_idx + 15, len(paragraphs))):
            text = paragraphs[i]

            if re.search(r'Module\s+\d+', text):
                break

            if text.startswith('English:'):
                in_english = True
                in_chinese = False
                en_part = text.replace('English:', '', 1).strip()
                if en_part:
                    en_objective = en_part
            elif text.startswith('中文:') or text.startswith('中文：'):
                in_english = False
                in_chinese = True
                zh_part = text.replace('中文:', '', 1).replace('中文：', '', 1).strip()
                if zh_part:
                    zh_objective = zh_part
            elif in_english:
                if en_objective:
                    en_objective += " " + text
                else:
                    en_objective = text
            elif in_chinese:
                if zh_objective:
                    zh_objective += " " + text
                else:
                    zh_objective = text
        
        objectives.append({
            "objective": en_objective,
            "objective_zh": zh_objective
        })
        
        return objectives
    
    def _extract_timelines(self, paragraphs: List[str]) -> List[Dict[str, str]]:
        """提取时间轴（中英文）"""
        timelines = []
        
        module_idx = None
        for i, text in enumerate(paragraphs):
            if 'Module 2' in text and 'Timeline' in text:
                module_idx = i
                break
        
        if module_idx is None:
            return timelines
        
        en_timelines = []
        zh_timelines = []
        in_english = False
        in_chinese = False
        
        for i in range(module_idx + 1, len(paragraphs)):
            text = paragraphs[i]

            if re.search(r'Module\s+3', text):
                break

            if text == 'English:' or text.startswith('English:'):
                in_english = True
                in_chinese = False
                continue
            elif text == '中文:' or text.startswith('中文:') or text.startswith('中文：'):
                in_english = False
                in_chinese = True
                continue

            # Strip bullet before matching
            cleaned = _clean_bullet(text)

            time_match = re.match(r'(\d{1,2}:\d{2}\s*(?:a\.m\.|p\.m\.|AM|PM))\s*(.*)', cleaned, re.IGNORECASE)
            if time_match:
                time_str = time_match.group(1)
                activity = time_match.group(2).strip()

                if in_english:
                    en_timelines.append({"time": time_str, "activity": activity})
                elif in_chinese:
                    zh_timelines.append({"time": time_str, "activity": activity})
            elif cleaned and (in_english or in_chinese):
                # Continuation of previous timeline activity (multi-line)
                if in_english and en_timelines:
                    en_timelines[-1]["activity"] += " " + cleaned
                elif in_chinese and zh_timelines:
                    zh_timelines[-1]["activity"] += " " + cleaned
        
        for i in range(max(len(en_timelines), len(zh_timelines))):
            en = en_timelines[i] if i < len(en_timelines) else {"time": "", "activity": ""}
            zh = zh_timelines[i] if i < len(zh_timelines) else {"time": "", "activity": ""}
            
            timelines.append({
                "time": en["time"],
                "activity": en["activity"],
                "activity_zh": zh["activity"]
            })
        
        return timelines
    
    def _extract_vocabularies(self, paragraphs: List[str]) -> List[Dict[str, str]]:
        """提取核心词汇（中英文）"""
        vocabularies = []
        
        module_idx = None
        for i, text in enumerate(paragraphs):
            if 'Module 3' in text and 'Vocabulary' in text:
                module_idx = i
                break
        
        if module_idx is None:
            return vocabularies
        
        for i in range(module_idx + 1, len(paragraphs)):
            text = paragraphs[i]
            
            if 'Module 4' in text:
                break
            
            if text in ['English:', '中文:', '中文：']:
                continue
            
            match = re.match(r'(.+?)\s*\((.+?)\)', text)
            if match:
                word = _clean_bullet(match.group(1))
                meaning = match.group(2).strip()
                if word:
                    vocabularies.append({
                        "word": word,
                        "meaning": meaning,
                        "prompt": ""
                    })
        
        return vocabularies
    
    def _extract_extended_vocabularies(self, paragraphs: List[str]) -> List[Dict[str, str]]:
        """提取延展词汇（中英文）"""
        ext_vocabularies = []
        
        module_idx = None
        for i, text in enumerate(paragraphs):
            if 'Module 4' in text and 'Extension' in text:
                module_idx = i
                break
        
        if module_idx is None:
            return ext_vocabularies
        
        for i in range(module_idx + 1, len(paragraphs)):
            text = paragraphs[i]
            
            if 'Module 5' in text:
                break
            
            if text in ['English:', '中文:', '中文：']:
                continue

            match = re.match(r'(.+?)\s*\((.+?)\)\s*-\s*(.+)', _clean_bullet(text))
            if match:
                word = match.group(1).strip()
                meaning = match.group(2).strip()
                prompt = match.group(3).strip()
                ext_vocabularies.append({
                    "word": word,
                    "meaning": meaning,
                    "prompt": prompt
                })
            else:
                simple_match = re.match(r'(.+?)\s*\((.+?)\)', _clean_bullet(text))
                if simple_match:
                    word = simple_match.group(1).strip()
                    meaning = simple_match.group(2).strip()
                    ext_vocabularies.append({
                        "word": word,
                        "meaning": meaning,
                        "prompt": ""
                    })
        
        return ext_vocabularies
    
    def _extract_expressions_v3(self, paragraphs: List[str]) -> Dict[str, Any]:
        """
        提取口语表达（完整结构）
        
        返回格式：
        {
            "layer1": [
                {
                    "structure": "I need to + [Action]",
                    "structure_zh": "我需要...",
                    "examples": [
                        {"sentence": "...", "translation": "..."},
                        ...
                    ]
                },
                ...
            ],
            "layer2": [
                {
                    "structure": "What do you want for + [Meals]?",
                    "structure_zh": "你想吃什么...？",
                    "context": {"sentence": "...", "translation": "..."},
                    "answers": [
                        {"type": "Agree", "type_zh": "肯定同意", "sentence": "...", "translation": "..."},
                        {"type": "Reject", "type_zh": "委婉拒绝", "sentence": "...", "translation": "..."},
                        {"type": "Discuss", "type_zh": "讨论建议", "sentence": "...", "translation": "..."},
                        {"type": "Advance", "type_zh": "推进话题", "sentence": "...", "translation": "..."}
                    ],
                    "extra_examples": [
                        {"sentence": "...", "translation": "..."},
                        ...
                    ]
                },
                ...
            ]
        }
        """
        result = {
            "layer1": [],
            "layer2": []
        }
        
        # 找到Module 5的位置
        module_idx = None
        for i, text in enumerate(paragraphs):
            if 'Module 5' in text and 'Expressions' in text:
                module_idx = i
                break
        
        if module_idx is None:
            return result
        
        # 提取Module 5的内容
        module5_lines = []
        for i in range(module_idx + 1, len(paragraphs)):
            text = paragraphs[i]
            if 'Module 6' in text:
                break
            module5_lines.append(text)
        
        # 解析Layer 1
        layer1_data = self._parse_layer1(module5_lines)
        result["layer1"] = layer1_data
        
        # 解析Layer 2
        layer2_data = self._parse_layer2(module5_lines)
        result["layer2"] = layer2_data

        # 解析Layer 3 (高级逻辑问答)
        layer3_data = self._parse_layer3(module5_lines)
        if layer3_data:
            # Layer 3 的回答类型与 Layer 2 不同，但结构兼容
            # 如果 Layer 2 为空而 Layer 3 有数据，将 Layer 3 内容放入 layer2
            if not layer2_data:
                result["layer2"] = layer3_data
            else:
                result["layer2"].extend(layer3_data)

        return result
    
    def _parse_layer1(self, lines: List[str]) -> List[Dict[str, Any]]:
        """解析Layer 1的内容"""
        layer1 = []
        
        # 找到Layer 1的部分
        layer1_start = None
        layer2_start = None
        
        for i, text in enumerate(lines):
            if 'Layer 1' in text:
                layer1_start = i
            elif 'Layer 2' in text:
                layer2_start = i
                break
        
        if layer1_start is None:
            return layer1
        
        # 确定Layer 1的结束位置
        end_idx = layer2_start if layer2_start else len(lines)
        
        # 解析Layer 1的内容
        current_structure = None
        current_structure_zh = ""
        current_examples = []
        
        # 处理第一行（可能包含Layer 1和第一个句型）
        first_line = lines[layer1_start]
        first_cleaned = _clean_bullet(first_line)
        struct_in_first = re.search(r'\d*\.?\s*Structure:\s*(.+?)\s*\((.+?)\)', first_cleaned)
        if struct_in_first:
            current_structure = struct_in_first.group(1).strip()
            current_structure_zh = struct_in_first.group(2).strip()
        
        for i in range(layer1_start + 1, end_idx):
            text = lines[i]

            # Strip bullet before matching
            cleaned = _clean_bullet(text)

            # 匹配句型 "N. Structure: English structure. (中文说明)"
            struct_match = re.match(r'\d*\.?\s*Structure:\s*(.+?)\s*\((.+?)\)', cleaned)
            if struct_match:
                # 保存之前的句型
                if current_structure:
                    layer1.append({
                        "structure": current_structure,
                        "structure_zh": current_structure_zh,
                        "examples": current_examples
                    })

                current_structure = struct_match.group(1).strip()
                current_structure_zh = struct_match.group(2).strip()
                current_examples = []
                continue

            # 匹配例句 "Ex N: English sentence. (中文翻译)"
            ex_match = re.match(r'Ex\s*\d+:\s*(.+?)\s*\((.+?)\)', cleaned)
            if ex_match:
                en = ex_match.group(1).strip()
                zh = ex_match.group(2).strip()
                current_examples.append({
                    "sentence": en,
                    "translation": zh
                })
                continue
        
        # 保存最后一个句型
        if current_structure:
            layer1.append({
                "structure": current_structure,
                "structure_zh": current_structure_zh,
                "examples": current_examples
            })
        
        return layer1
    
    def _parse_layer2(self, lines: List[str]) -> List[Dict[str, Any]]:
        """解析Layer 2的内容"""
        layer2 = []
        
        # 找到Layer 2的部分
        layer2_start = None
        
        for i, text in enumerate(lines):
            if 'Layer 2' in text:
                layer2_start = i
                break
        
        if layer2_start is None:
            return layer2
        
        # 解析Layer 2的内容
        current_question = None
        current_question_zh = ""
        current_context = None
        current_answers = []
        current_extra = []
        in_answers = False
        in_extra = False
        in_context = False  # State: accumulating multi-line context
        context_buf = []    # Buffer for multi-line context
        in_answer_line = False  # State: accumulating multi-line answer
        answer_buf = []     # Buffer for multi-line answer
        answer_type_buf = ""  # Answer type being accumulated
        answer_type_zh_buf = ""
        in_extra_line = False  # State: accumulating multi-line extra example
        extra_buf = []      # Buffer for multi-line extra example

        # 处理第一行（可能包含Layer 2和第一个问句结构）
        first_line = lines[layer2_start]
        first_cleaned = _clean_bullet(first_line)
        struct_in_first = re.search(r'\d*\.?\s*Question\s*Structure:\s*(.+?)\s*\((.+?)\)', first_cleaned)
        if struct_in_first:
            current_question = struct_in_first.group(1).strip()
            current_question_zh = struct_in_first.group(2).strip()

        for i in range(layer2_start + 1, len(lines)):
            text = lines[i]

            # Strip bullet before matching
            cleaned = _clean_bullet(text)

            # State: accumulating multi-line context
            if in_context:
                context_buf.append(cleaned)
                full_ctx = " ".join(context_buf)
                ctx_match = re.match(r'(.+?)\s*\((.+?)\)\s*$', full_ctx)
                if ctx_match:
                    current_context = {
                        "sentence": ctx_match.group(1).strip(),
                        "translation": ctx_match.group(2).strip()
                    }
                    in_context = False
                    in_answers = True
                    in_extra = False
                continue

            # State: accumulating multi-line answer
            if in_answer_line:
                answer_buf.append(cleaned)
                full_answer = " ".join(answer_buf)
                ans_match = re.match(r'(.+?)\s*\((.+?)\)\s*$', full_answer)
                if ans_match:
                    current_answers.append({
                        "type": answer_type_buf,
                        "type_zh": answer_type_zh_buf,
                        "sentence": ans_match.group(1).strip(),
                        "translation": ans_match.group(2).strip()
                    })
                    in_answer_line = False
                continue

            # State: accumulating multi-line extra example
            if in_extra_line:
                extra_buf.append(cleaned)
                full_extra = " ".join(extra_buf)
                ex_match = re.match(r'(.+?)\s*\((.+?)\)\s*$', full_extra)
                if ex_match:
                    current_extra.append({
                        "sentence": ex_match.group(1).strip(),
                        "translation": ex_match.group(2).strip()
                    })
                    in_extra_line = False
                continue

            # 匹配问句结构 "N. Question Structure: English structure? (中文说明)"
            struct_match = re.match(r'\d*\.?\s*Question\s*Structure:\s*(.+?)\s*\((.+?)\)', cleaned)
            if struct_match:
                # 保存之前的问句
                if current_question:
                    layer2.append({
                        "structure": current_question,
                        "structure_zh": current_question_zh,
                        "context": current_context,
                        "answers": current_answers,
                        "extra_examples": current_extra
                    })

                current_question = struct_match.group(1).strip()
                current_question_zh = struct_match.group(2).strip()
                current_context = None
                current_answers = []
                current_extra = []
                in_answers = False
                in_extra = False
                continue

            # 匹配问句情景 "Question Context: English question? (中文翻译)"
            # May span multiple lines
            context_start_match = re.match(r'Question\s*Context:\s*(.*)', cleaned)
            if context_start_match and current_context is None:
                accumulated = context_start_match.group(1).strip()
                # Check if Chinese translation is on same line
                inline_ctx = re.match(r'(.+?)\s*\((.+?)\)\s*$', accumulated)
                if inline_ctx:
                    current_context = {
                        "sentence": inline_ctx.group(1).strip(),
                        "translation": inline_ctx.group(2).strip()
                    }
                    in_answers = True
                    in_extra = False
                else:
                    # Start accumulating multi-line context
                    in_context = True
                    context_buf = [accumulated] if accumulated else []
                continue

            # 匹配答句类型 "Agree (肯定同意): English sentence. (中文翻译)"
            answer_match = re.match(r'(Agree|Reject|Discuss|Advance)\s*\((.+?)\):\s*(.+?)\s*\((.+?)\)', cleaned)
            if answer_match:
                answer_type = answer_match.group(1).strip()
                type_zh = answer_match.group(2).strip()
                en = answer_match.group(3).strip()
                zh = answer_match.group(4).strip()
                current_answers.append({
                    "type": answer_type,
                    "type_zh": type_zh,
                    "sentence": en,
                    "translation": zh
                })
                continue

            # Check for partial answer match (no Chinese on same line)
            partial_ans = re.match(r'(Agree|Reject|Discuss|Advance)\s*\((.+?)\):\s*(.*)', cleaned)
            if partial_ans and not re.match(r'\d+\s*Extra\s*Examples', cleaned):
                answer_type_buf = partial_ans.group(1).strip()
                answer_type_zh_buf = partial_ans.group(2).strip()
                rest = partial_ans.group(3).strip()
                if rest:
                    in_answer_line = True
                    answer_buf = [rest]
                continue

            # 匹配额外例子标记 "N Extra Examples (额外补充问答):"
            extra_match = re.match(r'\d+\s*Extra\s*Examples', cleaned)
            if extra_match:
                in_answers = False
                in_extra = True
                continue

            # 匹配额外例子 "English question? (中文翻译)"
            if in_extra:
                ex_match = re.match(r'(.+?)\s*\((.+?)\)', cleaned)
                if ex_match:
                    en = ex_match.group(1).strip()
                    zh = ex_match.group(2).strip()
                    current_extra.append({
                        "sentence": en,
                        "translation": zh
                    })
                    continue
                # Check for partial extra (no Chinese on same line)
                if cleaned and not cleaned.startswith('•'):
                    in_extra_line = True
                    extra_buf = [cleaned]
                    continue
        
        # 保存最后一个问句
        if current_question:
            layer2.append({
                "structure": current_question,
                "structure_zh": current_question_zh,
                "context": current_context,
                "answers": current_answers,
                "extra_examples": current_extra
            })
        
        return layer2

    def _parse_layer3(self, lines: List[str]) -> List[Dict[str, Any]]:
        """解析Layer 3（高级逻辑问答，回答类型：Agree/Neutral/Disagree/Suggest）"""
        layer3 = []

        # 找到Layer 3的起始位置
        layer3_start = None
        for i, text in enumerate(lines):
            if 'Layer 3' in text:
                layer3_start = i
                break

        if layer3_start is None:
            return layer3

        # Layer 3的回答类型
        answer_types = ['Agree', 'Neutral', 'Disagree', 'Suggest']

        current_question = None
        current_question_zh = ""
        current_context = None
        current_answers = []
        current_extra = []
        in_answers = False
        in_extra = False

        # 检查第一行是否包含问题结构
        first_line = lines[layer3_start]
        first_cleaned = _clean_bullet(first_line)
        struct_in_first = re.search(r'\d*\.?\s*Question\s*Structure:\s*(.+?)\s*\((.+?)\)', first_cleaned)
        if struct_in_first:
            current_question = struct_in_first.group(1).strip()
            current_question_zh = struct_in_first.group(2).strip()

        for i in range(layer3_start + 1, len(lines)):
            text = lines[i]

            # Strip bullet before matching
            cleaned = _clean_bullet(text)

            # 匹配问题结构 "N. Question Structure: English structure? (中文说明)"
            struct_match = re.match(r'\d*\.?\s*Question\s*Structure:\s*(.+?)\s*\((.+?)\)', cleaned)
            if struct_match:
                if current_question:
                    layer3.append({
                        "structure": current_question,
                        "structure_zh": current_question_zh,
                        "context": current_context,
                        "answers": current_answers,
                        "extra_examples": current_extra
                    })

                current_question = struct_match.group(1).strip()
                current_question_zh = struct_match.group(2).strip()
                current_context = None
                current_answers = []
                current_extra = []
                in_answers = False
                in_extra = False
                continue

            # 匹配问题场景
            context_match = re.match(r'Question\s*Context:\s*(.+?)\s*\((.+?)\)', cleaned)
            if context_match:
                en = context_match.group(1).strip()
                zh = context_match.group(2).strip()
                current_context = {"sentence": en, "translation": zh}
                in_answers = True
                in_extra = False
                continue

            # 匹配回答 (支持 Layer 3 的 Agree/Neutral/Disagree/Suggest)
            answer_match = re.match(r'(Agree|Neutral|Disagree|Suggest)\s*\((.+?)\):\s*(.+?)\s*\((.+?)\)', cleaned)
            if answer_match:
                answer_type = answer_match.group(1).strip()
                type_zh = answer_match.group(2).strip()
                en = answer_match.group(3).strip()
                zh = answer_match.group(4).strip()
                current_answers.append({
                    "type": answer_type,
                    "type_zh": type_zh,
                    "sentence": en,
                    "translation": zh
                })
                continue

            # 匹配额外例子标记
            extra_match = re.match(r'\d+\s*Extra\s*Examples', cleaned)
            if extra_match:
                in_answers = False
                in_extra = True
                continue

            # 匹配额外例子内容
            if in_extra:
                ex_match = re.match(r'(.+?)\s*\((.+?)\)', cleaned)
                if ex_match:
                    en = ex_match.group(1).strip()
                    zh = ex_match.group(2).strip()
                    current_extra.append({
                        "sentence": en,
                        "translation": zh
                    })
                    continue

        # 保存最后一个问题
        if current_question:
            layer3.append({
                "structure": current_question,
                "structure_zh": current_question_zh,
                "context": current_context,
                "answers": current_answers,
                "extra_examples": current_extra
            })

        return layer3

    def _extract_reading_material(self, paragraphs: List[str]) -> str:
        """提取阅读材料（中英文）"""
        reading_material = ""
        
        module_idx = None
        for i, text in enumerate(paragraphs):
            if 'Module 6' in text and 'Reading' in text:
                module_idx = i
                break
        
        if module_idx is None:
            return reading_material
        
        en_text = ""
        zh_text = ""
        in_english = False
        in_chinese = False
        
        for i in range(module_idx + 1, len(paragraphs)):
            text = paragraphs[i]
            
            if 'Module 7' in text:
                break
            
            if text.startswith('English Version:'):
                in_english = True
                in_chinese = False
                content = text[len('English Version:'):].strip()
                if content:
                    en_text = content
                continue
            elif text.startswith('中文版本:') or text.startswith('中文版本：'):
                in_english = False
                in_chinese = True
                content = text[len('中文版本:'):].strip() if text.startswith('中文版本:') else text[len('中文版本：'):].strip()
                if content:
                    zh_text = content
                continue
            elif text == 'English:':
                in_english = True
                in_chinese = False
                continue
            elif text == '中文:' or text == '中文：':
                in_english = False
                in_chinese = True
                continue
            
            if in_english:
                if en_text:
                    en_text += " "
                en_text += text
            elif in_chinese:
                if zh_text:
                    zh_text += " "
                zh_text += text
        
        if en_text and zh_text:
            reading_material = f"{en_text}\n中文释义: {zh_text}"
        elif en_text:
            reading_material = en_text
        
        return reading_material
    
    def _extract_listening_material(self, paragraphs: List[str]) -> str:
        """提取听力材料（中英文）"""
        listening_material = ""

        module_idx = None
        for i, text in enumerate(paragraphs):
            if 'Module 7' in text and 'Listening' in text:
                module_idx = i
                # 检查模块标题行是否包含 "English Version:" (inline)
                if 'English Version' in text or 'English:' in text:
                    # 从标题行提取 inline English content
                    pass  # 会在下面的循环中处理
                break

        if module_idx is None:
            return listening_material

        en_text = ""
        zh_text = ""
        in_english = False
        in_chinese = False

        # Check if the module header line itself contains inline English content
        header_text = paragraphs[module_idx]
        if 'English Version' in header_text or 'English:' in header_text:
            in_english = True  # Content lines will follow
            # Also extract inline content if present after the marker
            if 'English Version:' in header_text:
                after = header_text.split('English Version:', 1)[1].strip()
                if after and not re.search(r'Module\s+\d+', after):
                    en_text = after

        for i in range(module_idx + 1, len(paragraphs)):
            text = paragraphs[i]

            if re.search(r'Module\s+8', text):
                break

            if 'English Version' in text or text.startswith('English:'):
                in_english = True
                in_chinese = False
                # 提取English Version后面的内容
                if 'English Version:' in text:
                    content = text[len('English Version:'):].strip()
                    if content:
                        en_text = content
                elif text.startswith('English:'):
                    content = text[len('English:'):].strip()
                    if content:
                        en_text = content
                continue
            elif '中文版本' in text or '中文释义' in text or text.startswith('中文:'):
                in_english = False
                in_chinese = True
                # 提取中文版本后面的内容
                if '中文版本:' in text:
                    content = text[len('中文版本:'):].strip()
                    if content:
                        zh_text = content
                elif '中文版本：' in text:
                    content = text[len('中文版本：'):].strip()
                    if content:
                        zh_text = content
                elif '中文释义:' in text:
                    content = text[len('中文释义:'):].strip()
                    if content:
                        zh_text = content
                elif '中文释义：' in text:
                    content = text[len('中文释义：'):].strip()
                    if content:
                        zh_text = content
                elif text.startswith('中文:'):
                    content = text[len('中文:'):].strip()
                    if content:
                        zh_text = content
                continue

            if in_english:
                if en_text:
                    en_text += "\n"
                en_text += text
            elif in_chinese:
                if zh_text:
                    zh_text += "\n"
                zh_text += text

        if en_text and zh_text:
            listening_material = f"{en_text}\n中文释义:\n{zh_text}"
        elif en_text:
            listening_material = en_text

        return listening_material
    
    def _extract_roleplay_scenario(self, paragraphs: List[str]) -> str:
        """提取角色扮演场景（中英文）"""
        roleplay = ""

        module_idx = None
        for i, text in enumerate(paragraphs):
            if 'Module 8' in text and 'Roleplay' in text:
                module_idx = i
                # 检查模块标题行是否包含 "English:" (inline)
                if 'English:' in text:
                    # 从标题行提取 inline English content
                    pass
                break

        if module_idx is None:
            return roleplay

        en_text = ""
        zh_text = ""
        in_english = False
        in_chinese = False

        # Check if the module header line contains inline "English:" and set state
        header_text = paragraphs[module_idx]
        if header_text.rstrip().endswith('English:') or header_text.rstrip().endswith('English: '):
            in_english = True

        for i in range(module_idx + 1, len(paragraphs)):
            text = paragraphs[i]

            if re.search(r'Module\s+9', text):
                break

            if text == 'English:' or text.startswith('English:'):
                in_english = True
                in_chinese = False
                if text.startswith('English:') and len(text) > len('English:'):
                    content = text[len('English:'):].strip()
                    if content:
                        en_text = content
                continue
            elif text == '中文:' or text == '中文：' or text.startswith('中文:') or text.startswith('中文：'):
                in_english = False
                in_chinese = True
                if text.startswith('中文:') and len(text) > len('中文:'):
                    content = text[len('中文:'):].strip()
                    if content:
                        zh_text = content
                elif text.startswith('中文：') and len(text) > len('中文：'):
                    content = text[len('中文：'):].strip()
                    if content:
                        zh_text = content
                continue

            if in_english:
                if en_text:
                    en_text += " "
                en_text += text
            elif in_chinese:
                if zh_text:
                    zh_text += " "
                zh_text += text

        if en_text and zh_text:
            roleplay = f"{en_text}\n中文: {zh_text}"
        elif en_text:
            roleplay = en_text

        return roleplay
    
    def _extract_speech_framework(self, paragraphs: List[str]) -> str:
        """提取演讲框架（中英文）"""
        speech = ""
        
        module_idx = None
        for i, text in enumerate(paragraphs):
            if 'Module 9' in text and 'Speech' in text:
                module_idx = i
                break
        
        if module_idx is None:
            return speech
        
        en_text = ""
        zh_text = ""
        in_english = False
        in_chinese = False
        
        for i in range(module_idx + 1, len(paragraphs)):
            text = paragraphs[i]
            
            if 'Module 10' in text:
                break
            
            if 'English Version' in text or text.startswith('English:'):
                in_english = True
                in_chinese = False
                continue
            elif '中文版本' in text or '中文释义' in text or text.startswith('中文:'):
                in_english = False
                in_chinese = True
                continue
            
            if in_english:
                if en_text:
                    en_text += "\n"
                en_text += text
            elif in_chinese:
                if zh_text:
                    zh_text += "\n"
                zh_text += text
        
        if en_text and zh_text:
            speech = f"{en_text}\n中文释义:\n{zh_text}"
        elif en_text:
            speech = en_text
        
        return speech
    
    def _extract_daily_test(self, paragraphs: List[str]) -> str:
        """提取每日自测（中英文）"""
        test = ""
        
        module_idx = None
        for i, text in enumerate(paragraphs):
            if 'Module 10' in text and 'Self-Test' in text:
                module_idx = i
                break
        
        if module_idx is None:
            return test
        
        for i in range(module_idx + 1, len(paragraphs)):
            text = paragraphs[i]
            
            if text in ['English:', '中文:', '中文：']:
                continue
            
            if test:
                test += "\n"
            test += text
        
        return test


class BatchParser:
    """批量解析器"""
    
    def __init__(self, input_dir: str):
        self.input_dir = Path(input_dir)
        self.parser = DocxParser()
    
    def find_docx_files(self) -> List[Path]:
        """查找目录下所有DOCX文件"""
        docx_files = []
        
        for file in self.input_dir.glob("*.docx"):
            docx_files.append(file)
        
        docx_files.sort(key=lambda x: self._extract_day_from_filename(x.name))
        
        return docx_files
    
    def _extract_day_from_filename(self, filename: str) -> int:
        """从文件名提取Day号（支持 Day1、Day 1、D1 等格式）"""
        day_match = re.search(r'(?:Day|D)\s*(\d+)', filename, re.IGNORECASE)
        if day_match:
            return int(day_match.group(1))
        return 0
    
    def parse_all(self, start_day: int = 1, end_day: int = 21) -> Dict[int, Dict[str, Any]]:
        """解析所有DOCX文件"""
        results = {}
        docx_files = self.find_docx_files()
        
        for file_path in docx_files:
            day_num = self._extract_day_from_filename(file_path.name)
            
            if day_num < start_day or day_num > end_day:
                continue
            
            try:
                print(f"解析: {file_path.name}")
                data = self.parser.parse_file(str(file_path))
                results[day_num] = data
                print(f"  -> Day {day_num} 解析成功")
            except Exception as e:
                print(f"  -> Day {day_num} 解析失败: {e}")
        
        return results
    
    def parse_single(self, day_num: int) -> Optional[Dict[str, Any]]:
        """解析单个Day的文件"""
        docx_files = self.find_docx_files()
        
        for file_path in docx_files:
            file_day = self._extract_day_from_filename(file_path.name)
            if file_day == day_num:
                try:
                    return self.parser.parse_file(str(file_path))
                except Exception as e:
                    print(f"解析 Day {day_num} 失败: {e}")
                    return None
        
        print(f"未找到 Day {day_num} 的文件")
        return None


def save_parsed_data(data: Dict[str, Any], output_path: str) -> None:
    """保存解析后的数据为JSON文件"""
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_parsed_data(json_path: str) -> Dict[str, Any]:
    """从JSON文件加载解析后的数据"""
    with open(json_path, "r", encoding="utf-8") as f:
        return json.load(f)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="解析DOCX教材文件")
    parser.add_argument("--input", "-i", type=str, 
                       default="示例/郑豪风定制材料/教材文本",
                       help="输入目录路径")
    parser.add_argument("--output", "-o", type=str,
                       default=".cache",
                       help="输出目录路径")
    parser.add_argument("--start", "-s", type=int, default=1,
                       help="起始Day号")
    parser.add_argument("--end", "-e", type=int, default=21,
                       help="结束Day号")
    parser.add_argument("--day", "-d", type=int,
                       help="解析单个Day号")
    
    args = parser.parse_args()
    
    batch_parser = BatchParser(args.input)
    
    if args.day:
        data = batch_parser.parse_single(args.day)
        if data:
            output_path = os.path.join(args.output, f"day_{args.day}_parsed.json")
            save_parsed_data(data, output_path)
            print(f"已保存: {output_path}")
    else:
        results = batch_parser.parse_all(args.start, args.end)
        
        for day_num, data in results.items():
            output_path = os.path.join(args.output, f"day_{day_num}_parsed.json")
            save_parsed_data(data, output_path)
        
        print(f"\n完成! 共解析 {len(results)} 个文件")
        print(f"输出目录: {args.output}")