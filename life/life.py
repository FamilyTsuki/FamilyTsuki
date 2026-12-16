"""Conway's Game of Life, played by clicking on a GitHub README.

python3 life/life.py issues.json done.txt

issues.json  open issues, from `gh issue list --json number,title,author`
done.txt     output: the issue numbers that were handled
"""
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
README = HERE.parent / "README.md"
STATE = HERE / "state.json"
REPO = "FamilyTsuki/FamilyTsuki"
START, END = "<!-- LIFE:START -->", "<!-- LIFE:END -->"
W, H = 12, 10

# First board: a cat face
FIRST = """
.#........#.
.##......##.
.##########.
.#........#.
.#.##..##.#.
.#........#.
.#...##...#.
.##......##.
...######...
............
""".split()

COMMAND = re.compile(r"life: (?:cell ([A-L])([1-9]|10)|(next)|(jump)|(shuffle))")


def load():
    if STATE.exists():
        return json.loads(STATE.read_text())
    return {"generation": 0, "clicks": 0, "players": [], "board": FIRST}


def step(board):
    def neighbours(x, y):
        return sum(
            board[(y + dy) % H][(x + dx) % W] == "#"
            for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dx or dy
        )

    def lives(x, y):
        n = neighbours(x, y)
        return n == 3 or (n == 2 and board[y][x] == "#")

    return ["".join("#" if lives(x, y) else "." for x in range(W)) for y in range(H)]


def shuffle():
    return ["".join("#" if random.random() < 0.35 else "." for _ in range(W)) for _ in range(H)]


def play(state, title, login):
    """Apply one issue title. Returns False when it is not a valid move."""
    move = COMMAND.fullmatch(title.strip())
    if not move:
        return False
    column, row, next_, jump, _ = move.groups()
    if column:
        x, y = ord(column) - ord("A"), int(row) - 1
        line = state["board"][y]
        state["board"][y] = line[:x] + (".#"[line[x] == "."]) + line[x + 1:]
    elif next_ or jump:
        for _ in range(10 if jump else 1):
            state["board"] = step(state["board"])
            state["generation"] += 1
    else:
        state["board"] = shuffle()
        state["generation"] = 0
    state["clicks"] += 1
    if re.fullmatch(r"[A-Za-z0-9-]{1,39}", login):
        state["players"] = ([login] + [p for p in state["players"] if p != login])[:5]
    return True


def link(command):
    title = ("life: " + command).replace(":", "%3A").replace(" ", "%20")
    body = "Just%20press%20the%20green%20button.%20The%20cats%20will%20do%20the%20rest."
    return f"https://github.com/{REPO}/issues/new?title={title}&body={body}"


def render(state):
    rows = []
    for y, line in enumerate(state["board"]):
        cells = ""
        for x, cell in enumerate(line):
            name = f"{chr(65 + x)}{y + 1}"
            image, alt = ("alive", "cat") if cell == "#" else ("dead", "empty")
            cells += (f'<a href="{link("cell " + name)}"><img src="./life/{image}.svg" '
                      f'width="26" height="26" align="top" alt="{name} {alt}"></a>')
        rows.append(cells)
    cats = "".join(state["board"]).count("#")
    players = ", ".join(f'<a href="https://github.com/{p}">{p}</a>' for p in state["players"])
    return f"""{START}
## 🐈 Game of Nine Lives

<p align="center">Conway's Game of Life, with cats. <b>Click a square</b> to add or remove a cat, then press the green button on the next page.</p>

<p align="center">
{"<br>".join(rows)}
</p>

<p align="center">
<a href="{link("next")}"><b>▶ Next generation</b></a> &nbsp;·&nbsp; <a href="{link("jump")}"><b>⏩ Jump 10</b></a> &nbsp;·&nbsp; <a href="{link("shuffle")}"><b>🎲 New litter</b></a>
</p>

<p align="center"><sub>Generation {state["generation"]} · {cats} cats alive · {state["clicks"]} moves played{" · Last players: " + players if players else ""}</sub></p>

<details>
<summary><b>Rules</b></summary>

- A cat with 2 or 3 neighbours stays alive.
- A cat with fewer gets lonely, with more it gets crowded: it leaves.
- An empty square with exactly 3 neighbours gets a new kitten.
- The edges are connected: walk off one side, come back on the other.

The grid updates about 30 seconds after your click. Refresh the page to see it.

</details>
{END}"""


def main():
    state = load()
    done = []
    for issue in sorted(json.loads(Path(sys.argv[1]).read_text()), key=lambda i: i["number"]):
        if play(state, issue["title"], issue["author"]["login"]):
            done.append(issue["number"])
    STATE.write_text(json.dumps(state, indent=2) + "\n")
    Path(sys.argv[2]).write_text("".join(f"{n}\n" for n in done))

    text = README.read_text(encoding="utf-8")
    if START in text and END in text:
        before, rest = text.split(START, 1)
        text = before + render(state) + rest.split(END, 1)[1]
    else:
        text = text.rstrip() + "\n\n" + render(state) + "\n"
    README.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
