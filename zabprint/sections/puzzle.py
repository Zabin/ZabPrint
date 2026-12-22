"""One puzzle a day: sudoku, word search, maze or cryptogram, in rotation.
Made here from the date, no network."""

import random
import textwrap

from PIL import Image, ImageDraw

from ..page import WIDTH, font

TITLE = "Puzzle"

WORDS = {
    "Space": "ORBIT COMET NEBULA PLANET GALAXY ROCKET LUNAR SOLAR ECLIPSE METEOR",
    "Weather": "RAIN SNOW FROST WIND CLOUD STORM SLEET FOG HAIL GUST",
    "Canada": "MAPLE BEAVER TUNDRA MOUNTIE HOCKEY POUTINE OTTAWA QUEBEC YUKON LOONIE",
    "Animals": "BEAR OTTER MOOSE LYNX WOLF EAGLE HERON FOX RAVEN CARIBOU",
}
QUOTES = (
    ("That's one small step for man, one giant leap for mankind.", "Neil Armstrong"),
    ("We choose to go to the Moon in this decade and do the other things, not "
     "because they are easy, but because they are hard.", "John F. Kennedy"),
    ("If I have seen further it is by standing on the shoulders of giants.",
     "Isaac Newton"),
    ("The only thing we have to fear is fear itself.", "Franklin D. Roosevelt"),
    ("It was the best of times, it was the worst of times.", "Charles Dickens"),
    ("Reality must take precedence over public relations, for nature cannot be "
     "fooled.", "Richard Feynman"),
    ("I took the one less traveled by, and that has made all the difference.",
     "Robert Frost"),
    ("It is a truth universally acknowledged, that a single man in possession "
     "of a good fortune, must be in want of a wife.", "Jane Austen"),
)


def _canvas(height):
    img = Image.new("1", (WIDTH, height), 1)
    draw = ImageDraw.Draw(img)
    draw.fontmode = "1"
    return img, draw


# --- sudoku ---------------------------------------------------------------

