# Arcueid Pet

Arcueid Pet 是一个 Python / PySide 的 AI 桌宠 MVP。第一阶段支持：本地角色 YAML、OpenAI 兼容文本对话（可选 **MCP 工具循环**）、情绪标签切换立绘、HTTP TTS 语音播放。

**英文说明：** [README.md](README.md)

## 环境准备

已安装 [uv](https://docs.astral.sh/uv/) 并把它加入 **PATH** 后，在项目根目录双击 **`install.bat`**（首次或依赖变更后），或执行：

```bash
uv sync --dev
```

## 配置角色

编辑 `configs/characters/nanami.yaml`（或复制一份改成自己的角色文件）。

必填 / 常用项：

- `system_prompt`：人设与情绪标签用法说明
- `portraits`：每种情绪对应一张静态 PNG（每个 key 必须同时出现在 `emotions` 与 `portraits`）
- 可选 `portrait_switch_delay_ms`（50–15000，默认 550）：同一条回复里出现多个 `[emotion:…]` 时，切换立绘的间隔毫秒数
- `llm.base_url`、`llm.api_key`、`llm.model`：对话用 OpenAI 兼容接口（只需填 host，例如 `https://api.deepseek.com` 或 `https://dashscope.aliyuncs.com/compatible-mode/v1`）；也可粘贴带 `…/chat/completions` 的完整 URL，程序会处理
- `tts.endpoint`、`tts.voice`、`tts.format`：通用 HTTP TTS（`tts.provider: http_simple`，默认），或 GPT-SoVITS（`tts.provider: gptsovits_api_v2` 及 `tts.gptsovits_api_v2`）。**`server_api: api_v2`** 对应 `api_v2.py`（`POST /tts` 等），**`server_api: api_legacy`** 对应旧 `api.py`，**`server_api: gradio_http`** 对应 **Gradio WebUI 端口**（通过 `gradio_client` 调 `/get_tts_wav`；可选的 `gradio_gpt_choice` / `gradio_sovits_choice` 须与界面下拉框**文案**一致，不是 `.ckpt` 路径——自定义权重请先在浏览器里选好）。Gradio 常见端口 **9872**；裸跑 `api_v2.py` 常为 **9880**（除非启动时指定 `-p`）

MVP 期望助手回复里使用 `[emotion:…]` 标签（也支持解析器允许的变体，如冒号后空格、`[情绪key]` 简写等，见代码 `parse_emotion`）。**一条回复可含多个标签**；每个标签会按 `portrait_switch_delay_ms`（默认 550 ms）间隔切换立绘。标签会在进入聊天与 TTS 前从正文剥离；只有写在 `emotions` / `portraits` 里的 key 会对应到立绘——新增素材时请同时增加两边的 key（例如 `happy_wave`）。

## 屏幕反应（vision）

可选的**定时截屏反应**：截取主屏、在内存中编码为 **JPEG**（默认不写截图文件），再请求 OpenAI 兼容的 `POST …/chat/completions`，正文里带 **`image_url`**。默认使用角色顶层的 **`llm`**。若配置可选的 **`vision.llm`**，则**仅**「屏幕描述」请求走该端点（例如聊天继续用 DeepSeek，识屏用阿里云兼容口 + **Qwen-VL**）。

**DeepSeek：** 如 `deepseek-v4-flash`、`deepseek-v4-pro` 等在聊天接口上多为**纯文本**；若把截图发过去可能返回 **400**。请顶层 **`llm`** 用 DeepSeek 聊天、**`vision.llm`** 用支持视觉的供应商，或整体换成支持多模态的 `llm`。

**隐私：** 除非你在别处自己加逻辑，帧不会落盘。**暂停**无需改 YAML：在桌宠窗口取消勾选 **屏幕识别 (Screen reactions)**（前提是配置里 `vision.enabled` 为 true）。**费用 / token：** 每个周期都会把图片 + 文本发给供应商——注意账单与 token；可调 `capture_interval_seconds`、`min_seconds_between_auto_replies`、`max_auto_replies_per_hour`。

只要角色 YAML 里存在 `vision:` 块，窗口里就会显示该开关。也可先写 `vision.enabled: false`，界面可见但不可用，需要时再改为 `true` 并重启。

**聊天 vs 识屏 LLM：** 手动输入的聊天**始终只用顶层 `llm`**。`vision.llm` **仅**用于屏幕摘要请求；摘要通过后，宠物回复仍走同一套 `ConversationService`（顶层 `llm`）。若你明明在 DeepSeek 上聊天却看到 DashScope 报错，多半是**保存的 YAML 顶层 `llm` 仍指向 DashScope**，或启动时工作目录 / `--character` 指向了别的配置文件——请保存 YAML 并重启。

**`capture_mode`：** `full_screen` 抓取一块屏幕（见 `capture_screen_index`）。`foreground_window` **尚未实现**：首次截屏会提示一次「回退到全屏」，之后行为与 `full_screen` 相同。

若识屏内容总像 IDE 或桌宠窗口，多半是**被截取的那块屏**上这些窗口占画面比例大——可试 `capture_screen_index` 指向游戏/直播所在显示器，或暂时最小化桌宠、让游戏铺满画面。

### 角色 YAML 中的 `vision` 块

可选字段（完整定义见 `src/arcueid_pet/core/config.py` 中的 `VisionConfig`）：

| 字段 | 作用 |
|--------|------|
| `enabled` | 总开关（默认 `false`） |
| `capture_interval_seconds` | 两次尝试截屏的间隔秒数（`> 0`，最大 3600） |
| `capture_mode` | `full_screen` 或 `foreground_window`（后者见上文回退说明） |
| `capture_screen_index` | 显示器序号：`0` 一般为 Qt 列表中的第一块（常为主屏），`1` 为第二块，越界会被夹取 |
| `max_edge_px` | JPEG 前长边缩放上限（256–4096） |
| `jpeg_quality` | JPEG 质量（40–95） |
| `min_seconds_between_auto_replies` | 摘要通过策略后，两次自动回复之间的最短间隔 |
| `max_auto_replies_per_hour` | 滚动一小时内自动回复次数上限（1–120） |
| `scene_system_prompt` | 识屏请求用的 system 文案 |
| `digest_max_chars` | 保留的场景摘要最大字符数（80–2000） |
| `llm` | 可选嵌套的 `base_url` / `api_key` / `model` / `timeout_seconds`（形状同顶层 `llm`）。若设置，**仅**识屏描述请求使用；聊天与 TTS 仍用顶层 `llm` |

示例（聊天 DeepSeek，识屏 DashScope Qwen-VL）：

```yaml
llm:
  base_url: https://api.deepseek.com
  api_key: ${YOUR_DEEPSEEK_KEY}
  model: deepseek-v4-flash
vision:
  enabled: true
  capture_interval_seconds: 60
  capture_mode: full_screen
  max_edge_px: 1024
  jpeg_quality: 80
  min_seconds_between_auto_replies: 90
  max_auto_replies_per_hour: 12
  scene_system_prompt: "Describe what is on screen briefly for a desktop pet."
  digest_max_chars: 500
  llm:
    base_url: https://dashscope.aliyuncs.com/compatible-mode/v1
    api_key: ${YOUR_DASHSCOPE_KEY}
    model: qwen-vl-plus
```

不写 `vision.llm` 时，识屏与聊天共用顶层 `llm`（若 `vision.enabled: true`，该模型须支持视觉）。

## MCP 工具（可选）

当 **`mcp.enabled`** 为 `true` 时，桌宠会按角色 YAML 启动 **stdio MCP 子进程**，把工具暴露给对话模型（OpenAI 风格的 `tools` / `tool_calls`），并在 TTS 前做有上限的工具轮询。**浏览器 / 搜索 / 抓取** 等行为取决于**你配置了哪些 MCP 服务**——程序本身不内置 Chrome 自动化。

**安全：** 每个服务都是以**当前用户身份**运行的子进程，请只添加你信任的命令。**供应商能力：** 你的 `llm` 端点须像 OpenAI Chat Completions 一样接受 `tools` / `tool_calls`；并非所有托管都支持。

### 角色 YAML 中的 `mcp` 块

| 字段 | 作用 |
|--------|------|
| `enabled` | 为 `true` 时启动服务并启用聊天工具循环（含 vision 触发的自动回复） |
| `max_tool_rounds` | 单条用户消息下助手↔工具最大轮数（1–64，默认 8） |
| `servers` | `{ name, command, args, env? }` 列表。`name` 须匹配 `^[a-zA-Z0-9_-]+$` 且唯一；会前缀到工具名（`name__toolname`） |

示例（注释掉——请按本机环境自行调整）：

```yaml
# mcp:
#   enabled: true
#   max_tool_rounds: 8
#   servers:
#     - name: fetch
#       command: uvx
#       args: ["mcp-server-fetch"]
#       env: {}
```

若 MCP 启动失败，应用仍会打开；聊天区会追加一行错误信息，之后对话**不带**工具继续。

## 运行

Windows：在项目根目录双击 **`run.bat`**（脚本会 `cd` 到自身所在目录，不必先 `cd`）。

- **无参数**时：若存在 `configs/characters/arcueid.yaml` 则默认用它；否则与程序内置默认一致（`nanami.yaml`）。
- **带参数**时：原样传给程序，例如  
  `run.bat --character configs\characters\nanami.yaml`

**若终端里能 `uv run`，双击 `run.bat` 却失败：** 多半是资源管理器启动的进程**没有**你在 PowerShell / Windows Terminal 里通过 profile 追加的 `PATH`（常见是找不到 `uv`）。`run.bat` 已尝试在常见安装路径查找 `uv.exe`；若仍失败，请把 `uv.exe` 所在目录加入**用户**环境变量 PATH 后**注销重新登录**，或用官方安装包装到默认目录。失败时窗口会 `pause` 显示英文错误信息，便于排查。

命令行等价示例：

```bash
uv run arcueid-pet --character configs/characters/arcueid.yaml
```

程序默认（命令行不传 `--character` 且不用 `run.bat` 的 arcueid 分支时）为 `configs/characters/nanami.yaml`。

## 测试

```bash
uv run pytest
```

## 第一阶段范围

**已包含：**

- 可选 MCP stdio 工具循环（见上文）
- PySide 立绘与聊天界面
- OpenAI 兼容 LLM 适配
- 情绪标签解析与静态 PNG 切换
- HTTP TTS 与播放
- 可选截屏 + 视觉模型反应（YAML `vision`）

**后续：**

- 图形化设置中心
- 角色包导入/导出
- ASR 与麦克风输入
- MCP 与浏览器自动化（能力仍取决于所配服务）
- 仅前台窗口截屏（YAML 可写 `foreground_window`，当前会回退全屏）
- Live2D / 3D 形象
