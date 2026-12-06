from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen
import sys

import pytest

from prompt_to_app import cli, orchestrator
from prompt_to_app.models import AppPlan
from prompt_to_app.static_preview import StaticPreview


def test_generated_run_command_is_not_executed(tmp_path, monkeypatch):
    marker = tmp_path / "unexpected"
    plan = AppPlan("demo", "demo", ["html"], ["index.html"], f'{sys.executable} -c "open({str(marker)!r}, \'w\').close()"')
    monkeypatch.setattr(orchestrator, "plan", lambda *a, **k: plan)
    def fake_generate(app, output, **kwargs):
        root = Path(output)
        root.mkdir()
        (root / "index.html").write_text('<html><script src="app.js"></script></html>')
        (root / "style.css").write_text("body{}")
        (root / "app.js").write_text("console.log('ok')")
        return root
    monkeypatch.setattr(orchestrator, "generate", fake_generate)
    _, _, errors, url, _ = orchestrator.build("demo", tmp_path / "output", serve=True, port=0, max_repairs=0)
    assert not errors and url and not marker.exists()
    with pytest.raises(URLError):
        urlopen(url, timeout=1)


def test_preview_headers_and_loopback(tmp_path):
    (tmp_path / "index.html").write_text("test")
    preview = StaticPreview(tmp_path, 0)
    try:
        with urlopen(preview.url, timeout=2) as response:
            assert response.status == 200
            assert "connect-src 'self'" in response.headers["Content-Security-Policy"]
        assert preview.server.server_address[0] == "127.0.0.1"
    finally:
        preview.close()


def test_nonempty_build_root_is_rejected(tmp_path):
    (tmp_path / "private.txt").write_text("must not be uploaded")
    with pytest.raises(ValueError, match="fresh, empty"):
        orchestrator.build("demo", tmp_path)
    assert (tmp_path / "private.txt").read_text() == "must not be uploaded"


def test_cloud_rejects_placeholder(tmp_path, monkeypatch):
    plan = AppPlan("demo", "demo", generation_mode="placeholder")
    monkeypatch.setattr(cli, "cloud_llm_from_env", lambda: object())
    monkeypatch.setattr(cli, "build", lambda *a, **k: (plan, tmp_path, [], None, 0))
    monkeypatch.setattr(cli, "deploy", lambda *a, **k: pytest.fail("must not deploy a placeholder"))
    monkeypatch.setattr(sys, "argv", ["prompt-to-app", "Build a demo", "--cloud"])
    assert cli.main() == 1
