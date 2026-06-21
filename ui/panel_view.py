import customtkinter as ctk
from tkinter import Canvas, messagebox, Scrollbar
import tkinter as tk
import os
from typing import Optional, Callable
from PIL import Image, ImageTk, ImageEnhance


class PanelView(ctk.CTkFrame):
    """
    Fichier : ui/panel_view.py

    ┌─────────────────────────────────────────────────────────────────────┐
    │  Breadcrumb style Explorateur Windows (… menu popup)               │
    │  Boutons Liste / Grille toujours visibles (packés en premier)       │
    │  Mode MIXTE (dossiers + fichiers) : respecte Vue Liste / Grille     │
    │    – Liste  → dossiers en barres, puis fichiers en barres dessous   │
    │    – Grille → dossiers en cartes, puis fichiers en cartes dessous   │
    │  Couleur fond item fichier :                                        │
    │    🔴 PDF  → #922B21  |  🟢 xlsx/xls → #1a5c2d  |  ⬛ autre → panel│
    │  Bouton action toujours doré #B8860B                                │
    │  Espacement généreux entre dossiers / séparateur / fichiers         │
    └─────────────────────────────────────────────────────────────────────┘
    """

    PANEL_INFO = {
        'certification': {
            'name': 'Certification',      'icon': '📜',
            'color': ('#28a745', '#1e7e34'), 'rgb': (40,  167, 69),  'hex': '#28a745'
        },
        'entete': {
            'name': 'En-tête',            'icon': '📋',
            'color': ('#1f538d', '#14375e'), 'rgb': (37,  99,  168), 'hex': '#1f538d'
        },
        'interface_emp': {
            'name': 'Interface Employés', 'icon': '👥',
            'color': ('#17a2b8', '#138496'), 'rgb': (23,  162, 184), 'hex': '#17a2b8'
        },
        'autre': {
            'name': 'Autre',              'icon': '📦',
            'color': ('#6c757d', '#5a6268'), 'rgb': (108, 117, 125), 'hex': '#6c757d'
        },
    }

    def __init__(self, parent, db, file_handler, panel: str,
                 folder_id: Optional[int] = None,
                 on_folder_open: Callable = None,
                 notification_manager=None):
        super().__init__(parent, fg_color="#1a1a1a")

        self.db                   = db
        self.file_handler         = file_handler
        self.panel                = panel
        self.folder_id            = folder_id
        self.on_folder_open       = on_folder_open
        self.notification_manager = notification_manager

        self.panel_info = self.PANEL_INFO.get(panel, {
            'name': 'Inconnu', 'icon': '📁',
            'color': ('#6c757d', '#5a6268'), 'rgb': (108, 117, 125), 'hex': '#6c757d'
        })

        self.view_mode           = "list"
        self.bg_photo            = None
        self._bg_pil             = None
        self.button_images       = []
        self._current_subfolders = []
        self._current_files      = []
        self._resize_job         = None
        self._last_width         = 0
        self._last_height        = 0
        self._initial_loaded     = False

        self._build_ui()

    # ══════════════════════════════════════════════════════════════
    # 1. UI
    # ══════════════════════════════════════════════════════════════

    def _build_ui(self):
        self.bg_canvas = Canvas(self, highlightthickness=0, bg='#1a1a1a', bd=0)
        self.bg_canvas.place(x=0, y=0, relwidth=1, relheight=1)
        self.bg_canvas.bind('<Configure>', self._on_canvas_resize)
        self.bg_canvas.bind('<MouseWheel>', self._on_mousewheel)
        self.bg_canvas.bind('<Button-4>',   self._on_mousewheel)
        self.bg_canvas.bind('<Button-5>',   self._on_mousewheel)

        self.canvas_scrollbar = Scrollbar(
            self, orient='vertical',
            command=self.bg_canvas.yview, width=12
        )
        self.bg_canvas.configure(yscrollcommand=self.canvas_scrollbar.set)

        self.breadcrumb_tk = tk.Frame(
            self, bg=self.panel_info['color'][0], height=65
        )
        self.breadcrumb_tk.place(x=0, y=0, relwidth=1, height=65)
        self._build_breadcrumb()

    # ══════════════════════════════════════════════════════════════
    # 2. RESIZE
    # ══════════════════════════════════════════════════════════════

    def _on_canvas_resize(self, event):
        w, h = event.width, event.height
        if w <= 1 or h <= 1:
            return
        if not self._initial_loaded:
            self._last_width     = w
            self._last_height    = h
            self._initial_loaded = True
            self._load_background()
            self.load_content()
            return
        if w != self._last_width or h != self._last_height:
            self._last_width  = w
            self._last_height = h
            if self._resize_job:
                self.after_cancel(self._resize_job)
            self._resize_job = self.after(200, self._on_resize_done)

    def _on_resize_done(self):
        if self._current_subfolders and self._current_files:
            self._draw_mixed_on_canvas(self._current_subfolders, self._current_files)
        elif self._current_subfolders:
            self._draw_folders_on_canvas(self._current_subfolders)
        elif self._current_files:
            self._draw_files_only_on_canvas(self._current_files)
        else:
            self._load_background()

    # ══════════════════════════════════════════════════════════════
    # 3. SCROLL
    # ══════════════════════════════════════════════════════════════

    def _on_mousewheel(self, event):
        if event.num == 4:
            self.bg_canvas.yview_scroll(-1, "units")
        elif event.num == 5:
            self.bg_canvas.yview_scroll(1, "units")
        else:
            self.bg_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _reset_canvas_scroll(self):
        w = self._last_width  or 1400
        h = self._last_height or 800
        self.bg_canvas.configure(scrollregion=(0, 0, w, h))
        self.bg_canvas.yview_moveto(0)

    # ══════════════════════════════════════════════════════════════
    # 4. BACKGROUND
    # ══════════════════════════════════════════════════════════════

    def _load_background(self):
        if not os.path.exists("background.png"):
            return
        w = self._last_width  or 1400
        h = self._last_height or 800
        if w <= 1 or h <= 1:
            return
        try:
            img = Image.open("background.png").resize((w, h), Image.Resampling.LANCZOS)
            img = ImageEnhance.Brightness(img).enhance(0.70)
            self._bg_pil  = img.copy()
            self.bg_photo = ImageTk.PhotoImage(img)
            self.bg_canvas.delete("bg_img")
            self.bg_canvas.create_image(0, 0, image=self.bg_photo,
                                        anchor='nw', tags='bg_img')
            self.bg_canvas.tag_lower("bg_img")
        except Exception as e:
            print(f"Background error: {e}")

    def _build_tiled_bg(self, scroll_h: int):
        if not os.path.exists("background.png"):
            return
        w = self._last_width  or 1400
        h = self._last_height or 800
        if w <= 1 or h <= 1:
            return
        try:
            base  = Image.open("background.png").resize((w, h), Image.Resampling.LANCZOS)
            strip = ImageEnhance.Brightness(base).enhance(0.70)
            if scroll_h <= h:
                tall = strip.copy()
            else:
                tall = Image.new('RGB', (w, scroll_h))
                for y_off in range(0, scroll_h, h):
                    remaining = min(h, scroll_h - y_off)
                    tall.paste(strip.crop((0, 0, w, remaining)), (0, y_off))
            self._bg_pil  = tall
            self.bg_photo = ImageTk.PhotoImage(tall)
            self.bg_canvas.delete("bg_img")
            self.bg_canvas.create_image(0, 0, image=self.bg_photo,
                                        anchor='nw', tags='bg_img')
            self.bg_canvas.tag_lower("bg_img")
        except Exception as e:
            print(f"_build_tiled_bg error: {e}")

    # ══════════════════════════════════════════════════════════════
    # 5. UTILITAIRES COULEUR / TEXTE
    # ══════════════════════════════════════════════════════════════

    @staticmethod
    def _rgb_to_hex(r: int, g: int, b: int) -> str:
        return f"#{r:02x}{g:02x}{b:02x}"

    @staticmethod
    def _lighten(r: int, g: int, b: int, factor: float = 1.20) -> str:
        return (f"#{min(255, int(r * factor)):02x}"
                f"{min(255, int(g * factor)):02x}"
                f"{min(255, int(b * factor)):02x}")

    @staticmethod
    def _item_bg_color(ext: str, is_pdf: bool, default_col: str) -> tuple:
        """Couleur fond rectangle fichier selon son type."""
        if is_pdf:
            return "#922B21", "#C0392B"
        if ext in ("xlsx", "xls"):
            return "#1a5c2d", "#28a745"
        return default_col, default_col

    @staticmethod
    def _truncate(text: str, max_chars: int) -> str:
        return text if len(text) <= max_chars else text[:max_chars - 1] + "…"

    # ══════════════════════════════════════════════════════════════
    # 6. HOVER
    # ══════════════════════════════════════════════════════════════

    def _simple_hover_on(self, rect_id, hover_color: str):
        self.bg_canvas.itemconfig(rect_id, fill=hover_color)
        self.configure(cursor="hand2")

    def _simple_hover_off(self, rect_id, normal_color: str):
        self.bg_canvas.itemconfig(rect_id, fill=normal_color)
        self.configure(cursor="")

    # ══════════════════════════════════════════════════════════════
    # 7. BREADCRUMB style Explorateur Windows
    # ══════════════════════════════════════════════════════════════

    def _build_breadcrumb(self):
        bc = ctk.CTkFrame(
            self.breadcrumb_tk,
            fg_color=(self.panel_info['color'][0], self.panel_info['color'][1]),
            corner_radius=0
        )
        bc.pack(fill="both", expand=True)

        container = ctk.CTkFrame(bc, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=10)

        # ── RIGHT en premier (garantit visibilité des boutons) ──
        right = ctk.CTkFrame(container, fg_color="transparent")
        right.pack(side="right", pady=15, padx=10)

        toggle = ctk.CTkFrame(right, fg_color="transparent")
        toggle.pack()

        self.btn_list = ctk.CTkButton(
            toggle, text="☰  Liste", width=90, height=30,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color="#DAA520" if self.view_mode == "list" else "transparent",
            hover_color="#B8860B",
            text_color="black" if self.view_mode == "list" else "white",
            border_width=1, border_color="#DAA520", corner_radius=6,
            command=self._set_list_view
        )
        self.btn_list.pack(side="left", padx=(0, 4))

        self.btn_grid = ctk.CTkButton(
            toggle, text="⊞  Grille", width=90, height=30,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color="#DAA520" if self.view_mode == "grid" else "transparent",
            hover_color="#B8860B",
            text_color="black" if self.view_mode == "grid" else "white",
            border_width=1, border_color="#DAA520", corner_radius=6,
            command=self._set_grid_view
        )
        self.btn_grid.pack(side="left")

        # ── LEFT (chemin) ──
        left = ctk.CTkFrame(container, fg_color="transparent")
        left.pack(side="left", pady=15, fill="x", expand=True)

        base_font = ctk.CTkFont(size=13)
        bold_font = ctk.CTkFont(size=13, weight="bold")

        # Icône + nom du panel
        ctk.CTkLabel(
            left,
            text=f"{self.panel_info['icon']} {self.panel_info['name']}",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color="white"
        ).pack(side="left")

        # Récupération du chemin
        path = []
        if self.folder_id is not None:
            try:
                path = self.db.get_folder_path(self.folder_id) or []
            except Exception:
                path = []

        if not path:
            return

        # Logique "…" : toujours montrer les 2 derniers segments
        max_visible_tail = 2
        if len(path) <= max_visible_tail + 1:
            segments_to_show = path
            hidden_segments  = []
        else:
            hidden_segments  = path[:-max_visible_tail]
            segments_to_show = path[-max_visible_tail:]

        ctk.CTkLabel(left, text="  >  ", font=base_font,
                     text_color="white").pack(side="left")

        if hidden_segments:
            more_btn = ctk.CTkButton(
                left, text="…", width=26, height=24,
                font=ctk.CTkFont(size=14, weight="bold"),
                fg_color="transparent", text_color="white",
                hover_color=("gray75", "gray35"), border_width=0,
                command=lambda segs=hidden_segments: self._show_breadcrumb_menu(more_btn, segs)
            )
            more_btn.pack(side="left")
            ctk.CTkLabel(left, text="  >  ", font=base_font,
                         text_color="white").pack(side="left")

        for i, folder in enumerate(segments_to_show):
            is_last = (i == len(segments_to_show) - 1)
            disp    = self._truncate(folder["name"], 18)
            if not is_last:
                btn = ctk.CTkButton(
                    left, text=disp,
                    width=len(disp) * 7 + 18, height=24,
                    font=base_font,
                    fg_color="transparent", text_color="white",
                    hover_color=("gray75", "gray35"), border_width=0,
                    command=lambda fid=folder["id"]: self.navigate_to(fid)
                )
                btn.pack(side="left")
                ctk.CTkLabel(left, text="  >  ", font=base_font,
                             text_color="white").pack(side="left")
            else:
                ctk.CTkLabel(
                    left, text=disp, font=bold_font,
                    text_color=("#ffeb3b", "#ffc107")
                ).pack(side="left")

    def _show_breadcrumb_menu(self, anchor_widget, segments):
        """Menu popup style explorateur pour les segments cachés."""
        if not segments:
            return
        menu = tk.Toplevel(self)
        menu.overrideredirect(True)
        menu.config(bg="#2b2b2b")
        x = anchor_widget.winfo_rootx()
        y = anchor_widget.winfo_rooty() + anchor_widget.winfo_height()
        menu.geometry(f"+{x}+{y}")
        for folder in segments:
            btn = tk.Button(
                menu, text=folder["name"], anchor="w",
                relief="flat", bd=0,
                font=("Segoe UI", 10),
                fg="white", bg="#2b2b2b",
                activebackground="#3d3d3d", activeforeground="white",
                command=lambda fid=folder["id"], w=menu: (self.navigate_to(fid), w.destroy())
            )
            btn.pack(fill="x", padx=8, pady=4)
        menu.focus_force()
        menu.bind("<FocusOut>", lambda e: menu.destroy())

    def _set_list_view(self):
        self.view_mode = "list"
        self.btn_list.configure(fg_color="#DAA520", text_color="black")
        self.btn_grid.configure(fg_color="transparent", text_color="white")
        self.load_content()

    def _set_grid_view(self):
        self.view_mode = "grid"
        self.btn_grid.configure(fg_color="#DAA520", text_color="black")
        self.btn_list.configure(fg_color="transparent", text_color="white")
        self.load_content()

    def navigate_to(self, folder_id: Optional[int]):
        if self.on_folder_open:
            self.on_folder_open(folder_id)

    # ══════════════════════════════════════════════════════════════
    # 8. CHARGEMENT CONTENU
    # ══════════════════════════════════════════════════════════════

    def load_content(self):
        self.bg_canvas.delete("folder_buttons")
        self.button_images.clear()

        try:
            subfolders = self.db.get_subfolders(
                self.folder_id,
                panel=self.panel if self.folder_id is None else None
            )
            subfolders = [f for f in subfolders if not f['name'].startswith('_root_')]

            files = []
            if self.folder_id is not None:
                files = self.db.get_files_in_folder(self.folder_id)
            else:
                all_folders = self.db.get_subfolders(None, panel=self.panel)
                root_folder = next(
                    (f for f in all_folders if f['name'].startswith('_root_')), None
                )
                if root_folder:
                    files = self.db.get_files_in_folder(root_folder['id'])

            self._current_subfolders = subfolders
            self._current_files      = files

            if not subfolders and not files:
                self.canvas_scrollbar.place_forget()
                self._load_background()
                self._reset_canvas_scroll()
                self._draw_empty_on_canvas()
                return

            if subfolders and files:
                self._draw_mixed_on_canvas(subfolders, files)
            elif subfolders:
                self._draw_folders_on_canvas(subfolders)
            else:
                self._draw_files_only_on_canvas(files)

        except Exception as e:
            print(f"Erreur chargement: {e}")
            self._load_background()
            self._draw_error_on_canvas(str(e))

    # ══════════════════════════════════════════════════════════════
    # 9. CAS MIXTE — routeur
    # ══════════════════════════════════════════════════════════════

    def _draw_mixed_on_canvas(self, subfolders: list, files: list):
        self.bg_canvas.delete("folder_buttons")
        self.button_images.clear()
        if self.view_mode == "grid":
            self._draw_mixed_grid(subfolders, files)
        else:
            self._draw_mixed_list(subfolders, files)

    # ──────────────────────────────────────────────────────────────
    # 9a. MIXTE — VUE LISTE
    # ──────────────────────────────────────────────────────────────

    def _draw_mixed_list(self, subfolders: list, files: list):
        w        = self._last_width  or 1400
        h        = self._last_height or 800
        rgb      = self.panel_info.get('rgb', (108, 117, 125))
        col      = self._rgb_to_hex(*rgb)
        item_w   = max(500, min(900, int(w * 0.65)))
        btn_h    = max(68, min(95, int(h * 0.095)))
        file_h   = 72
        gap      = 12
        top_pad  = 85
        x_center = w // 2

        folders_block = len(subfolders) * (btn_h + gap)

        sep_padding_top = 30    # espace après dernier dossier → ligne
        sep_line_y      = top_pad + folders_block + sep_padding_top
        sep_title_y     = sep_line_y + 16
        sep_to_files    = 20    # espace après titre → premier fichier
        files_start     = sep_title_y + sep_to_files

        files_block = len(files) * (file_h + gap)
        content_h   = files_start + files_block + 30
        scroll_h    = max(h, content_h)

        self._build_tiled_bg(scroll_h)
        self.bg_canvas.configure(scrollregion=(0, 0, w, scroll_h))
        self.bg_canvas.yview_moveto(0)

        if content_h > h:
            self.canvas_scrollbar.place(
                relx=1.0, x=-14, y=65, width=12, relheight=1, height=-65)
        else:
            self.canvas_scrollbar.place_forget()

        # Dossiers
        for i, folder in enumerate(subfolders):
            y = top_pad + i * (btn_h + gap)
            try:
                count      = self.db.count_files_in_folder(folder['id'], recursive=True)
                count_text = f"{count} fichier{'s' if count != 1 else ''}"
            except Exception:
                count_text = ""
            self._draw_list_btn(x_center, y, item_w, btn_h,
                                folder['name'], count_text, col, rgb, folder['id'])

        # Séparateur
        bx_sep = x_center - item_w // 2
        self.bg_canvas.create_line(
            bx_sep, sep_line_y, bx_sep + item_w, sep_line_y,
            fill="#DAA520", width=1, tags="folder_buttons"
        )
        self.bg_canvas.create_text(
            bx_sep, sep_title_y,
            text=f"📄  {len(files)} fichier{'s' if len(files) > 1 else ''}",
            font=("Arial", 13, "bold"), fill="#FFD700", anchor="w",
            tags="folder_buttons"
        )

        # Fichiers
        for i, file in enumerate(files):
            y   = files_start + i * (file_h + gap)
            bx  = x_center - item_w // 2
            bx2 = bx + item_w
            by  = y; by2 = y + file_h; cy = y + file_h // 2
            is_pdf = self.file_handler.is_pdf(file['filename'])
            ext    = file['filename'].rsplit('.', 1)[-1].lower() if '.' in file['filename'] else ''
            icon   = self.file_handler.get_file_icon(ext)
            fill, hover = self._item_bg_color(ext, is_pdf, col)

            item_tag  = f"fmix_{i}"
            item_rect = self.bg_canvas.create_rectangle(
                bx, by, bx2, by2, fill=fill, outline="#DAA520", width=1,
                tags=("folder_buttons", item_tag))
            self.bg_canvas.create_text(bx + 40, cy, text=icon,
                font=("Arial", 22), fill="white", tags=("folder_buttons", item_tag))

            max_chars = max(30, int((item_w - 220) / 8))
            disp_name = self._truncate(file['filename'], max_chars)
            self.bg_canvas.create_text(bx + 72, cy - 10, text=disp_name,
                font=("Arial", 13, "bold"), fill="white", anchor="w",
                tags=("folder_buttons", item_tag))

            try:
                size = file.get('file_size', 0)
                if size == 0 and os.path.exists(file.get('filepath', '')):
                    size = os.path.getsize(file['filepath'])
                size_fmt = self.format_file_size(size)
            except Exception:
                size_fmt = ""
            type_label = "🔒 PDF" if is_pdf else "💾 Fichier"
            self.bg_canvas.create_text(bx + 72, cy + 10,
                text=f"{size_fmt}  •  {type_label}",
                font=("Arial", 10), fill="#DDDDDD", anchor="w",
                tags=("folder_buttons", item_tag))

            btn_w2 = 130; btn_h2 = 34
            btn_bx = bx2 - btn_w2 - 14
            btn_by = cy - btn_h2 // 2
            action_text = "👁️ Visualiser" if is_pdf else "📥 Télécharger"
            action_tag  = f"fmixact_{i}"

            action_rect = self.bg_canvas.create_rectangle(
                btn_bx, btn_by, btn_bx + btn_w2, btn_by + btn_h2,
                fill="#B8860B", outline="#DAA520", width=1,
                tags=("folder_buttons", action_tag))
            self.bg_canvas.create_text(
                btn_bx + btn_w2 // 2, btn_by + btn_h2 // 2,
                text=action_text, font=("Arial", 11, "bold"),
                fill="white", anchor="center",
                tags=("folder_buttons", action_tag))

            self.bg_canvas.tag_bind(item_tag, '<Enter>',
                lambda e, rid=item_rect, hv=hover: self._simple_hover_on(rid, hv))
            self.bg_canvas.tag_bind(item_tag, '<Leave>',
                lambda e, rid=item_rect, fl=fill: self._simple_hover_off(rid, fl))
            self.bg_canvas.tag_bind(action_tag, '<Button-1>',
                lambda e, f=file, pdf=is_pdf:
                self.open_file_with_viewer(f) if pdf else self.download_file(f))
            self.bg_canvas.tag_bind(action_tag, '<Enter>',
                lambda e, rid=action_rect: self._simple_hover_on(rid, "#DAA520"))
            self.bg_canvas.tag_bind(action_tag, '<Leave>',
                lambda e, rid=action_rect: self._simple_hover_off(rid, "#B8860B"))

    # ──────────────────────────────────────────────────────────────
    # 9b. MIXTE — VUE GRILLE
    # ──────────────────────────────────────────────────────────────

    def _draw_mixed_grid(self, subfolders: list, files: list):
        w       = self._last_width  or 1400
        h       = self._last_height or 800
        rgb     = self.panel_info.get('rgb', (108, 117, 125))
        col     = self._rgb_to_hex(*rgb)
        cols_f  = 6
        cols_fi = 6
        gap     = 20
        top_pad = 85

        # Dossiers
        card_fw  = min(220, (w - 120 - gap * (cols_f - 1)) // cols_f)
        card_fh  = card_fw
        rows_f   = (len(subfolders) + cols_f - 1) // cols_f
        nb_f_row = min(len(subfolders), cols_f)
        total_fw = nb_f_row * card_fw + (nb_f_row - 1) * gap
        start_fx = (w - total_fw) // 2
        folders_block_h = rows_f * (card_fh + gap)

        sep_padding_top = 35
        sep_line_y      = top_pad + folders_block_h + sep_padding_top
        sep_title_y     = sep_line_y + 18
        sep_to_files    = 22
        files_start_y   = sep_title_y + sep_to_files

        # Fichiers
        card_fiw    = min(240, (w - 120 - gap * (cols_fi - 1)) // cols_fi)
        card_fih    = int(card_fiw * 1.25)
        rows_fi     = (len(files) + cols_fi - 1) // cols_fi
        nb_fi_row   = min(len(files), cols_fi)
        total_fiw   = nb_fi_row * card_fiw + (nb_fi_row - 1) * gap
        start_fix   = ((w - total_fiw) // 2 if len(files) < cols_fi
                       else (w - (cols_fi * card_fiw + (cols_fi - 1) * gap)) // 2)

        files_block_h = rows_fi * (card_fih + gap)
        content_h     = files_start_y + files_block_h + 30
        scroll_h      = max(h, content_h)

        self._build_tiled_bg(scroll_h)
        self.bg_canvas.configure(scrollregion=(0, 0, w, scroll_h))
        self.bg_canvas.yview_moveto(0)

        if content_h > h:
            self.canvas_scrollbar.place(
                relx=1.0, x=-14, y=65, width=12, relheight=1, height=-65)
        else:
            self.canvas_scrollbar.place_forget()

        # Dossiers en grille
        for i, folder in enumerate(subfolders):
            row   = i // cols_f; col_i = i % cols_f
            bx    = start_fx + col_i * (card_fw + gap)
            by    = top_pad   + row   * (card_fh + gap)
            try:
                count      = self.db.count_files_in_folder(folder['id'], recursive=True)
                count_text = f"{count} fichier{'s' if count != 1 else ''}"
            except Exception:
                count_text = ""
            self._draw_grid_card(bx, by, card_fw, card_fh,
                                 folder['name'], count_text, col, rgb, folder['id'])

        # Séparateur
        self.bg_canvas.create_line(
            int(w * 0.05), sep_line_y, int(w * 0.95), sep_line_y,
            fill="#DAA520", width=1, tags="folder_buttons"
        )
        self.bg_canvas.create_text(
            int(w * 0.05), sep_title_y,
            text=f"📄  {len(files)} fichier{'s' if len(files) > 1 else ''}",
            font=("Arial", 13, "bold"), fill="#FFD700", anchor="w",
            tags="folder_buttons"
        )

        # Fichiers en grille
        for i, file in enumerate(files):
            row   = i // cols_fi; col_i = i % cols_fi
            bx    = start_fix + col_i * (card_fiw + gap)
            by    = files_start_y + row * (card_fih + gap)
            bx2   = bx + card_fiw; by2 = by + card_fih; cx = bx + card_fiw // 2
            is_pdf = self.file_handler.is_pdf(file['filename'])
            ext    = file['filename'].rsplit('.', 1)[-1].lower() if '.' in file['filename'] else ''
            icon   = self.file_handler.get_file_icon(ext)
            fill, hover = self._item_bg_color(ext, is_pdf, col)

            card_tag  = f"fmgcard_{i}"
            card_rect = self.bg_canvas.create_rectangle(
                bx, by, bx2, by2, fill=fill, outline="#DAA520", width=1,
                tags=("folder_buttons", card_tag))

            icon_size = max(22, min(38, int(card_fih * 0.24)))
            self.bg_canvas.create_text(cx, by + int(card_fih * 0.24), text=icon,
                font=("Arial", icon_size), fill="white", tags=("folder_buttons", card_tag))

            font_size = max(10, min(13, int(card_fih * 0.10)))
            max_chars = max(10, int(card_fiw / (font_size * 0.60)))
            disp_name = self._truncate(file['filename'], max_chars)
            self.bg_canvas.create_text(cx, by + int(card_fih * 0.52), text=disp_name,
                font=("Arial", font_size, "bold"), fill="white",
                anchor="center", justify="center", width=card_fiw - 14,
                tags=("folder_buttons", card_tag))

            try:
                size = file.get('file_size', 0)
                if size == 0 and os.path.exists(file.get('filepath', '')):
                    size = os.path.getsize(file['filepath'])
                size_fmt = self.format_file_size(size)
            except Exception:
                size_fmt = ""
            self.bg_canvas.create_text(cx, by + int(card_fih * 0.66), text=size_fmt,
                font=("Arial", max(9, int(card_fih * 0.08))),
                fill="#DDDDDD", anchor="center", tags=("folder_buttons", card_tag))

            abtn_w  = card_fiw - 24; abtn_h = max(26, int(card_fih * 0.16))
            abtn_bx = bx + 12; abtn_by = by + card_fih - abtn_h - 10
            action_text = "👁️ Voir" if is_pdf else "📥 DL"
            action_tag  = f"fmgact_{i}"

            abtn_rect = self.bg_canvas.create_rectangle(
                abtn_bx, abtn_by, abtn_bx + abtn_w, abtn_by + abtn_h,
                fill="#B8860B", outline="#DAA520", width=1,
                tags=("folder_buttons", action_tag))
            self.bg_canvas.create_text(
                abtn_bx + abtn_w // 2, abtn_by + abtn_h // 2,
                text=action_text, font=("Arial", 11, "bold"),
                fill="white", anchor="center", tags=("folder_buttons", action_tag))

            self.bg_canvas.tag_bind(card_tag, '<Enter>',
                lambda e, rid=card_rect, hv=hover: self._simple_hover_on(rid, hv))
            self.bg_canvas.tag_bind(card_tag, '<Leave>',
                lambda e, rid=card_rect, fl=fill: self._simple_hover_off(rid, fl))
            self.bg_canvas.tag_bind(action_tag, '<Button-1>',
                lambda e, f=file, pdf=is_pdf:
                self.open_file_with_viewer(f) if pdf else self.download_file(f))
            self.bg_canvas.tag_bind(action_tag, '<Enter>',
                lambda e, rid=abtn_rect: self._simple_hover_on(rid, "#DAA520"))
            self.bg_canvas.tag_bind(action_tag, '<Leave>',
                lambda e, rid=abtn_rect: self._simple_hover_off(rid, "#B8860B"))

    # ══════════════════════════════════════════════════════════════
    # 10. DOSSIERS SEULS — routeur
    # ══════════════════════════════════════════════════════════════

    def _draw_folders_on_canvas(self, subfolders: list):
        self.bg_canvas.delete("folder_buttons")
        self.button_images.clear()
        if self.view_mode == "grid":
            self._draw_grid_on_canvas(subfolders)
        else:
            self._draw_list_on_canvas(subfolders)

    def _draw_list_on_canvas(self, subfolders: list):
        w   = self._last_width  or 1400
        h   = self._last_height or 800
        rgb = self.panel_info.get('rgb', (108, 117, 125))
        col = self._rgb_to_hex(*rgb)

        btn_w = max(500, min(850, int(w * 0.52)))
        btn_h = max(68, min(95, int(h * 0.095)))
        gap   = max(14, int(h * 0.022))

        total_h  = len(subfolders) * (btn_h + gap) - gap
        start_y  = max(80, (h - total_h) // 2 + 25) if total_h < h - 80 else 80
        x_center = w // 2

        content_bottom = start_y + len(subfolders) * (btn_h + gap) + 20
        scroll_h       = max(h, content_bottom)

        self._build_tiled_bg(scroll_h)
        self.bg_canvas.configure(scrollregion=(0, 0, w, scroll_h))
        self.bg_canvas.yview_moveto(0)

        if content_bottom > h:
            self.canvas_scrollbar.place(
                relx=1.0, x=-14, y=65, width=12, relheight=1, height=-65)
        else:
            self.canvas_scrollbar.place_forget()

        for i, folder in enumerate(subfolders):
            y = start_y + i * (btn_h + gap)
            try:
                count      = self.db.count_files_in_folder(folder['id'], recursive=True)
                count_text = f"{count} fichier{'s' if count != 1 else ''}"
            except Exception:
                count_text = ""
            self._draw_list_btn(x_center, y, btn_w, btn_h,
                                folder['name'], count_text, col, rgb, folder['id'])

    def _draw_list_btn(self, x, y, w, h, name, count_text, col, rgb, folder_id):
        bx  = x - w // 2; bx2 = bx + w
        by  = y; by2 = y + h; cy = y + h // 2
        tag = f"gbtn_{folder_id}"

        rect_id = self.bg_canvas.create_rectangle(
            bx, by, bx2, by2, fill=col, outline="#DAA520", width=2,
            tags=("folder_buttons", tag))
        self.bg_canvas.create_text(bx + 45, cy, text="📁",
            font=("Arial", int(h * 0.48)), fill="white",
            tags=("folder_buttons", tag))
        self.bg_canvas.create_text(
            bx + 90, cy - (9 if count_text else 0), text=name,
            font=("Arial", max(14, min(18, int(h * 0.24))), "bold"),
            fill="white", anchor="w", tags=("folder_buttons", tag))
        if count_text:
            self.bg_canvas.create_text(bx + 90, cy + 15, text=count_text,
                font=("Arial", max(10, min(12, int(h * 0.15)))),
                fill="#FFD700", anchor="w", tags=("folder_buttons", tag))

        self.bg_canvas.tag_bind(tag, '<Button-1>',
            lambda e, fid=folder_id: self.navigate_to(fid))
        self.bg_canvas.tag_bind(tag, '<Enter>',
            lambda e, rid=rect_id, c=self._lighten(*rgb): self._simple_hover_on(rid, c))
        self.bg_canvas.tag_bind(tag, '<Leave>',
            lambda e, rid=rect_id, c=col: self._simple_hover_off(rid, c))

    def _draw_grid_on_canvas(self, subfolders: list):
        w   = self._last_width  or 1400
        h   = self._last_height or 800
        rgb = self.panel_info.get('rgb', (108, 117, 125))
        col = self._rgb_to_hex(*rgb)

        cols = 6; gap = 20; top_pad = 90
        card_w = min(220, (w - 120 - gap * (cols - 1)) // cols)
        card_h = card_w

        nb_cols_row = min(len(subfolders), cols)
        total_row_w = nb_cols_row * card_w + (nb_cols_row - 1) * gap
        start_x     = (w - total_row_w) // 2

        rows           = (len(subfolders) + cols - 1) // cols
        content_bottom = top_pad + rows * (card_h + gap) + 30
        scroll_h       = max(h, content_bottom)

        self._build_tiled_bg(scroll_h)
        self.bg_canvas.configure(scrollregion=(0, 0, w, scroll_h))
        self.bg_canvas.yview_moveto(0)

        if content_bottom > h:
            self.canvas_scrollbar.place(
                relx=1.0, x=-14, y=65, width=12, relheight=1, height=-65)
        else:
            self.canvas_scrollbar.place_forget()

        for i, folder in enumerate(subfolders):
            row   = i // cols; col_i = i % cols
            bx    = start_x + col_i * (card_w + gap)
            by    = top_pad  + row   * (card_h + gap)
            try:
                count      = self.db.count_files_in_folder(folder['id'], recursive=True)
                count_text = f"{count} fichier{'s' if count != 1 else ''}"
            except Exception:
                count_text = ""
            self._draw_grid_card(bx, by, card_w, card_h,
                                 folder['name'], count_text, col, rgb, folder['id'])

    def _draw_grid_card(self, bx, by, w, h, name, count_text, col, rgb, folder_id):
        bx2 = bx + w; by2 = by + h; cx = bx + w // 2
        tag = f"gbtn_{folder_id}"

        rect_id = self.bg_canvas.create_rectangle(
            bx, by, bx2, by2, fill=col, outline="#DAA520", width=2,
            tags=("folder_buttons", tag))
        icon_size = max(28, min(52, int(h * 0.32)))
        self.bg_canvas.create_text(cx, by + int(h * 0.30), text="📁",
            font=("Arial", icon_size), fill="white", tags=("folder_buttons", tag))
        font_size = max(11, min(16, int(h * 0.11)))
        max_chars = max(12, int(w / (font_size * 0.65)))
        disp_name = self._truncate(name, max_chars)
        self.bg_canvas.create_text(cx, by + int(h * 0.65), text=disp_name,
            font=("Arial", font_size, "bold"), fill="white",
            anchor="center", justify="center", width=w - 20,
            tags=("folder_buttons", tag))
        if count_text:
            self.bg_canvas.create_text(cx, by + int(h * 0.84), text=count_text,
                font=("Arial", max(9, min(12, int(h * 0.09)))),
                fill="#FFD700", anchor="center", tags=("folder_buttons", tag))

        self.bg_canvas.tag_bind(tag, '<Button-1>',
            lambda e, fid=folder_id: self.navigate_to(fid))
        self.bg_canvas.tag_bind(tag, '<Enter>',
            lambda e, rid=rect_id, c=self._lighten(*rgb): self._simple_hover_on(rid, c))
        self.bg_canvas.tag_bind(tag, '<Leave>',
            lambda e, rid=rect_id, c=col: self._simple_hover_off(rid, c))

    # ══════════════════════════════════════════════════════════════
    # 11. FICHIERS SEULS — routeur
    # ══════════════════════════════════════════════════════════════

    def _draw_files_only_on_canvas(self, files: list):
        self.bg_canvas.delete("folder_buttons")
        self.button_images.clear()
        if self.view_mode == "grid":
            self._draw_files_grid_on_canvas(files)
        else:
            self._draw_files_list_on_canvas(files)

    def _draw_files_list_on_canvas(self, files: list):
        w   = self._last_width  or 1400
        h   = self._last_height or 800
        rgb = self.panel_info.get('rgb', (108, 117, 125))
        col = self._rgb_to_hex(*rgb)

        item_w   = max(600, min(1000, int(w * 0.72)))
        item_h   = 72; gap = 12; top_pad = 90; x_center = w // 2

        content_bottom = top_pad + len(files) * (item_h + gap) + 30
        scroll_h       = max(h, content_bottom)

        self._build_tiled_bg(scroll_h)
        self.bg_canvas.configure(scrollregion=(0, 0, w, scroll_h))
        self.bg_canvas.yview_moveto(0)

        if content_bottom > h:
            self.canvas_scrollbar.place(
                relx=1.0, x=-14, y=65, width=12, relheight=1, height=-65)
        else:
            self.canvas_scrollbar.place_forget()

        for i, file in enumerate(files):
            y   = top_pad + i * (item_h + gap)
            bx  = x_center - item_w // 2; bx2 = bx + item_w
            by  = y; by2 = y + item_h; cy = y + item_h // 2
            is_pdf = self.file_handler.is_pdf(file['filename'])
            ext    = file['filename'].rsplit('.', 1)[-1].lower() if '.' in file['filename'] else ''
            icon   = self.file_handler.get_file_icon(ext)
            fill, hover = self._item_bg_color(ext, is_pdf, col)

            item_tag  = f"fitem_{i}"
            item_rect = self.bg_canvas.create_rectangle(
                bx, by, bx2, by2, fill=fill, outline="#DAA520", width=1,
                tags=("folder_buttons", item_tag))
            self.bg_canvas.create_text(bx + 40, cy, text=icon,
                font=("Arial", 24), fill="white", tags=("folder_buttons", item_tag))

            max_chars = max(30, int((item_w - 240) / 8))
            disp_name = self._truncate(file['filename'], max_chars)
            self.bg_canvas.create_text(bx + 75, cy - 10, text=disp_name,
                font=("Arial", 13, "bold"), fill="white", anchor="w",
                tags=("folder_buttons", item_tag))

            try:
                size = file.get('file_size', 0)
                if size == 0 and os.path.exists(file.get('filepath', '')):
                    size = os.path.getsize(file['filepath'])
                size_fmt = self.format_file_size(size)
            except Exception:
                size_fmt = ""
            type_label = "🔒 PDF" if is_pdf else "💾 Fichier"
            self.bg_canvas.create_text(bx + 75, cy + 10,
                text=f"{size_fmt}  •  {type_label}",
                font=("Arial", 10), fill="#DDDDDD", anchor="w",
                tags=("folder_buttons", item_tag))

            btn_w = 130; btn_h2 = 34
            btn_bx = bx2 - btn_w - 14; btn_by = cy - btn_h2 // 2
            action_text = "👁️ Visualiser" if is_pdf else "📥 Télécharger"
            action_tag  = f"faction_{i}"

            action_rect = self.bg_canvas.create_rectangle(
                btn_bx, btn_by, btn_bx + btn_w, btn_by + btn_h2,
                fill="#B8860B", outline="#DAA520", width=1,
                tags=("folder_buttons", action_tag))
            self.bg_canvas.create_text(
                btn_bx + btn_w // 2, btn_by + btn_h2 // 2,
                text=action_text, font=("Arial", 11, "bold"),
                fill="white", anchor="center", tags=("folder_buttons", action_tag))

            self.bg_canvas.tag_bind(item_tag, '<Enter>',
                lambda e, rid=item_rect, hv=hover: self._simple_hover_on(rid, hv))
            self.bg_canvas.tag_bind(item_tag, '<Leave>',
                lambda e, rid=item_rect, fl=fill: self._simple_hover_off(rid, fl))
            self.bg_canvas.tag_bind(action_tag, '<Button-1>',
                lambda e, f=file, pdf=is_pdf:
                self.open_file_with_viewer(f) if pdf else self.download_file(f))
            self.bg_canvas.tag_bind(action_tag, '<Enter>',
                lambda e, rid=action_rect: self._simple_hover_on(rid, "#DAA520"))
            self.bg_canvas.tag_bind(action_tag, '<Leave>',
                lambda e, rid=action_rect: self._simple_hover_off(rid, "#B8860B"))

    def _draw_files_grid_on_canvas(self, files: list):
        w   = self._last_width  or 1400
        h   = self._last_height or 800
        rgb = self.panel_info.get('rgb', (108, 117, 125))
        col = self._rgb_to_hex(*rgb)

        cols = 4; gap = 20; top_pad = 90
        card_w = min(260, (w - 120 - gap * (cols - 1)) // cols)
        card_h = int(card_w * 1.25)

        rows        = (len(files) + cols - 1) // cols
        nb_first    = min(len(files), cols)
        total_row_w = nb_first * card_w + (nb_first - 1) * gap
        start_x     = ((w - total_row_w) // 2 if len(files) < cols
                       else (w - (cols * card_w + (cols - 1) * gap)) // 2)

        content_bottom = top_pad + rows * (card_h + gap) + 30
        scroll_h       = max(h, content_bottom)

        self._build_tiled_bg(scroll_h)
        self.bg_canvas.configure(scrollregion=(0, 0, w, scroll_h))
        self.bg_canvas.yview_moveto(0)

        if content_bottom > h:
            self.canvas_scrollbar.place(
                relx=1.0, x=-14, y=65, width=12, relheight=1, height=-65)
        else:
            self.canvas_scrollbar.place_forget()

        for i, file in enumerate(files):
            row   = i // cols; col_i = i % cols
            bx    = start_x + col_i * (card_w + gap)
            by    = top_pad  + row   * (card_h + gap)
            bx2   = bx + card_w; by2 = by + card_h; cx = bx + card_w // 2
            is_pdf = self.file_handler.is_pdf(file['filename'])
            ext    = file['filename'].rsplit('.', 1)[-1].lower() if '.' in file['filename'] else ''
            icon   = self.file_handler.get_file_icon(ext)
            fill, hover = self._item_bg_color(ext, is_pdf, col)

            card_tag  = f"fgcard_{i}"
            card_rect = self.bg_canvas.create_rectangle(
                bx, by, bx2, by2, fill=fill, outline="#DAA520", width=1,
                tags=("folder_buttons", card_tag))

            icon_size = max(24, min(40, int(card_h * 0.26)))
            self.bg_canvas.create_text(cx, by + int(card_h * 0.26), text=icon,
                font=("Arial", icon_size), fill="white", tags=("folder_buttons", card_tag))

            font_size = max(10, min(13, int(card_h * 0.10)))
            max_chars = max(10, int(card_w / (font_size * 0.60)))
            disp_name = self._truncate(file['filename'], max_chars)
            self.bg_canvas.create_text(cx, by + int(card_h * 0.54), text=disp_name,
                font=("Arial", font_size, "bold"), fill="white",
                anchor="center", justify="center", width=card_w - 14,
                tags=("folder_buttons", card_tag))

            try:
                size = file.get('file_size', 0)
                if size == 0 and os.path.exists(file.get('filepath', '')):
                    size = os.path.getsize(file['filepath'])
                size_fmt = self.format_file_size(size)
            except Exception:
                size_fmt = ""
            self.bg_canvas.create_text(cx, by + int(card_h * 0.68), text=size_fmt,
                font=("Arial", max(9, int(card_h * 0.08))),
                fill="#DDDDDD", anchor="center", tags=("folder_buttons", card_tag))

            abtn_w  = card_w - 24; abtn_h = max(28, int(card_h * 0.17))
            abtn_bx = bx + 12; abtn_by = by + card_h - abtn_h - 12
            action_text = "👁️ Voir" if is_pdf else "📥 Télécharger"
            action_tag  = f"fgaction_{i}"

            abtn_rect = self.bg_canvas.create_rectangle(
                abtn_bx, abtn_by, abtn_bx + abtn_w, abtn_by + abtn_h,
                fill="#B8860B", outline="#DAA520", width=1,
                tags=("folder_buttons", action_tag))
            self.bg_canvas.create_text(
                abtn_bx + abtn_w // 2, abtn_by + abtn_h // 2,
                text=action_text, font=("Arial", 11, "bold"),
                fill="white", anchor="center", tags=("folder_buttons", action_tag))

            self.bg_canvas.tag_bind(card_tag, '<Enter>',
                lambda e, rid=card_rect, hv=hover: self._simple_hover_on(rid, hv))
            self.bg_canvas.tag_bind(card_tag, '<Leave>',
                lambda e, rid=card_rect, fl=fill: self._simple_hover_off(rid, fl))
            self.bg_canvas.tag_bind(action_tag, '<Button-1>',
                lambda e, f=file, pdf=is_pdf:
                self.open_file_with_viewer(f) if pdf else self.download_file(f))
            self.bg_canvas.tag_bind(action_tag, '<Enter>',
                lambda e, rid=abtn_rect: self._simple_hover_on(rid, "#DAA520"))
            self.bg_canvas.tag_bind(action_tag, '<Leave>',
                lambda e, rid=abtn_rect: self._simple_hover_off(rid, "#B8860B"))

    # ══════════════════════════════════════════════════════════════
    # 12. ÉTATS VIDE / ERREUR
    # ══════════════════════════════════════════════════════════════

    def _draw_empty_on_canvas(self):
        w = self._last_width or 1400; h = self._last_height or 800
        self.bg_canvas.create_text(w // 2, h // 2 - 30,
            text=self.panel_info['icon'], font=("Arial", 72),
            fill="white", tags="folder_buttons")
        self.bg_canvas.create_text(w // 2, h // 2 + 50,
            text=f"Aucun contenu dans {self.panel_info['name']}",
            font=("Arial", 22, "bold"), fill="gray70", tags="folder_buttons")
        self.bg_canvas.create_text(w // 2, h // 2 + 90,
            text="Connectez-vous en admin pour ajouter des fichiers",
            font=("Arial", 14), fill="gray60", tags="folder_buttons")

    def _draw_error_on_canvas(self, error_message: str):
        w = self._last_width or 1400; h = self._last_height or 800
        self.bg_canvas.create_text(w // 2, h // 2 - 40,
            text="❌", font=("Arial", 72), tags="folder_buttons")
        self.bg_canvas.create_text(w // 2, h // 2 + 40,
            text="Erreur de chargement",
            font=("Arial", 22, "bold"), fill="#e04555", tags="folder_buttons")
        self.bg_canvas.create_text(w // 2, h // 2 + 80,
            text=error_message[:120], font=("Arial", 12),
            fill="gray60", tags="folder_buttons")

    # ══════════════════════════════════════════════════════════════
    # 13. ACTIONS FICHIERS
    # ══════════════════════════════════════════════════════════════

    def download_file(self, file: dict):
        if not os.path.exists(file['filepath']):
            messagebox.showerror("Erreur", "❌ Le fichier n'existe plus")
            return
        success = self.file_handler.download_file(file['filepath'], file['filename'])
        if success and self.notification_manager:
            try:
                self.notification_manager.show_app_notification(
                    "📥 Téléchargement", f"'{file['filename']}' téléchargé")
            except Exception:
                pass

    def open_file_with_viewer(self, file: dict):
        if not os.path.exists(file['filepath']):
            messagebox.showerror("Erreur", "❌ Le fichier n'existe plus")
            return
        extension = file['filename'].rsplit('.', 1)[-1].lower() if '.' in file['filename'] else ''
        if self.notification_manager:
            try:
                self.notification_manager.show_app_notification(
                    "📂 Ouverture", f"Ouverture de '{file['filename']}'")
            except Exception:
                pass
        if extension == 'pdf':
            try:
                from .pdf_viewer import PDFViewer
                pdf_window = ctk.CTkToplevel(self.winfo_toplevel())
                PDFViewer(pdf_window, file['filepath'], file['filename'])
            except ImportError:
                messagebox.showerror("Erreur", "❌ PyMuPDF requis\npip install PyMuPDF")
            except Exception as e:
                messagebox.showerror("Erreur", f"❌ Impossible d'ouvrir:\n{e}")
        else:
            self.download_file(file)

    # ══════════════════════════════════════════════════════════════
    # 14. UTILITAIRES
    # ══════════════════════════════════════════════════════════════

    @staticmethod
    def format_file_size(size: int) -> str:
        if size == 0:
            return "0 B"
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024.0:
                return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} TB"
