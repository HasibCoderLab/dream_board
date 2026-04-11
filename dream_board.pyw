import tkinter as tk
from tkinter import colorchooser
import time, json, os, math, datetime

SAVE_FILE = os.path.join(os.path.expanduser("~"), "dream_board_data.json")

DEFAULT = {
    "quote":          "BUET-র স্বপ্ন পূরণ হবে,\nএকদিন একদিন করে।",
    "bottom":         "তোমার MIT dream মনে রেখো 🎯",
    "ssc_label":      "Days Go To SSC 2027 Exam",
    "ssc_date":       "2027-02-01",
    "progress":       23,
    "x": 100, "y": 100,
    "width": 320, "height": 720,
    "alpha":          95,
    "bg_color":       "#07071a",
    "text_color":     "#dde0ff",
    "accent":         "#22c98a",
    "pill1_text":     "SSC GPA 5.00",
    "pill2_text":     "BUET / SUST",
    "pill3_text":     "MIT Graduate",
    "pill4_text":     "NASA & Google",
    "progress_label": "BUET পর্যন্ত যাত্রা",
    "font_size_clock": 28,
    "font_size_quote": 11,
    "tasks":          [],
}

# Bengali renders well with Nirmala UI (ships with Windows 8+)
BN_FONT  = "Nirmala UI"
UI_FONT  = "Segoe UI"
CLK_FONT = "Consolas"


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


def parse_ssc_date(s):
    try:
        y, m, d = s.split("-")
        return datetime.date(int(y), int(m), int(d))
    except:
        return datetime.date(2027, 2, 1)


def days_to_ssc(date_str):
    return max(0, (parse_ssc_date(date_str) - datetime.date.today()).days)


