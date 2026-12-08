"""DashScope 提供方、提供方注册表与入口点发现、pitch / instruction 参数的用例。"""

import base64
import importlib.metadata as md

import pytest

import TTS.provider as provider_mod
from TTS.dashscope import DashScopeSpeechClient
from TTS.provider import (
    ENTRY_POINT_GROUP,
    BaseSpeechClient,
    SpeechClient,
    SpeechError,
    UnregisteredProviderClient,
    create_client,
    register_provider,
    registered_providers,
    resolve_base_url,
)

from fakes import FakeHTTPClient, FakeHTTPResponse, FakeSDK, make_config, make_main

SUBMIT = ("post", "/api/v1/services/audio/tts/SpeechSynthesizer")


def make_dashscope(routes=None, **cfg):
    http = FakeHTTPClient(routes=routes)
    config = make_config(provider="dashscope", api_key="k", model="qwen-tts", default_voice="voice-eris",
                         poll_interval=0, **cfg)
    return DashScopeSpeechClient(FakeSDK(http=http), config), http


def dashscope_routes(task_id, states, audio=b"MP3DATA"):
    """提交 → 轮询（按 states 依次返回，最后一个保持）→ 下载 的完整路由"""
    seen = []

    def respond(_kwargs):
        index = min(len(seen), len(states) - 1)
        seen.append(index)
        state = states[index]
        if state == "SUCCEEDED":
            return FakeHTTPResponse(200, json_data={
                "output": {"task_status": "SUCCEEDED", "audio": {"url": "https://oss.test/a.mp3"}}})
        return FakeHTTPResponse(200, json_data={"output": {"task_status": state, "message": "boom"}})

    return {
        SUBMIT: FakeHTTPResponse(200, json_data={"output": {"task_id": task_id, "task_status": "PENDING"}}),
        ("get", f"/api/v1/tasks/{task_id}"): respond,
        ("get", "/a.mp3"): FakeHTTPResponse(200, audio),
    }


class FakeProvider(BaseSpeechClient):
    name = "fake"

    async def synthesize(self, *args, **kwargs):
        return b"FAKE"


# ==================== 提供方选择与注册表 ====================


def test_base_url_preset_for_dashscope():
    assert resolve_base_url(make_config(provider="dashscope")) == "https://dashscope.aliyuncs.com"
    assert resolve_base_url(make_config(provider="dashscope", base_url="https://x.test/")) == "https://x.test"


def test_factory_selects_provider():
    assert isinstance(create_client(FakeSDK(), make_config(provider="dashscope")), DashScopeSpeechClient)
    for name in ("siliconflow", "openai", "custom"):
        assert type(create_client(FakeSDK(), make_config(provider=name))) is SpeechClient


async def test_unknown_provider_without_base_url_is_reported():
    client = create_client(FakeSDK(), make_config(provider="edge"))
    assert isinstance(client, UnregisteredProviderClient) and client.unavailable
    with pytest.raises(SpeechError) as exc:
        await client.synthesize("x")
    assert "'edge'" in str(exc.value) and "dashscope" in str(exc.value)


def test_unknown_provider_with_base_url_uses_openai_endpoint():
    client = create_client(FakeSDK(), make_config(provider="volcengine", base_url="https://x.test/v1"))
    assert type(client) is SpeechClient


def test_register_provider_in_process():
    register_provider("fake", FakeProvider)
    try:
        assert isinstance(create_client(FakeSDK(), make_config(provider="FAKE")), FakeProvider)
        assert "fake" in registered_providers()
    finally:
        provider_mod._provider_registry.pop("fake", None)


def test_entry_point_providers_are_used_and_failures_are_lazy(monkeypatch):
    def broken(sdk, config, logger):
        raise ImportError("edge-tts is not installed")

    monkeypatch.setattr(provider_mod, "_entry_point_factories",
                        lambda: {"edge": FakeProvider, "broken": broken})
    assert isinstance(create_client(FakeSDK(), make_config(provider="edge")), FakeProvider)
    client = create_client(FakeSDK(), make_config(provider="broken"))
    assert client.unavailable
    assert "failed to load" in client.error and "edge-tts is not installed" in client.error


def test_entry_points_are_read_from_installed_metadata(monkeypatch):
    class Entry:
        name = "edge"

        @staticmethod
        def load():
            return FakeProvider

    monkeypatch.setattr(md, "entry_points", lambda *, group: [Entry()] if group == ENTRY_POINT_GROUP else [])
    assert ENTRY_POINT_GROUP == "erispulse.tts_provider"
    assert "edge" in registered_providers()
    assert isinstance(create_client(FakeSDK(), make_config(provider="edge")), FakeProvider)


# ==================== DashScope 请求映射 ====================


def test_build_request_maps_recipe():
    client, _ = make_dashscope(speed=1.05, pitch=0.95, instruction="轻声说话")
    assert client.build_request("你好呀") == {
        "model": "qwen-tts",
        "input": {"text": "你好呀"},
        "parameters": {"voice": "voice-eris", "rate": 1.05, "pitch": 0.95, "instruction": "轻声说话"},
    }


