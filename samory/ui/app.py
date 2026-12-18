"""Centre de contrôle des téléchargements — langage graphique HKA (Tk/ttk, comme les contrôleurs HK : zéro dépendance).
L'interface est un CLIENT de l'API locale ; si aucun service ne tourne, elle héberge le noyau dans le même processus."""
import os, pathlib, queue, subprocess, sys, threading, time, tkinter as tk, webbrowser
from tkinter import filedialog, messagebox, ttk
from .. import __version__, config, i18n, install, paths
from ..i18n import t
from ..service import find_running, run_server
from . import theme as th

NAV = [("dl", "nav_dl"), ("hist", "nav_hist"), ("net", "nav_net"), ("eng", "nav_eng"), ("set", "nav_set"), ("ext", "nav_ext"), ("about", "nav_about")]
FILTERS = {"all": None, "active": ("active", "starting"), "queue": ("queued", "scheduled", "paused"), "done": ("done",), "fail": ("error", "cancelled")}
ST_KEY = {"active": "st_active", "starting": "st_starting", "queued": "st_queued", "scheduled": "st_scheduled", "paused": "st_paused", "done": "st_done", "error": "st_error", "cancelled": "st_cancelled"}


def rrect(c, x1, y1, x2, y2, r, **kw):
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return c.create_polygon(pts, smooth=True, **kw)


class Card(tk.Canvas):
    """Carte HK : surface arrondie, bordure fine. Le contenu est dessiné (valeurs réelles uniquement)."""
    def __init__(self, parent, C, height=96, **kw):
        super().__init__(parent, height=height, bg=C["bg"], highlightthickness=0, **kw)
        self.C = C; self.items = []
        self.bind("<Configure>", lambda e: self.redraw())
        self.content = lambda c, w, h: None

    def redraw(self):
        self.delete("all"); w, h = self.winfo_width(), self.winfo_height()
        if w < 20: return
        rrect(self, 1, 1, w - 1, h - 1, th.RADIUS, fill=self.C["surface"], outline=self.C["line"])
        self.content(self, w, h)


