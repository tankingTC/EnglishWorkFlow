# PEMA - 个性化口语教材自动化交付系统

## 项目背景与目标

本项目通过自动化工作流，实现21天个性化口语教材的自动化制作：
- 从DOCX格式教材文本中自动提取内容（10个模块）
- **支持AI智能解析**（mimo-v2.5模型），自动识别模块结构
- A4竖版排版，Playwright渲染为PDF
- **AI自动生成单词配图**（启航API seedream-5 + 千问API，多模型自动切换）
- **支持Layer 1/2/3三种口语表达格式**
- **TTS音频生成**（edge-tts，JennyNeural女声 + GuyNeural男声，4个模块）
- **阿里云OSS上传** + H5播放页 + 二维码嵌入PDF目录页
- **用户自定义封面目录** + 自动合并为完整教材PDF
- 一键生成：`python batch_generate.py --direct-pdf --ai`

## 技术栈

| 分类 | 技术 |
|------|------|
| 语言 | Python 3.13 |
| 包管理 | uv |
| 排版 | HTML/CSS + Jinja2模板 |
| 渲染 | Playwright（无头浏览器） |
| 文档解析 | python-docx |
| AI解析 | mimo-v2.5 |
| 图片生成 | **启航API**（seedream-5）+ 千问API（qwen-image-2.0-pro / qwen-image-2.0 / wan2.7-image-pro） |
| 音频生成 | **edge-tts**（JennyNeural女声 + GuyNeural男声）+ pydub |
| 云存储 | **阿里云OSS**（oss2 SDK，北京区域，RAM子用户授权，公共读） |
| 二维码 | qrcode + PIL（嵌入PDF目录页） |
| 环境配置 | python-dotenv |
| GUI | PyWebView + HTML/CSS/JS（电子科幻美学） |

## 核心工作流

```
输入: Day X_转自DOC.docx + covers/封面目录
  ↓
[内容解析] src/docx_parser.py / src/ai_parser.py
  ↓
[单词配图] generate_images.py (启航API seedream-5 + 千问API，多模型自动切换)
  ↓
[音频生成] generate_audio.py (edge-tts JennyNeural + GuyNeural)
  ↓
[音频上传] upload_audio.py → AliyunOSS (北京) + H5播放页 + 二维码
  ↓
[自动排版] src/auto_layout.py → templates/day_pdf_replica.html
  ↓
[逐天渲染] Playwright → output/pdf/day1.pdf ~ day21.pdf (含单词图片)
  ↓
[合并PDF] merge_pdf.py (封面 + 目录[含二维码] + 21天)
  ↓
输出: output/complete_textbook.pdf + OSS在线音频 (https://jkenglishbook.oss-cn-beijing.aliyuncs.com)
```

## 快速开始

### 1. 环境准备

```bash
uv pip install python-docx jinja2 playwright python-dotenv openai pillow requests
# 可选：千问API（如果需要使用千问备选模型）
uv pip install dashscope
# 音频生成（可选）
uv pip install edge-tts pydub audioop-lts
# GUI桌面应用（可选）
uv pip install aiohttp pywebview
playwright install chromium
```

### 2. 配置API

在`.env`文件中：
```env
# 图片生成
QH_API_KEY="your_qh_api_key_here"      # 启航API（推荐）
DASHSCOPE_API_KEY="your_api_key_here"   # 千问API（备选）

# AI解析
MIMO_API_KEY="your_mimo_api_key"
MIMO_API_BASE="https://token-plan-cn.xiaomimimo.com/v1"

# 阿里云OSS（音频上传）
ALIYUN_OSS_ENDPOINT=oss-cn-beijing.aliyuncs.com
ALIYUN_OSS_BUCKET=jkenglishbook
ALIYUN_OSS_ACCESS_KEY=your_access_key
ALIYUN_OSS_SECRET_KEY=your_secret_key
ALIYUN_OSS_DOMAIN=https://jkenglishbook.oss-cn-beijing.aliyuncs.com
```

### 3. 放置封面目录

将封面和目录图片放入 `covers/` 目录：
```
covers/
├── cover.png      # 封面（文件名含"cover"即可）
└── toc.png        # 目录（文件名含"toc"即可）
```

### 4. 一键生成

```bash
# 推荐：直接生成合并PDF（含封面目录 + 21天教材 + 单词图片）
python batch_generate.py --direct-pdf --ai --force
```

