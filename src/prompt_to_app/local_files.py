"""Validate model-generated local file writes before touching the filesystem."""
from pathlib import Path

from .workflow import validate_generated_files


def write_generated_files(root: Path, files: dict[str, str]) -> None:
    errors = validate_generated_files(files)
    if errors:
        raise ValueError("; ".join(errors))
    root = root.resolve()
    targets = []
    for name, content in files.items():
        if "\\" in name:
            raise ValueError("unsafe path: backslashes are not supported")
        target = root / name
        if not target.resolve().is_relative_to(root):
            raise ValueError(f"unsafe path outside output directory: {name}")
        relative = target.relative_to(root)
        cursor = root
        for part in relative.parts:
            cursor = cursor / part
            if cursor.is_symlink():
                raise ValueError(f"unsafe symlink path: {name}")
        targets.append((target, content))
    for target, content in targets:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