class App(tk.Tk):
    def __init__(self, client=None, embedded=None):
        super().__init__()
        self.cfg = config.load(); i18n.set_lang(self.cfg["language"])
        self.client, self.embedded = client, embedded
        self.C = th.palette(self.cfg["theme"]); self.FONT = th.font_family(self); self.MONO = th.mono_family(self)
        self.state_data = None; self.view = "dl"; self.filter = "all"; self.rows = {}; self.q = queue.Queue(); self.err = ""
        self.title("Samory"); self.geometry("1100x760"); self.minsize(820, 560)
        self._icon()
        self.protocol("WM_DELETE_WINDOW", self._close)
        self._build()
        self.bind("<Control-v>", lambda e: None)
        threading.Thread(target=self._poll, daemon=True).start()
        self.after(250, self._pump)

    # ── infrastructure ──────────────────────────────────────────────────
    def _icon(self):
        base = [paths.app_dir() / "assets", paths.app_dir(), pathlib.Path(getattr(sys, "_MEIPASS", "")) , pathlib.Path(__file__).resolve().parent.parent.parent / "assets"]
        try:
            for d in base:
                if sys.platform == "win32" and (d / "samory.ico").exists(): self.iconbitmap(str(d / "samory.ico")); break
            for d in base:
                if (d / "icon128.png").exists(): self._ico = tk.PhotoImage(file=str(d / "icon128.png")); self.iconphoto(True, self._ico); break
        except Exception:
            pass

    def _poll(self):
        while True:
            try: self.q.put(("state", self.client.state()))
            except Exception as e: self.q.put(("err", str(e)))
            time.sleep(1.0)

    def _pump(self):
        try:
            while True:
                k, v = self.q.get_nowait()
                if k == "state": self.state_data = v; self.err = ""; self._refresh()
                else: self.err = v; self._status(v, bad=True)
        except queue.Empty:
            pass
        self.after(400, self._pump)

    def _call(self, path, body=None, method="POST"):
        try:
            return self.client.post(path, body) if method == "POST" else self.client.get(path)
        except Exception as e:
            self._status(str(e), bad=True); return None

    def _status(self, text, bad=False):
        if hasattr(self, "status"): self.status.config(text=text, fg=self.C["bad"] if bad else self.C["muted"])

    def _auto_theme(self):
        if self.cfg["theme"] == "auto" and th.palette("auto") != self.C: self.C = th.palette("auto"); self._build()
        self.after(30000, self._auto_theme)

    # ── structure ───────────────────────────────────────────────────────
    def _btn(self, parent, text, cmd, primary=False, padx=12, **kw):
        C = self.C
        bg, fg = (C["accent"], C["accent_ink"]) if primary else (C["surface"], C["ink"])
        b = tk.Button(parent, text=text, command=cmd, bg=bg, fg=fg, activebackground=C["hover"] if not primary else C["accent"], activeforeground=fg, relief="flat", bd=0,
                      font=(self.FONT, 10, "bold" if primary else "normal"), padx=padx, pady=5, cursor="hand2", highlightthickness=1, highlightbackground=C["line2"] if not primary else C["accent"],
                      highlightcolor=C["accent"], takefocus=1, **kw)
        if not primary:
            b.bind("<Enter>", lambda e: b.config(bg=C["hover"])); b.bind("<Leave>", lambda e: b.config(bg=C["surface"]))
        return b

    def _build(self):
        for w in self.winfo_children(): w.destroy()
        C = self.C; self.rows = {}; self.configure(bg=C["bg"])
        st = ttk.Style(self); st.theme_use("clam")
        st.configure("TCombobox", fieldbackground=C["sunken"], background=C["sunken"], foreground=C["ink"], arrowcolor=C["ink2"], bordercolor=C["line2"], lightcolor=C["sunken"], darkcolor=C["sunken"], selectbackground=C["sunken"], selectforeground=C["ink"])
        st.map("TCombobox", fieldbackground=[("readonly", C["sunken"])], foreground=[("readonly", C["ink"])])
        self.option_add("*TCombobox*Listbox.background", C["surface"]); self.option_add("*TCombobox*Listbox.foreground", C["ink"])
        hdr = tk.Frame(self, bg=C["bg"]); hdr.pack(fill="x", padx=20, pady=(14, 8))
        tk.Label(hdr, text="HK.", bg=C["bg"], fg=C["ink"], font=(self.FONT, 24, "bold")).pack(side="left")
        tk.Label(hdr, text=f"{t('app')}  /  {t('sub')}", bg=C["bg"], fg=C["muted"], font=(self.FONT, 12)).pack(side="left", padx=14, pady=(8, 0))
        self.chip = tk.Label(hdr, text=t("local"), bg=C["sunken"], fg=C["ink2"], font=(self.MONO, 9, "bold"), padx=10, pady=4); self.chip.pack(side="right")
        body = tk.Frame(self, bg=C["bg"]); body.pack(fill="both", expand=True, padx=(20, 20), pady=(0, 6))
        rail = tk.Frame(body, bg=C["side"], width=188); rail.pack(side="left", fill="y"); rail.pack_propagate(False)
        self.navb = {}
        for i, (k, lab) in enumerate(NAV):
            b = tk.Button(rail, text=f"{i + 1:02d}   {t(lab)}", anchor="w", relief="flat", bd=0, padx=16, pady=11, cursor="hand2", font=(self.FONT, 10),
                          command=lambda k=k: self.show(k), takefocus=1, highlightthickness=0)
            b.pack(fill="x", padx=6, pady=(8 if i == 0 else 1, 1)); self.navb[k] = b
        self.main = tk.Frame(body, bg=C["bg"]); self.main.pack(side="left", fill="both", expand=True, padx=(16, 0))
        self.status = tk.Label(self, text="", bg=C["bg"], fg=C["muted"], anchor="w", font=(self.FONT, 9)); self.status.pack(fill="x", padx=22, pady=(0, 8))
        if not self.cfg.get("first_run_done") and not getattr(self, "_fr", False):
            self._fr = True; self.view = "ext"
        self.show(self.view)
        if not hasattr(self, "_t"): self._t = self.after(30000, self._auto_theme)

    def show(self, v):
        self.view = v; C = self.C
        for k, b in self.navb.items():
            on = k == v; b.config(bg=C["side2"] if on else C["side"], fg=C["side_ink"] if on else C["side_muted"], activebackground=C["side2"], activeforeground=C["side_ink"],
                                  font=(self.FONT, 10, "bold" if on else "normal"))
        for w in self.main.winfo_children(): w.destroy()
        self.rows = {}
        getattr(self, "_v_" + v)()
        self._refresh()

    def _title(self, text, sub=""):
        f = tk.Frame(self.main, bg=self.C["bg"]); f.pack(fill="x", pady=(2, 10))
        tk.Label(f, text=text, bg=self.C["bg"], fg=self.C["ink"], font=(self.FONT, 17, "bold")).pack(side="left")
        if sub: tk.Label(f, text=sub, bg=self.C["bg"], fg=self.C["muted"], font=(self.FONT, 10)).pack(side="left", padx=12, pady=(5, 0))
        return f

    def _card_frame(self, parent, **pack):
        C = self.C
        f = tk.Frame(parent, bg=C["surface"], highlightthickness=1, highlightbackground=C["line"], highlightcolor=C["line"]); f.pack(**pack)
        return f

    # ── vue Téléchargements ─────────────────────────────────────────────
    def _v_dl(self):
        C = self.C; m = self.main
        self._title(t("nav_dl"))
        grid = tk.Frame(m, bg=C["bg"]); grid.pack(fill="x")
        self.cards = []
        for i in range(4):
            grid.columnconfigure(i, weight=1, uniform="m")
            c = Card(grid, C, height=92); c.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 6, 0 if i == 3 else 6)); self.cards.append(c)
        self.chart = Card(m, C, height=112); self.chart.pack(fill="x", pady=(12, 0))
        self.chart.content = self._draw_chart
        add = tk.Frame(m, bg=C["bg"]); add.pack(fill="x", pady=(12, 6))
        self.url_var = tk.StringVar()
        e = tk.Entry(add, textvariable=self.url_var, bg=C["surface"], fg=C["ink"], insertbackground=C["ink"], relief="flat", font=(self.FONT, 11), highlightthickness=1,
                     highlightbackground=C["line2"], highlightcolor=C["accent"]); e.pack(side="left", fill="x", expand=True, ipady=7)
        e.bind("<Return>", lambda ev: self._add()); self.url_entry = e
        self.mode_var = tk.StringVar(value="auto")
        modes = [("auto", t("mode_auto")), ("audio", t("mode_audio")), ("video", t("mode_video")), ("playlist_audio", t("mode_pl_a")), ("playlist_video", t("mode_pl_v"))]
        self._modes = dict(modes)
        cb = ttk.Combobox(add, state="readonly", values=[v for _, v in modes], width=14, font=(self.FONT, 10)); cb.set(modes[0][1]); cb.pack(side="left", padx=8, ipady=3); self.mode_cb = cb
        self._btn(add, t("add"), self._add, primary=True).pack(side="left")
        tb = tk.Frame(m, bg=C["bg"]); tb.pack(fill="x", pady=(2, 6))
        self._btn(tb, t("clear"), lambda: (self._call("/api/clear_finished"), None), padx=8).pack(side="right")
        self.qbtn = self._btn(tb, t("pause_q"), self._toggle_queue, padx=8); self.qbtn.pack(side="right", padx=6)
        self.fbtn = {}
        for k in FILTERS:
            b = tk.Button(tb, text=t("f_" + k), relief="flat", bd=0, highlightthickness=0, padx=8, pady=4, cursor="hand2", font=(self.FONT, 9), command=lambda k=k: self._set_filter(k)); b.pack(side="left", padx=(0, 3)); self.fbtn[k] = b
        wrap = tk.Frame(m, bg=C["bg"]); wrap.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(wrap, bg=C["bg"], highlightthickness=0)
        sb = ttk.Scrollbar(wrap, orient="vertical", command=self.canvas.yview)
        self.list = tk.Frame(self.canvas, bg=C["bg"]); self.win = self.canvas.create_window((0, 0), window=self.list, anchor="nw")
        self.list.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self.win, width=e.width))
        self.canvas.configure(yscrollcommand=sb.set); self.canvas.pack(side="left", fill="both", expand=True); sb.pack(side="right", fill="y")
        self.canvas.bind_all("<MouseWheel>", lambda e: self.canvas.yview_scroll(-1 * (e.delta // 120 or (1 if e.delta > 0 else -1)), "units"))
        self.empty = tk.Label(self.list, text=t("empty"), bg=C["bg"], fg=C["muted"], font=(self.FONT, 11)); self.empty.pack(pady=40)
        self._set_filter(self.filter, build=False)

    def _set_filter(self, k, build=True):
        self.filter = k; C = self.C
        for kk, b in self.fbtn.items():
            on = kk == k; b.config(bg=C["ink"] if on else C["sunken"], fg=C["bg"] if on else C["ink2"], activebackground=C["ink"] if on else C["hover"])
        if build: self._refresh()

    def _add(self):
        url = self.url_var.get().strip()
        if not url: return
        rev = {v: k for k, v in self._modes.items()}
        r = self._call("/api/add", {"url": url, "mode": rev.get(self.mode_cb.get(), "auto")})
        if r is None: return
        if r.get("duplicate"): self._status(f"{t('dup')}{r.get('title') or r.get('url') or url} ({r['duplicate']})")
        else: self._status(f"{r.get('engine', '')} — {r.get('reason', '')}")
        self.url_var.set("")

    def _toggle_queue(self):
        s = self.state_data or {}; new = not s.get("queue_paused")
        if self._call("/api/queue/pause", {"paused": new}) is not None: s["queue_paused"] = new; self.qbtn.config(text=t("resume_q") if new else t("pause_q"))

    def _draw_chart(self, c, w, h):
        C = self.C; s = (self.state_data or {}).get("series") or []
        c.create_text(16, 16, anchor="w", text=t("m_speed").upper(), fill=C["muted"], font=(self.FONT, 8, "bold"))
        top = max(max(s) if s else 0, 1)
        c.create_text(w - 16, 16, anchor="e", text=th.human(top) + "/s", fill=C["muted"], font=(self.MONO, 8))
        x0, x1, y0, y1 = 16, w - 16, 28, h - 14
        c.create_line(x0, y1, x1, y1, fill=C["line"])
        if len(s) > 1:
            pts = [(x0 + (x1 - x0) * i / max(1, len(s) - 1), y1 - (y1 - y0) * v / top) for i, v in enumerate(s)]
            c.create_polygon([(x0, y1)] + pts + [(x1, y1)], fill=C["sunken"], outline="")
            c.create_line([p for pt in pts for p in pt], fill=C["chart"], width=2, smooth=False)
        else:
            c.create_text(w / 2, (y0 + y1) / 2, text="—", fill=C["faint"], font=(self.FONT, 11))

    def _metric(self, card, label, big, small, bar=None):
        C = self.C
        def draw(c, w, h):
            c.create_text(16, 18, anchor="w", text=label.upper(), fill=C["muted"], font=(self.FONT, 8, "bold"))
            c.create_text(16, 46, anchor="w", text=big, fill=C["ink"], font=(self.FONT, 20 if w >= 175 else 15, "bold"))
            c.create_text(16, 72, anchor="w", text=small, fill=C["muted"], font=(self.FONT, 9 if w >= 175 else 8), width=w - 24)
            if bar is not None:
                c.create_rectangle(16, h - 12, w - 16, h - 9, fill=C["sunken"], outline="")
                c.create_rectangle(16, h - 12, 16 + (w - 32) * min(1, bar), h - 9, fill=C["bad"] if bar >= 1 else C["accent"], outline="")
        card.content = draw; card.redraw()

    def _refresh(self):
        s = self.state_data
        if not s: return
        C = self.C; eng = s["engines"]
        ver = eng['aria2']['version'] or ('—' if not eng['aria2']['available'] else 'OK')
        full = f"{t('local')}  •  aria2 {ver}  •  yt-dlp {'OK' if eng['ytdlp']['available'] else '—'}  •  ffmpeg {'OK' if s['ffmpeg'] else '—'}"
        short = f"aria2 {ver}  •  yt-dlp {'OK' if eng['ytdlp']['available'] else '—'}  •  ffmpeg {'OK' if s['ffmpeg'] else '—'}"
        self.chip.config(text=full if self.winfo_width() >= 1000 else short,
                         fg=C["ok"] if eng["aria2"]["available"] else C["bad"], bg=C["ok_soft"] if eng["aria2"]["available"] else C["bad_soft"])
        getattr(self, "_r_" + self.view, lambda s: None)(s)

    def _r_dl(self, s):
        jobs = s["jobs"]; cn = s["counts"]; cap = s["caps"]
        done_b = sum(j["done"] or 0 for j in jobs if j["status"] in ("active", "starting", "paused"))
        left = sum(j["remaining"] or 0 for j in jobs if j["status"] in ("active", "starting", "queued", "paused"))
        self._metric(self.cards[0], t("m_speed"), th.human(s["speed"]) + "/s", f"{t('m_avg')} {th.human(s['avg_speed'])}/s")
        self._metric(self.cards[1], t("m_queue"), f"{cn['active']} / {cn['queued'] + cn['paused']}", f"{t('f_done')} {cn['done']}  ·  {t('f_fail')} {cn['failed']}")
        self._metric(self.cards[2], t("m_vol"), th.human(done_b), f"{t('m_left')} {th.human(left) if left else '—'}")
        dc = cap["daily_cap"]
        self._metric(self.cards[3], t("m_day"), th.human(cap["today"]), f"{t('m_month')} {th.human(cap['month'])}" + (f" · {t('cap')} {th.human(dc)}" if dc else ""), bar=(cap["today"] / dc) if dc else None)
        self.chart.redraw()
        self.qbtn.config(text=t("resume_q") if s["queue_paused"] else t("pause_q"))
        sel = FILTERS[self.filter]; shown = [j for j in jobs if sel is None or j["status"] in sel]
        ids = {j["id"] for j in shown}
        for jid in list(self.rows):
            if jid not in ids: self.rows.pop(jid).destroy()
        for j in shown:
            r = self.rows.get(j["id"])
            if not r: r = self.rows[j["id"]] = JobRow(self.list, self, j["id"])
            r.update(j)
        for i, j in enumerate(shown): self.rows[j["id"]].pack_configure(before=None) if False else None
        if shown: self.empty.pack_forget()
        elif not self.empty.winfo_ismapped(): self.empty.pack(pady=40)
        order = [self.rows[j["id"]] for j in shown]
        for r in order: r.pack_forget()
        for r in order: r.pack(fill="x", pady=(0, 6))

    # ── Historique ──────────────────────────────────────────────────────
    def _v_hist(self):
        C = self.C; f = self._title(t("hist")); self._btn(f, t("hist_clear"), self._hist_clear).pack(side="right")
        cols = ("title", "engine", "size", "time")
        self.tree = ttk.Treeview(self.main, columns=cols, show="headings", selectmode="browse")
        st = ttk.Style(self); st.theme_use("clam")
        st.configure("Treeview", background=C["surface"], fieldbackground=C["surface"], foreground=C["ink"], rowheight=30, borderwidth=0, font=(self.FONT, 10))
        st.configure("Treeview.Heading", background=C["sunken"], foreground=C["muted"], font=(self.FONT, 9, "bold"), relief="flat", borderwidth=0)
        st.map("Treeview", background=[("selected", C["select"])], foreground=[("selected", C["ink"])])
        for c, w, lab in (("title", 520, t("hist")), ("engine", 90, t("engine")), ("size", 100, t("m_vol")), ("time", 140, "")):
            self.tree.heading(c, text=lab); self.tree.column(c, width=w, anchor="w" if c == "title" else "e")
        self.tree.pack(fill="both", expand=True)
        bar = tk.Frame(self.main, bg=C["bg"]); bar.pack(fill="x", pady=8)
        self._btn(bar, t("open"), lambda: self._hist_do("open")).pack(side="left"); self._btn(bar, t("folder"), lambda: self._hist_do("folder")).pack(side="left", padx=6)
        self._btn(bar, t("redo"), lambda: self._hist_do("redo")).pack(side="left")
        self.tree.bind("<Double-1>", lambda e: self._hist_do("open"))
        self._load_hist()

    def _load_hist(self):
        self.hist = (self._call("/api/history", method="GET") or {}).get("history", [])
        self.tree.delete(*self.tree.get_children())
        for i, h in enumerate(self.hist): self.tree.insert("", "end", iid=str(i), values=(h.get("title") or h.get("url"), h.get("engine", ""), th.human(h.get("size")), h.get("time", "")))
        if not self.hist: self.tree.insert("", "end", values=(t("hist_empty"), "", "", ""))

    def _hist_do(self, a):
        sel = self.tree.selection()
        if not sel or not self.hist: return
        h = self.hist[int(sel[0])]
        if a == "redo": self._call("/api/add", {"url": h["url"], "mode": h.get("mode", "auto"), "force": True}); self.show("dl"); return
        p = h.get("path") or ""
        if a == "open" and os.path.exists(p): _open(p)
        if a == "folder" and os.path.exists(p): _open(os.path.dirname(p))

    def _hist_clear(self):
        if messagebox.askyesno(t("confirm"), t("confirm_clr")): self._call("/api/clear_history"); self._load_hist()

    # ── Réseau ──────────────────────────────────────────────────────────
    def _v_net(self):
        C = self.C; self._title(t("nav_net"), t("net_title")); self.cfg = config.load() if not self.client else self._call("/api/config", method="GET") or self.cfg
        self.hours = Card(self.main, C, height=150); self.hours.pack(fill="x"); self.hours.content = self._draw_hours
        g = self._card_frame(self.main, fill="x", pady=(12, 0)); g.config(padx=16, pady=12)
        self.gov_lbl = tk.Label(g, text="", bg=C["surface"], fg=C["ink"], font=(self.FONT, 10), justify="left", anchor="w"); self.gov_lbl.pack(fill="x")
        f = self._card_frame(self.main, fill="x", pady=(12, 0)); f.config(padx=16, pady=12)
        self.net_vars = {}
        def row(label, key, kind="entry", values=None, w=12):
            r = tk.Frame(f, bg=C["surface"]); r.pack(fill="x", pady=3); tk.Label(r, text=label, bg=C["surface"], fg=C["ink2"], font=(self.FONT, 10), width=44, anchor="w").pack(side="left")
            v = tk.StringVar(value=str(self.cfg.get(key, ""))) if kind != "check" else tk.BooleanVar(value=bool(self.cfg.get(key)))
            if kind == "entry": tk.Entry(r, textvariable=v, width=w, relief="flat", bg=C["sunken"], fg=C["ink"], insertbackground=C["ink"], highlightthickness=1, highlightbackground=C["line2"], highlightcolor=C["accent"]).pack(side="left", ipady=3)
            elif kind == "combo": ttk.Combobox(r, textvariable=v, values=values, state="readonly", width=w).pack(side="left")
            else: tk.Checkbutton(r, variable=v, bg=C["surface"], activebackground=C["surface"], selectcolor=C["surface"], fg=C["ink"]).pack(side="left")
            self.net_vars[key] = v
        row(t("net_profile"), "network_profile", "combo", list(self.cfg["profiles"]))
        row(t("net_limit"), "speed_limit_kbps"); row(t("net_eco"), "economy_mode", "check")
        row(t("net_daily") + " — " + t("net_caps"), "daily_cap_mb"); row(t("net_monthly"), "monthly_cap_mb")
        row(t("net_proxy"), "proxy", w=34)
        self._btn(f, t("save"), self._save_net, primary=True).pack(anchor="e", pady=(8, 0))

    def _draw_hours(self, c, w, h):
        C = self.C; hs = (self.state_data or {}).get("hours24") or [0] * 24
        c.create_text(16, 16, anchor="w", text=t("net_24h").upper(), fill=C["muted"], font=(self.FONT, 8, "bold"))
        top = max(max(hs), 1); x0, x1, y0, y1 = 16, w - 16, 32, h - 20; bw = (x1 - x0) / 24
        for i, v in enumerate(hs):
            hh = (y1 - y0) * v / top
            c.create_rectangle(x0 + i * bw + 2, y1 - max(hh, 1), x0 + (i + 1) * bw - 2, y1, fill=C["accent"] if v else C["sunken"], outline="")
        c.create_text(x1, 16, anchor="e", text=th.human(top), fill=C["muted"], font=(self.MONO, 8))
        c.create_text(x0, h - 8, anchor="w", text="−24h", fill=C["faint"], font=(self.MONO, 8)); c.create_text(x1, h - 8, anchor="e", text="0", fill=C["faint"], font=(self.MONO, 8))

    def _r_net(self, s):
        self.hours.redraw(); g = s["governor"]
        if not g.get("available"): txt = f"{t('gov_title')}\n{t('gov_off')}" + (f"  [{g.get('reason')}]" if g.get("reason") not in (None, "not_installed") else "")
        else: txt = f"{t('gov_title')} — {t('gov_stale') if g.get('stale') else t('gov_on')}\n{t('gov_profile')}: {g.get('profile') or th.human(None)}   {t('gov_mode')}: {g.get('mode')}   " + (f"{t('m_day')}: {th.human((g.get('today') or {}).get('total'))}" if g.get("today") else "")
        self.gov_lbl.config(text=txt)

    def _save_net(self):
        v = self.net_vars; body = {}
        for k, var in v.items():
            x = var.get()
            body[k] = x if k in ("network_profile", "proxy") else bool(x) if k == "economy_mode" else max(0, int(float(x or 0)))
        self._call("/api/config", body); self._status(t("saved"))

    # ── Moteurs ─────────────────────────────────────────────────────────
    def _v_eng(self):
        C = self.C; self._title(t("nav_eng"), t("eng_title")); self.eng_box = self._card_frame(self.main, fill="x"); self.eng_box.config(padx=16, pady=12)
        self.eng_lbl = tk.Label(self.eng_box, text="", bg=C["surface"], fg=C["ink"], font=(self.MONO, 10), justify="left", anchor="w"); self.eng_lbl.pack(fill="x")
        if sys.platform == "win32": self._btn(self.eng_box, t("eng_install"), self._install_aria2).pack(anchor="w", pady=(10, 0))

    def _r_eng(self, s):
        e = s["engines"]; ok = lambda b: t("eng_ok") if b else t("eng_ko")
        lines = [f"aria2     {ok(e['aria2']['available'])}  {e['aria2']['version']}   (HTTP/S · FTP · SFTP · BitTorrent · magnet · Metalink)",
                 f"yt-dlp    {ok(e['ytdlp']['available'])}   (HLS · DASH · plateformes média)", f"ffmpeg    {ok(s['ffmpeg'])}   (assemblage / conversion)", "",
                 t("eng_adapters") + " : " + ", ".join(s["adapters"]), t("eng_plugins") + " : " + (", ".join(s["plugins"]) or "—"), "", f"HOME : {paths.home()}"]
        self.eng_lbl.config(text="\n".join(lines))

    def _install_aria2(self):
        def run():
            try: p = install.fetch_aria2(); self.after(0, lambda: self._status(f"aria2 : {p} — redémarrez Samory"))
            except Exception as ex: self.after(0, lambda: self._status(str(ex), bad=True))
        threading.Thread(target=run, daemon=True).start(); self._status("…")

    # ── Réglages ────────────────────────────────────────────────────────
    def _v_set(self):
        C = self.C; self._title(t("nav_set")); cfg = self._call("/api/config", method="GET") or self.cfg
        f = self._card_frame(self.main, fill="x"); f.config(padx=16, pady=12); self.sv = {}
        def row(label, key, kind="entry", values=None, w=10):
            r = tk.Frame(f, bg=C["surface"]); r.pack(fill="x", pady=4); tk.Label(r, text=label, bg=C["surface"], fg=C["ink2"], font=(self.FONT, 10), width=42, anchor="w").pack(side="left")
            v = tk.BooleanVar(value=bool(cfg.get(key))) if kind == "check" else tk.StringVar(value=str(cfg.get(key, "")))
            if kind == "entry": tk.Entry(r, textvariable=v, width=w, relief="flat", bg=C["sunken"], fg=C["ink"], insertbackground=C["ink"], highlightthickness=1, highlightbackground=C["line2"], highlightcolor=C["accent"]).pack(side="left", ipady=3)
            elif kind == "combo": ttk.Combobox(r, textvariable=v, values=values, state="readonly", width=w).pack(side="left")
            else: tk.Checkbutton(r, variable=v, bg=C["surface"], activebackground=C["surface"], selectcolor=C["surface"]).pack(side="left")
            self.sv[key] = v
            return r
        self.lang_names = {v: k for k, v in i18n.NAMES.items()}; self.theme_names = {t("th_auto"): "auto", t("th_light"): "light", t("th_dark"): "dark"}
        row(t("set_lang"), "language", "combo", list(i18n.NAMES.values())); self.sv["language"].set(i18n.NAMES.get(cfg["language"], "Français"))
        row(t("set_theme"), "theme", "combo", list(self.theme_names)); self.sv["theme"].set({v: k for k, v in self.theme_names.items()}.get(cfg["theme"], t("th_auto")))
        r = row(t("set_dir"), "output_dir", w=44); self._btn(r, t("browse"), lambda: self.sv["output_dir"].set(filedialog.askdirectory() or self.sv["output_dir"].get())).pack(side="left", padx=6)
        row(t("set_max"), "max_concurrent"); row(t("set_conn"), "connections_per_server"); row(t("set_dup"), "skip_duplicates", "check"); row(t("set_chk"), "verify_checksum", "check")
        self._btn(f, t("save"), self._save_set, primary=True).pack(anchor="e", pady=(8, 0))

    def _save_set(self):
        v = self.sv; body = {"language": self.lang_names.get(v["language"].get(), "fr"), "theme": self.theme_names.get(v["theme"].get(), "auto"), "output_dir": v["output_dir"].get(),
                             "max_concurrent": max(1, int(v["max_concurrent"].get() or 1)), "connections_per_server": min(16, max(1, int(v["connections_per_server"].get() or 1))),
                             "skip_duplicates": bool(v["skip_duplicates"].get()), "verify_checksum": bool(v["verify_checksum"].get())}
        if self._call("/api/config", body) is None: return
        i18n.set_lang(body["language"]); self.cfg = config.load(); self.C = th.palette(body["theme"]); self._build(); self._status(t("saved"))

    # ── Extension ───────────────────────────────────────────────────────
    def _ext_dir(self, fam):
        for d in (paths.app_dir() / "extension" / fam, paths.app_dir() / "extension" / "dist" / fam):
            if d.is_dir(): return d
        return None

    def _v_ext(self):
        C = self.C; self._title(t("nav_ext"), t("ext_title")); f = self._card_frame(self.main, fill="x"); f.config(padx=16, pady=14)
        steps = t("ext_steps")
        tk.Label(f, text=steps, bg=C["surface"], fg=C["ink2"], font=(self.FONT, 10), wraplength=700, justify="left", anchor="w").pack(fill="x")
        row = tk.Frame(f, bg=C["surface"]); row.pack(fill="x", pady=(12, 0))
        for name, label in (("chrome", "Chrome"), ("edge", "Edge"), ("brave", "Brave"), ("opera", "Opera"), ("vivaldi", "Vivaldi")):
            exe = install.browser_exe(name)
            b = self._btn(row, label, lambda n=name: self._ext_guide(n)); b.pack(side="left", padx=(0, 6))
            if not exe: b.config(state="disabled")
        b = self._btn(row, "Firefox", lambda: self._ext_guide("firefox")); b.pack(side="left", padx=(0, 6))
        if not install.browser_exe("firefox"): b.config(state="disabled")
        self.ext_msg = tk.Label(f, text="", bg=C["surface"], fg=C["ink2"], font=(self.FONT, 10), anchor="w", justify="left", wraplength=700); self.ext_msg.pack(fill="x", pady=(10, 0))
        tk.Label(f, text=f"{t('ext_host')} : {install.HOST_NAME}  ·  ID : {install.DEV_EXTENSION_ID}", bg=C["surface"], fg=C["muted"], font=(self.MONO, 9), anchor="w").pack(fill="x", pady=(10, 0))
        b = tk.Frame(f, bg=C["surface"]); b.pack(fill="x", pady=(10, 0))
        self._btn(b, t("ext_reg"), self._ext_reg).pack(side="left"); self._btn(b, t("ext_unreg"), self._ext_unreg).pack(side="left", padx=8)
        self._btn(b, t("ext_finish"), self._ext_finish, primary=True).pack(side="right")
        try: install.register()                      # la connexion navigateur ↔ SAMORY est toujours établie ; seule l'activation de l'extension demande un geste humain
        except Exception: pass

    def _ext_guide(self, name):
        fam = "firefox" if name == "firefox" else "chromium"; d = self._ext_dir(fam)
        if not d: self.ext_msg.config(text=t("ext_missing"), fg=self.C["bad"]); return
        self.clipboard_clear(); self.clipboard_append(str(d)); _open(str(d))
        url = "about:debugging#/runtime/this-firefox" if name == "firefox" else ("opera://extensions" if name == "opera" else "chrome://extensions")
        if name == "edge": url = "edge://extensions"
        if name == "brave": url = "brave://extensions"
        if name == "vivaldi": url = "vivaldi://extensions"
        try: subprocess.Popen([install.browser_exe(name), url])
        except Exception as e: self.ext_msg.config(text=str(e), fg=self.C["bad"]); return
        self.ext_msg.config(text=t("ext_do_firefox") if name == "firefox" else t("ext_do"), fg=self.C["ink"])

    def _ext_finish(self):
        self.cfg["first_run_done"] = True; self._call("/api/config", {"first_run_done": True}); self.show("dl")

    def _ext_reg(self):
        try: self.ext_msg.config(text=t("ext_done") + ", ".join(install.register().keys()), fg=self.C["ok"])
        except Exception as e: self.ext_msg.config(text=str(e), fg=self.C["bad"])

    def _ext_unreg(self):
        self.ext_msg.config(text=", ".join(install.unregister()) or "—", fg=self.C["muted"])

    # ── À propos ────────────────────────────────────────────────────────
    def _v_about(self):
        C = self.C; self._title(t("nav_about")); f = self._card_frame(self.main, fill="x"); f.config(padx=20, pady=18)
        tk.Label(f, text="Samory", bg=C["surface"], fg=C["ink"], font=(self.FONT, 22, "bold")).pack(anchor="w")
        tk.Label(f, text=f"{t('about_ver')} {__version__}  ·  {t('about_license')}\n{t('about_desc')}\n\nHermann Kamté — Yaoundé, Cameroun", bg=C["surface"], fg=C["ink2"], font=(self.FONT, 10), justify="left").pack(anchor="w", pady=8)
        self._btn(f, "GitHub", lambda: webbrowser.open("https://github.com/hermannkamte/samory")).pack(anchor="w")

    # ── fermeture ───────────────────────────────────────────────────────
    def _close(self):
        s = self.state_data or {}
        if self.embedded and s.get("counts", {}).get("active") and not messagebox.askokcancel(t("quit_title"), t("quit_msg")): return
        if self.embedded:
            svc, mgr = self.embedded; svc.stop(); mgr.shutdown()
        self.destroy()


class JobRow(tk.Frame):
    def __init__(self, parent, app, jid):
        C = app.C; super().__init__(parent, bg=C["surface"], highlightthickness=1, highlightbackground=C["line"], padx=14, pady=10)
        self.app, self.jid, self.C = app, jid, C
        top = tk.Frame(self, bg=C["surface"]); top.pack(fill="x")
        self.tag = tk.Label(top, bg=C["sunken"], fg=C["ink2"], font=(app.MONO, 8, "bold"), padx=6, pady=1); self.tag.pack(side="left")
        self.title = tk.Label(top, bg=C["surface"], fg=C["ink"], font=(app.FONT, 10, "bold"), anchor="w"); self.title.pack(side="left", padx=10, fill="x", expand=True)
        self.btns = tk.Frame(top, bg=C["surface"]); self.btns.pack(side="right")
        self.bar = tk.Canvas(self, height=5, bg=C["sunken"], highlightthickness=0); self.bar.pack(fill="x", pady=(8, 6))
        self.meta = tk.Label(self, bg=C["surface"], fg=C["muted"], font=(app.FONT, 9), anchor="w", justify="left"); self.meta.pack(fill="x")
        self._sig = None

    def _b(self, text, cmd, tip):
        b = tk.Button(self.btns, text=text, command=cmd, relief="flat", bd=0, bg=self.C["surface"], fg=self.C["ink2"], activebackground=self.C["hover"], padx=7, pady=2,
                      cursor="hand2", font=(self.app.FONT, 10), takefocus=1, highlightthickness=1, highlightbackground=self.C["surface"], highlightcolor=self.C["accent"])
        b.pack(side="left", padx=1); return b

    def update(self, j):
        C, a = self.C, self.app; st = j["status"]
        self.tag.config(text=("ARIA2" if j["engine"] == "aria2" else "YT-DLP") + ("" if j["kind"] in ("http", "media") else " · " + j["kind"].upper()))
        self.title.config(text=(j["title"] or j["url"])[:90])
        p = (j["done"] / j["total"]) if j["total"] else 0
        col = {"done": C["ok"], "error": C["bad"], "paused": C["warn"]}.get(st, C["accent"])
        self.bar.delete("all"); w = max(self.bar.winfo_width(), 10); self.bar.create_rectangle(0, 0, w * min(p, 1), 5, fill=col, outline="")
        stt = t(ST_KEY.get(st, st)); size = f"{th.human(j['done'])} / {th.human(j['total'])}" if j["total"] else th.human(j["done"])
        PH = {"analyse": "Analyse du lien", "connexion": "Connexion", "telechargement": "Téléchargement", "fusion": "Fusion", "conversion": "Conversion", "erreur": "Erreur"}
        ph = PH.get(j.get("phase") or "", "") if st in ("active", "starting") else ""
        parts = [f"{stt}  {p * 100:.0f}%" if j["total"] else stt, size]
        if ph and (ph != "Téléchargement" or not j["total"]): parts.insert(1, ph)
        if st in ("active", "starting") and not j["speed"] and j.get("detail"): parts.append(j["detail"][:90])
        if st in ("active", "starting"): parts += [f"↓ {th.human(j['speed'])}/s", f"{j['conns']} {t('conns')}", f"{t('eta')} {th.dur(j['eta'])}"]
        if j.get("reason") and st in ("queued", "paused", "starting"): parts.append(j["reason"])
        if j.get("error"): parts.append(j["error"])
        self.meta.config(text="   ·   ".join(parts), fg=C["bad"] if st == "error" else C["muted"])
        sig = (st,)
        if sig != self._sig:
            self._sig = sig
            for w_ in self.btns.winfo_children(): w_.destroy()
            call = lambda act, body=None: (a._call(f"/api/job/{self.jid}/{act}", body), None)
            if st in ("active", "starting"): self._b("❚❚", lambda: call("pause"), t("pause"))
            if st in ("paused", "error", "cancelled"): self._b("▶", lambda: call("resume"), t("resume"))
            if st in ("queued", "scheduled", "paused"):
                self._b("▲", lambda: call("priority", {"priority": (j["priority"] or 0) + 1}), t("up")); self._b("▼", lambda: call("priority", {"priority": (j["priority"] or 0) - 1}), t("down"))
            if st == "done" and j.get("path"): self._b("📂", lambda: _open(os.path.dirname(j["path"])), t("folder"))
            if st in ("active", "starting", "queued", "scheduled", "paused"): self._b("✕", lambda: call("cancel"), t("cancel"))
            else: self._b("🗑", lambda: call("remove"), t("remove"))


def _open(p):
    try:
        if sys.platform == "win32": os.startfile(p)
        elif sys.platform == "darwin": subprocess.Popen(["open", p])
        else: subprocess.Popen(["xdg-open", p])
    except Exception:
        pass


def main():
    config.migrate_from_v3()
    c = find_running(); emb = None
    if not c:
        svc, mgr = run_server(block=False); emb = (svc, mgr); c = find_running()
    app = App(c, emb); app.mainloop(); return 0
