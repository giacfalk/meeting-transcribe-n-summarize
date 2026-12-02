"""Small custom widgets for things the native Tk ones can't theme (dark) on Windows."""

import tkinter as tk

_TROUGH = "#181825"
_TRACK = "#2a2a3a"      # the scrollbar groove: subtle but visible on the dark panels
_THUMB = "#45475a"
_THUMB_HOVER = "#585b70"
_BG = "#1e1e2e"
_SURFACE = "#313244"
_SURFACE_HI = "#45475a"
_ACCENT = "#89b4fa"
_TEXT_MAIN = "#cdd6f4"
_TEXT_SUB = "#a6adc8"


class LevelMeter(tk.Canvas):
    """Two thin horizontal level bars (mic + system) so you can see audio is arriving."""

    _FULL = 0.15   # the RMS level that fills a bar

    def __init__(self, parent, labels=("Mic", "Sys"), width=200, bg=_BG):
        super().__init__(parent, width=width, height=15 * len(labels) + 3, bg=bg,
                         highlightthickness=0, bd=0)
        self._bars = []
        colors = ("#a6e3a1", "#89b4fa")   # green mic, blue system
        x0, x1 = 30, width - 2
        for i, label in enumerate(labels):
            y = 4 + i * 15
            self.create_text(2, y + 4, text=label, anchor="w", fill=_TEXT_SUB,
                             font=("Segoe UI", 7, "bold"))
            self.create_rectangle(x0, y, x1, y + 8, fill=_SURFACE, width=0)
            fill = self.create_rectangle(x0, y, x0, y + 8, fill=colors[i % len(colors)], width=0)
            self._bars.append((fill, x0, x1, y, y + 8))

    def set_levels(self, *levels):
        for (fill, x0, x1, y0, y1), level in zip(self._bars, levels, strict=False):
            frac = min(1.0, max(0.0, level / self._FULL))
            self.coords(fill, x0, y0, x0 + (x1 - x0) * frac, y1)


def make_select(parent, var, values, command=None, font=("Segoe UI", 10)):
    """A dark read-only dropdown (a value box + a menu), matching the Settings dialog.

    Returns the box frame; it carries a .rebuild(values) to refresh the options.
    """
    box = tk.Frame(parent, bg=_SURFACE)
    lbl = tk.Label(box, textvariable=var, bg=_SURFACE, fg=_TEXT_MAIN, font=font, anchor="w")
    lbl.pack(side="left", fill="x", expand=True, padx=(10, 0), pady=5)
    mb = tk.Menubutton(box, text="▾", bg=_SURFACE, fg=_TEXT_SUB, activebackground=_SURFACE,
                       activeforeground=_ACCENT, relief="flat", bd=0, cursor="hand2", font=font,
                       padx=10)
    menu = tk.Menu(mb, tearoff=0, bg=_SURFACE_HI, fg=_TEXT_MAIN, activebackground=_ACCENT,
                   activeforeground=_BG, bd=0, font=font)

    def rebuild(vals):
        menu.delete(0, "end")
        for value in vals:
            menu.add_command(label=value,
                             command=lambda v=value: (var.set(v), command and command()))
    rebuild(values)
    mb["menu"] = menu
    mb.pack(side="right", fill="y")

    def popup(_e=None):
        menu.tk_popup(box.winfo_rootx(), box.winfo_rooty() + box.winfo_height())
    box.bind("<Button-1>", popup)
    lbl.bind("<Button-1>", popup)
    box.rebuild = rebuild
    return box


class DarkScrollbar(tk.Canvas):
    """A thin, flat, dark vertical scrollbar.

    A drop-in for tk.Scrollbar -- it has set(lo, hi) and takes a `command` (the scrolled
    widget's yview) -- used where the classic Tk scrollbar stays light/native on Windows.
    """

    def __init__(self, parent, command, width=10, trough=_TRACK):
        super().__init__(parent, width=width, bg=trough, highlightthickness=0, bd=0, takefocus=0)
        self._command = command
        self._lo, self._hi = 0.0, 1.0
        self._thumb = self.create_rectangle(0, 0, 0, 0, fill=_THUMB, width=0)
        self.bind("<Configure>", lambda _e: self._redraw())
        self.bind("<Button-1>", self._jump)
        self.bind("<B1-Motion>", self._jump)
        self.bind("<Enter>", lambda _e: self.itemconfig(self._thumb, fill=_THUMB_HOVER))
        self.bind("<Leave>", lambda _e: self.itemconfig(self._thumb, fill=_THUMB))
        self.bind("<MouseWheel>", lambda e: self._command("scroll", int(-e.delta / 120), "units"))

    def set(self, lo, hi):               # called by the scrolled widget via yscrollcommand
        self._lo, self._hi = float(lo), float(hi)
        self._redraw()

    def _redraw(self):
        if self._lo <= 0.0 and self._hi >= 1.0:   # everything fits: no thumb
            self.coords(self._thumb, 0, 0, 0, 0)
            return
        h, w = self.winfo_height(), self.winfo_width()
        y0, y1 = self._lo * h, self._hi * h
        if y1 - y0 < 24:                           # keep the thumb grabbable
            mid = (y0 + y1) / 2
            y0, y1 = mid - 12, mid + 12
        self.coords(self._thumb, 2, y0 + 1, w - 2, y1 - 1)

    def _jump(self, event):
        h = max(1, self.winfo_height())
        span = self._hi - self._lo
        self._command("moveto", min(max(event.y / h - span / 2, 0.0), max(0.0, 1.0 - span)))


def make_scrolled_text(parent, **opts):
    """A tk.Text paired with a DarkScrollbar inside a frame. Returns (frame, text): pack or
    grid the frame and use the text like a normal Text widget."""
    bg = opts.get("bg", _TROUGH)
    frame = tk.Frame(parent, bg=bg)
    text = tk.Text(frame, **opts)
    bar = DarkScrollbar(frame, command=text.yview)
    text.configure(yscrollcommand=bar.set)
    bar.pack(side="right", fill="y")
    text.pack(side="left", fill="both", expand=True)
    return frame, text
