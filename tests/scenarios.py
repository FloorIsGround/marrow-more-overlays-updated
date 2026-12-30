#!/usr/bin/env python3
"""Write reproducible fixtures for Marrow's client driver and multiplayer harness."""

import argparse
import json
from pathlib import Path

# The driver signs in offline. Keep this list specific to its failed online lookups.
OFFLINE_MESSAGES = [
    "Failed to fetch user properties",
    "Failed to fetch Realms feature flags",
    "MinecraftClientHttpException[type=HTTP_ERROR, status=401, response=ErrorResponse[path=/player/attributes",
    "MinecraftClientHttpException[type=HTTP_ERROR, status=401, response=null]",
]

def cmd(text):
    return {"type": "cmd", "text": "/" + text}

def act(**body):
    return {"method": "POST", "path": "/act", "body": body}

def key(code, action="tap"):
    return act(type="key", key=code, action=action)

def wait(ticks=10):
    return {"type": "wait", "ticks": ticks}

def frames(n):
    return {"method": "POST", "path": "/wait", "body": {"frames": n, "timeout_ms": 20000}}

def shot(name):
    return {"type": "screenshot", "stage": "final", "save": name + ".png", "non_blank": True}

def state(field, value):
    return {"type": "wait_state", "field": field, "value": value, "timeout_ms": 5000, "poll_ms": 20}

def tp(x=7.5, y=64, z=3.5, yaw=0, pitch=38):
    return cmd(f"tp @p {x} {y} {z} {yaw} {pitch}")

def start():
    return [wait(18), cmd("fill -24 63 -24 31 63 31 smooth_stone"), tp(), wait(26), shot("off")]

def scenario(name, steps, mods=("moreoverlays",)):
    # Lighting and the bounded scanner advance on different clocks. A
    # loaded server can process many catch-up ticks during one render.
    settled = []
    for step in steps:
        if step.get("type") == "screenshot":
            settled.append(frames(16))
        settled.append(step)
    return {
        "version": 1,
        "id": "moreoverlays_" + name,
        "mc_versions": ["26.4.1"],
        "strict_input": True,
        "strict_logs": True,
        "allow_log_patterns": OFFLINE_MESSAGES,
        "mods": list(mods),
        "viewport": [1280, 720],
        "gui_scale": 2,
        "options": {
            "guiScale": 2, "renderDistance": 6, "bobView": False, "tutorialStep": "none",
            "narrator": 0, "soundCategory_master": 0, "gamma": 1, "pauseOnLostFocus": False,
        },
        "world": {"name": "OverlayTest", "mode": "creative", "preset": "superflat", "cheats": True},
        "steps": settled + [{"type": "state"}],
        "assertions": [
            {"type": "state_eq", "field": field, "value": value}
            for field, value in [("trap_count", 0), ("quarantined_count", 0), ("active_mods", len(mods))]
        ],
    }

def render():
    steps = start() + [
        key("F7", "down"), wait(26), shot("held"), key("F7", "up"), wait(9), shot("released"),
        cmd("setblock 7 64 6 torch"), wait(15), shot("lit"),
        cmd("setblock 7 64 6 air"), wait(14), shot("relit"),
        cmd("fill -12 69 -14 26 69 25 stone"), wait(20), shot("roof"),
        cmd("fill -12 69 -14 26 69 25 air"), wait(18), shot("unroof"),
        key("F7"), wait(6), shot("off2"), tp(pitch=16), wait(8),
    ]
    for mode in ("corners", "grid", "regions"):
        steps += [key("F9"), wait(9), shot(mode)]
    return steps + [
        tp(-5.5, 64, -2.5, -145, 6), wait(9), shot("negative"),
        key("F9"), wait(8), shot("none"),
    ]

