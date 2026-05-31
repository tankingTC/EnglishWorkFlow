# PEMA GUI 设计规范与架构文档

> **版本**: v2.0 | **日期**: 2026-05-31 | **状态**: 开发中

---

## 1. 设计总览

### 1.1 设计愿景

将 PEMA 命令行工具包装为一个具有**电子科幻 (Electronic Sci-Fi)** 美学的桌面应用：

- **双主题支持**：深色/浅色主题一键切换，CSS变量驱动
- **全中文化**：所有界面文本、提示、引导均为中文
- **智能预览**：折叠面板展示完整内容，支持展开/折叠
- **数据流可视化**：工作流以节点式管线呈现，执行时产生粒子流光动效
- **零门槛操作**：复杂的命令行参数被压缩为一个引擎按钮 + 几个拨杆

### 1.2 目标用户画像

| 维度 | 描述 |
|------|------|
| 身份 | 口语教材教研人员、运营人员 |
| 技术水平 | 非开发人员，不熟悉命令行 |
| 使用场景 | 每周生成 1-2 套定制教材 |
| 核心诉求 | 一键生成、拖拽管理文件、可视化进度 |
| 语言偏好 | 中文界面，详细引导提示 |

### 1.3 设计原则

```
  PEMA GUI 三大设计原则
  ① Glanceable — 一眼获取状态
  ② Direct Manipulation — 直接操作，无确认弹窗
  ③ Progressive Disclosure — 渐进式展开复杂参数
```

### 1.4 v2.0 新增特性

| 特性 | 说明 |
|------|------|
| **主题系统** | 深色/浅色主题切换，localStorage记住选择 |
| **中文化** | 所有界面文本、提示、帮助文档改为中文 |
| **智能预览** | 折叠面板展示完整内容（目标、时间轴、词汇、口语表达、阅读、听力、角色扮演、演讲、自测） |
| **音频管理** | 新增Audio页面，管理21天音频生成、OSS上传、二维码 |
| **操作提示** | 每个页面顶部显示操作引导 |
| **帮助文档** | 内嵌帮助弹窗（快速入门、常见问题、快捷键、关于） |

---

## 2. 视觉设计语言

### 2.1 色彩系统

#### 深色主题（默认）

**背景层**

| 名称 | 色值 | 用途 |
|------|------|------|
| 深空黑 | #0B0C10 | 主背景 |
| 暗灰蓝 | #1A1B2E | 卡片/面板背景 |
| 石墨灰 | #252640 | 悬浮元素背景 |
| 输入框背景 | #0D0E14 | 输入框、终端 |

**文本层**

| 名称 | 色值 | 用途 |
|------|------|------|
| 主文本 | #E0E0F0 | 标题、重要信息 |
| 次文本 | #B0B0C0 | 正文、卡片标题 |
| 辅助文本 | #808090 | 说明文字、标签 |
| 弱文本 | #505060 | 占位符、次要信息 |

**边框层**

| 名称 | 色值 | 用途 |
|------|------|------|
| 主边框 | #252640 | 卡片、分隔线 |
| 悬浮边框 | #6C63FF | 悬浮态、激活态 |
| 禁用边框 | #3A3B50 | 禁用态 |

#### 浅色主题

**背景层**

| 名称 | 色值 | 用途 |
|------|------|------|
| 主背景 | #F5F7FA | 页面背景 |
| 卡片背景 | #FFFFFF | 卡片、面板 |
| 悬浮背景 | #EEF0F4 | 悬浮元素 |
| 输入框背景 | #F8F9FC | 输入框 |

**文本层**

| 名称 | 色值 | 用途 |
|------|------|------|
| 主文本 | #1A1B2E | 标题、重要信息 |
| 次文本 | #4A4B60 | 正文、卡片标题 |
| 辅助文本 | #808090 | 说明文字、标签 |
| 弱文本 | #A0A0B0 | 占位符、次要信息 |

**边框层**

| 名称 | 色值 | 用途 |
|------|------|------|
| 主边框 | #E0E2E8 | 卡片、分隔线 |
| 悬浮边框 | #6C63FF | 悬浮态、激活态 |
| 禁用边框 | #D0D2D8 | 禁用态 |

**阴影**

| 名称 | 值 | 用途 |
|------|-----|------|
| 小阴影 | 0 2px 8px rgba(0,0,0,0.08) | 卡片悬浮 |
| 中阴影 | 0 4px 16px rgba(0,0,0,0.12) | 弹窗 |
| 大阴影 | 0 8px 32px rgba(0,0,0,0.16) | 模态框 |

**蝶彩/幻彩流光点缀层** — 用于按钮、进度、激活态（两个主题通用）

| 名称 | 色值 | 用途 |
|------|------|------|
| 幻彩蓝紫 | #6C63FF -> #FF6584 | 主交互色 |
| 极光青 | #00F5D4 | 成功/在线态 |
| 全息粉 | #FF6584 | 警告/删除态 |
| 数据金 | #FFD700 | 高亮/重要标记 |

**功能语义色**

| 状态 | 色值 | 场景 |
|------|------|------|
| 成功/完成 | #00F5D4 | 节点完成、验证通过 |
| 运行中 | #6C63FF | 进度环、粒子流 |
| 警告 | #FFD700 | API 降级、部分内容缺失 |
| 错误 | #FF4444 | 生成失败、API 不可用 |
| 禁用/离线 | #3A3B50 | 未配置、不可用状态 |

**渐变定义**

```css
--gradient-iridescent: linear-gradient(135deg, #6C63FF 0%, #FF6584 50%, #00F5D4 100%);
--gradient-glow: radial-gradient(circle, rgba(108,99,255,0.3) 0%, transparent 70%);
--gradient-border: linear-gradient(135deg, rgba(108,99,255,0.4), rgba(255,101,132,0.1));
```

### 2.2 字体规范

**字体栈**
- 中文主字体: "Microsoft YaHei UI", "PingFang SC", sans-serif
- 英文/数字: "JetBrains Mono", "Fira Code", "Consolas", monospace
- 图标字体: 自定义 SVG 图标集 (inline)

**字号层级**

| 层级 | 用途 | 字号 | 字重 | 颜色 |
|------|------|------|------|------|
| H1 | 窗口标题 | 18px | Bold | var(--text-primary) |
| H2 | 模块标题 | 15px | SemiBold | var(--text-primary) |
| H3 | 卡片标题 | 13px | Medium | var(--text-secondary) |
| Body | 正文 | 12px | Regular | var(--text-muted) |
| Caption | 辅助说明 | 10px | Regular | var(--text-muted) |
| Mono | 终端/日志 | 11px | Regular | #00F5D4 |

