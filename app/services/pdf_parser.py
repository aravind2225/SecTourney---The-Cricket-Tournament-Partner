
import fitz
import re

from app.services.player_service import (
    normalize_team,
    normalize_player_name
)


# =========================================================
# 1. BASIC HELPERS
# =========================================================

def clean(text):
    return re.sub(
        r"\s+",
        " ",
        (text or "").replace("\xa0", " ")
    ).strip()


def number(value, integer=True):
    try:
        return int(value) if integer else float(value)
    except (ValueError, TypeError):
        return 0 if integer else 0.0


def read_lines(text):
    return [
        clean(line)
        for line in text.splitlines()
        if clean(line)
    ]


def find_exact_label(lines, label, start=0):

    for i in range(start, len(lines)):

        if lines[i].casefold() == label.casefold():
            return i

    return -1


# =========================================================
# 2. MATCH DETAILS
# =========================================================

def parse_match_details(text):

    data = {
        "tournament_name": "",
        "team1": "",
        "team2": "",
        "date": "",
        "venue": "",
        "toss": "",
        "result": "",
        "winner": "",
        "player_of_match": ""
    }

    lines = read_lines(text)

    # Tournament name
    tournament = re.search(
        r"^\s*(.+?)\s*\(League Matches\)",
        text,
        re.I | re.M
    )

    if tournament:
        data["tournament_name"] = clean(
            tournament.group(1)
        )

    # -----------------------------------------------------
    # TEAM EXTRACTION
    # -----------------------------------------------------

    match_index = find_exact_label(lines, "Match")

    if match_index == -1:
        raise ValueError(
            "Exact Match heading not found on page 1."
        )

    ground_index = find_exact_label(
        lines,
        "Ground",
        match_index + 1
    )

    if ground_index == -1:
        raise ValueError(
            "Ground heading not found after Match."
        )

    match_text = " ".join(
        lines[match_index + 1:ground_index]
    )

    team_match = re.search(
        r"^(.+?)\s+vs\s+(.+?)$",
        match_text,
        re.I
    )

    if not team_match:
        raise ValueError(
            f"Could not identify teams from: {match_text}"
        )

    data["team1"] = clean(team_match.group(1))
    data["team2"] = clean(team_match.group(2))

    # -----------------------------------------------------
    # GROUND AND DATE
    # -----------------------------------------------------

    date_index = find_exact_label(
        lines,
        "Date",
        ground_index + 1
    )

    if date_index != -1:

        data["venue"] = clean(
            " ".join(
                lines[ground_index + 1:date_index]
            )
        )

        if date_index + 1 < len(lines):
            data["date"] = lines[date_index + 1]

    # -----------------------------------------------------
    # TOSS
    # -----------------------------------------------------

    toss_index = find_exact_label(
        lines,
        "Toss",
        ground_index + 1
    )

    if toss_index != -1:

        next_section = find_exact_label(
            lines,
            "Total",
            toss_index + 1
        )

        if next_section == -1:

            next_section = find_exact_label(
                lines,
                "Result",
                toss_index + 1
            )

        if next_section != -1:

            data["toss"] = clean(
                " ".join(
                    lines[toss_index + 1:next_section]
                )
            )

    # -----------------------------------------------------
    # RESULT
    # -----------------------------------------------------

    result_index = find_exact_label(
        lines,
        "Result",
        ground_index + 1
    )

    if result_index != -1:

        result_lines = []

        for line in lines[result_index + 1:]:

            if line.casefold() in (
                "best performances",
                "best performance",
                "player of the match"
            ):
                break

            result_lines.append(line)

        result_text = clean(
            " ".join(result_lines)
        )

        winner_match = re.search(
            r"(.+?)\s+won\s+by\s+"
            r"(\d+\s+(?:runs?|wickets?))\b",
            result_text,
            re.I
        )

        if winner_match:

            data["winner"] = clean(
                winner_match.group(1)
            )

            margin = clean(
                winner_match.group(2)
            )

            data["result"] = (
                f"{data['winner']} won by {margin}"
            )

        elif re.search(
            r"\bmatch\s+tied\b",
            result_text,
            re.I
        ):

            data["result"] = "Match Tied"

        elif re.search(
            r"\bno\s+result\b",
            result_text,
            re.I
        ):

            data["result"] = "No Result"

        elif re.search(
            r"\babandoned\b",
            result_text,
            re.I
        ):

            data["result"] = "Match Abandoned"

    return data


