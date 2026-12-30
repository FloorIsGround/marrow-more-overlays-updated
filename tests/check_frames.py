#!/usr/bin/env python3
"""Check real 1280×720 renders in a driver or fleet output directory. Requires Pillow."""

import argparse
import json
from collections import Counter
from pathlib import Path

from PIL import Image


def require(ok, explanation):
    if not ok:
        raise AssertionError(explanation)


def color(rgb):
    # Keep saturated pixels even beneath the vanilla edge vignette.
    r, g, b = rgb
    if r > 130 and g < 10 and b < 10:
        return "red"
    if g > 130 and r < 10 and b < 10:
        return "green"
    if r > 130 and g > 130 and abs(r - g) < 10 and b < 10:
        return "yellow"
    if r < 10 and g > 130 and abs(b - g) < 10:
        return "cyan"
    if g < 10 and r > 130 and abs(b - r) < 10:
        return "magenta"
    if r > 130 and abs(g * 2 - r) < 10 and b < 10:
        return "orange"
    if min(r, g, b) > 251:
        return "white"
    return "other"


def area(im, rect):
    tally = Counter()
    for n, rgb in im.crop(rect).getcolors(1 << 24):
        tally[color(rgb)] += n
    return tally


def close(actual, expected, tolerance=1):
    require(len(actual) == len(expected) and
            all(abs(a - b) <= tolerance for a, b in zip(actual, expected)),
            f"expected {expected} within {tolerance} px, got {actual}")


class Frames:
    def __init__(self, directory):
        self.directory = directory
        self.loaded = {}

    def __getitem__(self, name):
        if name not in self.loaded:
            with Image.open(self.directory / (name + ".png")) as im:
                require(im.size == (1280, 720), f"{name} has unexpected resolution {im.size}")
                self.loaded[name] = im.convert("RGB")
        return self.loaded[name]

    def ink(self, name):
        # Exclude the action bar and hotbar.
        return area(self[name], (10, 50, 1270, 500))

    def region(self, name):
        return area(self[name], (16, 14, 226, 40))["white"]

    def cleared(self, *names):
        for name in names:
            tally = area(self[name], (10, 120, 1120, 490))
            require(sum(tally[c] for c in ("red", "yellow", "green", "cyan", "magenta")) < 50,
                    f"unexpected overlay in {name}, {tally}")
            require(self.region(name) < 32, f"unexpected region label in {name}")

    def cross_changes(self, enabled):
        initial = self.ink(enabled)["yellow"]
        lit = self.ink("lit")["yellow"]
        relit = self.ink("relit")["yellow"]
        require(initial > 23000, f"missing yellow crosses in {enabled}")
        require(1000 < lit < initial * 0.35, "torch did not clear the nearby crosses")
        require(abs(relit - initial) < initial * 0.08, "crosses did not return after the torch was removed")


def render(f):
    f.cleared("off", "off2", "none")
    f.cross_changes("held")
    for name in ("released", "unroof"):
        require(f.ink(name)["yellow"] > 23000, f"missing yellow crosses in {name}")
    roof = f.ink("roof")
    require(roof["red"] > 9000 and roof["yellow"] > 6000, "missing red/yellow split under the roof")
    corners = f["corners"].load()
    # Original measurements on a 1152×720 viewport, with a 64px shift to the right.
    close([x for x in range(1280) if color(corners[x, 150]) == "red"],
          [165, 264, 475, 785, 971, 1095])
    for y, expected in [(50, 575), (260, 582)]:
        close([x for x in range(1280) if color(corners[x, y]) == "yellow"], [expected])
    grid = f["grid"].load()
    close([y for y in range(270) if color(grid[510, y]) == "green"], [49, 100, 149, 195, 239])
    close([x for x in range(280, 958) if color(grid[x, 260]) == "green"],
          [round(285 + i * 41.7) for i in range(17)], tolerance=2)
    require(f.ink("corners")["green"] == 0 and f.region("grid") < 32, "extra geometry or label")
    for name in ("regions", "negative"):
        require(f.region(name) > 500 and f.ink(name)["green"] > 6000, f"missing region grid or label in {name}")


def digits(f):
    f.cleared("off", "none")
    for name in ("torch", "diagonal", "north"):
        tally = f.ink(name)
        require(tally["green"] > 16000 and tally["yellow"] > 1800, f"missing light falloff in {name}")
    pix = f["torch"].load()
    rows = [y for y in range(334, 459) if any(color(pix[x, y]) == "green" for x in range(560, 720))]
    require(rows, "no digits in front of torch")
    close([min(rows), max(rows)], [353, 414], tolerance=2)
    cleared = f.ink("no_torch")
    require(cleared["yellow"] > 30000 and cleared["green"] < 50, "stale readings after torch removal")
    require(f.ink("roof")["red"] > 25000, "missing red floor numbers")


