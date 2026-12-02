"""
Main overlay UI — Tkinter window that sits alongside TFT.
Replicates the HexPilot-style side panel with AI recommendations,
board strength, comp browser, opponent tracking, and controls.
"""

from __future__ import annotations
import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time

import config
from board import Board
from comps import ChampionDB, CompDB, tier_for_shop, win_probability
from opponent_tracker import OpponentTracker
from screen_reader import ShopReader
from autobuy import AutoBuy


class HexPilotOverlay:
    def __init__(self):
        self.board = Board()
        self.champ_db = ChampionDB.instance()
        self.comp_db = CompDB()
        self.tracker = OpponentTracker()
        self.shop_reader = ShopReader(self.champ_db.all_names())
        self.autobuy = AutoBuy(self.shop_reader)

        self.applied_comp: dict | None = None
        self.bot_active = False
        self.positioning_visible = True

        self._build_ui()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self):
        self.root = tk.Tk()
        self.root.title("HexPilot TFT")
        self.root.geometry("420x900+1480+30")
        self.root.configure(bg=config.BG_DARK)
        self.root.attributes("-topmost", True)
        self.root.resizable(True, True)

        try:
            self.root.attributes("-alpha", 0.92)
        except tk.TclError:
            pass

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Dark.TNotebook", background=config.BG_DARK,
                         borderwidth=0)
        style.configure("Dark.TNotebook.Tab", background=config.BG_PANEL,
                         foreground=config.FG_TEXT, padding=[12, 6],
                         font=("Segoe UI", 9, "bold"))
        style.map("Dark.TNotebook.Tab",
                   background=[("selected", config.BG_CARD)],
                   foreground=[("selected", config.FG_ACCENT)])
        style.configure("Dark.TFrame", background=config.BG_DARK)

        # Header
        hdr = tk.Frame(self.root, bg=config.BG_PANEL, height=48)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Label(hdr, text="HexPilot TFT", font=("Segoe UI", 14, "bold"),
                 fg=config.FG_ACCENT, bg=config.BG_PANEL).pack(side="left", padx=12)
        self.status_label = tk.Label(hdr, text="", font=("Segoe UI", 9),
                                     fg=config.FG_DIM, bg=config.BG_PANEL)
        self.status_label.pack(side="right", padx=12)

        # Hotkey bar
        hk = tk.Frame(self.root, bg=config.BG_DARK, height=28)
        hk.pack(fill="x", pady=(2, 0))
        hk.pack_propagate(False)
        for key, label in [("F1", "AutoBuy"), ("F4", "Comp"), ("F7", "Bot"), ("F8", "Pos")]:
            f = tk.Frame(hk, bg=config.BG_CARD, padx=4, pady=2)
            f.pack(side="left", padx=3, pady=2)
            tk.Label(f, text=key, font=("Consolas", 8, "bold"),
                     fg=config.FG_GOLD, bg=config.BG_CARD).pack(side="left")
            tk.Label(f, text=f" {label}", font=("Segoe UI", 8),
                     fg=config.FG_DIM, bg=config.BG_CARD).pack(side="left")

        # Notebook tabs
        self.notebook = ttk.Notebook(self.root, style="Dark.TNotebook")
        self.notebook.pack(fill="both", expand=True, padx=4, pady=4)

        self._build_bot_tab()
        self._build_comps_tab()
        self._build_meta_tab()
        self._build_opponents_tab()
        self._build_saved_tab()

    # ------------------------------------------------------------------
    # Tab: Bot (AI recommendations)
    # ------------------------------------------------------------------

    def _build_bot_tab(self):
        frame = tk.Frame(self.notebook, bg=config.BG_DARK)
        self.notebook.add(frame, text=" AI Bot ")

        # Strength bar
        sf = tk.Frame(frame, bg=config.BG_DARK)
        sf.pack(fill="x", padx=8, pady=(10, 4))
        tk.Label(sf, text="Board Strength", font=("Segoe UI", 10, "bold"),
                 fg=config.FG_TEXT, bg=config.BG_DARK).pack(anchor="w")

        bar_frame = tk.Frame(sf, bg="#2d333b", height=22)
        bar_frame.pack(fill="x", pady=4)
        bar_frame.pack_propagate(False)
        self.strength_bar = tk.Frame(bar_frame, bg=config.FG_GREEN, width=0)
        self.strength_bar.place(x=0, y=0, relheight=1.0)
        self.strength_label = tk.Label(bar_frame, text="0", font=("Segoe UI", 9, "bold"),
                                       fg="white", bg="#2d333b")
        self.strength_label.place(relx=0.5, rely=0.5, anchor="center")

        self.strength_value = tk.Label(sf, text="Strength: 0",
                                       font=("Segoe UI", 9),
                                       fg=config.FG_DIM, bg=config.BG_DARK)
        self.strength_value.pack(anchor="w")

        # AI recommendation area
        tk.Frame(frame, bg="#2d333b", height=1).pack(fill="x", padx=8, pady=6)
        tk.Label(frame, text="AI Recommendation", font=("Segoe UI", 10, "bold"),
                 fg=config.FG_ACCENT, bg=config.BG_DARK).pack(anchor="w", padx=8)

        self.rec_frame = tk.Frame(frame, bg=config.BG_DARK)
        self.rec_frame.pack(fill="x", padx=8, pady=4)
        self.rec_text = tk.Label(self.rec_frame, text="Press F7 to activate AI Bot",
                                 font=("Segoe UI", 10), fg=config.FG_TEXT,
                                 bg=config.BG_CARD, wraplength=380, justify="left",
                                 padx=10, pady=8)
        self.rec_text.pack(fill="x")

        # Shop tiers
        tk.Frame(frame, bg="#2d333b", height=1).pack(fill="x", padx=8, pady=6)
        tk.Label(frame, text="Shop Card Tiers", font=("Segoe UI", 10, "bold"),
                 fg=config.FG_TEXT, bg=config.BG_DARK).pack(anchor="w", padx=8)

        self.tier_frame = tk.Frame(frame, bg=config.BG_DARK)
        self.tier_frame.pack(fill="x", padx=8, pady=4)
        self.tier_labels: list[tk.Label] = []
        for i in range(5):
            f = tk.Frame(self.tier_frame, bg=config.BG_CARD, padx=6, pady=4)
            f.pack(side="left", padx=3, expand=True, fill="x")
            name_l = tk.Label(f, text=f"Slot {i+1}", font=("Segoe UI", 8),
                              fg=config.FG_DIM, bg=config.BG_CARD)
            name_l.pack()
            tier_l = tk.Label(f, text="-", font=("Segoe UI", 12, "bold"),
                              fg=config.FG_DIM, bg=config.BG_CARD)
            tier_l.pack()
            self.tier_labels.append((name_l, tier_l))

        # Active synergies
        tk.Frame(frame, bg="#2d333b", height=1).pack(fill="x", padx=8, pady=6)
        tk.Label(frame, text="Active Synergies", font=("Segoe UI", 10, "bold"),
                 fg=config.FG_TEXT, bg=config.BG_DARK).pack(anchor="w", padx=8)
        self.synergy_frame = tk.Frame(frame, bg=config.BG_DARK)
        self.synergy_frame.pack(fill="x", padx=8, pady=4)

        # Board units
        tk.Frame(frame, bg="#2d333b", height=1).pack(fill="x", padx=8, pady=6)
        tk.Label(frame, text="Board Units", font=("Segoe UI", 10, "bold"),
                 fg=config.FG_TEXT, bg=config.BG_DARK).pack(anchor="w", padx=8)
        self.board_frame = tk.Frame(frame, bg=config.BG_DARK)
        self.board_frame.pack(fill="x", padx=8, pady=4)

        # Autobuy status
        tk.Frame(frame, bg="#2d333b", height=1).pack(fill="x", padx=8, pady=6)
        self.autobuy_label = tk.Label(frame, text="AutoBuy: OFF",
                                      font=("Segoe UI", 10, "bold"),
                                      fg=config.FG_RED, bg=config.BG_DARK)
        self.autobuy_label.pack(anchor="w", padx=8)
        self.autobuy_log = tk.Label(frame, text="",
                                    font=("Segoe UI", 8),
                                    fg=config.FG_DIM, bg=config.BG_DARK,
                                    wraplength=380, justify="left")
        self.autobuy_log.pack(anchor="w", padx=8, pady=(2, 8))

    # ------------------------------------------------------------------
    # Tab: Comp Recommendations
    # ------------------------------------------------------------------

    def _build_comps_tab(self):
        frame = tk.Frame(self.notebook, bg=config.BG_DARK)
        self.notebook.add(frame, text=" Comps ")

        tk.Label(frame, text="Suggested Comps (based on board)",
                 font=("Segoe UI", 10, "bold"),
                 fg=config.FG_ACCENT, bg=config.BG_DARK).pack(anchor="w", padx=8, pady=(10, 4))

        self.comp_list_frame = tk.Frame(frame, bg=config.BG_DARK)
        self.comp_list_frame.pack(fill="both", expand=True, padx=8, pady=4)

        # Applied comp display
        tk.Frame(frame, bg="#2d333b", height=1).pack(fill="x", padx=8, pady=4)
        self.applied_frame = tk.Frame(frame, bg=config.BG_DARK)
        self.applied_frame.pack(fill="x", padx=8, pady=4)
        self.applied_label = tk.Label(self.applied_frame, text="No comp applied",
                                      font=("Segoe UI", 10), fg=config.FG_DIM,
                                      bg=config.BG_DARK)
        self.applied_label.pack(anchor="w")

    # ------------------------------------------------------------------
    # Tab: Meta Comps
    # ------------------------------------------------------------------

    def _build_meta_tab(self):
        frame = tk.Frame(self.notebook, bg=config.BG_DARK)
        self.notebook.add(frame, text=" Meta ")

        # Search bar
        sf = tk.Frame(frame, bg=config.BG_DARK)
        sf.pack(fill="x", padx=8, pady=(10, 4))
        tk.Label(sf, text="Search:", font=("Segoe UI", 9),
                 fg=config.FG_DIM, bg=config.BG_DARK).pack(side="left")
        self.meta_search_var = tk.StringVar()
        self.meta_search_var.trace_add("write", lambda *a: self._refresh_meta())
        entry = tk.Entry(sf, textvariable=self.meta_search_var,
                         bg=config.BG_CARD, fg=config.FG_TEXT,
                         insertbackground=config.FG_TEXT,
                         font=("Segoe UI", 10), relief="flat", bd=0)
        entry.pack(side="left", fill="x", expand=True, padx=(6, 0), ipady=4)

        tk.Label(frame, text=f"{len(self.comp_db.all_comps())} comps",
                 font=("Segoe UI", 9), fg=config.FG_DIM,
                 bg=config.BG_DARK).pack(anchor="w", padx=8)

        # Scrollable comp list
        canvas = tk.Canvas(frame, bg=config.BG_DARK, highlightthickness=0)
        scrollbar = tk.Scrollbar(frame, orient="vertical", command=canvas.yview)
        self.meta_inner = tk.Frame(canvas, bg=config.BG_DARK)
        self.meta_inner.bind("<Configure>",
                             lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self.meta_inner, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=4)
        scrollbar.pack(side="right", fill="y", pady=4)

        self._refresh_meta()

    # ------------------------------------------------------------------
    # Tab: Opponents
    # ------------------------------------------------------------------

    def _build_opponents_tab(self):
        frame = tk.Frame(self.notebook, bg=config.BG_DARK)
        self.notebook.add(frame, text=" Opponents ")

        tk.Label(frame, text="Opponent Tracker",
                 font=("Segoe UI", 10, "bold"),
                 fg=config.FG_ACCENT, bg=config.BG_DARK).pack(anchor="w", padx=8, pady=(10, 4))

        # Add opponent manually
        af = tk.Frame(frame, bg=config.BG_DARK)
        af.pack(fill="x", padx=8, pady=4)
        self.opp_name_var = tk.StringVar()
        tk.Entry(af, textvariable=self.opp_name_var, bg=config.BG_CARD,
                 fg=config.FG_TEXT, insertbackground=config.FG_TEXT,
                 font=("Segoe UI", 10), relief="flat", width=18).pack(side="left", ipady=3)
        tk.Button(af, text="Add", command=self._add_opponent,
                  bg=config.BG_CARD, fg=config.FG_ACCENT,
                  font=("Segoe UI", 9, "bold"), relief="flat",
                  activebackground=config.BG_PANEL).pack(side="left", padx=6)
        tk.Button(af, text="Next Round", command=self._next_round,
                  bg=config.BG_CARD, fg=config.FG_GOLD,
                  font=("Segoe UI", 9, "bold"), relief="flat",
                  activebackground=config.BG_PANEL).pack(side="left", padx=4)

        self.opp_list_frame = tk.Frame(frame, bg=config.BG_DARK)
        self.opp_list_frame.pack(fill="both", expand=True, padx=8, pady=4)

        # Win rate display
        tk.Frame(frame, bg="#2d333b", height=1).pack(fill="x", padx=8, pady=4)
        self.winrate_label = tk.Label(frame, text="",
                                      font=("Segoe UI", 10), fg=config.FG_TEXT,
                                      bg=config.BG_DARK, wraplength=380, justify="left")
        self.winrate_label.pack(anchor="w", padx=8, pady=(0, 8))

    # ------------------------------------------------------------------
    # Tab: Saved Boards
    # ------------------------------------------------------------------

    def _build_saved_tab(self):
        frame = tk.Frame(self.notebook, bg=config.BG_DARK)
        self.notebook.add(frame, text=" Saved ")

        tk.Label(frame, text="Saved Boards",
                 font=("Segoe UI", 10, "bold"),
                 fg=config.FG_ACCENT, bg=config.BG_DARK).pack(anchor="w", padx=8, pady=(10, 4))

        bf = tk.Frame(frame, bg=config.BG_DARK)
        bf.pack(fill="x", padx=8, pady=4)
        self.save_name_var = tk.StringVar()
        tk.Entry(bf, textvariable=self.save_name_var, bg=config.BG_CARD,
                 fg=config.FG_TEXT, insertbackground=config.FG_TEXT,
                 font=("Segoe UI", 10), relief="flat", width=20).pack(side="left", ipady=3)
        tk.Button(bf, text="Save Board", command=self._save_board,
                  bg=config.BG_CARD, fg=config.FG_GREEN,
                  font=("Segoe UI", 9, "bold"), relief="flat",
                  activebackground=config.BG_PANEL).pack(side="left", padx=6)

        self.saved_list_frame = tk.Frame(frame, bg=config.BG_DARK)
        self.saved_list_frame.pack(fill="both", expand=True, padx=8, pady=4)

    # ------------------------------------------------------------------
    # Refresh / update methods
    # ------------------------------------------------------------------

    def refresh_all(self):
        self._refresh_strength()
        self._refresh_synergies()
        self._refresh_board_units()
        self._refresh_recommendations()
        self._refresh_shop_tiers()
        self._refresh_suggested_comps()
        self._refresh_opponents()
        self._refresh_autobuy_status()
        self._refresh_saved()
        self._refresh_applied()

    def _refresh_strength(self):
        pct = self.board.strength_percent()
        raw = self.board.strength()
        bar_w = int(380 * pct / 100)
        colour = config.FG_GREEN if pct > 60 else config.FG_GOLD if pct > 35 else config.FG_RED
        self.strength_bar.configure(bg=colour, width=max(1, bar_w))
        self.strength_label.configure(text=f"{pct:.0f}%", bg=colour if bar_w > 40 else "#2d333b")
        self.strength_value.configure(text=f"Strength: {raw:.0f}")

    def _refresh_synergies(self):
        for w in self.synergy_frame.winfo_children():
            w.destroy()
        synergies = self.board.active_synergies()
        if not synergies:
            tk.Label(self.synergy_frame, text="No active synergies",
                     font=("Segoe UI", 9), fg=config.FG_DIM,
                     bg=config.BG_DARK).pack(anchor="w")
            return
        for trait, (count, bp) in sorted(synergies.items()):
            f = tk.Frame(self.synergy_frame, bg=config.BG_CARD, padx=6, pady=2)
            f.pack(fill="x", pady=1)
            tk.Label(f, text=f"{trait}", font=("Segoe UI", 9, "bold"),
                     fg=config.FG_ACCENT, bg=config.BG_CARD).pack(side="left")
            tk.Label(f, text=f"  {count}/{bp}", font=("Segoe UI", 9),
                     fg=config.FG_GREEN, bg=config.BG_CARD).pack(side="left")

    def _refresh_board_units(self):
        for w in self.board_frame.winfo_children():
            w.destroy()
        if not self.board.units:
            tk.Label(self.board_frame, text="No units on board — add units manually or use AI Bot",
                     font=("Segoe UI", 9), fg=config.FG_DIM,
                     bg=config.BG_DARK, wraplength=360).pack(anchor="w")
            return
        row_f = None
        for i, u in enumerate(self.board.units):
            if i % 4 == 0:
                row_f = tk.Frame(self.board_frame, bg=config.BG_DARK)
                row_f.pack(fill="x", pady=1)
            cost_colours = {1: "#6e7681", 2: config.FG_GREEN, 3: config.FG_ACCENT,
                            4: config.FG_PURPLE, 5: config.FG_GOLD}
            colour = cost_colours.get(u.cost, config.FG_TEXT)
            f = tk.Frame(row_f, bg=config.BG_CARD, padx=4, pady=2)
            f.pack(side="left", padx=2, expand=True, fill="x")
            star_txt = "★" * u.star
            tk.Label(f, text=f"{u.name}", font=("Segoe UI", 8, "bold"),
                     fg=colour, bg=config.BG_CARD).pack(anchor="w")
            tk.Label(f, text=star_txt, font=("Segoe UI", 7),
                     fg=config.FG_GOLD, bg=config.BG_CARD).pack(anchor="w")

    def _refresh_recommendations(self):
        if not self.bot_active:
            self.rec_text.configure(text="Press F7 to activate AI Bot")
            return

        lines: list[str] = []

        econ = self._econ_advice()
        if econ:
            lines.append(econ)

        swap = self.board.best_swap_suggestion()
        if swap:
            old, new, delta = swap
            lines.append(f"Swap {old} → {new}  (+{delta:.0f} strength)")

        add = self.board.best_add_suggestion()
        if add:
            name, delta = add
            lines.append(f"Add {name}  (+{delta:.0f} strength)")

        if self.applied_comp:
            bought = self.autobuy.total_bought()
            comp_units = self.applied_comp["units"]
            missing = [u for u in comp_units if bought.get(u, 0) == 0]
            if missing:
                lines.append(f"Still need: {', '.join(missing[:5])}")

        if not lines:
            lines.append("Board is optimised — no improvements found.")

        self.rec_text.configure(text="\n".join(lines))

    def _econ_advice(self) -> str:
        stage = self.board.stage
        gold = self.board.gold
        level = self.board.level
        playstyle = ""
        if self.applied_comp:
            playstyle = self.applied_comp.get("playstyle", "")

        try:
            stage_num = float(stage.replace("-", "."))
        except (ValueError, AttributeError):
            return ""

        if "Slow Roll" in playstyle:
            roll_level = 5
            try:
                roll_level = int(playstyle.split()[-1])
            except (ValueError, IndexError):
                pass
            if level < roll_level:
                return f"Level to {roll_level}, then slow roll above 50g"
            if gold > 50:
                return "Slow roll: spend gold above 50"
            if gold < 50:
                return f"Save to 50g first ({gold}g now)"

        if "Fast 8" in playstyle:
            if stage_num < 3.0:
                return "Save gold — streak or lose-streak for econ"
            if stage_num < 4.0 and level < 7:
                return "Level to 7 at 3-2 or 3-5"
            if stage_num >= 4.0 and level < 8:
                return "Push level 8 NOW — roll for comp"
            if level >= 8 and gold > 30:
                return "Roll down for key units!"

        if stage_num < 2.0:
            return "Early game — save gold, build econ"
        if stage_num < 3.0 and gold < 30:
            return "Build to 50g for max interest"

        return ""

    def _refresh_shop_tiers(self):
        try:
            shop = self.shop_reader.read_shop()
        except Exception:
            shop = [None] * 5
        tiers = tier_for_shop(shop, self.board.unit_names(), self.comp_db)
        for i, (name_l, tier_l) in enumerate(self.tier_labels):
            champ = shop[i] if i < len(shop) else None
            tier = tiers[i] if i < len(tiers) else "C"
            name_l.configure(text=champ or "—")
            colour = config.TIER_COLOURS.get(tier, config.FG_DIM)
            tier_l.configure(text=tier, fg=colour)

    def _refresh_suggested_comps(self):
        for w in self.comp_list_frame.winfo_children():
            w.destroy()
        ranked = self.comp_db.best_for_board(self.board.unit_names())[:5]
        for comp, overlap, missing in ranked:
            f = tk.Frame(self.comp_list_frame, bg=config.BG_CARD, padx=8, pady=6)
            f.pack(fill="x", pady=3)
            tier_colour = config.TIER_COLOURS.get(comp["tier"], config.FG_DIM)

            top = tk.Frame(f, bg=config.BG_CARD)
            top.pack(fill="x")
            tk.Label(top, text=comp["tier"], font=("Segoe UI", 11, "bold"),
                     fg=tier_colour, bg=config.BG_CARD, width=2).pack(side="left")
            tk.Label(top, text=comp["name"], font=("Segoe UI", 10, "bold"),
                     fg=config.FG_TEXT, bg=config.BG_CARD).pack(side="left", padx=4)
            tk.Label(top, text=f"Top4: {comp['top4_rate']}%",
                     font=("Segoe UI", 9), fg=config.FG_GREEN,
                     bg=config.BG_CARD).pack(side="right")

            if overlap > 0:
                tk.Label(f, text=f"{overlap} units on board",
                         font=("Segoe UI", 8), fg=config.FG_DIM,
                         bg=config.BG_CARD).pack(anchor="w")
            if missing:
                tk.Label(f, text=f"Need: {', '.join(missing[:4])}{'...' if len(missing) > 4 else ''}",
                         font=("Segoe UI", 8), fg=config.FG_GOLD,
                         bg=config.BG_CARD).pack(anchor="w")

            tk.Button(f, text="Apply", command=lambda c=comp: self._apply_comp(c),
                      bg=config.BG_PANEL, fg=config.FG_ACCENT,
                      font=("Segoe UI", 8, "bold"), relief="flat",
                      activebackground=config.BG_DARK).pack(anchor="e", pady=(4, 0))

    def _refresh_meta(self):
        for w in self.meta_inner.winfo_children():
            w.destroy()
        query = self.meta_search_var.get().strip()
        comps = self.comp_db.search(query) if query else self.comp_db.all_comps()
        for comp in comps:
            f = tk.Frame(self.meta_inner, bg=config.BG_CARD, padx=8, pady=6)
            f.pack(fill="x", pady=2, padx=2)
            tier_colour = config.TIER_COLOURS.get(comp["tier"], config.FG_DIM)

            top = tk.Frame(f, bg=config.BG_CARD)
            top.pack(fill="x")
            tk.Label(top, text=comp["tier"], font=("Segoe UI", 11, "bold"),
                     fg=tier_colour, bg=config.BG_CARD, width=2).pack(side="left")
            tk.Label(top, text=comp["name"], font=("Segoe UI", 10, "bold"),
                     fg=config.FG_TEXT, bg=config.BG_CARD).pack(side="left", padx=4)
            tk.Label(top, text=f"Top4: {comp['top4_rate']}%",
                     font=("Segoe UI", 9), fg=config.FG_GREEN,
                     bg=config.BG_CARD).pack(side="right")

            units_txt = ", ".join(comp["units"])
            tk.Label(f, text=units_txt, font=("Segoe UI", 8),
                     fg=config.FG_DIM, bg=config.BG_CARD,
                     wraplength=360, justify="left").pack(anchor="w", pady=(2, 0))

            if comp.get("carry"):
                carry = comp["carry"]
                items = comp.get("items", {}).get(carry, [])
                tk.Label(f, text=f"Carry: {carry} — {', '.join(items)}",
                         font=("Segoe UI", 8, "bold"), fg=config.FG_GOLD,
                         bg=config.BG_CARD).pack(anchor="w")

            btn_f = tk.Frame(f, bg=config.BG_CARD)
            btn_f.pack(fill="x", pady=(4, 0))
            tk.Button(btn_f, text="Apply Comp", command=lambda c=comp: self._apply_comp(c),
                      bg=config.BG_PANEL, fg=config.FG_ACCENT,
                      font=("Segoe UI", 8, "bold"), relief="flat",
                      activebackground=config.BG_DARK).pack(side="right")

    def _refresh_opponents(self):
        for w in self.opp_list_frame.winfo_children():
            w.destroy()
        my_str = self.board.strength()
        possible = self.tracker.possible_opponents()
        impossible = self.tracker.impossible_opponents()

        for opp in possible:
            f = tk.Frame(self.opp_list_frame, bg=config.BG_CARD, padx=8, pady=4)
            f.pack(fill="x", pady=1)
            tk.Label(f, text="!", font=("Segoe UI", 10, "bold"),
                     fg=config.FG_GOLD, bg=config.BG_CARD, width=2).pack(side="left")
            tk.Label(f, text=opp.name, font=("Segoe UI", 9),
                     fg=config.FG_TEXT, bg=config.BG_CARD).pack(side="left", padx=4)
            wr = win_probability(my_str, opp.estimated_strength)
            wr_col = config.FG_GREEN if wr >= 50 else config.FG_RED
            tk.Label(f, text=f"{wr}%", font=("Segoe UI", 9, "bold"),
                     fg=wr_col, bg=config.BG_CARD).pack(side="right")

        for opp in impossible:
            f = tk.Frame(self.opp_list_frame, bg=config.BG_CARD, padx=8, pady=4)
            f.pack(fill="x", pady=1)
            tk.Label(f, text="−", font=("Segoe UI", 10, "bold"),
                     fg=config.FG_DIM, bg=config.BG_CARD, width=2).pack(side="left")
            tk.Label(f, text=opp.name, font=("Segoe UI", 9),
                     fg=config.FG_DIM, bg=config.BG_CARD).pack(side="left", padx=4)

        if not possible and not impossible:
            tk.Label(self.opp_list_frame, text="Add opponents to track matchups",
                     font=("Segoe UI", 9), fg=config.FG_DIM,
                     bg=config.BG_DARK).pack(anchor="w")

    def _refresh_autobuy_status(self):
        if self.autobuy.enabled:
            self.autobuy_label.configure(text="AutoBuy: ON", fg=config.FG_GREEN)
            recent = self.autobuy.recent_buys(30)
            bought = self.autobuy.total_bought()
            parts = []
            if recent:
                parts.append(f"Recent: {', '.join(recent[-6:])}")
            else:
                parts.append("Scanning shop...")
            if bought:
                total = sum(bought.values())
                parts.append(f"Total bought: {total} units")
            self.autobuy_log.configure(text="\n".join(parts))
        else:
            self.autobuy_label.configure(text="AutoBuy: OFF", fg=config.FG_RED)
            self.autobuy_log.configure(text="Press F1 to activate")

    def _refresh_saved(self):
        for w in self.saved_list_frame.winfo_children():
            w.destroy()
        for i, snap in enumerate(self.board.saved_boards()):
            f = tk.Frame(self.saved_list_frame, bg=config.BG_CARD, padx=8, pady=4)
            f.pack(fill="x", pady=2)
            tk.Label(f, text=snap["label"], font=("Segoe UI", 9, "bold"),
                     fg=config.FG_TEXT, bg=config.BG_CARD).pack(side="left")
            units_txt = ", ".join(u["name"] for u in snap["units"][:5])
            tk.Label(f, text=units_txt, font=("Segoe UI", 8),
                     fg=config.FG_DIM, bg=config.BG_CARD).pack(side="left", padx=8)
            tk.Button(f, text="Load", command=lambda idx=i: self._load_board(idx),
                      bg=config.BG_PANEL, fg=config.FG_ACCENT,
                      font=("Segoe UI", 8, "bold"), relief="flat",
                      activebackground=config.BG_DARK).pack(side="right")

    def _refresh_applied(self):
        if self.applied_comp:
            comp = self.applied_comp
            on_board = set(self.board.unit_names())
            comp_units = set(comp["units"])
            need_in = comp_units - on_board
            need_out = on_board - comp_units

            lines = [f"Applied: {comp['name']}"]
            if need_in:
                lines.append(f"Add: {', '.join(sorted(need_in))}")
            if need_out:
                lines.append(f"Remove: {', '.join(sorted(need_out))}")
            if not need_in and not need_out:
                lines.append("All units in place!")

            if comp.get("items"):
                lines.append("")
                for unit, items in comp["items"].items():
                    lines.append(f"  {unit}: {', '.join(items)}")

            self.applied_label.configure(text="\n".join(lines), fg=config.FG_TEXT,
                                         font=("Segoe UI", 9))
        else:
            self.applied_label.configure(text="No comp applied", fg=config.FG_DIM)

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def _apply_comp(self, comp: dict):
        self.applied_comp = comp
        carry = comp.get("carry", "")
        tank_items = {k: v for k, v in comp.get("items", {}).items() if k != carry}
        self.autobuy.set_wanted(comp["units"], carry=carry, tank_items=tank_items)
        self.autobuy.reset_counts()
        self._refresh_applied()
        self._refresh_suggested_comps()

    def _add_opponent(self):
        name = self.opp_name_var.get().strip()
        if name:
            self.tracker.add_opponent(name)
            self.opp_name_var.set("")
            self._refresh_opponents()

    def _next_round(self):
        self.tracker.advance_round()
        self._refresh_opponents()

    def _save_board(self):
        label = self.save_name_var.get().strip()
        self.board.save_board(label)
        self.save_name_var.set("")
        self._refresh_saved()

    def _load_board(self, index: int):
        self.board.load_board(index)
        self.refresh_all()

    def toggle_autobuy(self):
        self.autobuy.toggle()
        self._refresh_autobuy_status()

    def toggle_bot(self):
        self.bot_active = not self.bot_active
        status = "ON" if self.bot_active else "OFF"
        self.status_label.configure(text=f"Bot: {status}")
        self._refresh_recommendations()

    def toggle_positioning(self):
        self.positioning_visible = not self.positioning_visible

    def show_comp_window(self):
        if not self.applied_comp:
            return
        win = tk.Toplevel(self.root)
        win.title("Comp Items")
        win.geometry("360x400+750+300")
        win.configure(bg=config.BG_DARK)
        win.attributes("-topmost", True)

        comp = self.applied_comp
        tk.Label(win, text=comp["name"], font=("Segoe UI", 14, "bold"),
                 fg=config.FG_ACCENT, bg=config.BG_DARK).pack(padx=12, pady=(12, 6))

        for unit_name in comp["units"]:
            items = comp.get("items", {}).get(unit_name, [])
            f = tk.Frame(win, bg=config.BG_CARD, padx=10, pady=6)
            f.pack(fill="x", padx=12, pady=2)

            cost_col = {1: "#6e7681", 2: config.FG_GREEN, 3: config.FG_ACCENT,
                        4: config.FG_PURPLE, 5: config.FG_GOLD}
            champ = self.champ_db.get(unit_name)
            c = cost_col.get(champ["cost"], config.FG_TEXT) if champ else config.FG_TEXT

            tk.Label(f, text=unit_name, font=("Segoe UI", 10, "bold"),
                     fg=c, bg=config.BG_CARD).pack(anchor="w")
            if items:
                tk.Label(f, text=", ".join(items), font=("Segoe UI", 9),
                         fg=config.FG_GOLD, bg=config.BG_CARD).pack(anchor="w")

        tk.Button(win, text="Close (F4)", command=win.destroy,
                  bg=config.BG_PANEL, fg=config.FG_TEXT,
                  font=("Segoe UI", 9), relief="flat").pack(pady=12)

    # ------------------------------------------------------------------
    # Manual board editing (for testing without OCR)
    # ------------------------------------------------------------------

    def add_unit_manual(self, name: str):
        if self.board.add_unit(name):
            self.refresh_all()

    def remove_unit_manual(self, name: str):
        if self.board.remove_unit(name):
            self.refresh_all()

    # ------------------------------------------------------------------
    # Periodic update loop
    # ------------------------------------------------------------------

    def _periodic_update(self):
        if self.bot_active:
            gold = self.shop_reader.read_gold()
            if gold is not None:
                self.board.gold = gold
            level = self.shop_reader.read_level()
            if level is not None:
                self.board.level = level
            stage = self.shop_reader.read_stage()
            if stage != "?":
                self.board.stage = stage
            self._refresh_shop_tiers()
            self._refresh_recommendations()
            self._refresh_strength()
        self._refresh_autobuy_status()
        interval = 500 if self.bot_active else 1000
        self.root.after(interval, self._periodic_update)

    def run(self):
        self.refresh_all()
        self.root.after(1000, self._periodic_update)
        self.root.mainloop()
