# Import messages and their fixes

After an import, Discera shows a summary: "Imported N of M questions." followed by one `Row N:` line for each skipped row. The messages are in English. Row numbers count the header row as row 1.

## The file

| Message                                                                   | Cause                                                   | Fix                                                                    |
| ------------------------------------------------------------------------- | ------------------------------------------------------- | ---------------------------------------------------------------------- |
| "Couldn't read that file. Use the template and save it as .xlsx or .csv." | The file is not a readable `.xlsx` or `.csv`.           | Save it again as CSV (UTF-8, comma-separated) or as an Excel workbook. |
| "No questions imported."                                                  | No row was valid, or the header row was not recognised. | Check the header row is first and uses the exact headers.              |
| "Only the first 500 rows were read."                                      | The file has more than 500 rows.                        | Split it into several files.                                           |
| "N left out because the Activity is full."                                | The Activity reached 50 items.                          | Remove items, or import into another Activity.                         |

## Type

| Message                                                                                                 | Fix                                                                                                        |
| ------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| "Type is required. Use one of: Multiple Choice, Multi Select, True/False, Type-In, Estimation."         | Fill the `Type` cell. If every row shows this, the file is semicolon-separated or the header row is wrong. |
| "Unsupported question type "X". Use one of: …"                                                          | Use one of the five names exactly.                                                                         |
| "X questions can't come from a spreadsheet. Add them in the editor, or insert them from the Item Bank." | That type exists in Discera but not in the spreadsheet. The host adds it by hand.                          |

## Question and options

| Message                                                            | Fix                                                                                                                                                           |
| ------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| "Question text is required"                                        | Fill the `Question` cell.                                                                                                                                     |
| "Question text must be at most 500 characters"                     | Shorten the question.                                                                                                                                         |
| "Option N is required"                                             | An option is empty before a filled one, or fewer than two are filled. Fill options from `Option 1` with no gaps. For True/False, fill both labels or neither. |
| "Option N must be at most 200 characters"                          | Shorten the option.                                                                                                                                           |
| "Options must be unique — two or more options have the same text." | Change one of the matching options.                                                                                                                           |

## True/False labels

| Message                                                                      | Fix                                                                           |
| ---------------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| "Enter standard or custom in True/False Labels."                             | Use `standard`, `custom`, or leave the cell empty.                            |
| "Leave Option 1 and Option 2 blank for standard True/False labels."          | Clear both option cells to use the labels in the Activity's content language. |
| "Enter both custom labels in Option 1 and Option 2."                         | Fill both option cells.                                                       |
| "Fill both option cells or leave both blank for standard True/False labels." | With `True/False Labels` blank, fill both option cells or clear both.         |

## Correct answers

| Message                                                                                                   | Fix                                                                              |
| --------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------- |
| "Correct Option is required (the option number, letter, or exact text)."                                  | Fill `Correct Option` for the Multiple Choice row.                               |
| "Correct Option must match one of the options (its number, letter, or text)."                             | The value names no filled option. Use `1` to `4`, `A` to `D`, or the exact text. |
| "Correct Option is required (the correct option numbers, letters, or option texts, separated by commas)." | Fill `Correct Option` for the Multi Select row, as in `1, 3`.                    |
| "Correct Option "X" must match one of the options (its number, letter, or text)."                         | One entry in the list names no option.                                           |
| "Correct Option "X" points at an empty option."                                                           | One entry names an option column that is empty.                                  |
| "Multi Select questions must leave at least one option incorrect."                                        | Not every option may be correct. Add a wrong option or use another type.         |
| "Correct Option is required (True or False)."                                                             | Fill `Correct Option` for the True/False row.                                    |
| "Correct Option must be True or False."                                                                   | Use `True` or `False`.                                                           |

## Type-In

| Message                                                                                        | Fix                                                                                               |
| ---------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| "Add at least one accepted answer for this Type In question."                                  | Fill `Accepted Answers`.                                                                          |
| "Type In questions can have at most 10 accepted answers."                                      | Keep the ten most likely answers.                                                                 |
| "Accepted answers must be at most 200 characters."                                             | Shorten the answer.                                                                               |
| "Accepted Answers must be a JSON array of strings, or answers separated by pipes or newlines." | A cell that starts with `[` must be valid JSON. Separate the answers with a vertical bar instead. |
| "Case Sensitive must be TRUE or FALSE."                                                        | Use `TRUE`, `FALSE`, or leave it empty.                                                           |

## Estimation

| Message                                                                 | Fix                                                                         |
| ----------------------------------------------------------------------- | --------------------------------------------------------------------------- |
| "Correct value is required for Estimation questions."                   | Fill `Correct Value`.                                                       |
| "Correct Value must be a number."                                       | Use digits and a decimal point only. Remove thousands separators and units. |
| "Acceptable Range must be a number."                                    | The same, for `Acceptable Range`.                                           |
| "Acceptable range is required when the correct value is 0."             | Give a range above zero.                                                    |
| "Estimation Elimination must be highlander, threshold, or bottom_half." | Use one of the three, or leave the cell empty.                              |

## Time and points

| Message                                                  | Fix                                                       |
| -------------------------------------------------------- | --------------------------------------------------------- |
| "Time limit must be an integer between 5 and 60 seconds" | Use a whole number from 5 to 60, or leave the cell empty. |
| "Time Limit must be a number of seconds."                | Remove any text such as `s` or `sec`.                     |
| "Point multiplier must be 1, 2, or 3"                    | Use `1`, `2`, or `3`, or leave the cell empty.            |
| "Point Multiplier must be a number."                     | Remove any text such as `x`.                              |
| "General explanation must be at most 500 characters"     | Shorten the `Explanation` cell.                           |