def surfaces(f):
    f.cleared("off", "none")
    for name, ink, expected in [
        ("dark_floor", "yellow", ["-X---", "X-X--", "-XX--", "--XXX", "--XX-"]),
        ("lit_floor", "green", ["XXX--", "X-XXX", "XXXXX", "--XXX", "X-XX-"]),
        ("restored_floor", "yellow", ["-X---", "X-X--", "-XX--", "--XXX", "--XX-"]),
    ]:
        for z, target in enumerate(expected, 5):
            row = ""
            for x in range(5, 10):
                cx, cy = round(640 + 80.3 * (x - 7)), round(360 + 80.3 * (z - 8))
                count = area(f[name], (cx - 36, cy - 25, cx + 37, cy + 26))[ink]
                row += "X" if count > 26 else "-"
            require(row == target, f"{name} row z={z} expected {target}, got {row}")


def controls(f):
    f.cleared("off", "none")
    require(f.ink("inventory")["white"] > 600, "inventory did not open")
    for name in ("both_held", "both_released", "after_menu"):
        tally = f.ink(name)
        require(tally["yellow"] > 10000 and 700 < tally["red"] < 1700 and tally["green"] < 30,
                f"bindings changed mode in {name}")
    left = f.ink("just_corners")
    require(200 < left["yellow"] < 550 and left["red"] > 700, "light toggle did not leave only corners")


def rebind(f):
    f.cleared("off", "old", "none")
    # Check both key labels changed on the Controls screen, then verify
    # each command through the rendered world rather than a saved option.
    for y in (590, 630):
        rect = (766, y - 12, 814, y + 12)
        before = f["bindings"].crop(rect).tobytes()
        after = f["rebound"].crop(rect).tobytes()
        require(before != after, f"key label did not change at {y}")
    light = f.ink("new_light")
    both = f.ink("new_border")
    require(light["yellow"] > 23000 and light["red"] < 50, "new light key did not toggle alone")
    require(both["yellow"] > 23000 and 700 < both["red"] < 1700, "new border key did not toggle")


def remap(f):
    f.cleared("off", "old", "none")
    light = f.ink("remapped_light")
    both = f.ink("remapped_border")
    require(light["yellow"] > 23000 and light["red"] < 50, "custom light key did not toggle alone")
    require(both["yellow"] > 23000 and 700 < both["red"] < 1700, "custom border key did not toggle")


def biomes(f):
    f.cleared("off", "mushroom", "deep", "fresh", "checked", "none")
    for name in ("plains", "ignore", "returned"):
        require(f.ink(name)["yellow"] > 23000, f"missing biome markers in {name}")


def reload(f):
    f.cleared("off", "none")
    require(f.ink("active")["yellow"] > 23000, "missing initial crosses")
    require(f.ink("modified")["yellow"] > 35000, "number setting did not reload")
    tinted = f.ink("colored")
    require(tinted["cyan"] > 35000 and tinted["yellow"] < 50, "loaded markers kept their old color")


def custom(f):
    f.cleared("off", "none")
    require(f.ink("cyan")["cyan"] > 7000, "missing custom wide cyan crosses")
    mask = f["cyan"].load()
    xs = [x for x in range(1280) if any(color(mask[x, y]) == "cyan" for y in range(150, 570, 2))]
    close([min(xs), max(xs)], [438, 841], tolerance=3)
    pixels = f["orange"].load()
    close([x for x in range(1280) if color(pixels[x, 150]) == "orange"], [304, 935])
    require(f.ink("orange")["yellow"] < 8, "middle=false still shows the center")
    require(f.ink("magenta")["magenta"] > 8500, "missing magenta grid")


def dimensions(f):
    f.cleared("off", "the_nether_off", "the_end_off", "none")
    for name in ("far_negative", "hidden"):
        tally = f.ink(name)
        require(tally["yellow"] > 20000 and tally["green"] > 4500, f"missing combined overlay in {name}")
    require(f.region("far_negative") > 500, "missing negative-region label")
    require(f.region("hidden") < 32, "hidden HUD retained the region label")
    require(f.ink("the_nether")["red"] > 27000, "Nether platform is not dark")
    require(f.ink("the_end")["yellow"] > 27000, "End platform has incorrect skylight")
    for name in ("the_nether_region", "the_end_region"):
        require(f.region(name) > 500 and f.ink(name)["green"] > 1000, f"missing region label or wall in {name}")


