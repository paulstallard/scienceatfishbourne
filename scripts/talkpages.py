# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml"]
# ///
"""Generate the next and previous talk pages from talks.yaml"""

import argparse
import datetime
import os
import subprocess
import sys
from dataclasses import dataclass, field
from itertools import pairwise
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
TALKS_FILE = "talks.yaml"
DATES_FILE = "_future_dates.md"  # included by index.qmd

PLACEHOLDER_TITLE = "Details coming soon"
PLACEHOLDER_SPEAKER = "Speaker TBC"
REVIEW_PLACEHOLDER = "Coming soon..."


@dataclass
class Speaker:
    name: str
    affiliation: str | None = None


@dataclass
class Talk:
    date: datetime.date
    title: str = PLACEHOLDER_TITLE
    subtitle: str | None = None
    speakers: list[Speaker] = field(default_factory=lambda: [Speaker(PLACEHOLDER_SPEAKER)])
    categories: list[str] = field(default_factory=list)
    headline: str | None = None
    overview: str | None = None
    attachments: str | None = None
    review: bool = True

    @property
    def shortdate(self):
        return f"{self.date:%Y-%m}"


# ---------------------------------------------------------------------------
# Loading and checking talks.yaml
# ---------------------------------------------------------------------------

TEXT_FIELDS = ("title", "subtitle", "headline", "overview", "attachments")
TALK_FIELDS = {"date", "speakers", "categories", "review", *TEXT_FIELDS}
SPEAKER_FIELDS = {"name", "affiliation"}


def load_talks(path):
    """Read talks.yaml, returning (talks, errors). Errors are friendly messages."""
    try:
        with open(path) as f:
            data = yaml.safe_load(f)
    except OSError as e:
        return [], [f"cannot read {path}: {e.strerror}"]
    except yaml.YAMLError as e:
        return [], [f"{path} is not valid YAML:\n{e}"]
    except ValueError as e:  # e.g. date: 2027-02-30
        return [], [f"{path} has an impossible date: {e}"]

    if not isinstance(data, list):
        return [], [f"{path} should be a list of talks, each starting with '- date:'"]

    talks, errors = [], []
    for n, entry in enumerate(data, 1):
        talk, problems = parse_talk(entry)
        where = f"talk {talk.date}" if talk else f"talk number {n}"
        errors += [f"{where}: {p}" for p in problems]
        if talk and not problems:
            talks.append(talk)

    for prev, talk in pairwise(talks):
        if talk.date <= prev.date:
            errors.append(f"talk {talk.date}: comes after {prev.date} in the file; keep talks in date order")
        elif talk.shortdate == prev.shortdate:
            errors.append(f"talk {talk.date}: same month as {prev.date}; only one talk per month is supported")
    return talks, errors


def parse_talk(entry):
    """Check one talk entry, returning (Talk or None, list of problems)"""
    if not isinstance(entry, dict):
        return None, ["each talk should start with '- date: YYYY-MM-DD'"]

    date = entry.get("date")
    if not isinstance(date, datetime.date) or isinstance(date, datetime.datetime):
        return None, [f"date {date!r} should be a real date written as YYYY-MM-DD"]

    problems = [f"unknown field '{k}'" for k in entry if k not in TALK_FIELDS]
    values = {}

    for k in TEXT_FIELDS:
        v = entry.get(k)
        if v is None:
            continue
        if not isinstance(v, str):
            problems.append(f"{k} should be text; put it in quotes")
        elif v.strip():
            values[k] = v.strip()

    if "speakers" in entry:
        speakers = entry["speakers"]
        if not isinstance(speakers, list) or not speakers:
            problems.append("speakers should be a list, each speaker starting with '- name:'")
        else:
            values["speakers"] = []
            for s in speakers:
                if not isinstance(s, dict) or not isinstance(s.get("name"), str):
                    problems.append("each speaker needs '- name:' with text")
                    continue
                problems += [f"speaker {s['name']}: unknown field '{k}'" for k in s if k not in SPEAKER_FIELDS]
                affiliation = s.get("affiliation")
                if affiliation is not None and not isinstance(affiliation, str):
                    problems.append(f"speaker {s['name']}: affiliation should be text; put it in quotes")
                values["speakers"].append(Speaker(s["name"].strip(), affiliation))

    if "categories" in entry:
        cats = entry["categories"]
        if not isinstance(cats, list) or not all(isinstance(c, str) for c in cats):
            problems.append("categories should be a list, e.g. [space, physics]")
        else:
            values["categories"] = cats

    if "review" in entry:
        if entry["review"] is not False:
            problems.append("review can only be 'false' (no review section); leave it out otherwise")
        values["review"] = False

    return Talk(date, **values), problems


def warnings_for(talks, as_of):
    """Things that are allowed but probably forgotten"""
    warnings = []
    for talk in talks:
        if talk.date > as_of:
            break
        if talk.title == PLACEHOLDER_TITLE:
            warnings.append(f"talk {talk.date} has happened but still has no title")
        if not talk.categories:
            warnings.append(f"talk {talk.date} has no categories")
    return warnings


# ---------------------------------------------------------------------------
# Page generation
# ---------------------------------------------------------------------------


def q(text):
    """Text as a YAML value, quoted only if needed"""
    return yaml.safe_dump(text, width=float("inf"), allow_unicode=True).removesuffix("\n...\n").rstrip("\n")


