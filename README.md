# PEMA - 个性化口语教材自动化交付系统

## 项目背景与目标

本项目通过自动化工作流，实现21天个性化口语教材的自动化制作：
- 从DOCX格式教材文本中自动提取内容（10个模块）
- **支持AI智能解析**（mimo-v2.5模型），自动识别模块结构
- A4竖版排版，Playwright渲染为PDF
- **AI自动生成单词配图**（启航API seedream-5）
- **支持Layer 1/2/3三种口语表达格式**
- **TTS音频生成**（edge-tts，JennyNeural女声 + GuyNeural男声，4个模块）
- **阿里云OSS上传** + H5播放页 + 二维码嵌入PDF目录页
- **用户自定义封面**（自行放置）+ 自动目录页生成 + 自动合并为完整教材PDF
- 一键生成：`python batch_generate.py --direct-pdf --ai`

## 技术栈

| 分类 | 技术 |
|------|------|
| 语言 | Python 3.13 |
| 包管理 | uv |
| 排版 | HTML/CSS + Jinja2模板 |
| 渲染 | Playwright（无头浏览器） |
| 文档解析 | python-docx（支持 `Day N` 和 `DN` 两种文件名格式） |
| AI解析 | mimo-v2.5 |
| 图片生成 | **启航API**（seedream-5，纯视觉无文字配图） |
| 音频生成 | **edge-tts**（JennyNeural女声 + GuyNeural男声）+ pydub |
| 云存储 | **阿里云OSS**（oss2 SDK，北京区域，RAM子用户授权，公共读） |
| 二维码 | qrcode + PIL（嵌入PDF目录页底部） |
| 环境配置 | python-dotenv |
| GUI | PyWebView + HTML/CSS/JS v2.0（电子科幻美学 / 深色浅色主题 / 全中文化） |

## 核心工作流

```
输入: Day X_转自DOC.docx (或 D1_转自DOC.docx)
  ↓
[目录页生成] generate_cover.py（仅生成目录页，封面由用户自行放置）
  ↓
[内容解析] src/docx_parser.py / src/ai_parser.py（支持 Day/DN 文件名格式）
  ↓
[单词配图] generate_images.py (启航API seedream-5，纯视觉无文字标注)
  ↓
[音频生成] generate_audio.py (edge-tts JennyNeural + GuyNeural)
  ↓
[音频上传] upload_audio.py → AliyunOSS (北京) + H5播放页 + 二维码
  ↓
[自动排版] src/auto_layout.py → templates/day_pdf_replica.html（单词小写，图文分离）
  ↓
[逐天渲染] Playwright → output/pdf/day1.pdf ~ day21.pdf (含单词图片)
  ↓
[合并PDF] (封面 + 目录[底部含二维码] + 21天)
  ↓
输出: output/complete_textbook.pdf + OSS在线音频 (http://jkenglish.top)
```

## 快速开始

### 1. 环境准备

```bash
uv pip install python-docx jinja2 playwright python-dotenv openai pillow requests
# 可选：千问API（暂未启用，预留）
# uv pip install dashscope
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
QH_API_KEY="your_qh_api_key_here"      # 启航API（seedream-5）

# AI解析
MIMO_API_KEY="your_mimo_api_key"
MIMO_API_BASE="https://token-plan-cn.xiaomimimo.com/v1"

# 阿里云OSS（音频上传）
ALIYUN_OSS_ENDPOINT=oss-cn-beijing.aliyuncs.com
ALIYUN_OSS_BUCKET=jkenglishbook
ALIYUN_OSS_ACCESS_KEY=your_access_key
ALIYUN_OSS_SECRET_KEY=your_secret_key
ALIYUN_OSS_DOMAIN=http://jkenglish.top
```

### 3. 准备封面和目录

将封面图片放入 `covers/{学员名}/` 目录：
```
covers/zhf/
└── cover.png      # 封面（学员自行准备）
```

目录页（toc.png）由系统自动生成，也可手动放置。

```bash
# 自动生成目录页（嵌入音频二维码）
python generate_cover.py --name 郑豪风 --cache-dir .cache/zhf --output covers/zhf
python generate_cover.py --name 阿康 --cache-dir .cache/akang --qrcode output/akang/qrcode/textbook_audio.png
```

### 4. 一键生成

```bash
# 推荐：为指定学员生成（AI解析 + 合并PDF）
python batch_generate.py --student zhf --direct-pdf --ai --force

# 为阿康生成
python batch_generate.py --student akang --direct-pdf --ai --force
```

