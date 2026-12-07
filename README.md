# Discera skills

Agent skills for [Discera](https://discera.app), the live event engagement platform. They teach a coding agent, such as Claude Code, Codex, or Cursor, to prepare content that a Discera host can bring into an event.

Discera has no public API. These skills produce files a host uploads or imports in their browser, checked before they leave your machine.

## The skills

| Skill                                                                | Use it to                                                                                                          |
| -------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| [`discera-rive`](skills/discera-rive/SKILL.md)                       | Build a Rive animation for the room screen, or a Rive game players play on their phones that reports their score.  |
| [`discera-question-import`](skills/discera-question-import/SKILL.md) | Turn a document, notes, or an existing quiz into a spreadsheet that imports into an Activity without skipped rows. |
| [`discera`](skills/discera/SKILL.md)                                 | Get Discera's vocabulary and limits right, and find out what an agent can and cannot do.                           |

`discera-rive` comes with two starter projects and a check script. The script plays your game through every round phase with the Rive CLI and tells you what Discera's upload form will detect, before you publish anything.

## Install

With the [skills CLI](https://skills.sh), for any supported agent, straight from Discera:

```bash
npx skills add https://discera.app
```

The same skills are mirrored on GitHub:

```bash
npx skills add consensusaps/discera-skills
```

As a Claude Code plugin:

```bash
claude plugin marketplace add consensusaps/discera-skills
claude plugin install discera@discera-skills
```

Or copy a folder from `skills/` into your agent's skills directory.

## What you need

- For `discera-rive`: the [Rive CLI](https://rive.app/docs/cli/getting-started) and Python 3.8 or later. Publishing the final `.riv` needs a Rive account.
- For `discera-question-import`: nothing.
- A Discera host account to upload or import the result. The skills never sign in to Discera.

## Then ask your agent

- "Make a Rive game for Discera where players pop balloons for 20 seconds."
- "Turn this onboarding handbook into 15 Discera quiz questions."
- "Discera refused my .riv with object type 207. What is that?"

## Versions

The skills are published with each Discera release, so they describe the product that is live. Discera plays uploaded Rive files on a pinned version of Rive's web runtime; [`skills/discera-rive/scripts/discera_rive_limits.json`](skills/discera-rive/scripts/discera_rive_limits.json) states that version, and the check script uses it. Keep your copy current:

```bash
npx skills update
```

## Help

- How Discera works: <https://discera.app/manual> and <https://discera.app/faq>
- Support: <https://discera.app/support>
- A mistake in a skill: open an issue in this repository.

## Licence

[MIT](LICENSE). Copy the starter projects and the check script into your own work.

Rive is a product of Rive, Inc. These skills are not affiliated with or endorsed by Rive.