### 2.3 图标系统

采用 **Phosphor Icons** 或 **Lucide Icons** 风格（线性、等宽笔画），以 SVG inline 方式嵌入。

| 模块 | 图标 | 对应 | 中文名 |
|------|------|------|--------|
| 枢纽 Hub | 六边形/房屋 | Home/Hub | 枢纽 |
| 资产 Assets | 菱形/文件柜 | Archive/Box | 资产 |
| 视界 Vision | 同心圆/眼睛 | Eye/View | 视界 |
| 音频 Audio | 音符/耳机 | Music/Headphones | 音频 |
| 中枢 Core | 齿轮 | Settings/Gear | 中枢 |

图标规格：导航栏 24x24px / 按钮内 16x16px / 状态 12x12px，stroke-width: 1.5px

### 2.4 圆角与间距

**圆角体系**
- 无圆角 0px — 分隔线
- 微圆角 4px — 输入框、小按钮
- 标准圆角 8px — 卡片、面板
- 大圆角 12px — 模块容器
- 全圆角 9999px — 标签、状态灯

**间距体系** (基于 4px 网格): xs=4px / sm=8px / md=12px / lg=16px / xl=24px / 2xl=32px

---

## 3. 界面整体布局

### 3.1 窗口规格

| 配置项 | 值 |
|--------|-----|
| 模式 | 无边框窗口 (Frameless) + 自定义标题栏 |
| 最小尺寸 | 1200 x 750 px |
| 默认尺寸 | 1440 x 900 px |
| 最大尺寸 | 1920 x 1080 px (全屏) |
| 材质效果 | 亚克力/云母 (Mica) — Windows 11 专用 |
| 标题栏 | 自定义，含帮助/主题切换/最小化/最大化/关闭按钮 |
| DPI 适配 | 支持 100%/125%/150% 缩放 |

### 3.2 三大区域划分

```
+--------------------------------------------------------------------+
|  [自定义标题栏]  PEMA口语教材系统    [?] [🌙] [─] [□] [x]        |
+------+-------------------------------------------+------------------+
|      |                                           |                  |
|  N   |        操作提示区域                       |                  |
|  A   |  💡 点击任意天数可预览详细内容...         |                  |
|  V   |                                           |                  |
|      |        C  中  央  工  作  区               |   控  制  面  板  |
|  I   |        (Main Canvas)                      |   或              |
|  S   |                                           |   终  端  流       |
|      |                                           |                  |
|  O   |                                           |   (默认折叠)      |
|  N   |                                           |                  |
|      |                                           |                  |
|  B   |                                           |                  |
|  A   |                                           |                  |
|  R   |                                           |                  |
|      |                                           |                  |
+------+-------------------------------------------+------------------+

区域尺寸:
  导航岛 (NAV):   64px 固定宽度
  工作区 (MAIN):  flex: 1 (自适应)
  控制面板 (C/L): 320px 展开 / 0px 折叠
```

### 3.3 标题栏详细布局

```
+--------------------------------------------------------------------+
|  PEMA口语教材系统                              [?] [🌙] [─] [□] [x]|
+--------------------------------------------------------------------+

左侧:
  - 应用名称: "PEMA口语教材系统"，13px SemiBold，var(--text-primary)

右侧（从左到右）:
  - 帮助按钮 [?]: 32x32px，点击打开帮助弹窗
  - 主题切换 [🌙]: 32x32px，点击切换深色/浅色主题
  - 最小化 [-]: 28x28px
  - 最大化 [□]: 28x28px
  - 关闭 [x]: 28x28px，悬浮变红
```

### 3.4 导航岛详细布局

```
+----------+
|          |  <- 顶部留白 20px
|  枢纽    |  <- 48x48 图标容器，选中态有幻彩光晕
|          |
|  资产    |  <- 资产
|          |
|  视界    |  <- 视界
|          |
|  音频    |  <- 音频 (新增)
|          |
|          |  <- 中间 flex 空白
|          |
|  ------  |  <- 分隔线
|  窗口控制|  <- 底部: 窗口控制
|          |
+----------+

宽度: 64px
背景: #0D0E14 (比主背景略深) / 浅色主题: #FFFFFF
选中态: 图标变为幻彩渐变色 + 外层 8px 模糊光晕
悬浮态: 图标亮度提升 + 内层微光
```

---

## 4. 核心模块详细设计

### 4.0 操作提示区域

**位置**：每个页面顶部，统计卡片下方

**样式**：
```css
.operation-tip {
  background: rgba(108, 99, 255, 0.08);
  border: 1px solid rgba(108, 99, 255, 0.2);
  border-radius: 8px;
  padding: 12px 16px;
  font-size: 12px;
  color: var(--text-secondary);
}
```

**各页面提示内容**：
- 枢纽：💡 点击任意天数可预览详细内容，点击引擎按钮开始生成
- 资产：💡 拖拽DOCX文件到此处上传，支持批量上传
- 视界：💡 点击"生成全部"按钮批量生成单词配图
- 音频：💡 点击"生成全部音频"按钮生成21天音频，点击"上传到OSS"按钮上传到云端
- 中枢：💡 配置API密钥后点击"测试"验证连接

### 4.1 模块一：枢纽 (Hub) — 一键生成

**页面结构**