### 5. 启动GUI桌面应用

```bash
# 启动桌面应用（PyWebView无边框窗口 + 后端API服务）
python -m GUI

# 浏览器模式下也可直接启动服务
python -c "from GUI.server import Server; Server().run()"
```

#### GUI六大模块 (v6.1)

| 模块 | 功能 |
|------|------|
| **枢纽(Hub)** | 21天网格可视化（点击查看预览）、幻彩引擎按钮、AI/Force开关、双滑块Day范围、工作流6节点动画、实时进度条、验证状态灯、输出日志 |
| **资产(Assets)** | DOCX源文件列表、封面目录预览、拖拽上传、文件上传 |
| **视界(Vision)** | 图片库统计（总数/已覆盖/缺失）、按天筛选、图片网格展示、一键生成全部图片 |
| **音频(Audio)** | 21天音频状态总览、一键生成TTS音频、OSS上传、二维码生成与预览、音频验证 |
| **学员(Students)** | 学员列表管理、新增/编辑学员、学员状态统计、一键切换当前学员 |
| **中枢(Core)** | API密钥管理（启航/MIMO/OSS）、密钥测试、.env配置编辑器（明文/密文切换）、智能配置（完整度/状态芯片/缺失提示）、系统信息 |

#### GUI v6.1 新增特性

| 特性 | 说明 |
|------|------|
| **学员管理** | 标题栏学员选择器、学员管理页面、新增/查看学员、一键切换当前学员 |
| **学员卡片** | 显示学员名称、输入/输出目录、缓存/配图/音频统计状态 |
| **自动目录创建** | 新增学员时自动创建示例、封面、缓存、输出目录结构 |
| **主题系统** | 深色/浅色主题一键切换，内联脚本首绘前生效（零闪烁），localStorage持久化，300ms平滑过渡 |
| **全中文化** | 所有界面文本、导航标签、按钮、提示、帮助文档均为中文 |
| **文字效果** | 标题栏虹彩渐变、统计数字发光、导航工具提示、按钮辉光、状态灯脉冲 |
| **窗口控制** | PyWebView `easy_drag=True` 原生OS拖动 + 交互元素 `no-drag`、最小化/最大化/还原（150ms过渡动画）、双击标题栏、关闭淡出、启动自动居中 |
| **性能优化** | 粒子池预分配+swap-and-pop、GET请求去重、AbortController超时、visibilitychange暂停 |
| **智能预览** | 折叠面板展示完整内容（教学目标、核心词汇、延展词汇、口语表达L1/L2/L3、阅读/听力/角色/演讲、每日自测）+ 单词配图缩略图网格，支持展开/折叠 |
| **音频管理** | 新增Audio页面，管理21天音频生成、OSS上传、二维码预览 |
| **配置管理** | .env配置明文/密文切换（敏感字段password遮罩）、智能配置面板（完整度进度条、状态芯片、缺失提示） |
| **操作提示** | 每个页面顶部显示💡操作引导 |
| **帮助文档** | 内嵌帮助弹窗（快速入门、常见问题、快捷键、关于） |

#### GUI可视化特性

- **学员管理**：标题栏学员选择器，学员页面展示学员卡片（名称、目录、统计），支持新增学员并自动创建目录结构
- **21天网格**：点击任意天数，右侧面板实时显示该天的解析内容预览（折叠面板展示完整内容 + 单词配图缩略图网格）
- **统计仪表盘**：已缓存天数 / 模块总数 / AI配图 / 输出PDF 四项指标（数字发光效果）
- **工作流画布**：DOCX → 解析 → 配图 → 排版 → PDF → 合并 六节点，激活时粒子特效+图标辉光
- **验证状态**：10个模块维度的验证灯（教学目标/时间轴/核心词汇/延展词汇/口语表达/阅读材料/听力材料/角色扮演/演讲框架/每日自测），悬浮放大效果
- **活动日志面板**：侧边栏实时日志 + 主日志终端双通道（终端文字辉光）
- **电子科幻美学**：深空黑底色、虹彩渐变、Canvas粒子系统、脉冲发光动效
- **交互动效**：卡片悬浮发光、按钮文字辉光、进度条拖尾、导航工具提示、状态灯脉冲
- **启动动画**：PEMA品牌Splash Screen（虹彩渐变文字+加载进度条）+ 窗口自动居中
- **窗口控制**：PyWebView `easy_drag=True` 原生OS拖动 + Python API桥接层（`api.py` + `window-bridge.js`）实现最小化/最大化/关闭
- **配置管理**：.env明文/密文切换（敏感字段password遮罩）、智能配置（完整度进度条、状态芯片、缺失提示）
- **快捷键**：Ctrl+G 开始生成 / Ctrl+S 保存配置 / Ctrl+H 显示帮助 / Esc 关闭弹窗

