# Adding the file in Discera

What the host does with the `.riv`, and what to give them. Discera has no API for this: a signed-in host uploads the file in the browser.

## Contents

- [What to hand over](#what-to-hand-over)
- [Adding the item](#adding-the-item)
- [Fields for an Animation](#fields-for-an-animation)
- [Fields for a Game](#fields-for-a-game)
- [Rehearse](#rehearse)
- [During a live Run](#during-a-live-run)
- [Trying it without a file](#trying-it-without-a-file)

## What to hand over

Give the host a short note with the file. Fill in every line; do not leave them to work a value out.

For an Animation:

```text
File:         build/orbit-opener.riv
How it plays: Animation
Title:        (required, up to 100 characters)
Description:  (required, up to 500 characters)
Poster image: (optional PNG, JPEG, or WebP)
```

For a Game:

```text
File:                build/tap-challenge.riv
How it plays:        Game
Title:               (required, up to 100 characters)
Player instructions: (required, up to 500 characters)
Award points:        on or off
Highest valid score: 1000
Time limit:          30 seconds
Poster image:        (optional PNG, JPEG, or WebP)
Scene and game data: detected by Discera; nothing to choose
```

- Write the description or instructions for someone who cannot see the file. Discera shows that text beside the file, in its place when it cannot play, and alone in previews and printed documents.
- Player instructions should say how to play, how to score, and how the game ends, in two or three short sentences.
- **Highest valid score** must be at least the most your game can report. A higher report is rejected.
- **Time limit** must cover the game's length plus loading and reading time. It can be 5 to 60 seconds.
- If the check script said the host must choose or map something, list each choice by name: the artboard, the state machine, the view model, and the property for each role.
- If the published file carries Rive's splash screen, replace the last line of the note with the choices the check printed, for example: `Scene and game data: choose How it plays: Game, Artboard TapChallenge, State machine Game, View model TapChallenge`. The form offers Rive's own artboards too, such as Watermark; the host must not pick those.

## Adding the item

1. Open the Activity in **Create** and go to its content.
2. Open the **Other** menu and choose **Rive** under Event moments.
3. Choose the `.riv` file. Discera uploads it, inspects it, and shows a refusal message if it does not pass. [What the upload accepts](upload-rules.md) lists each message.
4. Check **How it plays** and the scene. When Discera could not settle them by itself, it marks the fields that need a choice.
5. Fill in the fields below.
6. Press **Rehearse**, then **Save**.

Under the upload panel the form also offers three built-in examples: Showtime, an animation, and the games Tap Sprint and Sweet Spot.

Replacing a file later uploads a new one. Runs that already started keep the file they began with.

## Fields for an Animation

| Field                   | Notes                                                                  |
| ----------------------- | ---------------------------------------------------------------------- |
| How it plays            | **Animation**: "Plays on the room screen. Players watch."              |
| Title                   | Required. Everyone in the room sees it.                                |
| Description             | Required. Shown with the animation, and in its place if it can't play. |
| Poster image (optional) | Shown while the file loads and on devices that can't play it.          |
| Scene                   | Artboard and state machine. Detected when the file has one of each.    |

## Fields for a Game

| Field                   | Notes                                                                                                                                           |
| ----------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| How it plays            | **Game**: "Players play it, and it reports each player's score."                                                                                |
| Title                   | Required. Everyone in the room sees it.                                                                                                         |
| Player instructions     | Required. Shown with the game, and in its place if it can't play.                                                                               |
| Award points            | Off by default. On, each player earns the score their game reports.                                                                             |
| Highest valid score     | A whole number from 1 to 10,000. Higher reported scores count as invalid.                                                                       |
| Time limit              | How long players have to finish.                                                                                                                |
| Poster image (optional) | Shown while the file loads and on devices that can't play it.                                                                                   |
| Scene and game data     | Artboard, state machine, view model, and one property for each of Score, Finished, Round phase, Result received, and Time remaining (optional). |

The form says so itself, and it is worth repeating to the host: players earn the score their own device reports, and Discera checks only that it is a whole number up to the highest valid score.

## Rehearse

Rehearsal plays the file on Discera's own Rive player, inside the form. Nothing reaches a Run. It is the quickest test on the real player, so ask the host to do all of this:

1. Press **Rehearse**. A game opens in Ready with its full time limit.
2. Press **Start** and play the game through. The line under it shows the phase and the seconds left.
3. Read the result line. It should say `Pending · Reported score: …` with the score you earned.
4. Under **Simulate**, press **Accept local result**. The line changes to `Accepted`, and a game that shows a "result received" mark lights it.
5. Press **Restart rehearsal**, start again, and use **Pause / resume** in the middle of a game. The score and progress must survive the pause.
6. Restart once more, start, and leave the game unfinished until the clock runs out. A game with a last call should report its score a few seconds before the end. A game without one ends as `Not submitted`.
7. Play it on a phone held upright, because that is where players will be.

The Simulate group also reports zero, the maximum, and an invalid score, ends the round at once with **Simulate deadline**, and simulates a file failure. Those test Discera's side and need no change to the file.

An animation has **Pause / resume** and **Restart rehearsal** only.

## During a live Run

An Animation:

- Plays on the room screen. The host, or a crew member driving the Run, can **Play**, **Pause**, and **Restart** it. Pausing the Run pauses it too.
- Players' devices show a prompt to look up at the screen, with the description.
- It has no time limit. The host moves on with Next.
- A screen set to reduced motion holds the opening frame still, so that frame must be a complete picture.

A Game:

- Is a question round with optional reading time, timed play, and results. It gets a four-second countdown when it opens the Run or follows any item other than a Game. Consecutive Games go straight to reading when the round has reading time. Otherwise they get a 1.5-second countdown.
- Opens on each player's device when play starts, and shows the instructions beside it.
- Sends each player's score once, when their game finishes. The player then sees "Score … received".
- Ends for everyone when the time limit runs out or the host locks the round. Unfinished games send nothing.
- Shows each player their own score in the results. The host sees how many scores arrived, the high score, and the average.

## Trying it without a file

The three built-in examples need no Rive tools. Suggest them when the user wants to see how a Rive item behaves before you build anything. Tap Sprint uses a 30-second time limit.
