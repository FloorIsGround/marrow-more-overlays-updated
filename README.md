# More Overlays Updated for Marrow

An unofficial client-side port of [More Overlays Updated 1.24.4](https://www.curseforge.com/minecraft/mc-mods/more-overlays-updated/files/7951520) for Minecraft **26.4.1**. Version **0.1.0** uses Marrow **0.3.25** and Blood **0.0.26**. The package ID is `moreoverlays` and the source directory is [mod/](mod/).

<!-- release-gallery -->
![F7 marks spaces in the courtyard where daylight can raise the light level.](docs/media/crosses.png)

[Download 0.1.0](https://github.com/FloorIsGround/marrow-more-overlays-updated/releases/tag/v0.1.0) · Client only · [Release checks](release/README.md)

<details>
<summary>More gameplay screenshots</summary>

![The courtyard with the light overlay turned off.](docs/media/courtyard.png)

The courtyard with the light overlay turned off.

![The F9 grid traces two intersecting chunk walls.](docs/media/grid.png)

The F9 grid traces two intersecting chunk walls.

</details>

<!-- /release-gallery -->

## In game

| Key | What happens |
| --- | --- |
| **F7** | Toggle the light overlay. Red crosses mark dark spaces. Yellow crosses mark spaces where the sky can supply enough light during the day. |
| **F9** | Cycle through **CORNERS**, **GRID**, **REGIONS** and **NONE**. Red columns mark chunk corners. Yellow marks the center. Green lines show block spacing on chunk walls or chunk spacing on region walls. |

You can use both overlays together. Holding a key keeps the selected mode. A new press changes it. Opening a menu suppresses toggles. Changing worlds or dimensions clears both modes.

For numbers on the floor, enable **Show light levels** in the mod settings. Digits show the block light at your feet, from 0 to 15. The tops of the digits point north. A green number meets the configured light threshold. A torch can read 14 even in full daylight. Green indicates sufficient block light for this check. It does not guarantee safety from every mob.

In **REGIONS**, the HUD shows the current region file name. For example, block coordinates X = −514 and Z = −18 are in `region/r.-2.-1.mca`. F1 hides the label while the world lines stay visible.

## Build and use

Use [Marrow 0.3.25](https://github.com/MarrowMC/marrow/releases/tag/v0.3.25) with its matching SDK and the Blood compiler on your path. From the repository root, run

```sh
mkdir -p build/packages
marrow check mod --sandbox --strict-wiring --blood
marrow pack mod -o build/packages
marrow fuse mod --compile --check-sides --sandbox --exclude-tests --mc 26.4.1 -o build/moreoverlays.clot
```

For a source pack, include `mod/` as one mod directory. For a compiled client profile, use the resulting `build/moreoverlays.clot` on the platform where it was built. The server needs no copy. No scheduler, JEI installation or reference JAR is required.

### Keys and settings

Use Marrow's client settings or edit `config/moreoverlays.bcfg` in the client profile. For example, this assigns K and J and switches on the numbers option.

```ini
controls.light_key = K
controls.chunk_key = J
lightoverlay.spawn_numbers = true
```

Both bindings accept F1–F25, a letter, a digit or `OFF`. An invalid value falls back to the original key. The [settings guide](docs/settings.md) lists all 21 options.

**Optional Minecraft Controls profile.** Run `python3 tools/controls.py` and build `build/controls/` in place of `mod/` to put both bindings in **Options → Controls → Key Binds → More Overlays**. The two versions share an ID. Choose one per profile. On Marrow 0.3.25, declared key mappings can cause the client mod to unload when joining a Marrow server with a different pack. Use the default build for those connections. [Verification](docs/verification.md) explains the test and how to reproduce it.

### Compatibility

- This is a light and surface guide. It checks client-visible blocks, headroom and a few vanilla biome exclusions. Server spawn lists, per-entity rules, mob caps and datapack overrides can give different results.
- [Marrow JEI](https://github.com/MarrowMC/jei) also listens for F7 and F9. Assign different keys to this mod when using them together. Its search and inventory matching belong to JEI. The tested adapter exposes no supported query or match service, and this port does not add JEI search dimming. Filtering worked in the joint test. Double-clicking did not produce a visible search border or dim the nonmatching item.
- A bounded cache fills progressively. Changes can take several frames to appear. See [scanner limits and test evidence](docs/verification.md).

## Credits and license

The original More Overlays is by feldim2425. Thanks to r8420 (RiDGo8) and the contributors to [More Overlays Updated](https://github.com/r8420/MoreOverlays-updated). This independent Blood implementation is unaffiliated with those authors, MarrowMC and Mojang.

The port is [MIT licensed](LICENSE). The [upstream MIT notice](mod/LICENSE-UPSTREAM) is included with the package. See [provenance](docs/provenance.md) for the exact reference, observation method and asset policy.
