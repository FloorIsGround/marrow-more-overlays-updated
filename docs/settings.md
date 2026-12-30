# Client settings

Use the built-in Marrow settings screen or the profile's `config/moreoverlays.bcfg`. Each line has the form `key = value`. The mod reads these preferences on the first client tick and on a settings reload. A changed setting clears cached light readings without turning off either overlay.

## Input

| Setting | Default | Meaning |
| --- | --- | --- |
| `controls.light_key` | `F7` | Toggle crosses or numbers. |
| `controls.chunk_key` | `F9` | Advance to the next chunk mode. |

Use a single letter, a digit, a function key from F1 to F25, or `OFF`. Letter case is flexible for letters and function keys. Use `OFF` or `off` to unbind. Conflicting keys can activate several features at once. The alternative Minecraft Controls profile uses the game's key mappings and omits these two settings.

## Light and surfaces

| Setting | Default | Meaning |
| --- | --- | --- |
| `lightoverlay.spawn_numbers` | `false` | Show block light numbers, including green readings on sufficiently lit surfaces. |
| `lightoverlay.hrange` | `16` | Include this many blocks along each horizontal axis, from 0 to 32. The default covers 33 by 33 blocks. |
| `lightoverlay.uprange` | `4` | Include positions up to this many blocks above the player's feet, from 0 to 32. |
| `lightoverlay.downrange` | `16` | Include positions down to this many blocks below the player's feet, from 0 to 32. |
| `lightoverlay.ignoreLayer` | `false` | Relax the two-block clearance check for dark spaces. |
| `lightoverlay.ignoreSpawnList` | `false` | Skip the port's client-side biome exclusions. |
| `lightoverlay.simpleCheck` | `false` | Accept sturdy support faces without checking special cases such as glass and bedrock. |
| `lightoverlay.saveLevel` | `1` | Block light threshold, from 1 to 16. The spelling follows the reference. |
| `lightoverlay.update_interval_frames` | `1` | Rendered frames between batches of up to four tiles, from 1 to 120. A larger value can leave a changed light level visible longer. |

For a qualifying position, green means block light meets the threshold. Otherwise yellow means sky light meets it and red means both sources fall below it. Crosses omit green. A displayed number always reports block light. Sky light in this test represents the available sky contribution, so an open-air zero can remain yellow at night.

On a sturdy support, a lit space can show a reading even when a dark space over the same block would be excluded. For example, the default check suppresses dark glass and bedrock. A nearby torch can put green numbers on both.

## Chunks and drawing

| Setting | Default | Meaning |
| --- | --- | --- |
| `chunkbounds.radius` | `1` | Extra chunks on each side for red corners, from 0 to 8. The default outlines a 3 by 3 square of chunks. |
| `chunkbounds.middle` | `true` | Draw the current chunk's center column at local X and Z of 8. |
| `rendersettings.chunk_edge_color` | `16711680` | Corner columns, red. |
| `rendersettings.chunk_grid_color` | `65280` | Chunk and region grids, green. |
| `rendersettings.chunk_mid_color` | `16776960` | Center column, yellow. |
| `rendersettings.spawn_always_color` | `16711680` | Low block light and low sky light, red. |
| `rendersettings.spawn_night_color` | `16776960` | Low block light with enough sky light, yellow. |
| `rendersettings.spawn_safe_color` | `65280` | Sufficient block light, green. |
| `rendersettings.spawn_line_width` | `2.0` | Cross width setting from 0 to 16. Zero hides crosses. Positive values use a quarter of the setting in framebuffer pixels, with a minimum of one pixel. |
| `rendersettings.spawn_number_scale` | `0.07` | Blocks per font pixel, from 0.005 to 0.5. |

Colors are decimal RGB integers from 0 to 16777215. For example, cyan is `65535` and magenta is `16711935`. The default cross width matches the one-pixel diagonals measured in the reference.

The port bounds large settings to keep the scan and render work finite. It does not import old TOML files, the upstream migration flag or JEI's search settings.
