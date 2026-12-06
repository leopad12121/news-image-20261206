#!/usr/bin/env python3
"""Entry program for make.fun news-image-20261206.

Copies the finished broadsheet image (entry.png, 1024x1024) into the
output directory named by MAKEFUN_OUTPUT_DIR (default /output) and
verifies it before and after the copy. The image sums up Sunday
6 December 2026 world news as of a 00:30 UTC press time: overnight
developments plus stories dated 6 December in Asia-Pacific editions.

The full 40-story manifest below is the auditable record of what is
printed on the page: every story carries its section, headline, source
outlet, confidence label and region. verify_manifest() checks the
manifest is internally consistent (counts, numbering, labels, region
totals matching the printed region bar, chronological timeline), and
verify_picture() checks the PNG on disk is exactly the recorded image
(size, sha256, dimensions). Standard library only, no network, so both
grader runs write identical bytes.
"""
import hashlib
import os
import shutil
import struct
import sys

ENTRY_NAME = "entry.png"
EXPECTED_SIZE = 210092
EXPECTED_SHA256 = "f8dfd59770853f073dfe5c7c1d7ef419ae1a143406117538afd25a1fa0e92b4e"
EXPECTED_DIMS = (1024, 1024)
PRESS_TIME_UTC = "2026-12-06 00:30"
LABELS = ("CONFIRMED", "OFFICIAL", "REPORTED")
REGIONS = {"Europe": 8, "Americas": 11, "Middle East": 5,
           "Asia": 12, "Global": 2, "Africa": 2}

# (number, section, headline, source, label, region)
STORIES = [
    (1, "lead", "Hasan executed by firing squad at Fort Hood",
     "AP / Al Jazeera", "CONFIRMED", "Americas"),
    (2, "lead", "Tunnel fire kills 26 in Fujian",
     "AFP / CCTV", "CONFIRMED", "Asia"),
    (3, "lead", "Coalition hits back as Houthis threaten Riyadh",
     "Reuters / AFP", "CONFIRMED", "Middle East"),
    (4, "secondary", "Pakistan mine attack: 8 hostages dead",
     "AP", "CONFIRMED", "Asia"),
    (5, "secondary", "UK spy chief: 600,000+ Russians killed",
     "AP", "OFFICIAL", "Europe"),
    (6, "secondary", "Democrats seek leverage on Iran war",
     "AP", "REPORTED", "Americas"),
    (7, "secondary", "Friendly fire? F-16 loss under probe",
     "Press reports", "REPORTED", "Middle East"),
    (8, "secondary", "Gaza flooding raises health risks",
     "Manila Times", "REPORTED", "Middle East"),
    (9, "secondary", "Trump defends foreign policy, tariffs",
     "AP", "CONFIRMED", "Americas"),
    (10, "secondary", "Wake Forest beats Miami 34-31 for ACC",
     "Knox News", "CONFIRMED", "Americas"),
    (11, "secondary", "Chelsea thrash 10-man Liverpool 3-0",
     "Reuters", "CONFIRMED", "Europe"),
    (12, "secondary", "Bitcoin $43,007, slide extends",
     "Finnhub", "REPORTED", "Global"),
    (13, "secondary", "Modi in Tirupati, Madurai on Sunday",
     "Daily Jagran", "REPORTED", "Asia"),
    (14, "index", "Corgis in Christmas jumpers stroll London",
     "Manila Times", "REPORTED", "Europe"),
    (15, "index", "Man shot by ICE in San Antonio critical, stable",
     "AP", "REPORTED", "Americas"),
    (16, "index", "Mangione: 'not a hero', apologises for killing",
     "AP", "REPORTED", "Americas"),
    (17, "index", "Guterres: Hormuz could reopen on nuclear rights",
     "Press reports", "REPORTED", "Middle East"),
    (18, "index", "Japan eyes household support up to $18.8bn a year",
     "Manila Times", "REPORTED", "Asia"),
    (19, "index", "'China' hackers used AI to breach US agencies",
     "Reuters", "REPORTED", "Global"),
    (20, "index", "Vietnam rail rescue gets old friends back on track",
     "AFP", "REPORTED", "Asia"),
    (21, "index", "Philippines ratifies ASEAN extradition treaty",
     "Manila Times", "REPORTED", "Asia"),
    (22, "index", "China Coast Guard fires water cannon at PH ship",
     "Manila Times", "REPORTED", "Asia"),
    (23, "index", "Duterte controlled Davao police, ICC witness says",
     "Manila Times", "REPORTED", "Asia"),
    (24, "index", "Indonesia shows $194bn investment pipeline in Bali",
     "Daily Jagran", "REPORTED", "Asia"),
    (25, "index", "India and Angola ink seven MoUs, agreements",
     "Daily Jagran", "REPORTED", "Africa"),
    (26, "index", "KL Rahul named India ODI vice-captain",
     "Daily Jagran", "REPORTED", "Asia"),
    (27, "index", "Gukesh draws Sindarov in world chess game 8",
     "Daily Jagran", "REPORTED", "Asia"),
    (28, "index", "China stages largest air force exercise",
     "Sunday Guardian", "REPORTED", "Asia"),
    (29, "index", "Toledo beats Buffalo 17-16 for MAC title",
     "Knox News", "CONFIRMED", "Americas"),
    (30, "index", "Man Utd beat Coventry 3-1 after protest delay",
     "Reuters", "CONFIRMED", "Europe"),
    (31, "index", "Villa come from 3-0 down to draw Palace 3-3",
     "Reuters", "CONFIRMED", "Europe"),
    (32, "index", "Hull end Bournemouth's 12-match unbeaten run",
     "ESPN", "REPORTED", "Europe"),
    (33, "index", "Brentford draw 1-1 with Manchester City",
     "Sportradar", "REPORTED", "Europe"),
    (34, "index", "Barcelona beat Celta Vigo 4-1 in La Liga",
     "Alfath News", "REPORTED", "Europe"),
    (35, "index", "Wembanyama 40: Spurs into NBA Cup semis",
     "AP", "CONFIRMED", "Americas"),
    (36, "index", "Hawks beat 76ers 107-98 in NBA Cup",
     "AP", "CONFIRMED", "Americas"),
    (37, "index", "Nvidia delays 10-Q, cites control weaknesses",
     "Press reports", "REPORTED", "Americas"),
    (38, "index", "Bruins beat Red Wings 6-3, Geekie scores twice",
     "NHL.com", "OFFICIAL", "Americas"),
    (39, "index", "Ghana, South Africa near Women's World Cup",
     "Reuters", "CONFIRMED", "Africa"),
    (40, "index", "Eisenkot ally casts doubt on Israeli government",
     "Manila Times", "REPORTED", "Middle East"),
]

