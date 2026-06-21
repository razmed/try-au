# ─────────────────────────────────────────────────────────────────────────────
# Fichier : ui/panel_selector_window.py
# ─────────────────────────────────────────────────────────────────────────────
import customtkinter as ctk
from typing import Callable


class PanelSelectorWindow:
    """
    Fenêtre de sélection du panel — design sobre rectangulaire.
    • Carte entièrement colorée avec la couleur du panel
    • Tailles identiques (grid weight=1 sur toutes les lignes/colonnes)
    • corner_radius=0 partout → rectangulaire strict
    • Seul contenu : icône + nom du panel
    """

    PANELS = [
        {
            'id':    'certification',
            'name':  'Certification',
            'icon':  '📜',
            'color': '#28a745',
            'hover': '#1e7e34',
        },
        {
            'id':    'entete',
            'name':  'En-tête',
            'icon':  '📋',
            'color': '#1f538d',
            'hover': '#163d6b',
        },
        {
            'id':    'interface_emp',
            'name':  'Interface Employés',
            'icon':  '👥',
            'color': '#17a2b8',
            'hover': '#0f7a8a',
        },
        {
            'id':    'autre',
            'name':  'Autre',
            'icon':  '📦',
            'color': '#5a6474',
            'hover': '#404752',
        },
    ]

    # ── Palette globale ──────────────────────────────────────────
    BG_WIN    = "#111214"
    BG_HEADER = "#0d0e10"
    BG_SUB    = "#15171b"
    DIVIDER   = "#22252c"
    TXT_WHITE = "#f0f2f5"
    TXT_MUTED = "#5e6472"
    GOLD      = "#c9a84c"
    # ────────────────────────────────────────────────────────────

    WIN_W = 860
    WIN_H = 640

    def __init__(self, parent, on_panel_selected: Callable):
        self.parent            = parent
        self.on_panel_selected = on_panel_selected
        self._create_window()

    # ══════════════════════════════════════════════════════════════
    # FENÊTRE
    # ══════════════════════════════════════════════════════════════
    def _create_window(self):
        self.window = ctk.CTkToplevel(self.parent)
        self.window.title("Administration — Sélection du Panel")
        self.window.configure(fg_color=self.BG_WIN)
        self.window.transient(self.parent)
        self.window.grab_set()
        self.window.resizable(True, True)
        self.window.minsize(700, 520)
        self._center_window()

        self._build_header()
        self._sep()
        self._build_subtitle()
        self._sep()
        self._build_grid()
        self._sep()
        self._build_footer()

    def _center_window(self):
        self.window.update_idletasks()
        sw = self.window.winfo_screenwidth()
        sh = self.window.winfo_screenheight()
        w  = min(self.WIN_W, int(sw * 0.75))
        h  = min(self.WIN_H, int(sh * 0.80))
        x  = (sw - w) // 2
        y  = (sh - h) // 2
        self.window.geometry(f"{w}x{h}+{x}+{y}")

    # ══════════════════════════════════════════════════════════════
    # UTILITAIRE — séparateur
    # ══════════════════════════════════════════════════════════════
    def _sep(self):
        ctk.CTkFrame(
            self.window,
            height=1,
            fg_color=self.DIVIDER,
            corner_radius=0
        ).pack(fill="x")

    # ══════════════════════════════════════════════════════════════
    # HEADER
    # ══════════════════════════════════════════════════════════════
    def _build_header(self):
        hdr = ctk.CTkFrame(
            self.window,
            height=58,
            fg_color=self.BG_HEADER,
            corner_radius=0
        )
        hdr.pack(fill="x")
        hdr.pack_propagate(False)

        left = ctk.CTkFrame(hdr, fg_color="transparent")
        left.pack(side="left", fill="y", padx=22)

        ctk.CTkLabel(
            left,
            text="⚙",
            font=ctk.CTkFont(size=17),
            text_color=self.GOLD
        ).pack(side="left", pady=16)

        ctk.CTkLabel(
            left,
            text="  Administration",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=self.TXT_WHITE
        ).pack(side="left")

        ctk.CTkLabel(
            left,
            text="  /  Sélection du Panel",
            font=ctk.CTkFont(size=12),
            text_color=self.TXT_MUTED
        ).pack(side="left")

        ctk.CTkButton(
            hdr,
            text="✕  Fermer",
            width=100,
            height=32,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color="#1e0d10",
            hover_color="#341420",
            text_color="#e05c6a",
            border_width=1,
            border_color="#3a1520",
            corner_radius=0,
            command=self.window.destroy
        ).pack(side="right", padx=22, pady=13)

    # ══════════════════════════════════════════════════════════════
    # SOUS-TITRE
    # ══════════════════════════════════════════════════════════════
    def _build_subtitle(self):
        sub = ctk.CTkFrame(
            self.window,
            fg_color=self.BG_SUB,
            corner_radius=0
        )
        sub.pack(fill="x")

        ctk.CTkLabel(
            sub,
            text="Sélectionnez le panel à administrer",
            font=ctk.CTkFont(size=11),
            text_color=self.TXT_MUTED
        ).pack(side="left", padx=22, pady=10)

    # ══════════════════════════════════════════════════════════════
    # GRILLE 2 × 2 — tailles égales garanties
    # ══════════════════════════════════════════════════════════════
    def _build_grid(self):
        zone = ctk.CTkFrame(
            self.window,
            fg_color=self.BG_WIN,
            corner_radius=0
        )
        zone.pack(fill="both", expand=True, padx=24, pady=20)

        # Poids égaux → cartes identiques
        zone.grid_rowconfigure(0, weight=1, uniform="row")
        zone.grid_rowconfigure(1, weight=1, uniform="row")
        zone.grid_columnconfigure(0, weight=1, uniform="col")
        zone.grid_columnconfigure(1, weight=1, uniform="col")

        for i, panel in enumerate(self.PANELS):
            self._build_card(zone, panel, row=i // 2, col=i % 2)

    # ══════════════════════════════════════════════════════════════
    # CARTE — couleur pleine, rectangle, nom seul
    # ══════════════════════════════════════════════════════════════
    def _build_card(self, parent, panel: dict, row: int, col: int):
        """
        Carte 100 % colorée, rectangulaire, centrage vertical.
        ┌──────────────────────────────┐
        │                              │
        │           ICÔNE              │  ← fond = couleur accent
        │         NOM PANEL            │
        │                              │
        └──────────────────────────────┘
        """
        card = ctk.CTkFrame(
            parent,
            fg_color=panel['color'],
            corner_radius=0
        )
        card.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")

        # Contenu centré verticalement
        inner = ctk.CTkFrame(card, fg_color="transparent", corner_radius=0)
        inner.place(relx=0.5, rely=0.5, anchor="center")

        icon_lbl = ctk.CTkLabel(
            inner,
            text=panel['icon'],
            font=ctk.CTkFont(size=36),
            text_color="white"
        )
        icon_lbl.pack()

        name_lbl = ctk.CTkLabel(
            inner,
            text=panel['name'],
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="white"
        )
        name_lbl.pack(pady=(12, 0))

        # ── Hover & clic ────────────────────────────────────────
        targets = [card, inner, icon_lbl, name_lbl]

        def on_enter(event, c=card, p=panel):
            c.configure(fg_color=p['hover'])

        def on_leave(event, c=card, p=panel):
            c.configure(fg_color=p['color'])

        def on_click(event, pid=panel['id']):
            self.select_panel(pid)

        for w in targets:
            try:
                w.bind('<Enter>',    on_enter)
                w.bind('<Leave>',    on_leave)
                w.bind('<Button-1>', on_click)
                w.configure(cursor="hand2")
            except Exception:
                pass

    # ══════════════════════════════════════════════════════════════
    # FOOTER
    # ══════════════════════════════════════════════════════════════
    def _build_footer(self):
        ftr = ctk.CTkFrame(
            self.window,
            height=32,
            fg_color=self.BG_HEADER,
            corner_radius=0
        )
        ftr.pack(fill="x")
        ftr.pack_propagate(False)

        ctk.CTkLabel(
            ftr,
            text="Chaque panel possède ses propres dossiers et fichiers",
            font=ctk.CTkFont(size=10),
            text_color="#30353f"
        ).pack(side="left", padx=22, pady=8)

    # ══════════════════════════════════════════════════════════════
    # SÉLECTION
    # ══════════════════════════════════════════════════════════════
    def select_panel(self, panel_id: str):
        print(f"✅ Panel sélectionné: {panel_id}")
        self.window.destroy()
        if self.on_panel_selected:
            self.on_panel_selected(panel_id)
