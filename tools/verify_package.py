#!/usr/bin/env python3
"""Verify the two Marrow pack layers and the independently compiled client image."""

import json
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
MOD = ROOT / "mod"
LANG = "assets/moreoverlays/lang/en_us.json"


def check(ok, message):
    if not ok:
        raise SystemExit(message)


def main():
    report = json.loads((BUILD / "pack.json").read_bytes())
    check(report["ok"] and len(report["layers"]) == 2, "expected code and asset layers")
    layers = {layer["kind"]: BUILD / "packages" / layer["file"] for layer in report["layers"]}
    code = {p.name for p in MOD.glob("*.blood")} | {"LICENSE", "LICENSE-UPSTREAM"}
    with ZipFile(layers["code"]) as z:
        check(sorted(z.namelist()) == sorted(code), "unexpected files in source package")
        for name in code:
            check(z.read(name) == (MOD / name).read_bytes(), f"package changed {name}")
    with ZipFile(layers["assets"]) as z:
        check(z.namelist() == [LANG], "unexpected asset in language layer")
        check(json.loads(z.read(LANG)) == json.loads((MOD / LANG).read_bytes()), "translations differ")
    image = json.loads((BUILD / "inspect.json").read_bytes())
    check(image["ok"] and image["digest_ok"] and image["mc"] == "26.4.1", "image integrity or target")
    check(image["mod_count"] == 1 and image["bwin_bytes"] > 0, "expected one native mod")
    check(image["mcnt"] == 0 and int(image["required_pack_hash"], 16) == 0,
          "default image may not survive a Marrow server pack swap")
    mod, = image["mods"]
    check(mod["side"] == "client" and mod["id"] == "moreoverlays", "wrong side or id")
    check(layers["code"].name == f"moreoverlays-{mod['version']}.marrow", "package version mismatch")
    caps = {item.strip() for item in mod["caps"].strip("[]").split(",")}
    check(caps == {".Render", ".Input", ".Hud", ".WorldRead", ".Save"}, "unexpected permissions")
    print(f"Verified {layers['code'].name}, {layers['assets'].name} and client image")


if __name__ == "__main__":
    main()