def digits():
    return start() + [
        tp(pitch=36), cmd("setblock 7 64 6 torch"), wait(12), key("F7"), wait(18), shot("torch"),
        tp(yaw=-47, pitch=36), wait(8), shot("diagonal"),
        tp(yaw=180, pitch=36), wait(8), shot("north"),
        cmd("setblock 7 64 6 air"), wait(12), shot("no_torch"),
        tp(pitch=36), wait(7), cmd("fill -12 69 -14 26 69 25 stone"), wait(22), shot("roof"),
        key("F7"), wait(6), shot("none"),
    ]

def surfaces():
    rows = [
        ["glass", "stone_slab[type=top]", "bedrock", "oak_leaves[persistent=true]", "stone_slab[type=bottom]"],
        ["short_grass", "white_carpet", "snow[layers=1]", "rail", "stone_button[face=floor]"],
        ["tinted_glass", "packed_ice", "blue_ice", "blue_stained_glass", "red_stained_glass"],
        ["dirt_path", "farmland[moisture=7]", "coal_block", "redstone_block", "oak_stairs[half=top]"],
        ["oak_trapdoor[half=top]", "hopper", "barrier", "soul_sand", "honey_block"],
    ]
    steps = start() + [cmd("setblock 5 63 6 grass_block")]
    for z, row in enumerate(rows, 5):
        for x, block in enumerate(row, 5):
            steps.append(cmd(f"setblock {x} {64 if z == 6 else 63} {z} {block}"))
    return steps + [
        cmd("gamemode spectator @p"), tp(y=68, z=8.5, yaw=180, pitch=90), wait(18),
        key("F7"), wait(24), shot("dark_floor"),
        cmd("setblock 7 63 8 sea_lantern"), wait(24), shot("lit_floor"),
        cmd("setblock 7 63 8 coal_block"), wait(24), shot("restored_floor"),
        key("F7"), wait(7), shot("none"),
    ]

def controls():
    return start() + [
        tp(pitch=16), wait(8),
        key("ShiftLeft", "down"), state("client.key_shift_down", True),
        key("F7", "down"), wait(6), key("F9", "down"), wait(22),
        key("ShiftLeft", "up"), state("client.key_shift_down", False),
        wait(9), shot("both_held"), key("F9", "up"), key("F7", "up"), wait(8), shot("both_released"),
        key("KeyE"), wait(12), shot("inventory"),
        key("F7"), key("F9"), wait(5), key("Escape"), wait(12), shot("after_menu"),
        key("F7"), wait(6), shot("just_corners"),
        key("F9"), wait(5), key("F9"), wait(5), key("F9"), wait(8), shot("none"),
        state("client.key_shift_down", False), state("client.synth_queue_len", 0),
    ]

def rebind():
    # The fixed viewport, scale 2 and English locale give deterministic
    # buttons. Navigate the real Controls screen in a disposable profile.
    def click(x, y):
        return act(type="click", space="gui", x=x, y=y, button="left", action="tap")

    steps = start() + [tp(pitch=16), wait(10), key("Escape"), frames(35)]
    for x, y in [(268, 180), (397, 124), (400, 46)]:
        steps += [click(x, y), frames(35)]
    for _ in range(2):
        steps += [act(type="scroll", space="gui", x=270, y=265, dy=-110), frames(47)]
    steps += [
        shot("bindings"),
        click(395, 314), frames(35), key("KeyK"), frames(35),
        click(395, 294), frames(35), key("KeyJ"), frames(35), shot("rebound"),
    ]
    steps += [key("Escape"), frames(35)] * 4
    return steps + [
        wait(12), key("F7"), key("F9"), wait(11), shot("old"),
        key("KeyK"), wait(18), shot("new_light"), key("KeyJ"), wait(8), shot("new_border"),
        key("KeyK"), wait(5), key("KeyJ"), wait(6), key("KeyJ"), wait(6), key("KeyJ"), wait(6),
        shot("none"), state("client.synth_queue_len", 0),
    ]

def change(key, value):
    return {"type": "config", "key": "moreoverlays." + key, "value": value}

