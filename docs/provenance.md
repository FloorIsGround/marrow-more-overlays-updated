# Provenance

## Behavior reference

[More Overlays Updated](https://www.curseforge.com/minecraft/mc-mods/more-overlays-updated) is maintained by r8420 (RiDGo8) and contributors, building on feldim2425's More Overlays. The behavior target is [NeoForge 1.24.4 for Minecraft 26.1.2](https://www.curseforge.com/minecraft/mc-mods/more-overlays-updated/files/7951520), CurseForge project 391382, file 7951520.

| Reference property | Value |
| --- | --- |
| Filename | `moreoverlays-1.24.4-mc26.1.2-neoforge.jar` |
| SHA-256 | `c493dc1570d008c5a9fb55466fc3b35b25a43d4250956a837365ea3648dc9df1` |
| Original copyright | © 2016 feldim2425 |
| License | [MIT text on CurseForge](https://www.curseforge.com/minecraft/mc-mods/more-overlays-updated/license) and [pinned license in the upstream repository](https://github.com/r8420/MoreOverlays-updated/blob/8f07f290304a88d8f80749dc5e1aec3bee85450c/LICENSE.md) |

The file was hashed and run as an opaque mod in a disposable NeoForge client. Observations covered generated settings, press and release behavior, visible labels, geometry, colors, light falloff and surface selection. The reference used a flat world with controlled camera poses, lighting, block types and dimensions. The [original MIT notice](../mod/LICENSE-UPSTREAM) travels with the source.

## Implementation

The Blood source was written independently against Marrow's public SDK. No Java source, bytecode, translations, images, icons or other resources were extracted from the reference. The project uses native line, world-text and HUD calls. Minecraft supplies its font at runtime. The three English key mapping strings were written for the optional Controls profile.

The [Marrow JEI adapter at 920116f](https://github.com/MarrowMC/jei/tree/920116f0af4d480166c76f0739d71d85381afb94) was inspected for integration points and tested separately alongside the port. No adapter code or assets are included. There is no runtime dependency on it.

The repository contains the implementation, license notices, documentation and reproducible fixtures. Game distributions, the reference mod, client profiles, worlds, logs and captured frames are excluded. See [verification](verification.md) for measurements and known differences.
