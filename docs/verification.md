# Verification and limits

The target is Minecraft 26.4.1 with Marrow 0.3.25 and Blood 0.0.26. The [reference](provenance.md) ran separately under NeoForge on Minecraft 26.1.2. All worlds used for these checks were disposable.

## Local checks

On Linux, put the matching `marrow`, `blood` and `clang-blood` on your path. The check script looks for the SDK and runtime library alongside the Marrow binary. Set `MARROW_SDK`, `MARROW_DLL` or `BLOOD_CC` to override those locations. Run

```sh
tools/check.sh --bench
```

The script stages a temporary Blood workspace, checks the package graph and sandbox, runs tests, generates both input profiles, packs the source and language layers, compiles the default client image and validates the driver fixtures. Omit `--bench` to skip timings. [The archive check](../tools/verify_package.py) compares the packaged files to the source, checks the image digest, side, version and permissions, and rejects content definitions or a nonzero required pack hash in the default image.

| Check | Observed result |
| --- | --- |
| Blood type check and lint | Passed, zero lint findings |
| Blood tests | 18 passed, including a separate optimized run with memory guards |
| Seed sweep | 256 seeds each for coordinates, input streams and scan windows |
| Blood VM fuzz | 512 scan-window candidates passed |
| Marrow check and test | Strict wiring and sandbox passed. All 18 tests passed in each input profile. |
| Pack and fuse | Source, MIT notices and English language layer verified. One client mod, no default content definitions. |
| Marrow fuzz | 30 runs of 50 actions, seed 391382, fault rate 0.1, zero traps or violations locally and on three fleet hosts |

Marrow's general inventory fuzzer found **zero registered blocks** in this client package. It is a load and stability check. The seeded input tests, scanner comparisons and real rendered frames cover the overlay behavior.

## Render and input checks

The client scenarios use a 1280 × 720 framebuffer, GUI scale 2 and controlled camera poses. Each run requires strict input and logs, zero traps, zero quarantined mods and the expected active mod count. The log exceptions in [the fixture generator](../tests/scenarios.py) are limited to the offline client's account and Realms lookups. [The frame checker](../tests/check_frames.py) verifies the driver report and examines the PNGs directly.