```
+--------------------------------------------------------------------+
|                                                                      |
|  💡 点击任意天数可预览详细内容，点击引擎按钮开始生成                |
|                                                                      |
|    +------------------------------------------------------------+   |
|    |              [  引  擎  按  钮  ]                          |   |
|    |            (幻彩呼吸灯圆形按钮 120x120)                    |   |
|    +------------------------------------------------------------+   |
|    |                                                            |   |
|    |    [AI解析]--O  [强制重写]--O                              |   |
|    |                                                            |   |
|    |    天数范围: [====1==========================21====]       |   |
|    |                                                            |   |
|    +------------------------------------------------------------+   |
|                                                                      |
|    +--- 统计卡片 ------------------------------------------------+   |
|    |  [已缓存天数: 21]  [模块总数: 210]  [AI配图: 400]  [输出PDF] |   |
|    +------------------------------------------------------------+   |
|                                                                      |
|    +--- 21天网格 + 预览面板 -------------------------------------+   |
|    |                                                            |   |
|    |  [1] [2] [3] [4] [5] [6] [7]    |  预览详情              |   |
|    |  [8] [9] [10][11][12][13][14]   |  Day 1: 晨间起居...    |   |
|    |  [15][16][17][18][19][20][21]   |  ▼ 教学目标 (1)        |   |
|    |                                  |  ▼ 时间轴 (3)          |   |
|    |  点击天数预览                    |  ▼ 核心词汇 (10)       |   |
|    |                                  |  ▼ 延展词汇 (8)        |   |
|    |                                  |  ▼ 口语表达 (L1/L2)   |   |
|    |                                  |  ▼ 阅读材料            |   |
|    |                                  |  ▼ 听力材料            |   |
|    |                                  |  ▼ 角色扮演            |   |
|    |                                  |  ▼ 演讲框架            |   |
|    |                                  |  ▼ 每日自测            |   |
|    +------------------------------------------------------------+   |
|                                                                      |
|    +--- 工作流节点画布 + 验证状态 --------------------------------+   |
|    |                                                            |   |
|    |  [DOCX] --> [解析] --> [配图] --> [排版] --> [PDF] --> [合并]|   |
|    |                                                            |   |
|    |  验证状态: ● ● ● ● ● ● ● ● ● ● (10个模块状态灯)          |   |
|    |                                                            |   |
|    +------------------------------------------------------------+   |
|                                                                      |
|    +--- 输出日志 ------------------------------------------------+   |
|    |  [日志终端]                                                |   |
|    +------------------------------------------------------------+   |
|                                                                      |
+--------------------------------------------------------------------+
```

**引擎按钮详细规格**

| 属性 | 值 |
|------|-----|
| 尺寸 | 120x120px 圆形 |
| 常态 | 边框 2px 幻彩渐变，内部 var(--bg-card) 填充，中央播放图标 + 微型进度环 |
| 悬浮态 | 外层 20px 模糊光晕，内部粒子向外扩散 |
| 按下态 | 缩放 0.95 |
| 执行态 | 图标变为停止图标，进度环以幻彩渐变填充，外层光晕随进度增强 |
| 完成态 | 图标变为勾号，光晕变为 #00F5D4 (极光青)，3 秒后恢复常态 |

**参数拨杆规格**

| 拨杆 | 图标 | 开色 | 默认 | 中文标签 |
|------|------|------|------|----------|
| AI 解析 | 闪电 | #6C63FF (蓝紫) + 内发光 | ON | AI解析 |
| 强制重写 | 警告 | #FF6584 (全息粉) + 警告闪烁 | OFF | 强制重写 |

**Day 范围滑块**: 双滑块游标卡尺，轨道 4px var(--border-primary)，选中段幻彩渐变，滑块 16px 圆形 #6C63FF，数值显示 10px JetBrains Mono 浮层，默认 1-21，中文标签"天数范围"

**统计卡片规格**：
- 4列网格，gap 12px
- 背景 var(--bg-card)，边框 1px var(--border-primary)
- 左侧3px色条（accent/success/warn）
- 数值 24px JetBrains Mono Bold
- 标签 10px 大写 var(--text-muted)
- 中文标签：已缓存天数、模块总数、AI配图、输出PDF

**21天网格规格**：
- 7列网格，gap 6px
- 单元格 48x48px，背景 var(--bg-card)
- 状态：未缓存(灰色)、部分缓存(黄色边框)、完整缓存(绿色边框)
- 显示：天数(14px JetBrains Mono) + 模块数(8px)
- 中文提示："点击天数预览"

**智能预览面板规格**：
- 右侧固定面板，min-width 280px
- 标题："预览详情" + Day标签
- 内容：折叠面板列表，默认展开前3个模块
- 每个模块可独立展开/折叠
- 支持完整内容显示（不是摘要）

### 4.2 模块二：资产 (Assets) — 文件流转中心

**页面结构**

```
+--------------------------------------------------------------------+
|                                                                      |
|  💡 拖拽DOCX文件到此处上传，支持批量上传                            |
|                                                                      |
|    +------------------------------------------------------------+   |
|    |  资产管理                      [刷新] [上传DOCX]           |   |
|    +------------------------------------------------------------+   |
|                                                                      |
|    +--- DOCX源文件 ----------------------------------------------+   |
|    |  DOCX源文件 <21>                                           |   |
|    |  [Day 1_转自DOC.docx]                                      |   |
|    |  [Day 2_转自DOC.docx]                                      |   |
|    |  ...                                                       |   |
|    +------------------------------------------------------------+   |
|                                                                      |
|    +--- 封面目录图片 -------------------------------------------+   |
|    |  封面目录图片 <2>                                          |   |
|    |  [封面C] [目录T]                                           |   |
|    |                                                            |   |
|    |  +--- 拖拽区 --------------------------------------------+ |   |
|    |  |  拖拽封面到此处                                       | |   |
|    |  +--------------------------------------------------------+ |   |
|    +------------------------------------------------------------+   |
|                                                                      |
+--------------------------------------------------------------------+
```

**拖拽区规格**: 最小高度 120px，边框 2px dashed #3A3B50，悬浮态边框渐变幻彩+微粒飘浮，拖入态 solid 幻彩+水波纹，已填充态 solid #00F5D4，中文提示"拖拽封面到此处"

**文件卡片规格**: 140x100px，背景 var(--bg-card)，边框 1px var(--border-primary)，悬浮态边框渐变+上移 2px

### 4.3 模块三：视界 (Vision) — 多模态图库

**页面结构**

```
+--------------------------------------------------------------------+
|                                                                      |
|  💡 点击"生成全部"按钮批量生成单词配图                              |
|                                                                      |
|    +------------------------------------------------------------+   |
|    |  图片库                      [刷新] [生成全部]             |   |
|    +------------------------------------------------------------+   |
|                                                                      |
|    +--- 统计卡片 ------------------------------------------------+   |
|    |  [图片总数: 400]  [已覆盖天数: 21]  [缺失数量: 0]          |   |
|    +------------------------------------------------------------+   |
|                                                                      |
|    +--- 天数筛选 ------------------------------------------------+   |
|    |  [全部] [D1(20)] [D2(20)] [D3(20)] ... [D21(20)]          |   |
|    +------------------------------------------------------------+   |
|                                                                      |
|    +--- 图片网格 ------------------------------------------------+   |
|    |  [img][img][img][img][img]  <- Day 1                       |   |
|    |  alarm clock  stretch  slippers  toothbrush  fridge        |   |
|    |  [img][img][img][img][img]  <- Day 2                       |   |
|    |  ...                                                       |   |
|    +------------------------------------------------------------+   |
|                                                                      |
+--------------------------------------------------------------------+
```

