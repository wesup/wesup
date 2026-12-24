#!/usr/bin/env python3
"""Interactive Tic-Tac-Toe (Community vs Bot) for GitHub Profile README."""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
STATE_PATH = ROOT / "game" / "state.json"
README_PATH = ROOT / "README.md"
REPO = os.environ.get("GITHUB_REPOSITORY", "wesup/wesup")

START_MARKER = "<!-- TTT:START -->"
END_MARKER = "<!-- TTT:END -->"

WIN_LINES = [
    (0, 1, 2), (3, 4, 5), (6, 7, 8),
    (0, 3, 6), (1, 4, 7), (2, 5, 8),
    (0, 4, 8), (2, 4, 6),
]
CELL_NAMES = ["A1", "B1", "C1", "A2", "B2", "C2", "A3", "B3", "C3"]
TITLE_RE = re.compile(r"^ttt\|(?:move\|([0-8])|reset)$")
SAFE_USER_RE = re.compile(r"^[A-Za-z0-9-]{1,39}$")


def load_state() -> dict:
    return json.loads(STATE_PATH.read_text(encoding="utf-8"))


def save_state(state: dict) -> None:
    STATE_PATH.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


def check_winner(board: list[str]) -> str | None:
    for a, b, c in WIN_LINES:
        if board[a] and board[a] == board[b] == board[c]:
            return board[a]
    return None


def find_winning_move(board: list[str], mark: str) -> int | None:
    for a, b, c in WIN_LINES:
        vals = [board[a], board[b], board[c]]
        if vals.count(mark) == 2 and vals.count("") == 1:
            for idx in (a, b, c):
                if board[idx] == "":
                    return idx
    return None


def pick_bot_move(board: list[str]) -> int | None:
    empty = [i for i, v in enumerate(board) if v == ""]
    if not empty:
        return None
    # 1. Always take immediate win
    win = find_winning_move(board, "O")
    if win is not None:
        return win
    # 2. Block immediate human win most of the time (beatable, not frustrating)
    block = find_winning_move(board, "X")
    if block is not None and random.random() < 0.8:
        return block
    # 3. Prefer center or corners with light randomness
    if board[4] == "" and random.random() < 0.7:
        return 4
    corners = [i for i in (0, 2, 6, 8) if board[i] == ""]
    if corners and random.random() < 0.7:
        return random.choice(corners)
    return random.choice(empty)


def issue_url(title: str, body: str) -> str:
    return (
        f"https://github.com/{REPO}/issues/new"
        f"?title={quote(title, safe='')}&body={quote(body, safe='')}"
    )


def render_block(state: dict) -> str:
    board: list[str] = state["board"]
    status: str = state["status"]
    winner: str | None = state.get("winner")
    scores = state["scores"]
    last_moves = state.get("last_moves", [])

    rows_html = []
    for r in range(3):
        cells = []
        for c in range(3):
            idx = r * 3 + c
            val = board[idx]
            if val == "X":
                cell = '<img src="./assets/ttt/x.svg" width="44" height="44" alt="X">'
            elif val == "O":
                cell = '<img src="./assets/ttt/o.svg" width="44" height="44" alt="O">'
            elif status == "playing":
                url = issue_url(
                    f"ttt|move|{idx}",
                    f"Click Create to place X on {CELL_NAMES[idx]}. GitHub Actions updates the board in ~10s.",
                )
                cell = (
                    f'<a href="{url}" title="Play {CELL_NAMES[idx]}">'
                    f'<img src="./assets/ttt/empty.svg" width="44" height="44" alt="{CELL_NAMES[idx]}">'
                    f"</a>"
                )
            else:
                cell = '<img src="./assets/ttt/empty.svg" width="44" height="44" alt="empty">'
            cells.append(f'<td align="center">{cell}</td>')
        rows_html.append("    <tr>" + "".join(cells) + "</tr>")

    reset_url = issue_url(
        "ttt|reset",
        "Click Create to start a fresh Tic-Tac-Toe board.",
    )

    if status == "playing":
        status_line = "Your turn as **X** — click any empty cell to make a move."
    elif winner == "X":
        status_line = f"**Humans win!** — [Start a new game]({reset_url})"
    elif winner == "O":
        status_line = f"**Bot wins this round.** — [Play again]({reset_url})"
    else:
        status_line = f"**Draw.** — [Start a new game]({reset_url})"

    score_line = (
        f"<samp>humans {scores['humans']} · draws {scores['draws']} · bot {scores['bot']}</samp>"
    )

    if last_moves:
        formatted = []
        for m in last_moves[-4:]:
            who = f"@{m['who']}" if m["who"] != "bot" else "bot"
            formatted.append(f"{who} `{m['mark']}→{CELL_NAMES[m['cell']]}`")
        moves_line = "Recent moves: " + " · ".join(formatted)
    else:
        moves_line = f"Fresh board · [reset]({reset_url})"

    if status == "playing" and last_moves:
        moves_line += f" · [reset]({reset_url})"

    return "\n".join([
        START_MARKER,
        status_line,
        "",
        "<table>",
        *rows_html,
        "</table>",
        "",
        f"{score_line}<br/>",
        f"<sub>{moves_line}</sub>",
        END_MARKER,
    ])