| Case | What was verified |
| --- | --- |
| `render` | Ran on two Linux renderers and Windows. F7 on press, no repeat on hold or release, torch placement and removal, roof changes, F9 cycle, negative region and cleanup. |
| `digits` | Torch falloff, removal, red under a roof, world-fixed orientation across three yaw angles. |
| `surfaces` | A 5 by 5 matrix before, during and after lighting, including glass, bedrock, snow, slabs, rails, leaves, stairs and ice. |
| `controls` | Simultaneous F7 and F9 with Shift held and released, inventory suppression, independent toggles, empty input queue. |
| `remap` | Reassigned K and J through the default profile, rejected old keys and disabled the light key. |
| `rebind` | Used the optional profile's real Controls screen, changed F7 and F9 to K and J, verified both old keys stopped and both new keys worked. |
| `reload`, `custom` | Live crosses-to-numbers and color changes, a separate client settings file, reduced radius, wider lines, non-default colors and no center column. |
| `biomes` | Replaced plains with mushroom fields and deep dark, disabled and restored biome exclusions, then restored plains. |
| `dimensions` | Negative region coordinates, hidden HUD, reset at each dimension transition, dark Nether platform, sky-lit End platform and return to the Overworld. |
| `travel` | Jumped 576 blocks to an empty area that reuses the original cache slots, built and removed a floor, toggled while ticks were frozen, stepped twice and returned. The floor showed at 16 blocks below the player and disappeared at 17. |
| `pair` | Two active mods with [JEI 0.0.6](https://github.com/MarrowMC/jei/tree/920116f0af4d480166c76f0739d71d85381afb94). Iron search narrowed the item list. The remapped light key worked independently. Dimming remained unverified. |

For visual comparison, the reference viewport was 1152 × 720. The same field of view on the test client shifts the horizontal center by 64 pixels. At yaw 0° and pitch 16°, with the player at X = 7.5 and Z = 3.5, all six red corner lines and the yellow center column landed at the expected X coordinates. Crosses and grid spacing agreed within about one pixel on matched frames. The floor numbers point north even when viewed from the opposite side. At coincident edges the port gives the grid a solid green corner, where the reference can alternate red and green. Ground-level grid rows can also look more continuous.

### Multiplayer

The default client completed two joins and two clean exits per scenario with no server copy of the mod, both on a vanilla server and on a Marrow server with an empty mod list. The optional Minecraft Controls build passed the same test against a vanilla server. Each 40-step run checked active mod counts after joining and reconnecting, torch changes from the server and combined overlays. Captures showed the client returned with the overlays off. Three dedicated-server smoke tests also loaded the client package inertly and passed startup, player-list and strict error checks.

A control run with manifest key mappings on the client and an empty Marrow server found zero active mods after pack negotiation. The two key mappings add content definitions and a required pack hash. Marrow 0.3.25 can drop that image during [server pack synchronization](https://github.com/MarrowMC/marrow/blob/v0.3.25/site/content/docs/server-sync.md). The default profile reads the configured key press edges directly, has zero content definitions and a zero required pack hash. It never captures input or writes controls.

### Search compatibility

The JEI adapter owns its search field and the match list. There is no supported service in the tested adapter to retrieve them from another mod. This port leaves JEI untouched. In the paired test, two clicks inside the field, two clicks on its rim and two quick taps produced no gold search border and no change in the diamond slot after filtering for iron. The checker reports these observations separately. A passing pair test means filtering and independent light controls worked. It does not certify slot highlighting, custom-name searches or tooltip matching.

## Reproduce the client checks

Generate fixtures with `python3 tests/scenarios.py build/scenarios`. The test-only frame checker requires Python 3 and Pillow. Supply a disposable Minecraft 26.4.1 client with a functioning renderer. For example, with a locally configured Marrow game installation, run

```sh
marrow mc-driver --mc 26.4.1 --require-runtime --strict-input --strict-logs \
  --clot build/moreoverlays.clot --width 1280 --height 720 \
  --scenario build/scenarios/render.json --out-dir build/render
python3 tests/check_frames.py --expect render build/render
```

For fleet runs, set `CLIENT_HOST` to an available Linux slot in your own configured fleet. The following examples use disposable files and worlds.

```sh
marrow-fleet run --hosts "$CLIENT_HOST" --marrow-runtime 0.3.25 --kind client \
  --mod mod --mod-config tests/numbers.bcfg=moreoverlays.bcfg --schedule queue \
  --scenario build/scenarios/digits.json --scenario build/scenarios/surfaces.json \
  --expect-shot none.png --forbid-log BMOD_TRAP --forbid-log SVC_ERR_DENIED \
  --forbid-log CMD_EXEC_FAIL --out-dir build/numbers
python3 tests/check_frames.py --expect digits --expect surfaces build/numbers

marrow-fleet run --hosts "$CLIENT_HOST" --marrow-runtime 0.3.25 --kind multiplayer \
  --client-mod mod --client OverlayTest=build/scenarios/multiplayer.json \
  --mp-width 1280 --mp-height 720 --server-expect-log 'joined the game' \
  --server-forbid-log 'ERROR]' --forbid-log BMOD_TRAP --forbid-log SVC_ERR_DENIED \
  --out-dir build/multiplayer
python3 tests/check_frames.py --server marrow build/multiplayer
```

Repeat the multiplayer command in a fresh output directory with `--vanilla-server --server-forbid-log 'marrow:virtual'` and check it with `--server vanilla`. Use `tests/custom.bcfg` for `custom`, `build/controls` for `rebind`, and a separately assembled two-mod client for `pair`. All other single-player cases use default settings and `mod/`. Only run the scenarios in disposable profiles. They place and remove blocks, change biomes and switch dimensions.

## Scan cost and bounds

There is no scheduled tick service. With both overlays off the client checks keys and skips world reads and geometry. When enabled, the light scanner checks loaded chunks and consumes chunk changes. It refreshes up to four 8 × 8 tiles per eligible frame, prioritizing missing tiles. It also discards unloaded tiles on frames between batches. A gap in the chunk change history invalidates the cache.

The [benchmark](../tests/benchmark.blood) uses a simulated flat floor, nine loaded chunks and 1,089 numeric labels with the camera frustum disabled. An uncached reference reads 33 × 33 × 23 cells each pass, including two neighboring layers. A separate test compares the location, value and risk of every label against that reference.

| Fixture | Observed bulk reads |
| --- | --- |
| Cold cache | 25 tiles, 43,200 cells including margins, spread over seven batches |
| Following 53 unchanged frames | Zero additional tile reads |
| One-block move inside the same window | Zero additional tile reads |
| Eight-block move | Five new tiles |
| One changed interior chunk | Four tile refreshes |

One optimized seven-sample Blood run measured medians of 13.7 µs per warm cached pass and 1.14 ms per uncached pass. These timings include simulated reads and label construction. They exclude GPU work, client rendering, startup and the cold fill. They do not predict in-game frame rates.

The cache holds at most 81 tiles and 384 markers per tile. A frame submits at most 4,096 visible light markers. Large multi-level builds can reach those limits. The scanner skips unknown support states and unloaded blocks. It uses the local biome registry to exclude mushroom fields, deep dark and the void for unlit positions where that information is available. The reference sometimes kept markings in changed biomes. Client checks cannot reproduce a server's exact spawn list. The border renderer spans vanilla dimension heights and uses a 512-block vertical window in taller custom dimensions.