## 命令行参数

### 多学员支持

系统支持多学员独立管理，每个学员的输入、输出、缓存完全隔离：

```bash
# 学员路径映射
学员简称      输入目录                    输出目录          缓存目录
zhf          示例/郑豪风定制材料/教材文本    output/zhf       .cache/zhf
akang        示例/阿康/教材文本             output/akang     .cache/akang
{name}       示例/{name}/教材文本           output/{name}    .cache/{name}
```

**使用示例：**
```bash
# 为郑豪风生成教材
python batch_generate.py --student zhf --direct-pdf --ai --force

# 为阿康生成教材
python batch_generate.py --student akang --direct-pdf --ai --force

# 为阿康生成音频
python generate_audio.py --student akang --start 1 --end 21

# 为阿康上传音频
python upload_audio.py --student akang --start 1 --end 21

# 验证阿康的内容
python validate_all_content.py --student akang
```

**目录结构：**
```
output/
├── zhf/                   # 郑豪风的输出
│   ├── html/
│   ├── pdf/
│   ├── images/
│   ├── audio/
│   ├── player/
│   ├── qrcode/
│   └── complete_textbook.pdf
└── akang/                 # 阿康的输出
    ├── html/
    ├── pdf/
    ├── images/
    ├── audio/
    ├── player/
    ├── qrcode/
    └── complete_textbook.pdf

.cache/
├── zhf/                   # 郑豪风的缓存
│   └── day_1_parsed.json
└── akang/                 # 阿康的缓存
    └── day_1_parsed.json

covers/
├── zhf/                   # 郑豪风的封面目录
│   ├── cover.png
│   └── toc.png
└── akang/                 # 阿康的封面目录
    ├── cover.png
    └── toc.png
```

**OSS路径结构：**
```
jkenglishbook.oss-cn-beijing.aliyuncs.com/
└── audio/
    ├── zhf/               # 郑豪风的音频
    │   ├── index.html     # 播放页
    │   └── day1/
    │       └── day1_m6_reading_material.mp3
    └── akang/             # 阿康的音频
        ├── index.html     # 播放页
        └── day1/
            └── day1_m6_reading_material.mp3
```

### batch_generate.py

```
选项:
  --student, -S   学员名称（zhf/akang/...），自动拼接路径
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
  python batch_generate.py --student zhf --direct-pdf --ai --force  # 为郑豪风生成
  python batch_generate.py --student akang --direct-pdf --ai --force # 为阿康生成
  python batch_generate.py --day 1 --force                          # 单天生成
  python batch_generate.py --direct-pdf --ai --force                # 兼容旧模式
```

### render_all_pdfs.py

```
选项:
  --student, -S   学员名称（默认: hoz）
  --start, -s     起始Day号 (默认: 1)
  --end, -e       结束Day号 (默认: 21)

示例:
  python render_all_pdfs.py                              # 为hoz生成全部21天
  python render_all_pdfs.py --student zhf                # 为郑豪风生成
  python render_all_pdfs.py --student akang --start 1 --end 10  # 阿康前10天
  python render_all_pdfs.py --start 11 --end 21          # 仅后11天
```

功能说明:
- Step 1: 从缓存JSON重新生成HTML（更新模板后无需重新解析）
- Step 2: Playwright渲染PDF（含重试机制，默认2次）
- Step 3: 合并封面+目录页（右上角叠加二维码）+ 21天PDF
- Step 4: 添加页码（封面/目录页无页码，内容页从1开始）
- 所有步骤均有异常保护，失败时保留中间文件

### generate_cover.py

```bash
# 为学员生成目录页（封面由用户自行放置）
python generate_cover.py --name 郑豪风 --cache-dir .cache/zhf --output covers/zhf
python generate_cover.py --name 阿康 --cache-dir .cache/akang

# 在目录页底部嵌入音频二维码
python generate_cover.py --name 阿康 --cache-dir .cache/akang --qrcode output/akang/qrcode/textbook_audio.png

# 输出：covers/{name}/toc.png（1080x1920，9:16）
```

