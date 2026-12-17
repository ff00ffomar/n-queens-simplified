"""N-Queens Visualizer - النسخة المبسطة: الألوان والرسم والبحث والواجهة كلهم في الملف ده."""

import os
import time
from tkinter import (Tk, Frame, Label, Button, Spinbox, Canvas, StringVar, IntVar,
                     PhotoImage, TclError)

from board import Board
from dfs import dfs

# ---------- الألوان (كانت في design.py) ----------
BG, PANEL, WHITE, GREY = "#0B0B0E", "#14151A", "#F8F9FA", "#ADB5BD"
BOARD_LIGHT, BOARD_DARK = "#F2F4F8", "#121216"
RED, GREEN, PEACH, DARK_TEXT = "#D90429", "#2EC4B6", "#FF9E6D", "#0B0B0E"
CANVAS_SIZE, FONT = 620, "Consolas"
PEACH_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "peach.png")
NO_STATS = {"explored": 0, "backtracks": 0, "solutions": 0}


def font(size, bold=False):
    return (FONT, size, "bold") if bold else (FONT, size)


# ---------- البحث: غلاف صغير حول dfs (كان في solver.py) ----------
class Search:
    """كل نداء next_event بيرجع حدث واحد ويحدّث الإحصاءات."""

    def __init__(self, n, stats, start=None):
        self.board = Board(n, start)
        self.stats = stats
        self.moves = dfs(self.board, [c for c in self.board.cols if c != Board.EMPTY], 0)
        self.finished = False

    def next_event(self):
        if self.finished:
            return None
        try:
            move = next(self.moves)
        except StopIteration:
            self.finished = True
            return {"type": "done", "board": self.board.cols[:], "stats": dict(self.stats)}
        kind = move[0]
        if kind in ("try", "backtrack", "solution"):
            key = {"try": "explored", "backtrack": "backtracks", "solution": "solutions"}[kind]
            self.stats[key] += 1
        event = {"type": kind, "board": self.board.cols[:], "stats": dict(self.stats)}
        if kind in ("try", "place", "backtrack"):
            event["row"], event["col"] = move[1], move[2]
        if kind == "try":
            event["safe"] = move[3]
        return event


# ---------- الرسم: دالتين بس ----------
_peaches = {}


def peach_image(size):
    """صورة الخوخة بحجم size، أو None لو peach.png مش موجود."""
    if size not in _peaches:
        try:
            raw = PhotoImage(file=PEACH_FILE)
            _peaches[size] = raw.subsample(max(1, round(raw.width() / size)))
        except (TclError, OSError):
            _peaches[size] = None
    return _peaches[size]


def draw_peach(canvas, cx, cy, r, photo=None, conflict=False):
    """دايرة واحدة (أو الصورة) للخوخة، وهالة حمرا لو في تعارض."""
    if conflict:
        canvas.create_oval(cx - 1.6 * r, cy - 1.6 * r, cx + 1.6 * r, cy + 1.6 * r, fill=RED, outline="")
    if photo:
        canvas.create_image(cx, cy, image=photo)
    else:
        canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill=PEACH, outline=WHITE)


def draw_threat(canvas, a, b):
    """خط أحمر متقطع بين خوختين بيهددوا بعض."""
    canvas.create_line(a[0], a[1], b[0], b[1], fill=RED, width=2, dash=(6, 4))


