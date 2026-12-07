---
name: discera-rive
description: Create Rive files (.riv) that work in Discera, the live event engagement platform. Covers both kinds of Rive item, an Animation that plays on the room screen and a Game that each player plays on their own device and that reports a score, along with what Discera's upload accepts, the five game-data properties a game must expose, the round rules a game must follow, building and checking the file with the Rive CLI, and what the host enters in Discera. Use whenever someone wants to make, adapt, check, fix, or upload a Rive animation, mini-game, or interactive experience for Discera; asks why Discera refused a .riv or why a Rive Game sent no score; or mentions Rive together with Discera, a quiz, an Activity, or a Run, even if they don't say "skill".
compatibility: Needs the Rive CLI (macOS on Apple silicon, Linux x86_64, or Windows) and Python 3.8+ for the check script. Publishing the final .riv needs a Rive account.
license: MIT
metadata:
  author: Discera
---

# Rive files for Discera

A Discera host can add a **Rive** item to an Activity and upload a `.riv` file. It plays in one of two ways:

- **Animation**: plays on the room screen while players watch. It takes no input.
- **Game**: every player plays it on their own device, and the file reports each player's score to Discera.

Discera marks both as Experimental. You build the file with the Rive CLI; the host uploads it in their browser. Discera has no API for uploads, so your job ends with a checked `.riv` and the values the host types into the form.

## How Discera plays an uploaded file

Read this first. Most design mistakes come from assuming the file controls more than it does.

- **Discera decides when.** For a game, Discera writes the round phase into the file and reads the score out. The file never starts or ends the round.
- **The file runs in a 16:9 frame**, scaled to fit. On a phone held upright that frame is small, so controls must be large.
- **Sound is muted.** Links do not open. The file cannot reach the network or read a gamepad.
- **The file carries its own colours.** It does not read the Discera theme.
- **The file cannot follow the Run's language.** Keep words out of the artwork. The host writes the title and instructions in Discera, where they are shown beside the file and in its place if it cannot play.
- **Everything is embedded** in one file of at most 5 MB.
- **Discera plays files on a pinned Rive web runtime**, so a feature newer than that runtime is refused at upload.

## Workflow

### 1. Agree the design

Settle these with the user before writing anything:

- **Animation or Game?**
- **For a game:** how a player earns points, the highest possible score (a whole number, 1,000 by default and at most 10,000), and how the game ends.
- **The time limit.** The host sets 5 to 60 seconds per game, 30 by default. A game that is unfinished when time runs out sends no score, so the game must end itself with a few seconds to spare.
- **Whether the score counts.** The host chooses **Award points** per game, and it is off by default. Ask, so the hand-over note can say.

### 2. Set up

Install the Rive CLI if `rive --version` fails: <https://rive.app/docs/cli/getting-started>. Then copy a starter project:

```bash
cp -R <this-skill>/assets/templates/game my-game            # or templates/animation
```

Both starters already pass every check below. In `rive.yaml`, `name` becomes the name of the published file and `main` names the artboard to play. Rename both, and the artboard and view model in `scene.rml`, to suit the game. Keep the five property names.

### 3. Build

Write the scene in RML. The CLI is the reference for RML itself, so look things up instead of guessing:

```bash
rive docs data             # view models, data binding, converters, listener writes
rive docs state-machines   # layers, transitions, conditions
rive docs semantics        # accessible, keyboard-operable controls
rive docs gotchas          # things that fail without an error
rive schema <Type>         # every property of a type
```

For a game, follow [the game contract](references/game-contract.md) and reuse the building blocks in [RML patterns](references/rml-patterns.md). Stay inside [what the upload accepts](references/upload-rules.md).

Prefer state machines, data binding, and listeners over scripts. They need no signing, and they cost a phone far less than a script that runs every frame.

### 4. Check

Run the check after every meaningful change. It needs no login and uploads nothing:

```bash
python3 <this-skill>/scripts/check_rive_for_discera.py my-game \
  --play tap@Tap tap@Tap tap@Done
```