def authlist(speakers):
    names = [s.name for s in speakers]
    if len(names) == 1:
        return names[0]
    return f"{', '.join(names[:-1])} and {names[-1]}"


def header(talk: Talk):
    head = f"---\ntitle: {q(talk.title)}\n"
    if talk.subtitle:
        head += f"subtitle: {q(talk.subtitle)}\n"
    head += f"date: {talk.date}\n"
    head += "authors:\n"
    for s in talk.speakers:
        head += f"  - name: {q(s.name)}\n"
        if s.affiliation:
            head += f"    affiliation: {q(s.affiliation)}\n"
    head += f"author: {q(authlist(talk.speakers))}\n"
    if talk.categories:
        head += f"categories: [{', '.join(q(c) for c in talk.categories)}]\n"
    return f"{head}---\n\n"


def talkqmd(talk: Talk):
    """Generate the common (top) of the post. Used for both next and previous talks"""
    page = header(talk)
    if talk.headline:
        page += f"{talk.headline}\n\n"

    talktitle = f"{talk.title}: {talk.subtitle}" if talk.subtitle else talk.title
    poster_url = f"/posters/{talk.shortdate}.jpg"
    poster_alttext = f'fig-alt="Poster image for talk entitled {talktitle}"'
    poster_style = 'style="float: right; margin: 5px;"'
    page += f"::: {{.img-float}}\n![]({poster_url}){{width=30% {poster_alttext} {poster_style}}}\n:::\n"

    if talk.overview:
        page += f"\n# Overview\n\n{talk.overview}\n"

    return page


def postqmd(talk: Talk):
    """Generate the post-talk markdown, used only for talks that have already happened"""
    post = f"\n{talk.attachments}\n" if talk.attachments else ""
    if talk.review:
        if os.path.isfile(f"reviews/_{talk.shortdate}.qmd"):
            review = f"{{{{< include /reviews/_{talk.shortdate}.qmd >}}}}"
        else:
            review = REVIEW_PLACEHOLDER
        post += f"\n# Lynn's Review\n\n{review}\n"
    return post


def write_page(filename, page, backup):
    """Write the page if it has changed, optionally keeping the old version"""
    path = Path(filename)
    if path.is_file():
        if path.read_text() == page:
            return
        if backup:
            ts = datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H-%M-%SZ")
            path.rename(f"{filename}.{ts}")
        print(f"{filename} updated")
    else:
        print(f"{filename} created")
    path.write_text(page)


def ordinal(day):
    suffix = "th" if 11 <= day <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(day % 10, "th")
    return f"{day}^{suffix}^"


def datesmd(talks):
    """Future meeting dates, grouped under a line for each year"""
    if not talks:
        return "To be announced\n"
    years = []
    for year in sorted({t.date.year for t in talks}):
        dates = [f"{ordinal(t.date.day)} {t.date:%B}" for t in talks if t.date.year == year]
        years.append(f"**{year}**\\\n" + ",\n".join(dates) + "\n")
    return "\n".join(years)


def ensure_poster(talk: Talk):
    """Generate a placeholder poster if the talk doesn't have one yet"""
    poster = f"posters/{talk.shortdate}.jpg"
    if os.path.isfile(poster):
        return
    script = ROOT / "scripts" / "placeholder_poster"
    try:
        subprocess.run([script, f"{talk.date.day} {talk.date:%B %Y}", poster], check=True)
    except (OSError, subprocess.CalledProcessError):
        print(f"WARNING: no poster for next talk and could not generate {poster}")


def main():
    parser = argparse.ArgumentParser(description=f"Generate talk pages from {TALKS_FILE}")
    parser.add_argument("-b", "--backup", action="store_true", help="Backup old version if overwriting")
    parser.add_argument(
        "--as-of",
        type=datetime.date.fromisoformat,
        default=datetime.date.today(),
        metavar="YYYY-MM-DD",
        help="Treat talks on or before this date as previous (default: today)",
    )
    parser.add_argument("--check", action="store_true", help=f"Only check {TALKS_FILE}; write nothing")
    args = parser.parse_args()

    sys.stdout.reconfigure(line_buffering=True)  # keep output in order with the poster script's
    os.chdir(ROOT)
    talks, errors = load_talks(TALKS_FILE)
    if errors:
        print(f"ERROR in {TALKS_FILE}, no pages written:", file=sys.stderr)
        for e in errors:
            print(f"  {e}", file=sys.stderr)
        sys.exit(1)
    for w in warnings_for(talks, args.as_of):
        print(f"WARNING: {w}")
    if args.check:
        return

    upcoming = [t for t in talks if t.date > args.as_of]
    write_page(DATES_FILE, datesmd(upcoming), args.backup)
    for talk in talks:
        if talk.date <= args.as_of:
            write_page(f"previous/{talk.shortdate}.qmd", talkqmd(talk) + postqmd(talk), args.backup)

    if not upcoming:
        print(f"WARNING: no talks after {args.as_of} in {TALKS_FILE}; next/next.qmd not updated")
        return
    write_page("next/next.qmd", talkqmd(upcoming[0]), args.backup)
    ensure_poster(upcoming[0])


if __name__ == "__main__":
    main()