def remap():
    return start() + [
        tp(pitch=16), wait(10), change("controls.light_key", "K"), change("controls.chunk_key", "J"),
        wait(10), key("F7"), key("F9"), wait(12), shot("old"),
        key("KeyK"), wait(18), shot("remapped_light"), key("KeyJ"), wait(10), shot("remapped_border"),
        key("KeyK"), wait(5), key("KeyJ"), wait(6), key("KeyJ"), wait(6), key("KeyJ"), wait(6),
        change("controls.light_key", "OFF"), wait(6), key("KeyK"), wait(10), key("F7"), wait(8),
        shot("none"), state("client.synth_queue_len", 0),
    ]

def biomes():
    def field(name):
        return cmd("fillbiome -12 58 -14 26 71 25 minecraft:" + name)

    return start() + [
        key("F7"), wait(22), shot("plains"), field("mushroom_fields"), wait(23), shot("mushroom"),
        field("deep_dark"), wait(23), shot("deep"),
        key("F7"), wait(5), key("F7"), wait(18), shot("fresh"),
        change("lightoverlay.ignoreSpawnList", "true"), wait(18), shot("ignore"),
        change("lightoverlay.ignoreSpawnList", "false"), wait(18), shot("checked"),
        field("plains"), wait(21), shot("returned"), key("F7"), wait(5), shot("none"),
    ]

def reload():
    return start() + [
        key("F7"), wait(12), shot("active"),
        change("lightoverlay.spawn_numbers", "true"), wait(12), shot("modified"),
        change("rendersettings.spawn_night_color", "65535"), wait(12), shot("colored"),
        key("F7"), wait(7), shot("none"),
    ]

def custom():
    return start() + [
        cmd("gamemode spectator @p"), tp(y=68, z=8.5, yaw=180, pitch=90), wait(12),
        key("F7"), wait(25), shot("cyan"),
        key("F7"), tp(pitch=16), wait(10),
        key("F9"), wait(6), shot("orange"), key("F9"), wait(6), shot("magenta"),
        key("F9"), wait(5), key("F9"), wait(7), shot("none"),
    ]

def dimensions():
    steps = start() + [
        cmd("gamemode spectator @p"), tp(-513.5, 84, -17.5, -145, 16), wait(34),
        cmd("fill -536 83 -39 -491 83 5 stone"), wait(20),
        key("F7"), wait(9), key("F9"), wait(5), key("F9"), wait(5), key("F9"), wait(14),
        shot("far_negative"), key("F1"), wait(6), shot("hidden"), key("F1"), wait(5),
    ]
    for dim, y in (("the_nether", 150), ("the_end", 130), ("overworld", 64)):
        steps += [
            cmd(f"execute as @a[limit=1] in minecraft:{dim} run tp @s 7.5 {y} 3.5 0 36"),
            wait(50),
        ]
        if dim != "overworld":
            steps += [
                cmd(f"execute in minecraft:{dim} run fill -10 {y-1} -15 25 {y-1} 22 smooth_stone"),
                wait(18), shot(dim + "_off"), key("F7"), wait(20), shot(dim),
                key("F9"), wait(5), key("F9"), wait(5), key("F9"), wait(12), shot(dim + "_region"),
            ]
    return steps + [shot("none")]

def travel():
    # A 576 block jump reuses the same circular tile slots well outside the
    # render distance. Use frame waits while the server tick clock is frozen.
    return start() + [
        cmd("gamemode spectator @p"), tp(y=68, pitch=90), wait(12), key("F7"), wait(16), shot("near"),
        tp(x=583.5, y=68, pitch=90), wait(38), shot("far_empty"),
        cmd("fill 560 63 -24 607 63 31 smooth_stone"), wait(18), shot("far_built"),
        cmd("tick freeze"), frames(210), shot("frozen"), key("F7"), frames(210), shot("frozen_off"),
        cmd("tick step 2"), frames(210), key("F7"), frames(210), shot("stepped"),
        cmd("tick unfreeze"), wait(12),
        cmd("fill 560 63 -24 607 63 31 air"), wait(18), shot("far_removed"),
        tp(y=80, pitch=90), wait(36), shot("limit"), tp(y=81, pitch=90), wait(9), shot("outside"),
        tp(y=68, pitch=90), wait(16), shot("home"), key("F7"), wait(8), shot("none"),
    ]