### 音频生成

```bash
# 生成单天全部模块（Reading + Listening + Roleplay + Speech）
python generate_audio.py --day 1

# 为指定学员生成音频
python generate_audio.py --student zhf --start 1 --end 21
python generate_audio.py --student akang --start 1 --end 21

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

# 为指定学员生成
python generate_images.py --student zhf --start 1 --end 21
python generate_images.py --student akang --day 5
```

### 音频上传 + 二维码

```bash
# 完整流程：上传音频到OSS → 生成播放页 → 生成二维码
python upload_audio.py --start 1 --end 21

# 为指定学员上传音频
python upload_audio.py --student zhf --start 1 --end 21
python upload_audio.py --student akang --start 1 --end 21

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
python validate_all_content.py --student zhf   # 检查郑豪风的内容
python validate_all_content.py --student akang # 检查阿康的内容
```

## 目录结构

```
/English
├── covers/                 # ⭐ 封面和目录图片（支持按学员分子目录）
├── .env                    # API密钥配置
├── .cache/                 # 解析缓存（JSON）
├── batch_generate.py       # ⭐ 批量生成主脚本
├── generate_cover.py       # ⭐ 目录页生成（封面由用户自行放置）
├── generate_images.py      # ⭐ 单词配图（启航API seedream-5）
├── generate_audio.py       # ⭐ 音频生成（edge-tts，JennyNeural + GuyNeural）
├── upload_audio.py         # ⭐ 音频上传OSS + 二维码生成
├── merge_pdf.py            # ⭐ PDF合并（HTML→PDF，含封面目录+二维码）
├── validate_all_content.py # 内容验证脚本
├── src/
│   ├── docx_parser.py      # DOCX解析器（支持Layer 1/2/3）
│   ├── ai_parser.py        # AI智能解析器（mimo-v2.5）
│   ├── auto_layout.py      # 自动排版算法
│   ├── student_config.py   # ⭐ 学员路径配置（统一管理，避免重复）
│   └── cloud_storage.py    # ⭐ 阿里云OSS存储
├── templates/
│   ├── day_pdf_replica.html # A4竖版PDF模板
│   └── audio_index.html    # ⭐ H5音频播放页模板
├── GUI/                    # ⭐ GUI桌面应用 v6.1（电子科幻美学 / 深色浅色主题 / 全中文化 / 学员管理）
│   ├── __init__.py
│   ├── __main__.py         # python -m GUI 入口
│   ├── main.py             # GUI入口（PyWebView / 浏览器）
│   ├── api.py              # ⭐ PyWebView JS API桥接（窗口控制：拖动/最小化/最大化/关闭）
│   ├── server.py           # HTTP API + WebSocket服务 + 音频API + 学员管理API
│   ├── process_manager.py  # 子进程管理器（含音频生成/上传）
│   ├── file_watcher.py     # 文件变化监控
│   ├── students.json       # ⭐ 学员数据持久化
│   └── static/             # 前端静态资源
│       ├── index.html      # 主框架页面（6模块 + 帮助弹窗 + 启动动画）
│       ├── css/            # 设计系统v6.1 + 组件 + 布局 + 动效
│       └── js/             # 应用逻辑 + 粒子系统 + 工作流画布 + 后端通信 + 窗口桥接
├── output/
│   ├── {学员名}/            # ⭐ 按学员隔离的输出目录
│   │   ├── html/           #   HTML文件（day1.html ~ day21.html）
│   │   ├── pdf/            #   逐天PDF（day1.pdf ~ day21.pdf）
│   │   ├── images/         #   单词配图（day1/ ~ day21/）
│   │   ├── audio/          #   音频文件（每天4个MP3）
│   │   ├── player/         #   H5音频播放页
│   │   ├── qrcode/         #   二维码（嵌入PDF目录页）
│   │   └── complete_textbook.pdf  # 最终合并PDF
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
> 播放页：`http://jkenglish.top/index.html`
> 音频路径：`audio/day{N}/day{N}_m{M}_{name}.mp3`

## 口语表达格式

系统支持三种层级的口语表达：

- **Layer 1**（基础陈述）：句型结构 + 例句
- **Layer 2**（日常互动）：问句 + Agree/Reject/Discuss/Advance 四种回答 + 额外例子
- **Layer 3**（高级逻辑）：问句 + Agree/Neutral/Disagree/Suggest 差异化回答 + 额外例子