# =========================================================
# 3. PLAYING SQUADS - DYNAMIC COLUMN DETECTION
# =========================================================

def parse_squads(text, team1, team2):

    lines = read_lines(text)

    start = find_exact_label(
        lines,
        "Playing Squad"
    )

    if start == -1:
        raise ValueError(
            "Playing Squad section not found."
        )

    # -----------------------------------------------------
    # DETECT ACTUAL TEAM COLUMN ORDER
    # -----------------------------------------------------

    section_position = text.casefold().find(
        "playing squad"
    )

    section_text = text[
        section_position + len("playing squad"):
    ]

    team1_position = section_text.casefold().find(
        team1.casefold()
    )

    team2_position = section_text.casefold().find(
        team2.casefold()
    )

    if team1_position == -1 or team2_position == -1:

        raise ValueError(
            "Could not identify both team headings "
            "in the Playing Squad section."
        )

    if team1_position < team2_position:

        left_team = team1
        right_team = team2

    else:

        left_team = team2
        right_team = team1

    print("\n========== SQUAD COLUMN DEBUG ==========")

    print("Team 1:", team1)
    print("Team 2:", team2)

    print("Left column:", left_team)
    print("Right column:", right_team)

    print("========================================\n")

    # -----------------------------------------------------
    # EXTRACT PLAYERS
    # -----------------------------------------------------

    squads = []

    i = start + 1

    # Skip headings and introductory text.
    while i < len(lines):

        if lines[i].isdigit():
            break

        i += 1

    while i < len(lines):

        if not lines[i].isdigit():

            i += 1
            continue

        if i + 2 >= len(lines):
            break

        player_number = number(lines[i])

        if not 1 <= player_number <= 30:

            i += 1
            continue

        left_name = lines[i + 1]
        right_name = lines[i + 2]

        players_in_row = [
            (left_team, left_name),
            (right_team, right_name)
        ]

        for team_name, raw_name in players_in_row:

            captain = bool(
                re.search(
                    r"\(\s*C\s*\)",
                    raw_name,
                    re.I
                )
            )

            wicketkeeper = bool(
                re.search(
                    r"\(\s*WK\s*\)",
                    raw_name,
                    re.I
                )
            )

            name = re.sub(
                r"\s*\(\s*(?:C|WK)\s*\)",
                "",
                raw_name,
                flags=re.I
            )

            name = clean(name)

            if not name:
                continue

            squads.append({

                "team": team_name,

                "player": name,

                "captain": captain,

                "wicketkeeper": wicketkeeper

            })

        i += 3

    # -----------------------------------------------------
    # VALIDATE SQUADS
    # -----------------------------------------------------

    if not squads:
        raise ValueError(
            "No squad players extracted."
        )

    for team_name in (team1, team2):

        players = [
            p for p in squads
            if normalize_team(p["team"]) ==
               normalize_team(team_name)
        ]

        print(
            f"{team_name}: {len(players)} players"
        )

        if not players:

            raise ValueError(
                f"No players extracted for {team_name}."
            )

    # -----------------------------------------------------
    # DUPLICATE PLAYER VALIDATION
    # -----------------------------------------------------

    normalized_players = {}

    for player in squads:

        key = normalize_player_name(
            player["player"]
        )

        if not key:
            raise ValueError(
                "An empty player identity was extracted."
            )

        if key in normalized_players:

            previous_team = normalized_players[key]

            if normalize_team(previous_team) != normalize_team(
                player["team"]
            ):

                raise ValueError(
                    f"Player '{player['player']}' appears "
                    f"in both '{previous_team}' and "
                    f"'{player['team']}' in the same PDF."
                )

            raise ValueError(
                f"Duplicate player '{player['player']}' "
                f"found in the same squad."
            )

        normalized_players[key] = player["team"]

    print("\n========== EXTRACTED SQUADS ==========")

    for team_name in (team1, team2):

        print(f"\n{team_name}")

        for player in squads:

            if normalize_team(player["team"]) == normalize_team(
                team_name
            ):

                print(
                    " -",
                    player["player"],
                    "| Captain:", player["captain"],
                    "| WK:", player["wicketkeeper"]
                )

    print("\n======================================\n")

    return squads


