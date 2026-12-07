<div align="center">

<img src="https://raw.githubusercontent.com/ErisPulse/ErisPulse/main/.github/assets/ErisPulseLogo.png" width="180" alt="ErisPulse-TTS" />

<img src="https://raw.githubusercontent.com/ErisPulse/.github/main/assets/badges/module.svg" alt="ErisPulse Module" />

</div>

# ErisPulse-TTS

**给 ErisPulse 生态用的通用语音合成模块：内置 OpenAI 兼容 `/audio/speech` 接口（默认 SiliconFlow CosyVoice2）和阿里云百炼 DashScope 两个提供方，第三方后端装上即用。合成、发语音、克隆音色，装上一个模块就多一种"说话"的能力。**

语音这件事本来不该绑死在某个厂商身上。模块把「做什么」和「找谁做」分开：切分、缓存、发送和 QvQChat 约定留在入口，每家厂商只写一个提供方。SiliconFlow 的 TTS 端点与 OpenAI 的 `/audio/speech` 同构——同样的 `model` / `input` / `voice` / `response_format` 参数——所以 OpenAI、SiliconFlow 和任意兼容端点共用一个提供方，换 `provider` 和 `base_url` 就换供应商；DashScope 的任务式接口是另一个提供方。默认配置直接指向 SiliconFlow 的 `FunAudioLLM/CosyVoice2-0.5B`，开箱即用。

模块本身不做"什么时候该说话"的判断。它把能力交给生态：`tts_speak`、`tts_synthesize` 等服务经 QvQChat 的生态桥变成 AI 工具，再通过 `qvq_extensions` 注入一条使用建议——短句口语适合语音，代码、表格、长文和任务结果保持文字。由模型自己决定调用与否，模块只负责把文字变成声音、把声音送到会话。QvQChat 4.6.7 起还有更轻的一条路：模型在回复正文里写 `[语音:文本]`，投递层取合成产物并按当前会话代发，合成失败自动改发文字——`qvq_media` 就是这个约定的声明入口。装它不需要改 QvQChat，卸它也不会留下任何钩子。

<p>

  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.10+-FFD43B?style=for-the-badge&logo=python&logoColor=blue" alt="Python"></a>

  <a href="https://github.com/ErisPulse/ErisPulse"><img src="https://img.shields.io/badge/ErisPulse-2.8.0+-00A3FF?style=for-the-badge" alt="ErisPulse"></a>

  <a href="./LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue?style=for-the-badge" alt="License"></a>

</p>

---

## 安装

需要 ErisPulse 2.8.0 或更高版本，以及一个支持 `Voice` 发送方法的适配器（OneBot 系适配器均支持）。

```bash
pip install ErisPulse-TTS
# 或本地开发
pip install -e .
```

## 配置

配置项出现在框架配置的 `[TTS]` 段，装了 QvQChat 时也会出现在其 Dashboard 设置页的插件分区：

```toml
[TTS]
provider = "siliconflow"          # siliconflow / openai / custom / dashscope，或第三方后端注册的名称
base_url = ""                     # 留空用预设；provider=custom 时必填
api_key = "sk-..."                # 硅基流动：cloud.siliconflow.cn/account/ak
model = "FunAudioLLM/CosyVoice2-0.5B"
default_voice = "FunAudioLLM/CosyVoice2-0.5B:alex"
response_format = "mp3"           # mp3 / wav / pcm / opus
sample_rate = 44100
speed = 1.0                       # 语速倍率，取值范围以提供方为准
pitch = 1.0                       # 音调倍率；dashscope 支持
instruction = ""                  # 默认风格指令（自然语言）
provider_options = {}             # 传给第三方后端的私有配置
gain = 0.0                        # -10 - 10 dB（硅基流动）
max_chars = 500                   # 超长按句切分
max_segments = 3
cache_enabled = true              # 文本+音色+参数 哈希缓存，不重复计费
cache_dir = "data/TTS/audio"
cache_max_files = 500             # 条数上限
cache_max_mb = 200                # 总容量上限（MB）
send_method = "Voice"             # 部分平台用 Record
```

系统预置 8 种音色，使用时必须带模型前缀：

| 男声 | alex 沉稳 / benjamin 低沉 / charles 磁性 / david 欢快 |
|---|---|
| 女声 | anna 沉稳 / bella 激情 / claire 温柔 / diana 欢快 |