**图片卡片**: 120x120px 正方形，cover-fit，悬浮态顶部显示半透明工具栏 (重新生成/查看Prompt/删除 3个图标按钮)，底部标签: 单词名 10px var(--text-secondary)

### 4.4 模块四：音频 (Audio) — 音频管理（新增）

**页面结构**

```
+--------------------------------------------------------------------+
|                                                                      |
|  💡 点击"生成全部音频"按钮生成21天音频，点击"上传到OSS"按钮上传到云端|
|                                                                      |
|    +--- 统计卡片 ------------------------------------------------+   |
|    |  [已生成音频: 84/84]  [已上传OSS: 84/84]  [OSS状态: 已连接] |   |
|    +------------------------------------------------------------+   |
|                                                                      |
|    +--- 操作按钮 ------------------------------------------------+   |
|    |  [生成全部音频] [上传到OSS] [生成二维码] [验证音频]        |   |
|    +------------------------------------------------------------+   |
|                                                                      |
|    +--- 音频文件列表 -------------------------------------------+   |
|    |                                                            |   |
|    |  Day 1: 晨间起居与物理空间表达                            |   |
|    |  ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐                        |   |
|    |  │ 阅读│ │ 听力│ │ 角色│ │ 演讲│                        |   |
|    |  │ ✓16s│ │ ✓12s│ │ ✓13s│ │ ✓20s│                        |   |
|    |  └─────┘ └─────┘ └─────┘ └─────┘                        |   |
|    |                                                            |   |
|    |  Day 2: 通勤路线与驾驶习惯                                |   |
|    |  ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐                        |   |
|    |  │ 阅读│ │ 听力│ │ 角色│ │ 演讲│                        |   |
|    |  │ ✓18s│ │ ✓15s│ │ ✓14s│ │ ✓22s│                        |   |
|    |  └─────┘ └─────┘ └─────┘ └─────┘                        |   |
|    |                                                            |   |
|    |  ...                                                       |   |
|    +------------------------------------------------------------+   |
|                                                                      |
|    +--- 二维码预览 ----------------------------------------------+   |
|    |                                                            |   |
|    |  ┌─────────────┐  播放页URL：                              |   |
|    |  │ ████████████│  https://jkenglishbook.oss-cn-beijing... |   |
|    |  │ ██       ██ │                                           |   |
|    |  │ ████████████│  [复制链接] [打开播放页] [下载二维码]    |   |
|    |  │   扫码听音频│                                           |   |
|    |  └─────────────┘                                           |   |
|    +------------------------------------------------------------+   |
|                                                                      |
+--------------------------------------------------------------------+
```

**音频卡片规格**：
- 每天一个卡片，背景 var(--bg-card)
- 标题行：Day N + 标题
- 4个模块卡片：阅读/听力/角色/演讲
- 模块卡片状态：存在(绿色✓ + 时长) / 缺失(灰色○ + --)
- 中文标签：阅读材料、听力材料、角色扮演、演讲框架

**二维码预览规格**：
- 150x150px 预览区域
- 显示二维码图片或"暂未生成"占位
- 播放页URL显示区域
- 操作按钮：复制链接、打开播放页、下载二维码

### 4.5 模块五：中枢 (Core) — 环境配置

**页面结构**

```
+--------------------------------------------------------------------+
|                                                                      |
|  💡 配置API密钥后点击"测试"验证连接                                |
|                                                                      |
|    +--- API密钥 ------------------------------------------------+   |
|    |                                                            |   |
|    |  [Q] 启航API (QingHang)                                   |   |
|    |  [••••••••••••••••••••••]  [测试]                          |   |
|    |                                                            |   |
|    |  [D] 千问API (DashScope)                                   |   |
|    |  [••••••••••••••••••••••]  [测试]                          |   |
|    |                                                            |   |
|    |  [M] MIMO解析器                                            |   |
|    |  [••••••••••••••••••••••]  [测试]                          |   |
|    |                                                            |   |
|    +------------------------------------------------------------+   |
|                                                                      |
|    +--- .env配置 ------------------------------------------------+   |
|    |  QH_API_KEY      [••••••••••••••••••••••]                  |   |
|    |  DASHSCOPE_API_KEY [••••••••••••••••••••••]                |   |
|    |  MIMO_API_KEY    [••••••••••••••••••••••]                  |   |
|    |  ...                                                       |   |
|    |  [保存配置]                                                |   |
|    +------------------------------------------------------------+   |
|                                                                      |
|    +--- 系统信息 ------------------------------------------------+   |
|    |  端口: 18520  |  Python: 3.13  |  缓存天数: 21  |  PDF: 1  |   |
|    +------------------------------------------------------------+   |
|                                                                      |
+--------------------------------------------------------------------+
```

**密钥槽规格**: 背景 var(--bg-card)，圆角 8px，输入框背景 var(--bg-input) + JetBrains Mono 字体，测试按钮 32px 圆形 (测试中旋转+幻彩，成功绿+勾，失败红+叉)，状态灯: 绿=已连接/黄=配额低/红=未配置，中文标签：启航API、千问API、MIMO解析器

---

## 5. 组件库规范

### 5.1 按钮体系

**主按钮 (Primary)**: 高度 36px，幻彩渐变背景，12px #FFFFFF SemiBold，圆角 8px，悬浮上移 1px + 外发光，禁用 50% 透明度

**次按钮 (Secondary)**: 高度 32px，transparent 背景，1px solid var(--border-primary) 边框，12px var(--text-secondary)，悬浮边框幻彩+文字变白

**图标按钮 (Icon Only)**: 32x32 或 24x24px，transparent 背景，16/12px var(--text-muted) 图标，悬浮背景 var(--bg-elevated) + 图标变白

### 5.2 拨杆 (Toggle Switch)

轨道: 36x20px 圆角 10px，关=var(--border-primary) / 开=主题色
滑块: 16x16px 圆形，关=var(--text-muted) / 开=#FFFFFF，200ms ease-out 滑动
开态轨道内发光: box-shadow: inset 0 0 6px rgba(color, 0.4)

### 5.3 滑块 (Range Slider)

轨道: 4px 高 var(--border-primary)，选中段幻彩渐变
滑块: 16x16px 圆形，2px 边框主题色 + 白色填充，悬浮 1.2x + 外发光
数值标签: JetBrains Mono 10px，var(--bg-input) 背景，拖动时浮层显示

### 5.4 卡片 (Card)

