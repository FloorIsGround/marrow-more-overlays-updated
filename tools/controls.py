#!/usr/bin/env python3
"""Generate an alternative source package using Minecraft's Controls screen."""

from pathlib import Path
from shutil import copytree

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build" / "controls"

KEYBINDS = """    keybinds: [
        Keybind { id: "moreoverlays:lightoverlay", category: "key.category.moreoverlays.overlays", default_key: 296, context: .InGame },
        Keybind { id: "moreoverlays:chunkbounds", category: "key.category.moreoverlays.overlays", default_key: 298, context: .InGame }
    ]
"""


def replace(name, old, new):
    path = OUT / name
    source = path.read_text(encoding="utf-8")
    if source.count(old) != 1:
        raise SystemExit(f"unexpected {name} structure")
    path.write_text(source.replace(old, new), encoding="utf-8")


def main():
    copytree(ROOT / "mod", OUT, dirs_exist_ok=True)
    replace("marrow.blood", "    has_config_screen:", KEYBINDS + "    has_config_screen:")
    replace("marrow.blood", '        "controls.light_key", "controls.chunk_key",\n', "")
    replace("bindings.blood", "NATIVE_CONTROLS: bool = false", "NATIVE_CONTROLS: bool = true")
    print("Generated the Minecraft Controls profile in build/controls")


if __name__ == "__main__":
    main()