def test_build_request_omits_neutral_values():
    client, _ = make_dashscope(speed=1.0, pitch=1.0)
    assert client.build_request("x")["parameters"] == {"voice": "voice-eris"}


def test_style_precedence_instruction_over_emotion_over_config():
    client, _ = make_dashscope(instruction="默认风格")
    assert client.build_request("x", instruction="调用风格")["parameters"]["instruction"] == "调用风格"
    assert client.build_request("x", emotion="高兴")["parameters"]["instruction"] == "用高兴的情感说"
    assert client.build_request("x")["parameters"]["instruction"] == "默认风格"
    assert client.build_request("x", emotion="高兴", instruction="调用风格")["parameters"]["instruction"] == "调用风格"


# ==================== DashScope 合成链路 ====================


async def test_synthesize_submits_polls_and_downloads():
    client, http = make_dashscope(dashscope_routes("t1", ["PENDING", "SUCCEEDED"]))
    assert await client.synthesize("你好", pitch=0.95) == b"MP3DATA"
    method, url, kwargs = http.requests[0]
    assert method == "post"
    assert url == "https://dashscope.aliyuncs.com/api/v1/services/audio/tts/SpeechSynthesizer"
    assert "X-DashScope-Async" not in kwargs["headers"]
    assert kwargs["headers"]["Authorization"] == "Bearer k"
    assert kwargs["json"]["parameters"]["pitch"] == 0.95
    # 旧账号响应仍带 task_id：任务轮询兜底保留
    assert http.requests[1][1].endswith("/api/v1/tasks/t1")
    download = next(r for r in http.requests if r[1] == "https://oss.test/a.mp3")
    assert "Authorization" not in download[2].get("headers", {})


async def test_synthesize_failed_task():
    client, _ = make_dashscope(dashscope_routes("t2", ["RUNNING", "FAILED"]))
    with pytest.raises(SpeechError) as exc:
        await client.synthesize("x")
    assert "FAILED" in str(exc.value) and "boom" in str(exc.value)


async def test_synthesize_times_out(monkeypatch):
    client, _ = make_dashscope(dashscope_routes("t3", ["RUNNING"]))
    monkeypatch.setattr(client, "_timeout", lambda: 0.02)
    with pytest.raises(SpeechError) as exc:
        await client.synthesize("x")
    assert "timed out" in str(exc.value) and "RUNNING" in str(exc.value)


async def test_submit_error_includes_status():
    client, _ = make_dashscope({SUBMIT: FakeHTTPResponse(401, b"", {"error": "bad key"})})
    with pytest.raises(SpeechError) as exc:
        await client.synthesize("x")
    assert "401" in str(exc.value) and "bad key" in str(exc.value)


async def test_audio_returned_without_task():
    encoded = base64.b64encode(b"WAVDATA").decode()
    client, _ = make_dashscope({SUBMIT: FakeHTTPResponse(200, json_data={"output": {"audio": {"data": encoded}}})})
    assert await client.synthesize("x") == b"WAVDATA"


async def test_sync_response_downloads_audio_url():
    """SpeechSynthesizer 同步响应：output.audio.url 直下，不轮询任务"""
    client, http = make_dashscope({
        SUBMIT: FakeHTTPResponse(200, json_data={"output": {"audio": {"url": "https://oss.test/a.mp3"}}}),
        ("get", "/a.mp3"): FakeHTTPResponse(200, b"SYNCDATA"),
    })
    assert await client.synthesize("你好") == b"SYNCDATA"
    assert not any("tasks" in r[1] for r in http.requests)


# ==================== 服务层 ====================


async def test_service_synthesizes_via_dashscope(tmp_path):
    main = make_main(FakeHTTPClient(routes=dashscope_routes("t9", ["SUCCEEDED"])), provider="dashscope",
                     model="qwen-tts", default_voice="voice-eris", poll_interval=0, speed=1.05, pitch=0.95,
                     instruction="轻声说话", cache_dir=str(tmp_path))
    result = await main.tts_synthesize("晚上好")
    assert result["ok"] and result["ignored"] == []
    assert open(result["path"], "rb").read() == b"MP3DATA"


async def test_cache_distinguishes_instruction(tmp_path):
    http = FakeHTTPClient(routes=dashscope_routes("t1", ["SUCCEEDED"]))
    main = make_main(http, provider="dashscope", model="qwen-tts", default_voice="v", poll_interval=0,
                     cache_dir=str(tmp_path))
    first = await main.tts_synthesize("你好", instruction="温柔")
    second = await main.tts_synthesize("你好", instruction="活泼")
    assert first["path"] != second["path"]
    assert len([r for r in http.requests if r[1].endswith("/tts/SpeechSynthesizer")]) == 2
    assert (await main.tts_synthesize("你好", instruction="温柔"))["cached"] == 1