## 单词配图

使用启航API seedream-5 自动生成**纯视觉配图**（无文字标注）：

| 模型 | 尺寸 | API | 说明 |
|------|------|-----|------|
| seedream-5 | 1024×1024 | 启航API (OpenAI兼容) | 纯视觉图片，无文字/单词/释义叠加 |

**配图特点：**
- AI 生成的纯视觉插图，不含任何文字、单词或释义标注
- 占位图仅显示首字母圆形图标（无文字背景）
- 模板中单词以**小写**形式显示在图片下方（Jinja2 `|lower` 过滤器）
- 词汇卡片采用图文分离布局（flex column，图片区 + 文字区独立）

- **启航API**: `https://api.qhaigc.net/v1`，OpenAI兼容接口，注册即送免费额度

## PDF输出结构

```
complete_textbook.pdf          # 完整合并PDF（封面+目录+二维码+21天）
├── Page 1: 封面（covers/cover.png）
├── Page 2: 目录（covers/toc.png）
│   └── 底部: 音频二维码 + "扫码听课文音频"
├── Day 1 (8页A4)
│   ├── Page 3: 教学目标 + 时间轴
│   ├── Page 4: 核心词汇 + 延展词汇（纯视觉AI配图，单词小写）
│   ├── Page 5: 口语表达 Layer 1（句型+例句）
│   ├── Page 6: 口语表达 Layer 2/3（问句+4种回答+额外例子）
│   ├── Page 7: 阅读 + 听力（聊天气泡）
│   ├── Page 8: 角色扮演 + 演讲（中英文分离+演讲技巧Tips）
│   └── Page 9: 每日自测 + 评分标准 + 学习目标
├── Day 2 ~ Day 21 ...
└── 总计: 2（封面目录）+ 21×8 = 170 页A4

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
| 自定义域名 | `jkenglish.top`（CNAME绑定，已生效） |
| OSS默认域名 | `jkenglishbook.oss-cn-beijing.aliyuncs.com` |
| 访问权限 | 公共读写 |
| RAM子用户 | `jackenglishstudio`（API调用访问） |
| RAM策略 | `AliyunOSSFullAccess` + Bucket Policy 完全控制 |

### OSS文件结构

```
jkenglish.top/
├── index.html                    ← H5音频播放页（根目录）
└── audio/
    ├── day1/
    │   ├── day1_m6_reading_material.mp3
    │   ├── day1_m7_listening_material.mp3
    │   ├── day1_m8_roleplay.mp3
    │   └── day1_m9_speech_framework.mp3
    ├── day2/
    │   └── ...
    └── day21/
        └── ...