例如 `FunAudioLLM/CosyVoice2-0.5B:claire`。

## 服务

| 服务 | 说明 | 级别 |
|---|---|---|
| `tts_speak(text, platform, target_id, target_type="group", voice="", speed=0, emotion="", pitch=0, instruction="")` | 合成并直接发送语音到指定会话 | safe |
| `tts_synthesize(text, voice="", speed=0, emotion="", pitch=0, instruction="")` | 只合成，返回本地音频路径（可交给 `send_message` 的 `audio_path`）；`ignored` 列出当前提供方不支持的参数 | safe |
| `tts_voices()` | 系统预设 + 已上传的克隆音色（DashScope 不内置清单，直接填音色 ID） | safe |
| `tts_clone(name, audio, text, model="")` | 上传参考音频创建音色，返回 `uri`（OpenAI 兼容提供方；需服务商实名认证） | admin |
| `tts_delete_voice(uri)` | 删除克隆音色（OpenAI 兼容提供方） | admin |
| `tts_status()` | 运行状态：提供方、可用提供方、支持的参数、默认音色与缓存统计 | safe |
| `qvq_media()` | 约定服务：声明承接 QvQChat 回复内联标记 `[语音:文本]` | safe |

`audio` 支持 http(s) URL、本地文件路径或 base64。参考音频建议 8–10 秒、单人、吐字清晰、无背景噪音、无房间回声。

## CosyVoice 的两个额外能力

**风格控制**：传 `emotion="高兴"` 时，输入会被包装成 `用高兴的情感说<|endofprompt|>正文`；传 `instruction="轻声说话"` 则直接把它作为前缀。模板由 `emotion_template` 控制，留空即关闭。DashScope 把两者都作为原生的 `instruction` 参数发送。优先级是调用传入的 `instruction` > 调用传入的 `emotion` > 配置里的默认 `instruction`。

**动态音色（零样本克隆，不落库）**：把 `default_voice` 留空，配置一份参考音频：

```toml
reference_audio = "https://example.com/ref.mp3"
reference_text  = "参考音频里说的原文"
```

请求会带上 `references: [{"audio": ..., "text": ...}]`，用参考音频即时克隆，不必先上传建库。

## 提供方与参数支持

模块负责切分、缓存、发送和 QvQChat 约定，提供方只负责怎么调某一家接口。每个提供方声明自己支持哪些参数，不支持的参数不进入请求，`tts_synthesize` 的 `ignored` 会把它们列出来。

| 参数 | OpenAI 兼容（SiliconFlow / OpenAI / 自定义端点） | DashScope（阿里云百炼） |
|---|---|---|
| `voice` | 系统预设带模型前缀，或克隆音色的 `uri` | 音色 ID |
| `speed` | ✔ | ✔ |
| `pitch` | 忽略 | ✔ |
| `emotion` | CosyVoice 带内前缀 | 转成 `instruction` |
| `instruction` | CosyVoice 带内前缀（`emotion_template` 留空时关闭） | ✔ |
| 音色列表 / 克隆 / 删除 | ✔ | 不支持，音色 ID 直接填进 `default_voice` |

DashScope 走「提交任务 + 轮询 + 下载」，慢网络下不会因为一次长请求超时而失败。`poll_interval` 是首次轮询间隔，之后逐步拉长；`timeout` 是从提交到拿到音频的总时限。

一份带音调和风格指令的 DashScope 配置：

```toml
[TTS]
provider = "dashscope"
api_key = "sk-..."                # 阿里云百炼控制台的 API Key
model = "qwen-audio-3.1-tts-plus"
default_voice = "<音色 ID>"
speed = 1.05
pitch = 0.95
instruction = "轻声说话，声音温柔甜美，语速平稳，句尾不要上扬，不要发出额外气音"
```

切换 `provider` 时把 `base_url` 留空或改成对应地址。`provider` 填了没有任何提供方匹配的名称、又没有配 `base_url` 时，模块保持加载，`tts_status` 的 `error` 会列出可用的提供方。

## 写一个后端

后端是一个独立的包，只依赖 `ErisPulse-TTS`。分三步。

**1. 写一个类**，继承 `TTS.provider.BaseSpeechClient`：

