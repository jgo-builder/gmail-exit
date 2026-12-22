# Gmail Exit Tools

Python scripts that help you clean up one or two old Gmail accounts before you move to another email service (for example iCloud Mail). They:

- list every sender and count how many messages each one sent,
- sort senders into buckets (Keep, Junk, Decide) and categories such as banks, shopping, promos and old work,
- suggest Gmail filters and write them as a `mailFilters.xml` file you can import in Gmail,
- build the data for decision pages where you choose, sender by sender, what to keep, archive or delete.

The scripts only read exported message lists and write new files. They never sign in to Gmail and never delete mail.

## Setup

- Python 3.9 or newer.
- The decision page builders also need Pillow: `pip install pillow`.

Your own sender lists and account addresses live in `gmail-exit/senders.json`, which git ignores. Copy the example and fill it in:

    cp gmail-exit/senders.example.json gmail-exit/senders.json

The scripts stop with a message if `senders.json` is missing.

## Input files

The scripts expect message lists exported from Gmail as JSON, saved in a `raw/` folder inside `gmail-exit/`. Nothing is included in this repo, because message lists are private. File names in `raw/` start with the account label from `account_prefix` in `senders.json` (`account-a` or `account-b`).

## How to run

Run these from the `gmail-exit/` folder, in this order:

    python3 agg.py          # raw/*.json  -> messages.csv
    python3 senders.py      # messages.csv -> senders_all.csv
    python3 build.py        # -> senders_final.csv / .json (bucket for each sender)
    python3 filters.py      # -> mailFilters.xml and filter_strings.json

Second pass, from `gmail-exit/v2/`:

    python3 inventory.py    # -> inventory.json, senders_inventory.csv
    python3 deletions.py    # -> batches.json
    python3 filters.py      # -> mailFilters-<account>.xml

`v2/filters.py` can also read `existing_filters.json`, an export of the filters you already have in account A, so it does not suggest filters you already use. That file is optional.

Decision page data:

    python3 decisions_archive_senders/build_page.py
    python3 v2/build_page_v2.py

## Settings

| Setting | Where | Meaning |
|---|---|---|
| `WORKSPACE` | environment variable (optional) | Folder that contains `gmail-exit/`. Default: this repository's folder. |
| `gmail-exit/senders.json` | local file (gitignored) | Your sender lists, account labels and addresses. |

## Keep your data private

Message lists, sender lists and page data can contain email addresses and subjects. `.gitignore` excludes them. Check before you commit.

## License

Copyright (C) 2026 the Gmail Exit Tools authors.

This project is free software, released under the GNU General Public License v3.0 or later. You may use, copy, change and share it. If you share a changed version, it must also be released under the GPL with its source. See [LICENSE](LICENSE) for the full terms.

Maintained by the Gmail Exit Tools authors.
