# How this app was personalized

The app was shaped by plain-language requests, one batch at a time, in conversation with an AI assistant. This is the record: what was asked (paraphrased and trimmed of personal detail) and what it became. The same record lives inside the app (**How it works > How this page has been personalized**) so that it stays current. Dates are 2026.

## Oct 23: first build
- *Ask:* one starting point for the job-search day.
- *Built:* Today, Search, Records, Resources, a "how it works" page and Goals. A local Python app with its own data file instead of a spreadsheet; a detail card with "Open original" in a new tab.

## Oct 26: round two
- Desktop shortcut. Collapsible resource sections. Richer text styling in the guide.
- Manual to-dos on Today plus a "For tomorrow" list and notes that roll into the next day's plan.

## Oct 28: Networking
- Small firms, think tanks and nonprofits where a real person can answer, plus named people at them.

## Oct 30: search rebuilt, Error log
- A *Where* box with places to include and leave out; employer boards plus web search plus local sites; short summaries per listing.
- An Error log tab that collects anything that breaks.

## Nov 3: saved for later
- A state for jobs kept on file that sit in no day's plan.

## Nov 6: reference tab
- A tab for background used to tune the search.

## Nov 7: the big rework (16 requests)
Asked as one list; each line became a change.

| Request | What it became |
|---|---|
| Make the reference tabs larger and distinct | Large, colour-coded section tabs |
| Too much white; add colour | A colour per tab (later pared back, see below) |
| Resources should be Job Boards, Local-Specific (a sub-tab per place), Large Employers, Small Employers | A `kind` on every resource, migrated from the old free-text categories |
| A search should go through local sites, boards with the chosen locations, and large employers for that location; small employers weekly | Four search layers; a background weekly check for small employers |
| Refresh still forces a search; web search is really just LinkedIn and Indeed | Refresh toggles match the new categories; web search became `site:` queries |
| Move "find local sites" into the local sub-tabs; remove it from Search | One place for it |
| Rename Resources, Search, Goals | Employers and Resources; Active Jobs and Search; Goals and Next Steps |
| Goals should also show "For tomorrow" and "Small moves" | The same records rendered in two places |
| Remove "Search for more" from Today (one function, one place) | Removed |
| The daily-scan reminder was snoozed and never came back | Root cause: a permanent Dismiss. Replaced with snooze options and a one-time migration |
| Keep a record of how the page was personalized | This record, stored in the data file and mirrored to a Markdown file |
| Have the assistant fix what appears in the Error log | Error entries gained Open / Fixed / Ignored status and a fix note; a documented triage process |
| Drop "Coming up" items whose date has passed | Done in server and page |

## Nov 7, evening: first-use fixes
- A pop-up form was clipped on the right: fixed for every pop-up.
- Colour problems found by using it: a tab's green clashed with the green "Open" status; two neighbouring tabs looked alike. Result: neutral Records, a distinct colour per tab, then white backgrounds everywhere with colour kept for titles, buttons, menu dots and card edges.
- Refresh search: all four section buttons one colour; plainer wording with bold labels.
- Employers and Resources: an *All pages* view with collapsible sections and Open all / Close all; the filter box keeps focus while typing; pages are marked *Checked today* automatically when a search reaches them, with a distinct badge.
- Web search: DuckDuckGo returned a robot check (HTTP 202) to plain requests. A form-style request is tried first, then the plain one, then Bing.

## Nov 7, night: tracks
- Tracks renamed to six clusters from a personal career map; a job can carry several tracks; the first picked is the main one.
- The main track suggests a resume when saving a job. (A direct question about *where* this appears led to a written walk-through of the two places it happens.)
- Existing records were re-sorted by an estimate, shown with a "~" until edited.

## Dec 2 to Dec 7: more sources, budgets, reading and events
| Request | What was built |
|---|---|
| Duplicate listings from several sources | Fold same employer and title into one row, with a "+N more" count |
| Search should respect job boards I added and stay under a paid-search budget | A rank boost for board listings, a standing location-exclusion setting, a counted monthly Brave cap (default 800, hard maximum 900) and an optional Serper key |
| Some sites refuse scripted requests | Browser-style headers, then a retry through the computer's own `curl` |
| Read specific boards directly (EU portal, EU Careers, Built In, a recruiter-network site, an RSS board, a newsletter) | One reader per site, chosen by a `fetch` field on the Resource |
| EU portal: full time, English only, keyword-qualified; drop anything needing another language | Each posting is checked for required or strongly desired non-English languages and for being written in another language; nice-to-have languages are noted in the snippet |
| Add a general Built In board next to the Chicago one | Same reader, national page, its own keyword list |
| Weekly tasks should be entered like daily tasks | The same one-line add box |
| Move morning reading to a box on the right that opens in a new tab; put fresh finds under the tasks | A *Morning reading* card linking to `/#reading`, a single-column reading page |
| Newsletters and podcasts as a morning stream | `stream_feeds.py` reads a feed list into `data/stream.json` |
| Add contacts from a public coffee-chat directory to Networking, with links and a note on a good question to ask | Contact rows gained *Book a chat* and *Newsletter* links, a short bio and a next-step note |
| Add a public conference spreadsheet to the search | Not the job search: a third Networking view, *Events*, read from the sheet's CSV export, with tag and place filters |
| Update the public repository | A scripted scrub of the live code (personal migrations, a personal reading card and contact data removed; neutral defaults), smoke-tested on an empty data folder |

## Dec 7: publishing a scrubbed copy
The live Hub is not a git repository and carries one person's data, settings and one-time migrations. The public copy is produced from it by a script that removes the personal migrations and seeds, replaces defaults with neutral ones, drops the personal reading card, and writes files into a local clone. The result was checked by starting it on an empty data folder, opening every tab in a headless browser and sweeping the files for personal names and places.

## Patterns worth noting
- **Principle stated by the user, then applied everywhere:** "keep functionality in a single spot."
- **Bugs reported by use, not by test:** the reminder, the clipped pop-up, the colour clashes and the typing focus loss were all found by using the app. Fixes were reproduced first, then verified in a browser.
- **Publishing is scripted, not hand-edited:** the live copy and the public copy drift by design, so a script converts one to the other and the output is tested before it is committed.
- **Migrations instead of edits to the data file:** every reshaping of stored data runs once at startup, with a backup first.
- **Judgment calls are labelled:** machine-sorted records show "~" until the owner confirms them.