### 5. 启动GUI桌面应用

```bash
# 启动桌面应用（PyWebView无边框窗口 + 后端API服务）
python -m GUI.main

# 浏览器模式下也可直接启动服务
python -c "from GUI.server import Server; Server().run()"
```

#### GUI四大模块

| 模块 | 功能 |
|------|------|
| **枢纽(Hub)** | 21天网格可视化（点击查看预览）、幻彩引擎按钮、AI/Force开关、双滑块Day范围、工作流6节点动画、实时进度条、验证状态灯、输出日志 |
| **资产(Assets)** | DOCX源文件列表、封面目录预览、拖拽上传、文件上传 |
| **视界(Vision)** | 图片库统计（总数/已覆盖/缺失）、按天筛选、图片网格展示、一键生成全部图片 |
| **中枢(Core)** | API密钥管理（QingHang/DashScope/MIMO）、密钥测试、.env配置编辑器、系统信息 |

#### GUI可视化特性

- **21天网格**：点击任意天数，右侧面板实时显示该天的解析内容预览（标题、目标、词汇样本、口语表达层级、内容长度条）
- **统计仪表盘**：Cached Days / Total Modules / AI Images / Output PDF 四项指标
- **工作流画布**：DOCX → Parse → Images → Layout → PDF → Merge 六节点，激活时粒子特效
- **验证状态**：10个模块维度的验证灯（绿=已缓存，灰=缺失）
- **活动日志面板**：侧边栏实时日志 + 主日志终端双通道
- **电子科幻美学**：深空黑底色、虹彩渐变、Canvas粒子系统、脉冲发光动效

## 命令行参数

### batch_generate.py

```
选项:
  --start, -s     起始Day号 (默认: 1)
  --end, -e       结束Day号 (默认: 21)
  --day, -d       生成单个Day号
  --force, -f     强制重新解析（忽略缓存）
  --direct-pdf    直接从HTML生成合并PDF（推荐）
  --html-only     只生成HTML文件，不生成PDF
  --no-images     不生成单词配图
  --no-audio      跳过音频生成
  --ai            使用AI智能解析

示例:
  python batch_generate.py --direct-pdf --force             # 完整重新生成（合并PDF）
  python batch_generate.py --day 1 --force                  # 单天生成（HTML+PDF+图片+音频）
  python batch_generate.py --start 1 --end 5 --force        # 生成指定范围
  python batch_generate.py --day 12 --html-only             # 只生成HTML
  python batch_generate.py --direct-pdf --ai --force        # AI解析+完整重新生成
```

### 音频生成

```bash
# 生成单天全部模块（Reading + Listening + Roleplay + Speech）
python generate_audio.py --day 1

# 生成指定模块
python generate_audio.py --day 1 --module reading speech

# 批量生成（全部21天）
python generate_audio.py --start 1 --end 21

# 验证已有音频
python generate_audio.py --verify --day 1
python generate_audio.py --verify-all

# 强制重新生成（忽略已有文件）
python generate_audio.py --day 1 --force
```

### 单词配图

```bash
python generate_images.py --scan        # 扫描占位图
python generate_images.py --replace     # 替换所有占位图为真实图片
python generate_images.py --day 1       # 生成单天图片
python generate_images.py --start 1 --end 21  # 生成所有图片
```

### 音频上传 + 二维码

```bash
# 完整流程：上传音频到OSS → 生成播放页 → 生成二维码
python upload_audio.py --start 1 --end 21

# 单天上传
python upload_audio.py --day 1

# 重新生成并上传播放页（修复Content-Type等问题）
python upload_audio.py --reindex

# 只上传音频（不生成二维码）
python upload_audio.py --upload-only

# 只生成二维码
python upload_audio.py --qrcode-only
```

### 内容验证

```bash
python validate_all_content.py          # 检查21天内容完整性
```

## 目录结构

