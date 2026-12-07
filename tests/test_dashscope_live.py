"""DashScope 真机自检（可选）。

默认跳过。同时设置 TTS_LIVE_DASHSCOPE_API_KEY 与 TTS_LIVE_DASHSCOPE_VOICE 后运行，合成一句短文本：

    TTS_LIVE_DASHSCOPE_API_KEY=sk-... TTS_LIVE_DASHSCOPE_VOICE=<音色 ID> python -m pytest tests/test_dashscope_live.py

模型默认 qwen-audio-3.1-tts-plus，可用 TTS_LIVE_DASHSCOPE_MODEL 覆盖。
"""

import os

import pytest

from fakes import make_config

pytestmark = pytest.mark.skipif(
    not (os.environ.get("TTS_LIVE_DASHSCOPE_API_KEY") and os.environ.get("TTS_LIVE_DASHSCOPE_VOICE")),
    reason="未设置 TTS_LIVE_DASHSCOPE_API_KEY / TTS_LIVE_DASHSCOPE_VOICE",
)


async def test_live_synthesize_returns_audio():
    from ErisPulse import sdk

    from TTS.provider import create_client

    config = make_config(
        provider="dashscope",
        api_key=os.environ["TTS_LIVE_DASHSCOPE_API_KEY"],
        model=os.environ.get("TTS_LIVE_DASHSCOPE_MODEL", "qwen-audio-3.1-tts-plus"),
        default_voice=os.environ["TTS_LIVE_DASHSCOPE_VOICE"],
        speed=1.05,
        pitch=0.95,
        instruction="轻声说话，声音温柔甜美，语速平稳，句尾不要上扬，不要发出额外气音",
        poll_interval=1,
    )
    data = await create_client(sdk, config).synthesize("你好呀，今天也要加油哦。")
    assert len(data) > 1000, data[:64]
    print(f"\nlive audio: {len(data)} bytes, head={data[:4]!r}")