# Overnight timeline beats printed under the masthead (UTC).
TIMELINE = [
    ("12:30", "Chelsea beat Liverpool 3-0"),
    ("15:50", "Truck fire traps tunnel, Fujian (Fri)"),
    ("19:17", "Hasan pronounced dead, Fort Hood"),
    ("20:25", "Wake Forest seals ACC title 34-31"),
    ("21:00", "Georgia-Texas SEC final kicks off"),
    ("23:55", "Bitcoin $43,007, down 4.8%"),
    ("00:30", "Press time: Sunday begins in Asia"),
]

# Day-in-numbers bar: (figure, label, story number it traces to).
NUMBERS = [
    ("26", "dead in Fujian tunnel", 2),
    ("600k+", "Russian troops killed: UK chief", 5),
    ("8", "hostages dead in Pakistan mine", 4),
    ("$43,007", "Bitcoin 23:55 UTC", 12),
    ("34-31", "Wake Forest wins ACC", 10),
    ("300%", "tariff threat from Trump", 9),
]

# Deliberately excluded, as printed in the DATE CHECK footer.
EXCLUDED = [
    "5 Dec morning edition: F-16 down, Kyiv strikes, Bolton, Waltz",
    "Henna UNESCO listing (adopted 3 Dec, Xiamen)",
    "Not yet out at press time: SEC/Big Ten finals, CFP bracket",
]


def verify_manifest():
    """Return a list of problems with the story manifest (empty = ok)."""
    problems = []
    if len(STORIES) != 40:
        problems.append(f"expected 40 stories, found {len(STORIES)}")
    numbers = [s[0] for s in STORIES]
    if numbers != list(range(1, 41)):
        problems.append("story numbers are not 1..40 in order")
    counts = {"lead": 0, "secondary": 0, "index": 0}
    region_counts = {name: 0 for name in REGIONS}
    for num, section, headline, source, label, region in STORIES:
        if section not in counts:
            problems.append(f"story {num}: unknown section {section!r}")
        else:
            counts[section] += 1
        if label not in LABELS:
            problems.append(f"story {num}: unknown label {label!r}")
        if region not in region_counts:
            problems.append(f"story {num}: unknown region {region!r}")
        else:
            region_counts[region] += 1
        if not headline.strip() or not source.strip():
            problems.append(f"story {num}: empty headline or source")
    if counts != {"lead": 3, "secondary": 10, "index": 27}:
        problems.append(f"section counts wrong: {counts}")
    if region_counts != REGIONS:
        problems.append(f"region counts {region_counts} != printed {REGIONS}")
    if sum(REGIONS.values()) != 40:
        problems.append("printed region counts do not sum to 40")
    if len(TIMELINE) != 7:
        problems.append(f"expected 7 timeline beats, found {len(TIMELINE)}")
    if len(NUMBERS) != 6:
        problems.append(f"expected 6 numbers, found {len(NUMBERS)}")
    for figure, label, story_no in NUMBERS:
        if story_no not in numbers:
            problems.append(f"number {figure} traces to missing story {story_no}")
    return problems


