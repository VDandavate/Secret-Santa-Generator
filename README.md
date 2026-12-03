# Secret Santa Generator

Generate a Secret Santa draw from a participant file. Each participant gives to and receives from one person in the same category and a different family. Review the proposed draw before saving it.

[Quick start](#quick-start) · [Participant file](#participant-file) · [Review and save](#review-and-save) · [Troubleshooting](#troubleshooting)

## Quick start

Use Python 3.7 or later. The script uses the Python standard library.

```bash
git clone https://github.com/VDandavate/Secret-Santa-Generator.git
cd Secret-Santa-Generator
mkdir -p input
```

Save your participant file as `input/participants.csv`, then run the script from the repository directory.

```bash
python3 SecretSantaGenerator.py input/participants.csv
```

Running the script without a path prompts for one. The script creates the `input/`, `output/`, and `debug/` directories in the current working directory. If you pass a file outside `input/`, the script attempts to move it into that directory before validation. Place the file there yourself to keep control of the original.

## Participant file

Enter one participant per line with five semicolon-separated fields in this order: email, first name, last name, family, and category. Omit the header row, blank lines, and semicolons inside fields. Use consistent capitalization for family and category names. Each row represents a separate participant. If rows share an email address, the script warns once per shared address and continues the draw.

```csv
ava@example.com;Ava;Ng;Family1;Adults
leo@example.com;Leo;Diaz;Family2;Adults
```

Each category needs at least two participants, and no family can account for more than half its members. For each feasible group, the script starts with a valid draw and tries random receiver swaps to spread assignments across families. A large family or a group with few families can still have repeated family pairings. A new draw can repeat an earlier assignment, especially in small groups.

## Review and save

For the example above, a terminal session looks like this.

```text
Proposed Matches:
Ava Ng (ava@example.com) -> Leo Diaz (leo@example.com)
Leo Diaz (leo@example.com) -> Ava Ng (ava@example.com)

Are these matches acceptable? (Y/N): y

Results saved to output/participants-Matched-20261203180000.txt. Check debug/allDebug.log for details.
```

- Enter `Y` or `Yes` to save the displayed matches. Enter `N` or `No` to generate another draw.
- Find the saved draw at `output/<input-name>-Matched-YYYYMMDDHHMMSS.txt`. Each line lists the giver’s first name, last name, and email, followed by the recipient’s first name, last name, and email.
- Check `debug/allDebug.log` for validation and matching details. Keep participant files, saved draws, and logs private because they can include names, email addresses, or assignments.

## Troubleshooting

| Message | What to check |
| --- | --- |
| `Invalid email format` | Remove any header and check the email on each row. |
| `Warning: Shared email on input lines …` | Check that each listed row represents a different person. The draw continues with all rows included. |
| `Line … must contain five semicolon-separated fields` | Check the delimiter, field count, and blank rows. |
| `Category … has insufficient participants` | Add a second participant to that category. |
| `Category … cannot be matched` | Add participants from other families until the largest family accounts for at most half the category. |

Report issues on [GitHub](https://github.com/VDandavate/Secret-Santa-Generator/issues).
