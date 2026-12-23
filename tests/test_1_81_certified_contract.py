from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_two_shipping_modes_are_explicit_and_artesanal_is_default():
    app = (ROOT / "app.py").read_text(encoding="utf-8")
    config = (ROOT / "cambiador" / "configuracion.py").read_text(encoding="utf-8")
    assert 'value="artesanal"' in app
    assert 'value="certificado"' in app
    assert 'get("modo_envio", "artesanal")' in app
    assert '"modo_envio": cfg.get("modo_envio", "artesanal")' in config


def test_google_ai_receives_text_sources_separately_from_original_images():
    app = (ROOT / "app.py").read_text(encoding="utf-8")
    assert "text_sources = []" in app
    assert "image_paths = []" in app
    assert "source_text = \"\\n\\n\".join(text_sources)" in app
    assert "adapted = rewrite_for_gemini(source_text)" in app
    assert "gemini_files = [str(adapted_file), *image_paths]" in app


def test_gemini_adapter_uses_text_only_and_checks_for_truncation():
    adapter = (ROOT / "cambiador" / "adaptador_gemini.py").read_text(encoding="utf-8")
    assert "types.Part.from_text(text=\"ENCARGO ORIGINAL COMPLETO" in adapter
    assert "types.Part.from_bytes" not in adapter
    assert "MAX_TOKENS" in adapter
    assert "_verify_rewrite(client, types, source, rewritten)" in adapter


def test_certificate_has_separate_api_key_oauth_and_project_configuration():
    app = (ROOT / "app.py").read_text(encoding="utf-8")
    sender = (ROOT / "cambiador" / "envio_google_api.py").read_text(encoding="utf-8")
    assert "Clave API de Google AI" in app
    assert "ID del proyecto Google Cloud" in app
    assert "Elegir JSON OAuth" in app
    assert "InstalledAppFlow.from_client_secrets_file" in sender
    assert "keyring.set_password" in sender