def solutions(grid, limit=2):
    """Number of ways to complete a flat 81-cell grid, counting up to `limit`."""
    rows, cols, boxes = [0] * 9, [0] * 9, [0] * 9
    empty = []
    for i, v in enumerate(grid):
        if v:
            rows[i // 9] |= 1 << v
            cols[i % 9] |= 1 << v
            boxes[i // 27 * 3 + i % 9 // 3] |= 1 << v
        else:
            empty.append(i)

    def solve():
        if not empty:
            return 1
        best, best_free = None, None
        for k, i in enumerate(empty):       # fewest choices first
            used = rows[i // 9] | cols[i % 9] | boxes[i // 27 * 3 + i % 9 // 3]
            free = [v for v in range(1, 10) if not used >> v & 1]
            if best is None or len(free) < len(best_free):
                best, best_free = k, free
                if len(free) < 2:
                    break
        i = empty.pop(best)
        r, c, b = i // 9, i % 9, i // 27 * 3 + i % 9 // 3
        count = 0
        for v in best_free:
            for unit, j in ((rows, r), (cols, c), (boxes, b)):
                unit[j] |= 1 << v
            count += solve()
            for unit, j in ((rows, r), (cols, c), (boxes, b)):
                unit[j] &= ~(1 << v)
            if count >= limit:
                break
        empty.insert(best, i)
        return count

    return min(solve(), limit)


def make_sudoku(rng, clues=30):
    """A grid with exactly one solution and at least `clues` numbers given."""
    def order():
        return [g * 3 + r for g in rng.sample(range(3), 3) for r in rng.sample(range(3), 3)]
    digits, rows, cols = rng.sample(range(1, 10), 9), order(), order()
    grid = [digits[(3 * (r % 3) + r // 3 + c) % 9] for r in rows for c in cols]
    left = 81
    for i in rng.sample(range(81), 81):
        if left == clues:
            break
        keep, grid[i] = grid[i], 0
        if solutions(grid) == 1:
            left -= 1
        else:
            grid[i] = keep
    return grid


def draw_sudoku(rng):
    grid, cell, x0 = make_sudoku(rng), 56, 34
    img, d = _canvas(9 * cell + 8)
    big = font(34, True)
    for i in range(10):
        w = 5 if i % 3 == 0 else 1
        d.line((x0, 3 + i * cell, x0 + 9 * cell, 3 + i * cell), fill=0, width=w)
        d.line((x0 + i * cell, 3, x0 + i * cell, 3 + 9 * cell), fill=0, width=w)
    for i, v in enumerate(grid):
        if v:
            d.text((x0 + (i % 9 + .5) * cell, 3 + (i // 9 + .5) * cell), str(v),
                   font=big, fill=0, anchor="mm")
    return img


# --- word search ----------------------------------------------------------

def make_word_search(rng, words, size=14):
    """(grid, {word: (row, col, drow, dcol)}) with every word placed."""
    steps = [(r, c) for r in (-1, 0, 1) for c in (-1, 0, 1) if r or c]
    while True:
        grid, placed = {}, {}
        for word in sorted(words, key=len, reverse=True):
            for _ in range(300):
                dr, dc = rng.choice(steps)
                r, c = rng.randrange(size), rng.randrange(size)
                end = r + dr * (len(word) - 1), c + dc * (len(word) - 1)
                spots = [(r + dr * k, c + dc * k) for k in range(len(word))]
                if all(0 <= e < size for e in end) and all(
                        grid.get(s, ch) == ch for s, ch in zip(spots, word)):
                    grid.update(zip(spots, word))
                    placed[word] = (r, c, dr, dc)
                    break
        if len(placed) == len(words):
            break
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    return [[grid.get((r, c)) or rng.choice(letters) for c in range(size)]
            for r in range(size)], placed


def draw_word_search(rng, words):
    grid, _ = make_word_search(rng, words)
    cell, x0 = 38, 22
    img, d = _canvas(14 * cell + 8)
    f = font(26, True)
    d.rectangle((x0, 2, x0 + 14 * cell, 2 + 14 * cell), outline=0, width=3)
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            d.text((x0 + (c + .5) * cell, 2 + (r + .5) * cell), ch, font=f,
                   fill=0, anchor="mm")
    return img


# --- maze -----------------------------------------------------------------

def make_maze(rng, size=19):
    """Set of open doorways {((r, c), (r, c))}; every cell is connected."""
    doors, seen, stack = set(), {(0, 0)}, [(0, 0)]
    while stack:
        r, c = stack[-1]
        near = [n for n in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1))
                if 0 <= n[0] < size and 0 <= n[1] < size and n not in seen]
        if not near:
            stack.pop()
            continue
        n = rng.choice(near)
        doors.add(tuple(sorted((stack[-1], n))))
        seen.add(n)
        stack.append(n)
    return doors


def draw_maze(rng, size=19):
    doors, cell = make_maze(rng, size), 28
    x0, y0, side = (WIDTH - size * 28) // 2, 26, size * cell
    img, d = _canvas(side + 52)
    # Border, open at the top left and bottom right
    d.line((x0 + cell, y0, x0 + side, y0), fill=0, width=3)
    d.line((x0, y0 + side, x0 + side - cell, y0 + side), fill=0, width=3)
    d.line((x0, y0, x0, y0 + side), fill=0, width=3)
    d.line((x0 + side, y0, x0 + side, y0 + side), fill=0, width=3)
    for r in range(size):
        for c in range(size):
            x, y = x0 + c * cell, y0 + r * cell
            if c + 1 < size and ((r, c), (r, c + 1)) not in doors:
                d.line((x + cell, y, x + cell, y + cell), fill=0, width=3)
            if r + 1 < size and ((r, c), (r + 1, c)) not in doors:
                d.line((x, y + cell, x + cell, y + cell), fill=0, width=3)
    small = font(20, True)
    d.text((x0, 0), "IN", font=small, fill=0)
    d.text((x0 + side, y0 + side + 4), "OUT", font=small, fill=0, anchor="ra")
    return img


# --- cryptogram -----------------------------------------------------------

def make_cipher(rng):
    """Letter -> different letter."""
    plain = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    while True:
        mixed = rng.sample(plain, 26)
        if all(a != b for a, b in zip(plain, mixed)):
            return dict(zip(plain, mixed))


def draw_cryptogram(quote, cipher):
    cell, row_h = 22, 66
    lines = textwrap.wrap(quote.upper(), WIDTH // cell)
    img, d = _canvas(len(lines) * row_h + 4)
    f = font(24, True)
    for n, text in enumerate(lines):
        for i, ch in enumerate(text):
            x, y = i * cell, n * row_h
            if ch in cipher:
                d.line((x + 2, y + 28, x + cell - 4, y + 28), fill=0, width=2)
            d.text((x + cell / 2, y + 32), cipher.get(ch, ch), font=f, fill=0,
                   anchor="ma")
    return img


# --------------------------------------------------------------------------

def fetch(cfg):
    return None


def build(page, data, now, cfg, kind=None):
    day = now.date().toordinal()
    rng = random.Random(day)
    kind = day % 4 if kind is None else kind
    if kind == 0:
        page.para("Sudoku: 1 to 9 in each row, column and box.")
        page.gap()
        page.picture(draw_sudoku(rng))
    elif kind == 1:
        theme = rng.choice(sorted(WORDS))
        words = WORDS[theme].split()
        page.para(f"Word search: {theme}. Words run in any direction.")
        page.gap()
        page.picture(draw_word_search(rng, words))
        page.gap()
        page.para(", ".join(words))
    elif kind == 2:
        page.para("Maze: find the way from IN to OUT.")
        page.gap()
        page.picture(draw_maze(rng))
    else:
        quote, author = rng.choice(QUOTES)
        cipher = make_cipher(rng)
        used = sorted(set(quote.upper()) & set(cipher))
        hints = ", ".join(f"{cipher[c]} is {c}" for c in sorted(rng.sample(used, 2)))
        page.para(f"Cryptogram: each letter stands for another. Hint: {hints}.")
        page.gap()
        page.picture(draw_cryptogram(quote, cipher))
        page.line("- " + author)
