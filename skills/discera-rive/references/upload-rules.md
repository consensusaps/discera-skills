# What the upload accepts

Discera inspects every uploaded `.riv` on its server before storing it. The file name and the browser's preview decide nothing. This page lists each rule, the message a host sees when a file breaks it, and the fix.

## Contents

- [The limits](#the-limits)
- [Refusals and their fixes](#refusals-and-their-fixes)
- [Features and the pinned runtime](#features-and-the-pinned-runtime)
- [Scripts, shaders, sound, and links](#scripts-shaders-sound-and-links)
- [What the check script covers](#what-the-check-script-covers)

## The limits

| Rule                  | Limit                                                                                           |
| --------------------- | ----------------------------------------------------------------------------------------------- |
| File                  | A Rive runtime export (`.riv`), at most 5 MB.                                                   |
| Playable scene        | At least one artboard with a state machine. Both need a name.                                   |
| Names                 | Artboard, state machine, view model, and bound property names: 1 to 100 characters, not blank.  |
| Assets                | Every asset embedded in the file. Nothing hosted on a CDN or referenced from outside.           |
| Asset kinds           | PNG, JPEG, or WebP images, fonts, audio, Luau scripts, and custom shaders. No other data files. |
| Images                | Each edge at most 4,096 px. All images together at most 16,777,216 pixels.                      |
| Objects               | At most 200,000 objects, counting every copy of a nested artboard.                              |
| Scripts               | Luau only. No WebAssembly script modules.                                                       |
| Text from templates   | No string-template converters.                                                                  |
| Features              | Only object types the pinned Rive web runtime can create. See below.                            |
| Size of the name list | The artboards, state machines, view models, and properties together fit in 64 KB of names.      |

The 16,777,216-pixel budget equals one 4,096 by 4,096 image. Several large images use it up quickly.

## Refusals and their fixes

Discera shows the host a message that starts with one of these lines. Match it to the fix.

| The host sees                                                                                          | Cause                                                                        | Fix                                                                                                                                  |
| ------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| "Upload a compatible, non-empty .riv export within the file limit. Embed all assets and export again." | The file is over 5 MB, is empty, or could not be read after upload.          | Shrink or drop embedded images, fonts, and audio. `rive <folder> --verify` names the largest assets when the build is large.         |
| "The file is not a Rive runtime export."                                                               | A `.rev`, `.rml`, or other file was uploaded.                                | Upload the `.riv` that `rive <folder> --publish` writes to `build/`.                                                                 |
| "The file uses a Rive format version Discera cannot play."                                             | The file is not in Rive format version 7.                                    | Publish again with a current Rive CLI or Editor.                                                                                     |
| "The Rive file is damaged or incomplete."                                                              | The file was cut short or altered after export.                              | Publish again and upload the new file untouched.                                                                                     |
| "The file uses a Rive feature (object type N) newer than the Rive runtime Discera plays (version X)."  | The file contains an object the pinned runtime cannot create.                | Run the check script with `--explain-type N` to get the feature's name, remove it, and publish again.                                |
| "The file needs a named artboard with a named state machine."                                          | No artboard has a state machine, or a name is blank or too long.             | Add a `StateMachine` to the artboard and name both.                                                                                  |
| "The file contains an unreadable image or an asset type Discera does not support."                     | An image is not PNG, JPEG, or WebP, or the project embeds another data file. | Convert the image. Remove data files that scripts load by name; the CLI embeds any other file type as a blob, which Discera refuses. |
| "Every asset must be embedded in the file."                                                            | An asset is set to Hosted or Referenced.                                     | Set every asset to Embedded. A Rive CLI project embeds assets by default.                                                            |
| "The file contains images that are too large."                                                         | An edge is over 4,096 px, or the images total over 16,777,216 pixels.        | Scale images down or use fewer.                                                                                                      |
| "The file creates too many objects."                                                                   | Over 200,000 objects, usually from nested artboards repeated many times.     | Simplify the artboards or nest fewer copies.                                                                                         |
| "The file runs WebAssembly scripts, which Discera can't stop if they loop."                            | The project uses `scripting: wasm` or AnimaScript (`.as`) files.             | Use Luau scripts with the default `scripting: bytecode`, or no scripts.                                                              |
| "The file uses string templates that can create too much text during playback."                        | The file has a string-template converter.                                    | Remove it. Show numbers with shapes, or bind plain strings.                                                                          |
| "The file has too many scene names or game properties."                                                | The list of names is over 64 KB.                                             | Remove unused artboards, view models, and properties, or shorten names.                                                              |

After the upload is accepted, the form can still stop a save with a field message:

- "Choose an artboard from this file." or "Choose a state machine from this artboard.": the file has more than one, so the host must pick. One playable artboard with one state machine needs no choice.
- "Choose a view model that has a default instance.": add a `ViewModelInstance` to the game's view model.
- "Choose a matching property from this file.": a role has no property of the right kind. See [the game contract](game-contract.md#the-five-properties).
- "Already used for another binding.": two roles point at one property.
- "This enum must include ready, active, paused, locked, and results.": add the missing values to the phase enum.

## Features and the pinned runtime

Discera plays uploads on one pinned version of Rive's web runtime, currently **2.51.0**, and raises it deliberately. The Rive CLI and Editor move faster, so they can produce objects that runtime does not know. Discera refuses such a file and names the object type by number.

Types newer than the pinned runtime, as of this skill's version:

| Object type | Rive type              | What it is                                     |
| ----------- | ---------------------- | ---------------------------------------------- |
| 199         | `ScriptInputComponent` | A scene object handed to a script as an input. |
| 207         | `TextStyleDecoration`  | Underline and strikethrough on text.           |

Everyday building blocks are all supported: shapes, paints, gradients, text with embedded fonts, images, layouts, nested artboards, animations, state machines, listeners, view models, data binding, converters and formulas, semantic data, and focus.

The check script reads the list of supported types from `scripts/discera_rive_limits.json`. When the upload names a type the script did not flag, the CLI is newer than this skill: update the skill, and remove the feature meanwhile.

## Scripts, shaders, sound, and links

- **Luau scripts and custom shaders are accepted.** The web runtime runs only signed scripts, so a file with scripts must come from `rive <folder> --publish`.
- **Scripts run on the player's device.** A heavy script makes the whole game slow on a phone. Prefer state machines, data binding, and listeners, and keep any script's per-frame work small.
- **WebAssembly script modules are refused**, which rules out AnimaScript.
- **Sound stays muted** on every screen. Embedded audio is accepted but nobody hears it, so nothing in the game may depend on it.
- **Open URL events do nothing.** Links never open.
- **No network.** Hosted assets are refused at upload, and scripts cannot fetch.
- **No gamepad input.** Pointer, touch, and labelled controls are the inputs.
- **A file's own keyboard listeners receive no keys.** See [accessibility](game-contract.md#accessibility).

## What the check script covers

`scripts/check_rive_for_discera.py` catches these before upload: a build that fails, no playable scene, bad names, the game-data properties, WebAssembly scripting, string templates, blob assets, the two newer object types, image sizes, and the object count. With `--riv` it also checks the published file's size and format.

With `--riv` it also recognises a file published with Rive's splash screen, which Discera accepts but cannot set up by itself; see [how Discera finds the properties](game-contract.md#how-discera-finds-them). It does not read the rest of the published file, and it does not replace Discera's own inspection. The upload has the last word.
