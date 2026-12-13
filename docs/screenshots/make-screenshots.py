#!/usr/bin/env python3
"""
Regenerates the README screenshots in docs/screenshots/.

It runs the real shkeep in a pseudo-terminal against throwaway demo vaults,
replays the terminal output into a small screen emulator and renders the
result as a macOS-style window (Tokyo Night colors, JetBrains Mono) with
headless Chromium.

Requirements: python3, chromium, JetBrains Mono (or its Nerd Font) and an
emoji font. Nothing touches your real vault or your clipboard.

Usage:  docs/screenshots/make-screenshots.py [scene ...]
        (no arguments = every scene; see SCENES at the bottom)
"""
import html
import os
import pty
import re
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SHKEEP = os.path.join(ROOT, "shkeep")
OUT_DIR = os.path.join(ROOT, "docs", "screenshots")
FAKE_DATA_DIR = "/home/user/.local/share/shkeep"

MASTER = "correct-horse-battery"
WORK_MASTER = "work-vault-2026"
PERSONAL_MASTER = "personal-vault-1"

ENTRIES = [
    ("GitHub", "octo-dev", "Personal account + 2FA"),
    ("Gmail", "jane.doe@gmail.com", "Main email"),
    ("AWS Console", "admin@acme.io", "Production account (root)"),
    ("Netflix", "jane.doe@gmail.com", "Family plan"),
    ("Home Wi-Fi", "", "WPA3 router password"),
    ("Bank of Somewhere", "jdoe-4821", "Online banking"),
]

# ───────────────────────────── Running shkeep ─────────────────────────────