async def test_openai_provider_reports_unsupported_pitch(tmp_path):
    routes = {("post", "/audio/speech"): FakeHTTPResponse(200, b"AUDIO")}
    main = make_main(FakeHTTPClient(routes=routes), cache_dir=str(tmp_path))
    result = await main.tts_synthesize("你好", pitch=0.9)
    assert result["ok"] and result["ignored"] == ["pitch"]


def test_openai_instruction_uses_in_band_prefix():
    client = SpeechClient(FakeSDK(), make_config(model="m", default_voice="m:alex"))
    assert client.build_payload("正文", instruction="轻声说话")["input"] == "轻声说话<|endofprompt|>正文"
    # 该协议没有音调参数
    assert client.ignored_params(instruction="轻声说话", pitch=0.9) == ["pitch"]
    # emotion_template 留空：带内前缀关闭，emotion / instruction 计入被忽略的参数
    client = SpeechClient(FakeSDK(), make_config(model="m", default_voice="m:alex", emotion_template=""))
    assert client.build_payload("正文", instruction="轻声说话")["input"] == "正文"
    assert client.ignored_params(instruction="轻声说话", emotion="高兴", pitch=0.9) == ["emotion", "instruction", "pitch"]


async def test_voice_management_is_gated_by_provider(tmp_path):
    main = make_main(provider="dashscope", model="qwen-tts", default_voice="v", cache_dir=str(tmp_path))
    voices = await main.tts_voices()
    assert voices["ok"] and voices["system"] == [] and voices["custom"] == []
    assert "不支持" in (await main.tts_clone("n", "https://a.test/r.mp3", "原文"))["error"]
    assert (await main.tts_delete_voice("speech:x"))["ok"] is False
    status = await main.tts_status()
    assert status["provider"] == "dashscope" and status["voice_management"] is False
    assert "pitch" in status["supported_params"] and "dashscope" in status["providers"]


# ==================== 第三方后端（文档示例的写法） ====================


class ExampleBackend(BaseSpeechClient):
    """与文档「写一个 TTS 后端」示例逐行一致：私有配置读 provider_options"""

    name = "example"
    supports = frozenset({"speed", "instruction"})
    manages_voices = False

    def system_voices(self) -> list[dict]:
        return [{"voice": "narrator", "name": "narrator", "label": "旁白", "gender": "female"}]

    async def synthesize(self, text, voice="", speed=None, emotion="", pitch=None, instruction=""):
        options = getattr(self.config, "provider_options", {}) or {}
        body = {"text": text, "voice": str(voice or "narrator").strip()}
        if instruction:
            body["style"] = instruction
        response = await self._request("post", options.get("path", "/synth"), json_body=body)
        status = self._status(response)
        raw = await self._read_bytes(response)
        if status != 200 or not raw:
            raise SpeechError(f"HTTP {status} {await self._error_detail(response, raw)}".strip())
        return raw


async def test_backend_written_like_the_docs_works(tmp_path):
    register_provider("example", ExampleBackend)
    try:
        http = FakeHTTPClient(routes={("post", "/synth"): FakeHTTPResponse(200, b"WAVDATA")})
        main = make_main(http, provider="example", api_key="k", base_url="https://tts.example.com/v1",
                         cache_dir=str(tmp_path))
        result = await main.tts_synthesize("你好", instruction="轻声说话")
        assert result["ok"] and result["ignored"] == []
        assert open(result["path"], "rb").read() == b"WAVDATA"
        method, url, kwargs = http.requests[0]
        assert url == "https://tts.example.com/v1/synth" and kwargs["headers"]["Authorization"] == "Bearer k"
        assert kwargs["json"] == {"text": "你好", "voice": "narrator", "style": "轻声说话"}
        voices = await main.tts_voices()
        assert voices["ok"] and voices["system"][0]["voice"] == "narrator" and voices["custom"] == []
        status = await main.tts_status()
        assert status["provider"] == "example" and status["supported_params"] == ["instruction", "speed"]
    finally:
        provider_mod._provider_registry.pop("example", None)


async def test_backend_error_surfaces_through_service(tmp_path):
    register_provider("example", ExampleBackend)
    try:
        http = FakeHTTPClient(routes={("post", "/synth"): FakeHTTPResponse(500, b"", {"error": "down"})})
        main = make_main(http, provider="example", cache_dir=str(tmp_path))
        result = await main.tts_synthesize("你好")
        assert result["ok"] is False and "500" in result["error"] and "down" in result["error"]
    finally:
        provider_mod._provider_registry.pop("example", None)


async def test_unregistered_provider_surfaces_in_status(tmp_path):
    main = make_main(provider="edge", cache_dir=str(tmp_path))
    status = await main.tts_status()
    assert status["ok"] is False and "'edge'" in status["error"]
    result = await main.tts_synthesize("x")
    assert result["ok"] is False and "not registered" in result["error"]