基础卡片: 背景 var(--bg-card)，边框 1px var(--border-primary)，圆角 8px，内边距 16px
悬浮: 上移 2px + box-shadow: var(--shadow-md)
可交互卡片: 悬浮时边框幻彩渐变 + 点击涟漪效果
高亮卡片: 边框 1px 幻彩渐变 + 5% 主题色背景叠加

### 5.5 折叠面板 (Collapsible Section)（新增）

**规格**：
```css
.collapsible-section {
  margin-bottom: 8px;
}

.collapsible-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background: var(--bg-elevated);
  border-radius: 6px;
  cursor: pointer;
  transition: all 150ms;
}

.collapsible-header:hover {
  background: var(--border-primary);
}

.collapsible-icon {
  font-size: 10px;
  color: var(--text-muted);
  transition: transform 200ms;
}

.collapsible-title {
  font-size: 11px;
  font-weight: 600;
  color: var(--text-secondary);
}

.collapsible-content {
  padding: 12px;
  background: var(--bg-card);
  border: 1px solid var(--border-primary);
  border-top: none;
  border-radius: 0 0 6px 6px;
  animation: slideDown 200ms ease-out;
}
```

**交互**：
- 点击头部展开/折叠内容
- 图标 ▶/▼ 切换
- 展开时显示完整内容
- 默认展开前3个模块

### 5.6 操作提示 (Operation Tip)（新增）

**规格**：
```css
.operation-tip {
  background: rgba(108, 99, 255, 0.08);
  border: 1px solid rgba(108, 99, 255, 0.2);
  border-radius: 8px;
  padding: 12px 16px;
  font-size: 12px;
  color: var(--text-secondary);
}
```

**内容**：以 💡 开头，简短操作引导

### 5.7 帮助弹窗 (Help Modal)（新增）

**规格**：
```css
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.6);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 9999;
}

.modal-content {
  width: 700px;
  max-height: 80vh;
  background: var(--bg-card);
  border-radius: 12px;
  border: 1px solid var(--border-primary);
}
```

**标签页**：
- 快速入门：步骤式指南
- 常见问题：FAQ列表
- 快捷键：快捷键说明
- 关于：版本信息、技术栈

### 5.8 进度环 (Progress Ring)

尺寸: 引擎按钮 120px / 小型 40px / 微型 24px
结构: 3px 外环轨道 var(--border-primary) + 进度弧幻彩渐变 stroke-linecap round
动效: 进度弧 300ms ease-out 更新

### 5.9 进度条 (Progress Bar)

轨道: 4px var(--border-primary) 圆角 2px
填充: 4px 幻彩渐变 圆角 2px，300ms ease-out 宽度更新
发光: 填充条右侧 8px 模糊幻彩光晕 (模拟数据流动)

### 5.10 状态徽章 (Status Badge)（新增）

**规格**：
```css
.badge {
  display: inline-flex;
  align-items: center;
  padding: 2px 8px;
  border-radius: 9999px;
  font-size: 10px;
  font-family: var(--font-mono);
  background: var(--bg-elevated);
  color: var(--text-muted);
}

.badge.green { background: rgba(0,245,212,0.1); color: #00F5D4; }
.badge.red { background: rgba(255,68,68,0.1); color: #FF4444; }
.badge.yellow { background: rgba(255,215,0,0.1); color: #FFD700; }
```

---

## 6. 动效与交互规范

### 6.1 粒子系统

| 参数 | 值 |
|------|-----|
| 触发场景 | 引擎按钮执行态 + 工作流连线执行态 |
| 粒子数量 | 50-100 个 (性能友好) |
| 粒子大小 | 2-4px |
| 粒子颜色 | 幻彩渐变中的随机色 |
| 生命周期 | 1.5-3s |
| 运动方式 | 从当前节点向外扩散 + 轻微随机漂移 |
| 性能控制 | requestAnimationFrame + 对象池复用 |

### 6.2 节点激活序列

```
时序:
  0ms     [DOCX] 边框亮起 + 粒子开始流动
  200ms   连线 1 开始发光, 数据流向 [解析]
  500ms   [解析] 节点亮起, 内部显示旋转加载图标
  ...     每个节点完成后传递到下一个
  完成    所有节点变为绿色勾号

单节点耗时: 500ms - 3000ms (根据实际耗时)
全流程: 理想 15-45s (取决于 Day 数量和 API 响应)
```

### 6.3 拖拽动效

```
拖入响应序列:
  0ms      检测到拖入事件
  50ms     边框虚线变实线 + 幻彩渐变
  100ms    内部产生从中心向外的水波纹
  200ms    水波纹扩散至边缘并消失
  300ms    文件列表以卡片形式逐个弹入 (stagger 50ms)
```

### 6.4 页面切换

导航切换: 交叉淡入淡出 (cross-fade)，200ms，无方向

### 6.5 折叠面板动效

展开: slideDown 200ms ease-out，内容淡入
折叠: slideUp 150ms ease-in，内容淡出
图标旋转: 90度旋转 200ms

### 6.6 主题切换动效

过渡: 所有颜色属性 300ms ease-out
背景: 平滑过渡，无闪烁
文字: 颜色渐变

### 6.7 动效时间常量

```css
--duration-fast:    100ms   /* 按钮点击、hover */
--duration-normal:  200ms   /* 面板展开、页面切换 */
--duration-slow:    400ms   /* 卡片入场、列表加载 */
--duration-xslow:   800ms   /* 粒子效果、复杂动画 */

--ease-standard:    cubic-bezier(0.4, 0, 0.2, 1)
--ease-decelerate:  cubic-bezier(0, 0, 0.2, 1)
--ease-accelerate:  cubic-bezier(0.4, 0, 1, 1)
```

---

## 7. 数据流与后端通信

### 7.1 后端调用架构

```
GUI (PyWebView + HTML/CSS/JS)
  |
  +-- subprocess.Popen() --> batch_generate.py --json-log
  |                             |
  |                             +-- stdout: JSON 格式进度消息
  |                             |   {"type":"progress","node":"parse","day":3,"pct":14.3}
  |                             |   {"type":"log","level":"info","msg":"Day 3 parsed"}
  |                             |   {"type":"error","msg":"API timeout","recoverable":true}
  |                             |   {"type":"done","stats":{"success":21,"failed":0}}
  |                             |
  |                             +-- stderr: 错误日志
  |
  +-- QThread / Worker --> generate_images.py --json-log
  |
  +-- QThread / Worker --> generate_audio.py --json-log
  |
  +-- QThread / Worker --> upload_audio.py --json-log
  |
  +-- QThread / Worker --> validate_all_content.py --json-log
```