```
/English
├── covers/                 # ⭐ 用户自定义封面和目录（cover.png + toc.png）
├── .env                    # API密钥配置
├── .cache/                 # 解析缓存（JSON）
├── batch_generate.py       # ⭐ 批量生成主脚本
├── generate_images.py      # ⭐ 单词配图（启航API + 千问API，多模型自动切换）
├── generate_audio.py       # ⭐ 音频生成（edge-tts，JennyNeural + GuyNeural）
├── upload_audio.py         # ⭐ 音频上传OSS + 二维码生成
├── merge_pdf.py            # ⭐ PDF合并（HTML→PDF，含封面目录+二维码）
├── validate_all_content.py # 内容验证脚本
├── src/
│   ├── docx_parser.py      # DOCX解析器（支持Layer 1/2/3）
│   ├── ai_parser.py        # AI智能解析器（mimo-v2.5）
│   ├── auto_layout.py      # 自动排版算法
│   └── cloud_storage.py    # ⭐ 阿里云OSS存储
├── templates/
│   ├── day_pdf_replica.html # A4竖版PDF模板
│   └── audio_index.html    # ⭐ H5音频播放页模板
├── GUI/                    # ⭐ GUI桌面应用（电子科幻美学）
│   ├── __init__.py
│   ├── __main__.py         # python -m GUI 入口
│   ├── main.py             # GUI入口（PyWebView / 浏览器）
│   ├── server.py           # HTTP API + WebSocket服务
│   ├── process_manager.py  # 子进程管理器
│   ├── file_watcher.py     # 文件变化监控
│   └── static/             # 前端静态资源
│       ├── index.html      # 主框架页面
│       ├── css/            # 设计系统 + 组件 + 布局 + 动效
│       └── js/             # 应用逻辑 + 粒子系统 + 工作流画布
├── output/
│   ├── html/               # 生成的HTML文件（day1.html ~ day21.html）
│   ├── pdf/                # 逐天独立PDF（day1.pdf ~ day21.pdf，含单词图片）
│   ├── images/             # 单词配图（day1/ ~ day21/）
│   ├── audio/              # ⭐ 音频文件（day1/ ~ day21/，每天4个MP3 + manifest）
│   │   ├── day1/
│   │   │   ├── day1_m6_reading_material.mp3
│   │   │   ├── day1_m7_listening_material.mp3
│   │   │   ├── day1_m8_roleplay.mp3
│   │   │   ├── day1_m9_speech_framework.mp3
│   │   │   └── day1_audio_manifest.json
│   │   └── ...
│   ├── player/             # ⭐ H5音频播放页（上传到OSS后公网可访问）
│   │   └── index.html      # 21天音频列表页
│   ├── qrcode/             # ⭐ 二维码（嵌入PDF目录页）
│   │   └── textbook_audio.png
│   └── complete_textbook.pdf  # 最终合并PDF（封面+目录+二维码+21天）
└── 示例/郑豪风定制材料/
    └── 教材文本/           # Day 1 ~ Day 21 原始DOCX
```

## 10个标准模块

| 序号 | 模块 | 字段名 | 说明 |
|------|------|--------|------|
| 1 | Teaching Objectives | objectives | 教学目标 |
| 2 | Timeline & Activities | timelines | 时间轴与活动 |
| 3 | Real-Scene Vocabulary | vocabularies | 场景单词（带AI配图） |
| 4 | Vocabulary Extension | extended_vocabularies | 延展词汇（带AI配图） |
| 5 | Spoken English Expressions | expressions | 口语表达（L1/L2/L3） |
| 6 | Reading Material | reading_material | 阅读材料（音频：JennyNeural女声） |
| 7 | Listening Material | listening_material | 听力材料（音频：对话分段合并） |
| 8 | Roleplay | roleplay_scenario | 角色扮演（音频：JennyNeural女声） |
| 9 | Speech Framework | speech_framework | 演讲框架（音频：GuyNeural男声） |
| 10 | Daily Self-Test | daily_test | 每日自测 |

> **OSS在线访问**：音频文件已上传至阿里云OSS，公网可访问。
> 播放页：`https://jkenglishbook.oss-cn-beijing.aliyuncs.com/audio/index.html`
> 音频路径：`audio/day{N}/day{N}_m{M}_{name}.mp3`

## 口语表达格式

系统支持三种层级的口语表达：

- **Layer 1**（基础陈述）：句型结构 + 例句
- **Layer 2**（日常互动）：问句 + Agree/Reject/Discuss/Advance 四种回答 + 额外例子
- **Layer 3**（高级逻辑）：问句 + Agree/Neutral/Disagree/Suggest 差异化回答 + 额外例子

## 单词配图（多模型自动切换）