# =========================================================
# 4. INNINGS HEADER
# =========================================================

def parse_innings_header(lines):

    pattern = re.compile(
        r"^(.+?)\s+(\d+)/(\d+)\s*"
        r"\(([\d.]+)\s*Ov\)"
        r"(?:\s*\(1st Innings\))?$",
        re.I
    )

    for line in lines:

        match = pattern.match(line)

        if match:

            team, runs, wickets, overs = match.groups()

            return {

                "team": clean(team),

                "runs": number(runs),

                "wickets": number(wickets),

                "overs": overs

            }

    raise ValueError(
        "Could not identify innings header."
    )


# =========================================================
# 5. BATTING SCORECARD
# =========================================================

def parse_batting(lines):

    start = find_exact_label(
        lines,
        "Batsman"
    )

    if start == -1:
        raise ValueError(
            "Batsman heading not found."
        )

    end = find_exact_label(
        lines,
        "Bowler",
        start + 1
    )

    if end == -1:
        raise ValueError(
            "Bowler heading not found after batting table."
        )

    batting = []

    i = start + 1

    while i < end:

        if not lines[i].isdigit():

            i += 1
            continue

        if i + 8 >= end:

            break

        player_name = lines[i + 1]
        dismissal = lines[i + 2]

        values = lines[i + 3:i + 9]

        if len(values) != 6:

            i += 1
            continue

        if not all(
            re.fullmatch(r"\d+(?:\.\d+)?", value)
            for value in values
        ):

            i += 1
            continue

        batting.append({

            "player": clean(
                re.sub(
                    r"\s*\((?:c|wk|rh[b]|lh[b])\)",
                    "",
                    player_name,
                    flags=re.I
                )
            ),

            "runs": number(values[0]),

            "balls": number(values[1]),

            "minutes": number(values[2]),

            "fours": number(values[3]),

            "sixes": number(values[4]),

            "strike_rate": number(values[5], False),

            "dismissal": dismissal,

            "not_out": (
                dismissal.casefold() == "not out"
            )

        })

        i += 9

    return batting


# =========================================================
# 6. BOWLING SCORECARD
# =========================================================

def parse_bowling(lines):

    start = find_exact_label(
        lines,
        "Bowler"
    )

    if start == -1:
        raise ValueError(
            "Bowler heading not found."
        )

    bowling = []

    i = start + 1

    while i < len(lines):

        if lines[i].casefold() in (
            "to bat",
            "fall of wickets",
            "extras"
        ):

            break

        if not lines[i].isdigit():

            i += 1
            continue

        if i + 11 >= len(lines):

            break

        player_name = lines[i + 1]

        values = lines[i + 2:i + 12]

        if len(values) != 10:

            i += 1
            continue

        if not all(
            re.fullmatch(r"\d+(?:\.\d+)?", value)
            for value in values
        ):

            i += 1
            continue

        bowling.append({

            "player": clean(
                re.sub(
                    r"\s*\((?:c|wk|rh[b]|lh[b])\)",
                    "",
                    player_name,
                    flags=re.I
                )
            ),

            "overs": values[0],

            "maidens": number(values[1]),

            "runs": number(values[2]),

            "wickets": number(values[3]),

            "dots": number(values[4]),

            "fours": number(values[5]),

            "sixes": number(values[6]),

            "wides": number(values[7]),

            "no_balls": number(values[8]),

            "economy": number(values[9], False)

        })

        i += 12

    return bowling