### 7.2 进度协议 (JSON 消息类型)

```json
// 进度更新
{"type":"progress","node":"parse|images|audio|layout|render|merge","day":3,"total":21,"pct":14.3,"msg":"Day 3 AI 解析完成"}

// 日志消息
{"type":"log","level":"debug|info|warn|error","msg":"使用缓存: .cache/day_3_parsed.json"}

// 错误消息
{"type":"error","node":"images","code":"API_QUOTA_EXCEEDED","msg":"启航 API 额度不足","recoverable":true}

// 完成消息
{"type":"done","stats":{"total":21,"success":20,"failed":1,"elapsed_sec":180.5,"output_path":"output/complete_textbook.pdf","output_size_mb":182.18}}
```

### 7.3 状态同步

- **轮询**: GUI 每 100ms 读取 stdout buffer，解析 JSON 分发到 UI 组件
- **心跳**: 后端每 2s 输出 heartbeat，GUI 超过 5s 无心跳显示警告
- **进程管理**: Popen 启动 / terminate 终止 (5s 后 kill) / poll 检查状态

### 7.4 错误处理策略

| 错误类型 | GUI 响应 |
|----------|----------|
| API 额度不足 | 自动降级 + 黄色通知条 |
| 网络超时 | 重试 3 次 + 进度环闪烁 |
| DOCX 解析失败 | 跳过该 Day + 红色状态灯 |
| Playwright 崩溃 | 自动重启 + 进度回退 |
| 磁盘空间不足 | 立即停止 + 红色全屏警告 |
| 进程卡死 | 心跳超时 -> 终止 + 重启提示 |

---

## 8. 技术架构

### 8.1 框架选型: PyWebView + HTML/CSS/JS

**推荐方案**: PyWebView (轻量桌面窗口) + 前端 HTML/CSS/JS

| 优势 | 说明 |
|------|------|
| CSS3 原生支持 | 幻彩渐变、backdrop-filter 毛玻璃、box-shadow 发光 |
| Three.js / Particle.js | 轻松实现粒子系统 |
| GSAP | 复杂动效时间线 |
| 前端生态成熟 | 大量 UI 组件库可参考 |
| 安装包小 | ~15MB |
| 后端零修改 | subprocess 调用现有 Python 脚本 |

**架构图**

```
+------------------------------------------------------+
|  PyWebView 窗口 (Native, 无边框)                      |
|  +--------------------------------------------------+ |
|  |  前端 (HTML/CSS/JS)                               | |
|  |  |- index.html (主框架)                           | |
|  |  |- styles/design-system.css                      | |
|  |  |- js/app.js (主逻辑)                            | |
|  |  |- js/particles.js (粒子系统)                    | |
|  |  |- js/backend-bridge.js (后端通信)               | |
|  |  |- js/workflow-canvas.js (2.5D 画布)             | |
|  |  |- js/components.js (UI组件库)                   | |
|  +--------------------------------------------------+ |
|                                                        |
|  +--------------------------------------------------+ |
|  |  后端 (Python)                                    | |
|  |  |- gui/main.py (入口)                            | |
|  |  |- gui/server.py (HTTP API 服务)                 | |
|  |  |- gui/process_manager.py (子进程管理)            | |
|  |  |- gui/file_watcher.py (文件监控)                 | |
|  |  |- 调用现有 batch_generate.py 等脚本              | |
|  +--------------------------------------------------+ |
+------------------------------------------------------+
```

### 8.2 通信架构

前端通过 HTTP API + WebSocket 与后端通信:

| 端点 | 方法 | 说明 |
|------|------|------|
| /api/generate | POST | 启动生成流程 |
| /api/cancel | POST | 取消当前任务 |
| /api/status | GET | 获取当前状态 |
| /api/validate | GET | 触发内容验证 |
| /api/images/status | GET | 获取图片生成状态 |
| /api/images/generate | POST | 启动图片生成 |
| /api/audio/status | GET | 获取音频状态（新增） |
| /api/audio/generate | POST | 启动音频生成（新增） |
| /api/audio/upload | POST | 上传音频到OSS（新增） |
| /api/audio/qrcode | POST | 生成二维码（新增） |
| /api/audio/qrcode-image | GET | 获取二维码图片（新增） |
| /api/config | GET | 读取 .env |
| /api/config | PUT | 写入 .env |
| /api/test-key | POST | 测试 API 连通性 |
| /api/files/upload | POST | 上传文件 |
| /api/files/list | GET | 列出已识别文件 |
| /api/preview/day/{day} | GET | 获取Day预览数据（增强） |
| /api/preview/cache-status | GET | 获取缓存状态 |
| /api/output/status | GET | 获取输出状态 |
| /ws/progress | WebSocket | 实时进度推送 |

**端口策略**: 首选 18520，回退自动检测 18521-18530，冲突自动 fallback

### 8.3 进程管理器伪代码

```python
class ProcessManager:
    def start_generation(self, params):
        cmd = [sys.executable, "batch_generate.py", "--direct-pdf",
               "--start", str(params.start_day), "--end", str(params.end_day),
               "--json-log"]
        if params.use_ai: cmd.append("--ai")
        if params.force: cmd.append("--force")
        if params.no_images: cmd.append("--no-images")

        self.process = subprocess.Popen(cmd, stdout=PIPE, stderr=PIPE, text=True, bufsize=1)
        self.reader_thread = threading.Thread(target=self._read_output)
        self.reader_thread.start()

    def _read_output(self):
        for line in self.process.stdout:
            try:
                msg = json.loads(line.strip())
                self.broadcast(msg)  # 通过 WebSocket 推送到前端
            except json.JSONDecodeError:
                self.broadcast({"type": "log", "level": "info", "msg": line.strip()})
```

---

## 9. 文件结构规划