class Env:
    def __init__(self):
        self.tmp = tempfile.mkdtemp(prefix="shkeep-shots-")
        self.data = os.path.join(self.tmp, "data")
        self.bin = os.path.join(self.tmp, "bin")
        os.makedirs(self.bin)
        # Fake clipboard, so the screenshots never touch the real one
        clip = os.path.join(self.tmp, "clip")
        for name, body in (("wl-copy", f'[ "${{1:-}}" = --clear ] && : > {clip} || cat > {clip}'),
                           ("wl-paste", f"cat {clip} 2>/dev/null")):
            path = os.path.join(self.bin, name)
            with open(path, "w") as f:
                f.write(f"#!/bin/sh\n{body}\n")
            os.chmod(path, 0o755)

    def environ(self):
        env = {k: v for k, v in os.environ.items()
               if k not in ("SHKEEP_DB", "NO_COLOR", "DISPLAY")}
        env.update(SHKEEP_DATA_DIR=self.data, SHKEEP_COLOR="always",
                   TERM="xterm-256color", COLUMNS="140", LINES="60",
                   WAYLAND_DISPLAY="fake", PATH=self.bin + ":" + os.environ["PATH"],
                   INPUTRC="/dev/null")
        return env

    def run(self, args, stdin_text):
        subprocess.run([SHKEEP, *args], input=stdin_text.encode(), env=self.environ(),
                       stdout=subprocess.DEVNULL, check=True)

    def seed(self):
        """Creates the demo vaults."""
        self.run(["db", "create", "vault"], MASTER + "\n")
        for title, user, desc in ENTRIES:
            self.run(["-d", "vault", "add", title, "-u", user, "-d", desc, "-l", "24"], MASTER + "\n")
        self.run(["db", "create", "work"], WORK_MASTER + "\n")
        self.run(["-d", "work", "add", "VPN", "-u", "jdoe", "-d", "Office VPN"], WORK_MASTER + "\n")
        self.run(["db", "create", "old-laptop"], PERSONAL_MASTER + "\n")

    def cleanup(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


def drive(env, args, steps, timeout=30):
    """Runs shkeep in a pty. steps = [(regex to wait for, text to type or None)].
    Returns everything written to the terminal."""
    pid, fd = pty.fork()
    if pid == 0:
        os.execvpe(SHKEEP, ["shkeep", *args], env.environ())
    # A wide terminal, so nothing wraps
    import fcntl, struct, termios
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", 60, 140, 0, 0))
    out, seen = b"", 0
    for pat, text in steps:
        end = time.time() + timeout
        while True:
            m = re.search(pat.encode(), strip_ansi(out[seen:]))
            if m:
                seen = len(out)
                break
            if time.time() > end:
                raise RuntimeError(f"timeout waiting for {pat!r}:\n{out.decode(errors='replace')}")
            r, _, _ = select.select([fd], [], [], 0.1)
            if r:
                try:
                    data = os.read(fd, 65536)
                except OSError:
                    data = b""
                if not data:
                    raise RuntimeError(f"shkeep exited waiting for {pat!r}")
                out += data
        if text is not None:
            time.sleep(0.05)
            os.write(fd, text.encode())
    # Let the last output arrive, then stop the program
    end = time.time() + 0.4
    while time.time() < end:
        r, _, _ = select.select([fd], [], [], 0.05)
        if r:
            try:
                data = os.read(fd, 65536)
            except OSError:
                break
            if not data:
                break
            out += data
    try:
        os.kill(pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    os.waitpid(pid, 0)
    os.close(fd)
    return out.replace(env.data.encode(), FAKE_DATA_DIR.encode())


ANSI_RE = re.compile(rb"\x1b\[[0-9;?]*[A-Za-z]|\x1b\][^\x07]*\x07|\x1b[()][A-Z0-9]")

def strip_ansi(b):
    return ANSI_RE.sub(b"", b)

# ─────────────────────────── Screen emulation ────────────────────────────

def char_width(ch):
    return 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1


class Screen:
    def __init__(self, stop_at_clear=False):
        self.stop_at_clear = stop_at_clear   # keep only what was shown before the first clear
        self.stopped = False
        self.rows = [[]]
        self.x = self.y = 0
        self.style = {}

    def _row(self):
        while len(self.rows) <= self.y:
            self.rows.append([])
        row = self.rows[self.y]
        while len(row) < self.x:
            row.append((" ", {}))
        return row

    def put(self, ch):
        w = char_width(ch)
        row = self._row()
        cell = (ch, dict(self.style))
        if self.x < len(row):
            row[self.x] = cell
        else:
            row.append(cell)
        if w == 2:
            if self.x + 1 < len(row):
                row[self.x + 1] = ("", {})
            else:
                row.append(("", {}))
        self.x += w

    def sgr(self, params):
        codes = [int(p) if p else 0 for p in params.split(";")] if params else [0]
        for c in codes:
            if c == 0:
                self.style = {}
            elif c == 1:
                self.style["bold"] = True
            elif c == 2:
                self.style["dim"] = True
            elif c == 3:
                self.style["italic"] = True
            elif c == 22:
                self.style.pop("bold", None); self.style.pop("dim", None)
            elif c == 23:
                self.style.pop("italic", None)
            elif 30 <= c <= 37 or 90 <= c <= 97:
                self.style["fg"] = c
            elif c == 39:
                self.style.pop("fg", None)

    def feed(self, data):
        if self.stopped:
            return
        text = data.decode("utf-8", errors="replace")
        i = 0
        while i < len(text):
            ch = text[i]
            if ch == "\x1b":
                m = re.match(r"\x1b\[([0-9;?]*)([A-Za-z])", text[i:])
                if m:
                    params, final = m.groups()
                    if final == "m":
                        self.sgr(params)
                    elif final == "J" and params in ("2", "3"):
                        if self.stop_at_clear:
                            self.stopped = True
                            return
                        self.rows, self.x, self.y = [[]], 0, 0
                    elif final == "H":
                        nums = [int(n) for n in params.split(";") if n.isdigit()]
                        self.y = (nums[0] - 1) if nums else 0
                        self.x = (nums[1] - 1) if len(nums) > 1 else 0
                    elif final == "K":
                        row = self._row()
                        del row[self.x:]
                    elif final == "C":
                        self.x += int(params or 1)
                    elif final == "D":
                        self.x = max(0, self.x - int(params or 1))
                    i += len(m.group(0))
                    continue
                m = re.match(r"\x1b\][^\x07]*\x07|\x1b[()][A-Z0-9]|\x1b.", text[i:])
                i += len(m.group(0)) if m else 1
                continue
            if ch == "\r":
                self.x = 0
            elif ch == "\n":
                self.y += 1
            elif ch == "\b":
                self.x = max(0, self.x - 1)
            elif ch in "\x01\x02\x07":
                pass
            elif ch >= " ":
                self.put(ch)
            i += 1

    def lines(self):
        rows = []
        for row in self.rows:
            while row and row[-1][0] in (" ", "") and not row[-1][1].get("bg"):
                row = row[:-1]
            rows.append(row)
        while rows and not rows[-1]:
            rows.pop()
        while rows and not rows[0]:
            rows.pop(0)
        return rows


def prompt_line(cmd):
    """A fake shell prompt: '$ shkeep args'"""
    first, _, rest = cmd.partition(" ")
    out = (b"\x1b[0m$ \x1b[1;92m" + first.encode() + b"\x1b[0m")
    if rest:
        out += b" " + rest.encode()
    return out + b"\r\n"

# ──────────────────────────────── Rendering ──────────────────────────────

COLORS = {
    31: "#f7768e", 32: "#9ece6a", 33: "#e0af68", 34: "#7aa2f7", 35: "#bb9af7", 36: "#7dcfff", 37: "#c0caf5",
    91: "#f7768e", 92: "#9ece6a", 93: "#e0af68", 94: "#7aa2f7", 95: "#bb9af7", 96: "#7dcfff", 97: "#e9ecff",
}
FG = "#c0caf5"
CHAR_W, LINE_H, FONT = 9, 17.5, 15
MARGIN_X, MARGIN_TOP, MARGIN_BOTTOM = 55, 45, 75
PAD_X, PAD_TOP, PAD_BOTTOM, TITLE_H = 28, 17, 22, 37

def css_for(style):
    css = [f"color:{COLORS.get(style.get('fg'), FG)}"]
    if style.get("bold"):
        css.append("font-weight:700")
    if style.get("italic"):
        css.append("font-style:italic")
    if style.get("dim"):
        css.append("opacity:.55")
    return ";".join(css)


def render(rows, out_png, title="shkeep", min_cols=0):
    cols = max([sum(char_width(c) if c else 0 for c, _ in r) for r in rows] + [min_cols])
    body = []
    for row in rows:
        spans, cur, buf = [], None, ""
        def flush():
            if buf:
                spans.append(f'<span style="{css_for(cur)}">{buf}</span>')
        for ch, style in row:
            if ch == "":
                continue
            # Every non-ASCII glyph gets a fixed box so fallback fonts keep the grid
            # (U+FE0E asks for the text form of symbols like ✔ ✘ ℹ instead of color emoji)
            w = char_width(ch)
            piece = html.escape(ch) if ord(ch) < 128 else \
                f'<i class="g{" e" if w == 2 else ""}" style="width:{w * CHAR_W}px">{html.escape(ch)}{"" if w == 2 else chr(0xFE0E)}</i>'
            if style != cur:
                flush(); cur, buf = style, ""
            buf += piece
        flush()
        body.append(f'<div class="l">{"".join(spans)}</div>')

    term_w = cols * CHAR_W
    term_h = len(rows) * LINE_H
    win_w = term_w + 2 * PAD_X + 2
    win_h = TITLE_H + term_h + PAD_TOP + PAD_BOTTOM + 2
    page_w, page_h = int(win_w + 2 * MARGIN_X), int(win_h + MARGIN_TOP + MARGIN_BOTTOM + 0.5)

    doc = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html,body{{margin:0;background:transparent}}
.win{{position:absolute;left:{MARGIN_X}px;top:{MARGIN_TOP}px;width:{win_w - 2}px;height:{win_h - 2}px;
  background:#1a1b26;border:1px solid #2f3449;border-radius:12px;overflow:hidden;
  box-shadow:0 18px 40px rgba(0,0,0,.42),0 2px 8px rgba(0,0,0,.25)}}
.bar{{height:{TITLE_H}px;background:#16161e;position:relative}}
.dot{{position:absolute;top:{TITLE_H / 2 - 6}px;width:12px;height:12px;border-radius:50%}}
.t{{text-align:center;font:14px/{TITLE_H}px 'JetBrainsMono Nerd Font','JetBrains Mono',monospace;color:#565f89}}
.term{{padding:{PAD_TOP}px {PAD_X}px {PAD_BOTTOM}px;font-family:'JetBrainsMono Nerd Font','JetBrains Mono',monospace,'Noto Color Emoji';
  font-size:{FONT}px;color:{FG};font-variant-ligatures:none}}
.l{{height:{LINE_H}px;line-height:{LINE_H}px;white-space:pre}}
.g{{display:inline-block;font-style:normal;text-align:left;overflow:visible;
  font-family:'JetBrainsMono Nerd Font','Noto Sans Mono','Adwaita Mono','Noto Sans Symbols 2',monospace}}
.e{{font-family:'Noto Color Emoji',sans-serif}}
</style></head><body><div class="win"><div class="bar">
<span class="dot" style="left:14px;background:#ff5f57"></span>
<span class="dot" style="left:34px;background:#febc2e"></span>
<span class="dot" style="left:54px;background:#28c840"></span>
<div class="t">{html.escape(title)}</div></div>
<div class="term">{''.join(body)}</div></div></body></html>"""

    with tempfile.TemporaryDirectory() as tmp:
        page = os.path.join(tmp, "page.html")
        with open(page, "w") as f:
            f.write(doc)
        browser = shutil.which("chromium") or shutil.which("google-chrome-stable") or shutil.which("google-chrome")
        if not browser:
            sys.exit("chromium is required")
        subprocess.run([browser, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        "--force-device-scale-factor=2", "--default-background-color=00000000",
                        f"--user-data-dir={os.path.join(tmp, 'profile')}",
                        f"--window-size={page_w},{page_h}", f"--screenshot={out_png}", "file://" + page],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"  wrote {os.path.relpath(out_png, ROOT)}")

# ───────────────────────────────── Scenes ────────────────────────────────

def from_line(rows, pattern):
    """Keeps the rows from the first one that matches pattern."""
    for i, row in enumerate(rows):
        if re.search(pattern, "".join(c for c, _ in row)):
            return rows[i:]
    raise RuntimeError(f"no line matches {pattern!r}")


def menu_steps(choice):
    return [("Master password", MASTER + "\r"), ("Choose an option", choice + "\r")]


def scene_unlock(env):
    out = drive(env, ["-d", "vault"], [
        ("Master password", "wrong-password\r"),
        (r"\(1/3\)", None),
        ("Master password", MASTER + "\r"),
        ("Database unlocked", None),
    ])
    s = Screen(stop_at_clear=True); s.feed(prompt_line("shkeep") + out)
    return s.lines()


def scene_menu(env):
    out = drive(env, ["-d", "vault"], [("Master password", MASTER + "\r"), ("Choose an option", None)])
    s = Screen(); s.feed(out)
    return s.lines()


def scene_db_create(env):
    out = drive(env, ["-d", "vault"], menu_steps("10") + [
        ("Name or path", "personal\r"),
        ("New master password", PERSONAL_MASTER + "\r"),
        ("Repeat the master password", PERSONAL_MASTER + "\r"),
        (r"Open it now", "y\r"),
        ("Press any key", None),
    ])
    s = Screen(); s.feed(out)
    return from_line(s.lines(), "Create database ━")


def scene_db_delete(env):
    out = drive(env, ["-d", "vault"], menu_steps("12") + [
        ("Database", "old-laptop\r"),
        ("Master password of", PERSONAL_MASTER + "\r"),
        ("permanently", "y\r"),
        ("Press any key", None),
    ])
    s = Screen(); s.feed(out)
    return from_line(s.lines(), "Delete database ━")


def scene_cli(env):
    feed = b""
    for cmd, steps in (
        ("shkeep list", [("Master password", MASTER + "\r")]),
        ("shkeep copy-pass github", [("Master password", MASTER + "\r")]),
        ('shkeep set-desc 4 "Family plan (4 screens)"', [("Master password", MASTER + "\r")]),
        ("shkeep -d work db delete -y", [("Master password of work", WORK_MASTER + "\r")]),
    ):
        args = re.findall(r'"[^"]*"|\S+', cmd)[1:]
        args = [a.strip('"') for a in args]
        steps = steps + [(r"(✔|✘|└─|DESCRIPTION[\s\S]*\n\s*\n)", None)]
        feed += prompt_line(cmd) + drive(env, args, steps)
    feed += prompt_line("shkeep db list") + drive(env, ["db", "list"], [("current", None)])
    s = Screen(); s.feed(feed)
    return s.lines()


SCENES = {
    "unlock": scene_unlock,
    "menu": scene_menu,
    "db-create": scene_db_create,
    "db-delete": scene_db_delete,
    "cli": scene_cli,
}


def main():
    names = sys.argv[1:] or list(SCENES)
    for n in names:
        if n not in SCENES:
            sys.exit(f"unknown scene {n!r}; choose from: {', '.join(SCENES)}")
    for name in names:
        env = Env()   # fresh vaults for every scene, so they never affect each other
        try:
            env.seed()
            print(f"• {name}")
            render(SCENES[name](env), os.path.join(OUT_DIR, f"{name}.png"))
        finally:
            env.cleanup()


if __name__ == "__main__":
    main()