def update_readme(state: dict) -> None:
    text = README_PATH.read_text(encoding="utf-8")
    pattern = re.compile(
        re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER),
        re.DOTALL,
    )
    if not pattern.search(text):
        raise RuntimeError("TTT markers not found in README.md")
    new_text = pattern.sub(render_block(state), text, count=1)
    README_PATH.write_text(new_text, encoding="utf-8")


def sanitize_author(raw: str) -> str:
    raw = raw.strip().lstrip("@")
    return raw if SAFE_USER_RE.match(raw) else "player"


def process_issue(title: str, author: str) -> tuple[bool, str]:
    m = TITLE_RE.match(title.strip())
    if not m:
        return False, "IGNORED"

    state = load_state()
    who = sanitize_author(author)

    if title.strip() == "ttt|reset":
        state["board"] = [""] * 9
        state["status"] = "playing"
        state["winner"] = None
        state["last_moves"] = []
        save_state(state)
        update_readme(state)
        return True, f"Board reset by @{who}. Ready for a new game!"

    idx = int(m.group(1))
    board = state["board"]

    if state["status"] != "playing":
        return True, "This game is already finished — click **Start a new game** on the profile to reset the board."

    if board[idx] != "":
        return True, f"Cell `{CELL_NAMES[idx]}` is already taken — pick another empty square on the profile."

    board[idx] = "X"
    state["last_moves"] = (state.get("last_moves", []) + [{"who": who, "mark": "X", "cell": idx}])[-8:]

    winner = check_winner(board)
    if winner == "X":
        state["status"] = "finished"
        state["winner"] = "X"
        state["scores"]["humans"] += 1
        reply = f"Nice move (`X → {CELL_NAMES[idx]}`), @{who} — **Humans win!** Board updated."
    elif "" not in board:
        state["status"] = "finished"
        state["winner"] = None
        state["scores"]["draws"] += 1
        reply = f"Played `X → {CELL_NAMES[idx]}` — it's a **draw**! Board updated."
    else:
        bot_idx = pick_bot_move(board)
        if bot_idx is not None:
            board[bot_idx] = "O"
            state["last_moves"] = (state["last_moves"] + [{"who": "bot", "mark": "O", "cell": bot_idx}])[-8:]
            bot_win = check_winner(board)
            if bot_win == "O":
                state["status"] = "finished"
                state["winner"] = "O"
                state["scores"]["bot"] += 1
                reply = f"You played `X → {CELL_NAMES[idx]}`, bot countered `O → {CELL_NAMES[bot_idx]}` — **Bot wins!**"
            elif "" not in board:
                state["status"] = "finished"
                state["winner"] = None
                state["scores"]["draws"] += 1
                reply = f"You played `X → {CELL_NAMES[idx]}`, bot played `O → {CELL_NAMES[bot_idx]}` — **Draw!**"
            else:
                reply = f"Played `X → {CELL_NAMES[idx]}`, bot countered `O → {CELL_NAMES[bot_idx]}`. Board updated!"
        else:
            reply = f"Played `X → {CELL_NAMES[idx]}`. Board updated!"

    save_state(state)
    update_readme(state)
    return True, reply


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--render-only", action="store_true")
    parser.add_argument("--reply-file", type=str, default="")
    args = parser.parse_args()

    if args.render_only:
        update_readme(load_state())
        return 0

    title = os.environ.get("ISSUE_TITLE", "")
    author = os.environ.get("ISSUE_AUTHOR", "player")
    handled, reply = process_issue(title, author)
    if args.reply_file:
        Path(args.reply_file).write_text(reply, encoding="utf-8")
    print(reply)
    return 0 if handled else 2


if __name__ == "__main__":
    sys.exit(main())