```
/English
+-- gui/                            # GUI 源码根目录
|   +-- main.py                     # GUI 入口 (PyWebView 启动)
|   +-- server.py                   # 后端 HTTP 服务
|   +-- process_manager.py          # 子进程管理器
|   +-- file_watcher.py             # 文件变化监控
|   |
|   +-- static/                     # 前端静态资源
|   |   +-- index.html              # 主框架页面
|   |   +-- css/
|   |   |   +-- design-system.css   # 设计系统变量 + 基础样式 + 主题
|   |   |   +-- components.css      # 组件样式
|   |   |   +-- layout.css          # 布局样式
|   |   |   +-- animations.css      # 动效定义
|   |   +-- js/
|   |   |   +-- app.js              # 主逻辑 + 路由 + 主题 + 帮助
|   |   |   +-- particles.js        # 粒子系统
|   |   |   +-- backend-bridge.js   # API 调用封装
|   |   |   +-- workflow-canvas.js  # 2.5D 工作流画布
|   |   |   +-- components.js       # UI 组件库
|   |   +-- icons/                  # SVG 图标集
|   |
|   +-- tests/                      # GUI 测试
|       +-- test_server.py
|       +-- test_process_manager.py
|
+-- batch_generate.py               # (现有) 后端脚本
+-- generate_images.py              # (现有) 后端脚本
+-- generate_audio.py               # (新增) 音频生成脚本
+-- upload_audio.py                 # (新增) 音频上传脚本
+-- merge_pdf.py                    # (现有) 后端脚本
+-- src/                            # (现有) 解析器/排版
+-- templates/                      # (现有) HTML 模板
```

---

## 10. 中文化文本对照表

### 10.1 导航栏

| 英文 | 中文 |
|------|------|
| Hub | 枢纽 |
| Assets | 资产 |
| Vision | 视界 |
| Audio | 音频 |
| Core | 中枢 |

### 10.2 枢纽页面

| 英文 | 中文 |
|------|------|
| Cached Days | 已缓存天数 |
| Total Modules | 模块总数 |
| AI Images | AI配图 |
| Output PDF | 输出PDF |
| 21-Day Grid | 21天网格 |
| Click a day to preview | 点击天数预览 |
| Day Range | 天数范围 |
| Validation | 验证状态 |
| Output Log | 输出日志 |
| Activity Log | 活动日志 |
| Day Preview | 预览详情 |
| Select a day from the grid | 从网格中选择一天 |
| Objectives | 教学目标 |
| Timelines | 时间轴 |
| Vocabulary | 核心词汇 |
| Extended Vocabulary | 延展词汇 |
| Reading | 阅读材料 |
| Listening | 听力材料 |
| Roleplay | 角色扮演 |
| Speech | 演讲框架 |
| Self-Test | 每日自测 |
| Content Lengths | 内容长度 |

### 10.3 资产页面

| 英文 | 中文 |
|------|------|
| Asset Manager | 资产管理 |
| Refresh | 刷新 |
| Upload DOCX | 上传DOCX |
| DOCX Source Files | DOCX源文件 |
| Cover & TOC Images | 封面目录图片 |
| Drop covers here | 拖拽封面到此处 |

### 10.4 视界页面

| 英文 | 中文 |
|------|------|
| Image Gallery | 图片库 |
| Generate All | 生成全部 |
| Total Images | 图片总数 |
| Days Covered | 已覆盖天数 |
| Missing | 缺失数量 |
| Generated Images | 已生成图片 |
| No images generated yet | 暂无图片 |

### 10.5 音频页面（新增）

| 英文 | 中文 |
|------|------|
| Audio Manager | 音频管理 |
| Generated Audio | 已生成音频 |
| Uploaded to OSS | 已上传OSS |
| OSS Status | OSS状态 |
| Generate All Audio | 生成全部音频 |
| Upload to OSS | 上传到OSS |
| Generate QR Code | 生成二维码 |
| Verify Audio | 验证音频 |
| Reading | 阅读材料 |
| Listening | 听力材料 |
| Roleplay | 角色扮演 |
| Speech | 演讲框架 |
| Player URL | 播放页URL |
| Copy Link | 复制链接 |
| Open Player | 打开播放页 |
| Download QR Code | 下载二维码 |

### 10.6 中枢页面

| 英文 | 中文 |
|------|------|
| System Configuration | 系统配置 |
| API Keys | API密钥 |
| .env Configuration | .env配置 |
| Save Configuration | 保存配置 |
| System Info | 系统信息 |
| Test | 测试 |
| Connected | 已连接 |
| Not configured | 未配置 |

### 10.7 通知消息

| 英文 | 中文 |
|------|------|
| Cancelled | 已取消 |
| Done! | 完成！ |
| Failed: | 失败： |
| Uploaded: | 已上传： |
| Configuration saved | 配置已保存 |
| Save failed | 保存失败 |
| Copied! | 已复制！ |

### 10.8 帮助文档（新增）

**快速入门**：
1. 配置API密钥：点击导航栏的"中枢"图标，配置启航API或千问API密钥
2. 上传DOCX文件：点击"资产"图标，上传21天的DOCX教材文件
3. 放置封面目录：将封面和目录图片放入项目的 `covers/` 目录
4. 开始生成：点击"枢纽"图标，点击引擎按钮开始生成
5. 生成音频：点击"音频"图标，生成TTS音频并上传到OSS

**常见问题**：
- Q: 图片生成失败怎么办？
- A: 检查 `.env` 中的API密钥配置，额度不足时系统自动切换下一个模型。

- Q: 如何重新生成所有内容？
- A: 开启"强制重写"开关，点击引擎按钮。

- Q: 音频生成失败？
- A: 确保已安装edge-tts：`uv pip install edge-tts pydub`

- Q: OSS上传失败？
- A: 检查OSS配置和网络连接，确保Bucket已设置公共读权限。

**快捷键**：
- Ctrl+G - 开始生成
- Ctrl+S - 保存配置
- Ctrl+H - 显示帮助
- Esc - 关闭弹窗

**关于**：
- PEMA - 个性化口语教材自动化交付系统
- 版本：v5.4
- 技术栈：Python 3.13 + uv + Playwright + Jinja2 + edge-tts + 阿里云OSS

---

## 11. 开发路线图

### Phase 1: 骨架搭建 (预计 3 天)

- [ ] gui/main.py — PyWebView 窗口 + 无边框 + 基础路由
- [ ] gui/server.py — HTTP 服务 + /api/status 端点
- [ ] gui/static/index.html — 主框架 + 导航岛 + 5 个页面占位
- [ ] gui/static/css/ — 设计系统 CSS 变量 + 基础样式 + 主题
- [ ] gui/static/js/app.js — 页面切换逻辑 + 主题切换

### Phase 2: 枢纽模块 (预计 5 天)

- [ ] 引擎按钮组件 (幻彩渐变 + 进度环)
- [ ] 参数拨杆组件 (AI / Force / Day Range)
- [ ] 工作流节点画布 (静态布局)
- [ ] 后端进程管理器 (subprocess + stdout 解析)
- [ ] WebSocket 进度推送
- [ ] 节点执行态动画
- [ ] 智能预览面板 (折叠面板 + 完整内容)