```

### 在线访问

| 资源 | URL |
|------|-----|
| 🔊 播放页 | http://jkenglish.top/index.html |
| 🎵 音频示例 | http://jkenglish.top/audio/day1/day1_m6_reading_material.mp3 |
| 📱 二维码 | 扫码进入播放页，支持21天全部音频 |

### 配置步骤（新Bucket）

1. 创建Bucket → 设置「公共读写」
2. **绑定自定义域名**：Bucket → 域名管理 → 绑定 `jkenglish.top`
3. **DNS CNAME**：域名DNS → CNAME记录 → `jkenglish.top` → `jkenglishbook.oss-cn-beijing.aliyuncs.com`
4. **RAM用户**：创建用户 → 开启API调用访问 → 添加 `AliyunOSSFullAccess` 策略
5. **Bucket Policy**：添加RAM用户完全控制权限（Action: `oss:*`）

## 常见问题

**Q: 如何更换封面？**
A: 替换 `covers/{学员名}/cover.png` 文件，重新运行 `python batch_generate.py --direct-pdf --force`

**Q: 图片生成失败怎么办？**
A: 检查 `.env` 中的 `QH_API_KEY`（启航API）。生成失败时自动使用占位图（纯色+首字母图标），可后续用 `python generate_images.py --replace` 重新生成。

**Q: 单词配图上有文字怎么办？**
A: 配图已更新为纯视觉无文字版本。如需重新生成，使用 `python generate_images.py --day N --force` 强制覆盖旧图片。

**Q: 单词首字母大写怎么改小写？**
A: 模板已默认使用小写显示（`{{ vocab.word | lower }}`）。如需首字母大写，修改 `templates/day_pdf_replica.html` 中的 `|lower` 过滤器。

**Q: 目录页如何添加音频二维码？**
A: 运行 `python generate_cover.py --name 学员名 --cache-dir .cache/学员简称 --qrcode output/学员名/qrcode/textbook_audio.png`，二维码会自动嵌入目录页底部。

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
A: **已解决**：通过绑定自定义域名 `jkenglish.top` 绕过了OSS全局默认的 `Content-Disposition: attachment` 设置。自定义域名访问时不受此限制，HTML文件可正常在线预览。如果使用OSS默认域名仍存在此问题，需在OSS控制台修改 Bucket → 基础设置 → 找到「读请求头」→ 删除 `Content-Disposition` 规则。

**Q: RAM用户无法上传文件到OSS？**
A: 需要同时满足：① RAM用户开启「API调用访问」；② RAM用户有 `AliyunOSSFullAccess` 系统策略；③ Bucket Policy中添加RAM用户完全控制权限。注意Bucket ACL设为「私有」后，需通过Bucket Policy授权RAM用户访问。

## 更新日志

### v6.1 (2026-06-14)
- **GUI学员管理功能**：
  - **标题栏学员选择器**：新增下拉选择框，支持快速切换当前学员
  - **学员管理页面**：新增导航图标"学员"，支持学员列表查看、新增学员
  - **学员卡片展示**：显示学员名称、输入/输出目录、缓存/配图/音频统计
  - **自动创建目录**：新增学员时自动创建示例、封面、缓存、输出目录结构
  - **学员数据持久化**：学员信息保存在 `GUI/students.json` 文件
- **后端API扩展**：
  - `GET /api/students` - 获取学员列表（含统计信息）
  - `POST /api/students` - 新增学员
  - `PUT /api/students/{id}` - 更新学员信息
  - `DELETE /api/students/{id}` - 删除学员
- **前端样式**：
  - 新增学员选择器样式（`.student-selector`、`.student-dropdown`）
  - 新增学员卡片样式（`.student-card`、`.student-avatar`、`.student-stats`）
  - 导航栏新增"学员"图标

### v6.0 (2026-06-14)
- **render_all_pdfs.py 全面重构**（基于代码审查报告，6大类问题系统性修复）：
  - **异常处理**：JSON加载、字典键访问、Jinja2渲染、HTML/PDF写入、PIL图片处理、PdfMerger写入等全部关键路径添加 try-except 保护，单点故障不再中断整个流程
  - **资源管理**：PIL Image 对象使用 finally 关闭、BytesIO 缓冲区及时释放、Playwright browser 在 finally 中关闭、PdfMerger 在 finally 中关闭、临时文件 (_cover.pdf/_toc.pdf/_merged_temp.pdf) 成功后自动清理
  - **去除伪异步**：`async render_all()` 改为同步 `render_all()`，Playwright 从 `async_playwright` 改为 `sync_playwright`，移除 `asyncio.run()`，消除不必要的异步复杂度
  - **输入校验**：新增 `--student`/`--start`/`--end` CLI 参数（替代硬编码学员名）、目录可写性验证、JSON 结构完整性检查、vocab 字典键安全取值
  - **容错与恢复**：PDF 渲染失败记录到 `failed_days` 列表、Playwright 支持重试机制（`PDF_RENDER_RETRIES=2`）、Step 3/4 失败时保留已渲染 PDF 和合并临时文件、最终输出失败天数汇总
  - **日志与可观测性**：全程使用 `logging` 模块替代 `print()`，带时间戳和日志级别（INFO/WARNING/ERROR）、每步骤耗时统计、最终失败天数汇总报告
- **渲染脚本新增 CLI 参数**：`python render_all_pdfs.py --student hoz --start 1 --end 21`

### v5.9 (2026-06-11)
- **移除封面生成**：`generate_cover.py` 删除封面生成功能（`create_cover`、`generate_ai_background`、`create_fallback_background`），仅保留目录页生成；封面由学员自行准备放在 `covers/{学员名}/cover.png`
- **简化目录页生成**：`generate_covers()` → `generate_toc()`，移除 `--logo` 参数，AI背景生成相关代码全部清理
- **batch_generate.py 清理**：移除 `--cover-job` 和 `--cover-logo` 参数，自动检查 `toc.png` 是否存在来决定是否生成目录页
- **删除冗余文件**：清理测试图片（test_*.png）、旧目录文件（toc_final.md）、旧教程（_tutorial_part1.md）
- **目录页优化**：保持白底正式风格 + 页码 + 音频二维码支持不变
- **新增学员 Hoz**：支持 Hoz 学员教材生成，修复 Day 4/8/13/20 内容不完整问题
- **TOC 中文显示修复**：`_parse_title()` 支持换行分隔格式，中文副标题对比度提升
- **M6/M7 字号优化**：阅读材料和听力材料模块字号缩小至 0.78 倍，防止内容溢出
- **M10 编号修复**：使用 CSS counter 自动编号，移除手动序号前缀

### v5.8 (2026-06-09)
- **单词配图无文字**：AI生成提示词增加 `no text, no words, no letters`，配图为纯视觉插图；占位图移除文字标注，仅保留首字母圆形图标
- **单词小写显示**：模板中 `{{ vocab.word }}` → `{{ vocab.word | lower }}`，所有单词以小写形式展示
- **词汇卡片图文分离**：`.vocab-card-with-image` 改为 flex column 布局，图片区与文字区独立显示，图片高度增至 70px
- **目录页嵌入音频二维码**：`generate_cover.py` 新增 `--qrcode` 参数，`create_toc()` 支持在目录底部嵌入二维码 + "扫码听课文音频"提示
- **DOCX文件名兼容**：解析器正则从 `Day\s*(\d+)` 扩展为 `(?:Day|D)\s*(\d+)`，支持 `D1_转自DOC.docx` 格式
- **学员路径统一管理**：新增 `src/student_config.py`，消除 `docx_parser.py` / `ai_parser.py` / `batch_generate.py` 中的路径映射重复
- **排版参数优化**：`auto_layout.py` 扩大字号范围（13-24px），增加小内容页面的行距和间距填充
- **渲染脚本修复**：`render_all_pdfs.py` 使用 `BatchGenerator.prepare_template_data()` 确保测试题、学习目标等字段正确传递到模板

### v5.7 (2026-06-01)
- **窗口拖动修复**：启用 PyWebView `easy_drag=True` 原生OS拖动（操作系统层面处理，最可靠），移除无效的 CSS `-webkit-app-region: drag` 和 JS `start_drag()` 方案；全局 CSS 规则对所有交互元素（button/input/nav-item/day-cell/toggle等）设 `-webkit-app-region: no-drag`，防止点击按钮时误触发窗口拖动
- **窗口启动居中**：`_get_screen_center()` 三级降级（pywebview.screens → tkinter → 硬编码），`create_window(x=cx, y=cy)` 窗口启动时自动居中
- **默认深色主题**：`<head>` 内联脚本在首次绘制前读取 localStorage 并设置 `data-theme`，ThemeManager 默认值强制为 dark；静态文件添加 `Cache-Control: no-store` 中间件，防止 PyWebView 缓存旧版 CSS/JS
- **智能预览 + 图片**：点击天数后右侧面板显示完整内容预览（教学目标/词汇/口语/阅读/听力/角色/演讲/自测），新增"单词配图"折叠面板展示该天所有 AI 配图缩略图网格；后端 `/api/images/` 新增静态路由
- **预览错误处理**：`loadDayPreview` 改用原生 `fetch` 直接调用（绕过 bridge 包装层），catch 中显示具体错误信息；后端 `api_preview_day` 增加 JSON 解析异常捕获和中文错误提示
- **.env配置明文/密文切换**：中枢(Core)页新增"查看明文"按钮，敏感字段（API Key/Secret）默认 `type=password` 遮罩，切换后显示完整值；后端 `/api/config` 新增 `raw` 字段返回未脱敏值
- **智能配置面板**：`.env配置` 下方新增智能配置模块——配置完整度进度条（绿/黄/红三档）、4个服务状态芯片（启航图片/MIMO解析/OSS上传/OSS密钥）、缺少配置项警告提示
- **API密钥卡片更新**：密钥槽位从3个（启航/千问/MIMO）更新为4个（启航/MIMO/OSS AccessKey/OSS SecretKey），移除已废弃的千问API
- **静态文件防缓存**：aiohttp 中间件为 `/css/` `/js/` `/icons/` 添加 `Cache-Control: no-store, no-cache` 响应头，代码修改后无需重启即可生效

### v5.6 (2026-06-01)
- **精简图片生成**：移除千问API（DashScope）图片生成，仅保留启航API seedream-5
- **清理冗余代码**：删除 `_call_multimodal()`、`_call_image_synthesis()` 方法，简化 `ImageGenerator` 类
- **API密钥精简**：图片生成仅需 `QH_API_KEY`，不再需要 `DASHSCOPE_API_KEY`
- **GUI文字效果**：标题栏虹彩渐变文字、统计数字发光效果、导航工具提示、页面切换动画
- **窗口拖动修复**：`start_drag()` 改为后台线程异步执行，避免 JS API 桥接死锁；标题栏全区域可拖动（含标题文字区域）
- **最大化/还原动画**：切换时内容区域 150ms 淡入淡出过渡 + 关闭按钮 200ms 淡出效果
- **性能优化 — 粒子系统**：对象池预分配（300粒子）、swap-and-pop 替代 splice（O(1)删除）、防抖 resize、visibilitychange 暂停
- **性能优化 — 网络层**：GET 请求 200ms 去重、AbortController 30s 超时、WebSocket 自动重连
- **性能优化 — 渲染**：CSP 安全策略、FOUC 防闪烁、启动等待从 1s 降至 0.6s、CSS 过渡优化
- **交互动效增强**：卡片悬浮发光、按钮文字辉光、状态灯脉冲动画、进度条发光拖尾
- **启动动画**：PEMA品牌Splash Screen（虹彩渐变+加载条）
- **文档更新**：README图片生成章节、FAQ、环境准备、API配置同步更新

### v5.5 (2026-05-31)
- **GUI v2.0 全面升级**：基于设计规范文档完整开发，13个文件更新
- **主题系统**：深色/浅色主题一键切换，CSS变量驱动，localStorage持久化，300ms平滑过渡
- **全中文化**：所有界面文本、导航标签（枢纽/资产/视界/音频/中枢）、按钮、提示、帮助文档
- **音频管理模块（新增）**：Audio页面管理21天音频生成/OSS上传/二维码预览/音频验证
- **智能预览面板**：折叠面板展示完整内容（教学目标/核心词汇/延展词汇/口语表达L1-L3/阅读/听力/角色/演讲/自测），可独立展开/折叠
- **帮助弹窗（新增）**：快速入门/常见问题/快捷键/关于 四个标签页
- **操作提示（新增）**：每个页面顶部💡操作引导
- **快捷键**：Ctrl+G 生成 / Ctrl+S 保存 / Ctrl+H 帮助 / Esc 关闭
- **后端API扩展**：新增5个音频相关端点（/api/audio/status|generate|upload|qrcode|verify）
- **组件库升级**：新增折叠面板、模态框、音频卡片、二维码预览、状态徽章等组件
- **设计系统v2.0**：完整的深色/浅色双主题CSS变量体系，所有组件主题适配
- **文档更新**：README GUI章节更新，pyproject.toml版本升级至v5.5.0

### v5.4 (2026-05-31)
- **自定义域名**：`jkenglish.top` CNAME 绑定阿里云OSS，解决 `Content-Disposition: attachment` 强制下载问题
- **OSS文件结构调整**：播放页 `index.html` 位于根目录，音频文件在 `audio/` 子目录
- **完整音频二维码方案**：整本教材一个二维码 → 扫码进入21天音频列表播放页
- **二维码优化**：纯QR码（无文字），PDF目录页右上角嵌入 + "扫码听音频"文字
- **阿里云OSS部署**：84个MP3文件 + H5播放页 + 二维码全部上传至OSS（北京区域）
- **RAM子用户**：`jackenglishstudio` 配置 `AliyunOSSFullAccess` + Bucket Policy 完全控制
- **OSS修复**：HTTP被网络环境拦截，`cloud_storage.py` 强制使用HTTPS连接
- **上传命令**：`--reindex` 选项支持单独重新生成并上传播放页
- **文档更新**：完整OSS配置指南、域名绑定步骤、FAQ更新

### v5.3 (2026-05-30)
- **新增音频上传模块**：`upload_audio.py`，上传音频到阿里云OSS + 生成二维码
- **新增云存储模块**：`src/cloud_storage.py`，AliyunOSSStorage封装
- **H5播放页**：`templates/audio_index.html`，21天音频列表移动端页面
- **二维码生成**：嵌入PDF目录页，扫码即可在线听音频
- **PDF集成**：`merge_pdf.py` 支持目录页嵌入二维码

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
- **五大模块**：枢纽(Hub)一键生成、资产(Assets)文件管理、视界(Vision)图库、音频(Audio)管理、中枢(Core)配置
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

