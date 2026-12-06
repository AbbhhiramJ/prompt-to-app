import json
import sys
from pathlib import Path

import pytest

from prompt_to_app import cli, generator
from prompt_to_app.local_files import write_generated_files
from prompt_to_app.models import AppPlan


@pytest.mark.parametrize("name", [
    "../escape.txt", "/tmp/escape.txt", "C:/escape.txt",
    ".github/workflows/untrusted.yml", ".env", "src/../../escape.txt",
    "src\\app.js",
])
def test_rejects_entire_batch_before_writing(tmp_path, name):
    root = tmp_path / "output"
    root.mkdir()
    with pytest.raises(ValueError):
        write_generated_files(root, {"index.html": "safe", name: "bad"})
    assert not (root / "index.html").exists()


def test_rejects_existing_symlink(tmp_path):
    root = tmp_path / "output"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (root / "link").symlink_to(outside, target_is_directory=True)
    with pytest.raises(ValueError):
        write_generated_files(root, {"link/escape.txt": "bad"})
    assert not (outside / "escape.txt").exists()


def test_valid_nested_files(tmp_path):
    write_generated_files(tmp_path, {"src/main.js": "ok"})
    assert (tmp_path / "src/main.js").read_text() == "ok"


def test_generator_uses_validation(tmp_path, monkeypatch):
    monkeypatch.setattr(generator, "chat", lambda *a, **k: json.dumps({
        "files": [{"path": "../escape.txt", "content": "bad"}],
    }))
    plan = AppPlan("demo", "demo", ["html"], ["index.html"], "python -m http.server 8000")
    with pytest.raises(ValueError):
        generator.generate(plan, tmp_path / "output")
    assert not (tmp_path / "escape.txt").exists()


def test_cloud_cli_never_deploys_failed_verification(tmp_path, monkeypatch):
    plan = AppPlan("demo", "demo", ["html"], ["index.html"], "python -m http.server 8000")
    monkeypatch.setattr(cli, "cloud_llm_from_env", lambda: object())
    monkeypatch.setattr(cli, "build", lambda *a, **k: (plan, tmp_path, ["missing app.js"], None, 0))
    monkeypatch.setattr(cli, "deploy", lambda *a, **k: pytest.fail("must not deploy failed build"))
    monkeypatch.setattr(sys, "argv", ["prompt-to-app", "Build a demo", "--cloud"])
    assert cli.main() == 1


def test_generic_fallback_escapes_prompt_markup(tmp_path, monkeypatch):
    def unavailable(*a, **k):
        raise OSError("offline")
    monkeypatch.setattr(generator, "chat", unavailable)
    plan = AppPlan("generated-app", "<script>bad()</script>", ["html"], ["index.html"], "python -m http.server 8000")
    result = generator.generate(plan, tmp_path)
    html = (result / "index.html").read_text()
    assert "&lt;script&gt;bad()" in html
    assert "<script>bad()" not in html