### Phase 3: 资产 + 中枢 (预计 3 天)

- [ ] 拖拽区组件 (Dropzone + 水波动效)
- [ ] 文件卡片列表
- [ ] API 密钥槽组件
- [ ] 连通性测试按钮
- [ ] .env 读写 API

### Phase 4: 视界模块 (预计 4 天)

- [ ] 瀑布流画廊组件
- [ ] API 状态栏组件
- [ ] 图片卡片 (hover 工具栏)
- [ ] 图片重新生成 API 对接

### Phase 5: 音频模块 (预计 3 天)（新增）

- [ ] 音频统计卡片
- [ ] 音频列表组件 (按天分组)
- [ ] 音频生成/上传按钮
- [ ] 二维码预览组件
- [ ] 音频状态 API 对接

### Phase 6: 动效打磨 (预计 3 天)

- [ ] 粒子系统 (Canvas 2D 或 Three.js)
- [ ] 背景微光动效
- [ ] 拖拽水波动效优化
- [ ] 页面切换过渡动画
- [ ] 主题切换过渡动画
- [ ] 性能优化 (GPU 加速、帧率监控)

### Phase 7: 中文化 + 帮助 (预计 2 天)（新增）

- [ ] 所有界面文本中文化
- [ ] 操作提示组件
- [ ] 帮助弹窗组件
- [ ] 快速入门文档
- [ ] 常见问题文档
- [ ] 快捷键说明

### Phase 8: 打磨与测试 (预计 2 天)

- [ ] Windows 11 Mica 材质效果适配
- [ ] DPI 缩放测试 (100%/125%/150%)
- [ ] 错误处理完善
- [ ] 离线模式处理
- [ ] 打包 (PyInstaller / Nuitka)

**总计预估: 25 个工作日**

---

## 附录 A: 关键技术决策

| 决策 | 选择 | 原因 |
|------|------|------|
| UI 框架 | PyWebView + HTML/CSS/JS | CSS3 原生支持幻彩渐变/毛玻璃/粒子，前端生态成熟 |
| 后端通信 | HTTP + WebSocket | 前后端解耦，支持实时进度推送 |
| 进程管理 | subprocess.Popen + threading | Python 原生，无需额外依赖 |
| 粒子系统 | Canvas 2D (主) / Three.js (可选) | Canvas 2D 性能足够，Three.js 用于高级 3D 效果 |
| 动效库 | GSAP (GreenSock) | 时间线动画、弹性缓动、性能优化 |
| 图标集 | Phosphor Icons (SVG) | 线性风格、等宽笔画、MIT 协议 |
| 字体 | JetBrains Mono + Microsoft YaHei UI | 代码感 + 中文渲染质量 |
| 主题方案 | CSS 变量 + data-theme 属性 | 轻量、高性能、易于扩展 |
| 中文化方案 | 直接修改文本 | 简单直接，无多语言需求 |

## 附录 B: 性能预算

| 指标 | 目标 |
|------|------|
| 首屏渲染 | < 500ms |
| 页面切换 | < 200ms |
| 拖拽响应 | < 50ms |
| 主题切换 | < 300ms |
| 折叠面板展开 | < 200ms |
| 粒子帧率 | >= 30fps (目标 60fps) |
| 内存占用 | < 200MB (含 PyWebView + 前端) |
| CPU 占用 | < 5% (空闲) / < 30% (粒子动画) |

优化策略: 粒子对象池复用 / Canvas 2D 离屏渲染 / CSS will-change GPU 加速 / 图片懒加载 / 虚拟滚动 (>50 项时)

## 附录 C: CSS 变量完整列表

```css
:root {
  /* 背景层 */
  --bg-void: #0B0C10;
  --bg-card: #1A1B2E;
  --bg-elevated: #252640;
  --bg-input: #0D0E14;
  
  /* 文本层 */
  --text-primary: #E0E0F0;
  --text-secondary: #B0B0C0;
  --text-muted: #808090;
  
  /* 边框层 */
  --border-primary: #252640;
  --border-hover: #6C63FF;
  --border-active: #6C63FF;
  
  /* 强调色 */
  --accent-primary: #6C63FF;
  --accent-secondary: #FF6584;
  --accent-success: #00F5D4;
  --accent-warning: #FFD700;
  --accent-error: #FF4444;
  
  /* 阴影 */
  --shadow-sm: 0 2px 8px rgba(0,0,0,0.3);
  --shadow-md: 0 4px 20px rgba(0,0,0,0.3);
  --shadow-lg: 0 8px 40px rgba(0,0,0,0.4);
  
  /* 字体 */
  --font-cn: "Microsoft YaHei UI", "PingFang SC", sans-serif;
  --font-mono: "JetBrains Mono", "Fira Code", "Consolas", monospace;
  
  /* 间距 */
  --sp-xs: 4px;
  --sp-sm: 8px;
  --sp-md: 12px;
  --sp-lg: 16px;
  --sp-xl: 24px;
  --sp-2xl: 32px;
  
  /* 圆角 */
  --r-none: 0px;
  --r-sm: 4px;
  --r-md: 8px;
  --r-lg: 12px;
  --r-full: 9999px;
  
  /* 动效时长 */
  --dur-fast: 100ms;
  --dur-normal: 200ms;
  --dur-slow: 400ms;
  --dur-xslow: 800ms;
  
  /* 缓动 */
  --ease-std: cubic-bezier(0.4, 0, 0.2, 1);
  --ease-decel: cubic-bezier(0, 0, 0.2, 1);
  --ease-accel: cubic-bezier(0.4, 0, 1, 1);
}

:root[data-theme="light"] {
  /* 背景层 */
  --bg-void: #F5F7FA;
  --bg-card: #FFFFFF;
  --bg-elevated: #EEF0F4;
  --bg-input: #F8F9FC;
  
  /* 文本层 */
  --text-primary: #1A1B2E;
  --text-secondary: #4A4B60;
  --text-muted: #808090;
  
  /* 边框层 */
  --border-primary: #E0E2E8;
  --border-hover: #6C63FF;
  --border-active: #6C63FF;
  
  /* 阴影 */
  --shadow-sm: 0 2px 8px rgba(0,0,0,0.08);
  --shadow-md: 0 4px 16px rgba(0,0,0,0.12);
  --shadow-lg: 0 8px 32px rgba(0,0,0,0.16);
}
```
