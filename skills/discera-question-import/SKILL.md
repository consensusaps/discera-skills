---
name: discera-question-import
description: Build a question spreadsheet (.csv or .xlsx) that imports cleanly into a Discera Activity, with the exact column headers, the five supported question types (Multiple Choice, Multi Select, True/False, Type-In, Estimation), how correct answers are written, and every limit. Use whenever someone wants to turn a document, notes, a topic, or an existing quiz into Discera questions in bulk; asks for a Discera import file or template; wants to move a quiz from Kahoot or another tool into Discera; or asks why rows were skipped when importing a spreadsheet into Discera, even if they don't say "skill".
license: MIT
metadata:
  author: Discera
---

# Question spreadsheets for Discera

A Discera host can add many questions to an Activity at once by importing a spreadsheet. You write the file; the host imports it in their browser. Discera has no API for this.

Two facts shape the work:

- **There is no review step.** Every valid row is added to the Activity as soon as the file is chosen. Get the file right before handing it over.
- **A row with any problem is skipped whole.** Other rows still import, and Discera lists each skipped row with its reason.

## Workflow

1. **Collect the questions.** Work from the user's material. Do not invent facts they did not give you; ask when an answer is unclear.
2. **Pick a type for each question** from the five below. Anything else, such as a poll, a word cloud, or a question with a picture, cannot come from a spreadsheet. List those for the user to add by hand.
3. **Write a CSV** starting from `assets/question-import-template.csv`. Keep its header row unchanged.
4. **Check every row** against [the rules](#the-rules-for-each-type) and [the limits](#limits).
5. **Hand over** the file with the note in [What the host does](#what-the-host-does).

Write CSV unless the user asks for Excel. Use commas, UTF-8, and double quotes around any cell that contains a comma, a quote, or a line break. A quote inside a quoted cell is written twice (`""`). Semicolon-separated files do not import.

## The columns

Headers must match these. Letter case, spaces, and punctuation are ignored when matching, but the words are not: `Time Limit (seconds)` is not `Time Limit`. Column order is free, unused columns may be left out, and unknown columns are ignored.

| Header                   | Used by                                   | Value                                                               |
| ------------------------ | ----------------------------------------- | ------------------------------------------------------------------- |
| `Type`                   | every row                                 | One of the five type names below. Required.                         |
| `Question`               | every row                                 | The question text. Required, at most 500 characters.                |
| `Option 1` to `Option 4` | Multiple Choice, Multi Select, True/False | Answer options, at most 200 characters each.                        |
| `Correct Option`         | Multiple Choice, Multi Select, True/False | Which option is right. See each type.                               |
| `Accepted Answers`       | Type-In                                   | The answers that count, separated by a vertical bar.                |
| `Case Sensitive`         | Type-In                                   | `TRUE` or `FALSE`. Blank means `FALSE`.                             |
| `Correct Value`          | Estimation                                | The right number.                                                   |
| `Acceptable Range`       | Estimation                                | How far off still counts. Zero or more.                             |
| `Estimation Elimination` | Estimation                                | Optional: `highlander`, `threshold`, or `bottom_half`.              |
| `Unit`                   | Estimation                                | Optional label such as `km` or `people`.                            |
| `Time Limit (seconds)`   | every row                                 | Optional whole number from 5 to 60. Blank uses the Activity's time. |
| `Point Multiplier`       | every row                                 | Optional: `1`, `2`, or `3`.                                         |
| `Explanation`            | every row                                 | Optional text shown with the answer, at most 500 characters.        |
| `True/False Labels`      | True/False                                | Optional. Use `standard` or `custom` as described below.            |

Leave a cell empty when its column does not apply to the row's type.

## The rules for each type

### Multiple Choice

- `Type`: `Multiple Choice`
- Fill 2 to 4 options from `Option 1` onwards, with no empty option in between and no two the same.
- `Correct Option`: the option's number (`1` to `4`), its letter (`A` to `D`), or its exact text.

### Multi Select

- `Type`: `Multi Select`
- Fill 2 to 4 options, as for Multiple Choice.
- `Correct Option`: every correct option, separated by commas, as in `1, 3`. Quote the cell in a CSV.
- At least one option must be correct and at least one must be wrong.

### True/False

- `Type`: `True/False`
- Use `True` in `Correct Option` for the first answer or `False` for the second.
- For labels in the Activity's content language, set `True/False Labels` to `standard` and leave the option cells blank. For example, English uses True and False, and Danish uses Sandt and Falsk.
- For your own labels, set `True/False Labels` to `custom` and fill both `Option 1` and `Option 2`. For example, use Fact and Myth with `True` for Fact or `False` for Myth.
- If `True/False Labels` is blank, empty option cells use standard labels. A filled pair is kept as custom unless it exactly matches the standard pair in the Activity's content language, in order. Filling only one of the two option cells skips the row.

### Type-In

- `Type`: `Type-In`
- `Accepted Answers`: 1 to 10 answers separated by `|`, as in `Mars | The Red Planet`. Each is at most 200 characters.
- Matching ignores letter case unless `Case Sensitive` is `TRUE`. List spelling variants you want to accept.

### Estimation

- `Type`: `Estimation`
- `Correct Value`: a plain number such as `206` or `3.5`. Do not use thousands separators: `1,000` is refused.
- `Acceptable Range`: optional, except that a `Correct Value` of `0` needs a range above zero.
- `Estimation Elimination` matters only in elimination Runs. Leave it empty unless the user asks; `threshold` also needs a range.

## Limits

- At most **500 rows** are imported from one file. Further rows are ignored, and Discera says so.
- An Activity holds at most **50 items** of every kind together. Rows that do not fit are left out, and Discera says how many.
- At most **4 options** per question. A question that needs more must be added by hand.
- The header row is the first row that has any content. Do not put a title above it.
- In an Excel workbook, Discera reads the sheet named `Question Bank`, or the first sheet when there is none. Other sheets are ignored.
- Cells are plain text. Images and text formatting do not import.

## What the host does

Give the user the file and this note:

1. Open the Activity in **Create** and go to its content.
2. Choose **Add items in bulk**, then **Spreadsheet**.
3. Press **Choose file** and pick the file.
4. Read the summary. It says how many questions were imported and lists any skipped row as `Row N:` with the reason.

Tell them how many questions the file holds, so they can compare it with the summary. Row numbers in the summary count the header as row 1.

The same panel has **Download template** for an empty Excel template and **Export questions (.xlsx)**, which writes the Activity's questions back out in this format.

## When rows are skipped

[references/import-errors.md](references/import-errors.md) lists every message and its fix. The frequent ones:

- "Time limit must be an integer between 5 and 60 seconds": the value is out of range or has decimals. It is not adjusted for you.
- "Correct Option must match one of the options": the number, letter, or text points at nothing.
- "Type is required": the `Type` cell is empty, the header row is not first, or the file is separated by semicolons.
- "… questions can't come from a spreadsheet": that type must be added in the editor.

## Coming from Kahoot

Discera also reads Kahoot's own question-import spreadsheet unchanged. If the user already has their quiz in that template, they can import the file as it is; do not convert it. Time limits outside 5 to 60 seconds are adjusted on import, and a question with more than 4 answers is skipped.
