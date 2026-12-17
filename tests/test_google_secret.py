import sys
from types import ModuleType, SimpleNamespace

from cambiador import google_secret


def test_google_secret_uses_windows_credential_backend(monkeypatch):
    store = {}

    class WindowsBackend:
        __module__ = "keyring.backends.Windows"

    backend = WindowsBackend()
    fake_keyring = ModuleType("keyring")
    fake_keyring.get_keyring = lambda: backend
    fake_keyring.get_password = lambda service, account: store.get((service, account))
    fake_keyring.set_password = lambda service, account, value: store.__setitem__((service, account), value)
    fake_keyring.delete_password = lambda service, account: store.pop((service, account), None)
    fake_keyring.errors = SimpleNamespace(PasswordDeleteError=type("PasswordDeleteError", (Exception,), {}))
    monkeypatch.setitem(sys.modules, "keyring", fake_keyring)
    monkeypatch.setattr(google_secret.os, "name", "nt")

    google_secret.save_google_api_key("secret-test")
    assert google_secret.get_google_api_key() == "secret-test"
    google_secret.delete_google_api_key()
    assert google_secret.get_google_api_key() == ""