`--play` lists the inputs that finish one game, in order: `tap@<label>` presses a labelled control, `click@x,y` clicks a point on the artboard, `wait:2s` lets time pass, and `set:remainingSeconds=3` moves Discera's clock. With it, the check plays the game in every round phase, pauses it halfway, lets the clock run down on an unfinished game, and confirms the rules in the game contract. Pass `--max-points` if the highest score is not 1,000. An animation needs no `--play`.

A `--play` step the game refuses, such as a tap on a control that is no longer there, fails the check. That is how a mistyped label shows up.

Fix every `FAIL` line; each one says what to change. Then look at the file, because a passing check does not mean it looks right:

```bash
rive my-game --screenshot=shot.png --advance=2 --data=phase=active
```

### 5. Publish

`rive <folder> --publish` writes the `.riv` and needs a signed-in Rive account. Ask the user to run `rive login` once; it prints a link and a code to approve in a browser.

```bash
rive my-game --publish            # writes my-game/build/<name>.riv
python3 <this-skill>/scripts/check_rive_for_discera.py my-game --riv my-game/build/<name>.riv
```

Know these before you publish:

- Each publish counts against the Rive Workspace's monthly allowance (50 on the Free plan), so check first and publish last.
- On a Rive plan below Cadet, the published file carries Rive's splash screen, and the CLI prints a line starting `watermarked:`. Discera accepts the file and plays it, but Rive has added artboards and a view model of its own, so Discera's form no longer selects the scene by itself and opens a game as an Animation. The check with `--riv` detects this and lists what the host must choose. Tell the user, and put those choices in the hand-over note.
- A file with scripts must be published this way: the web runtime refuses unsigned scripts.

Someone who works in the Rive Editor instead can export a runtime `.riv` from it. The same contract and upload rules apply.

### 6. Hand over

Give the user the `.riv` and everything in [Adding the file in Discera](references/in-discera.md): where to upload it, the values to enter, and how to rehearse it. Always tell them to press **Rehearse** before the event. It plays the file on Discera's own player, which the Rive preview does not.

## The game contract in brief

A game is a file with one view model that has a default instance and these properties. With these exact names, Discera connects them without the host choosing anything.

| Property                 | Kind    | Written by | Meaning                                                    |
| ------------------------ | ------- | ---------- | ---------------------------------------------------------- |
| `score`                  | number  | the file   | The player's score so far.                                 |
| `completed`              | boolean | the file   | Turns true when the game ends, and stays true.             |
| `phase`                  | enum    | Discera    | `ready`, `active`, `paused`, `locked`, or `results`.       |
| `submissionAcknowledged` | boolean | Discera    | True once Discera has accepted this player's score.        |
| `remainingSeconds`       | number  | Discera    | Optional. Whole seconds left, for games that draw a timer. |

The rules a game must follow:

1. **Take input only while `phase` is `active`.** A game that finishes in any other phase is ignored.
2. **Start unfinished.** `completed` is false until the player's game really ends.
3. **Finish once, for good.** Discera reads `score` at the moment `completed` turns true and sends it once.
4. **Report a whole number from 0 to the highest valid score.** Anything else is rejected, not rounded or capped.
5. **End before the time limit.** An unfinished game sends nothing.

[The game contract](references/game-contract.md) has the full detail, including what the player sees at each step.

## When something goes wrong

- **Discera refused the upload**, or names an object type: see [what the upload accepts](references/upload-rules.md). `python3 <this-skill>/scripts/check_rive_for_discera.py --explain-type <number>` names the feature behind an object type number.
- **A game sent no score, a wrong score, or will not take input**: see [Troubleshooting](references/troubleshooting.md).

## Reference files

- [references/game-contract.md](references/game-contract.md): the five properties, the round phases, scoring, timing, and accessibility. Read before designing or reviewing a game.
- [references/rml-patterns.md](references/rml-patterns.md): the RML building blocks the starter game is made of. Read while writing a game.
- [references/upload-rules.md](references/upload-rules.md): every upload limit and refusal, with the fix for each. Read when choosing features or after a refusal.
- [references/in-discera.md](references/in-discera.md): what the host does in Discera. Read before handing over.
- [references/troubleshooting.md](references/troubleshooting.md): symptoms and their causes.
- `assets/templates/game/` and `assets/templates/animation/`: starter projects that pass every check.
- `scripts/check_rive_for_discera.py`: the check. `--help` lists every option.
