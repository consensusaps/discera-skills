---
name: discera
description: Orientation for working with Discera, the live event engagement platform for quizzes, audience Q&A, message walls, and raffles. Explains Discera's vocabulary (Activity, Run, Event, host, player, room screen, join code), what an agent can prepare for a host and what only a signed-in host can do, and which Discera skill to use next. Use at the start of any task that mentions Discera; when someone asks whether Discera has an API, MCP server, webhooks, or an integration; when they want help preparing content for a Discera event; or when you are unsure which Discera skill applies, even if they don't say "skill".
license: MIT
metadata:
  author: Discera
  version: '1.0.0'
---

# Working with Discera

Discera runs live audience moments at events: quizzes, polls, Q&A, message walls, and prize draws. A host prepares content, opens it to a room, and people join on their phones with a short code.

## What you can and cannot do

**Discera has no public API, no MCP server, no webhooks, and no Zapier or Make connector.** Do not look for endpoints or invent them. Everything happens in the host's signed-in browser at <https://discera.app>.

So an agent's work is to prepare things a host then brings into Discera, and to explain the product accurately:

| The user wants                                          | What you do                                             | Skill                     |
| ------------------------------------------------------- | ------------------------------------------------------- | ------------------------- |
| A custom animation or mini-game in their event          | Build a Rive file the host uploads                      | `discera-rive`            |
| Many questions at once, from a document or another tool | Build a spreadsheet the host imports                    | `discera-question-import` |
| Questions written for them from a topic or a PDF        | Point them to **Generate with AI** inside Discera       | none: it is built in      |
| Colours and logos to match their brand                  | Collect the values; the host enters them under Branding | none                      |
| Results after an event                                  | The host exports them; you read the file they give you  | none                      |

Say plainly when something needs the host. Never ask for the user's Discera password, and never claim you changed something in Discera.

## Vocabulary

Use Discera's words. They are capitalised in the product.

| Term        | Meaning                                                                                           |
| ----------- | ------------------------------------------------------------------------------------------------- |
| Activity    | Reusable content and setup, such as a quiz. Played by one or more Runs.                           |
| Run         | One live playthrough of an Activity, with its own join code, players, and results. Always a noun. |
| Event       | An occasion that groups Runs and supplies their defaults.                                         |
| Item        | One piece of content in an Activity: a question, a slide, a Rive item, and so on.                 |
| Run of show | The ordered items of an Activity.                                                                 |
| Host        | The person who prepares content and leads the Run.                                                |
| Crew        | Helpers on one Run: Producer, Support, Presenter, and Confidence Monitor.                         |
| Player      | Someone who joined a Run on their own device.                                                     |
| Room screen | The display that shows the Run to the room. In a virtual Run it is the shared screen in the call. |
| Join code   | The six-letter code players enter to join one Run.                                                |
| Format      | A reusable set of rules of play. It holds no content or styling.                                  |
| Theme       | The colours and gameplay styling on the room screen and players' phones.                          |
| Brand Kit   | Event identity on top of a Theme: typography, event and organiser logos, and an optional sponsor. |
| Item Bank   | The library of reusable single items.                                                             |
| Workspace   | The team boundary that owns content, members, and Run data.                                       |

Two habits to keep:

- "Run" is never a verb in Discera. A host plays, starts, leads, or rehearses a Run.
- An Activity is the reusable thing; a Run is one time it was played. Do not call either a "game" or a "session".

A Run's language is English or Danish and is fixed once its lobby opens.

## Where things are

- **Create** is where a host builds an Activity and its content. Bulk import and the Rive item are both there.
- **Branding** holds Themes and Brand Kits.
- The **Host Console** is the live-control screen during a Run.
- Players join at <https://discera.app/play/join> with the join code.

An Activity holds at most 50 items.

## Public pages to point people to

| Page                                | What is there                                                     |
| ----------------------------------- | ----------------------------------------------------------------- |
| <https://discera.app/demo>          | A four-question game to try, with no account.                     |
| <https://discera.app/manual>        | The public product manual.                                        |
| <https://discera.app/faq>           | Answers for hosts, players, and buyers, with an Ask anything box. |
| <https://discera.app/support>       | Help with event setup, joining, and recovery.                     |
| <https://discera.app/trust>         | The security posture, for IT and security teams.                  |
| <https://discera.app/privacy>       | Data handling and processors.                                     |
| <https://discera.app/accessibility> | The current accessibility status.                                 |

When you do not know how a Discera feature behaves, say so and point to the manual or the FAQ. Do not guess: hosts act on what you tell them in front of a live audience.
