# TWCM updates

Every update that was handed out, and whether it is applied in this folder.
This file is rewritten by each update script. Do not edit it by hand.

**16 applied, 0 not applied.**

| Update | Status | What it does |
| --- | --- | --- |
| 001 Project foundation | Applied | FastAPI app, SQLite with ordered migrations, health check, Python environment setup, progress log, CI |
| 002 Paper library | Applied | PDF upload with duplicate detection, list and search, edit details, delete, open the original |
| 003 Dissection foundation | Applied | Each paper split into sections and passages linked to their page |
| 004 Parser tuning | Applied | Heading levels by print size, bullet lines are not headings, re-process finished papers |
| 005 Readable README | Applied | Root README as readable content only |
| 006 Home page (React and TypeScript) | Applied | The home page and reader, served by the app at / |
| 007 Home page fits the screen | Applied | Page scales with the window like the design; full background image |
| 008 Floating hero cards | Applied | Hero cards drift and turn green on hover |
| 009 Highlights and notes | Applied | Highlight passages, add notes, Notes tab, saved locally |
| 010 Fix hero card tilt | Applied | Hero cards keep their tilt while floating |
| 011 Updates tracker | Applied | This file: which updates are applied and which are not |
| 012 Data safety | Applied | Database check at start, daily backups, restore, and a full export |
| 013 Password sign-in | Applied | Optional password with a sign-in screen; set it with make password |
| 014 Fix header buttons | Applied | Sign out and Get Started stay on one line with no grey fill |
| 015 Notebook on its own page | Applied | Reading has its own page at #/read; back button works; the app reopens where you stopped |
| 016 Readable notebook page | Applied | Larger, higher-contrast text on the notebook page; reading panel follows the theme |

An update counts as applied when its script finished here. Merging on GitHub is separate:
check `git log` or the pull request list for that.
