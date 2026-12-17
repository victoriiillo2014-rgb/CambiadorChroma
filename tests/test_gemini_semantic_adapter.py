from types import SimpleNamespace
import sys

import pytest

from cambiador import adaptador_gemini


def _install_fake_google(monkeypatch, response_text="Instrucciones reformuladas completas y fieles."):
    calls = {}

    class FakePart:
        @staticmethod
        def from_text(text):
            return {"kind": "text", "text": text}

    class FakeConfig:
        def __init__(self, **kwargs):
            self.values = kwargs

    class FakeModels:
        def generate_content(self, **kwargs):
            calls.update(kwargs)
            return SimpleNamespace(
                text=response_text,
                candidates=[SimpleNamespace(finish_reason="STOP")],
            )

    class FakeClient:
        def __init__(self, api_key):
            calls["api_key"] = api_key
            self.models = FakeModels()

    fake_types = SimpleNamespace(
        Part=FakePart,
        GenerateContentConfig=FakeConfig,
    )
    fake_genai = SimpleNamespace(Client=FakeClient)
    google_module = SimpleNamespace(genai=fake_genai)
    google_genai_module = SimpleNamespace(types=fake_types)
    monkeypatch.setitem(sys.modules, "google", google_module)
    monkeypatch.setitem(sys.modules, "google.genai", google_genai_module)
    monkeypatch.setattr(adaptador_gemini, "get_api_key", lambda: "test-key")
    return calls


def test_first_stage_sends_only_text_and_requests_text_output(monkeypatch):
    calls = _install_fake_google(monkeypatch)
    result = adaptador_gemini.rewrite_for_gemini(
        "PROMPT ORIGINAL\n\nREGLAS GENERALES\n\nCOMPLEMENTO"
    )
    assert result == "Instrucciones reformuladas completas y fieles."
    assert calls["model"] == adaptador_gemini.TEXT_MODEL_NAME
    assert all(part["kind"] == "text" for part in calls["contents"])
    assert calls["config"].values["response_modalities"] == ["TEXT"]
    assert "fotografías" in calls["contents"][0]["text"]


def test_first_stage_rejects_empty_source():
    with pytest.raises(ValueError):
        adaptador_gemini.rewrite_for_gemini("   ")


def test_first_stage_rejects_empty_model_response(monkeypatch):
    _install_fake_google(monkeypatch, response_text="")
    with pytest.raises(RuntimeError, match="no devolvió"):
        adaptador_gemini.rewrite_for_gemini("PROMPT ORIGINAL")


def test_first_stage_rejects_truncated_model_response(monkeypatch):
    calls = _install_fake_google(monkeypatch)
    class FakeModels:
        def generate_content(self, **kwargs):
            calls.update(kwargs)
            return SimpleNamespace(
                text="Texto incompleto",
                candidates=[SimpleNamespace(finish_reason="MAX_TOKENS")],
            )
    class FakeClient:
        def __init__(self, api_key):
            self.models = FakeModels()
    monkeypatch.setitem(
        sys.modules, "google",
        SimpleNamespace(genai=SimpleNamespace(Client=FakeClient)),
    )
    with pytest.raises(RuntimeError, match="truncado"):
        adaptador_gemini.rewrite_for_gemini("PROMPT ORIGINAL")


def test_first_stage_fails_without_google_api_key(monkeypatch):
    monkeypatch.setattr(adaptador_gemini, "get_api_key", lambda: None)
    with pytest.raises(RuntimeError, match="No hay una clave"):
        adaptador_gemini.rewrite_for_gemini("PROMPT ORIGINAL")
