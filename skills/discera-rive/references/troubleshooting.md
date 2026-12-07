# Troubleshooting

Find the symptom, then the cause. Run `scripts/check_rive_for_discera.py <folder> --play …` first: it finds most of these by itself.

## Contents

- [The upload is refused](#the-upload-is-refused)
- [The form will not save](#the-form-will-not-save)
- [The game sends no score](#the-game-sends-no-score)
- [The score is wrong or rejected](#the-score-is-wrong-or-rejected)
- [The game will not take input](#the-game-will-not-take-input)
- [It looks wrong in Discera](#it-looks-wrong-in-discera)
- [The Rive CLI gets in the way](#the-rive-cli-gets-in-the-way)

## The upload is refused

Match the host's message in [what the upload accepts](upload-rules.md#refusals-and-their-fixes).

When the message names an object type by number:

```bash
python3 scripts/check_rive_for_discera.py --explain-type 207
```

That prints the Rive type behind the number and whether Discera's runtime can play it. Remove the feature, check, and publish again.

## The form will not save

| Message                                                              | Fix                                                                                                                                                                                                                                                                  |
| -------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| "Choose an artboard from this file."                                 | Several artboards have a state machine. The host picks one, or you leave only one playable.                                                                                                                                                                          |
| "Choose a state machine from this artboard."                         | The artboard has several. The host picks one, or you keep one.                                                                                                                                                                                                       |
| "Choose a view model that has a default instance."                   | Add a `ViewModelInstance` inside the `ViewModel` and point `defaultInstanceId` at it.                                                                                                                                                                                |
| "Choose a matching property from this file."                         | A role has no property of the right kind, or Discera could not tell which one. Use the standard names.                                                                                                                                                               |
| "Already used for another binding."                                  | Two roles point at one property. Give each role its own.                                                                                                                                                                                                             |
| "This enum must include ready, active, paused, locked, and results." | Add the missing values to the phase enum. The value keys must match exactly.                                                                                                                                                                                         |
| The file opens as an Animation, not a Game.                          | No view model was selected, or its enum lacks a phase value. A file published with Rive's splash screen has two view models and four artboards, so nothing is selected: the host sets How it plays to Game and chooses your artboard, state machine, and view model. |

## The game sends no score

The player sees "Time's up. No score was sent." or the result stays "Not submitted" in rehearsal.

- **The game never finished.** `completed` did not turn true before time ran out. Give the game an ending that arrives by itself: see [time](game-contract.md#time).
- **The game finished outside `active`.** A `completed` that turns true during `ready`, `paused`, `locked`, or `results` is ignored. Put the `phase == active` condition on every way of finishing.
- **`completed` started true.** Its default must be false. A file that opens finished has not been played.
- **`completed` flickered.** It turned true and fell back. Give it one writer and no way back: see [one writer for completed](rml-patterns.md#one-writer-for-completed).
- **The write never happened.** A bind that should write needs `direction="true"`. Without it the bind reads, and nothing reports the mistake.
- **The score arrived too late.** It must reach Discera before the time limit. Finish with a few seconds to spare.
- **The player is not playing.** Only players still in the game get one. Eliminated players and observers watch.

To see what the file really does, dump its data after your inputs:

```bash
rive my-game --quiet --data-dump=- --data=phase=active --advance=2 \
  --semantic-action=tap@Tap --advance=2 --semantic-action=tap@Done --advance=3
```

## The score is wrong or rejected

- **"The game reported N, which is outside this round's limits"**: the score was above the item's highest valid score, negative, or not a whole number. Cap and round inside the file, or raise **Highest valid score** to what the game can reach.
- **The score is lower than what the player saw.** The score was still changing after `completed` turned true. Discera reads it at that moment. Write the final score first, or in the same frame.
- **The player got zero points for a good score.** **Award points** is off, or the Run is in No Scoring mode. The score is still recorded.
- **Every player gets the same odd score.** A converter is feeding a constant. A listener that changes a value needs two binds: a read with the converter, and a write. See [scoring with a cap](rml-patterns.md#scoring-with-a-cap).

## The game will not take input

- **In rehearsal, before Start.** The phase is `ready`. Press **Start**.
- **In the Rive preview window.** The file's default `phase` is not `active`. Set the default to `active`; Discera overwrites it anyway.
- **A control works with a click but not from the keyboard.** The listener's target must be the node that directly holds the `SemanticData`, and the listener needs a `ListenerInputTypeSemantic` with a `SemanticInput`. `rive inspect` reports both mistakes.
- **A control is dead in one spot, or two things happen at once.** Every listener under the pointer fires. Move hit areas that should be off to a far-away `x`; opacity 0 does not switch them off.
- **Keyboard listeners in the file do nothing.** Discera's web player sends no keys to them. Use labelled controls.
- **A target scores twice, or stops working when another layer changes.** Two layers are keying the same property, and the later one wins. See [a target that works once](rml-patterns.md#a-target-that-works-once).
- **The game ignores input after a pause.** The gate did not return to `Playing`. It needs a transition back when `phase` equals `active` and `completed` is false.

## It looks wrong in Discera

- **Bars beside the file.** The artboard is not 16:9. Use 1280 by 720.
- **Too small to tap on a phone.** Make controls at least 170 units wide on a 1280-unit artboard.
- **The colours clash with the theme.** The file does not read the Discera theme. Choose colours that work on light and dark backgrounds, or give the artboard its own opaque backdrop.
- **Nothing is drawn where the artboard is transparent.** Additive blending draws nothing on a transparent artboard on the web. Give it an opaque backdrop.
- **The opening of an animation is skipped.** A web page can advance most of a second on its first frame. Do not put anything essential in the first half second.
- **An animation is frozen.** The viewer's device asks for reduced motion, so Discera holds the opening frame. Make that frame a complete picture.
- **A step flashes a half state.** A one-frame change keyed as a ramp shows its middle on the web. Use `hold` keys.
- **No sound.** Sound is always muted.
- **Text is in the wrong language.** The file cannot follow the Run's language. Move the words into the title and instructions.

The Rive preview and screenshots use Rive's native player, not the web player Discera uses. Rehearsal in Discera is the real test.

## The Rive CLI gets in the way

- **`Not logged in. Run: rive login`** (exit code 3): `--publish` needs a session. Ask the user to run `rive login` and approve the code in a browser.
- **Exit code 8**: the CLI is older than Rive allows. Run `rive update`.
- **Exit code 9**: the Workspace has used its monthly allowance of publishes. Wait for the reset, or the user upgrades the plan.
- **Exit code 10**: the user edits in several Workspaces and has not chosen one. `rive workspace` lists them; `rive workspace <id>` chooses.
- **`watermarked:` in the output**: the Workspace's plan adds Rive's splash screen to published files. Tell the user.
- **`rive docs` says the documentation was not found**: the CLI looks for it beside its binary. Reinstall the CLI, or set `RIVE_DOCS_DIR` to the folder that holds its `docs`.
- **A semantic action fails with an unknown label**: the control is hidden or the label differs. `rive <folder> --semantics=- --data=phase=active --advance=2` lists the labels.
- **`--data` reports no property at this path**: the artboard is not bound to the view model, or the name is misspelled. Set `viewModelId` and `viewModelInstanceId` on the artboard.
- **Screenshots come out blank**: this can happen on a machine with no GPU. The data and semantics checks still work. Look at the file in the preview window or in rehearsal.
