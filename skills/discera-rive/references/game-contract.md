# The game contract

What a Rive Game must expose, and how Discera drives it during a round.

## Contents

- [The five properties](#the-five-properties)
- [How Discera finds them](#how-discera-finds-them)
- [The round, phase by phase](#the-round-phase-by-phase)
- [Finishing and the score](#finishing-and-the-score)
- [Time](#time)
- [What the player sees around the game](#what-the-player-sees-around-the-game)
- [Where else the game appears](#where-else-the-game-appears)
- [Accessibility](#accessibility)
- [Design checklist](#design-checklist)

## The five properties

A game has one view model with a default instance. Discera binds a fresh copy of that default instance each time the game opens, writes three properties into it, and reads two out.

| Role            | Standard name            | Kind    | Written by | Required |
| --------------- | ------------------------ | ------- | ---------- | -------- |
| Score           | `score`                  | number  | the file   | yes      |
| Finished        | `completed`              | boolean | the file   | yes      |
| Round phase     | `phase`                  | enum    | Discera    | yes      |
| Result received | `submissionAcknowledged` | boolean | Discera    | yes      |
| Time remaining  | `remainingSeconds`       | number  | Discera    | no       |

- The enum behind `phase` must contain the five values `ready`, `active`, `paused`, `locked`, and `results`, spelled exactly so. Extra values are allowed.
- Each role needs its own property. Two roles cannot share one.
- Property, artboard, state machine, and view model names need at least one visible character and at most 100 characters.
- The view model may hold other properties for the game's own use. Start their names with an underscore, as in `_done`, to keep them apart from the five roles.
- Discera never reads `phase`, `submissionAcknowledged`, or `remainingSeconds` back. Writing them from the file has no effect on the round.

## How Discera finds them

After upload, Discera's form inspects the file and fills in what is unambiguous:

- **Artboard**: selected when exactly one artboard has a state machine.
- **State machine**: selected when that artboard has exactly one.
- **View model**: selected when exactly one view model has a default instance.
- **Each role**: connected to the property with the standard name and the right kind. Without a standard name, it is connected only when exactly one unused property of that kind is left.
- **Game or Animation**: a new upload opens as a Game when the selected view model has an enum holding all five phase values, and as an Animation otherwise.

Anything the form cannot settle, the host must choose by hand. So the easiest file to upload has one playable artboard, one state machine, one view model, and the five standard names. The check script reports exactly what the form will do with your file.

Publishing can change this. A file published on a Rive plan with the splash screen also holds three artboards and a view model that Rive adds. With several playable artboards and two view models, the form selects nothing and opens the file as an Animation. The host then sets **How it plays** to Game and chooses your artboard, state machine, and view model; the five roles connect by name once the view model is chosen. Run the check with `--riv` on the published file to find out.

## The round, phase by phase

Discera writes `phase`, `submissionAcknowledged`, and `remainingSeconds` before the game's first frame is shown, and again whenever they change. The values a file authored into its default instance are never seen during a Run.

| `phase`   | When Discera writes it                                                                                                 | What the game should do                  |
| --------- | ---------------------------------------------------------------------------------------------------------------------- | ---------------------------------------- |
| `ready`   | During the countdown and the question preview, before play opens.                                                      | Show itself, take no input.              |
| `active`  | While this player may play.                                                                                            | Take input, keep score, end the game.    |
| `paused`  | While the host has paused the Run.                                                                                     | Freeze. Keep the score and all progress. |
| `locked`  | Once this player's score is on its way, accepted, or refused, or their time is up. Other players may still be playing. | Take no input. Keep showing the result.  |
| `results` | Once the round reaches its results.                                                                                    | Take no input.                           |

Three rules follow from this:

1. **Take input only while `phase` is `active`.** If `completed` turns true in any other phase, Discera ignores that finish. Because `completed` then stays true, no score is sent.
2. **`paused` is not the end.** The round returns to `active`, and the player continues from where they stopped.
3. **`locked` arrives per player.** A player who finishes early sees `locked` at once and waits there.

The starter game's Gate layer implements rule 1 by moving its hit areas off the artboard outside `active`. See [RML patterns](rml-patterns.md#the-gate).

## Finishing and the score

Discera watches `completed`. At the moment it turns true during `active`, Discera reads `score` from the same instance and sends it. That happens once per player per round.

- **Start unfinished.** A file whose `completed` is already true when it opens has not been played, and Discera ignores it.
- **Finish durably.** `completed` must stay true. A trigger or a one-frame pulse can be missed.
- **Write the final score no later than `completed`.** Writing both in the same frame is fine. A score written afterwards is not read.
- **Report a whole number from 0 to the item's highest valid score.** Discera rejects a fraction, a negative number, or a number above the maximum. It does not round or cap them, and the player then sees that the game's score was outside the round's limits. Cap and round inside the file.
- **Zero is a real result.** A finished game with score 0 is recorded as a completed game. A game that never finishes is recorded as no result.

The host sets the highest valid score per item: any whole number from 1 to 10,000, with 1,000 offered by default. Tell the host the number your game can reach.

Points work like this:

- With **Award points** on, the player earns exactly the reported score. No speed bonus, streak, multiplier, or power-up changes it.
- With it off, which is the default, the score is recorded and shown but adds nothing to the standings.
- A Run in No Scoring mode always awards zero.

Discera trusts the score the player's device reports and checks only its range. It tells hosts so. A game is therefore a poor way to decide a valuable prize.

## Time

- The host gives each game a time limit from 5 to 60 seconds. Left unset, the game uses the Activity's time per question, which is 30 seconds by default.
- A score counts only if it reaches Discera before the time limit. There is no grace period.
- **An unfinished game sends nothing.** When time runs out, or the host locks the round, Discera removes an unfinished game from the screen and tells the player that no score was sent.

So every game needs an ending that arrives by itself. Use one or more of these:

- **A fixed length.** The game runs its own clock, shorter than the time limit, and finishes when it ends. Tell the host what time limit to set: the game's length plus several seconds for loading and reading the instructions.
- **A goal.** The game finishes when the player reaches a target.
- **A last call.** Bind `remainingSeconds` and finish when it falls to 3. The starter game does this, so a player who is still tapping keeps what they have earned.

`remainingSeconds` counts down in whole seconds while the phase is `active` and holds still while `paused`. In the other phases its value means nothing: it is 0 on a player's device and the full time limit in rehearsal before Start. Always combine it with `phase` in a condition.

If a player reloads the page before their score is accepted, the game starts again from its default state with the time that is left. Progress inside the file is not saved, which is another reason to keep games short.

## What the player sees around the game

Discera draws these itself, outside the canvas. The file should not repeat them.

- The host's **Player instructions**, shown with the game and in its place if the file cannot load.
- A status line: that the game opens when the round starts, that the score is sent when the game ends, the received score, or why a score was not accepted.
- A **Send again** button when sending failed.
- The host's optional poster image while the file loads.
- For players who ask their device for reduced motion, a note that the game moves and has no reduced-motion version.

The file itself should show the player's score and a clear finished state. Lighting a mark when `submissionAcknowledged` turns true is a nice touch, not a requirement.

The file is never told who the player is, what their name is, or how others are doing.

## Where else the game appears

- **Rehearsal in the form.** The host plays the file on Discera's own player with a local clock, and can simulate accepted results, zero, maximum, and invalid scores, the deadline, and a file failure. Nothing is sent to a Run.
- **The room screen and the host's console** also show the game during the round, following the same phase. They never send a score.
- **Library cards, previews, the MC script, and printed documents** show only the title and instructions, never the file.

Only players who are still in the game play it. Eliminated players and observers do not.

## Accessibility

Discera's web player delivers no keystrokes to a file's own keyboard listeners. A keyboard or screen-reader user can play only through controls the file labels:

- Put a `SemanticData` with `role="button"` and a `label` on each control, and give its listener a semantic trigger beside the pointer trigger. Discera turns each one into a real button over the canvas.
- Hide the labelled controls while the game takes no input, so they leave the accessibility tree.
- Give each control a short label of its own.
- A game with labelled controls is announced as playable with a keyboard, touch, or a pointer. Without them, Discera says touch or a pointer only.

`rive docs semantics` covers the markup, and [RML patterns](rml-patterns.md#a-control-players-can-reach) shows the pair used by the starter game.

Also make every target big. The file is shown 16:9, so on a phone 360 points wide the whole canvas is about 360 by 200 points. A control 170 units wide on a 1280-unit artboard is roughly 48 points there, which is a comfortable minimum.

## Design checklist

- One artboard with one state machine, one view model with a default instance, the five standard names.
- `completed` starts false and has a single writer.
- Input is gated on `phase == active` and `completed == false`.
- The score is a whole number and cannot pass the highest valid score.
- The game ends by itself, with seconds to spare inside a time limit of at most 60 seconds.
- Pausing freezes the game without resetting it.
- Controls are large, labelled, and hidden while locked.
- No words in the artwork, no sound the game depends on, no links.
- The check script passes with `--play`.
