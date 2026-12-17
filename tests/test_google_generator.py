from types import SimpleNamespace

from PIL import Image

from cambiador import google_generator


def test_generate_image_sends_prompt_and_references_in_order(monkeypatch):
    captured = {}

    class FakeModels:
        def generate_content(self, **kwargs):
            captured.update(kwargs)
            part = SimpleNamespace(inline_data=SimpleNamespace(data=b"image-bytes"))
            candidate = SimpleNamespace(content=SimpleNamespace(parts=[part]))
            return SimpleNamespace(candidates=[candidate], text="")

    fake_client = SimpleNamespace(models=FakeModels())

    def make_client(**kwargs):
        captured["client_args"] = kwargs
        return fake_client

    monkeypatch.setattr(google_generator.genai, "Client", make_client)
    fake_types = SimpleNamespace(
        Part=SimpleNamespace(
            from_bytes=lambda **kwargs: SimpleNamespace(**kwargs)
        ),
        GenerateContentConfig=lambda **kwargs: kwargs,
    )
    monkeypatch.setattr(google_generator, "types", fake_types)

    image = Image.new("RGB", (2, 2), "white")
    result = google_generator.generate_image("test-key", "prompt de prueba", [image])

    assert result == b"image-bytes"
    assert captured["model"] == google_generator.MODEL_ID
    assert captured["contents"][0] == "prompt de prueba"
    assert len(captured["contents"]) == 2
    assert captured["contents"][1].mime_type == "image/jpeg"
    assert captured["client_args"] == {"api_key": "test-key"}


def test_generate_image_rejects_empty_key():
    try:
        google_generator.generate_image("", "prompt", [])
    except ValueError as exc:
        assert "clave API" in str(exc)
    else:
        raise AssertionError("Se esperaba ValueError")