def pair():
    # Optional compatibility exercise against the separately installed JEI adapter.
    def double_click(x):
        return act(type="sequence", actions=[
            {"type": "click", "button": "left", "x": x, "y": 339, "space": "gui", "action": action, "tick": i}
            for i, action in enumerate(["down", "up", "down", "up"])
        ])

    def click(x):
        return act(type="click", x=x, y=339, button="left", action="tap", space="gui")

    return start() + [
        change("controls.light_key", "K"), change("controls.chunk_key", "J"), wait(10),
        cmd("give @p iron_ingot 2"), cmd("give @p diamond 3"), cmd("gamemode survival @p"), wait(14),
        key("KeyE"), wait(12), shot("inventory"),
        click(516), wait(4), act(type="type_text", text="iron"), wait(12), shot("filter"),
        double_click(516), wait(10), shot("highlight"), double_click(424), wait(9), shot("rim"),
        click(520), frames(3), click(520), wait(8), shot("quick"),
        key("Escape"), wait(3), key("Escape"), wait(9), shot("game"),
        key("KeyK"), wait(18), shot("solo"), key("KeyK"), wait(10), shot("none"),
    ]

def multiplayer():
    def server(text):
        return {"type": "server_cmd", "text": text, "wait_ms": 500}

    def capture(name):
        return [
            {"type": "wait", "ms": 1100}, {"type": "wait", "frames": 20, "timeout_ms": 30000},
            {"type": "screenshot", "file": name + ".png"},
        ]

    def tap(button):
        return {"type": "key", "key": button, "action": "tap"}

    def clean():
        return [
            {"type": "assert_state", "path": "active_mods", "equals": 1},
            {"type": "assert_state", "path": "quarantined_count", "equals": 0},
            {"type": "assert_state", "path": "trap_count", "equals": 0},
            {"type": "assert_state", "path": "client.ready", "equals": True},
        ]

    steps = [
        server("gamemode creative @a"), server("fill -24 83 -24 31 83 31 smooth_stone"),
        server("tp @a 7.5 84 3.5 0 38"),
    ]
    steps += clean() + capture("off") + [tap("F7")] + capture("on")
    steps += [server("setblock 7 84 6 torch")] + capture("lit")
    steps += [server("setblock 7 84 6 air")] + capture("relit")
    steps += [server("tp @a 7.5 84 3.5 0 16"), tap("F9")] + capture("both") + clean()
    steps += [{"type": "disconnect"}, {"type": "reconnect"}] + clean() + capture("none")
    return {
        "name": "moreoverlays_client_only",
        "forbid_logs": ["BMOD_TRAP", "SVC_ERR_DENIED", "CMD_EXEC_FAIL", "QUARANTINE"],
        "expect_shots": ["off.png", "on.png", "lit.png", "relit.png", "both.png", "none.png"],
        "steps": steps,
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    dest = parser.parse_args().out
    dest.mkdir(parents=True, exist_ok=True)
    for case in [render, digits, surfaces, controls, rebind, remap, biomes, reload, custom, dimensions,
                 travel, multiplayer]:
        name = case.__name__
        data = case() if case is multiplayer else scenario(name, case())
        (dest / (name + ".json")).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    optional = scenario("pair", pair(), ("moreoverlays", "jei"))
    (dest / "pair.json").write_text(json.dumps(optional, indent=2) + "\n", encoding="utf-8")

if __name__ == "__main__":
    main()