```python
from TTS.provider import BaseSpeechClient, SpeechError


class ExampleClient(BaseSpeechClient):
    name = "example"                                  # 提供方标识
    supports = frozenset({"speed", "instruction"})    # 进入请求的参数
    manages_voices = False                            # 是否在模块内列出 / 克隆 / 删除音色

    def system_voices(self) -> list[dict]:
        return [{"voice": "narrator", "name": "narrator", "label": "旁白", "gender": "female"}]

    async def synthesize(self, text, voice="", speed=None, emotion="", pitch=None, instruction=""):
        options = getattr(self.config, "provider_options", {}) or {}   # 后端自己的配置
        body = {"text": text, "voice": str(voice or "narrator").strip()}
        if instruction:
            body["style"] = instruction
        response = await self._request("post", options.get("path", "/synth"), json_body=body)
        status = self._status(response)
        raw = await self._read_bytes(response)
        if status != 200 or not raw:
            raise SpeechError(f"HTTP {status} {await self._error_detail(response, raw)}".strip())
        return raw
```

基类提供 `_request`（带 `api_key` 鉴权、`base_url` 前缀和超时）、`_download`、`_json` 这些收发方法。`self.config` 是宿主的 `[TTS]` 配置：`api_key` / `base_url` / `model` / `default_voice` 直接复用，后端私有的设置读 `provider_options`。

**2. 在包的 `pyproject.toml` 里声明入口点**：

```toml
[project]
name = "ErisPulse-TTS-Example"
dependencies = ["ErisPulse-TTS>=0.2.0"]

[project.entry-points."erispulse.tts_provider"]
example = "tts_example:ExampleClient"      # 包路径:类名
```

**3. 用户装上后把 `provider` 填成入口点的名字**：

```toml
[TTS]
provider = "example"
base_url = "https://tts.example.com/v1"
api_key = "..."
provider_options = { path = "/synth" }
```

几点约定：

- `supports` 里的参数才会进入请求，其余参数被忽略，并列在 `tts_synthesize` 的 `ignored` 里。
- 支持音色管理的后端把 `manages_voices` 设为 `True`，并实现 `list_voices()`、`clone_voice(name, audio, text, model="")`、`delete_voice(uri)`。
- 合成失败抛 `SpeechError`，模块把它转成服务的错误返回。
- 内置提供方优先于同名入口点；进程内也可以用 `TTS.provider.register_provider(name, factory)` 注册。
- 后端包加载失败时模块保持加载，`tts_status` 的 `error` 给出原因。

## 与 QvQChat 配合

装上本模块后，QvQChat 的生态桥会自动注册 `eco_TTS_tts_speak` 等工具，并在系统提示里列出可用的生态能力：

- `qvq_schemas` 给每个参数配上说明，模型知道 `text`/`voice` 该写什么
- `qvq_access` 自声明 `tts_speak` / `tts_synthesize` / `tts_voices` 对普通成员开放，克隆与删除保持管理员
- `qvq_extensions` 注入一条使用建议，让 AI 自己判断何时该发语音、何时保持文字
- `qvq_media` 声明承接内联标记 `[语音:文本]`：模型直接在回复里写要说的话，投递层合成后按会话发出（QvQChat 4.6.7+；未声明时宿主按 `tts_synthesize` / `tts_speak` 服务名兜底，旧版本照常可用）

QvQChat 侧没有任何 TTS 专属配置或代码路径——这是刻意的：主模块不认识任何具体生态模块，能力全靠约定服务注入。

## 缓存与复用

同一段文本（同一音色、语速、音调、风格指令、格式）在 `cache_dir` 里只落一次文件，重复请求直接复用，不再触发计费——群里反复点同一首歌、多个模块要同一段语音，都只合成一次。合成产物是普通音频文件，`tts_synthesize` 返回的 `path` 可以交给任何能发文件的模块复用。

缓存有双上限：`cache_max_files`（默认 500 条）与 `cache_max_mb`（默认 200MB），超出按修改时间淘汰最旧。语音消息单条约 20–100KB，默认容量约够 2000–10000 条；活跃群可以调大，做视频批量生产时建议指向独立目录并放宽上限。

对某一段音频不满意（开头喘气、跑音、吞字）时，改一个字再合成。模块缓存和部分服务端的缓存都以文本加参数为键，原样重试只会拿到同一段音频。

超过 `max_chars` 的文本按句末标点切分，最多 `max_segments` 段；超出段数的部分合并进最后一段。每段单独合成、依次发送。

## 开发

```bash
pip install -e ".[test]"
python -m pytest tests/ -q
```

## 许可证

MIT