使用启航API + 千问API，按优先级自动切换模型，额度不足自动跳过：

| 优先级 | 模型 | 尺寸 | API | 说明 |
|--------|------|------|-----|------|
| 1 | seedream-5 | 1024×1024 | 启航API (OpenAI兼容) | **推荐**，启航自研高质量模型 |
| 2 | qwen-image-2.0-pro | 512×512 | 千问 MultiModalConversation | 备选 |
| 3 | qwen-image-2.0-pro-2026-03-03 | 512×512 | 千问 MultiModalConversation | 备选 |
| 4 | qwen-image-2.0-2026-03-03 | 512×512 | 千问 MultiModalConversation | 备选 |
| 5 | wan2.7-image-pro | 1024×1024 | 千问 MultiModalConversation | 备选 |
| 6 | wan2.7-image | 1024×1024 | 千问 MultiModalConversation | 备选 |
| 7 | qwen-image-2.0 | 512×512 | 千问 MultiModalConversation | 备选 |

- **启航API**: `https://api.qhaigc.net/v1`，OpenAI兼容接口，注册即送免费额度
- **千问API**: `https://dashscope.aliyuncs.com/api/v1`，DashScope SDK

## PDF输出结构

```
complete_textbook.pdf          # 完整合并PDF（封面+目录+21天）
├── covers/cover.png           # 封面（用户自定义）
├── covers/toc.png             # 目录（用户自定义）
├── Day 1 (8页A4)
│   ├── Page 1: 封面页
│   ├── Page 2: 教学目标 + 时间轴
│   ├── Page 3: 核心词汇 + 延展词汇（带AI配图）
│   ├── Page 4: 口语表达 Layer 1（句型+例句）
│   ├── Page 5: 口语表达 Layer 2/3（问句+4种回答+额外例子）
│   ├── Page 6: 阅读 + 听力（聊天气泡）
│   ├── Page 7: 角色扮演 + 演讲（中英文分离+演讲技巧Tips）
│   └── Page 8: 每日自测 + 评分标准
├── Day 2 ~ Day 21 ...

output/pdf/day1.pdf ~ day21.pdf  # 逐天独立PDF（含单词图片）
```

## 音频输出结构

```
output/audio/
├── day1/
│   ├── day1_m6_reading_material.mp3    # Module 6 阅读材料（JennyNeural女声，~16s）
│   ├── day1_m7_listening_material.mp3  # Module 7 听力材料（对话分段合并，~12s）
│   ├── day1_m8_roleplay.mp3            # Module 8 角色扮演（JennyNeural女声，~13s）
│   ├── day1_m9_speech_framework.mp3    # Module 9 演讲框架（GuyNeural男声，~20s）
│   └── day1_audio_manifest.json        # 验证清单（含时长、大小、状态）
├── day2/
│   └── ...
└── day21/
    └── ...

命名规则: day{N}_m{ModuleNumber}_{ModuleName}.mp3
  day1_m6_reading_material.mp3    → Module 6, JennyNeural (女声)
  day1_m7_listening_material.mp3  → Module 7, JennyNeural (女声, 多段合并)
  day1_m8_roleplay.mp3            → Module 8, JennyNeural (女声)
  day1_m9_speech_framework.mp3    → Module 9, GuyNeural (男声)
```

## 阿里云OSS配置详情

### Bucket配置

| 配置项 | 值 |
|--------|-----|
| Bucket名称 | jkenglishbook |
| 地域 | 华北2（北京） |
| Endpoint | oss-cn-beijing.aliyuncs.com |
| 外网域名 | https://jkenglishbook.oss-cn-beijing.aliyuncs.com |
| 访问权限 | 公共读 |
| RAM子用户 | jackenglishstudio（API调用访问） |
| RAM策略 | AliyunOSSFullAccess + Bucket Policy完全控制 |

### 必需配置

1. **公共读权限**：Bucket → 权限管理 → 读写权限 → 公共读
2. **CORS跨域**：Bucket → 权限管理 → 跨域设置 → 来源 `*`，方法 `GET`，Header `*`
3. **Content-Type**：上传HTML文件时必须设置 `text/html; charset=utf-8`（代码已处理）
4. **RAM用户授权**：RAM用户 → 认证管理 → 开启API调用访问

### 访问URL