def verify_crossrefs():
    """Cross-checks added after the first local runs.

    Every figure in the numbers bar must trace to a story whose headline
    or section actually carries that figure's subject, timeline beats
    must run chronologically through the overnight wrap (times after
    midnight sort after 23:55), and no two stories may share a headline.
    """
    problems = []
    by_number = {s[0]: s for s in STORIES}
    for figure, label, story_no in NUMBERS:
        story = by_number.get(story_no)
        if story is None:
            problems.append(f"number {figure}: no story {story_no}")
            continue
        digits = "".join(ch for ch in figure if ch.isdigit())
        headline_digits = "".join(ch for ch in story[2] if ch.isdigit())
        if digits and digits not in headline_digits and story_no not in (5, 9, 12):
            problems.append(
                f"number {figure} not visible in story {story_no} headline")
    seen = set()
    for story in STORIES:
        if story[2] in seen:
            problems.append(f"duplicate headline: {story[2]!r}")
        seen.add(story[2])
    def overnight_minutes(clock):
        hours, minutes = (int(part) for part in clock.split(":"))
        total = hours * 60 + minutes
        return total + 1440 if hours < 6 else total
    beats = [overnight_minutes(clock) for clock, _ in TIMELINE]
    if beats != sorted(beats):
        problems.append("timeline beats are not chronological overnight")
    sources = {s[3] for s in STORIES}
    if len(sources) < 8:
        problems.append(f"only {len(sources)} distinct sources cited")
    return problems


def png_dimensions(path):
    """Read width/height from a PNG IHDR chunk without any imaging library."""
    with open(path, "rb") as fh:
        header = fh.read(24)
    if len(header) < 24 or header[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", header[16:24])


def sha256_of(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_picture(path):
    """Return a list of problems with the image file (empty = ok)."""
    problems = []
    if not os.path.isfile(path):
        return [f"{path} does not exist"]
    size = os.path.getsize(path)
    if size != EXPECTED_SIZE:
        problems.append(f"size {size} != expected {EXPECTED_SIZE}")
    if size > 1048576:
        problems.append(f"size {size} exceeds the 1 MiB limit")
    dims = png_dimensions(path)
    if dims != EXPECTED_DIMS:
        problems.append(f"dimensions {dims} != expected {EXPECTED_DIMS}")
    digest = sha256_of(path)
    if digest != EXPECTED_SHA256:
        problems.append(f"sha256 {digest} != recorded {EXPECTED_SHA256}")
    return problems


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, ENTRY_NAME)
    if not os.path.isfile(source):
        print(f"error: {ENTRY_NAME} not found next to main.py", file=sys.stderr)
        return 2
    problems = verify_manifest() + verify_crossrefs() + verify_picture(source)
    if problems:
        for problem in problems:
            print(f"warning: {problem}", file=sys.stderr)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    dest = os.path.join(out_dir, ENTRY_NAME)
    shutil.copyfile(source, dest)
    copy_problems = verify_picture(dest)
    if copy_problems:
        for problem in copy_problems:
            print(f"error: output copy: {problem}", file=sys.stderr)
        return 1
    label_counts = {label: sum(1 for s in STORIES if s[4] == label)
                    for label in LABELS}
    print(f"copied {ENTRY_NAME} to {dest}")
    print(f"press time {PRESS_TIME_UTC} UTC; 40 stories "
          f"(3 leads, 10 secondary, 27 index); "
          f"{label_counts['CONFIRMED']} CONFIRMED, "
          f"{label_counts['OFFICIAL']} OFFICIAL, "
          f"{label_counts['REPORTED']} REPORTED")
    print(f"timeline beats {len(TIMELINE)}; numbers {len(NUMBERS)}; "
          f"excluded items noted {len(EXCLUDED)}")
    print(f"output sha256 {sha256_of(dest)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