# ---------- البورد على الشاشة ----------
class BoardView:
    def __init__(self, parent):
        self.canvas = Canvas(parent, width=CANVAS_SIZE, height=CANVAS_SIZE, bg=BG, highlightthickness=0)
        self.canvas.pack(padx=8, pady=8)
        self.n, self.cell, self.left, self.top = 8, 60, 0, 0

    def center(self, row, col):
        return (self.left + col * self.cell + self.cell / 2, self.top + row * self.cell + self.cell / 2)

    def cell_at(self, x, y):
        col, row = int((x - self.left) // self.cell), int((y - self.top) // self.cell)
        return (row, col) if 0 <= row < self.n and 0 <= col < self.n else None

    def draw(self, board, hint=None):
        canvas = self.canvas
        canvas.delete("all")
        self.n = board.n
        self.cell = 520 // board.n
        self.left = (CANVAS_SIZE - self.cell * self.n) // 2
        self.top = (CANVAS_SIZE - self.cell * self.n) // 2
        right, bottom = self.left + self.cell * self.n, self.top + self.cell * self.n

        for row in range(self.n):
            for col in range(self.n):
                x, y = self.left + col * self.cell, self.top + row * self.cell
                fill = BOARD_LIGHT if (row + col) % 2 == 0 else BOARD_DARK
                canvas.create_rectangle(x, y, x + self.cell, y + self.cell, fill=fill, outline="")
        canvas.create_rectangle(self.left, self.top, right, bottom, outline=RED, width=3)

        threats = board.threats()
        for a, b in threats:
            draw_threat(canvas, self.center(*a), self.center(*b))
        conflict = {spot for pair in threats for spot in pair}
        photo = peach_image(int(self.cell * 0.7))
        for row, col in board.placed():
            draw_peach(canvas, *self.center(row, col), self.cell * 0.22, photo, (row, col) in conflict)

        if hint:
            row, col, safe = hint
            x, y = self.left + col * self.cell, self.top + row * self.cell
            canvas.create_rectangle(x + 3, y + 3, x + self.cell - 3, y + self.cell - 3,
                                    outline=GREEN if safe else RED, width=2, dash=(4, 3))


# ---------- التطبيق ----------
class App:
    MESSAGES = {"place": ("Placed a peach at ({row}, {col}).", GREEN),
                "backtrack": ("Backtracking: removed the peach at ({row}, {col}).", RED),
                "solution": ("SOLUTION FOUND - all {n} peaches are safe!", GREEN),
                "done": ("Search complete.", WHITE),
                "dead_end": ("That starting board cannot be solved.", RED)}

    def __init__(self, root):
        self.root = root
        root.title("N-Queens Visualizer")
        root.configure(bg=BG)
        root.resizable(False, False)
        self.board, self.stats, self.search = Board(8), dict(NO_STATS), None
        self.hint, self.start_time = None, 0.0

        Label(root, text="N-QUEENS  //  DFS + BACKTRACKING", bg=BG, fg=WHITE,
              font=font(16, True)).pack(anchor="w", padx=18, pady=(14, 6))
        body = Frame(root, bg=BG)
        body.pack(padx=16, pady=(0, 14))
        frame = Frame(body, bg=PANEL, highlightbackground=GREY, highlightthickness=1)
        frame.grid(row=0, column=0, padx=(0, 14))
        self.view = BoardView(frame)
        self.view.canvas.bind("<Button-1>", self.on_click)
        self.panel = Frame(body, bg=PANEL, width=300, height=CANVAS_SIZE + 16)
        self.panel.grid(row=0, column=1, sticky="n")
        self.panel.grid_propagate(False)
        self.build_panel()
        self.view.draw(self.board)
        self.refresh_stats()
        self.say("Click a cell to place a peach, or press Step.")

    def build_panel(self):
        self.title("BOARD SIZE (N = 4 ... 12)")
        row = Frame(self.panel, bg=PANEL)
        row.pack(anchor="w", padx=12)
        self.size = IntVar(value=8)
        Spinbox(row, from_=4, to=12, width=4, textvariable=self.size, font=font(11),
                bg=PANEL, fg=WHITE).pack(side="left")
        self.button(row, "Apply", self.change_size, GREY, DARK_TEXT).pack(side="left", padx=(8, 0))

        self.title("CONTROLS")
        for text, command, bg, fg in (("Step", self.step, WHITE, DARK_TEXT),
                                      ("Solve All", self.solve_all, GREEN, DARK_TEXT),
                                      ("Check Validity", self.check_validity, GREY, DARK_TEXT),
                                      ("Reset", self.reset, RED, WHITE)):
            self.button(self.panel, text, command, bg, fg).pack(fill="x", padx=12, pady=3, ipady=4)

        self.title("STATISTICS")
        self.labels = {}
        for key, caption in (("explored", "Explored states"), ("backtracks", "Backtracks"),
                             ("time", "Time"), ("solutions", "Solutions found")):
            line = Frame(self.panel, bg=PANEL)
            line.pack(fill="x", padx=12, pady=1)
            Label(line, text=caption, bg=PANEL, fg=GREY, font=font(10), width=16, anchor="w").pack(side="left")
            self.labels[key] = StringVar(value="0")
            Label(line, textvariable=self.labels[key], bg=PANEL, fg=WHITE, font=font(10, True)).pack(side="left")

        self.title("STATUS")
        self.status = StringVar(value="")
        self.status_label = Label(self.panel, textvariable=self.status, bg=BG, fg=WHITE, font=font(10, True),
                                  wraplength=230, justify="left", anchor="w", padx=8, pady=8)
        self.status_label.pack(fill="x", padx=12)

    def title(self, text):
        Label(self.panel, text=text, bg=PANEL, fg=WHITE, font=font(10, True)).pack(anchor="w", padx=12, pady=(12, 4))

    def button(self, parent, text, command, bg, fg):
        return Button(parent, text=text, command=command, bg=bg, fg=fg, activebackground=WHITE,
                      activeforeground=DARK_TEXT, relief="flat", bd=0, font=font(10, True))

    def say(self, text, color=WHITE):
        self.status.set(text)
        self.status_label.config(fg=color)

    # ---------- تشغيل البحث ----------
    def new_search(self, keep_board):
        self.stats, self.start_time = dict(NO_STATS), time.perf_counter()
        self.search = Search(self.board.n, self.stats, list(self.board.cols) if keep_board else None)

    def step(self):
        if self.search is None:
            self.new_search(keep_board=True)
        event = self.search.next_event()
        if event is None:
            self.say("No more steps - the search is finished.")
        else:
            self.handle(event)

    def solve_all(self):
        self.new_search(keep_board=True)
        while True:
            event = self.search.next_event()
            if event is None:
                self.say("Search finished.")
                return
            self.handle(event)
            if event["type"] in ("solution", "done", "dead_end"):
                return

    def handle(self, event):
        kind = event["type"]
        self.hint = None
        if kind == "try":
            row, col, safe = event["row"], event["col"], event["safe"]
            self.hint = (row, col, safe)
            self.say("Testing ({}, {}): {}".format(row, col, "safe" if safe else "conflict"),
                     GREEN if safe else RED)
        else:
            if kind in ("place", "backtrack", "solution"):
                self.board.cols = list(event["board"])
            text, color = self.MESSAGES[kind]
            self.say(text.format(row=event.get("row"), col=event.get("col"), n=self.board.n), color)
        self.view.draw(self.board, self.hint)
        self.refresh_stats()

    def refresh_stats(self):
        for key in ("explored", "backtracks", "solutions"):
            self.labels[key].set(str(self.stats[key]))
        elapsed = (time.perf_counter() - self.start_time) * 1000.0 if self.start_time else 0.0
        self.labels["time"].set("{:.1f} ms".format(elapsed))

    # ---------- تعديل البورد ----------
    def on_click(self, event):
        self.search, self.hint = None, None
        spot = self.view.cell_at(event.x, event.y)
        if spot:
            self.board.toggle(*spot)
            self.view.draw(self.board)
            self.check_validity()

    def check_validity(self):
        threats, count = self.board.threats(), self.board.count()
        if threats:
            self.say("INVALID - {} threatening pair(s).".format(len(threats)), RED)
        elif self.board.is_solution():
            self.say("VALID SOLUTION - {} peaches, zero conflicts!".format(count), GREEN)
        elif count < self.board.n:
            self.say("No conflicts so far. {} of {} peaches placed.".format(count, self.board.n), GREEN)
        else:
            self.say("Keep editing.")
        self.stats = dict(NO_STATS, solutions=1 if self.board.is_solution() else 0)
        self.start_time = 0.0
        self.refresh_stats()

    def reset(self):
        self.search, self.hint = None, None
        self.board.clear()
        self.stats, self.start_time = dict(NO_STATS), 0.0
        self.view.draw(self.board)
        self.refresh_stats()
        self.say("Board reset.")

    def change_size(self):
        try:
            value = int(self.size.get())
        except (TypeError, ValueError, TclError):
            value = 8
        self.board.resize(max(4, min(12, value)))
        self.size.set(self.board.n)
        self.reset()


def main():
    root = Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