```
播放页: https://jkenglishbook.oss-cn-beijing.aliyuncs.com/audio/index.html
音频示例: https://jkenglishbook.oss-cn-beijing.aliyuncs.com/audio/day1/day1_m6_reading_material.mp3
```

## 常见问题

**Q: 如何更换封面目录？**
A: 替换 `covers/` 目录下的图片文件，重新运行 `python batch_generate.py --direct-pdf --force`

**Q: 图片生成失败怎么办？**
A: 检查 `.env` 中的 `QH_API_KEY`（启航API）或 `DASHSCOPE_API_KEY`（千问API）。额度不足时系统自动切换下一个模型，全部失败才用占位图。

**Q: 如何重新生成所有内容？**
A: `python batch_generate.py --direct-pdf --ai --force`

**Q: 如何生成音频？**
A: `python generate_audio.py --day 1` 生成单天音频（Reading + Listening + Roleplay + Speech），`--start 1 --end 21` 批量生成

**Q: 某天内容解析不完整？**
A: 运行 `python validate_all_content.py` 检查，用 `--ai` 模式重新解析

**Q: 口语表达为空？**
A: 系统已支持 Layer 1/2/3 格式。删除 `.cache/` 后重新解析即可

**Q: 内容溢出页面怎么办？**
A: 模板已优化中文字体大小和间距。如仍有问题，检查 `templates/day_pdf_replica.html` 中的 CSS 变量

**Q: 如何只生成某天的PDF？**
A: `python batch_generate.py --day 12 --force` 生成单天HTML+PDF+图片

**Q: OSS上传后HTML文件被浏览器下载而非在线显示？**
A: 可能原因：① Bucket存在全局默认 `Content-Disposition: attachment` 响应头设置；② 文件上传时未设置正确的Content-Type。解决方案：① 在OSS控制台修改：Bucket → 基础设置 → 找到「读请求头」或「Response Headers」→ 删除或修改 `Content-Disposition` 规则；② 确保代码中HTML文件上传时设置 `Content-Type: text/html; charset=utf-8`（`cloud_storage.py`已处理）；③ 重新上传文件。

**Q: RAM用户无法上传文件到OSS？**
A: 需要同时满足：① RAM用户开启「API调用访问」；② RAM用户有 `AliyunOSSFullAccess` 系统策略；③ Bucket Policy中添加RAM用户完全控制权限。注意Bucket ACL设为「私有」后，需通过Bucket Policy授权RAM用户访问。

## 更新日志

### v5.4 (2026-05-31)
- **音频二维码方案**：整本教材一个二维码，扫码进入21天音频列表页面
- **阿里云OSS配置**：北京区域，Bucket名 `jkenglishbook`，RAM子用户 `jackenglishstudio`
- **OSS访问权限**：公共读，Content-Type正确设置（text/html; charset=utf-8）
- **Content-Type修复**：OSS全局默认Content-Disposition导致HTML下载问题，通过正确设置Metadata解决
- **CORS跨域配置**：允许 `*` 来源GET请求，支持音频播放
- **完整工作流**：生成音频 → 上传OSS → 生成播放页 → 生成二维码 → 嵌入PDF目录页

### v5.3 (2026-05-30)
- **新增音频上传模块**：`upload_audio.py`，上传音频到阿里云OSS + 生成二维码
- **新增云存储模块**：`src/cloud_storage.py`，AliyunOSSStorage封装（强制HTTPS，兼容防火墙环境）
- **H5播放页**：`templates/audio_index.html`，21天音频列表移动端页面
- **二维码生成**：嵌入PDF目录页，扫码即可在线听音频
- **PDF集成**：`merge_pdf.py` 支持目录页嵌入二维码
- **OSS部署**：84个MP3文件 + 播放页 + 二维码已上传至阿里云OSS（北京区域）
- **RAM子用户**：`jackenglishstudio` 配置 `AliyunOSSFullAccess` + Bucket Policy完全控制
- **OSS修复**：HTTP被网络环境拦截，`cloud_storage.py` 强制使用HTTPS连接
- **上传命令**：`--reindex` 选项支持单独重新生成并上传播放页