def travel(f):
    f.cleared("off", "far_empty", "frozen_off", "far_removed", "outside", "none")
    for name in ("near", "far_built", "frozen", "stepped", "home"):
        require(17000 < f.ink(name)["yellow"] < 18000, f"unexpected surface after travel in {name}")
    require(f.ink("limit")["yellow"] > 39000, "lower bound of vertical scan was excluded")


def pair(f):
    # Only test coexistence, filtering and our remapped keys. Report the JEI
    # search border and slot behavior independently of those assertions.
    def icons(name):
        rows = f[name].crop((846, 200, 1260, 622))
        return sum(n for n, rgb in rows.getcolors(1 << 24) if max(rgb) > 145)

    require(icons("inventory") > 5000 and icons("filter") < 100, "item list did not filter")
    for name in ("game", "solo", "none"):
        count = area(f[name], (10, 202, 1240, 490))["yellow"]
        require(count > 7000 if name == "solo" else count < 50, f"remapped light key failed in {name}")
    slot = (516, 479, 545, 505)
    before = f["filter"].crop(slot).tobytes()
    for name in ("highlight", "rim", "quick"):
        region = f[name].crop((844, 656, 1218, 702))
        gold = sum(n for n, (r, g, b) in region.getcolors(1 << 24)
                   if r > 220 and g > 210 and abs(r - g) < 5 and b < 120)
        changed = f[name].crop(slot).tobytes() != before
        print(f"JEI observation ({name}) gold border pixels={gold}, diamond slot changed={changed}")


def multiplayer(f):
    f.cleared("off", "none")
    # The two multiplayer notifications cover part of the top-right corner.
    def near(name):
        return area(f[name], (10, 195, 1270, 500))["yellow"]

    require(near("on") > 9000 and near("lit") < 50, "remote torch did not suppress nearby marks")
    require(abs(near("on") - near("relit")) < 100, "remote marks did not recover")
    require(1000 < f.ink("lit")["yellow"] < 7000, "expected only distant marks with a torch")
    both = f.ink("both")
    require(both["red"] > 700 and both["yellow"] > 10000, "missing combined overlays on the remote client")


CASES = {
    "held": render, "torch": digits, "both_held": controls, "dark_floor": surfaces,
    "cyan": custom, "far_negative": dimensions, "on": multiplayer, "modified": reload, "rebound": rebind,
    "remapped_light": remap, "mushroom": biomes, "solo": pair, "far_empty": travel,
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expect", action="append", default=[], choices=[c.__name__ for c in CASES.values()],
                        help="Require a case to be present in the supplied results. Repeat for multiple cases.")
    parser.add_argument("--server", choices=["marrow", "vanilla"], help="Require a particular multiplayer server type.")
    parser.add_argument("directories", nargs="+", type=Path)
    args = parser.parse_args()
    verified = set()
    for root in args.directories:
        files = sorted(p for p in root.rglob("*.png") if p.stem in CASES)
        require(files, f"no known frames under {root}")
        for path in files:
            check = CASES[path.stem]
            report = path.parent / "report.json"
            data = json.loads(report.read_bytes())
            require(data["ok"], f"client driver reported a failure in {path.parent}")
            if check is multiplayer:
                require(data["trap_count"] == 0 and data["joins"] == 2 and data["disconnects"] == 2
                        and data["exit_codes"] == [0, 0] and data["steps_passed"] == data["steps_total"],
                        "incomplete multiplayer scenario")
                result = json.loads((path.parents[2] / "result.json").read_bytes())
                require(result["ok"] and result["client_clot"] and not result["server_clot"],
                        "expected a successful multiplayer run with a client-only install")
                if args.server:
                    require(result["server_vanilla"] == (args.server == "vanilla"),
                            "unexpected server type for multiplayer exercise")
            else:
                scenario = data["scenarios"][0]
                require(scenario["scenario"] == "moreoverlays_" + check.__name__, "unexpected driver case")
                outcomes = scenario["results"]
                require(any(step["kind"] == "strict_logs" and step["ok"] for step in outcomes),
                        "missing strict log check")
                count = 2 if check is pair else 1
                for field, value in [("active_mods", count), ("quarantined_count", 0), ("trap_count", 0)]:
                    require(any(step["kind"] == "state_eq" and step["ok"]
                                and step["detail"] == f"state.{field} == {value}" for step in outcomes),
                            f"missing successful {field} assertion")
            check(Frames(path.parent))
            verified.add(check.__name__)
            print(f"PASS {check.__name__} in {path.parent}")
    missing = set(args.expect) - verified
    require(not missing, f"missing cases {sorted(missing)}")
    require(not args.server or "multiplayer" in verified, "requested server check but no multiplayer result")


if __name__ == "__main__":
    main()
