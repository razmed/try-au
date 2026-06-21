import customtkinter as ctk
from tkinter import Canvas
import os
from typing import Callable
from PIL import Image, ImageTk, ImageEnhance, ImageDraw

class HomeWindow(ctk.CTkFrame):
    """Interface d'accueil avec 4 boutons principaux sur image de fond"""
    
    def __init__(self, parent, db, file_handler, on_panel_select: Callable, on_entete_click: Callable):
        super().__init__(parent, fg_color="#1a1a1a")
        
        self.db = db
        self.file_handler = file_handler
        self.on_panel_select = on_panel_select
        self.on_entete_click = on_entete_click
        
        # Variables pour l'image et les widgets
        self.bg_photo = None
        self.bg_canvas = None
        self.buttons = []
        self.button_images = []
        
        # Variables pour gérer le redimensionnement
        self._resize_job = None
        self._last_width = 0
        self._last_height = 0
        
        # Créer l'interface
        self.create_widgets()
    
    def create_widgets(self):
        """Créer l'interface complète"""
        
        # === CRÉER LE CANVAS PRINCIPAL (FULLSCREEN) ===
        self.bg_canvas = Canvas(
            self,
            highlightthickness=0,
            bg='#1a1a1a',
            bd=0
        )
        # Place pour couvrir 100% de l'espace
        self.bg_canvas.place(x=0, y=0, relwidth=1, relheight=1)
        
        # Lier l'événement de configuration du CANVAS (pas de la frame)
        self.bg_canvas.bind('<Configure>', self.on_canvas_resize)
        
        # Charger l'image après un court délai
        self.after(50, self.load_and_display_background)
    
    def on_canvas_resize(self, event):
        """Appelé quand le canvas change de taille"""
        # Obtenir les nouvelles dimensions
        new_width = event.width
        new_height = event.height
        
        # Vérifier si la taille a vraiment changé (éviter les événements répétés)
        if (new_width != self._last_width or new_height != self._last_height) and new_width > 1 and new_height > 1:
            self._last_width = new_width
            self._last_height = new_height
            
            # Annuler le job précédent s'il existe
            if self._resize_job is not None:
                self.after_cancel(self._resize_job)
            
            # Planifier le rechargement après un court délai (200ms au lieu de 500ms)
            self._resize_job = self.after(200, self.reload_for_size, new_width, new_height)
    
    def reload_for_size(self, width: int, height: int):
        """Recharger l'interface pour une taille donnée"""
        self._resize_job = None
        self.load_and_display_background()
    
    def load_and_display_background(self):
        """Charger l'image et créer tous les widgets par-dessus"""
        try:
            # Vérifier l'existence du fichier
            if not os.path.exists("background.png"):
                print(f"❌ background.png non trouvé")
                return
            
            # Forcer la mise à jour pour obtenir les dimensions réelles
            self.update_idletasks()
            
            # Obtenir les dimensions du canvas
            width = self.bg_canvas.winfo_width()
            height = self.bg_canvas.winfo_height()
            
            # Utiliser les dernières dimensions connues si disponibles
            if width <= 1 and self._last_width > 0:
                width = self._last_width
            if height <= 1 and self._last_height > 0:
                height = self._last_height
            
            # Si toujours invalide, utiliser la taille de la frame
            if width <= 1:
                width = self.winfo_width()
            if height <= 1:
                height = self.winfo_height()
            
            # Si encore invalide, utiliser une taille par défaut
            if width <= 1 or height <= 1:
                width = 1400
                height = 800
            
            # Sauvegarder les dimensions
            self._last_width = width
            self._last_height = height
            
            print(f"📐 Redimensionnement: {width}x{height}")
            
            # Charger l'image
            bg_image = Image.open("background.png")
            
            # Redimensionner pour remplir EXACTEMENT la fenêtre
            bg_image = bg_image.resize((width, height), Image.Resampling.LANCZOS)
            
            # Assombrir légèrement
            enhancer = ImageEnhance.Brightness(bg_image)
            bg_image = enhancer.enhance(0.70)
            
            # Convertir en PhotoImage
            self.bg_photo = ImageTk.PhotoImage(bg_image)
            
            # Effacer tout le canvas
            self.bg_canvas.delete("all")
            
            # Nettoyer les anciennes références
            self.button_images.clear()
            self.buttons.clear()
            
            # Ajouter l'image fullscreen
            self.bg_canvas.create_image(
                0, 0,
                image=self.bg_photo,
                anchor='nw',
                tags='background'
            )
            
            # Créer tous les éléments par-dessus
            self.create_overlay_widgets(width, height)
            
            print("✅ Interface rechargée avec succès!")
            
        except Exception as e:
            print(f"❌ ERREUR lors du chargement: {e}")
            import traceback
            traceback.print_exc()
    
    def create_overlay_widgets(self, width: int, height: int):
        """Créer tous les widgets par-dessus l'image avec positions calculées"""
        
        # Calculer les tailles de police adaptatives
        title_font_size = max(28, min(42, int(width * 0.024)))
        subtitle_font_size = max(14, min(20, int(width * 0.011)))
        footer_font_size = max(12, min(14, int(width * 0.008)))
        button_text_size = max(14, min(18, int(width * 0.010)))
        icon_size = max(50, min(70, int(width * 0.040)))
        
        # Calculer les tailles de boutons adaptatives
        btn_width = max(200, min(280, int(width * 0.16)))
        btn_height = max(140, min(180, int(height * 0.19)))
        
        # === 1. TITRE PRINCIPAL ===
        title_x = width // 2
        title_y = int(height * 0.15)
        
        self.bg_canvas.create_text(
            title_x, title_y,
            text="interface employés SNTP",
            font=("Arial", title_font_size, "bold"),
            fill="#D9D9D9",
            tags="title"
        )
        
        # === 2. SOUS-TITRE ===
        subtitle_y = int(height * 0.21)
        
        self.bg_canvas.create_text(
            title_x, subtitle_y,
            text="Société Nationale des Travaux Publics",
            font=("Arial", subtitle_font_size),
            fill="white",
            tags="subtitle"
        )
        
        # === 3. BOUTONS SEMI-TRANSPARENTS ===
        
        # Positions relatives (adaptées à toutes les tailles)
        positions = [
            (0.35, 0.42, "Certification", "📜", (40, 167, 69), lambda: self.on_panel_select('certification')),
            (0.65, 0.42, "En-tête", "📋", (37, 99, 168), self.on_entete_click),
            (0.35, 0.67, "Interface Employés", "👥", (23, 162, 184), lambda: self.on_panel_select('interface_emp')),
            (0.65, 0.67, "Autre", "📦", (108, 117, 125), lambda: self.on_panel_select('autre'))
        ]
        
        for relx, rely, text, icon, rgb_color, command in positions:
            btn_x = int(width * relx)
            btn_y = int(height * rely)
            
            button = self.create_glass_button(
                btn_x, btn_y,
                btn_width, btn_height,
                text, icon,
                rgb_color,
                command,
                button_text_size,
                icon_size
            )
            self.buttons.append(button)
        
       
    
    def create_glass_button(self, x: int, y: int, width: int, height: int,
                           text: str, icon: str, rgb_color: tuple, command: Callable,
                           text_size: int = 18, icon_size: int = 70):
        """Créer un bouton avec vraie transparence (effet glassmorphism)"""
        
        # Créer une image RGBA pour le bouton
        button_img = Image.new('RGBA', (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(button_img)
        
        # Fond semi-transparent (85% opacité)
        r, g, b = rgb_color
        fill_color = (r, g, b, 217)
        
        # Calculer le rayon proportionnel
        radius = min(20, int(min(width, height) * 0.11))
        
        # Dessiner rectangle arrondi
        draw.rounded_rectangle(
            [(0, 0), (width, height)],
            radius=radius,
            fill=fill_color,
            outline=(255, 255, 255, 102),
            width=2
        )
        
        # Convertir en PhotoImage
        button_photo = ImageTk.PhotoImage(button_img)
        self.button_images.append(button_photo)
        
        # Positionner sur le canvas
        btn_id = self.bg_canvas.create_image(
            x, y,
            image=button_photo,
            anchor='center',
            tags=("button", f"button_{id(command)}")
        )
        
        # Ajouter icône
        icon_y = y - height // 6
        icon_id = self.bg_canvas.create_text(
            x, icon_y,
            text=icon,
            font=("Arial", icon_size),
            fill="white",
            tags=("button_content", f"button_{id(command)}")
        )
        
        # Ajouter texte
        text_y = y + height // 5
        text_id = self.bg_canvas.create_text(
            x, text_y,
            text=text,
            font=("Arial", text_size, "bold"),
            fill="white",
            tags=("button_content", f"button_{id(command)}")
        )
        
        # Stocker les infos du bouton
        button_info = {
            'btn_id': btn_id,
            'icon_id': icon_id,
            'text_id': text_id,
            'command': command,
            'x': x,
            'y': y,
            'width': width,
            'height': height,
            'rgb_color': rgb_color,
            'radius': radius,
            'tag': f"button_{id(command)}"
        }
        
        # Événements de clic et hover
        self.bg_canvas.tag_bind(f"button_{id(command)}", '<Button-1>', 
                               lambda e: command())
        self.bg_canvas.tag_bind(f"button_{id(command)}", '<Enter>', 
                               lambda e, b=button_info: self.on_glass_enter(b))
        self.bg_canvas.tag_bind(f"button_{id(command)}", '<Leave>', 
                               lambda e, b=button_info: self.on_glass_leave(b))
        
        return button_info
    
    def on_glass_enter(self, button_info):
        """Effet hover - éclaircir le bouton et ajouter bordure dorée"""
        
        width = button_info['width']
        height = button_info['height']
        radius = button_info['radius']
        
        # Créer nouvelle image pour le hover
        button_img = Image.new('RGBA', (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(button_img)
        
        # Couleur plus claire (15% plus lumineux)
        r, g, b = button_info['rgb_color']
        r = min(255, int(r * 1.15))
        g = min(255, int(g * 1.15))
        b = min(255, int(b * 1.15))
        fill_color = (r, g, b, 230)
        
        # Dessiner avec bordure dorée
        draw.rounded_rectangle(
            [(0, 0), (width, height)],
            radius=radius,
            fill=fill_color,
            outline=(255, 215, 0, 255),
            width=3
        )
        
        # Convertir et appliquer
        button_photo = ImageTk.PhotoImage(button_img)
        self.button_images.append(button_photo)
        
        self.bg_canvas.itemconfig(button_info['btn_id'], image=button_photo)
        self.configure(cursor="hand2")
    
    def on_glass_leave(self, button_info):
        """Retirer l'effet hover - restaurer l'état original"""
        
        width = button_info['width']
        height = button_info['height']
        radius = button_info['radius']
        
        # Recréer le bouton original
        button_img = Image.new('RGBA', (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(button_img)
        
        r, g, b = button_info['rgb_color']
        fill_color = (r, g, b, 217)
        
        # Dessiner avec bordure blanche subtile
        draw.rounded_rectangle(
            [(0, 0), (width, height)],
            radius=radius,
            fill=fill_color,
            outline=(255, 255, 255, 102),
            width=2
        )
        
        # Convertir et appliquer
        button_photo = ImageTk.PhotoImage(button_img)
        self.button_images.append(button_photo)
        
        self.bg_canvas.itemconfig(button_info['btn_id'], image=button_photo)
        self.configure(cursor="")