class DreamBoard:
    def __init__(self):
        self.data = load_data()
        self._drag_x = self._drag_y = 0
        self._start_w = self._start_h = 0
        self._resizing   = False
        self._anim_step  = 0
        self._clock_step = 0
        self.pomo_running = False
        self.pomo_seconds = 1500

        self.root = tk.Tk()
        self.root.title("Dream Board")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", self.data["alpha"] / 100)
        self.root.minsize(260, 560)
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
        ico = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "dream_board.ico")
        if os.path.exists(ico):
            try: self.root.iconbitmap(ico)
            except: pass

    # ── colour helpers ─────────────────────────────────────────
    def BG(self):     return self.data["bg_color"]
    def TEXT(self):   return self.data["text_color"]
    def ACCENT(self): return self.data["accent"]

    def _adj(self, hex_col, amt):
        """Shift all RGB channels by amt, clamped 0-255."""
        try:
            r = max(0, min(255, int(hex_col[1:3], 16) + amt))
            g = max(0, min(255, int(hex_col[3:5], 16) + amt))
            b = max(0, min(255, int(hex_col[5:7], 16) + amt))
            return f"#{r:02x}{g:02x}{b:02x}"
        except:
            return hex_col

    def _card(self):  return self._adj(self.BG(), +10)
    def _surf(self):  return self._adj(self.BG(), +6)
    def _bord(self):  return self._adj(self.BG(), +22)

    # ── UI ─────────────────────────────────────────────────────
    def _build_ui(self):
        for w in self.root.winfo_children():
            w.destroy()

        # Glowing double border
        ob2 = tk.Frame(self.root,
                       bg=self._adj(self.ACCENT(), -95),
                       padx=2, pady=2)
        ob2.pack(fill="both", expand=True)
        ob1 = tk.Frame(ob2,
                       bg=self._adj(self.BG(), +28),
                       padx=1, pady=1)
        ob1.pack(fill="both", expand=True)
        self.main = tk.Frame(ob1, bg=self.BG())
        self.main.pack(fill="both", expand=True)

        # ── Title bar ──────────────────────────────────────────
        bar = tk.Frame(self.main, bg=self._surf(), height=30, cursor="fleur")
        bar.pack(fill="x")
        bar.pack_propagate(False)

        accent_strip = tk.Frame(bar, bg=self.ACCENT(), width=3)
        accent_strip.pack(side="left", fill="y")

        tk.Label(bar, text="  ✦ Dream Board",
                 bg=self._surf(),
                 fg=self._adj(self.ACCENT(), -10),
                 font=(UI_FONT, 9, "bold")).pack(side="left")

        btn_f = tk.Frame(bar, bg=self._surf())
        btn_f.pack(side="right", padx=6)

        def hov(lbl, on):
            lbl.bind("<Enter>", lambda e: lbl.config(fg=on))
            lbl.bind("<Leave>", lambda e: lbl.config(fg="#3d3d6a"))

        for sym, cmd, hc in [
            ("⚙", self._open_settings, "#9999ff"),
            ("✎", self._open_edit,     "#9999ff"),
            ("☑", self._open_tasks,    "#22c98a"),
            ("✕", self._quit,          "#ff4466"),
        ]:
            lbl = tk.Label(btn_f, text=sym, bg=self._surf(),
                           fg="#3d3d6a", font=(UI_FONT, 11), cursor="hand2")
            lbl.pack(side="left", padx=3)
            lbl.bind("<Button-1>", lambda e, fn=cmd: fn())
            hov(lbl, hc)

        # bind drag to bar background (not buttons)
        for w in [bar, accent_strip]:
            w.bind("<ButtonPress-1>",   self._drag_start)
            w.bind("<B1-Motion>",       self._drag_move)
            w.bind("<ButtonRelease-1>", self._drag_end)

        # ── Scrollable content area ────────────────────────────
        sc = tk.Canvas(self.main, bg=self.BG(),
                       highlightthickness=0, bd=0)
        sc.pack(fill="both", expand=True)
        pad = tk.Frame(sc, bg=self.BG())
        _id = sc.create_window((0, 0), window=pad, anchor="nw")
        pad.bind("<Configure>",
                 lambda e: sc.configure(scrollregion=sc.bbox("all")))
        sc.bind("<Configure>",
                lambda e: sc.itemconfig(_id, width=e.width))
        sc.bind("<MouseWheel>",
                lambda e: sc.yview_scroll(int(-1*(e.delta/120)), "units"))

        # inner padding frame
        c = tk.Frame(pad, bg=self.BG())
        c.pack(fill="both", expand=True, padx=14, pady=8)

        # ── Digital Clock (canvas) ─────────────────────────────
        self.clock_cv = tk.Canvas(c, bg=self.BG(), height=62,
                                  highlightthickness=0)
        self.clock_cv.pack(fill="x")

        self.date_var = tk.StringVar()
        tk.Label(c, textvariable=self.date_var,
                 bg=self.BG(), fg="#3d3d6a",
                 font=(BN_FONT, 9)).pack()

        self._div(c)

        # ── SSC Countdown ──────────────────────────────────────
        ssc_card = tk.Frame(c, bg=self._card(), padx=10, pady=7,
                            highlightbackground=self._adj(self.BG(), +30),
                            highlightthickness=1)
        ssc_card.pack(fill="x", pady=(2, 0))

        self.ssc_var = tk.StringVar()
        self._update_ssc()
        self.ssc_lbl = tk.Label(ssc_card, textvariable=self.ssc_var,
                                bg=self._card(), fg="#f5a623",
                                font=(BN_FONT, 11, "bold"),
                                cursor="hand2", wraplength=270,
                                justify="center")
        self.ssc_lbl.pack()
        self.ssc_lbl.bind("<Button-1>", lambda e: self._open_edit())

        self._div(c)

        # ── Motivational quote ──────────────────────────────────
        self.quote_var = tk.StringVar(value=self.data["quote"])
        self.quote_lbl = tk.Label(c, textvariable=self.quote_var,
                                  bg=self.BG(), fg=self.TEXT(),
                                  font=(BN_FONT, self.data["font_size_quote"]),
                                  wraplength=268, justify="center",
                                  cursor="hand2")
        self.quote_lbl.pack(pady=(2, 0))
        self.quote_lbl.bind("<Button-1>", lambda e: self._open_edit())
        tk.Label(c, text="✎ ক্লিক করে বদলাও",
                 bg=self.BG(), fg="#232340",
                 font=(BN_FONT, 8)).pack(pady=(1, 0))

        self._div(c)

        # ── Dream Pills ────────────────────────────────────────
        pill_f = tk.Frame(c, bg=self.BG())
        pill_f.pack(pady=2)
        pill_cfg = [
            ("#7799ff", "#090e38"),
            ("#22c98a", "#03180c"),
            ("#f5a623", "#190d00"),
            ("#ff5599", "#19000e"),
        ]
        keys = ["pill1_text", "pill2_text", "pill3_text", "pill4_text"]
        for i, (key, (fg, pbg)) in enumerate(zip(keys, pill_cfg)):
            wrap = tk.Frame(pill_f, bg=pbg,
                            highlightbackground=fg, highlightthickness=1)
            wrap.grid(row=i // 2, column=i % 2,
                      padx=4, pady=3, sticky="ew")
            tk.Label(wrap, text=self.data[key], bg=pbg, fg=fg,
                     font=(UI_FONT, 9, "bold"), padx=8, pady=5).pack()

        self._div(c)

        # ── Progress ───────────────────────────────────────────
        p_top = tk.Frame(c, bg=self.BG())
        p_top.pack(fill="x")
        tk.Label(p_top, text=self.data["progress_label"],
                 bg=self.BG(), fg="#3d3d6a",
                 font=(BN_FONT, 9)).pack(side="left")
        self.prog_pct = tk.Label(p_top,
                                  text=f"{self.data['progress']}%",
                                  bg=self.BG(), fg=self.ACCENT(),
                                  font=(UI_FONT, 9, "bold"))
        self.prog_pct.pack(side="right")

        self.prog_cv = tk.Canvas(c, bg=self._adj(self.BG(), +14),
                                  height=10, highlightthickness=0)
        self.prog_cv.pack(fill="x", pady=4)
        self.prog_cv.bind("<Configure>", self._draw_bar)
        self.prog_cv.bind("<ButtonPress-1>", self._bar_set)
        self.prog_cv.bind("<B1-Motion>",     self._bar_set)

        self._div(c)

        # ── Pomodoro ───────────────────────────────────────────
        pomo_card = tk.Frame(c, bg=self._card(), padx=10, pady=6,
                             highlightbackground=self._adj(self.BG(), +28),
                             highlightthickness=1)
        pomo_card.pack(fill="x")
        tk.Label(pomo_card, text="⏱ Pomodoro",
                 bg=self._card(), fg="#3d3d6a",
                 font=(UI_FONT, 8)).pack()
        self.pomo_time = tk.StringVar(value="25:00")
        tk.Label(pomo_card, textvariable=self.pomo_time,
                 bg=self._card(), fg="#ffffff",
                 font=(CLK_FONT, 22, "bold")).pack()
        btns = tk.Frame(pomo_card, bg=self._card())
        btns.pack(pady=4)
        for txt, cmd, col in [
            ("▶ Start", self._pomo_start, "#22c98a"),
            ("☕ Break", self._pomo_break, "#5566ee"),
            ("↺ Reset", self._pomo_reset, "#202038"),
        ]:
            tk.Button(btns, text=txt, bg=col, fg="#ffffff",
                      relief="flat", padx=10, bd=0,
                      font=(UI_FONT, 9), command=cmd
                      ).pack(side="left", padx=3)

        self._div(c)

        # ── Task mini-preview ──────────────────────────────────
        hdr_f = tk.Frame(c, bg=self.BG())
        hdr_f.pack(fill="x")
        tk.Label(hdr_f, text="📋 Tasks",
                 bg=self.BG(), fg="#5566bb",
                 font=(UI_FONT, 9, "bold")).pack(side="left")
        see_all = tk.Label(hdr_f, text="+ সব দেখো",
                           bg=self.BG(), fg="#2e2e5a",
                           font=(BN_FONT, 8), cursor="hand2")
        see_all.pack(side="right")
        see_all.bind("<Button-1>", lambda e: self._open_tasks())
        see_all.bind("<Enter>", lambda e: see_all.config(fg="#6677cc"))
        see_all.bind("<Leave>", lambda e: see_all.config(fg="#2e2e5a"))

        self.task_preview_f = tk.Frame(c, bg=self.BG())
        self.task_preview_f.pack(fill="x", pady=(2, 4))
        self._refresh_task_preview()

        self._div(c)

        # ── Bottom message (now clearly visible) ───────────────
        self.bottom_var = tk.StringVar(value=self.data["bottom"])
        tk.Label(c, textvariable=self.bottom_var,
                 bg=self.BG(), fg="#7766cc",      # bright enough to see
                 font=(BN_FONT, 10, "italic"),
                 wraplength=268, justify="center").pack(pady=(2, 8))

        # ── Resize grip ────────────────────────────────────────
        grip = tk.Label(self.main, text="⌟",
                        bg=self.BG(), fg=self._bord(),
                        font=(UI_FONT, 14), cursor="size_nw_se")
        grip.pack(anchor="se", padx=2)
        grip.bind("<ButtonPress-1>",   self._resize_start)
        grip.bind("<B1-Motion>",       self._resize_move)
        grip.bind("<ButtonRelease-1>", self._resize_end)

    def _div(self, parent):
        tk.Frame(parent, bg=self._adj(self.BG(), +18),
                 height=1).pack(fill="x", pady=4)

    # ── SSC counter ────────────────────────────────────────────
    def _update_ssc(self):
        d     = days_to_ssc(self.data["ssc_date"])
        label = self.data.get("ssc_label", "Days Go To SSC 2027 Exam")
        if d == 0:
            text = f"🎉 আজই পরীক্ষার দিন! — {label}"
        elif d == 1:
            text = f"🔥 মাত্র ১ দিন বাকি! {label}"
        else:
            text = f"🎯  {d}  {label}"
        self.ssc_var.set(text)

    # ── Animated digital clock ─────────────────────────────────
    def _draw_clock(self):
        cv = self.clock_cv
        cv.delete("all")
        cw = cv.winfo_width()
        if cw < 10:
            return

        now  = time.localtime()
        h24  = now.tm_hour
        ampm = "AM" if h24 < 12 else "PM"
        h12  = h24 % 12 or 12

        sep = ":" if now.tm_sec % 2 == 0 else " "
        txt = f"{h12:02d}{sep}{now.tm_min:02d}{sep}{now.tm_sec:02d}"

        pulse = 0.55 + 0.45 * math.sin(
            (self._clock_step / 40) * 2 * math.pi)

        ac = self.ACCENT()
        ar = max(0, min(255, int(ac[1:3], 16)))
        ag = max(0, min(255, int(ac[3:5], 16)))
        ab = max(0, min(255, int(ac[5:7], 16)))

        cx = cw // 2
        cy = 30
        fs = self.data["font_size_clock"]

        # 6 offset glow passes (no nested loops — fast & clean)
        glow_col = (f"#{min(255,int(ar*pulse)):02x}"
                    f"{min(255,int(ag*pulse)):02x}"
                    f"{min(255,int(ab*pulse)):02x}")
        for ox, oy in [(-2, 0), (2, 0), (0, -2), (0, 2), (-2, -2), (2, 2)]:
            cv.create_text(cx+ox, cy+oy, text=txt,
                           fill=glow_col,
                           font=(CLK_FONT, fs, "bold"))

        # bright white core
        cv.create_text(cx, cy, text=txt,
                       fill="#ffffff",
                       font=(CLK_FONT, fs, "bold"))

        # AM/PM badge
        cv.create_text(cx + fs * 2.95, cy + 14,
                       text=ampm, fill=self.ACCENT(),
                       font=(UI_FONT, 9, "bold"))

        self._clock_step = (self._clock_step + 1) % 40

    # ── Tick ───────────────────────────────────────────────────
    def _tick(self):
        self._draw_clock()
        now = time.localtime()
        days   = ["সোমবার","মঙ্গলবার","বুধবার","বৃহস্পতিবার",
                  "শুক্রবার","শনিবার","রোববার"]
        months = ["জানুয়ারি","ফেব্রুয়ারি","মার্চ","এপ্রিল","মে","জুন",
                  "জুলাই","আগস্ট","সেপ্টেম্বর","অক্টোবর","নভেম্বর","ডিসেম্বর"]
        self.date_var.set(
            f"{days[now.tm_wday]},  {now.tm_mday} {months[now.tm_mon-1]}")
        if now.tm_hour == 0 and now.tm_min == 0 and now.tm_sec == 0:
            self._update_ssc()
        self.root.after(1000, self._tick)

    def _pulse(self):
        self._anim_step = (self._anim_step + 1) % 60
        t   = self._anim_step / 60
        b   = int(130 + 125 * math.sin(t * 2 * math.pi))
        col = f"#{245:02x}{max(0,min(255,b)):02x}{35:02x}"
        try: self.ssc_lbl.config(fg=col)
        except: pass
        self.root.after(50, self._pulse)

    # ── Task mini preview ──────────────────────────────────────
    def _refresh_task_preview(self):
        for w in self.task_preview_f.winfo_children():
            w.destroy()
        tasks   = self.data.get("tasks", [])
        pending = [t for t in tasks if not t["done"]]
        done    = [t for t in tasks if t["done"]]
        show    = (pending + done)[:4]
        if not show:
            tk.Label(self.task_preview_f,
                     text="কোনো টাস্ক নেই — + বাটন চাপো",
                     bg=self.BG(), fg="#252545",
                     font=(BN_FONT, 8)).pack(anchor="w")
            return
        for task in show:
            row = tk.Frame(self.task_preview_f, bg=self.BG())
            row.pack(fill="x", pady=1)
            sym = "✅" if task["done"] else "▪"
            fg  = "#252545" if task["done"] else "#7788bb"
            tk.Label(row, text=sym, bg=self.BG(),
                     font=(UI_FONT, 9)).pack(side="left")
            tk.Label(row, text=task["text"][:34],
                     bg=self.BG(), fg=fg,
                     font=(BN_FONT, 9), anchor="w"
                     ).pack(side="left", padx=4)
        if len(tasks) > 4:
            tk.Label(self.task_preview_f,
                     text=f"... আরো {len(tasks)-4}টা",
                     bg=self.BG(), fg="#252545",
                     font=(BN_FONT, 8)).pack(anchor="w")

    # ── Task Manager window ────────────────────────────────────
    def _open_tasks(self):
        win = tk.Toplevel(self.root)
        win.title("📋 Task Manager")
        win.configure(bg="#0d0d22")
        win.geometry("360x500")
        win.resizable(True, True)
        win.attributes("-topmost", True)
        win.grab_set()

        hdr = tk.Frame(win, bg="#111128", pady=8)
        hdr.pack(fill="x")
        tk.Label(hdr, text="📋 আমার Tasks",
                 bg="#111128", fg="#7788ff",
                 font=(BN_FONT, 13, "bold")).pack(side="left", padx=14)
        count_var = tk.StringVar()
        tk.Label(hdr, textvariable=count_var,
                 bg="#111128", fg="#3d3d6a",
                 font=(UI_FONT, 9)).pack(side="right", padx=14)

        add_f = tk.Frame(win, bg="#0d0d22", pady=6)
        add_f.pack(fill="x", padx=12)
        new_var = tk.StringVar()
        ent = tk.Entry(add_f, textvariable=new_var,
                       bg="#121230", fg="#dde0ff",
                       insertbackground="#fff",
                       font=(BN_FONT, 11), relief="flat", bd=6)
        ent.pack(side="left", fill="x", expand=True, padx=(0, 6))

        def add_task(e=None):
            txt = new_var.get().strip()
            if not txt: return
            self.data["tasks"].append({"text": txt, "done": False})
            save_data(self.data)
            new_var.set("")
            refresh()

        tk.Button(add_f, text="＋ Add",
                  bg="#22c98a", fg="#ffffff", relief="flat",
                  padx=12, bd=0, font=(UI_FONT, 10),
                  command=add_task).pack(side="left")
        ent.bind("<Return>", add_task)
        ent.focus_set()

        fo = tk.Frame(win, bg="#0d0d22")
        fo.pack(fill="both", expand=True, padx=12, pady=4)
        cv2 = tk.Canvas(fo, bg="#0d0d22", highlightthickness=0)
        sb  = tk.Scrollbar(fo, orient="vertical", command=cv2.yview)
        cv2.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        cv2.pack(side="left", fill="both", expand=True)
        lf  = tk.Frame(cv2, bg="#0d0d22")
        lfw = cv2.create_window((0, 0), window=lf, anchor="nw")
        lf.bind("<Configure>",
                lambda e: cv2.configure(scrollregion=cv2.bbox("all")))
        cv2.bind("<Configure>",
                 lambda e: cv2.itemconfig(lfw, width=e.width))

        def _whl(e): cv2.yview_scroll(int(-1*(e.delta/120)), "units")
        cv2.bind_all("<MouseWheel>", _whl)

        def refresh():
            for w in lf.winfo_children(): w.destroy()
            tasks   = self.data.get("tasks", [])
            pending = [t for t in tasks if not t["done"]]
            done    = [t for t in tasks if t["done"]]
            count_var.set(f"✅ {len(done)}/{len(tasks)}")

            for sec_lbl, sec_tasks, is_done in [
                (f"⚡ বাকি আছে ({len(pending)})", pending, False),
                (f"✅ শেষ হয়েছে ({len(done)})",   done,    True),
            ]:
                if not sec_tasks: continue
                tk.Label(lf, text=sec_lbl,
                         bg="#0d0d22", fg="#4455bb",
                         font=(BN_FONT, 9, "bold"),
                         anchor="w").pack(fill="x", pady=(10, 2), padx=4)

                for task in sec_tasks:
                    idx = self.data["tasks"].index(task)
                    rbg = "#10102a" if not is_done else "#0b0b1a"
                    row = tk.Frame(lf, bg=rbg, pady=5, padx=8,
                                   highlightbackground="#1c1c3c",
                                   highlightthickness=1)
                    row.pack(fill="x", pady=2, padx=2)

                    sym = "✅" if is_done else "◻"
                    tgl = tk.Label(row, text=sym, bg=rbg,
                                   fg="#22c98a" if is_done else "#4455cc",
                                   font=(UI_FONT, 12), cursor="hand2")
                    tgl.pack(side="left")

                    def mk_tgl(i=idx):
                        def fn(e):
                            self.data["tasks"][i]["done"] = \
                                not self.data["tasks"][i]["done"]
                            save_data(self.data)
                            refresh(); self._refresh_task_preview()
                        return fn
                    tgl.bind("<Button-1>", mk_tgl())

                    fg_c = "#252545" if is_done else "#aaaacc"
                    tk.Label(row, text=task["text"],
                             bg=rbg, fg=fg_c,
                             font=(BN_FONT, 10),
                             anchor="w", wraplength=235,
                             justify="left").pack(
                                 side="left", padx=8,
                                 fill="x", expand=True)

                    dl = tk.Label(row, text="🗑", bg=rbg, fg="#252545",
                                  font=(UI_FONT, 11), cursor="hand2")
                    dl.pack(side="right")

                    def mk_del(i=idx):
                        def fn(e):
                            self.data["tasks"].pop(i)
                            save_data(self.data)
                            refresh(); self._refresh_task_preview()
                        return fn
                    dl.bind("<Button-1>", mk_del())
                    dl.bind("<Enter>", lambda e, l=dl: l.config(fg="#ff4466"))
                    dl.bind("<Leave>", lambda e, l=dl: l.config(fg="#252545"))

            if done:
                tk.Button(lf, text="🧹 সব শেষগুলো মুছো",
                          bg="#131328", fg="#3d3d6a",
                          relief="flat", padx=10, bd=0,
                          font=(BN_FONT, 9),
                          command=lambda: (
                              self.data.update({
                                  "tasks": [t for t in self.data["tasks"]
                                            if not t["done"]]}),
                              save_data(self.data),
                              refresh(),
                              self._refresh_task_preview()
                          )).pack(pady=8)

        refresh()
        win.bind("<Escape>",
                 lambda e: (cv2.unbind_all("<MouseWheel>"), win.destroy()))

    # ── Drag ───────────────────────────────────────────────────
    def _drag_start(self, e):
        self._drag_x = e.x_root - self.root.winfo_x()
        self._drag_y = e.y_root - self.root.winfo_y()

    def _drag_move(self, e):
        self.root.geometry(f"+{e.x_root-self._drag_x}+{e.y_root-self._drag_y}")

    def _drag_end(self, e):
        self.data["x"] = self.root.winfo_x()
        self.data["y"] = self.root.winfo_y()
        save_data(self.data)

    # ── Resize ─────────────────────────────────────────────────
    def _resize_start(self, e):
        self._resize_x = e.x_root
        self._resize_y = e.y_root
        self._start_w  = self.root.winfo_width()
        self._start_h  = self.root.winfo_height()
        self._resizing = True

    def _resize_move(self, e):
        if not self._resizing: return
        nw = max(260, self._start_w + e.x_root - self._resize_x)
        nh = max(560, self._start_h + e.y_root - self._resize_y)
        self.root.geometry(f"{nw}x{nh}")
        try: self.quote_lbl.config(wraplength=nw - 60)
        except: pass
        self._draw_bar()

    def _resize_end(self, e):
        self._resizing = False
        self.data["width"]  = self.root.winfo_width()
        self.data["height"] = self.root.winfo_height()
        save_data(self.data)

    # ── Progress bar ───────────────────────────────────────────
    def _draw_bar(self, event=None):
        cv = self.prog_cv
        cv.delete("all")
        w = cv.winfo_width()
        if w < 2: return
        cv.create_rectangle(0, 0, w, 10,
                             fill=self._adj(self.BG(), +14), outline="")
        fw = int(w * self.data["progress"] / 100)
        if fw > 0:
            ac = self.ACCENT()
            ar = max(0, min(255, int(ac[1:3], 16)))
            ag = max(0, min(255, int(ac[3:5], 16)))
            ab = max(0, min(255, int(ac[5:7], 16)))
            seg = max(1, fw // 8)
            for i in range(0, fw, seg):
                f_ = i / max(1, fw)
                r_ = max(0, min(255, int(ar * (0.5 + 0.5*f_))))
                g_ = max(0, min(255, int(ag * (0.5 + 0.5*f_))))
                b_ = max(0, min(255, int(ab * (0.5 + 0.5*f_))))
                cv.create_rectangle(i, 0, min(i+seg, fw), 10,
                                     fill=f"#{r_:02x}{g_:02x}{b_:02x}",
                                     outline="")
            cv.create_rectangle(max(0, fw-3), 0, fw, 10,
                                  fill="#ffffff", outline="")

    def _bar_set(self, e):
        w = self.prog_cv.winfo_width()
        v = max(0, min(100, round(e.x / w * 100)))
        self.data["progress"] = v
        self.prog_pct.config(text=f"{v}%")
        self._draw_bar()
        save_data(self.data)

    # ── Pomodoro ───────────────────────────────────────────────
    def _pomo_update(self):
        if not self.pomo_running: return
        m, s = self.pomo_seconds // 60, self.pomo_seconds % 60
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

    # ── Edit panel ─────────────────────────────────────────────
    def _open_edit(self):
        win = tk.Toplevel(self.root)
        win.title("✎ লেখা বদলাও")
        win.configure(bg="#0d0d22")
        win.resizable(False, False)
        win.attributes("-topmost", True)
        win.grab_set()

        BG2   = "#0d0d22"
        ENTRY = "#111130"

        def sec(t):
            tk.Label(win, text=t, bg=BG2, fg="#5566ee",
                     font=(UI_FONT, 9, "bold")).pack(
                anchor="w", padx=16, pady=(12, 2))

        def row(label, wfn):
            tk.Label(win, text=label, bg=BG2, fg="#3d3d6a",
                     font=(BN_FONT, 9)).pack(
                anchor="w", padx=16, pady=(8, 2))
            w = wfn()
            w.pack(padx=16, fill="x")
            return w

        sec("✦ উক্তি ও বার্তা")
        q_box = row("মূল উক্তি", lambda: tk.Text(
            win, height=3, width=34, bg=ENTRY, fg="#dde0ff",
            insertbackground="#fff", font=(BN_FONT, 11),
            relief="flat", bd=6))
        q_box.insert("1.0", self.data["quote"])

        b_ent = row("নিচের বার্তা", lambda: tk.Entry(
            win, bg=ENTRY, fg="#dde0ff", insertbackground="#fff",
            font=(BN_FONT, 11), relief="flat", bd=6))
        b_ent.insert(0, self.data["bottom"])

        sec("🎯 SSC Countdown কাস্টমাইজ")
        ssc_lbl_ent = row(
            "SSC লেবেল  (যেমন: Days Go To SSC 2027 Exam)",
            lambda: tk.Entry(
                win, bg=ENTRY, fg="#dde0ff", insertbackground="#fff",
                font=(BN_FONT, 11), relief="flat", bd=6))
        ssc_lbl_ent.insert(0, self.data.get("ssc_label",
                                             "Days Go To SSC 2027 Exam"))

        ssc_date_ent = row(
            "Target Date  (YYYY-MM-DD)",
            lambda: tk.Entry(
                win, bg=ENTRY, fg="#dde0ff", insertbackground="#fff",
                font=(UI_FONT, 11), relief="flat", bd=6))
        ssc_date_ent.insert(0, self.data.get("ssc_date", "2027-02-01"))

        # live preview
        preview_var = tk.StringVar()
        def update_preview(*_):
            try:
                d = days_to_ssc(ssc_date_ent.get().strip())
                lbl = ssc_lbl_ent.get().strip() or "Days Go To SSC 2027 Exam"
                preview_var.set(f"Preview → 🎯  {d}  {lbl}")
            except:
                preview_var.set("তারিখ format ঠিক নেই")
        ssc_date_ent.bind("<KeyRelease>", update_preview)
        ssc_lbl_ent.bind("<KeyRelease>", update_preview)
        update_preview()
        tk.Label(win, textvariable=preview_var,
                 bg=BG2, fg="#f5a623",
                 font=(BN_FONT, 9),
                 wraplength=300).pack(padx=16, anchor="w", pady=(4, 0))

        sec("📊 Progress ও Pills")
        p_ent = row("Progress লেবেল", lambda: tk.Entry(
            win, bg=ENTRY, fg="#dde0ff", insertbackground="#fff",
            font=(BN_FONT, 11), relief="flat", bd=6))
        p_ent.insert(0, self.data["progress_label"])

        pill_entries = []
        for i in range(1, 5):
            e = row(f"Pill {i}", lambda: tk.Entry(
                win, bg=ENTRY, fg="#dde0ff", insertbackground="#fff",
                font=(UI_FONT, 11), relief="flat", bd=6))
            e.insert(0, self.data[f"pill{i}_text"])
            pill_entries.append(e)

        def do_save():
            self.data["quote"]          = q_box.get("1.0","end-1c").strip()
            self.data["bottom"]         = b_ent.get().strip()
            self.data["ssc_label"]      = ssc_lbl_ent.get().strip()
            self.data["ssc_date"]       = ssc_date_ent.get().strip()
            self.data["progress_label"] = p_ent.get().strip()
            for i, e in enumerate(pill_entries):
                self.data[f"pill{i+1}_text"] = e.get().strip()
            save_data(self.data)
            win.destroy()
            self._build_ui()

        btn_row = tk.Frame(win, bg=BG2)
        btn_row.pack(pady=14)
        tk.Button(btn_row, text="বাতিল", bg="#111130", fg="#3d3d6a",
                  relief="flat", padx=14, bd=0,
                  command=win.destroy).pack(side="left", padx=6)
        tk.Button(btn_row, text="  সেভ করো  ", bg="#5566ee", fg="#ffffff",
                  relief="flat", padx=14, bd=0,
                  command=do_save).pack(side="left", padx=6)
        win.bind("<Escape>", lambda e: win.destroy())

    # ── Settings panel ─────────────────────────────────────────
    def _open_settings(self):
        win = tk.Toplevel(self.root)
        win.title("⚙ Settings")
        win.configure(bg="#0d0d22")
        win.resizable(False, False)
        win.attributes("-topmost", True)
        win.grab_set()

        BG2   = "#0d0d22"
        ENTRY = "#111130"

        def sec(t):
            tk.Label(win, text=t, bg=BG2, fg="#5566ee",
                     font=(UI_FONT, 9, "bold")).pack(
                anchor="w", padx=16, pady=(14, 2))

        def row_entry(label, key, width=8):
            f = tk.Frame(win, bg=BG2)
            f.pack(fill="x", padx=16, pady=3)
            tk.Label(f, text=label, bg=BG2, fg="#3d3d6a",
                     font=(UI_FONT, 9), width=18,
                     anchor="w").pack(side="left")
            var = tk.StringVar(value=str(self.data[key]))
            tk.Entry(f, textvariable=var, bg=ENTRY, fg="#dde0ff",
                     insertbackground="#fff", font=(UI_FONT, 10),
                     relief="flat", bd=4, width=width).pack(side="left")
            return var, key

        def row_color(label, key):
            f = tk.Frame(win, bg=BG2)
            f.pack(fill="x", padx=16, pady=3)
            tk.Label(f, text=label, bg=BG2, fg="#3d3d6a",
                     font=(UI_FONT, 9), width=18,
                     anchor="w").pack(side="left")
            prev = tk.Label(f, bg=self.data[key], width=4, relief="flat")
            prev.pack(side="left", padx=4)
            val = [self.data[key]]
            def pick(p=prev, v=val, k=key):
                col = colorchooser.askcolor(color=v[0], title=f"Pick {k}")[1]
                if col: v[0]=col; p.config(bg=col); self.data[k]=col
            tk.Button(f, text="Pick", bg="#181835", fg="#9999cc",
                      relief="flat", padx=8, bd=0,
                      command=pick).pack(side="left")

        sec("আকার")
        vk = []
        vk.append(row_entry("Width (px)",     "width",  6))
        vk.append(row_entry("Height (px)",    "height", 6))
        vk.append(row_entry("Transparency %", "alpha",  6))
        sec("Font Size")
        vk.append(row_entry("Clock font",  "font_size_clock", 6))
        vk.append(row_entry("Quote font",  "font_size_quote", 6))
        sec("রং")
        row_color("Background",  "bg_color")
        row_color("Text color",  "text_color")
        row_color("Accent color","accent")

        def do_apply():
            for var, key in vk:
                try:
                    v = int(var.get())
                    if key == "alpha": v = max(20, min(100, v))
                    self.data[key] = v
                except: pass
            self.root.attributes("-alpha", self.data["alpha"] / 100)
            self.root.geometry(
                f"{self.data['width']}x{self.data['height']}")
            save_data(self.data)
            win.destroy()
            self._build_ui()

        btn_row = tk.Frame(win, bg=BG2)
        btn_row.pack(pady=16)
        tk.Button(btn_row, text="বাতিল", bg="#111130", fg="#3d3d6a",
                  relief="flat", padx=14, bd=0,
                  command=win.destroy).pack(side="left", padx=6)
        tk.Button(btn_row, text="  Apply করো  ", bg="#22c98a", fg="#ffffff",
                  relief="flat", padx=14, bd=0,
                  command=do_apply).pack(side="left", padx=6)
        win.bind("<Escape>", lambda e: win.destroy())

    # ── Quit ───────────────────────────────────────────────────
    def _quit(self):
        self.data.update({
            "x": self.root.winfo_x(), "y": self.root.winfo_y(),
            "width": self.root.winfo_width(),
            "height": self.root.winfo_height(),
        })
        save_data(self.data)
        self.root.destroy()


if __name__ == "__main__":
    DreamBoard()
