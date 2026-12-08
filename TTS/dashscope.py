"""阿里云百炼（DashScope）语音合成提供方。

只依赖 sdk.client（aiohttp 封装），不引入 SDK：
- POST {base}/api/v1/services/audio/tts/SpeechSynthesizer  同步合成（不带异步头）
- GET  {audio.url}                                         下载音频

历史端点 /audio/tts/generation 已不可用（400 url error）；那个端点原本走
X-DashScope-Async 任务轮询，而当前模型（qwen-audio-tts 系）不支持异步调用。
新响应直接带 output.audio（url/base64）；仍返回 task_id 的旧账号按任务轮询兜底。
"""
from __future__ import annotations

import asyncio
import base64

from .provider import BaseSpeechClient, SpeechError

# 轮询间隔的退避系数与上限（秒）。
# 使用位置: DashScopeSpeechClient._wait_task。
# 修改影响: 任务完成前的请求次数与音频到手延迟——取值越大请求越少、音频到手越慢。
POLL_BACKOFF_FACTOR = 1.5
POLL_MAX_INTERVAL_SECS = 3.0

# 任务的失败终态：命中即停止轮询。
TASK_FAILURE_STATES = ("FAILED", "CANCELED", "UNKNOWN")


def _output_of(data: dict) -> dict:
    output = data.get("output")
    return output if isinstance(output, dict) else {}


class DashScopeSpeechClient(BaseSpeechClient):
    name = "dashscope"
    supports = frozenset({"speed", "pitch", "emotion", "instruction"})
    # 音色的列出 / 克隆 / 删除未接入：voice 直接填音色 ID
    manages_voices = False

    SUBMIT_PATH = "/api/v1/services/audio/tts/SpeechSynthesizer"
    TASK_PATH = "/api/v1/tasks/{task_id}"
# 同步端点：不能带 X-DashScope-Async（当前 API Key / 模型不支持异步，返回 403）
    ASYNC_HEADERS: dict = {}

    def __init__(self, sdk, config, logger=None):
        super().__init__(sdk, config, logger)
        self._poll_interval = float(getattr(config, "poll_interval", 1.0) or 0.0)

    def _emotion_instruction(self, emotion: str) -> str:
        """情感 → 风格指令（模板取配置项 emotion_template）"""
        emotion = str(emotion or "").strip()
        template = str(getattr(self.config, "emotion_template", "") or "").strip()
        if not emotion or not template:
            return ""
        try:
            return template.format(emotion=emotion)
        except (KeyError, IndexError):
            return f"{template}{emotion}"

    def build_request(self, text: str, voice: str = "", speed: float | None = None,
                      emotion: str = "", pitch: float | None = None, instruction: str = "") -> dict:
        resolved_voice = str(voice or getattr(self.config, "default_voice", "") or "").strip()
        parameters: dict = {}
        if resolved_voice:
            parameters["voice"] = resolved_voice
        rate = speed if speed is not None else getattr(self.config, "speed", 1.0)
        try:
            rate = float(rate)
        except (TypeError, ValueError):
            rate = 0.0
        if rate and abs(rate - 1.0) > 1e-6:
            parameters["rate"] = rate
        tone = pitch if pitch is not None else getattr(self.config, "pitch", 1.0)
        try:
            tone = float(tone)
        except (TypeError, ValueError):
            tone = 0.0
        if tone and abs(tone - 1.0) > 1e-6:
            parameters["pitch"] = tone
        # 优先级：调用传入的 instruction > 调用传入的 emotion（转模板）> 配置的默认 instruction
        style = (str(instruction or "").strip() or self._emotion_instruction(emotion)
                 or str(getattr(self.config, "instruction", "") or "").strip())
        if style:
            parameters["instruction"] = style
        return {
            "model": str(getattr(self.config, "model", "") or ""),
            "input": {"text": str(text or "")},
            "parameters": parameters,
        }

    async def synthesize(self, text: str, voice: str = "", speed: float | None = None,
                         emotion: str = "", pitch: float | None = None, instruction: str = "") -> bytes:
        body = self.build_request(text, voice=voice, speed=speed, emotion=emotion,
                                  pitch=pitch, instruction=instruction)
        response = await self._request("post", self.SUBMIT_PATH, json_body=body, headers=self.ASYNC_HEADERS)
        status = self._status(response)
        if status != 200:
            raw = await self._read_bytes(response)
            raise SpeechError(f"HTTP {status} {await self._error_detail(response, raw)}".strip())
        output = _output_of(await self._json(response))
        if isinstance(output.get("audio"), dict):
            return await self._fetch_audio(output)
        task_id = str(output.get("task_id") or "")
        if not task_id:
            raise SpeechError("no task_id in response")
        return await self._wait_task(task_id)

    async def _wait_task(self, task_id: str) -> bytes:
        loop = asyncio.get_running_loop()
        deadline = loop.time() + self._timeout()
        delay = self._poll_interval
        while True:
            response = await self._request("get", self.TASK_PATH.format(task_id=task_id))
            status = self._status(response)
            if status != 200:
                raw = await self._read_bytes(response)
                raise SpeechError(f"HTTP {status} {await self._error_detail(response, raw)}".strip())
            output = _output_of(await self._json(response))
            state = str(output.get("task_status") or "")
            if state == "SUCCEEDED":
                return await self._fetch_audio(output)
            if state in TASK_FAILURE_STATES:
                reason = str(output.get("message") or output.get("code") or "")[:200]
                raise SpeechError(f"task {state}: {reason}".rstrip(": "))
            remaining = deadline - loop.time()
            if remaining <= 0:
                raise SpeechError(f"task {task_id} timed out after {self._timeout():.0f}s ({state or 'PENDING'})")
            await asyncio.sleep(min(delay, remaining))
            delay = min(delay * POLL_BACKOFF_FACTOR, POLL_MAX_INTERVAL_SECS)

    async def _fetch_audio(self, output: dict) -> bytes:
        """取任务产出的音频：base64 数据就地解码，地址交给下载"""
        audio = output.get("audio") if isinstance(output.get("audio"), dict) else {}
        encoded = str(audio.get("data") or "")
        if encoded:
            try:
                return base64.b64decode(encoded)
            except (ValueError, TypeError) as e:
                raise SpeechError(f"invalid base64 audio: {e}") from e
        url = str(audio.get("url") or "")
        if url:
            return await self._download(url)
        raise SpeechError("task succeeded without audio")