### v5.2 (2026-05-30)
- **新增音频生成模块**：`generate_audio.py`，基于 edge-tts 的 TTS 音频生成
- **4个音频模块**：Reading（JennyNeural女声）、Listening（对话解析+分段合并）、Roleplay（JennyNeural）、Speech（GuyNeural男声）
- **内容提取层**：自动提取英文内容，支持中英混合文本
- **对话解析**：自动识别 A:/B: 等对话格式，分段生成后合并
- **验证机制**：文件存在性、大小、MP3格式、时长检查 + manifest清单
- **批量接口**：单天/批量生成、强制重新生成、验证命令
- **容错设计**：TTS重试2次、pydub合并失败时自动降级为二进制拼接

### v5.1 (2026-05-30)
- **GUI可视化增强**：21天网格可视化、点击预览解析内容、统计仪表盘
- **实时预览**：选中天数右侧面板显示词汇样本、口语表达层级、内容长度条
- **图片库视图**：Vision页按天筛选、图片网格、统计卡片
- **资产管理增强**：DOCX列表、封面预览、拖拽上传
- **系统配置**：API密钥测试、.env编辑器、系统信息面板
- **活动日志**：侧边栏实时日志面板

### v5.0 (2026-05-30)
- **新增GUI桌面应用**：PyWebView + HTML/CSS/JS 电子科幻美学界面
- **四大模块**：枢纽(Hub)一键生成、资产(Assets)文件管理、视界(Vision)图库、中枢(Core)配置
- **核心组件**：幻彩引擎按钮、2.5D工作流画布、Canvas粒子系统、双滑块Day范围选择
- **实时通信**：HTTP API + WebSocket 进度推送，子进程JSON日志协议
- **新增依赖**：aiohttp（HTTP服务）、pywebview（桌面窗口）

### v4.3 (2026-05-29)
- **代码清理**：删除14个废弃根目录脚本（app.py, main.py, config.yaml, parse_docx.py, render_a4_pdf.py, generate_cover.py, generate_cover_v3.py, gen_cover_toc.py, generate_final.py, gen_final.py, generate_index.py, fix_all_expressions.py, fix_extra_examples.py, fix_layer3.py）
- **代码清理**：删除src/下12个废弃模块（main.py, main_old.py, parser.py, renderer.py, rendering.py, schema.py, loaders.py, llm.py, generator.py, assets.py, auto_layout_smart.py, student_parser.py）
- **精简依赖**：pyproject.toml 从12个依赖缩减到6个核心依赖
- **精简代码**：auto_layout.py、merge_pdf.py、batch_generate.py 移除废弃函数和遗留代码路径

### v4.2 (2026-05-29)
- **排版优化**：中文字体全面缩小，解决内容溢出A4页面问题
- **演讲框架解析重写**：中英文分离显示，中文用小号灰色字体
- **模板紧凑化**：卡片、模块标题、间距全面压缩，内容更紧凑
- **移除演讲技巧Tips溢出问题**：保留Tips但使用极紧凑样式
- **逐天PDF生成**：支持 `--day N` 生成单天带图片PDF

### v4.1 (2026-05-29)
- **新增启航API图片生成**：接入 `seedream-5` 模型（最高优先级）
- **多API来源**：启航API + 千问API 双通道自动切换
- **修复DOCX解析器**：支持bullet `•` 前缀、多行内容、内联模块标题
- **修复Day 12内容**：完整提取10个模块所有字段
- **兼容性改进**：DashScope SDK 可选安装，无千问API也能使用

### v4.0 (2026-05-29)
- **封面目录改为用户自定义**：放入 `covers/` 目录自动合并
- **移除自动生成封面目录模块**
- **简化工作流**：一键 `--direct-pdf --force` 生成完整教材
- **千问API升级**：接入 qwen-image-2.0-pro + 多模型自动切换
- **修复Layer 3解析**：Day 15-21口语表达完整解析
- **图片全部替换为AI真实图片**：400张单词配图

### v3.5 (2026-05-29)
- 新增智能内容验证系统（validate_all_content.py）
- 新增口语表达修复工具（支持Layer 1/2/3）
- 新增额外例子补充工具
- 修复听力材料提取问题

### v3.4 (2026-05-29)
- 新增优化模式：直接从HTML生成合并PDF
- Playwright调用次数从21次优化到1次

### v3.3 (2026-05-28)
- 新增AI智能解析功能（mimo-v2.5模型）

### v2.0 (2026-05-28)
- 新增千问API单词配图生成
- 缓存机制避免重复生成

### v1.0 (2026-05-26)
- 初始版本