# =========================================================
# 7. EXTRAS
# =========================================================

def parse_extras(text):

    extras = {}

    match = re.search(
        r"Extras:\s*\((.*?)\)\s*(\d+)",
        text,
        re.I | re.S
    )

    if not match:
        return extras

    details = match.group(1)

    for key, value in re.findall(
        r"([a-z]+)\s+(\d+)",
        details,
        re.I
    ):

        extras[key.lower()] = number(value)

    extras["total"] = number(
        match.group(2)
    )

    return extras


# =========================================================
# 8. FALL OF WICKETS
# =========================================================

def parse_fall_of_wickets(text):

    match = re.search(
        r"Fall of Wickets\s*(.*?)(?=\nNo\s+Bowler|\Z)",
        text,
        re.I | re.S
    )

    if not match:
        return ""

    return clean(match.group(1))


# =========================================================
# 9. COMPLETE INNINGS PARSER
# =========================================================

def parse_innings(text):

    lines = read_lines(text)

    header = parse_innings_header(lines)

    batting = parse_batting(lines)

    bowling = parse_bowling(lines)

    innings = {

        **header,

        "batting": batting,

        "bowling": bowling,

        "extras": parse_extras(text),

        "fall_of_wickets": parse_fall_of_wickets(text)

    }

    if not batting:

        raise ValueError(
            f"No batting records found for {header['team']}."
        )

    if not bowling:

        raise ValueError(
            f"No bowling records found for {header['team']}."
        )

    return innings


# =========================================================
# 10. COMPLETE PDF PARSER
# =========================================================

def parse_pdf(file_path):

    doc = fitz.open(file_path)

    try:

        if len(doc) < 4:

            raise ValueError(
                "Expected at least four pages in the "
                "Cricheroes PDF."
            )

        pages = [
            page.get_text("text")
            for page in doc
        ]

        # PAGE 1: MATCH DETAILS

        data = parse_match_details(
            pages[0]
        )

        # PAGE 2: PLAYING SQUADS

        data["squads"] = parse_squads(
            pages[1],
            data["team1"],
            data["team2"]
        )

        # PAGES 3 AND 4: INNINGS

        data["innings"] = []

        for page_text in pages[2:]:

            if re.search(
                r"\b1st Innings\b",
                page_text,
                re.I
            ):

                innings = parse_innings(
                    page_text
                )

                data["innings"].append(
                    innings
                )

        # -------------------------------------------------
        # VALIDATE INNINGS COUNT
        # -------------------------------------------------

        if len(data["innings"]) != 2:

            raise ValueError(
                f"Expected two innings, but extracted "
                f"{len(data['innings'])}."
            )

        # -------------------------------------------------
        # VALIDATE INNINGS TEAMS
        # -------------------------------------------------

        expected = {
            normalize_team(data["team1"]),
            normalize_team(data["team2"])
        }

        extracted = {
            normalize_team(item["team"])
            for item in data["innings"]
        }

        # -------------------------------------------------
        # DEBUG INFORMATION
        # -------------------------------------------------

        print("\n========== SECTOURNEY PDF DEBUG ==========")

        print("\nMATCH DETAILS")

        print("Team 1:", data["team1"])
        print("Team 2:", data["team2"])

        print("Toss:", data["toss"])
        print("Winner:", data["winner"])
        print("Result:", data["result"])

        print("\nINNINGS")

        for item in data["innings"]:

            print(
                f"\n{item['team']} "
                f"{item['runs']}/{item['wickets']} "
                f"({item['overs']} Ov)"
            )

            print(
                "Batting records:",
                len(item["batting"])
            )

            print(
                "Bowling records:",
                len(item["bowling"])
            )

        print("\nEXPECTED TEAMS:", expected)
        print("EXTRACTED TEAMS:", extracted)

        print("\n==========================================\n")

        if expected != extracted:

            raise ValueError(
                "Extracted innings teams do not match "
                "match details. "
                f"Expected: {expected}, "
                f"Extracted: {extracted}"
            )

        return data

    finally:

        doc.close()
