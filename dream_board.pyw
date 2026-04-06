import tkinter as tk
from tkinter import colorchooser
import time, json, os, math

SAVE_FILE = os.path.join(os.path.expanduser("~"), "dream_board_data.json")

DEFAULT = {
    "quote":      "BUET-র স্বপ্ন পূরণ হবে,\nএকদিন একদিন করে।",
    "bottom":     "তোমার MIT dream মনে রেখো 🎯",
    "day_text":   "SSC Exam  170 days going on",
    "progress":   23,
    "x": 100, "y": 100,
    "width": 310, "height": 640,
    "alpha":      95,
    "bg_color":   "#0b0b18",
    "text_color": "#dde0ff",
    "accent":     "#22c98a",
    "pill1_text": "SSC GPA 5.00",
    "pill2_text": "BUET / SUST",
    "pill3_text": "MIT Graduate",
    "pill4_text": "NASA & Google",
    "progress_label": "BUET পর্যন্ত যাত্রা",
    "font_size_clock": 36,
    "font_size_quote": 12,
}

def load_data():
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as f:
            d = json.load(f)
            for k, v in DEFAULT.items():
                d.setdefault(k, v)
            return d
    except:
        return dict(DEFAULT)

def save_data(data):
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except:
        pass

class DreamBoard:
    def __init__(self):
        self.data = load_data()
        self._drag_x = self._drag_y = 0
        self._start_w = self._start_h = 0
        self._resizing = False
        self._anim_step = 0
        self.pomo_running = False
        self.pomo_seconds = 1500

        self.root = tk.Tk()
        self.root.title("Dream Board")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", self.data["alpha"] / 100)
        self.root.minsize(260, 500)

        self._apply_geometry()
        self._set_icon()
        self._build_ui()
        self._tick()
        self._pulse()
        self.root.mainloop()

    def _apply_geometry(self):
        self.root.geometry(
            f"{self.data['width']}x{self.data['height']}"
            f"+{self.data['x']}+{self.data['y']}"
        )

    def _set_icon(self):
        ico = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dream_board.ico")
        if os.path.exists(ico):
            try: self.root.iconbitmap(ico)
            except: pass

    # ── colors from data ──────────────────────────────────────
    def BG(self):      return self.data["bg_color"]
    def TEXT(self):    return self.data["text_color"]
    def ACCENT(self):  return self.data["accent"]
    def SURFACE(self): return self._darken(self.data["bg_color"], 10)
    def CARD(self):    return self._lighten(self.data["bg_color"], 8)
    def BORDER(self):  return self._lighten(self.data["bg_color"], 20)

    def _lighten(self, hex_col, amt):
        try:
            r = min(255, int(hex_col[1:3], 16) + amt)
            g = min(255, int(hex_col[3:5], 16) + amt)
            b = min(255, int(hex_col[5:7], 16) + amt)
            return f"#{r:02x}{g:02x}{b:02x}"
        except: return hex_col

    def _darken(self, hex_col, amt):
        try:
            r = max(0, int(hex_col[1:3], 16) - amt)
            g = max(0, int(hex_col[3:5], 16) - amt)
            b = max(0, int(hex_col[5:7], 16) - amt)
            return f"#{r:02x}{g:02x}{b:02x}"
        except: return hex_col

    def _build_ui(self):
        # clear
        for w in self.root.winfo_children():
            w.destroy()

        outer = tk.Frame(self.root, bg=self.BORDER(), padx=1, pady=1)
        outer.pack(fill="both", expand=True)
        self.main = tk.Frame(outer, bg=self.BG())
        self.main.pack(fill="both", expand=True)

        # ── Top bar ───────────────────────────────────────────
        bar = tk.Frame(self.main, bg=self.SURFACE(), height=30, cursor="fleur")
        bar.pack(fill="x")
        bar.pack_propagate(False)

        tk.Label(bar, text="✦  Dream Board", bg=self.SURFACE(),
                 fg="#7777aa", font=("Segoe UI", 9)).pack(side="left", padx=10)

        btn_f = tk.Frame(bar, bg=self.SURFACE())
        btn_f.pack(side="right", padx=8)

        def hov(lbl, hc):
            lbl.bind("<Enter>", lambda e: lbl.config(fg=hc))
            lbl.bind("<Leave>", lambda e: lbl.config(fg="#7777aa"))

        settings_btn = tk.Label(btn_f, text="⚙", bg=self.SURFACE(), fg="#7777aa",
                                font=("Segoe UI", 11), cursor="hand2")
        settings_btn.pack(side="left", padx=4)
        settings_btn.bind("<Button-1>", lambda e: self._open_settings())
        hov(settings_btn, "#ffffff")

        edit_btn = tk.Label(btn_f, text="✎", bg=self.SURFACE(), fg="#7777aa",
                            font=("Segoe UI", 11), cursor="hand2")
        edit_btn.pack(side="left", padx=4)
        edit_btn.bind("<Button-1>", lambda e: self._open_edit())
        hov(edit_btn, "#ffffff")

        close_btn = tk.Label(btn_f, text="✕", bg=self.SURFACE(), fg="#7777aa",
                             font=("Segoe UI", 10), cursor="hand2")
        close_btn.pack(side="left", padx=4)
        close_btn.bind("<Button-1>", lambda e: self._quit())
        hov(close_btn, "#ee5588")

        for widget in (bar, *[c for c in bar.winfo_children() if c not in (settings_btn, edit_btn, close_btn, btn_f)]):
            widget.bind("<ButtonPress-1>",   self._drag_start)
            widget.bind("<B1-Motion>",       self._drag_move)
            widget.bind("<ButtonRelease-1>", self._drag_end)

        # ── Content ───────────────────────────────────────────
        c = tk.Frame(self.main, bg=self.BG())
        c.pack(fill="both", expand=True, padx=16, pady=10)

        # Clock
        self.clock_var = tk.StringVar()
        self.ampm_var  = tk.StringVar()
        crow = tk.Frame(c, bg=self.BG())
        crow.pack()
        self.clock_lbl = tk.Label(crow, textvariable=self.clock_var,
                 bg=self.BG(), fg="#ffffff",
                 font=("Segoe UI Light", self.data["font_size_clock"]))
        self.clock_lbl.pack(side="left")
        tk.Label(crow, textvariable=self.ampm_var,
                 bg=self.BG(), fg="#7777aa",
                 font=("Segoe UI", 11)).pack(side="left", anchor="s", pady=6)

        self.date_var = tk.StringVar()
        tk.Label(c, textvariable=self.date_var,
                 bg=self.BG(), fg="#7777aa", font=("Segoe UI", 9)).pack()

        # Day counter
        day_card = tk.Frame(c, bg=self.CARD(), padx=12, pady=8)
        day_card.pack(fill="x", pady=(8, 0))
        self.day_var = tk.StringVar(value=self.data["day_text"])
        self.day_lbl = tk.Label(day_card, textvariable=self.day_var,
                                bg=self.CARD(), fg="#f5a623",
                                font=("Segoe UI", 12, "bold"), cursor="hand2",
                                wraplength=250)
        self.day_lbl.pack()
        self.day_lbl.bind("<Button-1>", lambda e: self._open_edit())

        self._div(c)

        # Quote
        self.quote_var = tk.StringVar(value=self.data["quote"])
        self.quote_lbl = tk.Label(c, textvariable=self.quote_var,
                                  bg=self.BG(), fg=self.TEXT(),
                                  font=("Segoe UI", self.data["font_size_quote"]),
                                  wraplength=250, justify="center", cursor="hand2")
        self.quote_lbl.pack(pady=4)
        self.quote_lbl.bind("<Button-1>", lambda e: self._open_edit())
        tk.Label(c, text="✎ ক্লিক করে বদলাও",
                 bg=self.BG(), fg="#2e2e55", font=("Segoe UI", 8)).pack()

        self._div(c)

        # Pills
        pill_f = tk.Frame(c, bg=self.BG())
        pill_f.pack()
        pill_colors = [
            ("#7788ff","#0d1040"), ("#22c98a","#061f14"),
            ("#f5a623","#1f1200"), ("#ee5588","#1f0616"),
        ]
        keys = ["pill1_text","pill2_text","pill3_text","pill4_text"]
        for i, (key, (fg, pbg)) in enumerate(zip(keys, pill_colors)):
            tk.Label(pill_f, text=self.data[key], bg=pbg, fg=fg,
                     font=("Segoe UI", 9, "bold"),
                     padx=8, pady=5, relief="flat"
                     ).grid(row=i//2, column=i%2, padx=3, pady=3, sticky="ew")

        self._div(c)

        # Progress
        p_top = tk.Frame(c, bg=self.BG())
        p_top.pack(fill="x")
        self.prog_label_var = tk.StringVar(value=self.data["progress_label"])
        tk.Label(p_top, textvariable=self.prog_label_var,
                 bg=self.BG(), fg="#7777aa", font=("Segoe UI", 9)).pack(side="left")
        self.prog_pct = tk.Label(p_top, text=f"{self.data['progress']}%",
                                  bg=self.BG(), fg=self.ACCENT(),
                                  font=("Segoe UI", 9, "bold"))
        self.prog_pct.pack(side="right")

        self.prog_cv = tk.Canvas(c, bg=self.SURFACE(), height=8, highlightthickness=0)
        self.prog_cv.pack(fill="x", pady=4)
        self.prog_cv.bind("<Configure>", self._draw_bar)
        self.prog_cv.bind("<ButtonPress-1>", self._bar_set)
        self.prog_cv.bind("<B1-Motion>",     self._bar_set)

        self._div(c)

        # Pomodoro
        self.pomo_time = tk.StringVar(value="25:00")
        tk.Label(c, textvariable=self.pomo_time,
                 bg=self.BG(), fg="#ffffff",
                 font=("Segoe UI", 22, "bold")).pack()

        btns = tk.Frame(c, bg=self.BG())
        btns.pack(pady=6)
        tk.Button(btns, text="▶ Start", bg="#22c98a", fg="#ffffff", relief="flat",
                  padx=10, bd=0, font=("Segoe UI", 9),
                  command=self._pomo_start).pack(side="left", padx=3)
        tk.Button(btns, text="☕ Break", bg="#5566ee", fg="#ffffff", relief="flat",
                  padx=10, bd=0, font=("Segoe UI", 9),
                  command=self._pomo_break).pack(side="left", padx=3)
        tk.Button(btns, text="↺ Reset", bg="#333355", fg="#7777aa", relief="flat",
                  padx=10, bd=0, font=("Segoe UI", 9),
                  command=self._pomo_reset).pack(side="left", padx=3)

        self.bottom_var = tk.StringVar(value=self.data["bottom"])
        tk.Label(c, textvariable=self.bottom_var,
                 bg=self.BG(), fg="#2e2e55", font=("Segoe UI", 9),
                 wraplength=250, justify="center").pack(pady=4)

        # Resize grip
        grip = tk.Label(self.main, text="⌟", bg=self.BG(), fg=self.BORDER(),
                        font=("Segoe UI", 14), cursor="size_nw_se")
        grip.pack(anchor="se", padx=2)
        grip.bind("<ButtonPress-1>",   self._resize_start)
        grip.bind("<B1-Motion>",       self._resize_move)
        grip.bind("<ButtonRelease-1>", self._resize_end)

    def _div(self, parent):
        tk.Frame(parent, bg=self.BORDER(), height=1).pack(fill="x", pady=5)

    # ── Clock ─────────────────────────────────────────────────
    def _tick(self):
        now = time.localtime()
        h24  = now.tm_hour
        ampm = "AM" if h24 < 12 else "PM"
        h12  = h24 % 12 or 12
        self.clock_var.set(f"{h12:02d}:{now.tm_min:02d}:{now.tm_sec:02d}")
        self.ampm_var.set(f" {ampm}")
        days   = ["সোমবার","মঙ্গলবার","বুধবার","বৃহস্পতিবার","শুক্রবার","শনিবার","রোববার"]
        months = ["জানুয়ারি","ফেব্রুয়ারি","মার্চ","এপ্রিল","মে","জুন",
                  "জুলাই","আগস্ট","সেপ্টেম্বর","অক্টোবর","নভেম্বর","ডিসেম্বর"]
        self.date_var.set(f"{days[now.tm_wday]}, {now.tm_mday} {months[now.tm_mon-1]}")
        self.root.after(1000, self._tick)

    def _pulse(self):
        self._anim_step = (self._anim_step + 1) % 60
        t = self._anim_step / 60
        b = int(162 + 93 * math.sin(t * 2 * math.pi))
        col = f"#{245:02x}{max(0,min(255,b)):02x}{35:02x}"
        try: self.day_lbl.config(fg=col)
        except: pass
        self.root.after(50, self._pulse)

    # ── Progress ──────────────────────────────────────────────
    def _draw_bar(self, event=None):
        cv = self.prog_cv
        cv.delete("all")
        w = cv.winfo_width()
        if w < 2: return
        cv.create_rectangle(0, 0, w, 8, fill=self.SURFACE(), outline="")
        fw = int(w * self.data["progress"] / 100)
        if fw > 0:
            cv.create_rectangle(0, 0, fw, 8, fill=self.ACCENT(), outline="")

    def _bar_set(self, e):
        w = self.prog_cv.winfo_width()
        v = max(0, min(100, round(e.x / w * 100)))
        self.data["progress"] = v
        self.prog_pct.config(text=f"{v}%")
        self._draw_bar()
        save_data(self.data)

    # ── Pomodoro ──────────────────────────────────────────────
    def _pomo_update(self):
        if not self.pomo_running: return
        m = self.pomo_seconds // 60
        s = self.pomo_seconds % 60
        self.pomo_time.set(f"{m:02d}:{s:02d}")
        if self.pomo_seconds > 0:
            self.pomo_seconds -= 1
            self.root.after(1000, self._pomo_update)
        else:
            self.pomo_running = False
            self.pomo_time.set("DONE 🔥")

    def _pomo_start(self):
        if not self.pomo_running:
            self.pomo_seconds = 1500
            self.pomo_running = True
            self._pomo_update()

    def _pomo_break(self):
        self.pomo_running = False
        self.pomo_seconds = 300
        self.pomo_running = True
        self._pomo_update()

    def _pomo_reset(self):
        self.pomo_running = False
        self.pomo_seconds = 1500
        self.pomo_time.set("25:00")

    # ── Drag ──────────────────────────────────────────────────
    def _drag_start(self, e):
        self._drag_x = e.x_root - self.root.winfo_x()
        self._drag_y = e.y_root - self.root.winfo_y()

    def _drag_move(self, e):
        self.root.geometry(f"+{e.x_root-self._drag_x}+{e.y_root-self._drag_y}")

    def _drag_end(self, e):
        self.data["x"] = self.root.winfo_x()
        self.data["y"] = self.root.winfo_y()
        save_data(self.data)

    # ── Resize ────────────────────────────────────────────────
    def _resize_start(self, e):
        self._resize_x = e.x_root
        self._resize_y = e.y_root
        self._start_w  = self.root.winfo_width()
        self._start_h  = self.root.winfo_height()
        self._resizing = True

    def _resize_move(self, e):
        if not self._resizing: return
        nw = max(260, self._start_w + e.x_root - self._resize_x)
        nh = max(500, self._start_h + e.y_root - self._resize_y)
        self.root.geometry(f"{nw}x{nh}")
        self.quote_lbl.config(wraplength=nw - 60)
        self._draw_bar()

    def _resize_end(self, e):
        self._resizing = False
        self.data["width"]  = self.root.winfo_width()
        self.data["height"] = self.root.winfo_height()
        save_data(self.data)

    # ── Edit panel (content) ──────────────────────────────────
    def _open_edit(self):
        win = tk.Toplevel(self.root)
        win.title("লেখা বদলাও")
        win.configure(bg="#12122a")
        win.resizable(False, False)
        win.attributes("-topmost", True)
        win.grab_set()

        def row(label, widget_fn):
            tk.Label(win, text=label, bg="#12122a", fg="#7777aa",
                     font=("Segoe UI", 9)).pack(anchor="w", padx=16, pady=(10,2))
            w = widget_fn()
            w.pack(padx=16, fill="x")
            return w

        q_box = row("মূল উক্তি", lambda: tk.Text(
            win, height=3, width=32, bg="#16163a", fg="#dde0ff",
            insertbackground="#ffffff", font=("Segoe UI", 11), relief="flat", bd=6))
        q_box.insert("1.0", self.data["quote"])

        d_ent = row("Days counter লেখা", lambda: tk.Entry(
            win, bg="#16163a", fg="#dde0ff", insertbackground="#ffffff",
            font=("Segoe UI", 11), relief="flat", bd=6))
        d_ent.insert(0, self.data["day_text"])

        p_ent = row("Progress লেবেল", lambda: tk.Entry(
            win, bg="#16163a", fg="#dde0ff", insertbackground="#ffffff",
            font=("Segoe UI", 11), relief="flat", bd=6))
        p_ent.insert(0, self.data["progress_label"])

        pill_entries = []
        for i in range(1, 5):
            e = row(f"Pill {i}", lambda: tk.Entry(
                win, bg="#16163a", fg="#dde0ff", insertbackground="#ffffff",
                font=("Segoe UI", 11), relief="flat", bd=6))
            e.insert(0, self.data[f"pill{i}_text"])
            pill_entries.append(e)

        b_ent = row("নিচের বার্তা", lambda: tk.Entry(
            win, bg="#16163a", fg="#dde0ff", insertbackground="#ffffff",
            font=("Segoe UI", 11), relief="flat", bd=6))
        b_ent.insert(0, self.data["bottom"])

        def do_save():
            self.data["quote"]          = q_box.get("1.0","end-1c").strip()
            self.data["day_text"]       = d_ent.get().strip()
            self.data["progress_label"] = p_ent.get().strip()
            self.data["bottom"]         = b_ent.get().strip()
            for i, e in enumerate(pill_entries):
                self.data[f"pill{i+1}_text"] = e.get().strip()
            save_data(self.data)
            win.destroy()
            self._build_ui()

        btn_row = tk.Frame(win, bg="#12122a")
        btn_row.pack(pady=14)
        tk.Button(btn_row, text="বাতিল", bg="#16163a", fg="#7777aa",
                  relief="flat", padx=14, bd=0, command=win.destroy).pack(side="left", padx=6)
        tk.Button(btn_row, text="  সেভ করো  ", bg="#5566ee", fg="#ffffff",
                  relief="flat", padx=14, bd=0, command=do_save).pack(side="left", padx=6)
        win.bind("<Escape>", lambda e: win.destroy())

    # ── Settings panel (appearance) ───────────────────────────
    def _open_settings(self):
        win = tk.Toplevel(self.root)
        win.title("⚙ Settings")
        win.configure(bg="#12122a")
        win.resizable(False, False)
        win.attributes("-topmost", True)
        win.grab_set()

        def section(text):
            tk.Label(win, text=text, bg="#12122a", fg="#5566ee",
                     font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=16, pady=(14,2))

        def row_entry(label, key, width=8):
            f = tk.Frame(win, bg="#12122a")
            f.pack(fill="x", padx=16, pady=3)
            tk.Label(f, text=label, bg="#12122a", fg="#7777aa",
                     font=("Segoe UI", 9), width=18, anchor="w").pack(side="left")
            var = tk.StringVar(value=str(self.data[key]))
            e = tk.Entry(f, textvariable=var, bg="#16163a", fg="#dde0ff",
                         insertbackground="#ffffff", font=("Segoe UI", 10),
                         relief="flat", bd=4, width=width)
            e.pack(side="left")
            return var, key

        def row_color(label, key):
            f = tk.Frame(win, bg="#12122a")
            f.pack(fill="x", padx=16, pady=3)
            tk.Label(f, text=label, bg="#12122a", fg="#7777aa",
                     font=("Segoe UI", 9), width=18, anchor="w").pack(side="left")
            preview = tk.Label(f, bg=self.data[key], width=4, relief="flat")
            preview.pack(side="left", padx=4)
            val = [self.data[key]]
            def pick(p=preview, v=val, k=key):
                color = colorchooser.askcolor(color=v[0], title=f"Pick {k}")[1]
                if color:
                    v[0] = color
                    p.config(bg=color)
                    self.data[k] = color
            tk.Button(f, text="Pick", bg="#22224a", fg="#aaaacc",
                      relief="flat", padx=8, bd=0, command=pick).pack(side="left")

        # Size
        section("আকার")
        vars_keys = []
        vars_keys.append(row_entry("Width (px)", "width", 6))
        vars_keys.append(row_entry("Height (px)", "height", 6))
        vars_keys.append(row_entry("Transparency %", "alpha", 6))

        # Font
        section("Font Size")
        vars_keys.append(row_entry("Clock font size", "font_size_clock", 6))
        vars_keys.append(row_entry("Quote font size", "font_size_quote", 6))

        # Colors
        section("রং")
        row_color("Background", "bg_color")
        row_color("Text color", "text_color")
        row_color("Accent color", "accent")

        def do_apply():
            for var, key in vars_keys:
                try:
                    val = int(var.get())
                    if key == "alpha":
                        val = max(20, min(100, val))
                    self.data[key] = val
                except:
                    pass
            self.root.attributes("-alpha", self.data["alpha"] / 100)
            self.root.geometry(f"{self.data['width']}x{self.data['height']}")
            save_data(self.data)
            win.destroy()
            self._build_ui()

        btn_row = tk.Frame(win, bg="#12122a")
        btn_row.pack(pady=16)
        tk.Button(btn_row, text="বাতিল", bg="#16163a", fg="#7777aa",
                  relief="flat", padx=14, bd=0, command=win.destroy).pack(side="left", padx=6)
        tk.Button(btn_row, text="  Apply করো  ", bg="#22c98a", fg="#ffffff",
                  relief="flat", padx=14, bd=0, command=do_apply).pack(side="left", padx=6)
        win.bind("<Escape>", lambda e: win.destroy())

    # ── Quit ──────────────────────────────────────────────────
    def _quit(self):
        self.data.update({
            "x": self.root.winfo_x(), "y": self.root.winfo_y(),
            "width": self.root.winfo_width(), "height": self.root.winfo_height(),
        })
        save_data(self.data)
        self.root.destroy()

if __name__ == "__main__":
    DreamBoard()
