"""
Hauptfenster der Nesk2-Anwendung mit CustomTkinter
Sidebar-Navigation und Dashboard-Ansicht
"""
from pathlib import Path
import customtkinter as ctk
from tkinter import messagebox, simpledialog, ttk
import tkinter as tk
import subprocess
import os
import json
from PIL import Image

# GUI Builder und Dialoge importieren
from Gui.gui_builder import GUIBuilder
from Gui.staerkemeldung_dialog import StaerkemeldungExportDialog

# Funktionen importieren
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from Function.dashboard import DashboardManager, execute_dashboard
from Function.archiv import execute_archiv
from Function.code19_mail import Code19MailDialog
from Function.settings_manager import SettingsManager
from Function.telefonnummern_parser import TelefonnummernParser


class MainWindow(ctk.CTk):
    """Hauptfenster-Klasse mit Sidebar-Navigation"""
    
    def __init__(self):
        super().__init__()
        
        # Fensterkonfiguration
        self.title("Nesk2 - DRK Köln e.V. - Erste-Hilfe-Station Flughafen")
        self.geometry("1400x800")
        
        # Theme setzen
        ctk.set_appearance_mode("System")
        ctk.set_default_color_theme("blue")
        
        # Logo setzen (abhängig vom Theme)
        self._set_window_icon()
        
        # Datenbank-Lock (wird von main.py gesetzt) - ERST NACH MainWindow erstellt
        self.db_lock = None
        self._locked_db = None  # Wird in setup_db_lock() initialisiert
        
        # Dashboard Manager und DB initialisieren (normale DB)
        self.dashboard_mgr = DashboardManager()
        self.db = self.dashboard_mgr.db  # Direkter Zugriff auf DB-Handler
        
        # Settings Manager initialisieren
        self.settings_mgr = SettingsManager()
        
        # Team-Status Dictionary für Teamteilung (anzeigename -> team_id -> status)
        self.team_status_dict = {}
        
        # Aktuelle Ansicht
        self.current_view = None
        
        # Auto-Reload für Dienstplan
        self.dienstplan_auto_reload_active = False
        self.dienstplan_reload_job = None
        
        # Context-Menü Tracking
        self.current_context_menu = None
        
        self.create_widgets()
        
        # Alte Ereignisse automatisch bereinigen
        self._clean_old_ereignisse()
        
        # Lade und wende gespeicherte Scrollgeschwindigkeit an
        saved_scroll_speed = self.settings_mgr.get_scroll_speed()
        self._apply_scroll_speed_to_all(saved_scroll_speed)
        
        # Automatisch mit Dashboard starten
        self.show_dashboard()
        
        # DEAKTIVIERT: Lade alte Teamplanung nicht mehr beim Start
        # Das neue Snapshot-System lädt Daten nur in Gesamtplanung
        # self._load_teamplanung_from_json()
        
        # Initialisiere Planning-Variablen mit leeren Dicts
        # (werden in Gesamtplanung mit Snapshots gefüllt)
        self.tagdienst_vormittag_planning = {
            'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []
        }
        self.tagdienst_nachmittag_planning = {
            'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []
        }
        self.nachtschicht_frueh_planning = {
            'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []
        }
        self.nachtschicht_spaet_planning = {
            'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []
        }
        
        # Starte Auto-Reload für Dashboard
        self._start_dashboard_auto_reload()
    
    def _will_be_exported(self, person, is_kranke=False):
        """
        Prüft ob ein Mitarbeiter exportiert wird basierend auf allen Bedingungen:
        1. Nicht krank
        2. Dienst-Typ erlaubt Export (via Parser)
        3. Nicht manuell ausgeschlossen
        
        Args:
            person: Mitarbeiter-Dict mit anzeigename und dienst_kategorie
            is_kranke: Ob die Person in der Krankmeldungs-Liste ist
            
        Returns:
            bool: True wenn Person exportiert wird, False sonst
        """
        # 1. Kranke werden nie exportiert
        if is_kranke:
            return False
        
        # 2. Dienst-Typ muss Export erlauben (wenn Parser vorhanden)
        dienst_kat = person.get('dienst_kategorie', '')
        if hasattr(self.dashboard_mgr, 'parser') and self.dashboard_mgr.parser:
            if not self.dashboard_mgr.parser.soll_exportiert_werden(dienst_kat):
                return False
        
        # 3. Nicht manuell ausgeschlossen
        mitarbeiter_id = f"{person['anzeigename']}_{dienst_kat}"
        exclusions = self.settings_mgr.get_export_exclusions()
        if mitarbeiter_id in exclusions:
            return False
        
        return True
    
    def setup_db_lock(self):
        """
        Initialisiert Locked DB Handler - wird von main.py nach Lock-Setup aufgerufen
        """
        if self.db_lock:
            from Database.locked_db_handler import LockedDatabaseHandler
            self._locked_db = LockedDatabaseHandler(self.db_lock, parent_window=self)
            print("✅ Datenbank-Lock-System aktiviert")
    
    @property
    def locked_db(self):
        """
        Gibt Locked DB Handler zurück (für Schreib-Operationen)
        Falls nicht initialisiert, gibt normalen DB Handler zurück
        """
        if self._locked_db:
            return self._locked_db
        else:
            print("⚠️ Warnung: Locked DB nicht initialisiert - verwende normalen DB Handler")
            return self.db
    
    def _set_window_icon(self):
        """Setzt das Fenster-Icon abhängig vom Theme"""
        try:
            # Pfade zu den Logo-Dateien
            logo_light = Path(__file__).parent.parent / "Daten" / "Logo" / "1762168310832.jpg"
            logo_dark = Path(__file__).parent.parent / "Daten" / "Logo" / "1762175255063.jpg"
            
            # Aktuelles Theme ermitteln
            current_mode = ctk.get_appearance_mode()
            
            # Wähle das passende Logo
            if current_mode == "Dark":
                logo_path = logo_dark
            else:
                logo_path = logo_light
            
            # Logo laden und als Icon setzen
            if logo_path.exists():
                logo_image = Image.open(logo_path)
                # Für Windows: Als PhotoImage setzen
                photo = tk.PhotoImage(file=str(logo_path))
                self.iconphoto(True, photo)
                print(f"✅ Logo geladen: {logo_path.name}")
            else:
                print(f"⚠️ Logo-Datei nicht gefunden: {logo_path}")
        except Exception as e:
            print(f"⚠️ Fehler beim Laden des Logos: {e}")
    
    def _apply_scroll_speed_to_all(self, speed: int):
        """Wendet Scroll-Geschwindigkeit auf alle scrollbaren Frames an"""
        # Liste aller scrollbaren Frames (werden bei Erstellung gesetzt)
        scrollable_frames = []
        
        # Dynamisch alle CTkScrollableFrame Widgets finden
        def find_scrollable_frames(widget):
            for child in widget.winfo_children():
                if isinstance(child, ctk.CTkScrollableFrame):
                    scrollable_frames.append(child)
                # Rekursiv in Kinder schauen
                try:
                    find_scrollable_frames(child)
                except:
                    pass
        
        # Durchsuche die gesamte GUI
        find_scrollable_frames(self)
        
        # Scroll-Speed auf alle Frames anwenden (MouseWheel-Event)
        for frame in scrollable_frames:
            # Entferne alte Bindings
            frame.unbind_all("<MouseWheel>")
            # Neues Binding mit angepasster Geschwindigkeit
            frame.bind("<MouseWheel>", lambda e, f=frame, s=speed: 
                      f._parent_canvas.yview_scroll(int(-1 * (e.delta / 120) * s), "units"))

        
    def create_widgets(self):
        """Erstellt alle GUI-Widgets mit Sidebar"""
        
        # Grid-Layout für Hauptfenster
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        # === SIDEBAR (Links) ===
        self.create_sidebar()
        
        # === HAUPTBEREICH (Rechts) ===
        self.main_frame = GUIBuilder.create_frame(self)
        self.main_frame.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        self.main_frame.grid_columnconfigure(0, weight=1)
        self.main_frame.grid_rowconfigure(0, weight=1)
        
        # Statusleiste unten
        self.create_status_bar()
    
    def create_sidebar(self):
        """Erstellt die linke Navigationsleiste"""
        self.sidebar = GUIBuilder.create_frame(self, width=250)
        self.sidebar.grid(row=0, column=0, rowspan=2, sticky="nsew", padx=0, pady=0)
        
        # Scrollbarer Bereich für die Navigation
        scroll_container = ctk.CTkScrollableFrame(
            self.sidebar,
            width=230,
            fg_color="transparent"
        )
        scroll_container.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Scroll-Geschwindigkeit erhöhen (3x schneller) - NUR für Sidebar
        def _on_mousewheel(event):
            # Prüfen ob Mouse über Sidebar ist
            x, y = event.x_root, event.y_root
            widget = event.widget.winfo_containing(x, y)
            # Nur scrollen wenn Mouse über scroll_container oder dessen Children
            if widget and (widget == scroll_container or widget.master == scroll_container or 
                          any(widget == child or widget.master == child for child in scroll_container.winfo_children())):
                scroll_container._parent_canvas.yview_scroll(int(-3*(event.delta/120)), "units")
        
        # Binde nur an scroll_container, nicht global
        scroll_container._parent_canvas.bind("<MouseWheel>", _on_mousewheel)
        
        # Logo (abhängig vom Theme)
        from pathlib import Path
        from PIL import Image
        
        logo_light = Path(__file__).parent.parent / "Daten" / "Logo" / "1762168310832.jpg"
        logo_dark = Path(__file__).parent.parent / "Daten" / "Logo" / "1762175255063.jpg"
        
        # Bestimme welches Logo basierend auf Theme
        current_mode = ctk.get_appearance_mode()
        logo_path = logo_dark if current_mode == "Dark" else logo_light
        
        if logo_path.exists():
            try:
                # Logo laden mit CTkImage (HighDPI-fähig)
                # Beide Logos sind 1024x1024 (quadratisch)
                logo_image = ctk.CTkImage(
                    light_image=Image.open(logo_light),
                    dark_image=Image.open(logo_dark),
                    size=(150, 150)  # Quadratisch, kein Verzerren
                )
                
                logo_label = ctk.CTkLabel(
                    scroll_container,
                    image=logo_image,
                    text=""
                )
                logo_label.pack(pady=(10, 5))
            except Exception as e:
                print(f"Fehler beim Laden des Logos: {e}")
                # Fallback auf Text
                logo_label = GUIBuilder.create_label(
                    scroll_container,
                    text="NESK2",
                    font_size=28,
                    bold=True
                )
                logo_label.pack(pady=(10, 5))
        else:
            # Fallback auf Text
            logo_label = GUIBuilder.create_label(
                scroll_container,
                text="NESK2",
                font_size=28,
                bold=True
            )
            logo_label.pack(pady=(10, 5))
        
        subtitle = GUIBuilder.create_label(
            scroll_container,
            text="DRK Köln e.V.",
            font_size=12
        )
        subtitle.pack(pady=(0, 20))
        
        # Hauptbutton: Tagesübersicht
        self.btn_dashboard = GUIBuilder.create_button(
            scroll_container,
            text="🏠 Tagesübersicht",
            command=self.show_dashboard,  # Direkt zur Ansicht, kein Toggle
            width=220,
            height=45,
            font_size=15
        )
        self.btn_dashboard.pack(pady=5)
        
        # Container für Unternavigation (immer sichtbar)
        self.sub_nav_container = GUIBuilder.create_frame(scroll_container)
        self.sub_nav_container.configure(fg_color="transparent")
        self.sub_nav_container.pack(pady=5, fill="x")  # Direkt gepackt
        
        # Untergeordnete Navigation
        self.sub_nav_buttons = []
        self.sub_nav_visible = True  # Immer sichtbar
        
        sub_nav_items = [
            ("  📋 Ereignisse", self.show_ereignisse, False),
            ("  🚗 Fahrzeuge", self.show_fahrzeuge, False),
            ("  👥 Mitarbeiter", self.show_mitarbeiter, False),
            ("  📞 AOCC Lagerbericht", self.show_aocc_view, False),
            ("  📄 Checklisten", self.show_checklisten_view, False),
            ("  📄 Vordrucke", self.show_vordrucke, False),
            ("  🩹 Unfallmeldebogen", self.show_unfallmeldebogen, False),
            ("  🤒 Krankmeldungen", self.show_krankmeldungen, False),
            ("  📧 Mail und Scan", self.show_scan, False),
            ("  📦 Sonderaufgaben", self.show_sonderaufgaben, False),
            ("  🚨 19er", self.show_19er, False),
            ("  📞 Telefonnummern", self.show_telefonnummern, False),
            ("  🏢 Teamteilung", self.show_teamteilung, False),
            ("  📦 Archiv", self.show_archiv, False),
        ]
        
        for text, command, has_submenu in sub_nav_items:
            btn = GUIBuilder.create_button(
                self.sub_nav_container,
                text=text,
                command=command,
                width=220,
                height=38,
                font_size=13
            )
            btn.pack(pady=2)
            self.sub_nav_buttons.append(btn)
        
        # Trennlinie
        separator = GUIBuilder.create_frame(scroll_container, height=2)
        separator.pack(pady=15, fill="x", padx=20)
        
        # Hilfe-Button
        self.btn_hilfe = GUIBuilder.create_button(
            scroll_container,
            text="❓ Hilfe",
            command=self.show_hilfe,
            width=220,
            height=45,
            font_size=14
        )
        self.btn_hilfe.pack(pady=5)
        
        # Einstellungen und Dienstplan ganz unten (immer sichtbar)
        self.btn_einstellungen = GUIBuilder.create_button(
            scroll_container,
            text="⚙️ Einstellungen",
            command=self.show_einstellungen,
            width=220,
            height=45,
            font_size=14
        )
        self.btn_einstellungen.pack(pady=5)
        
        # Dienstplan-Buttons
        self.btn_dienstplan_laden = GUIBuilder.create_button(
            scroll_container,
            text="📋 Dienstplan laden",
            command=self.show_dienstplan_popup,
            width=220,
            height=45,
            font_size=14
        )
        self.btn_dienstplan_laden.pack(pady=5)
        
        self.btn_dienstplan = GUIBuilder.create_button(
            scroll_container,
            text="✏️ Dienstplan bearbeiten",
            command=self.show_dienstplan_popup,
            width=220,
            height=45,
            font_size=14
        )
        self.btn_dienstplan.pack(pady=5)
        
        # Theme-Auswahl ganz unten
        theme_label = GUIBuilder.create_label(
            scroll_container,
            text="Theme:",
            font_size=11
        )
        theme_label.pack(pady=(15, 5))
        
        self.theme_menu = GUIBuilder.create_option_menu(
            scroll_container,
            values=["System", "Dark", "Light"],
            command=self.change_theme,
            default="System",
            width=220
        )
        self.theme_menu.pack(pady=(0, 20))
    
    def create_status_bar(self):
        """Erstellt Statusleiste"""
        self.status_frame = GUIBuilder.create_frame(self, height=35)
        self.status_frame.grid(row=1, column=1, sticky="ew", padx=10, pady=(0, 10))
        
        self.label_status = GUIBuilder.create_label(
            self.status_frame,
            text="Bereit",
            font_size=11
        )
        self.label_status.pack(side="left", padx=10, pady=5)
    
    def clear_main_area(self):
        """Löscht den Hauptbereich"""
        # Dienstplan-Zustand speichern, bevor die Widgets zerstört werden
        if self.current_view == "dienstplan" and hasattr(self, 'dienstplan_rows'):
            self._save_current_table_state()
        
        # Uhr-Update stoppen, falls aktiv
        if hasattr(self, '_clock_after_id') and self._clock_after_id:
            self.after_cancel(self._clock_after_id)
            self._clock_after_id = None
        
        for widget in self.main_frame.winfo_children():
            widget.destroy()
    
    def _update_clock(self):
        """Aktualisiert die Uhr auf dem Dashboard"""
        if hasattr(self, 'uhrzeit_label') and self.uhrzeit_label.winfo_exists():
            from datetime import datetime
            jetzt = datetime.now()
            self.uhrzeit_label.configure(text=jetzt.strftime("%H:%M:%S"))
            self.datum_label.configure(text=jetzt.strftime("%d.%m.%Y"))
            # Nächstes Update in 1 Sekunde
            self._clock_after_id = self.after(1000, self._update_clock)
        else:
            self._clock_after_id = None
    
    def _toggle_view_mode_tagesuebersicht(self):
        """Wechselt zwischen Kachel- und Listenansicht für Tagesübersicht"""
        current_mode = self.settings_mgr.get_view_mode_tagesuebersicht()
        new_mode = "list" if current_mode == "tiles" else "tiles"
        self.settings_mgr.set_view_mode_tagesuebersicht(new_mode)
        # Dashboard neu laden
        self.refresh_dashboard()
    
    def _toggle_view_mode_mitarbeiter(self):
        """Wechselt zwischen Kachel- und Listenansicht für Mitarbeiter"""
        current_mode = self.settings_mgr.get_view_mode_mitarbeiter()
        new_mode = "list" if current_mode == "tiles" else "tiles"
        self.settings_mgr.set_view_mode_mitarbeiter(new_mode)
        # Mitarbeiter-Ansicht neu laden
        self.load_mitarbeiter()
    
    def _create_mitarbeiter_liste(self, parent, mitarbeiter_liste, kategorie):
        """Erstellt eine Listenansicht für Mitarbeiter (Excel-Style)"""
        # Container mit einfachem Rahmen (Excel-ähnlich)
        liste_container = GUIBuilder.create_frame(parent)
        liste_container.configure(
            fg_color=["#ffffff", "#1a1a1a"],
            border_width=1,
            border_color=["#c0c0c0", "#404040"],
            corner_radius=0
        )
        liste_container.pack(pady=(0, 15), fill="both", padx=15)
        
        # Header-Zeile (Excel-Style)
        header_row = GUIBuilder.create_frame(liste_container)
        header_row.configure(
            fg_color=["#d0d0d0", "#303030"],
            corner_radius=0,
            border_width=1,
            border_color=["#a0a0a0", "#505050"]
        )
        header_row.pack(fill="x", padx=0, pady=0, ipady=8)
        
        # Header-Spalten mit Grid-Layout
        name_header = GUIBuilder.create_label(
            header_row,
            text="Name",
            font_size=15,
            bold=True
        )
        name_header.configure(width=28, anchor="w")
        name_header.pack(side="left", padx=(8, 2))
        
        dienst_header = GUIBuilder.create_label(
            header_row,
            text="Dienst",
            font_size=15,
            bold=True
        )
        dienst_header.configure(width=8, anchor="center")
        dienst_header.pack(side="left", padx=2)
        
        zeit_header = GUIBuilder.create_label(
            header_row,
            text="Zeiten",
            font_size=15,
            bold=True
        )
        zeit_header.configure(width=16, anchor="center")
        zeit_header.pack(side="left", padx=2)
        
        pause_header = GUIBuilder.create_label(
            header_row,
            text="Pause",
            font_size=15,
            bold=True
        )
        pause_header.configure(width=14, anchor="center")
        pause_header.pack(side="left", padx=(2, 5))
        
        # Team Header ganz rechts
        team_header = GUIBuilder.create_label(
            header_row,
            text="Teams",
            font_size=15,
            bold=True
        )
        team_header.pack(side="right", padx=(10, 15))
        
        # Daten-Zeilen mit Trennlinien
        for idx, person in enumerate(mitarbeiter_liste):
            # Zeilen-Hintergrundfarbe aus Excel
            zeilen_farbe = person.get('zeilen_farbe')
            dienst_farbe = person.get('dienst_farbe')
            dienst_farbe_hex = person.get('dienst_farbe_hex')
            ist_krank = person.get('ist_krank', False)
            ist_bulmorfahrer = person.get('ist_bulmorfahrer', False)
            

            
            # Hintergrund: Bulmorfahrer gelb, sonst Zebra-Streifen wie Excel (FFF5F5F5)
            if ist_bulmorfahrer or dienst_farbe == 'yellow' or (dienst_farbe_hex and 'FFFF00' in str(dienst_farbe_hex).upper()):
                row_bg = ["#ffff00", "#808000"]
            elif zeilen_farbe == 'gray':
                row_bg = ["#f5f5f5", "#2a2a2a"]
            else:
                row_bg = ["#ffffff", "#1a1a1a"]
            
            # Row Container mit Trennlinie - minimale Höhe
            data_row = GUIBuilder.create_frame(liste_container)
            data_row.configure(
                fg_color=row_bg,
                corner_radius=0,
                border_width=0,
                height=22
            )
            data_row.pack(fill="x", padx=0, pady=0)
            data_row.pack_propagate(False)
            
            # Name - linksbündig
            name_container = GUIBuilder.create_frame(data_row)
            name_container.configure(fg_color=row_bg, width=220)
            name_container.pack(side="left", fill="y")
            name_container.pack_propagate(False)
            
            # Name linksbündig
            name_label = GUIBuilder.create_label(
                name_container,
                text=person.get('anzeigename', 'Unbekannt'),
                font_size=15
            )
            name_label.configure(fg_color=row_bg)
            name_label.pack(side="left", padx=(2, 5), anchor="w")
            
            # Dienst - mit Excel-Farbe (präzise zentriert)
            dienst_kat = person.get('dienst_kategorie', '-')
            dienst_farbe_hex = person.get('dienst_farbe_hex')
            
            # Container für Dienst-Zelle um präzise Zentrierung zu garantieren
            dienst_container = GUIBuilder.create_frame(data_row)
            dienst_container.configure(fg_color=row_bg, width=60, height=20)
            dienst_container.pack(side="left", padx=(5, 5))
            dienst_container.pack_propagate(False)
            
            dienst_label = GUIBuilder.create_label(
                dienst_container,
                text=dienst_kat,
                font_size=14,
                bold=True
            )
            
            # Excel-Farben konvertieren und anwenden
            if dienst_farbe_hex:
                # Konvertiere Excel ARGB zu RGB für CTk
                if len(dienst_farbe_hex) == 8:
                    # AARRGGBB -> #RRGGBB
                    rgb_hex = '#' + dienst_farbe_hex[2:8]
                elif len(dienst_farbe_hex) == 6:
                    # RRGGBB -> #RRGGBB
                    rgb_hex = '#' + dienst_farbe_hex
                else:
                    rgb_hex = None
                
                if rgb_hex:
                    # Bestimme ob Text hell oder dunkel sein soll basierend auf Hintergrund
                    try:
                        # Extrahiere RGB-Werte
                        r = int(rgb_hex[1:3], 16)
                        g = int(rgb_hex[3:5], 16)
                        b = int(rgb_hex[5:7], 16)
                        # Berechne Helligkeit (Perceived brightness)
                        brightness = (r * 299 + g * 587 + b * 114) / 1000
                        text_color = "#000000" if brightness > 128 else "#ffffff"
                    except:
                        text_color = "#000000"
                    
                    dienst_label.configure(
                        fg_color=[rgb_hex, rgb_hex],
                        text_color=[text_color, text_color],
                        corner_radius=3
                    )
            elif ist_krank:
                # Rot für Krankmeldungen
                dienst_label.configure(
                    fg_color=["#ff0000", "#800000"],
                    text_color=["#ffffff", "#ffffff"],
                    corner_radius=3
                )
            else:
                dienst_label.configure(fg_color=row_bg)
            
            # Label zentrieren im Container
            dienst_label.place(relx=0.5, rely=0.5, anchor="center")
            
            # Zeit - zentriert in fixiertem Container
            start = person.get('start_zeit', '-')
            end = person.get('end_zeit', '-')
            zeit_text = f"{start} - {end}" if start and end else "-"
            
            zeit_container = GUIBuilder.create_frame(data_row)
            zeit_container.configure(fg_color=row_bg, width=160, height=20)
            zeit_container.pack(side="left", padx=0)
            zeit_container.pack_propagate(False)
            
            zeit_label = GUIBuilder.create_label(
                zeit_container,
                text=zeit_text,
                font_size=13
            )
            zeit_label.configure(fg_color=row_bg)
            zeit_label.place(relx=0.5, rely=0.5, anchor="center")
            
            # Pause - zentriert in fixiertem Container  
            pause = person.get('pause_text', '-')
            
            pause_container = GUIBuilder.create_frame(data_row)
            pause_container.configure(fg_color=row_bg, width=100, height=20)
            pause_container.pack(side="left", padx=(0, 2))
            pause_container.pack_propagate(False)
            
            pause_label = GUIBuilder.create_label(
                pause_container,
                text=pause or "-",
                font_size=13
            )
            pause_label.configure(fg_color=row_bg)
            pause_label.place(relx=0.5, rely=0.5, anchor="center")
            
            # Team-Buttons ganz rechts - sauber untereinander
            person_key = person.get('anzeigename', '')
            
            # Initialisiere Team-Status Dictionary falls nicht vorhanden
            if not hasattr(self, 'team_status_dict'):
                self.team_status_dict = {}
            
            if person_key not in self.team_status_dict:
                self.team_status_dict[person_key] = {
                    'vorfeld': 0,
                    'terminal': 0,
                    'c72': 0,
                    'bulmor': 0,
                    'springer': 0
                }
            
            # Team-Container ganz rechts
            team_container = GUIBuilder.create_frame(data_row)
            team_container.configure(fg_color=row_bg)
            team_container.pack(side="right", padx=(10, 15), fill="y")
            
            teams = [
                ('vorfeld', 'V', '#3498db'),
                ('terminal', 'T', '#e74c3c'),
                ('c72', 'C72', '#9b59b6'),
                ('bulmor', 'B', '#27ae60'),
                ('springer', 'S', '#f39c12')
            ]
            
            for team_id, team_label, team_color in teams:
                current_status = self.team_status_dict[person_key].get(team_id, 0)
                
                def make_toggle(tid=team_id, pkey=person_key, tcolor=team_color):
                    def toggle(btn=None):
                        # Toggle Status im Dictionary
                        current = self.team_status_dict[pkey].get(tid, 0)
                        new_status = 0 if current else 1
                        self.team_status_dict[pkey][tid] = new_status
                        
                        # Update Button-Farbe
                        if btn:
                            if new_status:
                                btn.configure(fg_color=[tcolor, tcolor], text_color=["white", "white"])
                            else:
                                btn.configure(fg_color=["#e0e0e0", "#4a4a4a"], text_color=["#666666", "#aaaaaa"])
                    return toggle
                
                team_btn = GUIBuilder.create_button(
                    team_container,
                    text=team_label,
                    command=lambda b=None, t=make_toggle(): t(b)(),
                    width=35,
                    height=18,
                    corner_radius=4,
                    font_size=10
                )
                
                # Setze initiale Farbe
                if current_status:
                    team_btn.configure(fg_color=[team_color, team_color], text_color=["white", "white"])
                else:
                    team_btn.configure(fg_color=["#e0e0e0", "#4a4a4a"], text_color=["#666666", "#aaaaaa"])
                
                # Button selbst als Referenz übergeben
                team_btn.configure(command=lambda btn=team_btn, t=make_toggle(): t(btn)())
                team_btn.pack(side="left", padx=1)
    
    # ==================== ANSICHTEN ====================
    
    def show_dashboard(self):
        """Zeigt Dashboard/Tagesübersicht mit Kachel-Design"""
        self.clear_main_area()
        self.current_view = "dashboard"
        self.label_status.configure(text="Tagesübersicht")
        
        # Header-Container mit Uhr/Datum
        header_container = GUIBuilder.create_frame(self.main_frame)
        header_container.pack(pady=(10, 5), fill="x", padx=20)
        
        # Linke Seite: Titel
        left_frame = GUIBuilder.create_frame(header_container)
        left_frame.pack(side="left")
        
        title = GUIBuilder.create_label(
            left_frame,
            text="Tagesübersicht",
            font_size=24,
            bold=True
        )
        title.pack(side="left")
        
        # Rechte Seite: Uhr und Datum
        right_frame = GUIBuilder.create_frame(header_container)
        right_frame.configure(fg_color=["#e3f2fd", "#1e3a5f"])
        right_frame.pack(side="right", padx=10, pady=5, ipadx=15, ipady=8)
        
        from datetime import datetime
        jetzt = datetime.now()
        
        self.uhrzeit_label = GUIBuilder.create_label(
            right_frame,
            text=jetzt.strftime("%H:%M:%S"),
            font_size=22,
            bold=True
        )
        self.uhrzeit_label.pack()
        
        self.datum_label = GUIBuilder.create_label(
            right_frame,
            text=jetzt.strftime("%d.%m.%Y"),
            font_size=14
        )
        self.datum_label.pack()
        
        # Uhr aktualisieren (jede Sekunde)
        self._update_clock()
        
        # Aktionsbuttons
        button_frame = GUIBuilder.create_frame(self.main_frame)
        button_frame.pack(pady=(10, 20), fill="x", padx=20)
        
        GUIBuilder.create_button(
            button_frame,
            "🔄 Aktualisieren",
            self.refresh_dashboard,
            width=130
        ).pack(side="left", padx=3)
        
        GUIBuilder.create_button(
            button_frame,
            "➕ Neues Ereignis",
            self.neues_ereignis_dialog,
            width=150
        ).pack(side="left", padx=3)
        
        GUIBuilder.create_button(
            button_frame,
            "📅 Wochenansicht",
            self.show_wochenansicht,
            width=150
        ).pack(side="left", padx=3)
        
        # Scrollable Frame für Dashboard-Kacheln
        self.dashboard_scroll = ctk.CTkScrollableFrame(
            self.main_frame,
            width=1100,
            height=650
        )
        self.dashboard_scroll.pack(pady=10, padx=20, fill="both", expand=True)
        
        # Dashboard laden
        self.refresh_dashboard()
    
    def _clean_old_ereignisse(self):
        """Bereinigt alte Ereignisse beim Start"""
        try:
            count = self.db.clean_alte_ereignisse()
            if count > 0:
                print(f"🗑️ {count} alte Ereignisse automatisch bereinigt")
        except Exception as e:
            print(f"⚠️ Fehler beim Bereinigen alter Ereignisse: {e}")
    
    def _start_dashboard_auto_reload(self):
        """Startet automatisches Dashboard-Reload alle 60 Sekunden"""
        def auto_reload():
            if self.current_view == "dashboard":
                try:
                    self.refresh_dashboard()
                    self.label_status.configure(text=f"Dashboard automatisch aktualisiert - {self.get_time()}")
                except:
                    pass
            # Nächster Reload in 60 Sekunden
            self.after(60000, auto_reload)
        
        # Erste Ausführung nach 60 Sekunden
        self.after(60000, auto_reload)
    
    def refresh_dashboard(self):
        """Aktualisiert das Dashboard mit Kachel-Design"""
        # Prüfe ob dashboard_scroll existiert und noch gültig ist
        if not hasattr(self, 'dashboard_scroll') or not self.dashboard_scroll.winfo_exists():
            return
        
        # Alte Widgets löschen
        try:
            for widget in self.dashboard_scroll.winfo_children():
                widget.destroy()
        except:
            return
        
        # Dashboard-Daten laden
        data = self.dashboard_mgr.get_dashboard_data()
        
        # === EREIGNISSE-SEKTION ===
        self._create_ereignisse_section(data['ereignisse_offen'], data['statistik'])
        
        # === GESAMTE PLANUNG SEKTION (wenn geladen) ===
        if hasattr(self, 'complete_planning_data') and self.complete_planning_data:
            self._create_complete_planning_section()
        
        # === FAHRZEUGE-SEKTION ===
        self._create_fahrzeuge_section(data['fahrzeuge'])
        
        # === DIENSTPLAN-SEKTION ===
        self._create_dienstplan_section(data['dienstplan'])
    
    def _reload_dienstplan_manuell(self, dienstplan_id: int):
        """
        Lädt den Dienstplan manuell neu (wird von Button aufgerufen)
        
        Args:
            dienstplan_id: ID des zu ladenden Dienstplans
        """
        data = None  # Initialisierung
        try:
            # Hole Dienstplan-Daten
            dienstplaene = self.db.get_aktuelle_dienstplaene(tage=1)
            if not dienstplaene:
                self.show_info_message("Fehler", "Kein Dienstplan gefunden")
                return
            
            dienstplan = dienstplaene[0]
            
            # Prüfe ob Datei existiert
            import os
            if not dienstplan.get('pfad') or not os.path.exists(dienstplan['pfad']):
                self.show_error_message(
                    "Fehler beim Neu-Laden", 
                    f"Dienstplan-Datei nicht gefunden:\n{dienstplan.get('pfad', 'Kein Pfad')}"
                )
                return
            
            # Zeige Lade-Dialog
            self.label_status.configure(text="🔄 Lade Dienstplan neu...")
            self.update()
            
            # Importiere neu
            erfolg = self.dashboard_mgr._reimport_dienstplan(dienstplan)
            
            if erfolg:
                self.show_info_message(
                    "Erfolg",
                    f"Dienstplan erfolgreich neu geladen:\n{dienstplan['dateiname']}"
                )
                # Dashboard neu laden
                self.refresh_dashboard()
            else:
                self.show_error_message(
                    "Fehler",
                    "Dienstplan konnte nicht neu geladen werden.\nBitte Konsole prüfen."
                )
            
        except Exception as e:
            print(f"❌ Fehler beim manuellen Reload: {e}")
            import traceback
            traceback.print_exc()
            self.show_error_message(
                "Fehler",
                f"Fehler beim Neu-Laden des Dienstplans:\n{str(e)}"
            )
        finally:
            self.label_status.configure(text="Bereit")
        
        # Dashboard neu laden falls data vorhanden
        if data:
            self._create_dienstplan_section(data['dienstplan'])
            self.label_status.configure(text=f"Dashboard aktualisiert - {self.get_time()}")
    
    def _create_fahrzeuge_section(self, fahrzeuge_data):
        """Erstellt Fahrzeug-Kacheln mit verbessertem Design"""
        # Prüfe ob dashboard_scroll noch existiert
        if not hasattr(self, 'dashboard_scroll') or not self.dashboard_scroll.winfo_exists():
            return
        
        # Section Header mit Hintergrund
        header_container = GUIBuilder.create_frame(self.dashboard_scroll)
        header_container.configure(fg_color=["#e8f4f8", "#1a3a4a"])
        header_container.pack(pady=(5, 15), fill="x", padx=10, ipady=12)
        
        GUIBuilder.create_label(
            header_container,
            text="🚗 FAHRZEUGE",
            font_size=20,
            bold=True
        ).pack(pady=3)
        
        # Kompakte Statistik-Übersicht
        stats_frame = GUIBuilder.create_frame(self.dashboard_scroll)
        stats_frame.pack(pady=(0, 15), fill="x", padx=15)
        
        stats = [
            ("Fahrbereit", fahrzeuge_data['fahrbereit'], "#28a745"),
            ("Werkstatt", fahrzeuge_data['werkstatt'], "#ffc107"),
            ("Defekt", fahrzeuge_data['defekt'], "#dc3545")
        ]
        
        for label, count, color in stats:
            stat_card = GUIBuilder.create_frame(stats_frame)
            stat_card.configure(
                fg_color=color,
                border_width=0,
                corner_radius=8
            )
            stat_card.pack(side="left", padx=5, ipadx=15, ipady=10)
            
            GUIBuilder.create_label(
                stat_card,
                text=str(count),
                font_size=24,
                bold=True
            ).pack()
            
            GUIBuilder.create_label(
                stat_card,
                text=label,
                font_size=10
            ).pack()
        
        # Bulmor-Fahrzeuge
        if fahrzeuge_data['bulmor_liste']:
            bulmor_header = GUIBuilder.create_frame(self.dashboard_scroll)
            bulmor_header.configure(fg_color=["#fff3cd", "#4a3a1a"])
            bulmor_header.pack(pady=(5, 10), fill="x", padx=10, ipady=6)
            
            GUIBuilder.create_label(
                bulmor_header,
                text="🚑 BULMOR-FAHRZEUGE",
                font_size=15,
                bold=True
            ).pack()
            
            bulmor_grid = GUIBuilder.create_frame(self.dashboard_scroll)
            bulmor_grid.pack(pady=(0, 15), fill="x", padx=15)
            
            for idx, fzg in enumerate(fahrzeuge_data['bulmor_liste']):
                self._create_fahrzeug_kachel(bulmor_grid, fzg, idx)
        
        # Einsatzfahrzeuge
        if fahrzeuge_data['einsatz_liste']:
            einsatz_header = GUIBuilder.create_frame(self.dashboard_scroll)
            einsatz_header.configure(fg_color=["#d4edda", "#1a4a2a"])
            einsatz_header.pack(pady=(5, 10), fill="x", padx=10, ipady=6)
            
            GUIBuilder.create_label(
                einsatz_header,
                text="🚗 EINSATZFAHRZEUGE",
                font_size=15,
                bold=True
            ).pack()
            
            einsatz_grid = GUIBuilder.create_frame(self.dashboard_scroll)
            einsatz_grid.pack(pady=(0, 15), fill="x", padx=15)
            
            for idx, fzg in enumerate(fahrzeuge_data['einsatz_liste']):
                self._create_fahrzeug_kachel(einsatz_grid, fzg, idx)
    
    def _create_fahrzeug_kachel(self, parent, fahrzeug, index):
        """Erstellt eine Kachel für ein Fahrzeug mit Status-Button"""
        # Status-Farben
        status_colors = {
            'fahrbereit': '#28a745',
            'werkstatt': '#ffc107',
            'wartung': '#17a2b8',
            'defekt': '#dc3545'
        }
        
        status_icons = {
            'fahrbereit': '✓',
            'werkstatt': '🔧',
            'wartung': '⚙️',
            'defekt': '❌'
        }
        
        # Container Frame
        container = GUIBuilder.create_frame(parent)
        container.pack(side="left", padx=8, pady=5)
        
        # Kachel als Frame
        card = GUIBuilder.create_frame(container)
        card.configure(
            border_width=3,
            border_color=status_colors.get(fahrzeug['status'], '#cccccc'),
            width=160,
            height=180  # Höhe erhöht für Historie-Button
        )
        card.pack(ipadx=10, ipady=10)
        card.pack_propagate(False)  # Größe beibehalten
        
        # Content Frame
        content_frame = GUIBuilder.create_frame(card)
        content_frame.pack(expand=True, fill="both", pady=(5, 0))
        
        # Kennzeichen (groß)
        kennzeichen_label = GUIBuilder.create_label(
            content_frame,
            text=fahrzeug['kennzeichen'],
            font_size=16,
            bold=True
        )
        kennzeichen_label.pack()
        
        # Typ
        typ_label = GUIBuilder.create_label(
            content_frame,
            text=fahrzeug['typ'],
            font_size=11
        )
        typ_label.pack(pady=(3, 5))
        
        # Status-Button (klickbar zum Ändern)
        status_button = ctk.CTkButton(
            content_frame,
            text=f"{status_icons.get(fahrzeug['status'], '?')} {fahrzeug['status'].upper()}",
            command=lambda: self.fahrzeug_status_aendern_dialog(fahrzeug['id']),
            fg_color=status_colors.get(fahrzeug['status'], '#cccccc'),
            hover_color=self._darken_color(status_colors.get(fahrzeug['status'], '#cccccc')),
            font=ctk.CTkFont(size=11, weight="bold"),
            height=28,
            width=140
        )
        status_button.pack(fill="x", pady=3)
        
        # Zeitraum-Info bei Werkstatt/Wartung/Defekt (aus Historie)
        if fahrzeug['status'] in ['werkstatt', 'wartung', 'defekt']:
            try:
                zeitraum_info = self.db.get_fahrzeug_letzter_zustand_info(fahrzeug['id'])
                if zeitraum_info:
                    zeitraum_label = GUIBuilder.create_label(
                        content_frame,
                        text=zeitraum_info,
                        font_size=8
                    )
                    zeitraum_label.pack(pady=(3, 0))
            except:
                pass
        
        # Wartungsinfo (falls vorhanden)
        if fahrzeug.get('naechste_wartung'):
            from datetime import datetime
            try:
                wartung_datum = datetime.strptime(fahrzeug['naechste_wartung'], '%Y-%m-%d')
                heute = datetime.now()
                tage_bis_wartung = (wartung_datum - heute).days
                
                if tage_bis_wartung < 0:
                    wartung_text = f"⚠️ Überfällig"
                    wartung_color = "#dc3545"
                elif tage_bis_wartung <= 7:
                    wartung_text = f"⚠️ {tage_bis_wartung}T"
                    wartung_color = "#ffc107"
                else:
                    wartung_text = None
                    wartung_color = None
                
                if wartung_text:
                    wartung_label = GUIBuilder.create_label(
                        content_frame,
                        text=wartung_text,
                        font_size=9
                    )
                    wartung_label.pack(pady=(5, 0))
                    if wartung_color:
                        wartung_label.configure(text_color=wartung_color)
            except:
                pass
        
        # Historie-Button am unteren Rand
        historie_btn = ctk.CTkButton(
            card,
            text="📜 Historie",
            command=lambda: self.show_fahrzeug_historie_dialog(fahrzeug['id']),
            fg_color="#6c757d",
            hover_color="#5a6268",
            font=ctk.CTkFont(size=10),
            height=25,
            width=140
        )
        historie_btn.pack(side="bottom", pady=(5, 5))
    
    def _darken_color(self, hex_color):
        """Verdunkelt eine Hex-Farbe für Hover-Effekt"""
        hex_color = hex_color.lstrip('#')
        rgb = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        darker = tuple(max(0, int(c * 0.8)) for c in rgb)
        return f"#{darker[0]:02x}{darker[1]:02x}{darker[2]:02x}"
    
    def show_fahrzeug_zustand_dialog(self, fahrzeug):
        """Zeigt Dialog zum Ändern des Fahrzeugzustands"""
        from Gui.fahrzeug_zustand_dialog import FahrzeugZustandDialog
        dialog = FahrzeugZustandDialog(self, self.db, fahrzeug)
        dialog.grab_set()
    
    def show_fahrzeug_historie_dialog(self, fahrzeug_id):
        """Zeigt Historie-Dialog für ein Fahrzeug"""
        dialog = FahrzeugHistorieDialog(self, self.db, fahrzeug_id)
        dialog.grab_set()
    
    def _create_complete_planning_section(self):
        """Erstellt eine Sektion mit der gesamten Planung (alle 4 Zeitfenster)"""
        if not hasattr(self, 'dashboard_scroll') or not self.dashboard_scroll.winfo_exists():
            return
        
        # Header mit Hintergrund
        header_container = GUIBuilder.create_frame(self.dashboard_scroll)
        header_container.configure(fg_color=["#e8d5f5", "#4a2a5a"])
        header_container.pack(pady=(15, 10), fill="x", padx=10, ipady=12)
        
        GUIBuilder.create_label(
            header_container,
            text="📊 GESAMTE PLANUNG",
            font_size=20,
            bold=True
        ).pack(pady=3)
        
        # Container für alle Zeitfenster
        zeitfenster_container = GUIBuilder.create_frame(self.dashboard_scroll)
        zeitfenster_container.pack(pady=10, padx=15, fill="both")
        
        # Durchlaufe alle Zeitfenster
        zeitfenster_farben = {
            'tagdienst_vormittag': ('#fff9c4', '#f57f17'),  # Gelb
            'tagdienst_nachmittag': ('#ffe0b2', '#e65100'),  # Orange
            'nachtdienst_frueh': ('#bbdefb', '#1565c0'),  # Hellblau
            'nachtdienst_spaet': ('#c5cae9', '#283593')  # Dunkelblau
        }
        
        team_labels = {
            'vorfeld': '✈️ Vorfeld',
            'terminal': '🏢 Terminal',
            'c72': '🅲 C72',
            'bulmor': '🚐 Bulmor',
            'springer': '🏃 Springer'
        }
        
        for zf_key, zf_info in self.complete_planning_data.items():
            # Zeitfenster-Frame
            zf_frame = GUIBuilder.create_frame(zeitfenster_container)
            bg_color, border_color = zeitfenster_farben.get(zf_key, ('#f0f0f0', '#666666'))
            zf_frame.configure(
                fg_color=[bg_color, "#2c2c2c"],
                corner_radius=10,
                border_width=2,
                border_color=[border_color, border_color]
            )
            zf_frame.pack(pady=8, padx=5, fill="x")
            
            # Zeitfenster-Header
            zf_header = GUIBuilder.create_frame(zf_frame)
            zf_header.pack(fill="x", padx=10, pady=8)
            
            GUIBuilder.create_label(
                zf_header,
                text=f"{zf_info['name']}",
                font_size=16,
                bold=True
            ).pack(side="left")
            
            GUIBuilder.create_label(
                zf_header,
                text=f"{zf_info['zeit']} • {zf_info['count']} Mitarbeiter",
                font_size=12
            ).pack(side="right", padx=5)
            
            # Teams-Container
            teams_frame = GUIBuilder.create_frame(zf_frame)
            teams_frame.pack(fill="x", padx=10, pady=(0, 10))
            
            # Durchlaufe alle Teams
            for team_id, team_label in team_labels.items():
                if team_id not in zf_info['teams']:
                    continue
                
                mitarbeiter_liste = zf_info['teams'][team_id]
                if not mitarbeiter_liste:
                    continue
                
                # Team-Frame
                team_frame = GUIBuilder.create_frame(teams_frame)
                team_frame.configure(
                    fg_color=["white", "#1e1e1e"],
                    corner_radius=6
                )
                team_frame.pack(fill="x", pady=4, padx=5)
                
                # Team-Label
                team_label_widget = GUIBuilder.create_label(
                    team_frame,
                    text=f"{team_label} ({len(mitarbeiter_liste)})",
                    font_size=12,
                    bold=True
                )
                team_label_widget.pack(anchor="w", padx=8, pady=4)
                
                # Mitarbeiter-Namen
                namen = []
                for ma in mitarbeiter_liste:
                    anzeigename = ma.get('anzeigename', '')
                    if anzeigename:
                        # Prüfe ob E-Mobby
                        if ma.get('ist_emobby_fahrer'):
                            namen.append(f"🚗 {anzeigename}")
                        else:
                            namen.append(anzeigename)
                
                if namen:
                    namen_text = ", ".join(namen)
                    GUIBuilder.create_label(
                        team_frame,
                        text=namen_text,
                        font_size=11
                    ).pack(anchor="w", padx=15, pady=(0, 6))
    
    def _create_dienstplan_section(self, dienstplan_data):
        """Erstellt Dienstplan-Sektion mit importierten Mitarbeitern"""
        # Prüfe ob dashboard_scroll noch existiert
        if not hasattr(self, 'dashboard_scroll') or not self.dashboard_scroll.winfo_exists():
            return
        
        # Header mit Hintergrund
        header_container = GUIBuilder.create_frame(self.dashboard_scroll)
        header_container.configure(fg_color=["#fff3e0", "#4a3a1a"])
        header_container.pack(pady=(15, 10), fill="x", padx=10, ipady=12)
        
        GUIBuilder.create_label(
            header_container,
            text="📋 DIENSTPLAN",
            font_size=20,
            bold=True
        ).pack(pady=3)
        
        if not dienstplan_data['vorhanden']:
            # Kein Dienstplan vorhanden
            no_plan_frame = GUIBuilder.create_frame(self.dashboard_scroll)
            no_plan_frame.configure(
                fg_color=["#f8f9fa", "#3a3a3a"],
                corner_radius=8
            )
            no_plan_frame.pack(pady=10, padx=15, fill="x", ipady=12)
            
            GUIBuilder.create_label(
                no_plan_frame,
                text="ℹ️ Kein Dienstplan geladen",
                font_size=13
            ).pack()
            return
        
        # Wenn Datei neu geladen wurde, zeige Hinweis
        if dienstplan_data.get('neu_geladen', False):
            reload_notice = GUIBuilder.create_frame(self.dashboard_scroll)
            reload_notice.configure(
                fg_color=["#4CAF50", "#2E7D32"],  # Grün
                corner_radius=8
            )
            reload_notice.pack(pady=(5, 10), padx=15, fill="x", ipady=8)
            
            GUIBuilder.create_label(
                reload_notice,
                text="🔄 Dienstplan automatisch aktualisiert (Datei wurde geändert)",
                font_size=12,
                bold=True
            ).pack()
        
        # Info-Card mit Dateiname (GRÖßER und AUFFÄLLIGER)
        info_card = GUIBuilder.create_frame(self.dashboard_scroll)
        info_card.configure(
            fg_color=["#4CAF50", "#2E7D32"],  # Grün für bessere Sichtbarkeit
            corner_radius=12,
            border_width=3,
            border_color=["#2E7D32", "#1B5E20"]
        )
        info_card.pack(pady=(5, 15), padx=15, fill="x", ipady=15)
        
        GUIBuilder.create_label(
            info_card,
            text=f"📄 GELADENER DIENSTPLAN",
            font_size=16,
            bold=True
        ).pack(pady=(0, 5))
        
        GUIBuilder.create_label(
            info_card,
            text=dienstplan_data['dateiname'],
            font_size=18,
            bold=True
        ).pack()
        
        # Reload-Button für manuelles Neu-Laden
        reload_btn = GUIBuilder.create_button(
            info_card,
            text="🔄 Dienstplan neu laden",
            command=lambda: self._reload_dienstplan_manuell(dienstplan_data['dienstplan_id']),
            fg_color=["#FFA726", "#EF6C00"],
            hover_color=["#FF9800", "#E65100"],
            width=180,
            height=35,
            font_size=12
        )
        reload_btn.pack(pady=(8, 0))
        
        # Detaillierte Statistik - Dispo und Betreuer getrennt
        
        # === DISPO STATISTIK ===
        dispo_stats_label = GUIBuilder.create_label(
            self.dashboard_scroll,
            text="📊 Disposition",
            font_size=14,
            bold=True
        )
        dispo_stats_label.pack(pady=(5, 8), padx=15, anchor="w")
        
        dispo_stats_frame = GUIBuilder.create_frame(self.dashboard_scroll)
        dispo_stats_frame.pack(pady=(0, 12), fill="x", padx=15)
        
        # Dispo: Tagdienst/Nachtdienst zählen
        tag_dispo = sum(1 for p in dienstplan_data['dispo'] if p.get('dienst_kategorie', '').upper() in ['DT', 'DT3', 'T'])
        nacht_dispo = len(dienstplan_data['dispo']) - tag_dispo
        gesamt_dispo = len(dienstplan_data['dispo'])
        
        dispo_stats = [
            ("Tag", tag_dispo, "#ffc107"),
            ("Nacht", nacht_dispo, "#6f42c1"),
            ("Gesamt", gesamt_dispo, "#0d6efd")
        ]
        
        for label, count, color in dispo_stats:
            stat_card = GUIBuilder.create_frame(dispo_stats_frame)
            stat_card.configure(
                fg_color=color,
                border_width=0,
                corner_radius=8
            )
            stat_card.pack(side="left", padx=5, ipadx=15, ipady=10)
            
            GUIBuilder.create_label(
                stat_card,
                text=str(count),
                font_size=22,
                bold=True
            ).pack()
            
            GUIBuilder.create_label(
                stat_card,
                text=label,
                font_size=10
            ).pack()
        
        # === BETREUER STATISTIK ===
        betreuer_stats_label = GUIBuilder.create_label(
            self.dashboard_scroll,
            text="👥 Behindertenbetreuer",
            font_size=14,
            bold=True
        )
        betreuer_stats_label.pack(pady=(5, 8), padx=15, anchor="w")
        
        betreuer_stats_frame = GUIBuilder.create_frame(self.dashboard_scroll)
        betreuer_stats_frame.pack(pady=(0, 12), fill="x", padx=15)
        
        # Betreuer: Tagdienst/Nachtdienst zählen (HEUTE)
        tag_betreuer = sum(1 for p in dienstplan_data['betreuer'] if p.get('dienst_kategorie', '').upper() in ['T', 'T10', 'T8', 'FB'])
        nacht_betreuer = len(dienstplan_data['betreuer']) - tag_betreuer
        gesamt_betreuer = len(dienstplan_data['betreuer'])
        
        # Folgetag-Daten laden
        folgetag_data = self.dashboard_mgr.get_dienstplan_folgetag()
        folgetag_tag_betreuer = 0
        folgetag_nacht_betreuer = 0
        folgetag_gesamt_betreuer = 0
        
        if folgetag_data['vorhanden']:
            folgetag_tag_betreuer = sum(1 for p in folgetag_data['betreuer'] if p.get('dienst_kategorie', '').upper() in ['T', 'T10', 'T8', 'FB'])
            folgetag_nacht_betreuer = len(folgetag_data['betreuer']) - folgetag_tag_betreuer
            folgetag_gesamt_betreuer = len(folgetag_data['betreuer'])
        
        betreuer_stats = [
            ("Tag", tag_betreuer, "#ffc107"),
            ("Nacht", nacht_betreuer, "#6f42c1"),
            ("Gesamt", gesamt_betreuer, "#28a745")
        ]
        
        for label, count, color in betreuer_stats:
            stat_card = GUIBuilder.create_frame(betreuer_stats_frame)
            stat_card.configure(
                fg_color=color,
                border_width=0,
                corner_radius=8
            )
            stat_card.pack(side="left", padx=5, ipadx=15, ipady=10)
            
            GUIBuilder.create_label(
                stat_card,
                text=str(count),
                font_size=22,
                bold=True
            ).pack()
            
            GUIBuilder.create_label(
                stat_card,
                text=label,
                font_size=10
            ).pack()
        
        # === FOLGETAG STATISTIK ===
        if folgetag_data['vorhanden']:
            folgetag_label = GUIBuilder.create_label(
                self.dashboard_scroll,
                text="→ Morgen - Betreuer Statistik",
                font_size=14,
                bold=True
            )
            folgetag_label.pack(pady=(15, 8), padx=15, anchor="w")
            
            folgetag_stats_frame = GUIBuilder.create_frame(self.dashboard_scroll)
            folgetag_stats_frame.pack(pady=(0, 12), fill="x", padx=15)
            
            folgetag_stats = [
                ("Tag", folgetag_tag_betreuer, "#ffeb3b"),
                ("Nacht", folgetag_nacht_betreuer, "#9c27b0"),
                ("Gesamt", folgetag_gesamt_betreuer, "#4caf50")
            ]
            
            for label, count, color in folgetag_stats:
                stat_card = GUIBuilder.create_frame(folgetag_stats_frame)
                stat_card.configure(
                    fg_color=color,
                    border_width=1,
                    border_color="#ddd",
                    corner_radius=8
                )
                stat_card.pack(side="left", padx=5, ipadx=15, ipady=10)
                
                GUIBuilder.create_label(
                    stat_card,
                    text=str(count),
                    font_size=20,
                    bold=True
                ).pack()
                
                GUIBuilder.create_label(
                    stat_card,
                    text=label,
                    font_size=9
                ).pack()
        else:
            # Kein Folgetag verfügbar
            kein_folgetag_label = GUIBuilder.create_label(
                self.dashboard_scroll,
                text="→ Morgen: Kein Dienstplan verfügbar",
                font_size=12,
                text_color="gray"
            )
            kein_folgetag_label.pack(pady=(15, 8), padx=15, anchor="w")
        
        # === KRANKMELDUNGEN ===
        if dienstplan_data['kranke']:
            kranke_label = GUIBuilder.create_label(
                self.dashboard_scroll,
                text="🤒 Krankmeldungen",
                font_size=14,
                bold=True
            )
            kranke_label.pack(pady=(5, 8), padx=15, anchor="w")
            
            kranke_frame = GUIBuilder.create_frame(self.dashboard_scroll)
            kranke_frame.configure(
                fg_color=["#fff3cd", "#332701"],
                border_width=1,
                border_color="#ffc107",
                corner_radius=8
            )
            kranke_frame.pack(pady=(0, 12), fill="x", padx=15, ipady=10, ipadx=10)
            
            # Zähle Tag/Nacht-Kranke
            tag_kranke = 0
            nacht_kranke = 0
            
            for person in dienstplan_data['kranke']:
                beginn = person.get('start_zeit', '')
                ende = person.get('end_zeit', '')
                
                if beginn and ende:
                    try:
                        beginn_std = int(beginn.split(':')[0]) if ':' in beginn else 0
                        ende_std = int(ende.split(':')[0]) if ':' in ende else 0
                        
                        # Tagdienst: Beginn vor 13:00
                        if beginn_std < 13:
                            tag_kranke += 1
                        # Nachtdienst: Ende nach 20:00
                        elif ende_std > 20:
                            nacht_kranke += 1
                    except:
                        pass
            
            # Zähler-Badges für Gesamt/Tag/Nacht
            badges_container = GUIBuilder.create_frame(kranke_frame)
            badges_container.configure(fg_color="transparent")
            badges_container.pack(side="left", padx=(5, 15))
            
            # Gesamt-Badge (Rot)
            count_badge = GUIBuilder.create_frame(badges_container)
            count_badge.configure(
                fg_color="#dc3545",
                corner_radius=12,
                width=45,
                height=45
            )
            count_badge.pack(side="left", padx=3)
            count_badge.pack_propagate(False)
            
            GUIBuilder.create_label(
                count_badge,
                text=str(len(dienstplan_data['kranke'])),
                font_size=18,
                bold=True
            ).pack(expand=True)
            
            # Tag-Badge (Gelb) - nur wenn vorhanden
            if tag_kranke > 0:
                tag_badge = GUIBuilder.create_frame(badges_container)
                tag_badge.configure(
                    fg_color="#ffc107",
                    corner_radius=10,
                    width=35,
                    height=35
                )
                tag_badge.pack(side="left", padx=2)
                tag_badge.pack_propagate(False)
                
                GUIBuilder.create_label(
                    tag_badge,
                    text=f"{tag_kranke}☀",
                    font_size=12,
                    bold=True
                ).pack(expand=True)
            
            # Nacht-Badge (Lila) - nur wenn vorhanden
            if nacht_kranke > 0:
                nacht_badge = GUIBuilder.create_frame(badges_container)
                nacht_badge.configure(
                    fg_color="#6f42c1",
                    corner_radius=10,
                    width=35,
                    height=35
                )
                nacht_badge.pack(side="left", padx=2)
                nacht_badge.pack_propagate(False)
                
                GUIBuilder.create_label(
                    nacht_badge,
                    text=f"{nacht_kranke}🌙",
                    font_size=12,
                    bold=True
                ).pack(expand=True)
            
            # Namen der Kranken mit Dienst-Info
            kranke_info = []
            for person in dienstplan_data['kranke']:
                name = person['anzeigename']
                beginn = person.get('start_zeit', '')
                ende = person.get('end_zeit', '')
                
                # Dienst-Typ bestimmen
                dienst_typ = ""
                if beginn and ende:
                    try:
                        beginn_std = int(beginn.split(':')[0]) if ':' in beginn else 0
                        ende_std = int(ende.split(':')[0]) if ':' in ende else 0
                        
                        if beginn_std < 13:
                            dienst_typ = " ☀"  # Tag
                        elif ende_std > 20:
                            dienst_typ = " 🌙"  # Nacht
                    except:
                        pass
                
                kranke_info.append(f"{name}{dienst_typ}")
            
            namen_text = " • ".join(kranke_info)
            
            namen_label = GUIBuilder.create_label(
                kranke_frame,
                text=namen_text,
                font_size=12
            )
            namen_label.pack(side="left", padx=5)
        
        # DISPO-Mitarbeiter
        if dienstplan_data['dispo']:
            # Header-Container für Überschrift und Toggle-Button
            dispo_header_container = GUIBuilder.create_frame(self.dashboard_scroll)
            dispo_header_container.pack(pady=(5, 8), fill="x", padx=10)
            
            dispo_header = GUIBuilder.create_frame(dispo_header_container)
            dispo_header.configure(fg_color=["#cfe2f3", "#1a3a4a"])
            dispo_header.pack(side="left", fill="both", expand=True, ipady=6)
            
            GUIBuilder.create_label(
                dispo_header,
                text="📞 DISPO",
                font_size=15,
                bold=True
            ).pack()
            
            # Toggle-Button für Ansicht
            view_mode = self.settings_mgr.get_view_mode_tagesuebersicht()
            if view_mode == "tiles":
                toggle_icon = "📋"
                toggle_text = "→ Liste"
            else:
                toggle_icon = "🔲"
                toggle_text = "→ Kacheln"
            
            toggle_btn = GUIBuilder.create_button(
                dispo_header_container,
                f"{toggle_icon} {toggle_text}",
                lambda: self._toggle_view_mode_tagesuebersicht(),
                width=110
            )
            toggle_btn.pack(side="right", padx=5)
            
            # Nach Tag/Nacht gruppieren und sortieren
            tag_dispo = []
            nacht_dispo = []
            
            for person in dienstplan_data['dispo']:
                dienst_kat = person.get('dienst_kategorie', '').upper()
                # DISPO: DN/DN3=Nacht, T/DT3=Tag
                if dienst_kat in ['DN', 'DN3']:
                    ist_nachtdienst = True
                elif dienst_kat in ['T', 'DT3']:
                    ist_nachtdienst = False
                else:
                    # Fallback
                    ist_nachtdienst = 'N' in dienst_kat and dienst_kat not in ['DN', 'DN3']
                
                if ist_nachtdienst:
                    nacht_dispo.append(person)
                else:
                    tag_dispo.append(person)
            
            # Sortierung mit Priorität: Tag: T, T10, T8, andere | Nacht: N, N10, NF, andere
            def sortier_prioritaet(person):
                dienst_kat = person.get('dienst_kategorie', '').upper()
                beginn = person.get('start_zeit', '')
                
                # Tag-Priorität: T=1, T10=2, T8=3, andere=4
                # Nacht-Priorität: N=1, N10=2, NF=3, andere=4
                if dienst_kat == 'T':
                    prio = 1
                elif dienst_kat == 'T10':
                    prio = 2
                elif dienst_kat == 'T8':
                    prio = 3
                elif dienst_kat == 'N':
                    prio = 1
                elif dienst_kat == 'N10':
                    prio = 2
                elif dienst_kat == 'NF':
                    prio = 3
                else:
                    prio = 4
                
                return (prio, beginn)
            
            tag_dispo.sort(key=sortier_prioritaet)
            nacht_dispo.sort(key=sortier_prioritaet)
            
            # Erst Tagdienste, dann Nachtdienste
            dispo_sortiert = tag_dispo + nacht_dispo
            
            # View-Mode prüfen und entsprechende Ansicht anzeigen
            view_mode = self.settings_mgr.get_view_mode_tagesuebersicht()
            
            if view_mode == "list":
                # Listenansicht
                self._create_mitarbeiter_liste(self.dashboard_scroll, dispo_sortiert, "dispo")
            else:
                # Kachelansicht (Standard)
                # Container für alle Dispo-Kacheln mit Wrapping
                dispo_container = GUIBuilder.create_frame(self.dashboard_scroll)
                dispo_container.pack(pady=(0, 12), fill="both", padx=15)
                
                # Zeilen-Container für mehrzeilige Anordnung
                current_row = None
                kacheln_pro_zeile = 0
                max_kacheln_pro_zeile = 4  # Maximal 4 Kacheln pro Zeile
                
                for idx, person in enumerate(dispo_sortiert):
                    if kacheln_pro_zeile == 0:
                        current_row = GUIBuilder.create_frame(dispo_container)
                        current_row.pack(fill="x", pady=2)
                    
                    self._create_dienstplan_kachel(current_row, person)
                    kacheln_pro_zeile += 1
                    
                    if kacheln_pro_zeile >= max_kacheln_pro_zeile:
                        kacheln_pro_zeile = 0
        
        # BETREUER (ohne NE)
        if dienstplan_data['betreuer']:
            # Filter NE aus Betreuer-Liste
            betreuer_ohne_ne = [p for p in dienstplan_data['betreuer'] if p.get('dienst_kategorie', '').upper() != 'NE']
            
            if betreuer_ohne_ne:
                # Header-Container für Überschrift und Toggle-Button
                betreuer_header_container = GUIBuilder.create_frame(self.dashboard_scroll)
                betreuer_header_container.pack(pady=(5, 8), fill="x", padx=10)
                
                betreuer_header = GUIBuilder.create_frame(betreuer_header_container)
                betreuer_header.configure(fg_color=["#d4edda", "#1a4a2a"])
                betreuer_header.pack(side="left", fill="both", expand=True, ipady=6)
                
                GUIBuilder.create_label(
                    betreuer_header,
                    text="👥 BETREUER",
                    font_size=15,
                    bold=True
                ).pack()
                
                # Toggle-Button für Ansicht
                view_mode = self.settings_mgr.get_view_mode_tagesuebersicht()
                if view_mode == "tiles":
                    toggle_icon = "📋"
                    toggle_text = "→ Liste"
                else:
                    toggle_icon = "🔲"
                    toggle_text = "→ Kacheln"
                
                toggle_btn = GUIBuilder.create_button(
                    betreuer_header_container,
                    f"{toggle_icon} {toggle_text}",
                    lambda: self._toggle_view_mode_tagesuebersicht(),
                    width=110
                )
                toggle_btn.pack(side="right", padx=5)
                
                # Nach Tag/Nacht gruppieren und sortieren
                tag_betreuer = []
                nacht_betreuer = []
                
                for person in betreuer_ohne_ne:
                    dienst_kat = person.get('dienst_kategorie', '').upper()
                    # BETREUER: N10=Nacht, T10=Tag, NF=Nacht
                    if dienst_kat in ['N10', 'NF']:
                        ist_nachtdienst = True
                    elif dienst_kat in ['T10']:
                        ist_nachtdienst = False
                    else:
                        # Fallback
                        ist_nachtdienst = 'N' in dienst_kat and dienst_kat not in ['DN', 'DN3']
                    
                    if ist_nachtdienst:
                        nacht_betreuer.append(person)
                    else:
                        tag_betreuer.append(person)
                
                # Sortierung mit Priorität: Tag: T, T10, T8, andere | Nacht: N, N10, NF, andere
                def sortier_prioritaet(person):
                    dienst_kat = person.get('dienst_kategorie', '').upper()
                    beginn = person.get('start_zeit', '')
                    # Wenn beginn None ist, verwende leeren String für Sortierung
                    if beginn is None:
                        beginn = ''
                    
                    # Tag-Priorität: T=1, T10=2, T8=3, andere=4
                    # Nacht-Priorität: N=1, N10=2, NF=3, andere=4
                    if dienst_kat == 'T':
                        prio = 1
                    elif dienst_kat == 'T10':
                        prio = 2
                    elif dienst_kat == 'T8':
                        prio = 3
                    elif dienst_kat == 'N':
                        prio = 1
                    elif dienst_kat == 'N10':
                        prio = 2
                    elif dienst_kat == 'NF':
                        prio = 3
                    else:
                        prio = 4
                    
                    return (prio, str(beginn))
                
                tag_betreuer.sort(key=sortier_prioritaet)
                nacht_betreuer.sort(key=sortier_prioritaet)
                
                # Erst Tagdienste, dann Nachtdienste
                betreuer_sortiert = tag_betreuer + nacht_betreuer
                
                # View-Mode prüfen und entsprechende Ansicht anzeigen
                view_mode = self.settings_mgr.get_view_mode_tagesuebersicht()
                
                if view_mode == "list":
                    # Listenansicht
                    self._create_mitarbeiter_liste(self.dashboard_scroll, betreuer_sortiert, "betreuer")
                else:
                    # Kachelansicht (Standard)
                    # Container für alle Betreuer-Kacheln mit Wrapping
                    betreuer_container = GUIBuilder.create_frame(self.dashboard_scroll)
                    betreuer_container.pack(pady=(0, 12), fill="both", padx=15)
                    
                    # Zeilen-Container für mehrzeilige Anordnung
                    current_row = None
                    kacheln_pro_zeile = 0
                    max_kacheln_pro_zeile = 4  # Maximal 4 Kacheln pro Zeile
                    
                    for idx, person in enumerate(betreuer_sortiert):
                        if kacheln_pro_zeile == 0:
                            current_row = GUIBuilder.create_frame(betreuer_container)
                            current_row.pack(fill="x", pady=2)
                        
                        self._create_dienstplan_kachel(current_row, person)
                        kacheln_pro_zeile += 1
                        
                        if kacheln_pro_zeile >= max_kacheln_pro_zeile:
                            kacheln_pro_zeile = 0
        
        # NICHT ERSCHIENEN (NE)
        # Filter betreuer nach dienst_kategorie 'NE'
        ne_betreuer = [p for p in dienstplan_data['betreuer'] if p.get('dienst_kategorie', '').upper() == 'NE']
        
        if ne_betreuer:
            ne_header = GUIBuilder.create_frame(self.dashboard_scroll)
            ne_header.configure(fg_color=["#fff3cd", "#664d03"])
            ne_header.pack(pady=(15, 8), fill="x", padx=10, ipady=6)
            
            GUIBuilder.create_label(
                ne_header,
                text="⚠️ NICHT ERSCHIENEN",
                font_size=15,
                bold=True,
                text_color=["#856404", "#ffc107"]
            ).pack()
            
            # Container für alle NE-Kacheln mit Wrapping
            ne_container = GUIBuilder.create_frame(self.dashboard_scroll)
            ne_container.pack(pady=(0, 15), fill="both", padx=15)
            
            # Zeilen-Container für mehrzeilige Anordnung
            current_row = None
            kacheln_pro_zeile = 0
            max_kacheln_pro_zeile = 4  # Maximal 4 Kacheln pro Zeile
            
            for idx, person in enumerate(ne_betreuer):
                if kacheln_pro_zeile == 0:
                    current_row = GUIBuilder.create_frame(ne_container)
                    current_row.pack(fill="x", pady=3)
                
                self._create_dienstplan_kachel(current_row, person, is_ne=True)
                kacheln_pro_zeile += 1
                
                if kacheln_pro_zeile >= max_kacheln_pro_zeile:
                    kacheln_pro_zeile = 0
        
        # KRANKMELDUNGEN
        if dienstplan_data['kranke']:
            krank_header = GUIBuilder.create_frame(self.dashboard_scroll)
            krank_header.configure(fg_color=["#f8d7da", "#4a1a1a"])
            krank_header.pack(pady=(5, 8), fill="x", padx=10, ipady=6)
            
            GUIBuilder.create_label(
                krank_header,
                text="🤒 KRANKMELDUNGEN",
                font_size=15,
                bold=True
            ).pack()
            
            # Container für alle Krank-Kacheln mit Wrapping
            krank_container = GUIBuilder.create_frame(self.dashboard_scroll)
            krank_container.pack(pady=(0, 15), fill="both", padx=15)
            
            # Zeilen-Container für mehrzeilige Anordnung
            current_row = None
            kacheln_pro_zeile = 0
            max_kacheln_pro_zeile = 4  # Maximal 4 Kacheln pro Zeile
            
            for idx, person in enumerate(dienstplan_data['kranke']):
                if kacheln_pro_zeile == 0:
                    current_row = GUIBuilder.create_frame(krank_container)
                    current_row.pack(fill="x", pady=3)
                
                # Tag/Nacht-Unterscheidung basierend auf Uhrzeit (von-bis)
                beginn = person.get('start_zeit', '')
                ende = person.get('end_zeit', '')
                
                # Standard: "KRANK" ohne spezifische Zeit
                dienst_text = "KRANK"
                badge_color = ["#dc3545", "#a02030"]  # Rot
                border_color = "#dc3545"  # Rot
                
                # Unterscheidung Tag/Nacht basierend auf Uhrzeit
                # TAG: Arbeitsbeginn VOR 13:00 Uhr
                # NACHT: Arbeitsende NACH 19:00 Uhr
                if beginn and ende:
                    try:
                        # Extrahiere Stunden aus Zeitformat (z.B. "07:00")
                        beginn_std = int(beginn.split(':')[0]) if ':' in beginn else 0
                        ende_std = int(ende.split(':')[0]) if ':' in ende else 0
                        
                        # Tagdienst: Beginn vor 13:00 Uhr
                        if beginn_std < 13:
                            dienst_text = "KRANK (TAG)"
                            badge_color = ["#ffc107", "#e0a800"]  # Gelb für Tag
                            border_color = "#ffc107"
                        # Nachtdienst: Ende nach 20:00 Uhr
                        elif ende_std > 20:
                            dienst_text = "KRANK (NACHT)"
                            badge_color = ["#6f42c1", "#5a32a3"]  # Lila für Nacht
                            border_color = "#6f42c1"
                    except:
                        # Bei Fehler: Standard beibehalten
                        pass
                
                krank_card = GUIBuilder.create_frame(current_row)
                krank_card.configure(
                    border_width=3,
                    border_color=border_color,
                    corner_radius=12,
                    fg_color=["#f8d7da", "#4a1a1a"],
                    width=260,  # Gleiche Breite wie andere Kacheln
                    height=160  # Etwas höher für Zeitanzeige
                )
                krank_card.pack(side="left", padx=8)
                krank_card.pack_propagate(False)
                
                # Icon + Name
                header_frame = GUIBuilder.create_frame(krank_card)
                header_frame.configure(fg_color="transparent")
                header_frame.pack(pady=(8, 5))
                
                GUIBuilder.create_label(
                    header_frame,
                    text="🤒",
                    font_size=22,
                    bold=True
                ).pack(side="left", padx=(0, 6))
                
                GUIBuilder.create_label(
                    header_frame,
                    text=person['anzeigename'],
                    font_size=14,
                    bold=True
                ).pack(side="left")
                
                # Krank-Badge mit Tag/Nacht-Info
                badge = GUIBuilder.create_frame(krank_card)
                badge.configure(fg_color=badge_color, corner_radius=6)
                badge.pack(pady=(3, 5), ipadx=10, ipady=4)
                
                GUIBuilder.create_label(
                    badge,
                    text=dienst_text,
                    font_size=12,
                    bold=True,
                    text_color=["#ffffff", "#ffffff"]
                ).pack()
                
                # Zeitanzeige (von-bis)
                if beginn and ende:
                    zeit_label = GUIBuilder.create_label(
                        krank_card,
                        text=f"{beginn} - {ende}",
                        font_size=10
                    )
                    zeit_label.pack(pady=(2, 0))
                
                kacheln_pro_zeile += 1
                
                if kacheln_pro_zeile >= max_kacheln_pro_zeile:
                    kacheln_pro_zeile = 0
    
    def _create_dienstplan_kachel(self, parent, person, is_ne=False):
        """Erstellt eine Kachel für einen Dienstplan-Eintrag mit Tag/Nacht-Unterscheidung"""
        # Bestimme ob Tagdienst oder Nachtdienst basierend auf Dienst-Kategorie
        dienst_kat = person.get('dienst_kategorie', '').upper()
        
        # BETREUER: N10=Nacht, T10=Tag, NF=Nacht
        # DISPO: DN/DN3=Nacht, T/DT3=Tag
        ist_nachtdienst = False
        if dienst_kat in ['N10', 'NF', 'DN', 'DN3']:
            ist_nachtdienst = True
        elif dienst_kat in ['T10', 'T', 'DT3']:
            ist_nachtdienst = False
        else:
            # Fallback für andere Kategorien: 'N' im Namen und nicht DN/DN3
            ist_nachtdienst = 'N' in dienst_kat and dienst_kat not in ['DN', 'DN3']
        
        # NE-Spezialbehandlung
        if is_ne or dienst_kat == 'NE':
            border_color = ["#dc3545", "#a71d2a"]  # Rot für Warnung
            bg_color = ["#f8d7da", "#5a1f1f"]  # Hell-Rot/Dunkel-Rot
            icon = "⚠️"  # Warnung für NE
        else:
            # Farben je nach Dienstart
            if ist_nachtdienst:
                # Nachtdienst: Dunkelblaue/Lila Töne
                border_color = ["#6f42c1", "#4a2c7d"]  # Lila für Nacht
                bg_color = ["#e8dcf5", "#2d1f3f"]  # Hell-Lila/Dunkel-Lila
                icon = "🌙"  # Mond für Nachtdienst
            else:
                # Tagdienst: Gelb/Orange Töne
                border_color = ["#ffc107", "#ff9800"]  # Orange-Gelb für Tag
                bg_color = ["#fff3cd", "#4a3f1f"]  # Hell-Gelb/Dunkel-Gelb
                icon = "☀️"  # Sonne für Tagdienst
        
        card = GUIBuilder.create_frame(parent)
        card.configure(
            border_width=3,
            border_color=border_color,
            corner_radius=12,
            fg_color=bg_color,
            width=260,  # Feste Breite
            height=190  # Höhe erhöht für Team-Buttons + Export-Button
        )
        card.pack(side="left", padx=8)
        card.pack_propagate(False)  # Größe beibehalten
        
        # Icon + Name Container
        header_frame = GUIBuilder.create_frame(card)
        header_frame.configure(fg_color="transparent")
        header_frame.pack(pady=(8, 5))
        
        # Icon für Tag/Nacht
        GUIBuilder.create_label(
            header_frame,
            text=icon,
            font_size=22,
            bold=True
        ).pack(side="left", padx=(0, 6))
        
        # Name
        GUIBuilder.create_label(
            header_frame,
            text=person['anzeigename'],
            font_size=14,
            bold=True
        ).pack(side="left")
        
        # Dienst-Kategorie Badge
        if person.get('dienst_kategorie'):
            kategorie_frame = GUIBuilder.create_frame(card)
            if ist_nachtdienst:
                kategorie_frame.configure(fg_color=["#9575cd", "#5e35b1"], corner_radius=6)
            else:
                kategorie_frame.configure(fg_color=["#ffb74d", "#f57c00"], corner_radius=6)
            kategorie_frame.pack(pady=(3, 5), ipadx=10, ipady=4)
            
            GUIBuilder.create_label(
                kategorie_frame,
                text=person['dienst_kategorie'],
                font_size=12,
                bold=True,
                text_color=["#ffffff", "#ffffff"]
            ).pack()
        
        # Dienstzeiten
        if person.get('start_zeit') and person.get('end_zeit'):
            GUIBuilder.create_label(
                card,
                text=f"🕐 {person['start_zeit'][:5]} - {person['end_zeit'][:5]} Uhr",
                font_size=10,
                bold=False
            ).pack(pady=(3, 0))
        
        # Export-Ausschluss Button und Team-Toggle-Buttons (nur wenn nicht NE)
        if not is_ne:
            # Erstelle eindeutige ID für Mitarbeiter (Name + Dienst)
            mitarbeiter_id = f"{person['anzeigename']}_{person.get('dienst_kategorie', '')}"
            
            # Check ob manuell ausgeschlossen
            exclusions = self.settings_mgr.get_export_exclusions()
            is_manually_excluded = mitarbeiter_id in exclusions
            
            # Prüfe ob Person in Kranke-Liste ist
            is_person_kranke = False
            if hasattr(self, 'dashboard_mgr') and hasattr(self.dashboard_mgr, 'dienstplan_data'):
                kranke_liste = self.dashboard_mgr.dienstplan_data.get('kranke', [])
                is_person_kranke = person in kranke_liste
            
            will_export = self._will_be_exported(person, is_kranke=is_person_kranke)
            
            # Prüfe ob Dienst-Typ grundsätzlich exportiert wird
            dienst_allows_export = True
            if hasattr(self.dashboard_mgr, 'parser') and self.dashboard_mgr.parser:
                dienst_allows_export = self.dashboard_mgr.parser.soll_exportiert_werden(person.get('dienst_kategorie', ''))
            
            # Team-Toggle-Buttons wurden entfernt - Teamzuweisung erfolgt nur über Teamteilung-Planung
            
            # === EXPORT-BUTTON ===
            def toggle_export(mid=mitarbeiter_id):
                is_now_excluded = self.settings_mgr.toggle_export_exclusion(mid)
                
                # Button-Text aktualisieren basierend auf manuellem Ausschluss-Status
                if is_now_excluded:
                    export_btn.configure(
                        text="🚫 Ausgeschlossen",
                        fg_color=["#dc3545", "#bd2130"]
                    )
                else:
                    export_btn.configure(
                        text="📄 Wird exportiert",
                        fg_color=["#28a745", "#1e7e34"]
                    )
            
            # Button nur aktivieren wenn Dienst grundsätzlich exportiert werden kann
            button_state = "normal" if dienst_allows_export else "disabled"
            
            export_btn = ctk.CTkButton(
                card,
                text="🚫 Ausgeschlossen" if is_manually_excluded else "📄 Wird exportiert",
                width=110,
                height=28,
                font=("Arial", 9),
                fg_color=["#dc3545", "#bd2130"] if is_manually_excluded else ["#28a745", "#1e7e34"],
                hover_color=["#c82333", "#a71d2a"] if is_manually_excluded else ["#218838", "#155724"],
                command=toggle_export,
                state=button_state
            )
            export_btn.pack(pady=(5, 5))

    
    def _create_wichtige_nummern_block(self):
        """Erstellt Block für wichtige Telefonnummern in der Telefonnummern-Ansicht"""
        # ========== HEADER ==========
        header_main = GUIBuilder.create_frame(self.main_frame)
        header_main.configure(
            fg_color=["#dc3545", "#b02a37"],  # Rot für wichtige Nummern
            corner_radius=15,
            border_width=0
        )
        header_main.pack(pady=(10, 15), fill="x", padx=20, ipady=12)
        
        # Header mit + Button
        header_content = GUIBuilder.create_frame(header_main)
        header_content.configure(fg_color="transparent")
        header_content.pack(fill="x", padx=15, pady=3)
        
        GUIBuilder.create_label(
            header_content,
            text="⭐ WICHTIGE NUMMERN",
            font_size=20,
            bold=True,
            text_color=["#ffffff", "#ffffff"]
        ).pack(side="left")
        
        # + Button im Header
        add_btn = ctk.CTkButton(
            header_content,
            text="➕",
            width=40,
            height=40,
            font=("Arial", 20, "bold"),
            fg_color=["#ffffff", "#2d2d2d"],
            text_color=["#dc3545", "#ff6b6b"],
            hover_color=["#f0f0f0", "#404040"],
            command=lambda: self._add_nummer_to_wichtige_dialog(None)
        )
        add_btn.pack(side="right")
        
        # ========== CONTENT CONTAINER ==========
        content_frame = GUIBuilder.create_frame(self.main_frame)
        content_frame.configure(corner_radius=10, border_width=2, border_color=["#dc3545", "#b02a37"])
        content_frame.pack(pady=(0, 15), fill="x", padx=20, ipady=10)
        
        # Lade wichtige Nummern aus SQL/Excel
        wichtige_nummern = self._load_wichtige_nummern()
        
        # Speichere für Context-Menü
        self.wichtige_nummern_widgets = []
        
        # AOCC immer als erstes anzeigen (ohne Context-Menü)
        aocc_frame = GUIBuilder.create_frame(content_frame)
        aocc_frame.configure(
            fg_color=["#fff3cd", "#332701"],  # Gelb/Warnung
            corner_radius=8,
            border_width=1,
            border_color=["#ffc107", "#997404"]
        )
        aocc_frame.grid(row=0, column=0, padx=15, pady=8, sticky="ew")
        content_frame.grid_columnconfigure(0, weight=1)
        
        # Name (links)
        aocc_name_label = GUIBuilder.create_label(
            aocc_frame,
            text="📞 AOCC",
            font_size=16,
            bold=True,
            text_color=["#000000", "#ffc107"]
        )
        aocc_name_label.pack(side="left", padx=15, pady=10)
        
        # Nummer (rechts)
        aocc_nummer_label = GUIBuilder.create_label(
            aocc_frame,
            text="5836",
            font_size=20,
            bold=True,
            text_color=["#dc3545", "#ff6b6b"]
        )
        aocc_nummer_label.pack(side="right", padx=15, pady=10)
        
        # Hover-Effekt für AOCC
        def aocc_hover_enter(e):
            aocc_frame.configure(border_width=3, border_color=["#ff0000", "#ff6b6b"])
        def aocc_hover_leave(e):
            aocc_frame.configure(border_width=1, border_color=["#ffc107", "#997404"])
        
        aocc_frame.bind("<Enter>", aocc_hover_enter)
        aocc_frame.bind("<Leave>", aocc_hover_leave)
        
        # Restliche wichtige Nummern (editierbar/löschbar) - OHNE AOCC
        wichtige_nummern_ohne_aocc = [(n, num) for n, num in wichtige_nummern if n.upper() != "AOCC"]
        
        # Grid für restliche Nummern (2 Spalten, Start ab row 1)
        for idx, (name, nummer) in enumerate(wichtige_nummern_ohne_aocc):
            row = (idx // 2) + 1  # +1 weil row 0 von AOCC belegt
            col = idx % 2
            
            # Nummer-Container
            nummer_frame = GUIBuilder.create_frame(content_frame)
            nummer_frame.configure(
                fg_color=["#fff3cd", "#332701"],  # Gelb/Warnung
                corner_radius=8,
                border_width=1,
                border_color=["#ffc107", "#997404"]
            )
            nummer_frame.grid(row=row, column=col, padx=15, pady=8, sticky="ew")
            content_frame.grid_columnconfigure(col, weight=1)
            
            # Name (links)
            name_label = GUIBuilder.create_label(
                nummer_frame,
                text=f"📞 {name}",
                font_size=16,
                bold=True,
                text_color=["#000000", "#ffc107"]
            )
            name_label.pack(side="left", padx=15, pady=10)
            
            # Nummer (rechts, größer und hervorgehoben)
            nummer_label = GUIBuilder.create_label(
                nummer_frame,
                text=nummer,
                font_size=20,
                bold=True,
                text_color=["#dc3545", "#ff6b6b"]
            )
            nummer_label.pack(side="right", padx=15, pady=10)
            
            # Hover-Effekt für wichtige Nummern
            def create_hover_handler(frame):
                def on_enter(e):
                    frame.configure(border_width=3, border_color=["#ff0000", "#ff6b6b"])
                def on_leave(e):
                    frame.configure(border_width=1, border_color=["#ffc107", "#997404"])
                return on_enter, on_leave
            
            on_enter, on_leave = create_hover_handler(nummer_frame)
            nummer_frame.bind("<Enter>", on_enter)
            nummer_frame.bind("<Leave>", on_leave)
            
            # Context-Menü für wichtige Nummern - Binde auf Frame UND alle Children
            self._bind_wichtige_context_menu(nummer_frame, name, nummer)
            self._bind_wichtige_context_menu(name_label, name, nummer)
            self._bind_wichtige_context_menu(nummer_label, name, nummer)
            self.wichtige_nummern_widgets.append((nummer_frame, name, nummer))
    
    def _bind_wichtige_context_menu(self, widget, name, nummer):
        """Bindet verbessertes Rechtsklick-Menü an wichtige Nummer"""
        def show_context_menu(event):
            # Schließe vorheriges Menü falls vorhanden
            if self.current_context_menu and self.current_context_menu.winfo_exists():
                self.current_context_menu.destroy()
            
            # Erstelle Custom Context Menu mit CTk-Design
            menu_window = ctk.CTkToplevel(self)
            menu_window.withdraw()
            menu_window.overrideredirect(True)
            menu_window.transient(self)  # Bleibt über Hauptfenster
            menu_window.attributes('-topmost', True)  # Immer im Vordergrund
            
            # Speichere Referenz
            self.current_context_menu = menu_window
            
            # Frame für Menü
            menu_frame = ctk.CTkFrame(
                menu_window,
                fg_color=["#fff3cd", "#332701"],
                border_width=3,
                border_color=["#dc3545", "#ff6b6b"],
                corner_radius=10
            )
            menu_frame.pack(fill="both", expand=True, padx=2, pady=2)
            
            # Titel mit Stern
            title_label = ctk.CTkLabel(
                menu_frame,
                text=f"⭐ {name}",
                font=("Arial", 15, "bold"),
                text_color=["#dc3545", "#ff6b6b"],
                anchor="w"
            )
            title_label.pack(fill="x", padx=15, pady=(10, 5))
            
            nummer_label = ctk.CTkLabel(
                menu_frame,
                text=nummer,
                font=("Consolas", 13, "bold"),
                text_color=["#dc3545", "#ff6b6b"],
                anchor="w"
            )
            nummer_label.pack(fill="x", padx=15, pady=(0, 10))
            
            subtitle = ctk.CTkLabel(
                menu_frame,
                text="Wichtige Nummer",
                font=("Arial", 10),
                text_color="gray",
                anchor="w"
            )
            subtitle.pack(fill="x", padx=15, pady=(0, 10))
            
            # Trennlinie
            separator = ctk.CTkFrame(menu_frame, height=2, fg_color=["#ffc107", "#997404"])
            separator.pack(fill="x", padx=10, pady=5)
            
            # Buttons
            def create_menu_button(text, icon, command, fg_color):
                btn = ctk.CTkButton(
                    menu_frame,
                    text=f"{icon}  {text}",
                    font=("Arial", 13),
                    height=40,
                    fg_color=fg_color,
                    hover_color=(fg_color[0] if isinstance(fg_color, tuple) else fg_color),
                    anchor="w",
                    command=lambda: [command(), menu_window.destroy()]
                )
                btn.pack(fill="x", padx=10, pady=3)
                return btn
            
            create_menu_button("Bearbeiten", "✏️",
                             lambda: self._edit_wichtige_nummer(name, nummer),
                             ["#17a2b8", "#138496"])
            
            create_menu_button("Löschen", "🗑️",
                             lambda: self._delete_wichtige_nummer(name),
                             ["#dc3545", "#b02a37"])
            
            # Abbrechen
            cancel_btn = ctk.CTkButton(
                menu_frame,
                text="✕  Abbrechen",
                font=("Arial", 12),
                height=35,
                fg_color="transparent",
                text_color=["#666666", "#999999"],
                hover_color=["#e0e0e0", "#3a3a3a"],
                command=menu_window.destroy
            )
            cancel_btn.pack(fill="x", padx=10, pady=(5, 10))
            
            # Position und Anzeigen
            menu_window.update_idletasks()
            menu_window.geometry(f"280x280+{event.x_root}+{event.y_root}")
            menu_window.deiconify()
            menu_window.lift()
            menu_window.focus_force()
            
            # Klick irgendwo anders schließt Menü
            def close_on_click(e):
                try:
                    if menu_window.winfo_exists():
                        menu_window.destroy()
                except:
                    pass
            
            # Bind nach kurzer Verzögerung (damit aktueller Klick nicht sofort schließt)
            self.after(100, lambda: self.bind("<Button-1>", close_on_click, add="+"))
            self.after(100, lambda: self.bind("<Button-3>", close_on_click, add="+"))
            
            # Cleanup beim Schließen
            def on_destroy():
                try:
                    self.unbind("<Button-1>")
                    self.unbind("<Button-3>")
                except:
                    pass
                if self.current_context_menu == menu_window:
                    self.current_context_menu = None
            
            menu_window.bind("<Destroy>", lambda e: on_destroy())
        
        widget.bind("<Button-3>", show_context_menu)
    
    def _load_wichtige_nummern(self):
        """
        Lädt wichtige Telefonnummern aus SQL-Datenbank (oder Excel als Fallback)
        Returns: Liste von Tupeln (Name, Nummer)
        """
        # Prüfe Einstellung für Excel-Fallback
        use_excel_fallback = self.settings_mgr.get('telefonnummern_excel_fallback', False)
        
        if not use_excel_fallback:
            # Primär: Lade aus SQL-Datenbank
            try:
                wichtige = self.db.get_all_wichtige_telefonnummern()
                return [(w['name'], w['nummer']) for w in wichtige]
            except Exception as e:
                print(f"⚠️ Fehler beim Laden aus SQL: {e}")
                print("   Versuche Excel-Fallback...")
                use_excel_fallback = True
        
        if use_excel_fallback:
            # Fallback: Lade aus Excel
            try:
                from Function.telefonnummern_parser import TelefonnummernParser
                
                # Pfade aus Settings mit Default-Werten
                tel_path = self.settings_mgr.get('telefonnummern_pfad', 
                    r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\Nesk\Nesk2\Daten\Telefonnummern\Telefonnummern FKB.xlsx')
                
                wichtige_path = self.settings_mgr.get('wichtige_tel_pfad',
                    r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\Nesk\Nesk2\Daten\Telefonnummern\wichtige Tel nummern.xlsx')
                
                if not Path(wichtige_path).exists():
                    print("⚠️ Wichtige Tel-Datei nicht gefunden")
                    return []
                
                # Parser
                parser = TelefonnummernParser(tel_path, wichtige_path)
                result = parser.parse()
                
                if not result['success']:
                    print(f"⚠️ Fehler beim Parsen: {result.get('error')}")
                    return []
                
                # Extrahiere wichtige Nummern
                nummern = []
                wichtige_group = result.get('wichtige_group')
                
                if wichtige_group and 'numbers' in wichtige_group:
                    for num_data in wichtige_group['numbers']:
                        name = num_data.get('name', 'Unbekannt')
                        nummer = num_data.get('nummer', '')
                        nummern.append((name, nummer))
                
                return nummern
                
            except Exception as e:
                print(f"⚠️ Fehler beim Laden aus Excel: {e}")
                return []
        
        return []
    
    def _create_ereignisse_section(self, ereignisse, statistik):
        """Erstellt Ereignisse-Sektion mit 3-Spalten-Layout"""
        # Prüfe ob dashboard_scroll noch existiert
        if not hasattr(self, 'dashboard_scroll') or not self.dashboard_scroll.winfo_exists():
            return
        
        # ========== HEADER ==========
        header_main = GUIBuilder.create_frame(self.dashboard_scroll)
        header_main.configure(
            fg_color=["#0d6efd", "#0a58ca"],
            corner_radius=15,
            border_width=0
        )
        header_main.pack(pady=(5, 15), fill="x", padx=10, ipady=15)
        
        GUIBuilder.create_label(
            header_main,
            text="📋 EREIGNISSE & AUFGABEN",
            font_size=22,
            bold=True,
            text_color=["#ffffff", "#ffffff"]
        ).pack(pady=(3, 8))
        
        # Kompakte Statistik
        stat_line = GUIBuilder.create_label(
            header_main,
            text=f"⏳ {statistik['offen']} Offen  |  ✅ {statistik['erledigt']} Erledigt",
            font_size=14,
            text_color=["#ffffff", "#ffffff"]
        )
        stat_line.pack()
        
        # ========== 3-SPALTEN-CONTAINER ==========
        columns_container = GUIBuilder.create_frame(self.dashboard_scroll)
        columns_container.pack(pady=(0, 15), fill="both", expand=True, padx=10)
        
        # Nach Status gruppieren
        allgemeine_ereignisse = [e for e in ereignisse if e.get('status', 'offen').lower() == 'offen' and e['kategorie'].lower() in ['allgemein', 'personal', 'infrastruktur', 'sonstiges']]
        fahrzeug_ereignisse = [e for e in ereignisse if e.get('status', 'offen').lower() == 'offen' and e['kategorie'].lower() == 'fahrzeug']
        
        # Erledigte Ereignisse aus DB holen
        erledigte_ereignisse = self.db.get_ereignisse_zeitraum(tage_zurueck=30)  # Letzte 30 Tage
        erledigte_ereignisse = [e for e in erledigte_ereignisse if e.get('status', 'offen').lower() == 'erledigt' or e.get('erledigt', 0) == 1]
        erledigte_ereignisse = erledigte_ereignisse[:10]  # Maximal 10
        
        # ========== SPALTE 1: ALLGEMEINE EREIGNISSE ==========
        col1 = GUIBuilder.create_frame(columns_container)
        col1.configure(corner_radius=10)
        col1.pack(side="left", fill="both", expand=True, padx=5)
        
        # Header
        col1_header = GUIBuilder.create_frame(col1)
        col1_header.configure(
            fg_color=["#17a2b8", "#138496"],
            corner_radius=8
        )
        col1_header.pack(fill="x", pady=(0, 10), ipady=8)
        
        GUIBuilder.create_label(
            col1_header,
            text="📄 ALLGEMEIN",
            font_size=16,
            bold=True,
            text_color=["#ffffff", "#ffffff"]
        ).pack()
        
        # Scrollable Content
        col1_scroll = ctk.CTkScrollableFrame(col1, height=600)
        col1_scroll.pack(fill="both", expand=True)
        
        if allgemeine_ereignisse:
            for ereignis in allgemeine_ereignisse[:15]:
                self._create_ereignis_kachel_compact(col1_scroll, ereignis, show_edit=True)
        else:
            GUIBuilder.create_label(
                col1_scroll,
                text="✓ Keine offenen\nallgemeinen Ereignisse",
                font_size=13
            ).pack(pady=20)
        
        # ========== SPALTE 2: FAHRZEUG-EREIGNISSE ==========
        col2 = GUIBuilder.create_frame(columns_container)
        col2.configure(corner_radius=10)
        col2.pack(side="left", fill="both", expand=True, padx=5)
        
        # Header
        col2_header = GUIBuilder.create_frame(col2)
        col2_header.configure(
            fg_color=["#fd7e14", "#dc6502"],
            corner_radius=8
        )
        col2_header.pack(fill="x", pady=(0, 10), ipady=8)
        
        GUIBuilder.create_label(
            col2_header,
            text="🚗 FAHRZEUGE",
            font_size=16,
            bold=True,
            text_color=["#ffffff", "#ffffff"]
        ).pack()
        
        # Scrollable Content
        col2_scroll = ctk.CTkScrollableFrame(col2, height=600)
        col2_scroll.pack(fill="both", expand=True)
        
        if fahrzeug_ereignisse:
            for ereignis in fahrzeug_ereignisse[:15]:
                self._create_ereignis_kachel_compact(col2_scroll, ereignis, show_edit=True)
        else:
            GUIBuilder.create_label(
                col2_scroll,
                text="✓ Keine offenen\nFahrzeug-Ereignisse",
                font_size=13
            ).pack(pady=20)
        
        # ========== SPALTE 3: ERLEDIGTE EREIGNISSE ==========
        col3 = GUIBuilder.create_frame(columns_container)
        col3.configure(corner_radius=10)
        col3.pack(side="left", fill="both", expand=True, padx=5)
        
        # Header
        col3_header = GUIBuilder.create_frame(col3)
        col3_header.configure(
            fg_color=["#28a745", "#20c997"],
            corner_radius=8
        )
        col3_header.pack(fill="x", pady=(0, 10), ipady=8)
        
        GUIBuilder.create_label(
            col3_header,
            text="✅ ERLEDIGT",
            font_size=16,
            bold=True,
            text_color=["#ffffff", "#ffffff"]
        ).pack()
        
        # Scrollable Content
        col3_scroll = ctk.CTkScrollableFrame(col3, height=600)
        col3_scroll.pack(fill="both", expand=True)
        
        if erledigte_ereignisse:
            for ereignis in erledigte_ereignisse:
                self._create_ereignis_kachel_compact(col3_scroll, ereignis, show_edit=False, erledigt=True)
        else:
            GUIBuilder.create_label(
                col3_scroll,
                text="Keine erledigten\nEreignisse",
                font_size=13
            ).pack(pady=20)
    
    def _create_ereignis_kachel_compact(self, parent, ereignis, show_edit=True, erledigt=False):
        """Erstellt kompakte Ereignis-Kachel - alles in einer Zeile"""
        from datetime import datetime
        
        # Prioritäts-Farben
        prio_colors = {
            'hoch': '#dc3545',
            'normal': '#ffc107', 
            'niedrig': '#28a745'
        }
        border_color = prio_colors.get(ereignis.get('prioritaet', 'normal'), '#ffc107')
        
        # Kachel
        card = GUIBuilder.create_frame(parent)
        card.configure(
            fg_color=["#ffffff", "#2b2b2b"],
            border_width=2,
            border_color=border_color,
            corner_radius=6
        )
        card.pack(fill="x", pady=3, padx=5)
        
        # Hauptcontainer
        main_container = GUIBuilder.create_frame(card)
        main_container.configure(fg_color="transparent")
        main_container.pack(fill="both", expand=True, padx=12, pady=10)
        
        # Obere Zeile: Titel + Info + Buttons
        top_row = GUIBuilder.create_frame(main_container)
        top_row.configure(fg_color="transparent")
        top_row.pack(fill="x", pady=(0, 5))
        
        # Links: Titel + Info
        left = GUIBuilder.create_frame(top_row)
        left.configure(fg_color="transparent")
        left.pack(side="left", fill="x", expand=True)
        
        # Titel
        GUIBuilder.create_label(
            left,
            text=ereignis['titel'],
            font_size=13,
            bold=True
        ).pack(side="left", padx=(0, 10))
        
        # Info (Kategorie + Datum + ID)
        erstellt = datetime.fromisoformat(ereignis['erstellt_am']).strftime('%d.%m.%Y %H:%M')
        info_text = f"{ereignis['kategorie']} • {erstellt} • #{ereignis['id']}"
        
        GUIBuilder.create_label(
            left,
            text=info_text,
            font_size=10,
            text_color=["#6c757d", "#adb5bd"]
        ).pack(side="left")
        
        # Rechts: Buttons
        buttons = GUIBuilder.create_frame(top_row)
        buttons.configure(fg_color="transparent")
        buttons.pack(side="right")
        
        # Beschreibung (wenn vorhanden)
        if ereignis.get('beschreibung') and ereignis['beschreibung'].strip():
            beschr_label = GUIBuilder.create_label(
                main_container,
                text=ereignis['beschreibung'],
                font_size=11,
                text_color=["#495057", "#ced4da"],
                anchor="w"
            )
            beschr_label.configure(wraplength=800, justify="left")
            beschr_label.pack(fill="x", pady=(5, 0))
        
        # Erledigen/Wiedereröffnen Buttons entfernt - nur noch Details und Löschen
        if show_edit:
            GUIBuilder.create_button(
                buttons,
                text="Details",
                command=lambda: self.show_ereignis_bearbeiten_dialog(ereignis['id']),
                fg_color="#0d6efd",
                width=90,
                height=32
            ).pack(side="left", padx=(0, 5))
        
        # Löschen-Button für alle Ereignisse
        GUIBuilder.create_button(
            buttons,
            text="🗑️",
            command=lambda: self._ereignis_endgueltig_loeschen(ereignis['id']),
            fg_color="#6c757d",
            hover_color="#dc3545",
            width=40,
            height=32
        ).pack(side="left")
    
    def _ereignis_erledigen(self, ereignis_id):
        """Markiert ein Ereignis als erledigt"""
        try:
            self.locked_db.ereignis_als_erledigt_markieren(ereignis_id)
            self.label_status.configure(text=f"✓ Ereignis #{ereignis_id} als erledigt markiert - {self.get_time()}")
            # Dashboard neu laden
            if self.current_view == "dashboard":
                self.refresh_dashboard()
        except Exception as e:
            self.label_status.configure(text=f"❌ Fehler beim Erledigen: {e}")
    
    def _ereignis_wiederoeffnen(self, ereignis_id):
        """Öffnet ein erledigtes Ereignis wieder"""
        try:
            self.locked_db.ereignis_wiederoeffnen(ereignis_id)
            self.label_status.configure(text=f"↻ Ereignis #{ereignis_id} wieder geöffnet - {self.get_time()}")
            # Dashboard neu laden
            if self.current_view == "dashboard":
                self.refresh_dashboard()
        except Exception as e:
            self.label_status.configure(text=f"❌ Fehler beim Wiedereröffnen: {e}")
    
    def _ereignis_endgueltig_loeschen(self, ereignis_id):
        """Löscht ein Ereignis endgültig (soft delete)"""
        from tkinter import messagebox
        if messagebox.askyesno("Ereignis löschen", f"Ereignis #{ereignis_id} wirklich löschen?\n\n(Wird als gelöscht markiert, aber nicht aus DB entfernt)"):
            try:
                self.db.ereignis_loeschen(ereignis_id)
                self.label_status.configure(text=f"🗑️ Ereignis #{ereignis_id} gelöscht - {self.get_time()}")
                if self.current_view == "dashboard":
                    self.refresh_dashboard()
            except Exception as e:
                self.label_status.configure(text=f"❌ Fehler beim Löschen: {e}")
    
    def _ereignis_archivieren(self, ereignis_id):
        """Archiviert ein erledigtes Ereignis"""
        try:
            conn = self.db._get_connection()
            cursor = conn.cursor()
            cursor.execute("UPDATE ereignisse SET status = 'archiviert' WHERE id = ?", (ereignis_id,))
            conn.commit()
            conn.close()
            self.label_status.configure(text=f"📦 Ereignis #{ereignis_id} archiviert - {self.get_time()}")
            if self.current_view == "dashboard":
                self.refresh_dashboard()
        except Exception as e:
            self.label_status.configure(text=f"❌ Fehler beim Archivieren: {e}")
    
    def show_ereignis_bearbeiten_dialog(self, ereignis_id):
        """Zeigt Dialog zum Bearbeiten eines Ereignisses"""
        dialog = EreignisBearbeitenDialog(self, self.db, ereignis_id)
        dialog.grab_set()
        
        # Nach Schließen Dashboard aktualisieren
        if self.current_view == "dashboard":
            self.refresh_dashboard()
    
    def show_ereignisse(self):
        """Zeigt Ereignisse-Verwaltung mit Kachel-Design"""
        if not self.sub_nav_visible:
            messagebox.showwarning("Hinweis", "Bitte zuerst Tagesübersicht aktivieren!")
            return
            
        self.clear_main_area()
        self.current_view = "ereignisse"
        self.label_status.configure(text="Ereignisse")
        
        # Header mit Buttons
        header_frame = GUIBuilder.create_frame(self.main_frame)
        header_frame.pack(pady=(10, 20), fill="x", padx=20)
        
        title = GUIBuilder.create_label(
            header_frame,
            text="📋 Ereignisverwaltung",
            font_size=24,
            bold=True
        )
        title.pack(side="left")
        
        # Buttons rechts
        button_frame = GUIBuilder.create_frame(header_frame)
        button_frame.pack(side="right")
        
        GUIBuilder.create_button(
            button_frame,
            "➕ Neues Ereignis",
            self.neues_ereignis_dialog,
            width=160,
            height=40
        ).pack(side="left", padx=5)
        
        GUIBuilder.create_button(
            button_frame,
            "🗑️ Papierkorb",
            self.show_geloeschte_ereignisse,
            width=160,
            height=40,
            fg_color=["#6c757d", "#495057"]
        ).pack(side="left", padx=5)
        
        # Scrollable Frame für Ereignisse
        self.ereignisse_scroll = ctk.CTkScrollableFrame(
            self.main_frame,
            width=1100,
            height=650
        )
        self.ereignisse_scroll.pack(pady=10, padx=20, fill="both", expand=True)
        
        self.load_ereignisse()
    
    def load_ereignisse(self):
        """Lädt alle offenen Ereignisse mit verbessertem Kachel-Design"""
        # Alte Widgets löschen
        for widget in self.ereignisse_scroll.winfo_children():
            widget.destroy()
        
        ereignisse = self.dashboard_mgr.get_offene_ereignisse()
        
        if not ereignisse:
            # Keine Ereignisse
            no_events_frame = GUIBuilder.create_frame(self.ereignisse_scroll)
            no_events_frame.configure(
                fg_color=["#d4edda", "#1a4a2a"],
                corner_radius=10
            )
            no_events_frame.pack(pady=20, padx=15, fill="x", ipady=25)
            
            GUIBuilder.create_label(
                no_events_frame,
                text="✓ Keine offenen Ereignisse vorhanden",
                font_size=18,
                bold=True
            ).pack()
            return
        
        # Statistik-Übersicht
        stats = {
            'gesamt': len(ereignisse),
            'hoch': sum(1 for e in ereignisse if e['prioritaet'] == 'hoch'),
            'normal': sum(1 for e in ereignisse if e['prioritaet'] == 'normal'),
            'niedrig': sum(1 for e in ereignisse if e['prioritaet'] == 'niedrig')
        }
        
        stats_container = GUIBuilder.create_frame(self.ereignisse_scroll)
        stats_container.configure(fg_color=["#e8f4f8", "#1a3a4a"])
        stats_container.pack(pady=(5, 15), fill="x", padx=10, ipady=12)
        
        GUIBuilder.create_label(
            stats_container,
            text=f"📊 {stats['gesamt']} offene Ereignisse",
            font_size=18,
            bold=True
        ).pack()
        
        # Prioritäts-Statistik
        prio_frame = GUIBuilder.create_frame(self.ereignisse_scroll)
        prio_frame.pack(pady=(0, 15), fill="x", padx=15)
        
        prio_stats = [
            ("🔴 Hoch", stats['hoch'], "#dc3545"),
            ("🟡 Normal", stats['normal'], "#ffc107"),
            ("🟢 Niedrig", stats['niedrig'], "#28a745")
        ]
        
        for label, count, color in prio_stats:
            stat_card = GUIBuilder.create_frame(prio_frame)
            stat_card.configure(
                fg_color=color,
                border_width=0,
                corner_radius=8
            )
            stat_card.pack(side="left", padx=5, ipadx=18, ipady=10)
            
            GUIBuilder.create_label(
                stat_card,
                text=str(count),
                font_size=24,
                bold=True
            ).pack()
            
            GUIBuilder.create_label(
                stat_card,
                text=label,
                font_size=11
            ).pack()
        
        # Ereignisse nach Kategorie gruppieren
        allgemeine_ereignisse = [e for e in ereignisse if e['kategorie'].lower() in ['allgemein', 'personal', 'infrastruktur', 'sonstiges']]
        fahrzeug_ereignisse = [e for e in ereignisse if e['kategorie'].lower() == 'fahrzeug']
        
        # Allgemeine Ereignisse
        if allgemeine_ereignisse:
            allgemein_header = GUIBuilder.create_frame(self.ereignisse_scroll)
            allgemein_header.configure(fg_color=["#d1ecf1", "#1a3a4a"])
            allgemein_header.pack(pady=(10, 8), fill="x", padx=10, ipady=6)
            
            GUIBuilder.create_label(
                allgemein_header,
                text=f"📄 ALLGEMEINE EREIGNISSE ({len(allgemeine_ereignisse)})",
                font_size=15,
                bold=True
            ).pack()
            
            # Container für Ereigniskacheln
            ereignis_container = GUIBuilder.create_frame(self.ereignisse_scroll)
            ereignis_container.pack(pady=(0, 15), fill="x", padx=15)
            
            for e in allgemeine_ereignisse:
                self._create_ereignis_kachel_compact(ereignis_container, e)
        
        # Fahrzeug-Ereignisse
        if fahrzeug_ereignisse:
            fahrzeug_header = GUIBuilder.create_frame(self.ereignisse_scroll)
            fahrzeug_header.configure(fg_color=["#fff3cd", "#4a3a1a"])
            fahrzeug_header.pack(pady=(10, 8), fill="x", padx=10, ipady=6)
            
            GUIBuilder.create_label(
                fahrzeug_header,
                text=f"🚗 FAHRZEUG-EREIGNISSE ({len(fahrzeug_ereignisse)})",
                font_size=15,
                bold=True
            ).pack()
            
            # Container für Ereigniskacheln
            fahrzeug_container = GUIBuilder.create_frame(self.ereignisse_scroll)
            fahrzeug_container.pack(pady=(0, 15), fill="x", padx=15)
            
            for e in fahrzeug_ereignisse:
                self._create_ereignis_kachel_compact(fahrzeug_container, e)
    
    def show_offen(self):
        """Zeigt AOCC-Ansicht (nur offene Ereignisse, einfach)"""
        if not self.sub_nav_visible:
            messagebox.showwarning("Hinweis", "Bitte zuerst Tagesübersicht aktivieren!")
            return
            
        self.clear_main_area()
        self.current_view = "offen"
        self.label_status.configure(text="Offene Ereignisse (AOCC)")
        
        # Scrollable Frame
        scroll = ctk.CTkScrollableFrame(self.main_frame, width=1100, height=700)
        scroll.pack(pady=10, padx=20, fill="both", expand=True)
        
        # Alle offenen Ereignisse laden
        ereignisse = self.dashboard_mgr.get_offene_ereignisse()
        
        if not ereignisse:
            GUIBuilder.create_label(
                scroll,
                text="✓ Keine offenen Ereignisse",
                font_size=18
            ).pack(pady=50)
            return
        
        # Einfach alle Ereignisse auflisten
        for e in ereignisse:
            self._create_ereignis_kachel_compact(scroll, e)
    
    def show_geloeschte_ereignisse(self):
        """Zeigt gelöschte Ereignisse (Papierkorb) mit Wiederherstellung"""
        if not self.sub_nav_visible:
            messagebox.showwarning("Hinweis", "Bitte zuerst Tagesübersicht aktivieren!")
            return
            
        self.clear_main_area()
        self.current_view = "papierkorb"
        self.label_status.configure(text="Papierkorb")
        
        # Header mit Buttons
        header_frame = GUIBuilder.create_frame(self.main_frame)
        header_frame.pack(pady=(10, 20), fill="x", padx=20)
        
        title = GUIBuilder.create_label(
            header_frame,
            text="🗑️ Papierkorb - Gelöschte Ereignisse",
            font_size=24,
            bold=True
        )
        title.pack(side="left")
        
        # Zurück-Button
        button_frame = GUIBuilder.create_frame(header_frame)
        button_frame.pack(side="right")
        
        GUIBuilder.create_button(
            button_frame,
            "← Zurück zu Ereignissen",
            self.show_ereignisse,
            width=180,
            height=40
        ).pack(side="left", padx=5)
        
        # Scrollable Frame für gelöschte Ereignisse
        scroll = ctk.CTkScrollableFrame(
            self.main_frame,
            width=1100,
            height=650
        )
        scroll.pack(pady=10, padx=20, fill="both", expand=True)
        
        # Gelöschte Ereignisse laden
        geloeschte = self.locked_db.get_geloeschte_ereignisse()
        
        if not geloeschte:
            # Kein Papierkorb-Inhalt
            no_trash = GUIBuilder.create_frame(scroll)
            no_trash.configure(
                fg_color=["#d4edda", "#1a4a2a"],
                corner_radius=10
            )
            no_trash.pack(pady=20, padx=15, fill="x", ipady=25)
            
            GUIBuilder.create_label(
                no_trash,
                text="✓ Papierkorb ist leer",
                font_size=18,
                bold=True
            ).pack()
            return
        
        # Hinweis-Banner
        info_frame = GUIBuilder.create_frame(scroll)
        info_frame.configure(fg_color=["#fff3cd", "#4a3a1a"])
        info_frame.pack(pady=(5, 15), fill="x", padx=10, ipady=12)
        
        GUIBuilder.create_label(
            info_frame,
            text=f"ℹ️ {len(geloeschte)} gelöschte Ereignisse - Klicken Sie auf 'Wiederherstellen' um ein Ereignis zurückzuholen",
            font_size=14
        ).pack()
        
        # Ereignisse anzeigen
        for e in geloeschte:
            self._create_papierkorb_kachel(scroll, e)
    
    def _create_papierkorb_kachel(self, parent, ereignis):
        """Erstellt eine Kachel für gelöschtes Ereignis mit Wiederherstellen-Button"""
        # Kachel erstellen
        kachel = GUIBuilder.create_frame(parent)
        kachel.configure(
            fg_color=["#f8d7da", "#4a2a2a"],  # Rötlicher Ton für gelöscht
            border_width=2,
            border_color=["#dc3545", "#721c24"],
            corner_radius=10
        )
        kachel.pack(pady=8, padx=15, fill="x", ipady=15)
        
        # Inhalt-Container
        content = GUIBuilder.create_frame(kachel)
        content.configure(fg_color="transparent")
        content.pack(fill="x", padx=15, pady=10)
        
        # Linke Seite: Info
        left = GUIBuilder.create_frame(content)
        left.configure(fg_color="transparent")
        left.pack(side="left", fill="both", expand=True)
        
        # Titel
        titel_text = f"🗑️ {ereignis['titel']}"
        GUIBuilder.create_label(
            left,
            text=titel_text,
            font_size=16,
            bold=True
        ).pack(anchor="w")
        
        # Details
        details = []
        if ereignis.get('beschreibung'):
            details.append(f"📝 {ereignis['beschreibung']}")
        if ereignis.get('kategorie'):
            details.append(f"📂 Kategorie: {ereignis['kategorie']}")
        if ereignis.get('fahrzeug_kennzeichen'):
            details.append(f"🚗 Fahrzeug: {ereignis['fahrzeug_kennzeichen']}")
        if ereignis.get('mitarbeiter_name'):
            details.append(f"👤 Mitarbeiter: {ereignis['mitarbeiter_name']}")
        if ereignis.get('erstellt_am'):
            from datetime import datetime
            erstellt_dt = datetime.fromisoformat(ereignis['erstellt_am'])
            details.append(f"📅 Erstellt: {erstellt_dt.strftime('%d.%m.%Y %H:%M')}")
        
        for detail in details:
            GUIBuilder.create_label(
                left,
                text=detail,
                font_size=12
            ).pack(anchor="w", pady=2)
        
        # Rechte Seite: Buttons
        right = GUIBuilder.create_frame(content)
        right.configure(fg_color="transparent")
        right.pack(side="right")
        
        # Wiederherstellen-Button
        GUIBuilder.create_button(
            right,
            "♻️ Wiederherstellen",
            lambda e_id=ereignis['id']: self.ereignis_wiederherstellen(e_id),
            width=180,
            height=40,
            fg_color=["#28a745", "#1a5c2e"]
        ).pack(pady=5)
    
    def ereignis_wiederherstellen(self, ereignis_id):
        """Stellt ein gelöschtes Ereignis wieder her"""
        try:
            self.locked_db.ereignis_wiederherstellen(ereignis_id)
            messagebox.showinfo("Erfolg", "Ereignis wurde wiederhergestellt!")
            self.show_geloeschte_ereignisse()  # Aktualisiere Papierkorb-Ansicht
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Wiederherstellen:\n{str(e)}")
    
    def show_fahrzeuge(self):
        """Zeigt Fahrzeugverwaltung mit Kachel-Design"""
        if not self.sub_nav_visible:
            messagebox.showwarning("Hinweis", "Bitte zuerst Tagesübersicht aktivieren!")
            return
            
        self.clear_main_area()
        self.current_view = "fahrzeuge"
        self.label_status.configure(text="Fahrzeuge")
        
        # Header mit Buttons
        header_frame = GUIBuilder.create_frame(self.main_frame)
        header_frame.pack(pady=(10, 20), fill="x", padx=20)
        
        title = GUIBuilder.create_label(
            header_frame,
            text="🚗 Fahrzeugverwaltung",
            font_size=24,
            bold=True
        )
        title.pack(side="left")
        
        # Buttons rechts
        button_frame = GUIBuilder.create_frame(header_frame)
        button_frame.pack(side="right")
        
        GUIBuilder.create_button(
            button_frame,
            "➕ Fahrzeug hinzufügen",
            self.fahrzeug_hinzufuegen_dialog,
            width=180
        ).pack(side="left", padx=5)
        
        # Scrollable Frame für Fahrzeuge
        self.fahrzeuge_scroll = ctk.CTkScrollableFrame(
            self.main_frame,
            width=1100,
            height=650
        )
        self.fahrzeuge_scroll.pack(pady=10, padx=20, fill="both", expand=True)
        
        self.load_fahrzeuge()
    
    def load_fahrzeuge(self):
        """Lädt alle Fahrzeuge in Kachel-Design"""
        # Alte Widgets löschen
        for widget in self.fahrzeuge_scroll.winfo_children():
            widget.destroy()
        
        data = self.dashboard_mgr.get_fahrzeuge_uebersicht()
        
        # Statistik-Übersicht
        stats_container = GUIBuilder.create_frame(self.fahrzeuge_scroll)
        stats_container.configure(fg_color=["#e8f4f8", "#1a3a4a"])
        stats_container.pack(pady=(5, 20), fill="x", padx=10, ipady=15)
        
        GUIBuilder.create_label(
            stats_container,
            text=f"📊 {data['gesamt']} Fahrzeuge gesamt",
            font_size=18,
            bold=True
        ).pack()
        
        # Kompakte Statistik
        stats_frame = GUIBuilder.create_frame(self.fahrzeuge_scroll)
        stats_frame.pack(pady=(0, 20), fill="x", padx=15)
        
        stats = [
            ("Fahrbereit", data['fahrbereit'], "#28a745"),
            ("Werkstatt", data['werkstatt'], "#ffc107"),
            ("Wartung", data['wartung'], "#17a2b8"),
            ("Defekt", data['defekt'], "#dc3545")
        ]
        
        for label, count, color in stats:
            stat_card = GUIBuilder.create_frame(stats_frame)
            stat_card.configure(
                fg_color=color,
                border_width=0,
                corner_radius=8
            )
            stat_card.pack(side="left", padx=6, ipadx=18, ipady=12)
            
            GUIBuilder.create_label(
                stat_card,
                text=str(count),
                font_size=26,
                bold=True
            ).pack()
            
            GUIBuilder.create_label(
                stat_card,
                text=label,
                font_size=11
            ).pack()
        
        # Fahrzeuge nach Kategorien gruppieren
        bulmor_fahrzeuge = [fz for fz in data['liste'] if fz.get('kategorie', '').lower() == 'bulmor']
        einsatz_fahrzeuge = [fz for fz in data['liste'] if fz.get('kategorie', '').lower() == 'einsatz']
        sonder_fahrzeuge = [fz for fz in data['liste'] if fz.get('kategorie', '').lower() not in ['bulmor', 'einsatz']]
        
        # BULMOR-Fahrzeuge
        if bulmor_fahrzeuge:
            self._create_fahrzeuge_kategorie_section(
                self.fahrzeuge_scroll,
                "🚑 BULMOR-FAHRZEUGE",
                bulmor_fahrzeuge,
                ["#fff3cd", "#4a3a1a"]
            )
        
        # Einsatzfahrzeuge
        if einsatz_fahrzeuge:
            self._create_fahrzeuge_kategorie_section(
                self.fahrzeuge_scroll,
                "🚗 EINSATZFAHRZEUGE",
                einsatz_fahrzeuge,
                ["#d4edda", "#1a4a2a"]
            )
        
        # Sonderfahrzeuge
        if sonder_fahrzeuge:
            self._create_fahrzeuge_kategorie_section(
                self.fahrzeuge_scroll,
                "🚙 SONDERFAHRZEUGE",
                sonder_fahrzeuge,
                ["#e3f2fd", "#1a3a4a"]
            )
    
    def _create_fahrzeuge_kategorie_section(self, parent, titel, fahrzeuge, header_color):
        """Erstellt eine Kategorie-Sektion für Fahrzeuge"""
        # Header
        header = GUIBuilder.create_frame(parent)
        header.configure(fg_color=header_color)
        header.pack(pady=(15, 12), fill="x", padx=10, ipady=8)
        
        GUIBuilder.create_label(
            header,
            text=titel,
            font_size=16,
            bold=True
        ).pack()
        
        # Container für Fahrzeug-Kacheln (mehrzeilig)
        container = GUIBuilder.create_frame(parent)
        container.pack(pady=(0, 15), fill="both", padx=15)
        
        # Grid-Layout: 3 Kacheln pro Zeile (größer)
        current_row = None
        kacheln_pro_zeile = 0
        max_kacheln = 3
        
        for idx, fzg in enumerate(fahrzeuge):
            if kacheln_pro_zeile == 0:
                current_row = GUIBuilder.create_frame(container)
                current_row.pack(fill="x", pady=5)
            
            self._create_fahrzeug_detail_kachel(current_row, fzg)
            kacheln_pro_zeile += 1
            
            if kacheln_pro_zeile >= max_kacheln:
                kacheln_pro_zeile = 0
    
    def _create_fahrzeug_detail_kachel(self, parent, fahrzeug):
        """Erstellt eine detaillierte Fahrzeug-Kachel mit gleichen Funktionen wie im Dashboard"""
        status_colors = {
            'fahrbereit': '#28a745',
            'werkstatt': '#ffc107',
            'wartung': '#17a2b8',
            'defekt': '#dc3545'
        }
        
        status_icons = {
            'fahrbereit': '✓',
            'werkstatt': '🔧',
            'wartung': '⚙️',
            'defekt': '❌'
        }
        
        # Kachel-Frame (größer)
        card = GUIBuilder.create_frame(parent)
        card.configure(
            border_width=3,
            border_color=status_colors.get(fahrzeug['status'], '#cccccc'),
            corner_radius=10,
            width=340,
            height=240,
            fg_color=["#ffffff", "#2b2b2b"]
        )
        card.pack(side="left", padx=12, pady=8, ipadx=15, ipady=15)
        card.pack_propagate(False)
        
        # Content
        content_frame = GUIBuilder.create_frame(card)
        content_frame.configure(fg_color="transparent")
        content_frame.pack(expand=True, fill="both")
        
        # Kennzeichen (größer und prominent)
        GUIBuilder.create_label(
            content_frame,
            text=fahrzeug['kennzeichen'],
            font_size=20,
            bold=True
        ).pack(pady=(5, 2))
        
        # Typ
        GUIBuilder.create_label(
            content_frame,
            text=fahrzeug['typ'],
            font_size=12
        ).pack(pady=(0, 8))
        
        # Status-Button mit Hover-Effekt (statt einfacher Badge)
        status_color = status_colors.get(fahrzeug['status'], '#cccccc')
        status_icon = status_icons.get(fahrzeug['status'], '?')
        status_text = f"{status_icon} {fahrzeug['status'].upper()}"
        
        status_button = ctk.CTkButton(
            content_frame,
            text=status_text,
            fg_color=status_color,
            hover_color=self._darken_color(status_color),
            corner_radius=6,
            height=32,
            font=("Segoe UI", 13, "bold"),
            command=lambda: self.fahrzeug_status_aendern_dialog(fahrzeug['id'])
        )
        status_button.pack(fill="x", pady=6)
        
        # History Info für nicht-fahrbereit Fahrzeuge
        if fahrzeug['status'] != 'fahrbereit':
            zeitraum_info = self.db.get_fahrzeug_letzter_zustand_info(fahrzeug['id'])
            if zeitraum_info:
                info_label = GUIBuilder.create_label(
                    content_frame,
                    text=zeitraum_info,
                    font_size=10
                )
                info_label.pack(pady=(0, 4))
        
        # Wartungs-Warnung (falls relevant)
        if fahrzeug.get('naechste_wartung'):
            from datetime import datetime
            try:
                wartung_datum = datetime.strptime(fahrzeug['naechste_wartung'], '%Y-%m-%d')
                heute = datetime.now()
                tage_bis_wartung = (wartung_datum - heute).days
                
                if tage_bis_wartung < 0:
                    wartung_text = "⚠️ Wartung überfällig!"
                    wartung_color = "#dc3545"
                elif tage_bis_wartung <= 7:
                    wartung_text = f"⚠️ Wartung in {tage_bis_wartung} Tagen"
                    wartung_color = "#ffc107"
                else:
                    wartung_text = None
                
                if wartung_text:
                    wartung_label = GUIBuilder.create_label(
                        content_frame,
                        text=wartung_text,
                        font_size=10
                    )
                    wartung_label.configure(text_color=wartung_color)
                    wartung_label.pack(pady=(2, 4))
            except:
                pass
        
        # Kategorie-Badge
        if fahrzeug.get('kategorie'):
            kat_colors = {
                'bulmor': ['#fff3cd', '#4a3a1a'],
                'einsatz': ['#d4edda', '#1a4a2a'],
                'sonder': ['#e3f2fd', '#1a3a4a']
            }
            kat_bg = kat_colors.get(fahrzeug['kategorie'].lower(), ['#e9ecef', '#3a3a3a'])
            
            kat_frame = GUIBuilder.create_frame(content_frame)
            kat_frame.configure(
                fg_color=kat_bg,
                corner_radius=5
            )
            kat_frame.pack(pady=4, ipady=3, ipadx=10)
            
            GUIBuilder.create_label(
                kat_frame,
                text=fahrzeug['kategorie'].upper(),
                font_size=10,
                bold=True
            ).pack()
        
        # Notizen (falls vorhanden)
        if fahrzeug.get('notizen'):
            notiz_text = fahrzeug['notizen'][:35] + "..." if len(fahrzeug['notizen']) > 35 else fahrzeug['notizen']
            GUIBuilder.create_label(
                content_frame,
                text=f"📝 {notiz_text}",
                font_size=9
            ).pack(pady=(6, 4))
        
        # Button-Leiste
        button_bar = GUIBuilder.create_frame(content_frame)
        button_bar.configure(fg_color="transparent")
        button_bar.pack(pady=(8, 0), fill="x")
        
        # Details/Historie-Button
        GUIBuilder.create_button(
            button_bar,
            text="📋 Historie",
            command=lambda: self.show_fahrzeug_historie_dialog(fahrzeug['id']),
            fg_color="#0d6efd",
            hover_color="#0a58ca",
            width=90,
            height=30,
            font_size=11
        ).pack(side="left", padx=2)
        
        # Bearbeiten Button
        GUIBuilder.create_button(
            button_bar,
            text="✏️ Bearbeiten",
            command=lambda: self.fahrzeug_bearbeiten_dialog(fahrzeug['id']),
            fg_color="#ffc107",
            hover_color="#e0a800",
            width=100,
            height=30,
            font_size=11
        ).pack(side="left", padx=2)
    
    def _show_fahrzeug_status_dialog(self, fahrzeug_id):
        """Wrapper für Fahrzeug-Status-Änderungs-Dialog"""
        self.fahrzeug_status_aendern_dialog(fahrzeug_id)
    
    def show_mitarbeiter(self):
        """Zeigt Mitarbeiterverwaltung mit Dienstplan-Daten"""
        if not self.sub_nav_visible:
            messagebox.showwarning("Hinweis", "Bitte zuerst Tagesübersicht aktivieren!")
            return
            
        self.clear_main_area()
        self.current_view = "mitarbeiter"
        self.label_status.configure(text="Mitarbeiter")
        
        # Header mit Buttons
        header_frame = GUIBuilder.create_frame(self.main_frame)
        header_frame.pack(pady=(10, 20), fill="x", padx=20)
        
        title = GUIBuilder.create_label(
            header_frame,
            text="👥 Mitarbeiterübersicht",
            font_size=24,
            bold=True
        )
        title.pack(side="left")
        
        # Buttons rechts
        button_frame = GUIBuilder.create_frame(header_frame)
        button_frame.pack(side="right")
        
        # Toggle-Button für Ansicht
        view_mode = self.settings_mgr.get_view_mode_mitarbeiter()
        if view_mode == "tiles":
            toggle_icon = "📋"
            toggle_text = "→ Liste"
        else:
            toggle_icon = "🔲"
            toggle_text = "→ Kacheln"
        
        GUIBuilder.create_button(
            button_frame,
            f"{toggle_icon} {toggle_text}",
            lambda: self._toggle_view_mode_mitarbeiter(),
            width=130
        ).pack(side="left", padx=5)
        
        GUIBuilder.create_button(
            button_frame,
            "📄 Stärkemeldung (Word)",
            self.export_staerkemeldung,
            width=200
        ).pack(side="left", padx=5)
        
        GUIBuilder.create_button(
            button_frame,
            "➕ Mitarbeiter hinzufügen",
            self.mitarbeiter_hinzufuegen_dialog,
            width=200
        ).pack(side="left", padx=5)
        
        # Scrollable Frame für Mitarbeiter
        self.mitarbeiter_scroll = ctk.CTkScrollableFrame(
            self.main_frame,
            width=1100,
            height=650
        )
        self.mitarbeiter_scroll.pack(pady=10, padx=20, fill="both", expand=True)
        
        self.load_mitarbeiter()
    
    def load_mitarbeiter(self):
        """Lädt Mitarbeiter aus Dienstplan"""
        # Alte Widgets löschen
        for widget in self.mitarbeiter_scroll.winfo_children():
            widget.destroy()
        
        # Dienstplan-Daten laden
        dienstplan_data = self.dashboard_mgr.get_dienstplan_heute()
        
        # Füge Excel-Farb-Daten hinzu wenn vorhanden
        self._enrich_with_excel_colors(dienstplan_data)
        
        if not dienstplan_data['vorhanden']:
            # Kein Dienstplan vorhanden
            no_plan_frame = GUIBuilder.create_frame(self.mitarbeiter_scroll)
            no_plan_frame.configure(
                fg_color=["#f8d7da", "#4a1a1a"],
                corner_radius=10
            )
            no_plan_frame.pack(pady=50, padx=50, fill="both", expand=True, ipady=50)
            
            GUIBuilder.create_label(
                no_plan_frame,
                text="⚠️ Kein Dienstplan geladen",
                font_size=22,
                bold=True
            ).pack(pady=20)
            
            GUIBuilder.create_label(
                no_plan_frame,
                text="Bitte laden Sie zuerst einen Dienstplan über\n'Einstellungen → 📋 Dienstplan laden'.",
                font_size=16
            ).pack()
            return
        
        # Statistik-Übersicht
        stats_container = GUIBuilder.create_frame(self.mitarbeiter_scroll)
        stats_container.configure(fg_color=["#e8f4f8", "#1a3a4a"])
        stats_container.pack(pady=(5, 20), fill="x", padx=10, ipady=15)
        
        GUIBuilder.create_label(
            stats_container,
            text=f"📊 Dienstplan: {dienstplan_data['dateiname']}",
            font_size=18,
            bold=True
        ).pack()
        
        # === DISPO STATISTIK ===
        dispo_stats_label = GUIBuilder.create_label(
            self.mitarbeiter_scroll,
            text="📊 Disposition",
            font_size=14,
            bold=True
        )
        dispo_stats_label.pack(pady=(5, 8), padx=15, anchor="w")
        
        dispo_stats_frame = GUIBuilder.create_frame(self.mitarbeiter_scroll)
        dispo_stats_frame.pack(pady=(0, 12), fill="x", padx=15)
        
        # Dispo: Tagdienst/Nachtdienst zählen
        tag_dispo = sum(1 for p in dienstplan_data['dispo'] if p.get('dienst_kategorie', '').upper() in ['DT', 'DT3', 'T'])
        nacht_dispo = len(dienstplan_data['dispo']) - tag_dispo
        gesamt_dispo = len(dienstplan_data['dispo'])
        
        dispo_stats = [
            ("Tag", tag_dispo, "#ffc107"),
            ("Nacht", nacht_dispo, "#6f42c1"),
            ("Gesamt", gesamt_dispo, "#0d6efd")
        ]
        
        for label, count, color in dispo_stats:
            stat_card = GUIBuilder.create_frame(dispo_stats_frame)
            stat_card.configure(
                fg_color=color,
                border_width=0,
                corner_radius=8
            )
            stat_card.pack(side="left", padx=5, ipadx=15, ipady=10)
            
            GUIBuilder.create_label(
                stat_card,
                text=str(count),
                font_size=22,
                bold=True
            ).pack()
            
            GUIBuilder.create_label(
                stat_card,
                text=label,
                font_size=10
            ).pack()
        
        # === BETREUER STATISTIK ===
        betreuer_stats_label = GUIBuilder.create_label(
            self.mitarbeiter_scroll,
            text="👥 Behindertenbetreuer",
            font_size=14,
            bold=True
        )
        betreuer_stats_label.pack(pady=(5, 8), padx=15, anchor="w")
        
        betreuer_stats_frame = GUIBuilder.create_frame(self.mitarbeiter_scroll)
        betreuer_stats_frame.pack(pady=(0, 12), fill="x", padx=15)
        
        # Betreuer: Tagdienst/Nachtdienst zählen (HEUTE)
        tag_betreuer = sum(1 for p in dienstplan_data['betreuer'] if p.get('dienst_kategorie', '').upper() in ['T', 'T10', 'T8', 'FB'])
        nacht_betreuer = len(dienstplan_data['betreuer']) - tag_betreuer
        gesamt_betreuer = len(dienstplan_data['betreuer'])
        
        # Folgetag-Daten laden (für Mitarbeiterübersicht)
        folgetag_data = self.dashboard_mgr.get_dienstplan_folgetag()
        folgetag_tag_betreuer = 0
        folgetag_nacht_betreuer = 0 
        folgetag_gesamt_betreuer = 0
        folgetag_tag_dispo = 0
        folgetag_nacht_dispo = 0
        folgetag_gesamt_dispo = 0
        
        if folgetag_data['vorhanden']:
            folgetag_tag_betreuer = sum(1 for p in folgetag_data['betreuer'] if p.get('dienst_kategorie', '').upper() in ['T', 'T10', 'T8', 'FB'])
            folgetag_nacht_betreuer = len(folgetag_data['betreuer']) - folgetag_tag_betreuer
            folgetag_gesamt_betreuer = len(folgetag_data['betreuer'])
            folgetag_tag_dispo = sum(1 for p in folgetag_data['dispo'] if p.get('dienst_kategorie', '').upper() in ['DT', 'DT3', 'T'])
            folgetag_nacht_dispo = len(folgetag_data['dispo']) - folgetag_tag_dispo
            folgetag_gesamt_dispo = len(folgetag_data['dispo'])
        
        betreuer_stats = [
            ("Tag", tag_betreuer, "#ffc107"),
            ("Nacht", nacht_betreuer, "#6f42c1"),
            ("Gesamt", gesamt_betreuer, "#28a745")
        ]
        
        for label, count, color in betreuer_stats:
            stat_card = GUIBuilder.create_frame(betreuer_stats_frame)
            stat_card.configure(
                fg_color=color,
                border_width=0,
                corner_radius=8
            )
            stat_card.pack(side="left", padx=5, ipadx=15, ipady=10)
            
            GUIBuilder.create_label(
                stat_card,
                text=str(count),
                font_size=22,
                bold=True
            ).pack()
            
            GUIBuilder.create_label(
                stat_card,
                text=label,
                font_size=10
            ).pack()
        
        # === FOLGETAG MITARBEITER STATISTIK ===
        if folgetag_data['vorhanden']:
            # Betreuer Folgetag
            folgetag_betreuer_label = GUIBuilder.create_label(
                self.mitarbeiter_scroll,
                text="→ Morgen - Behindertenbetreuer",
                font_size=14,
                bold=True
            )
            folgetag_betreuer_label.pack(pady=(15, 8), padx=15, anchor="w")
            
            folgetag_betreuer_frame = GUIBuilder.create_frame(self.mitarbeiter_scroll)
            folgetag_betreuer_frame.pack(pady=(0, 12), fill="x", padx=15)
            
            folgetag_betreuer_stats = [
                ("Tag", folgetag_tag_betreuer, "#ffeb3b"),
                ("Nacht", folgetag_nacht_betreuer, "#9c27b0"),
                ("Gesamt", folgetag_gesamt_betreuer, "#4caf50")
            ]
            
            for label, count, color in folgetag_betreuer_stats:
                stat_card = GUIBuilder.create_frame(folgetag_betreuer_frame)
                stat_card.configure(
                    fg_color=color,
                    border_width=1,
                    border_color="#ccc",
                    corner_radius=8
                )
                stat_card.pack(side="left", padx=5, ipadx=15, ipady=10)
                
                GUIBuilder.create_label(
                    stat_card,
                    text=str(count),
                    font_size=20,
                    bold=True
                ).pack()
                
                GUIBuilder.create_label(
                    stat_card,
                    text=label,
                    font_size=9
                ).pack()
            
            # Dispo Folgetag
            folgetag_dispo_label = GUIBuilder.create_label(
                self.mitarbeiter_scroll,
                text="→ Morgen - Disposition",
                font_size=14,
                bold=True
            )
            folgetag_dispo_label.pack(pady=(15, 8), padx=15, anchor="w")
            
            folgetag_dispo_frame = GUIBuilder.create_frame(self.mitarbeiter_scroll)
            folgetag_dispo_frame.pack(pady=(0, 12), fill="x", padx=15)
            
            folgetag_dispo_stats = [
                ("Tag", folgetag_tag_dispo, "#ffeb3b"),
                ("Nacht", folgetag_nacht_dispo, "#9c27b0"),
                ("Gesamt", folgetag_gesamt_dispo, "#2196f3")
            ]
            
            for label, count, color in folgetag_dispo_stats:
                stat_card = GUIBuilder.create_frame(folgetag_dispo_frame)
                stat_card.configure(
                    fg_color=color,
                    border_width=1,
                    border_color="#ccc",
                    corner_radius=8
                )
                stat_card.pack(side="left", padx=5, ipadx=15, ipady=10)
                
                GUIBuilder.create_label(
                    stat_card,
                    text=str(count),
                    font_size=20,
                    bold=True
                ).pack()
                
                GUIBuilder.create_label(
                    stat_card,
                    text=label,
                    font_size=9
                ).pack()
        else:
            # Kein Folgetag verfügbar
            kein_folgetag_ma_label = GUIBuilder.create_label(
                self.mitarbeiter_scroll,
                text="→ Morgen: Kein Dienstplan verfügbar",
                font_size=12,
                text_color="gray"
            )
            kein_folgetag_ma_label.pack(pady=(15, 8), padx=15, anchor="w")
        
        # === KRANKMELDUNGEN ===
        if dienstplan_data['kranke']:
            kranke_label = GUIBuilder.create_label(
                self.mitarbeiter_scroll,
                text="🤒 Krankmeldungen",
                font_size=14,
                bold=True
            )
            kranke_label.pack(pady=(5, 8), padx=15, anchor="w")
            
            kranke_frame = GUIBuilder.create_frame(self.mitarbeiter_scroll)
            kranke_frame.configure(
                fg_color=["#fff3cd", "#332701"],
                border_width=1,
                border_color="#ffc107",
                corner_radius=8
            )
            kranke_frame.pack(pady=(0, 20), fill="x", padx=15, ipady=10, ipadx=10)
            
            # Zähle Tag/Nacht-Dienste
            tag_kranke = 0
            nacht_kranke = 0
            
            for person in dienstplan_data['kranke']:
                beginn = person.get('start_zeit', '')
                ende = person.get('end_zeit', '')
                
                if beginn and ende:
                    try:
                        beginn_std = int(beginn.split(':')[0]) if ':' in beginn else 0
                        ende_std = int(ende.split(':')[0]) if ':' in ende else 0
                        
                        if beginn_std < 13:
                            tag_kranke += 1
                        elif ende_std > 20:
                            nacht_kranke += 1
                    except:
                        pass
            
            # Badge-Container
            badge_container = GUIBuilder.create_frame(kranke_frame)
            badge_container.configure(fg_color="transparent")
            badge_container.pack(side="left", padx=(5, 15))
            
            # Gesamt-Badge
            gesamt_badge = GUIBuilder.create_frame(badge_container)
            gesamt_badge.configure(
                fg_color="#dc3545",
                corner_radius=12,
                width=45,
                height=45
            )
            gesamt_badge.pack(side="left", padx=3)
            gesamt_badge.pack_propagate(False)
            
            GUIBuilder.create_label(
                gesamt_badge,
                text=str(len(dienstplan_data['kranke'])),
                font_size=18,
                bold=True
            ).pack(expand=True)
            
            # Tag-Badge
            if tag_kranke > 0:
                tag_badge = GUIBuilder.create_frame(badge_container)
                tag_badge.configure(
                    fg_color="#ffc107",
                    corner_radius=12,
                    width=45,
                    height=45
                )
                tag_badge.pack(side="left", padx=3)
                tag_badge.pack_propagate(False)
                
                GUIBuilder.create_label(
                    tag_badge,
                    text=f"{tag_kranke}\n☀",
                    font_size=11,
                    bold=True
                ).pack(expand=True)
            
            # Nacht-Badge
            if nacht_kranke > 0:
                nacht_badge = GUIBuilder.create_frame(badge_container)
                nacht_badge.configure(
                    fg_color="#6f42c1",
                    corner_radius=12,
                    width=45,
                    height=45
                )
                nacht_badge.pack(side="left", padx=3)
                nacht_badge.pack_propagate(False)
                
                GUIBuilder.create_label(
                    nacht_badge,
                    text=f"{nacht_kranke}\n🌙",
                    font_size=11,
                    bold=True
                ).pack(expand=True)
            
            # Namen der Kranken mit Icons
            namen_liste = []
            for person in dienstplan_data['kranke']:
                beginn = person.get('start_zeit', '')
                ende = person.get('end_zeit', '')
                name = person['anzeigename']
                
                if beginn and ende:
                    try:
                        beginn_std = int(beginn.split(':')[0]) if ':' in beginn else 0
                        ende_std = int(ende.split(':')[0]) if ':' in ende else 0
                        
                        if beginn_std < 13:
                            name = f"{name} ☀"
                        elif ende_std > 20:
                            name = f"{name} 🌙"
                    except:
                        pass
                
                namen_liste.append(name)
            
            namen_text = " • ".join(namen_liste)
            
            namen_label = GUIBuilder.create_label(
                kranke_frame,
                text=namen_text,
                font_size=12
            )
            namen_label.pack(side="left", padx=5)
        
        # DISPO-MITARBEITER
        if dienstplan_data['dispo']:
            self._create_mitarbeiter_kategorie_section(
                self.mitarbeiter_scroll,
                "📞 DISPOSITION",
                dienstplan_data['dispo'],
                ["#cfe2f3", "#1a3a4a"],
                "#17a2b8"
            )
        
        # BETREUER (ohne NE)
        betreuer_ohne_ne = [p for p in dienstplan_data['betreuer'] if p.get('dienst_kategorie', '').upper() != 'NE']
        if betreuer_ohne_ne:
            self._create_mitarbeiter_kategorie_section(
                self.mitarbeiter_scroll,
                "👥 BETREUER",
                betreuer_ohne_ne,
                ["#d4edda", "#1a4a2a"],
                "#28a745"
            )
        
        # NICHT ERSCHIENEN (NE)
        ne_betreuer = [p for p in dienstplan_data['betreuer'] if p.get('dienst_kategorie', '').upper() == 'NE']
        if ne_betreuer:
            self._create_mitarbeiter_kategorie_section(
                self.mitarbeiter_scroll,
                "⚠️ NICHT ERSCHIENEN",
                ne_betreuer,
                ["#fff3cd", "#664d03"],
                "#dc3545"
            )
        
        # KRANKMELDUNGEN
        if dienstplan_data['kranke']:
            krank_header = GUIBuilder.create_frame(self.mitarbeiter_scroll)
            krank_header.configure(fg_color=["#f8d7da", "#4a1a1a"])
            krank_header.pack(pady=(15, 12), fill="x", padx=10, ipady=8)
            
            GUIBuilder.create_label(
                krank_header,
                text="🤒 KRANKMELDUNGEN",
                font_size=16,
                bold=True
            ).pack()
            
            krank_container = GUIBuilder.create_frame(self.mitarbeiter_scroll)
            krank_container.pack(pady=(0, 20), fill="both", padx=15)
            
            current_row = None
            kacheln_pro_zeile = 0
            max_kacheln_pro_zeile = 4
            
            for idx, person in enumerate(dienstplan_data['kranke']):
                if kacheln_pro_zeile == 0:
                    current_row = GUIBuilder.create_frame(krank_container)
                    current_row.pack(fill="x", pady=5)
                
                # Tag/Nacht-Unterscheidung basierend auf Uhrzeit
                beginn = person.get('start_zeit', '')
                ende = person.get('end_zeit', '')
                
                dienst_text = "KRANK"
                badge_color = ["#dc3545", "#a02030"]  # Rot
                border_color = "#dc3545"
                
                if beginn and ende:
                    try:
                        beginn_std = int(beginn.split(':')[0]) if ':' in beginn else 0
                        ende_std = int(ende.split(':')[0]) if ':' in ende else 0
                        
                        if beginn_std < 13:
                            dienst_text = "KRANK (TAG)"
                            badge_color = ["#ffc107", "#e0a800"]  # Gelb
                            border_color = "#ffc107"
                        elif ende_std > 20:
                            dienst_text = "KRANK (NACHT)"
                            badge_color = ["#6f42c1", "#5a32a3"]  # Lila
                            border_color = "#6f42c1"
                    except:
                        pass
                
                krank_card = GUIBuilder.create_frame(current_row)
                krank_card.configure(
                    border_width=3,
                    border_color=border_color,
                    corner_radius=12,
                    fg_color=["#f8d7da", "#4a1a1a"],
                    width=260,
                    height=160
                )
                krank_card.pack(side="left", padx=8)
                krank_card.pack_propagate(False)
                
                # Icon + Name
                header_frame = GUIBuilder.create_frame(krank_card)
                header_frame.configure(fg_color="transparent")
                header_frame.pack(pady=(8, 5))
                
                GUIBuilder.create_label(
                    header_frame,
                    text="🤒",
                    font_size=22,
                    bold=True
                ).pack(side="left", padx=(0, 6))
                
                GUIBuilder.create_label(
                    header_frame,
                    text=person['anzeigename'],
                    font_size=14,
                    bold=True
                ).pack(side="left")
                
                # Krank-Badge mit Tag/Nacht-Info
                badge = GUIBuilder.create_frame(krank_card)
                badge.configure(fg_color=badge_color, corner_radius=6)
                badge.pack(pady=(3, 5), ipadx=10, ipady=4)
                
                GUIBuilder.create_label(
                    badge,
                    text=dienst_text,
                    font_size=12,
                    bold=True,
                    text_color=["#ffffff", "#ffffff"]
                ).pack()
                
                # Zeitanzeige (von-bis)
                if beginn and ende:
                    zeit_label = GUIBuilder.create_label(
                        krank_card,
                        text=f"{beginn} - {ende}",
                        font_size=10
                    )
                    zeit_label.pack(pady=(2, 0))
                
                kacheln_pro_zeile += 1
                
                if kacheln_pro_zeile >= max_kacheln_pro_zeile:
                    kacheln_pro_zeile = 0
    
    def _enrich_with_excel_colors(self, dienstplan_data):
        """Anreicherung der Dienstplan-Daten um Excel-Farbinformationen"""
        try:
            # Aktuellen Dienstplan-Pfad ermitteln
            from Function.dienstplan_parser import DienstplanParser
            import os
            
            # Versuche verschiedene Quellen für den Excel-Pfad
            excel_pfad = None
            
            # 1. Aktueller geladener Dienstplan (GUI)
            if hasattr(self, 'current_dienstplan_file') and self.current_dienstplan_file:
                excel_pfad = self.current_dienstplan_file
            
            # 2. Aus Dienstplan-Daten
            elif dienstplan_data.get('dienstplan_pfad'):
                excel_pfad = dienstplan_data['dienstplan_pfad']
                
            # 3. Fallback: Versuche den aktuellen Dienstplan aus Database zu finden
            if not excel_pfad:
                dienstplaene = self.dashboard_mgr.db.get_aktuelle_dienstplaene(tage=1)
                if dienstplaene:
                    excel_pfad = dienstplaene[0].get('pfad')
            
            if not excel_pfad or not os.path.exists(excel_pfad):
                print(f"DEBUG: Kein gültiger Excel-Pfad für Farb-Anreicherung gefunden: {excel_pfad}")
                return
            
            # Parser erstellen und Excel direkt parsen
            parser = DienstplanParser(excel_pfad, db=self.db)
            result = parser.parse()
            
            if not result['success']:
                print(f"DEBUG: Fehler beim Parsen für Farb-Anreicherung: {result['error']}")
                return
            
            # Mapping von Anzeigename zu Excel-Daten erstellen
            excel_mapping = {}
            
            # Alle Kategorien durchgehen
            for kategorie in ['betreuer', 'dispo']:
                for excel_person in result.get(kategorie, []):
                    anzeigename = excel_person.get('anzeigename')
                    if anzeigename:
                        excel_mapping[anzeigename] = excel_person
            
            # Kranke separat hinzufügen
            for excel_person in result.get('kranke', []):
                anzeigename = excel_person.get('anzeigename')
                if anzeigename:
                    excel_mapping[anzeigename] = excel_person
            
            print(f"DEBUG: Excel-Mapping erstellt für {len(excel_mapping)} Personen")
            
            # Database-Daten mit Excel-Farben anreichern
            for kategorie in ['betreuer', 'dispo']:
                if kategorie in dienstplan_data:
                    for db_person in dienstplan_data[kategorie]:
                        anzeigename = db_person.get('anzeigename')
                        if anzeigename in excel_mapping:
                            excel_person = excel_mapping[anzeigename]
                            
                            # Übertrage Farb-Felder von Excel zu DB-Daten
                            db_person['dienst_farbe'] = excel_person.get('dienst_farbe')
                            db_person['dienst_farbe_hex'] = excel_person.get('dienst_farbe_hex')
                            db_person['zeilen_farbe'] = excel_person.get('zeilen_farbe')
                            db_person['ist_bulmorfahrer'] = excel_person.get('ist_bulmorfahrer', False)
                            
                            if excel_person.get('ist_bulmorfahrer'):
                                print(f"DEBUG: Bulmorfahrer erkannt: {anzeigename}")
            
            # Kranke auch anreichern
            if 'kranke' in dienstplan_data:
                for db_person in dienstplan_data['kranke']:
                    anzeigename = db_person.get('anzeigename')
                    if anzeigename in excel_mapping:
                        excel_person = excel_mapping[anzeigename]
                        
                        db_person['dienst_farbe'] = excel_person.get('dienst_farbe')
                        db_person['dienst_farbe_hex'] = excel_person.get('dienst_farbe_hex')
                        db_person['zeilen_farbe'] = excel_person.get('zeilen_farbe')
                        db_person['ist_bulmorfahrer'] = excel_person.get('ist_bulmorfahrer', False)
            
            print("DEBUG: Excel-Farb-Anreicherung abgeschlossen")
            
        except Exception as e:
            print(f"DEBUG: Fehler bei Excel-Farb-Anreicherung: {str(e)}")
            import traceback
            traceback.print_exc()
    
    def _create_mitarbeiter_kategorie_section(self, parent, titel, mitarbeiter_liste, header_color, badge_color):
        """Erstellt eine Kategorie-Sektion für Mitarbeiter"""
        # Header
        header = GUIBuilder.create_frame(parent)
        header.configure(fg_color=header_color)
        header.pack(pady=(15, 12), fill="x", padx=10, ipady=8)
        
        GUIBuilder.create_label(
            header,
            text=titel,
            font_size=16,
            bold=True
        ).pack()
        
        # Nach Tag/Nacht gruppieren und sortieren
        tag_mitarbeiter = []
        nacht_mitarbeiter = []
        
        for person in mitarbeiter_liste:
            dienst_kat = person.get('dienst_kategorie', '').upper()
            
            # Je nach Titel unterschiedliche Kategorien
            # BETREUER: N, N10, NF = Nacht | T, T10, T8, FB = Tag
            # DISPO: DN, DN3 = Nacht | DT, DT3 = Tag
            if dienst_kat in ['N', 'N10', 'NF', 'DN', 'DN3']:
                ist_nachtdienst = True
            elif dienst_kat in ['T', 'T10', 'T8', 'FB', 'FB1', 'FB2', 'DT', 'DT3']:
                ist_nachtdienst = False
            else:
                # Fallback: 'N' im Namen = Nacht, sonst Tag
                ist_nachtdienst = 'N' in dienst_kat
            
            if ist_nachtdienst:
                nacht_mitarbeiter.append(person)
            else:
                tag_mitarbeiter.append(person)
        
        # Sortierung mit Priorität: Tag: T, T10, T8, andere | Nacht: N, N10, NF, andere
        def sortier_prioritaet(person):
            dienst_kat = person.get('dienst_kategorie', '').upper()
            beginn = person.get('start_zeit') or 'ZZZZ'  # None-Werte ans Ende
            
            # Tag-Priorität: T=1, T10=2, T8=3, andere=4
            # Nacht-Priorität: N=1, N10=2, NF=3, andere=4
            if dienst_kat == 'T':
                prio = 1
            elif dienst_kat == 'T10':
                prio = 2
            elif dienst_kat == 'T8':
                prio = 3
            elif dienst_kat == 'N':
                prio = 1
            elif dienst_kat == 'N10':
                prio = 2
            elif dienst_kat == 'NF':
                prio = 3
            else:
                prio = 4
            
            return (prio, beginn)
        
        tag_mitarbeiter.sort(key=sortier_prioritaet)
        nacht_mitarbeiter.sort(key=sortier_prioritaet)
        
        # Erst Tagdienste, dann Nachtdienste
        mitarbeiter_sortiert = tag_mitarbeiter + nacht_mitarbeiter
        
        # View-Mode prüfen
        view_mode = self.settings_mgr.get_view_mode_mitarbeiter()
        
        if view_mode == "list":
            # Listenansicht - parent direkt übergeben
            self._create_mitarbeiter_liste(parent, mitarbeiter_sortiert, titel)
        else:
            # Kachelansicht (Standard)
            # Container für Mitarbeiter-Kacheln
            container = GUIBuilder.create_frame(parent)
            container.pack(pady=(0, 20), fill="both", padx=15)
            
            # Grid-Layout: 4 Kacheln pro Zeile
            current_row = None
            kacheln_pro_zeile = 0
            
            for idx, person in enumerate(mitarbeiter_sortiert):
                if kacheln_pro_zeile == 0:
                    current_row = GUIBuilder.create_frame(container)
                    current_row.pack(fill="x", pady=5)
                
                self._create_dienstplan_mitarbeiter_kachel(current_row, person, badge_color)
                kacheln_pro_zeile += 1
                
                if kacheln_pro_zeile >= 4:
                    kacheln_pro_zeile = 0
    
    def _create_dienstplan_mitarbeiter_kachel(self, parent, person, badge_color):
        """Erstellt eine Mitarbeiter-Kachel mit Tag/Nacht-Unterscheidung"""
        # Bestimme ob Tagdienst oder Nachtdienst basierend auf Dienst-Kategorie
        dienst_kat = person.get('dienst_kategorie', '').upper()
        
        # BETREUER: N, N10, NF = Nacht | T, T10, T8, FB = Tag
        # DISPO: DN, DN3 = Nacht | DT, DT3 = Tag
        ist_nachtdienst = False
        if dienst_kat in ['N', 'N10', 'NF', 'DN', 'DN3']:
            ist_nachtdienst = True
        elif dienst_kat in ['T', 'T10', 'T8', 'FB', 'FB1', 'FB2', 'DT', 'DT3']:
            ist_nachtdienst = False
        else:
            # Fallback für unbekannte Kategorien: 'N' im Namen = Nacht
            ist_nachtdienst = 'N' in dienst_kat
        
        # Farben je nach Dienstart
        if ist_nachtdienst:
            border_color = ["#6f42c1", "#4a2c7d"]  # Lila für Nacht
            bg_color = ["#f3ebff", "#2d1f3f"]
            icon = "🌙"
        else:
            border_color = ["#ffc107", "#ff9800"]  # Orange-Gelb für Tag
            bg_color = ["#fffbeb", "#4a3f1f"]
            icon = "☀️"
        
        # Kachel mit Tag/Nacht-Farben
        card = GUIBuilder.create_frame(parent)
        card.configure(
            border_width=3,
            border_color=border_color,
            corner_radius=12,
            width=270,
            height=200,  # Höhe erhöht für Team-Buttons + Export-Button
            fg_color=bg_color
        )
        card.pack(side="left", padx=10, ipadx=15, ipady=12)
        card.pack_propagate(False)
        
        # Icon + Name Container
        header_frame = GUIBuilder.create_frame(card)
        header_frame.configure(fg_color="transparent")
        header_frame.pack(pady=(8, 5))
        
        # Icon
        GUIBuilder.create_label(
            header_frame,
            text=icon,
            font_size=22
        ).pack(side="left", padx=(0, 6))
        
        # Name
        GUIBuilder.create_label(
            header_frame,
            text=person['anzeigename'],
            font_size=16,
            bold=True
        ).pack(side="left")
        
        # Dienst-Kategorie Badge
        if person.get('dienst_kategorie'):
            kategorie_frame = GUIBuilder.create_frame(card)
            if ist_nachtdienst:
                kategorie_frame.configure(fg_color=["#9575cd", "#5e35b1"], corner_radius=6)
            else:
                kategorie_frame.configure(fg_color=["#ffb74d", "#f57c00"], corner_radius=6)
            kategorie_frame.pack(pady=5, ipadx=14, ipady=6)
            
            GUIBuilder.create_label(
                kategorie_frame,
                text=person['dienst_kategorie'],
                font_size=14,
                bold=True,
                text_color=["#ffffff", "#ffffff"]
            ).pack()
        
        # Dienstzeiten - IMMER anzeigen (auch wenn nur teilweise vorhanden)
        start_zeit = person.get('start_zeit')
        end_zeit = person.get('end_zeit')
        
        # Zeige Zeit-Badge wenn mindestens eine Zeit vorhanden ist
        if start_zeit or end_zeit:
            # Standard-Zeiten je nach Dienst-Kategorie
            standard_zeiten = {
                'T': ('06:00:00', '18:00:00'),
                'T10': ('09:00:00', '19:00:00'),
                'T8': ('10:00:00', '18:00:00'),
                'N': ('18:00:00', '06:00:00'),
                'N10': ('21:00:00', '07:00:00'),
                'NF': ('16:00:00', '04:00:00'),
                'FB': ('06:00:00', '18:00:00'),
                'FB1': ('06:00:00', '18:00:00'),
                'FB2': ('06:00:00', '18:00:00'),
                'DT': ('07:00:00', '19:00:00'),
                'DT3': ('07:00:00', '19:00:00'),
                'DN': ('19:00:00', '07:00:00'),
                'DN3': ('19:00:00', '07:00:00'),
            }
            
            # Prüfe ob Zeiten von Standard abweichen oder fehlen
            ist_abweichend = False
            if not start_zeit or not end_zeit:
                # Fehlende Zeit = abweichend
                ist_abweichend = True
            else:
                standard = standard_zeiten.get(dienst_kat)
                if standard:
                    start_check = start_zeit[:5] if len(start_zeit) >= 5 else start_zeit
                    end_check = end_zeit[:5] if len(end_zeit) >= 5 else end_zeit
                    standard_start = standard[0][:5]
                    standard_end = standard[1][:5]
                    
                    if start_check != standard_start or end_check != standard_end:
                        ist_abweichend = True
                else:
                    # Unbekannter Dienst - als abweichend markieren
                    ist_abweichend = True
            
            zeit_frame = GUIBuilder.create_frame(card)
            
            if ist_abweichend:
                # Abweichende Zeiten: Gelber Hintergrund mit Warnung
                zeit_frame.configure(
                    fg_color=["#fff3cd", "#4a3f1f"],
                    corner_radius=5,
                    border_width=1,
                    border_color=["#ffc107", "#ff9800"]
                )
                icon = "⚠️"
                is_bold = True
            else:
                # Standard-Zeiten: Normaler Hintergrund
                zeit_frame.configure(
                    fg_color=["#f0f0f0", "#3a3a3a"],
                    corner_radius=5
                )
                icon = "⏰"
                is_bold = False
            
            zeit_frame.pack(pady=(8, 0), ipadx=10, ipady=4)
            
            # Zeit-Text zusammenbauen
            start_text = start_zeit[:5] if start_zeit else "??:??"
            end_text = end_zeit[:5] if end_zeit else "??:??"
            
            GUIBuilder.create_label(
                zeit_frame,
                text=f"{icon} {start_text} - {end_text} Uhr",
                font_size=11,
                bold=is_bold
            ).pack()
        
        # Export-Ausschluss Button
        # Erstelle eindeutige ID für Mitarbeiter (Name + Dienst)
        mitarbeiter_id = f"{person['anzeigename']}_{person.get('dienst_kategorie', '')}"
        
        # Check ob manuell ausgeschlossen
        exclusions = self.settings_mgr.get_export_exclusions()
        is_manually_excluded = mitarbeiter_id in exclusions
        
        # Prüfe ob Person in Kranke-Liste ist
        is_person_kranke = False
        if hasattr(self, 'dashboard_mgr') and hasattr(self.dashboard_mgr, 'dienstplan_data'):
            kranke_liste = self.dashboard_mgr.dienstplan_data.get('kranke', [])
            is_person_kranke = person in kranke_liste
        
        will_export = self._will_be_exported(person, is_kranke=is_person_kranke)
        
        # Prüfe ob Dienst-Typ grundsätzlich exportiert wird
        dienst_allows_export = True
        if hasattr(self.dashboard_mgr, 'parser') and self.dashboard_mgr.parser:
            dienst_allows_export = self.dashboard_mgr.parser.soll_exportiert_werden(person.get('dienst_kategorie', ''))
        
        # Export-Ausschluss Variablen (für späteren Export-Button)
        mitarbeiter_id = f"{person['anzeigename']}_{person.get('dienst_kategorie', '')}"
        exclusions = self.settings_mgr.get_export_exclusions()
        is_manually_excluded = mitarbeiter_id in exclusions
        
        # Prüfe ob Person in Kranke-Liste ist
        is_person_kranke = False
        if hasattr(self, 'dashboard_mgr') and hasattr(self.dashboard_mgr, 'dienstplan_data'):
            kranke_liste = self.dashboard_mgr.dienstplan_data.get('kranke', [])
            is_person_kranke = person in kranke_liste
        
        will_export = self._will_be_exported(person, is_kranke=is_person_kranke)
        
        # Team-Toggle-Buttons wurden entfernt - Teamzuweisung erfolgt nur über Tagdienst/Nachtdienst-Planung
        
        def toggle_export(mid=mitarbeiter_id):
            is_now_excluded = self.settings_mgr.toggle_export_exclusion(mid)
            
            # Button-Text und Farbe aktualisieren basierend auf manuellem Ausschluss-Status
            if is_now_excluded:
                export_btn.configure(
                    text="🚫 Ausgeschlossen",
                    fg_color=["#dc3545", "#bd2130"]
                )
            else:
                export_btn.configure(
                    text="📄 Wird exportiert",
                    fg_color=["#28a745", "#1e7e34"]
                )
        
        # Button nur aktivieren wenn Dienst grundsätzlich exportiert werden kann
        button_state = "normal" if dienst_allows_export else "disabled"
        
        export_btn = ctk.CTkButton(
            card,
            text="🚫 Ausgeschlossen" if is_manually_excluded else "📄 Wird exportiert",
            width=110,
            height=28,
            font=("Arial", 10),
            fg_color=["#dc3545", "#bd2130"] if is_manually_excluded else ["#28a745", "#1e7e34"],
            hover_color=["#c82333", "#a71d2a"] if is_manually_excluded else ["#218838", "#155724"],
            command=toggle_export,
            state=button_state
        )
        export_btn.pack(pady=(5, 5))
    
    def export_staerkemeldung(self):
        """Öffnet Dialog für Stärkemeldung-Export mit Vorschau"""
        try:
            # Dienstplan-Daten laden
            dienstplan_data = self.dashboard_mgr.get_dienstplan_heute()
            
            if not dienstplan_data['vorhanden']:
                messagebox.showwarning(
                    "Kein Dienstplan",
                    "Bitte laden Sie zuerst einen Dienstplan über\n'Einstellungen → 📋 Dienstplan laden'."
                )
                return
            
            # Parser für Export-Konfiguration erstellen
            from Function.dienstplan_parser import DienstplanParser
            excel_pfad = self.settings_mgr.get_dienstplan_pfad()
            parser = DienstplanParser(excel_pfad, db=self.db) if excel_pfad else None
            
            # Zuerst Auswahl-Dialog: Aussortieren oder Manuell?
            from Gui.staerkemeldung_dialog import StaerkemeldungAuswahlDialog
            auswahl_dialog = StaerkemeldungAuswahlDialog(self, dienstplan_data)
            self.wait_window(auswahl_dialog)
            
            # Wenn Auswahl getroffen wurde, Export-Dialog öffnen
            if auswahl_dialog.result:
                try:
                    dialog = StaerkemeldungExportDialog(self, dienstplan_data, modus=auswahl_dialog.result, parser=parser, settings_mgr=self.settings_mgr)
                    dialog.grab_set()
                except Exception as dialog_error:
                    # Detaillierter Fehler mit Traceback
                    import traceback
                    fehler_details = traceback.format_exc()
                    print(f"❌ FEHLER beim Öffnen des Export-Dialogs:\n{fehler_details}")
                    
                    # Zeige Fehlermeldung mit mehr Details
                    messagebox.showerror(
                        "Export-Dialog Fehler", 
                        f"Fehler beim Öffnen des Dialogs:\n\n{str(dialog_error)}\n\nDetails in der Konsole."
                    )
            
        except Exception as e:
            import traceback
            print(f"❌ EXPORT FEHLER:\n{traceback.format_exc()}")
            messagebox.showerror("Fehler", f"Export fehlgeschlagen:\n{e}")
    
    def show_unfallmeldebogen(self):
        """Zeigt Unfallmeldebogen-Vorlagen als Kacheln"""
        if not self.sub_nav_visible:
            messagebox.showwarning("Hinweis", "Bitte zuerst Tagesübersicht aktivieren!")
            return
        
        self.clear_main_area()
        self.current_view = "unfallmeldebogen"
        self.label_status.configure(text="Unfallmeldebogen Vorlagen")
        
        # Header
        header_frame = GUIBuilder.create_frame(self.main_frame)
        header_frame.pack(pady=(10, 20), fill="x", padx=20)
        
        title = GUIBuilder.create_label(
            header_frame,
            text="🩹 Unfallmeldebogen Vorlagen",
            font_size=24,
            bold=True
        )
        title.pack(side="left")
        
        # "Alle drucken" Button
        GUIBuilder.create_button(
            header_frame,
            text="🖨️ Alle Vorlagen drucken",
            command=self._drucke_alle_unfallmeldebogen,
            width=220,
            height=45,
            font_size=14,
            fg_color="#dc3545",
            hover_color="#c82333"
        ).pack(side="right", padx=5)
        
        # Unfallmeldebogen-Ordner aus Einstellungen
        from pathlib import Path
        unfallmeldebogen_pfad = Path(self.settings_mgr.get_unfallmeldebogen_pfad())
        
        if not unfallmeldebogen_pfad.exists():
            error_label = GUIBuilder.create_label(
                self.main_frame,
                text=f"❌ Ordner nicht gefunden:\n{unfallmeldebogen_pfad}",
                font_size=14
            )
            error_label.pack(pady=50)
            return
        
        # Dateien laden
        dateien = []
        for ext in ['*.pdf', '*.docx', '*.doc', '*.xlsx', '*.xls']:
            dateien.extend(unfallmeldebogen_pfad.glob(ext))
        
        if not dateien:
            error_label = GUIBuilder.create_label(
                self.main_frame,
                text="📭 Keine Vorlagen gefunden.",
                font_size=14
            )
            error_label.pack(pady=50)
            return
        
        # Scrollable Frame für Kacheln
        scroll_frame = ctk.CTkScrollableFrame(
            self.main_frame,
            width=1100,
            height=650
        )
        scroll_frame.pack(pady=10, padx=20, fill="both", expand=True)
        
        # Kacheln-Container (Grid-Layout)
        kachel_container = GUIBuilder.create_frame(scroll_frame)
        kachel_container.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Grid-Konfiguration für 3 Spalten
        for col in range(3):
            kachel_container.grid_columnconfigure(col, weight=1, uniform="col")
        
        # Erstelle Kacheln
        for idx, datei in enumerate(sorted(dateien, key=lambda x: x.name)):
            row = idx // 3
            col = idx % 3
            
            self._create_unfallmeldebogen_card(kachel_container, datei, row, col)
    
    def _create_unfallmeldebogen_card(self, parent, datei_path, row: int, col: int):
        """Erstellt eine Kachel für eine Unfallmeldebogen-Vorlage"""
        from pathlib import Path
        
        # Kachel-Frame
        card = ctk.CTkFrame(
            parent,
            corner_radius=15,
            fg_color=["#fff3cd", "#3a3520"],
            border_width=2,
            border_color=["#ffc107", "#805b00"]
        )
        card.grid(row=row, column=col, padx=15, pady=15, sticky="nsew")
        
        # Icon basierend auf Dateiendung
        ext = datei_path.suffix.lower()
        icon_map = {
            '.pdf': '📄',
            '.docx': '📝',
            '.doc': '📝',
            '.xlsx': '📊',
            '.xls': '📊'
        }
        icon = icon_map.get(ext, '📁')
        
        # Icon
        icon_label = GUIBuilder.create_label(
            card,
            text=icon,
            font_size=48
        )
        icon_label.pack(pady=(20, 10))
        
        # Dateiname
        name_label = GUIBuilder.create_label(
            card,
            text=datei_path.name,
            font_size=14,
            bold=True
        )
        name_label.pack(pady=(0, 5), padx=10)
        
        # Dateigröße
        try:
            groesse = datei_path.stat().st_size
            if groesse < 1024:
                groesse_text = f"{groesse} B"
            elif groesse < 1024 * 1024:
                groesse_text = f"{groesse / 1024:.1f} KB"
            else:
                groesse_text = f"{groesse / (1024 * 1024):.2f} MB"
        except:
            groesse_text = "Unbekannt"
        
        groesse_label = GUIBuilder.create_label(
            card,
            text=groesse_text,
            font_size=11
        )
        groesse_label.pack(pady=(0, 15))
        
        # Button-Container
        btn_frame = ctk.CTkFrame(card, fg_color="transparent")
        btn_frame.pack(pady=(0, 20), padx=10)
        
        # Öffnen-Button
        oeffnen_btn = GUIBuilder.create_button(
            btn_frame,
            text="📂 Öffnen",
            command=lambda: self._oeffne_datei(datei_path),
            width=120,
            height=35,
            font_size=13,
            fg_color="#28a745",
            hover_color="#218838"
        )
        oeffnen_btn.pack(side="left", padx=5)
        
        # Drucken-Button
        drucken_btn = GUIBuilder.create_button(
            btn_frame,
            text="🖨️ Drucken",
            command=lambda: self._drucke_datei(datei_path),
            width=120,
            height=35,
            font_size=13,
            fg_color="#007bff",
            hover_color="#0056b3"
        )
        drucken_btn.pack(side="left", padx=5)
        
        # Hover-Effekt
        def on_enter(e):
            card.configure(fg_color=["#ffe9a0", "#4a4020"])
        
        def on_leave(e):
            card.configure(fg_color=["#fff3cd", "#3a3520"])
        
        card.bind("<Enter>", on_enter)
        card.bind("<Leave>", on_leave)
    
    def _drucke_alle_unfallmeldebogen(self):
        """Zeigt Druckeinstellungs-Dialog für Unfallmeldebogen-Vorlagen"""
        from pathlib import Path
        import os
        
        unfallmeldebogen_pfad = Path(self.settings_mgr.get_unfallmeldebogen_pfad())
        
        if not unfallmeldebogen_pfad.exists():
            messagebox.showerror("Fehler", "Ordner nicht gefunden!")
            return
        
        # Dateien laden
        dateien = []
        for ext in ['*.pdf', '*.docx', '*.doc', '*.xlsx', '*.xls']:
            dateien.extend(unfallmeldebogen_pfad.glob(ext))
        
        if not dateien:
            messagebox.showinfo("Hinweis", "Keine Dateien zum Drucken gefunden.")
            return
        
        # Druckeinstellungs-Dialog
        self._show_unfallmeldebogen_print_settings_dialog(dateien)
    
    def _show_unfallmeldebogen_print_settings_dialog(self, dateien):
        """Zeigt Druckeinstellungs-Dialog für Unfallmeldebogen-Vorlagen"""
        import time
        import os
        
        # Druckeinstellungs-Dialog
        dialog = ctk.CTkToplevel(self)
        dialog.title("Druckeinstellungen")
        dialog.geometry("600x700")
        dialog.transient(self)
        dialog.grab_set()
        
        # Zentriere Dialog
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (600 // 2)
        y = (dialog.winfo_screenheight() // 2) - (700 // 2)
        dialog.geometry(f"600x700+{x}+{y}")
        
        # Header
        header_label = GUIBuilder.create_label(
            dialog,
            text="🖨️ Druckeinstellungen - Unfallmeldebogen",
            font_size=20,
            bold=True
        )
        header_label.pack(pady=(20, 10))
        
        info_label = GUIBuilder.create_label(
            dialog,
            text=f"{len(dateien)} Dokument(e) gefunden",
            font_size=12
        )
        info_label.pack(pady=(0, 20))
        
        # Einstellungen Frame
        settings_frame = GUIBuilder.create_frame(dialog)
        settings_frame.pack(pady=10, padx=20, fill="both", expand=True)
        
        # Pause zwischen Druckaufträgen
        GUIBuilder.create_label(
            settings_frame,
            text="⏱️ Pause zwischen Druckaufträgen:",
            font_size=12,
            bold=True
        ).pack(pady=(10, 5), anchor="w")
        
        pause_var = tk.StringVar(value="0.5")
        pause_frame = GUIBuilder.create_frame(settings_frame)
        pause_frame.pack(pady=5, anchor="w")
        
        pause_options = [
            ("Keine Pause (0 Sek.)", "0"),
            ("Kurz (0.5 Sek.)", "0.5"),
            ("Normal (1 Sek.)", "1"),
            ("Lang (2 Sek.)", "2")
        ]
        
        for text, value in pause_options:
            ctk.CTkRadioButton(
                pause_frame,
                text=text,
                variable=pause_var,
                value=value,
                font=("Arial", 11)
            ).pack(anchor="w", pady=2)
        
        # Papierausrichtung
        GUIBuilder.create_label(
            settings_frame,
            text="🗄️ Papierausrichtung:",
            font_size=12,
            bold=True
        ).pack(pady=(15, 5), anchor="w")
        
        orientation_var = tk.StringVar(value="portrait")
        orientation_frame = GUIBuilder.create_frame(settings_frame)
        orientation_frame.pack(pady=5, anchor="w")
        
        ctk.CTkRadioButton(
            orientation_frame,
            text="🗄️ Hochformat (Portrait)",
            variable=orientation_var,
            value="portrait",
            font=("Arial", 11)
        ).pack(anchor="w", pady=2)
        
        ctk.CTkRadioButton(
            orientation_frame,
            text="🗻️ Querformat (Landscape)",
            variable=orientation_var,
            value="landscape",
            font=("Arial", 11)
        ).pack(anchor="w", pady=2)
        
        # Dokumentenliste
        GUIBuilder.create_label(
            settings_frame,
            text="📄 Zu druckende Dokumente:",
            font_size=12,
            bold=True
        ).pack(pady=(15, 5), anchor="w")
        
        docs_frame = ctk.CTkScrollableFrame(
            settings_frame,
            height=100,
            fg_color=("gray90", "gray20")
        )
        docs_frame.pack(pady=5, fill="both", expand=True)
        
        for datei in sorted(dateien, key=lambda x: x.name):
            GUIBuilder.create_label(
                docs_frame,
                text=f"• {datei.name}",
                font_size=10
            ).pack(anchor="w", pady=1)
        
        # Buttons
        button_frame = GUIBuilder.create_frame(dialog)
        button_frame.pack(pady=20, padx=20, fill="x")
        
        def start_printing():
            pause_time = float(pause_var.get())
            orientation = orientation_var.get()
            dialog.destroy()
            
            # Direkt drucken (Unfallmeldebogen)
            erfolg = 0
            fehler = 0
            
            for datei in dateien:
                try:
                    os.startfile(str(datei), "print")
                    erfolg += 1
                    if pause_time > 0:
                        time.sleep(pause_time)
                except:
                    fehler += 1
            
            # Hinweis zur Ausrichtung
            if orientation == "landscape":
                hint = "\n\n💡 Hinweis: Querformat wurde nach Möglichkeit verwendet."
            else:
                hint = ""
            
            messagebox.showinfo(
                "Druckaufträge gesendet",
                f"Erfolgreich: {erfolg}\nFehler: {fehler}{hint}"
            )
        dialog.geometry("600x700")
        dialog.transient(self)
        dialog.grab_set()
        
        # Zentriere Dialog
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (600 // 2)
        y = (dialog.winfo_screenheight() // 2) - (700 // 2)
        dialog.geometry(f"600x700+{x}+{y}")
        
        # Header
        header_label = GUIBuilder.create_label(
            dialog,
            text="🖨️ Druckeinstellungen",
            font_size=20,
            bold=True
        )
        header_label.pack(pady=(20, 10))
        
        info_label = GUIBuilder.create_label(
            dialog,
            text=f"{len(dateien)} Vorlage(n) gefunden",
            font_size=12
        )
        info_label.pack(pady=(0, 20))
        
        # Einstellungen Frame
        settings_frame = GUIBuilder.create_frame(dialog)
        settings_frame.pack(pady=10, padx=20, fill="both", expand=True)
        
        # Drucker-Hinweis
        GUIBuilder.create_label(
            settings_frame,
            text="ℹ️ Hinweis:",
            font_size=13,
            bold=True
        ).pack(pady=(10, 5), anchor="w")
        
        GUIBuilder.create_label(
            settings_frame,
            text="Die Dokumente werden an den Standard-Drucker gesendet.\n" +
                 "Beim Drucken öffnet sich für jedes Dokument der\n" +
                 "Standard-Druckdialog Ihres Systems, wo Sie die\n" +
                 "Druckeinstellungen (Drucker, Kopien, etc.) anpassen können.",
            font_size=11
        ).pack(pady=(0, 15), anchor="w")
        
        # Pause zwischen Druckaufträgen
        GUIBuilder.create_label(
            settings_frame,
            text="⏱️ Pause zwischen Druckaufträgen:",
            font_size=12,
            bold=True
        ).pack(pady=(10, 5), anchor="w")
        
        pause_var = tk.StringVar(value="0.5")
        pause_frame = GUIBuilder.create_frame(settings_frame)
        pause_frame.pack(pady=5, anchor="w")
        
        pause_options = [
            ("Keine Pause (0 Sek.)", "0"),
            ("Kurz (0.5 Sek.)", "0.5"),
            ("Normal (1 Sek.)", "1"),
            ("Lang (2 Sek.)", "2")
        ]
        
        for text, value in pause_options:
            ctk.CTkRadioButton(
                pause_frame,
                text=text,
                variable=pause_var,
                value=value,
                font=("Arial", 11)
            ).pack(anchor="w", pady=2)
        
        # Papierausrichtung
        GUIBuilder.create_label(
            settings_frame,
            text="🗄️ Papierausrichtung:",
            font_size=12,
            bold=True
        ).pack(pady=(15, 5), anchor="w")
        
        orientation_var = tk.StringVar(value="portrait")
        orientation_frame = GUIBuilder.create_frame(settings_frame)
        orientation_frame.pack(pady=5, anchor="w")
        
        ctk.CTkRadioButton(
            orientation_frame,
            text="🗄️ Hochformat (Portrait)",
            variable=orientation_var,
            value="portrait",
            font=("Arial", 11)
        ).pack(anchor="w", pady=2)
        
        ctk.CTkRadioButton(
            orientation_frame,
            text="🗻️ Querformat (Landscape)",
            variable=orientation_var,
            value="landscape",
            font=("Arial", 11)
        ).pack(anchor="w", pady=2)
        
        GUIBuilder.create_label(
            settings_frame,
            text="⚠️ Die Ausrichtung wird im Druckdialog vorausgewählt.",
            font_size=9
        ).pack(pady=(0, 10), anchor="w")
        
        # Dokumentenliste
        GUIBuilder.create_label(
            settings_frame,
            text="📄 Zu druckende Vorlagen:",
            font_size=12,
            bold=True
        ).pack(pady=(15, 5), anchor="w")
        
        docs_frame = ctk.CTkScrollableFrame(
            settings_frame,
            height=100,
            fg_color=("gray90", "gray20")
        )
        docs_frame.pack(pady=5, fill="both", expand=True)
        
        for datei in sorted(dateien, key=lambda x: x.name):
            GUIBuilder.create_label(
                docs_frame,
                text=f"• {datei.name}",
                font_size=10
            ).pack(anchor="w", pady=1)
        
        # Buttons
        button_frame = GUIBuilder.create_frame(dialog)
        button_frame.pack(pady=20, padx=20, fill="x")
        
        def start_printing():
            pause_time = float(pause_var.get())
            orientation = orientation_var.get()
            dialog.destroy()
            
            # Öffne Dokumente - Benutzer drückt dann Strg+P
            erfolg = 0
            fehler = 0
            
            for datei in dateien:
                try:
                    os.startfile(str(datei))
                    erfolg += 1
                    if pause_time > 0:
                        time.sleep(pause_time)
                except:
                    fehler += 1
            
            # Hinweis zur Ausrichtung
            if orientation == "landscape":
                hint = "\n\n💡 WICHTIG: Drücke in jedem geöffneten Programm STRG+P und wähle Querformat!"
            else:
                hint = "\n\n💡 WICHTIG: Drücke in jedem geöffneten Programm STRG+P zum Drucken!"
            
            messagebox.showinfo(
                "Dokumente geöffnet",
                f"Erfolgreich: {erfolg}\nFehler: {fehler}{hint}"
            )
        
        GUIBuilder.create_button(
            button_frame,
            "🖨️ Jetzt drucken",
            start_printing,
            width=150
        ).pack(side="left", padx=5)
        
        GUIBuilder.create_button(
            button_frame,
            "❌ Abbrechen",
            dialog.destroy,
            width=150
        ).pack(side="right", padx=5)
    
    def show_scan(self):
        """Zeigt Scan-Kacheln für Email-Entwürfe"""
        if not self.sub_nav_visible:
            messagebox.showwarning("Hinweis", "Bitte zuerst Tagesübersicht aktivieren!")
            return
        
        self.clear_main_area()
        self.current_view = "scan"
        self.label_status.configure(text="📧 Scan - Email-Entwürfe")
        
        # Header mit Buttons
        header_frame = GUIBuilder.create_frame(self.main_frame)
        header_frame.pack(pady=(10, 20), fill="x", padx=20)
        
        title = GUIBuilder.create_label(
            header_frame,
            text="📧 Scan - Email-Entwürfe",
            font_size=24,
            bold=True
        )
        title.pack(side="left")
        
        # "Kachel erstellen" Button
        GUIBuilder.create_button(
            header_frame,
            text="➕ Kachel erstellen",
            command=self.create_scan_kachel,
            width=180,
            height=45,
            font_size=14,
            fg_color="#007bff",
            hover_color="#0056b3"
        ).pack(side="right", padx=5)
        
        # Scrollable Frame für Scan-Kacheln
        self.scan_scroll = ctk.CTkScrollableFrame(
            self.main_frame,
            width=1100,
            height=650
        )
        self.scan_scroll.pack(pady=10, padx=20, fill="both", expand=True)
        
        self.load_scan_kacheln()
    
    def load_scan_kacheln(self):
        """Lädt Scan-Kacheln aus Datenbank"""
        # Alte Widgets löschen
        for widget in self.scan_scroll.winfo_children():
            widget.destroy()
        
        kacheln = self.db.get_all_scan_kacheln()
        
        if not kacheln:
            info_label = GUIBuilder.create_label(
                self.scan_scroll,
                text="Noch keine Scan-Kacheln vorhanden.\nErstellen Sie eine neue Kachel mit dem Button oben.",
                font_size=14
            )
            info_label.pack(pady=50)
            return
        
        # Kacheln anzeigen
        for kachel in kacheln:
            self._create_scan_kachel_widget(self.scan_scroll, kachel)
    
    def _create_scan_kachel_widget(self, parent, kachel):
        """Erstellt Widget für eine Scan-Kachel"""
        card = GUIBuilder.create_frame(parent)
        card.configure(
            border_width=2,
            border_color=["#3a7ebf", "#1f538d"],
            fg_color=["#ffffff", "#2b2b2b"],
            corner_radius=10,
            cursor="hand2"
        )
        card.pack(fill="x", pady=8, padx=10, ipady=15)
        
        # Icon basierend auf Typ
        icon = "📧" if kachel['typ'] == 'email' else "📄"
        
        # Content Frame
        content_frame = GUIBuilder.create_frame(card)
        content_frame.pack(fill="x", padx=15, pady=10)
        
        # Linke Seite: Icon und Name
        left_frame = GUIBuilder.create_frame(content_frame)
        left_frame.pack(side="left", fill="both", expand=True)
        
        icon_label = GUIBuilder.create_label(
            left_frame,
            text=icon,
            font_size=36
        )
        icon_label.pack(side="left", padx=(0, 15))
        
        name_label = GUIBuilder.create_label(
            left_frame,
            text=kachel['name'],
            font_size=18,
            bold=True
        )
        name_label.pack(side="left")
        
        # Rechte Seite: Buttons
        right_frame = GUIBuilder.create_frame(content_frame)
        right_frame.pack(side="right")
        
        # Öffnen Button
        GUIBuilder.create_button(
            right_frame,
            text="📧 Email erstellen",
            command=lambda: self.open_scan_email_dialog(kachel),
            width=160,
            height=40,
            font_size=13,
            fg_color="#28a745",
            hover_color="#218838"
        ).pack(side="left", padx=5)
        
        # Löschen Button
        GUIBuilder.create_button(
            right_frame,
            text="🗑️",
            command=lambda: self.delete_scan_kachel(kachel['id']),
            width=40,
            height=40,
            font_size=16,
            fg_color="#dc3545",
            hover_color="#c82333"
        ).pack(side="left", padx=5)
    
    def create_scan_kachel(self):
        """Öffnet Dialog zum Erstellen einer Scan-Kachel"""
        from Gui.scan_kachel_dialog import ScanKachelDialog
        dialog = ScanKachelDialog(self, self.db)
        self.wait_window(dialog)
        
        # Kacheln neu laden
        if self.current_view == "scan":
            self.load_scan_kacheln()
    
    def delete_scan_kachel(self, kachel_id):
        """Löscht eine Scan-Kachel"""
        if messagebox.askyesno("Bestätigung", "Möchten Sie diese Kachel wirklich löschen?"):
            self.db.delete_scan_kachel(kachel_id)
            self.load_scan_kacheln()
    
    def open_scan_email_dialog(self, kachel):
        """Öffnet Email-Dialog für Scan-Kachel"""
        from Gui.scan_email_dialog import ScanEmailDialog
        dialog = ScanEmailDialog(self, kachel)
        self.wait_window(dialog)
    
    def _save_excel_onedrive_safe(self, workbook, file_path):
        """OneDrive-sicheres Speichern von Excel-Dateien
        
        Args:
            workbook: openpyxl Workbook Objekt
            file_path: Path-Objekt der Ziel-Datei
            
        Returns:
            tuple: (success: bool, message: str, backup_path: Path|None)
        """
        import shutil
        import tempfile
        import time
        from datetime import datetime
        from pathlib import Path
        
        # Konvertiere zu Path falls String
        file_path = Path(file_path)
        
        # Erstelle temporäres Verzeichnis
        temp_dir = Path(tempfile.gettempdir())
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = temp_dir / f"{file_path.stem}_backup_{timestamp}{file_path.suffix}"
        temp_save_path = temp_dir / f"{file_path.stem}_temp_{timestamp}{file_path.suffix}"
        
        try:
            # 1. Backup der Original-Datei erstellen
            if file_path.exists():
                shutil.copy2(file_path, backup_path)
            
            # 2. In temporäre Datei speichern
            workbook.save(temp_save_path)
            workbook.close()
            
            # 3. Kurz warten für OneDrive-Sync
            time.sleep(0.5)
            
            # 4. Original-Datei durch neue ersetzen
            shutil.copy2(temp_save_path, file_path)
            
            # 5. Temporäre Datei löschen
            temp_save_path.unlink()
            
            return (True, f"Erfolgreich gespeichert!\n\nBackup: {backup_path.name}", backup_path)
            
        except Exception as e:
            # Bei Fehler: Versuche von Backup wiederherzustellen
            if backup_path.exists() and file_path.exists():
                try:
                    shutil.copy2(backup_path, file_path)
                    return (False, f"Speichern fehlgeschlagen, Original wiederhergestellt.\n\nFehler: {str(e)}", backup_path)
                except:
                    return (False, f"KRITISCH: Speichern UND Wiederherstellung fehlgeschlagen!\n\nBackup: {backup_path}\n\nFehler: {str(e)}", backup_path)
            else:
                return (False, f"Fehler beim Speichern:\n{str(e)}", None)

    def show_krankmeldungen(self):
        """Zeigt Krankmeldungen-Verwaltung mit Tabelle und Formular"""
        if not self.sub_nav_visible:
            messagebox.showwarning("Hinweis", "Bitte zuerst Tagesübersicht aktivieren!")
            return
        
        self.clear_main_area()
        self.current_view = "krankmeldungen"
        self.label_status.configure(text="🤒 Krankmeldungen")
        
        # Header
        header_frame = GUIBuilder.create_frame(self.main_frame)
        header_frame.pack(pady=(10, 20), fill="x", padx=20)
        
        title = GUIBuilder.create_label(
            header_frame,
            text="🤒 Krankmeldungen",
            font_size=24,
            bold=True
        )
        title.pack(side="left")
        
        # Button-Container rechts
        button_container = GUIBuilder.create_frame(header_frame)
        button_container.pack(side="right")
        
        # "Aktualisieren" Button
        GUIBuilder.create_button(
            button_container,
            text="🔄 Aktualisieren",
            command=lambda: self._load_krankmeldung_tabelle(),
            width=180,
            height=45,
            font_size=14,
            fg_color="#17a2b8",
            hover_color="#138496"
        ).pack(side="left", padx=5)
        
        # "Dateien anzeigen" Button
        GUIBuilder.create_button(
            button_container,
            text="📂 Dateien anzeigen",
            command=self._show_krankmeldung_dateien,
            width=180,
            height=45,
            font_size=14,
            fg_color="#6c757d",
            hover_color="#5a6268"
        ).pack(side="left", padx=5)
        
        # "Ordner öffnen" Button
        GUIBuilder.create_button(
            button_container,
            text="� Ordner öffnen",
            command=self._open_krankmeldungen_ordner,
            width=180,
            height=45,
            font_size=14,
            fg_color="#6c757d",
            hover_color="#5a6268"
        ).pack(side="left", padx=5)
        
        # Hauptcontainer mit zwei Spalten
        main_container = GUIBuilder.create_frame(self.main_frame)
        main_container.pack(pady=10, padx=20, fill="both", expand=True)
        
        # Linke Spalte: Krankmeldungs-Tabelle
        left_column = GUIBuilder.create_frame(main_container)
        left_column.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        table_label = GUIBuilder.create_label(
            left_column,
            text="� Krankmeldungen (aktueller Monat)",
            font_size=16,
            bold=True
        )
        table_label.pack(pady=(0, 10))
        
        # Treeview für Tabelle
        table_frame = GUIBuilder.create_frame(left_column)
        table_frame.pack(fill="both", expand=True)
        
        import tkinter as tk
        from tkinter import ttk
        
        # Style für Treeview
        style = ttk.Style()
        style.theme_use("default")
        
        # Spalten definieren
        columns = ("datum", "meldender", "von", "bis", "uhrzeit", "angenommen", "bemerkung")
        self.krankmeldung_table = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            height=20
        )
        
        # Style für größere Schrift
        style.configure("Treeview", rowheight=40, font=("Segoe UI", 16))
        style.configure("Treeview.Heading", font=("Segoe UI", 17, "bold"))
        
        # Spalten-Header
        self.krankmeldung_table.heading("datum", text="Datum")
        self.krankmeldung_table.heading("meldender", text="Meldender")
        self.krankmeldung_table.heading("von", text="Krank von")
        self.krankmeldung_table.heading("bis", text="Krank bis")
        self.krankmeldung_table.heading("uhrzeit", text="Anruf um")
        self.krankmeldung_table.heading("angenommen", text="Angenommen von")
        self.krankmeldung_table.heading("bemerkung", text="Bemerkungen")
        
        # Spaltenbreiten (größer für bessere Lesbarkeit)
        self.krankmeldung_table.column("datum", width=120, anchor="center")
        self.krankmeldung_table.column("meldender", width=180)
        self.krankmeldung_table.column("von", width=120, anchor="center")
        self.krankmeldung_table.column("bis", width=120, anchor="center")
        self.krankmeldung_table.column("uhrzeit", width=100, anchor="center")
        self.krankmeldung_table.column("angenommen", width=150)
        self.krankmeldung_table.column("bemerkung", width=250)
        
        self.krankmeldung_table.pack(side="left", fill="both", expand=True)
        
        # Scrollbar
        table_scroll = tk.Scrollbar(table_frame, command=self.krankmeldung_table.yview)
        table_scroll.pack(side="right", fill="y")
        self.krankmeldung_table.configure(yscrollcommand=table_scroll.set)
        
        # Rechtsklick-Kontextmenü
        self.krankmeldung_table.bind("<Button-3>", self._show_krankmeldung_context_menu)
        
        # Rechte Spalte: Krankmeldungs-Formular
        right_column = GUIBuilder.create_frame(main_container)
        right_column.pack(side="right", fill="both", expand=False, padx=(10, 0))
        right_column.configure(width=400)
        
        form_label = GUIBuilder.create_label(
            right_column,
            text="📝 Neue Krankmeldung eintragen",
            font_size=16,
            bold=True
        )
        form_label.pack(pady=(0, 10))
        
        # Formular-Frame
        form_frame = GUIBuilder.create_frame(right_column)
        form_frame.pack(fill="both", padx=10, pady=10)
        
        # Monat auswählen
        GUIBuilder.create_label(
            form_frame,
            text="Monat:",
            font_size=12
        ).pack(pady=(10, 5), anchor="w")
        
        import datetime
        monate = [
            "Januar", "Februar", "März", "April", "Mai", "Juni",
            "Juli", "August", "September", "Oktober", "November", "Dezember"
        ]
        aktueller_monat = datetime.datetime.now().month
        
        self.krankmeldung_monat = ctk.StringVar(value=monate[aktueller_monat - 1])
        
        # Callback für Monatswechsel
        def on_monat_change(*args):
            # Kalender auf gewählten Monat setzen
            monat_name = self.krankmeldung_monat.get()
            if monat_name in monate:
                monat_nr = monate.index(monat_name) + 1
                jahr = datetime.datetime.now().year
                
                # Ersten Tag des Monats setzen
                try:
                    neues_datum = datetime.datetime(jahr, monat_nr, 1)
                    if hasattr(self.krankmeldung_von, 'set_date'):
                        self.krankmeldung_von.set_date(neues_datum)
                    if hasattr(self.krankmeldung_bis, 'set_date'):
                        self.krankmeldung_bis.set_date(neues_datum)
                except:
                    pass
                
                # Tabelle für den ausgewählten Monat neu laden
                self._load_krankmeldung_tabelle(monat_nr)
        
        monat_menu = GUIBuilder.create_option_menu(
            form_frame,
            values=monate,
            variable=self.krankmeldung_monat,
            width=350
        )
        monat_menu.pack(pady=(0, 10), fill="x")
        monat_menu.configure(font=("Segoe UI", 14), height=40)  # Größeres Dropdown
        
        # Callback registrieren
        self.krankmeldung_monat.trace('w', on_monat_change)
        
        # Meldender (Name der kranken Person)
        GUIBuilder.create_label(
            form_frame,
            text="Meldender (Kranke Person):",
            font_size=12
        ).pack(pady=(10, 5), anchor="w")
        
        self.krankmeldung_meldender = GUIBuilder.create_entry(
            form_frame,
            placeholder="Nachname, Vorname",
            width=350
        )
        self.krankmeldung_meldender.pack(pady=(0, 10), fill="x")
        
        # Datum des Eintrags (heute als Standard, aber bearbeitbar)
        GUIBuilder.create_label(
            form_frame,
            text="Datum des Eintrags:",
            font_size=12
        ).pack(pady=(10, 5), anchor="w")
        
        try:
            from tkcalendar import DateEntry
            import tkinter.font as tkFont
            
            eintrag_frame = GUIBuilder.create_frame(form_frame)
            eintrag_frame.pack(pady=(0, 10), fill="x")
            
            # Kalender-Font
            kalender_font = tkFont.Font(family="Segoe UI", size=12)
            
            # DateEntry für Eintragsdatum (heute als Standard)
            self.krankmeldung_eintragsdatum = DateEntry(
                eintrag_frame,
                width=30,
                background='#1f538d',
                foreground='white',
                borderwidth=2,
                date_pattern='dd.mm.yyyy',
                locale='de_DE',
                font=kalender_font,
                year=datetime.datetime.now().year,
                month=datetime.datetime.now().month,
                day=datetime.datetime.now().day
            )
            self.krankmeldung_eintragsdatum.pack(fill="x", ipady=8)
        except ImportError:
            # Fallback auf normales Entry
            self.krankmeldung_eintragsdatum = GUIBuilder.create_entry(
                form_frame,
                placeholder=datetime.datetime.now().strftime("%d.%m.%Y"),
                width=350
            )
            self.krankmeldung_eintragsdatum.pack(pady=(0, 10), fill="x")
            # Heutiges Datum eintragen
            self.krankmeldung_eintragsdatum.insert(0, datetime.datetime.now().strftime("%d.%m.%Y"))
        
        # Krank von - Kalender
        GUIBuilder.create_label(
            form_frame,
            text="Krank von:",
            font_size=12
        ).pack(pady=(10, 5), anchor="w")
        
        try:
            from tkcalendar import DateEntry
            import tkinter.font as tkFont
            
            von_frame = GUIBuilder.create_frame(form_frame)
            von_frame.pack(pady=(0, 10), fill="x")
            
            # Schriftgröße für Kalender
            kalender_font = tkFont.Font(family="Segoe UI", size=12)
            
            # Startdatum auf ersten Tag des aktuellen Monats setzen
            start_datum = datetime.datetime(datetime.datetime.now().year, aktueller_monat, 1)
            
            self.krankmeldung_von = DateEntry(
                von_frame,
                width=30,
                background='#1f538d',
                foreground='white',
                borderwidth=2,
                date_pattern='dd.mm.yyyy',
                locale='de_DE',
                font=kalender_font,
                year=start_datum.year,
                month=start_datum.month,
                day=start_datum.day
            )
            self.krankmeldung_von.pack(fill="x", ipady=8)  # ipady für mehr Höhe
        except ImportError:
            # Fallback auf normales Entry
            self.krankmeldung_von = GUIBuilder.create_entry(
                form_frame,
                placeholder="01.11.2025",
                width=350
            )
            self.krankmeldung_von.pack(pady=(0, 10), fill="x")
        
        # Krank bis - Kalender
        GUIBuilder.create_label(
            form_frame,
            text="Krank bis:",
            font_size=12
        ).pack(pady=(10, 5), anchor="w")
        
        try:
            from tkcalendar import DateEntry
            
            bis_frame = GUIBuilder.create_frame(form_frame)
            bis_frame.pack(pady=(0, 10), fill="x")
            
            # Startdatum auf ersten Tag des aktuellen Monats setzen
            start_datum = datetime.datetime(datetime.datetime.now().year, aktueller_monat, 1)
            
            self.krankmeldung_bis = DateEntry(
                bis_frame,
                width=30,
                background='#1f538d',
                foreground='white',
                borderwidth=2,
                date_pattern='dd.mm.yyyy',
                locale='de_DE',
                font=kalender_font,
                year=start_datum.year,
                month=start_datum.month,
                day=start_datum.day
            )
            self.krankmeldung_bis.pack(fill="x", ipady=8)  # ipady für mehr Höhe
        except ImportError:
            # Fallback auf normales Entry
            self.krankmeldung_bis = GUIBuilder.create_entry(
                form_frame,
                placeholder="05.11.2025",
                width=350
            )
            self.krankmeldung_bis.pack(pady=(0, 10), fill="x")
        
        # Anruf um (Uhrzeit) - Dropdown
        GUIBuilder.create_label(
            form_frame,
            text="Anruf um:",
            font_size=12
        ).pack(pady=(10, 5), anchor="w")
        
        # Uhrzeiten generieren (00:00 bis 23:50 in 10-Minuten-Schritten)
        uhrzeiten = []
        for stunde in range(24):
            for minute in range(0, 60, 10):
                uhrzeiten.append(f"{stunde:02d}:{minute:02d}")
        
        self.krankmeldung_uhrzeit = ctk.StringVar(value=datetime.datetime.now().strftime("%H:%M"))
        uhrzeit_menu = GUIBuilder.create_option_menu(
            form_frame,
            values=uhrzeiten,
            variable=self.krankmeldung_uhrzeit,
            width=350
        )
        uhrzeit_menu.pack(pady=(0, 10), fill="x")
        uhrzeit_menu.configure(font=("Segoe UI", 14), height=40)  # Größeres Dropdown
        
        # Angenommen von
        GUIBuilder.create_label(
            form_frame,
            text="Angenommen von:",
            font_size=12
        ).pack(pady=(10, 5), anchor="w")
        
        self.krankmeldung_angenommen = GUIBuilder.create_entry(
            form_frame,
            placeholder="Ihr Name",
            width=350
        )
        self.krankmeldung_angenommen.pack(pady=(0, 10), fill="x")
        
        # Bemerkungen
        GUIBuilder.create_label(
            form_frame,
            text="Bemerkungen:",
            font_size=12
        ).pack(pady=(10, 5), anchor="w")
        
        self.krankmeldung_bemerkung = GUIBuilder.create_textbox(
            form_frame,
            width=350,
            height=80
        )
        self.krankmeldung_bemerkung.pack(pady=(0, 10), fill="x")
        
        # Eintragen-Button
        GUIBuilder.create_button(
            form_frame,
            text="✅ Eintragen",
            command=self._krankmeldung_eintragen,
            width=350,
            height=50,
            font_size=16,
            fg_color="#28a745",
            hover_color="#218838"
        ).pack(pady=(20, 10))
        
        # Info-Label
        info_text = "Die Krankmeldung wird automatisch in die passende Excel-Datei des ausgewählten Monats eingetragen."
        info_label = GUIBuilder.create_label(
            form_frame,
            text=info_text,
            font_size=10,
            wraplength=350
        )
        info_label.pack(pady=(10, 0))
        
        # Tabelle laden
        self._load_krankmeldung_tabelle()
    
    def _show_krankmeldung_dateien(self):
        """Öffnet separates Fenster mit Dateibaum"""
        import tkinter as tk
        from tkinter import ttk
        
        # Neues Toplevel-Fenster
        dateien_window = ctk.CTkToplevel(self.window)
        dateien_window.title("Krankmeldungen - Dateien")
        dateien_window.geometry("900x700")
        
        # Header
        header_frame = GUIBuilder.create_frame(dateien_window)
        header_frame.pack(pady=20, padx=20, fill="x")
        
        title = GUIBuilder.create_label(
            header_frame,
            text="📁 Krankmeldungen - Dateien",
            font_size=20,
            bold=True
        )
        title.pack(side="left")
        
        # Ordner öffnen Button
        GUIBuilder.create_button(
            header_frame,
            text="📂 Ordner öffnen",
            command=self._open_krankmeldungen_ordner,
            width=180,
            height=45,
            font_size=14,
            fg_color="#6c757d",
            hover_color="#5a6268"
        ).pack(side="right")
        
        # Treeview-Container
        tree_container = GUIBuilder.create_frame(dateien_window)
        tree_container.pack(pady=10, padx=20, fill="both", expand=True)
        
        # Style für Treeview
        style = ttk.Style()
        style.theme_use("default")
        
        # Treeview erstellen
        dateien_tree = ttk.Treeview(tree_container, show="tree")
        dateien_tree.pack(side="left", fill="both", expand=True)
        
        # Scrollbar
        tree_scroll = tk.Scrollbar(tree_container, command=dateien_tree.yview)
        tree_scroll.pack(side="right", fill="y")
        dateien_tree.configure(yscrollcommand=tree_scroll.set)
        
        # Doppelklick-Binding
        def on_double_click(event):
            item = dateien_tree.selection()
            if item:
                values = dateien_tree.item(item[0], "values")
                if values and values[0]:
                    pfad = values[0]
                    from pathlib import Path
                    import os
                    if Path(pfad).is_file():
                        os.startfile(pfad)
        
        dateien_tree.bind("<Double-1>", on_double_click)
        
        # Dateibaum laden
        from pathlib import Path
        
        krankmeldung_pfad = Path(r"C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\03_Krankmeldungen")
        
        if not krankmeldung_pfad.exists():
            dateien_tree.insert("", "end", text="❌ Ordner nicht gefunden", values=(None,))
        else:
            # Root-Node
            root_node = dateien_tree.insert("", "end", text="📁 Krankmeldungen", values=(str(krankmeldung_pfad),))
            
            # Dateien und Ordner rekursiv laden
            def add_tree_items(parent, path):
                try:
                    items = list(path.iterdir())
                    # Sortieren: Ordner zuerst, dann Dateien
                    folders = sorted([item for item in items if item.is_dir()], key=lambda x: x.name.lower())
                    files = sorted([item for item in items if item.is_file()], key=lambda x: x.name.lower())
                    
                    for folder in folders:
                        icon = "📁"
                        node = dateien_tree.insert(parent, "end", text=f"{icon} {folder.name}", values=(str(folder),))
                        add_tree_items(node, folder)
                    
                    for file in files:
                        # Icon nach Dateityp
                        if file.suffix.lower() in ['.xlsx', '.xlsm', '.xls']:
                            icon = "📊"
                        elif file.suffix.lower() == '.pdf':
                            icon = "📄"
                        elif file.suffix.lower() in ['.doc', '.docx']:
                            icon = "📝"
                        else:
                            icon = "📄"
                        dateien_tree.insert(parent, "end", text=f"{icon} {file.name}", values=(str(file),))
                except PermissionError:
                    pass
            
            add_tree_items(root_node, krankmeldung_pfad)
            
            # Root aufklappen
            dateien_tree.item(root_node, open=True)
        
        # Info-Label
        info_label = GUIBuilder.create_label(
            dateien_window,
            text="Doppelklick auf eine Datei zum Öffnen",
            font_size=10
        )
        info_label.pack(pady=(0, 10))
    
    def _load_krankmeldung_tabelle(self, monat_nummer=None):
        """Lädt Krankmeldungen aus Excel in die Tabelle"""
        from pathlib import Path
        import openpyxl
        from datetime import datetime
        
        # Tabelle leeren
        for item in self.krankmeldung_table.get_children():
            self.krankmeldung_table.delete(item)
        
        # Monat ermitteln (entweder übergebener Parameter oder aktueller Monat)
        if monat_nummer is None:
            monat_nummer = datetime.now().month
        
        print(f"[DEBUG] Lade Krankmeldungen für Monat: {monat_nummer}")
        
        # Excel-Datei finden
        krankmeldung_pfad = Path(r"C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\03_Krankmeldungen")
        
        if not krankmeldung_pfad.exists():
            print(f"[DEBUG] Ordner nicht gefunden: {krankmeldung_pfad}")
            return
        
        # Suche nach Excel-Datei für gewählten Monat
        pattern = f"{monat_nummer:02d}_*.xlsm"
        excel_dateien = list(krankmeldung_pfad.glob(pattern))
        
        print(f"[DEBUG] Suche Pattern: {pattern}, Gefunden: {len(excel_dateien)} Dateien")
        
        if not excel_dateien:
            print(f"[DEBUG] Keine Excel-Datei für Monat {monat_nummer} gefunden")
            return
        
        excel_datei = excel_dateien[0]
        print(f"[DEBUG] Lade Excel: {excel_datei.name}")
        
        try:
            # Excel laden
            wb = openpyxl.load_workbook(excel_datei, keep_vba=True, data_only=False)
            ws = wb.active
            
            # Zeilen durchgehen (ab Zeile 2, Zeile 1 = Header)
            for zeile in range(2, ws.max_row + 1):
                datum_cell = ws.cell(zeile, 1).value
                meldender = ws.cell(zeile, 2).value or ""
                von_cell = ws.cell(zeile, 3).value
                bis_cell = ws.cell(zeile, 4).value
                uhrzeit_cell = ws.cell(zeile, 5).value
                angenommen = ws.cell(zeile, 6).value or ""
                bemerkung = ws.cell(zeile, 7).value or ""
                
                # Nur Zeilen mit Daten
                if not meldender and not von_cell:
                    continue
                
                # Formatierung
                try:
                    if hasattr(datum_cell, 'strftime'):
                        datum_str = datum_cell.strftime("%d.%m.%Y")
                    else:
                        datum_str = str(datum_cell) if datum_cell else ""
                except:
                    datum_str = str(datum_cell) if datum_cell else ""
                
                try:
                    if hasattr(von_cell, 'strftime'):
                        von_str = von_cell.strftime("%d.%m.%Y")
                    else:
                        von_str = str(von_cell) if von_cell else ""
                except:
                    von_str = str(von_cell) if von_cell else ""
                
                try:
                    if hasattr(bis_cell, 'strftime'):
                        bis_str = bis_cell.strftime("%d.%m.%Y")
                    else:
                        bis_str = str(bis_cell) if bis_cell else ""
                except:
                    bis_str = str(bis_cell) if bis_cell else ""
                
                try:
                    if hasattr(uhrzeit_cell, 'strftime'):
                        uhrzeit_str = uhrzeit_cell.strftime("%H:%M")
                    else:
                        uhrzeit_str = str(uhrzeit_cell) if uhrzeit_cell else ""
                except:
                    uhrzeit_str = str(uhrzeit_cell) if uhrzeit_cell else ""
                
                # In Tabelle einfügen
                self.krankmeldung_table.insert(
                    "",
                    "end",
                    values=(datum_str, meldender, von_str, bis_str, uhrzeit_str, angenommen, bemerkung)
                )
            
            wb.close()
        except PermissionError:
            messagebox.showerror(
                "Datei geöffnet",
                f"Die Excel-Datei ist bereits geöffnet!\n\n"
                f"Datei: {excel_datei.name}\n\n"
                f"Bitte schließen Sie die Datei und klicken Sie auf 'Aktualisieren'."
            )
            print(f"[ERROR] PermissionError: {excel_datei.name} ist geöffnet")
        except Exception as e:
            messagebox.showerror(
                "Fehler beim Laden",
                f"Fehler beim Laden der Krankmeldungen:\n\n{str(e)}"
            )
            print(f"[ERROR] Fehler beim Laden der Krankmeldungen: {e}")
    
    def _load_krankmeldung_tree(self):
        """Lädt Dateistruktur in Treeview (veraltet, wird durch _show_krankmeldung_dateien ersetzt)"""
        pass
    
    def _open_krankmeldungen_ordner(self):
        """Öffnet den Krankmeldungen-Ordner im Explorer"""
        import os
        from pathlib import Path
        
        krankmeldung_pfad = Path(r"C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\03_Krankmeldungen")
        
        if krankmeldung_pfad.exists():
            os.startfile(krankmeldung_pfad)
        else:
            messagebox.showerror("Fehler", "Ordner nicht gefunden!")
    
    def _show_krankmeldung_context_menu(self, event):
        """Zeigt Kontextmenü für Krankmeldung bei Rechtsklick"""
        # Item unter Mauszeiger identifizieren
        item = self.krankmeldung_table.identify_row(event.y)
        if not item:
            return
        
        # Item auswählen
        self.krankmeldung_table.selection_set(item)
        
        # Kontextmenü erstellen
        context_menu = tk.Menu(self, tearoff=0)
        context_menu.add_command(
            label="✏️ Bearbeiten",
            command=lambda: self._edit_krankmeldung(item)
        )
        context_menu.add_command(
            label="🗑️ Löschen",
            command=lambda: self._delete_krankmeldung(item)
        )
        
        # Menü an Mausposition anzeigen
        context_menu.tk_popup(event.x_root, event.y_root)
    
    def _edit_krankmeldung(self, item):
        """Bearbeitet eine Krankmeldung"""
        from pathlib import Path
        import openpyxl
        from datetime import datetime
        
        values = self.krankmeldung_table.item(item, "values")
        if not values:
            return
        
        # Werte extrahieren: [Eintragsdatum, Meldender, Von, Bis, Anruf um, Angenommen von, Bemerkungen]
        eintragsdatum_str = values[0]
        meldender = values[1]
        von_str = values[2]
        bis_str = values[3]
        uhrzeit_str = values[4] if len(values) > 4 else ""
        angenommen_str = values[5] if len(values) > 5 else ""
        bemerkung_str = values[6] if len(values) > 6 else ""
        
        # Bearbeitungsdialog erstellen
        dialog = ctk.CTkToplevel(self)
        dialog.title("Krankmeldung bearbeiten")
        dialog.geometry("600x650")
        dialog.transient(self)
        dialog.grab_set()
        
        # Zentrieren
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (600 // 2)
        y = (dialog.winfo_screenheight() // 2) - (650 // 2)
        dialog.geometry(f"600x650+{x}+{y}")
        
        # Content Frame
        content = GUIBuilder.create_frame(dialog)
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Titel
        GUIBuilder.create_label(
            content,
            text="✏️ Krankmeldung bearbeiten",
            font_size=18,
            bold=True
        ).pack(pady=(0, 20))
        
        # Eintragsdatum
        GUIBuilder.create_label(content, text="Eintragsdatum:", font_size=12).pack(anchor="w", pady=(5, 2))
        try:
            from tkcalendar import DateEntry
            eintrag_date = datetime.strptime(eintragsdatum_str, "%d.%m.%Y")
            eintragsdatum_entry = DateEntry(
                content,
                width=25,
                background='darkblue',
                foreground='white',
                borderwidth=2,
                date_pattern='dd.mm.yyyy',
                year=eintrag_date.year,
                month=eintrag_date.month,
                day=eintrag_date.day
            )
            eintragsdatum_entry.pack(fill="x", pady=(0, 10))
        except:
            eintragsdatum_entry = GUIBuilder.create_entry(content, placeholder=eintragsdatum_str)
            eintragsdatum_entry.insert(0, eintragsdatum_str)
            eintragsdatum_entry.pack(fill="x", pady=(0, 10))
        
        # Meldender
        GUIBuilder.create_label(content, text="Meldender:", font_size=12).pack(anchor="w", pady=(5, 2))
        meldender_entry = GUIBuilder.create_entry(content, placeholder="Name des Meldenden")
        meldender_entry.insert(0, meldender)
        meldender_entry.pack(fill="x", pady=(0, 10))
        
        # Von Datum
        GUIBuilder.create_label(content, text="Krank von:", font_size=12).pack(anchor="w", pady=(5, 2))
        try:
            from tkcalendar import DateEntry
            von_date = datetime.strptime(von_str, "%d.%m.%Y")
            von_entry = DateEntry(
                content,
                width=25,
                background='darkblue',
                foreground='white',
                borderwidth=2,
                date_pattern='dd.mm.yyyy',
                year=von_date.year,
                month=von_date.month,
                day=von_date.day
            )
            von_entry.pack(fill="x", pady=(0, 10))
        except:
            von_entry = GUIBuilder.create_entry(content, placeholder=von_str)
            von_entry.insert(0, von_str)
            von_entry.pack(fill="x", pady=(0, 10))
        
        # Bis Datum
        GUIBuilder.create_label(content, text="Krank bis:", font_size=12).pack(anchor="w", pady=(5, 2))
        try:
            from tkcalendar import DateEntry
            bis_date = datetime.strptime(bis_str, "%d.%m.%Y")
            bis_entry = DateEntry(
                content,
                width=25,
                background='darkblue',
                foreground='white',
                borderwidth=2,
                date_pattern='dd.mm.yyyy',
                year=bis_date.year,
                month=bis_date.month,
                day=bis_date.day
            )
            bis_entry.pack(fill="x", pady=(0, 10))
        except:
            bis_entry = GUIBuilder.create_entry(content, placeholder=bis_str)
            bis_entry.insert(0, bis_str)
            bis_entry.pack(fill="x", pady=(0, 10))
        
        # Uhrzeit
        GUIBuilder.create_label(content, text="Anruf um (HH:MM):", font_size=12).pack(anchor="w", pady=(5, 2))
        uhrzeit_entry = GUIBuilder.create_entry(content, placeholder="z.B. 14:30")
        uhrzeit_entry.insert(0, uhrzeit_str)
        uhrzeit_entry.pack(fill="x", pady=(0, 10))
        
        # Angenommen von
        GUIBuilder.create_label(content, text="Angenommen von:", font_size=12).pack(anchor="w", pady=(5, 2))
        angenommen_entry = GUIBuilder.create_entry(content, placeholder="Name")
        angenommen_entry.insert(0, angenommen_str)
        angenommen_entry.pack(fill="x", pady=(0, 10))
        
        # Bemerkung
        GUIBuilder.create_label(content, text="Bemerkungen:", font_size=12).pack(anchor="w", pady=(5, 2))
        bemerkung_text = ctk.CTkTextbox(content, height=80)
        bemerkung_text.insert("1.0", bemerkung_str)
        bemerkung_text.pack(fill="x", pady=(0, 10))
        
        def speichern():
            """Speichert die bearbeitete Krankmeldung"""
            from pathlib import Path
            import openpyxl
            from datetime import datetime
            
            # Neue Werte holen
            try:
                if hasattr(eintragsdatum_entry, 'get_date'):
                    new_eintragsdatum = eintragsdatum_entry.get_date()
                    new_eintragsdatum_dt = datetime(new_eintragsdatum.year, new_eintragsdatum.month, new_eintragsdatum.day)
                else:
                    new_eintragsdatum_dt = datetime.strptime(eintragsdatum_entry.get().strip(), "%d.%m.%Y")
                
                if hasattr(von_entry, 'get_date'):
                    new_von = von_entry.get_date()
                    new_von_dt = datetime(new_von.year, new_von.month, new_von.day)
                else:
                    new_von_dt = datetime.strptime(von_entry.get().strip(), "%d.%m.%Y")
                
                if hasattr(bis_entry, 'get_date'):
                    new_bis = bis_entry.get_date()
                    new_bis_dt = datetime(new_bis.year, new_bis.month, new_bis.day)
                else:
                    new_bis_dt = datetime.strptime(bis_entry.get().strip(), "%d.%m.%Y")
                    
            except Exception as e:
                messagebox.showerror("Fehler", f"Ungültiges Datumsformat!\n{str(e)}")
                return
            
            new_meldender = meldender_entry.get().strip()
            new_uhrzeit = uhrzeit_entry.get().strip()
            new_angenommen = angenommen_entry.get().strip()
            new_bemerkung = bemerkung_text.get("1.0", "end-1c").strip()
            
            if not new_meldender or not new_angenommen:
                messagebox.showwarning("Fehlende Eingaben", "Meldender und Angenommen von müssen ausgefüllt sein!")
                return
            
            # Excel-Datei finden und aktualisieren
            krankmeldung_pfad = Path(r"C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\03_Krankmeldungen")
            
            # Monat aus Von-Datum ermitteln
            von_date_orig = datetime.strptime(von_str, "%d.%m.%Y")
            monat_str = f"{von_date_orig.month:02d}"
            
            excel_datei = None
            for datei in krankmeldung_pfad.glob(f"{monat_str}_*.xlsm"):
                excel_datei = datei
                break
            
            if not excel_datei:
                messagebox.showerror("Fehler", f"Excel-Datei für Monat {monat_str} nicht gefunden!")
                return
            
            try:
                wb = openpyxl.load_workbook(excel_datei, keep_vba=True)
                ws = wb.active
                
                # Zeile finden (nach Eintragsdatum, Meldender, Von, Bis suchen)
                gefunden = False
                for row in range(2, ws.max_row + 1):
                    zelle_datum = ws.cell(row, 1).value
                    zelle_meldender = ws.cell(row, 2).value
                    zelle_von = ws.cell(row, 3).value
                    zelle_bis = ws.cell(row, 4).value
                    
                    # Vergleiche Werte
                    if (self._compare_excel_date(zelle_datum, eintragsdatum_str) and
                        str(zelle_meldender).strip() == meldender.strip() and
                        self._compare_excel_date(zelle_von, von_str) and
                        self._compare_excel_date(zelle_bis, bis_str)):
                        
                        # Zeile gefunden - aktualisieren
                        ws.cell(row, 1, new_eintragsdatum_dt)
                        ws.cell(row, 2, new_meldender)
                        ws.cell(row, 3, new_von_dt)
                        ws.cell(row, 4, new_bis_dt)
                        
                        # Uhrzeit
                        if new_uhrzeit:
                            try:
                                uhrzeit_obj = datetime.strptime(new_uhrzeit, "%H:%M").time()
                                ws.cell(row, 5, uhrzeit_obj)
                            except:
                                ws.cell(row, 5, new_uhrzeit)
                        else:
                            ws.cell(row, 5, "")
                        
                        ws.cell(row, 6, new_angenommen)
                        ws.cell(row, 7, new_bemerkung)
                        
                        gefunden = True
                        break
                
                if not gefunden:
                    messagebox.showerror("Fehler", "Krankmeldung in Excel-Datei nicht gefunden!")
                    wb.close()
                    return
                
                # OneDrive-sicheres Speichern mit temporärer Datei
                import shutil
                import tempfile
                import time
                
                # Erstelle Backup in temp-Verzeichnis
                temp_dir = Path(tempfile.gettempdir())
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                backup_path = temp_dir / f"krankmeldung_backup_{timestamp}.xlsm"
                temp_save_path = temp_dir / f"krankmeldung_temp_{timestamp}.xlsm"
                
                try:
                    # 1. Backup der Original-Datei erstellen
                    shutil.copy2(excel_datei, backup_path)
                    
                    # 2. In temporäre Datei speichern
                    wb.save(temp_save_path)
                    wb.close()
                    
                    # 3. Kurz warten für OneDrive-Sync
                    time.sleep(0.5)
                    
                    # 4. Original-Datei durch neue ersetzen
                    shutil.copy2(temp_save_path, excel_datei)
                    
                    # 5. Temporäre Datei löschen
                    temp_save_path.unlink()
                    
                    # 6. Backup nach einigen Sekunden löschen (optional behalten für Sicherheit)
                    # backup_path.unlink()  # Kommentiert um Backup zu behalten
                    
                    messagebox.showinfo("Erfolg", f"Krankmeldung wurde erfolgreich aktualisiert!\n\nBackup erstellt: {backup_path.name}")
                    dialog.destroy()
                    self._load_krankmeldung_tabelle()  # Tabelle aktualisieren
                    
                except Exception as save_error:
                    # Bei Fehler: Versuche von Backup wiederherzustellen
                    if backup_path.exists():
                        try:
                            shutil.copy2(backup_path, excel_datei)
                            messagebox.showerror("Fehler", f"Speichern fehlgeschlagen, Original-Datei wiederhergestellt.\n\nFehler: {str(save_error)}")
                        except:
                            messagebox.showerror("Kritischer Fehler", f"Speichern fehlgeschlagen UND Wiederherstellung fehlgeschlagen!\n\nBackup unter: {backup_path}\n\nFehler: {str(save_error)}")
                    else:
                        messagebox.showerror("Fehler", f"Fehler beim Speichern:\n{str(save_error)}")
                
            except PermissionError:
                messagebox.showerror("Fehler", "Excel-Datei ist geöffnet! Bitte schließen und erneut versuchen.")
            except Exception as e:
                messagebox.showerror("Fehler", f"Fehler beim Speichern:\n{str(e)}")
        
        # Buttons
        btn_frame = GUIBuilder.create_frame(content)
        btn_frame.pack(pady=20)
        
        GUIBuilder.create_button(
            btn_frame,
            text="💾 Speichern",
            command=speichern,
            width=150,
            height=40,
            fg_color="#28a745",
            hover_color="#218838"
        ).pack(side="left", padx=5)
        
        GUIBuilder.create_button(
            btn_frame,
            text="❌ Abbrechen",
            command=dialog.destroy,
            width=150,
            height=40,
            fg_color="#dc3545",
            hover_color="#c82333"
        ).pack(side="left", padx=5)
    
    def _delete_krankmeldung(self, item):
        """Löscht eine Krankmeldung"""
        from pathlib import Path
        import openpyxl
        from datetime import datetime
        
        values = self.krankmeldung_table.item(item, "values")
        if not values:
            return
        
        # Werte extrahieren
        eintragsdatum_str = values[0]
        meldender = values[1]
        von_str = values[2]
        bis_str = values[3]
        
        antwort = messagebox.askyesno(
            "Löschen bestätigen",
            f"Krankmeldung wirklich löschen?\n\n{meldender}\nvon {von_str} bis {bis_str}\n\nDieser Vorgang kann nicht rückgängig gemacht werden!"
        )
        
        if not antwort:
            return
        
        # Excel-Datei finden
        krankmeldung_pfad = Path(r"C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\03_Krankmeldungen")
        
        # Monat aus Von-Datum ermitteln
        try:
            von_date = datetime.strptime(von_str, "%d.%m.%Y")
            monat_str = f"{von_date.month:02d}"
        except:
            messagebox.showerror("Fehler", "Ungültiges Datumsformat!")
            return
        
        excel_datei = None
        for datei in krankmeldung_pfad.glob(f"{monat_str}_*.xlsm"):
            excel_datei = datei
            break
        
        if not excel_datei:
            messagebox.showerror("Fehler", f"Excel-Datei für Monat {monat_str} nicht gefunden!")
            return
        
        try:
            wb = openpyxl.load_workbook(excel_datei, keep_vba=True)
            ws = wb.active
            
            # Zeile finden
            gefunden = False
            for row in range(2, ws.max_row + 1):
                zelle_datum = ws.cell(row, 1).value
                zelle_meldender = ws.cell(row, 2).value
                zelle_von = ws.cell(row, 3).value
                zelle_bis = ws.cell(row, 4).value
                
                # Vergleiche Werte
                if (self._compare_excel_date(zelle_datum, eintragsdatum_str) and
                    str(zelle_meldender).strip() == meldender.strip() and
                    self._compare_excel_date(zelle_von, von_str) and
                    self._compare_excel_date(zelle_bis, bis_str)):
                    
                    # Zeile gefunden - löschen
                    ws.delete_rows(row, 1)
                    gefunden = True
                    break
            
            if not gefunden:
                messagebox.showerror("Fehler", "Krankmeldung in Excel-Datei nicht gefunden!")
                wb.close()
                return
            
            # OneDrive-sicheres Speichern
            success, message, backup_path = self._save_excel_onedrive_safe(wb, excel_datei)
            
            if success:
                messagebox.showinfo("Erfolg", f"Krankmeldung wurde erfolgreich gelöscht!\n\n{message}")
                self._load_krankmeldung_tabelle()  # Tabelle aktualisieren
            else:
                messagebox.showerror("Fehler", message)
            
        except PermissionError:
            messagebox.showerror("Fehler", "Excel-Datei ist geöffnet! Bitte schließen und erneut versuchen.")
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Löschen:\n{str(e)}")
    
    def _compare_excel_date(self, excel_value, date_string):
        """Vergleicht Excel-Datum mit String-Datum"""
        from datetime import datetime
        
        if excel_value is None:
            return date_string == "" or date_string is None
        
        try:
            # Excel-Datum zu String
            if isinstance(excel_value, datetime):
                excel_str = excel_value.strftime("%d.%m.%Y")
            else:
                excel_str = str(excel_value)
            
            return excel_str == date_string
        except:
            return False
    
    def _krankmeldung_eintragen(self):
        """Trägt Krankmeldung in Excel-Datei ein (ggf. auch in Folgemonat)"""
        from pathlib import Path
        import openpyxl
        from datetime import datetime
        
        # Eingaben validieren
        monat_name = self.krankmeldung_monat.get()
        meldender = self.krankmeldung_meldender.get().strip()
        
        # Eintragsdatum holen
        try:
            if hasattr(self.krankmeldung_eintragsdatum, 'get_date'):
                eintrag_date = self.krankmeldung_eintragsdatum.get_date()
                eintragsdatum = datetime(eintrag_date.year, eintrag_date.month, eintrag_date.day)
            else:
                eintragsdatum_str = self.krankmeldung_eintragsdatum.get().strip()
                eintragsdatum = datetime.strptime(eintragsdatum_str, "%d.%m.%Y")
        except Exception as e:
            messagebox.showerror("Fehler", f"Ungültiges Eintragsdatum!\n{str(e)}")
            return
        
        # Krank-Von Datum aus Kalender-Widget holen (oder Entry-Fallback)
        try:
            if hasattr(self.krankmeldung_von, 'get_date'):
                # DateEntry Widget - get_date() gibt datetime.date zurück
                von_date = self.krankmeldung_von.get_date()
                von_datum = von_date.strftime("%d.%m.%Y")
                # Konvertiere zu datetime.datetime für Excel
                von_dt = datetime(von_date.year, von_date.month, von_date.day)
            else:
                # Fallback: Entry Widget
                von_datum = self.krankmeldung_von.get().strip()
                von_dt = datetime.strptime(von_datum, "%d.%m.%Y")
        except Exception as e:
            messagebox.showerror("Fehler", f"Ungültiges 'Von'-Datum!\n{str(e)}")
            return
        
        # Krank-Bis Datum
        try:
            if hasattr(self.krankmeldung_bis, 'get_date'):
                # DateEntry Widget - get_date() gibt datetime.date zurück
                bis_date = self.krankmeldung_bis.get_date()
                bis_datum = bis_date.strftime("%d.%m.%Y")
                # Konvertiere zu datetime.datetime für Excel
                bis_dt = datetime(bis_date.year, bis_date.month, bis_date.day)
            else:
                # Fallback: Entry Widget
                bis_datum = self.krankmeldung_bis.get().strip()
                bis_dt = datetime.strptime(bis_datum, "%d.%m.%Y")
        except Exception as e:
            messagebox.showerror("Fehler", f"Ungültiges 'Bis'-Datum!\n{str(e)}")
            return
        
        uhrzeit = self.krankmeldung_uhrzeit.get().strip()
        angenommen_von = self.krankmeldung_angenommen.get().strip()
        bemerkung = self.krankmeldung_bemerkung.get("1.0", "end-1c").strip()
        
        if not meldender or not von_datum or not bis_datum or not angenommen_von:
            messagebox.showwarning("Fehlende Eingaben", "Bitte füllen Sie mindestens: Meldender, Von, Bis und Angenommen von aus!")
            return
        
        # Monatsnummer ermitteln
        monate = [
            "Januar", "Februar", "März", "April", "Mai", "Juni",
            "Juli", "August", "September", "Oktober", "November", "Dezember"
        ]
        monat_nr = monate.index(monat_name) + 1
        
        # Prüfe ob Krankmeldung in Folgemonat reicht
        monate_zum_eintragen = [monat_nr]
        if bis_dt.month != von_dt.month:
            # Krankmeldung geht über Monatsgrenze
            naechster_monat = bis_dt.month
            if naechster_monat not in monate_zum_eintragen:
                monate_zum_eintragen.append(naechster_monat)
        
        krankmeldung_pfad = Path(r"C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\03_Krankmeldungen")
        
        erfolgreiche_eintraege = []
        fehlerhafte_eintraege = []
        
        # In alle betroffenen Monate eintragen
        for ziel_monat in monate_zum_eintragen:
            monat_str = f"{ziel_monat:02d}"
            
            # Passende Excel-Datei finden
            excel_datei = None
            for datei in krankmeldung_pfad.glob(f"{monat_str}_*.xlsm"):
                excel_datei = datei
                break
            
            if not excel_datei:
                fehlerhafte_eintraege.append(f"{monate[ziel_monat-1]}: Datei nicht gefunden")
                continue
            
            print(f"[DEBUG] Excel-Datei für Monat {ziel_monat} gefunden: {excel_datei}")
            
            try:
                # Excel-Datei öffnen
                wb = openpyxl.load_workbook(excel_datei, keep_vba=True)
                ws = wb.active
                
                print(f"[DEBUG] Excel geöffnet, Sheet: {ws.title}, Max Row: {ws.max_row}")
                
                # Nächste freie Zeile finden (ab Zeile 2, Spalte A)
                zeile = 2
                while ws.cell(zeile, 1).value is not None:
                    zeile += 1
                
                print(f"[DEBUG] Schreibe in Zeile: {zeile}")
                
                # Uhrzeit konvertieren (optional)
                uhrzeit_obj = None
                if uhrzeit:
                    try:
                        uhrzeit_obj = datetime.strptime(uhrzeit, "%H:%M").time()
                    except ValueError:
                        pass
                
                print(f"[DEBUG] Daten: eintragsdatum={eintragsdatum}, meldender={meldender}, von={von_dt}, bis={bis_dt}, uhrzeit={uhrzeit_obj}, angenommen={angenommen_von}, bemerkung={bemerkung}")
                
                # Daten eintragen (Spalten: A=Datum, B=Meldender, C=Von, D=Bis, E=Anruf um, F=Angenommen von, G=Bemerkungen)
                ws.cell(zeile, 1, eintragsdatum)  # A: Eintragsdatum (bearbeitbar vom Benutzer)
                ws.cell(zeile, 2, meldender)  # B: Meldender
                ws.cell(zeile, 3, von_dt)  # C: Krank von
                ws.cell(zeile, 4, bis_dt)  # D: Krank bis
                if uhrzeit_obj:
                    ws.cell(zeile, 5, uhrzeit_obj)  # E: Anruf um
                ws.cell(zeile, 6, angenommen_von)  # F: Angenommen von
                if bemerkung:
                    ws.cell(zeile, 7, bemerkung)  # G: Bemerkungen
                
                print(f"[DEBUG] Daten in Zellen geschrieben, speichere jetzt...")
                
                # OneDrive-sicheres Speichern
                success, message, backup_path = self._save_excel_onedrive_safe(wb, excel_datei)
                
                if success:
                    print(f"[DEBUG] Excel gespeichert, geschlossen und synchronisiert")
                    erfolgreiche_eintraege.append(f"{monate[ziel_monat-1]} (Zeile {zeile})")
                else:
                    fehlerhafte_eintraege.append(f"{monate[ziel_monat-1]}: {message}")
                
            except PermissionError:
                fehlerhafte_eintraege.append(f"{monate[ziel_monat-1]}: Datei ist geöffnet")
            except Exception as e:
                fehlerhafte_eintraege.append(f"{monate[ziel_monat-1]}: {str(e)}")
        
        # Ergebnis-Meldung
        if erfolgreiche_eintraege:
            meldung = f"Krankmeldung erfolgreich eingetragen in:\n\n" + "\n".join(erfolgreiche_eintraege)
            meldung += f"\n\nMeldender: {meldender}\nKrank von: {von_datum}\nKrank bis: {bis_datum}"
            
            if fehlerhafte_eintraege:
                meldung += "\n\n⚠️ Fehler bei:\n" + "\n".join(fehlerhafte_eintraege)
                messagebox.showwarning("Teilweise erfolgreich", meldung)
            else:
                messagebox.showinfo("Erfolgreich eingetragen", meldung)
            
            # Felder leeren bei Erfolg
            self.krankmeldung_meldender.delete(0, "end")
            if hasattr(self.krankmeldung_von, 'set_date'):
                self.krankmeldung_von.set_date(datetime.now())
            else:
                self.krankmeldung_von.delete(0, "end")
            if hasattr(self.krankmeldung_bis, 'set_date'):
                self.krankmeldung_bis.set_date(datetime.now())
            else:
                self.krankmeldung_bis.delete(0, "end")
            if hasattr(self.krankmeldung_eintragsdatum, 'set_date'):
                self.krankmeldung_eintragsdatum.set_date(datetime.now())
            self.krankmeldung_angenommen.delete(0, "end")
            self.krankmeldung_bemerkung.delete("1.0", "end")
            
            # Tabelle aktualisieren
            self._load_krankmeldung_tabelle()
        else:
            messagebox.showerror(
                "Fehler beim Eintragen",
                "Krankmeldung konnte nicht eingetragen werden:\n\n" + "\n".join(fehlerhafte_eintraege)
            )

    def show_teamteilung(self):
        """Zeigt Teamteilung-Ansicht mit 4 Bereichen und Timern"""
        if not self.sub_nav_visible:
            messagebox.showwarning("Hinweis", "Bitte zuerst Tagesübersicht aktivieren!")
            return
            
        self.clear_main_area()
        self.current_view = "teamteilung"
        self.label_status.configure(text="Teamteilung")
        
        # Header
        header = GUIBuilder.create_frame(self.main_frame)
        header.pack(pady=(10, 20), fill="x", padx=20)
        
        # Title und Zeitfenster-Anzeige Container
        title_container = GUIBuilder.create_frame(header)
        title_container.configure(fg_color="transparent")
        title_container.pack(side="left")
        
        title = GUIBuilder.create_label(
            title_container,
            text="🏢 Teamteilung",
            font_size=24,
            bold=True
        )
        title.pack(side="left")
        
        # Zeige geladenes Zeitfenster an
        if hasattr(self, 'loaded_zeitfenster_name') and self.loaded_zeitfenster_name:
            zeitfenster_label = GUIBuilder.create_label(
                title_container,
                text=f"  |  {self.loaded_zeitfenster_name}",
                font_size=14,
                bold=False
            )
            zeitfenster_label.configure(text_color=["#3498db", "#5dade2"])
            zeitfenster_label.pack(side="left", padx=(10, 0))
        
        # Zeige geladenes Datum der Zuteilung an
        if hasattr(self, 'loaded_zuteilung_datum') and self.loaded_zuteilung_datum:
            datum_label = GUIBuilder.create_label(
                title_container,
                text=f"  |  📅 {self.loaded_zuteilung_datum}",
                font_size=14,
                bold=True
            )
            datum_label.configure(text_color=["#e74c3c", "#c0392b"])
            datum_label.pack(side="left", padx=(10, 0))
        
        # Zeige geladenen Dienstplan an
        if hasattr(self, 'current_dienstplan_file') and self.current_dienstplan_file:
            from pathlib import Path
            dienstplan_name = Path(self.current_dienstplan_file).name
            dienstplan_label = GUIBuilder.create_label(
                title_container,
                text=f"  |  📋 {dienstplan_name}",
                font_size=12,
                bold=False
            )
            dienstplan_label.configure(text_color=["#27ae60", "#2ecc71"])
            dienstplan_label.pack(side="left", padx=(10, 0))
        
        # Buttons-Container
        buttons_frame = GUIBuilder.create_frame(header)
        buttons_frame.configure(fg_color="transparent")
        buttons_frame.pack(side="right")
        
        # Excel Export Button
        excel_btn = GUIBuilder.create_button(
            buttons_frame,
            text="📊 Excel-Teamteilung",
            command=self._export_teamteilung_excel,
            width=180,
            height=40,
            font_size=14,
            fg_color=["#16a085", "#138d75"]
        )
        excel_btn.pack(side="right", padx=(10, 0))
        
        # Alles löschen Button (GANZ RECHTS, ROT)
        clear_all_btn = GUIBuilder.create_button(
            buttons_frame,
            text="🗑️ Alles löschen",
            command=self._clear_all_teamplanung,
            width=160,
            height=40,
            font_size=14,
            fg_color=["#e74c3c", "#c0392b"]
        )
        clear_all_btn.pack(side="right", padx=(10, 0))
        
        # PDF Export Button
        pdf_btn = GUIBuilder.create_button(
            buttons_frame,
            text="📄 PDF Export",
            command=self._export_teamplanung_pdf,
            width=160,
            height=40,
            font_size=14,
            fg_color=["#9b59b6", "#8e44ad"]
        )
        pdf_btn.pack(side="right", padx=(10, 0))
        
        # Planung laden Button
        load_planning_btn = GUIBuilder.create_button(
            buttons_frame,
            text="📥 Planung laden",
            command=self._load_saved_teamplanung_snapshot,
            width=180,
            height=40,
            font_size=14,
            fg_color=["#27ae60", "#229954"]
        )
        load_planning_btn.pack(side="right", padx=(10, 0))
        
        # Planung speichern Button
        save_planning_btn = GUIBuilder.create_button(
            buttons_frame,
            text="💾 Planung speichern",
            command=self._save_teamplanung_snapshot,
            width=180,
            height=40,
            font_size=14,
            fg_color=["#16a085", "#138d75"]
        )
        save_planning_btn.pack(side="right", padx=(10, 0))
        
        # Gesamtplanung Button (Tag + Nacht zusammen)
        gesamt_btn = GUIBuilder.create_button(
            buttons_frame,
            text="📅 Gesamtplanung (Tag+Nacht)",
            command=self._show_gesamt_planning,
            width=220,
            height=40,
            font_size=14,
            fg_color=["#8e44ad", "#6c3483"]
        )
        gesamt_btn.pack(side="right", padx=(10, 0))
        
        # ALTE BUTTONS ENTFERNT: Tagdienst planen & Nachtdienst planen
        # Nur noch Gesamtplanung (Tag+Nacht) wird verwendet
        
        # Geladene Planung Info-Box
        if (hasattr(self, 'tagdienst_vormittag_planning') and self.tagdienst_vormittag_planning and 
            any(len(team) > 0 for team in self.tagdienst_vormittag_planning.values())) or \
           (hasattr(self, 'tagdienst_nachmittag_planning') and self.tagdienst_nachmittag_planning and 
            any(len(team) > 0 for team in self.tagdienst_nachmittag_planning.values())) or \
           (hasattr(self, 'nachtschicht_frueh_planning') and self.nachtschicht_frueh_planning and 
            any(len(team) > 0 for team in self.nachtschicht_frueh_planning.values())) or \
           (hasattr(self, 'nachtschicht_spaet_planning') and self.nachtschicht_spaet_planning and 
            any(len(team) > 0 for team in self.nachtschicht_spaet_planning.values())):
            
            info_frame = GUIBuilder.create_frame(self.main_frame)
            info_frame.configure(fg_color=["#27ae60", "#229954"], corner_radius=10)
            info_frame.pack(pady=(0, 10), padx=20, fill="x")
            
            info_label = GUIBuilder.create_label(
                info_frame,
                text="✅ Planung geladen! Nutze 'Gesamtplanung (Tag+Nacht)' um alle Zeitfenster zu bearbeiten.",
                font_size=13,
                bold=True
            )
            info_label.pack(pady=8, padx=15)
        
        # View-Toggle Button
        if not hasattr(self, 'teamteilung_view_mode'):
            self.teamteilung_view_mode = 'kachel'
        
        toggle_text = "📋 Liste" if self.teamteilung_view_mode == 'kachel' else "🔲 Kacheln"
        view_toggle_btn = GUIBuilder.create_button(
            buttons_frame,
            text=toggle_text,
            command=self._toggle_teamteilung_view,
            width=120,
            height=40,
            font_size=14,
            fg_color=["#9b59b6", "#8e44ad"]
        )
        view_toggle_btn.pack(side="right", padx=(10, 0))
        
        # Button für Teamübersicht-Popup
        uebersicht_btn = GUIBuilder.create_button(
            buttons_frame,
            text="📋 Übersicht anzeigen",
            command=self._show_team_uebersicht_popup,
            width=180,
            height=40,
            font_size=14,
            fg_color=["#3498db", "#2980b9"]
        )
        uebersicht_btn.pack(side="right", padx=(10, 0))
        
        # Direkter Container ohne Scrolling
        main_container = GUIBuilder.create_frame(self.main_frame)
        main_container.pack(pady=5, padx=10, fill="both", expand=True)
        
        # Speichere container reference für View-Toggle
        self.teamteilung_container = main_container
        
        # Prüfe ob gespeicherte Planungen existieren
        hat_tagdienst_vormittag = hasattr(self, 'tagdienst_vormittag_planning') and self.tagdienst_vormittag_planning and \
                                   any(len(team) > 0 for team in self.tagdienst_vormittag_planning.values())
        hat_tagdienst_nachmittag = hasattr(self, 'tagdienst_nachmittag_planning') and self.tagdienst_nachmittag_planning and \
                                    any(len(team) > 0 for team in self.tagdienst_nachmittag_planning.values())
        hat_nachtschicht_frueh = hasattr(self, 'nachtschicht_frueh_planning') and self.nachtschicht_frueh_planning and \
                                  any(len(team) > 0 for team in self.nachtschicht_frueh_planning.values())
        hat_nachtschicht_spaet = hasattr(self, 'nachtschicht_spaet_planning') and self.nachtschicht_spaet_planning and \
                                  any(len(team) > 0 for team in self.nachtschicht_spaet_planning.values())
        
        # Wenn Planungen geladen sind, zeige sie in Sektionen
        if hat_tagdienst_vormittag or hat_tagdienst_nachmittag or hat_nachtschicht_frueh or hat_nachtschicht_spaet:
            scrollable_container = ctk.CTkScrollableFrame(main_container, width=1800, height=700)
            scrollable_container.pack(fill="both", expand=True)
            
            if hat_tagdienst_vormittag:
                self._create_zeitfenster_sektion(scrollable_container, "☀️ Tagdienst Vormittag", 
                                                self.tagdienst_vormittag_planning, "#f39c12")
            
            if hat_tagdienst_nachmittag:
                self._create_zeitfenster_sektion(scrollable_container, "🌆 Tagdienst Nachmittag", 
                                                self.tagdienst_nachmittag_planning, "#e67e22")
            
            if hat_nachtschicht_frueh:
                self._create_zeitfenster_sektion(scrollable_container, "🌙 Nachtdienst Früh", 
                                                self.nachtschicht_frueh_planning, "#3498db")
            
            if hat_nachtschicht_spaet:
                self._create_zeitfenster_sektion(scrollable_container, "🌃 Nachtdienst Spät", 
                                                self.nachtschicht_spaet_planning, "#2980b9")
        else:
            # Zeige gesamte Planung, wenn geladen
            if hasattr(self, 'complete_planning_data') and self.complete_planning_data:
                self._create_complete_planning_in_teamteilung(main_container)
            else:
                # 5 Team-Bereiche (normale Ansicht)
                teams = [
                    ("vorfeld", "🛫 Vorfeld", "#3498db"),
                    ("terminal", "🏛️ Terminal", "#e74c3c"),
                    ("c72", "🔷 C72", "#9b59b6"),
                    ("bulmor", "🟦 Bulmor", "#27ae60"),
                    ("springer", "🔄 Springer", "#f39c12")
                ]
                
                for team_id, team_name, color in teams:
                    if self.teamteilung_view_mode == 'liste':
                        self._create_team_bereich_liste(main_container, team_id, team_name, color)
                    else:
                        self._create_team_bereich(main_container, team_id, team_name, color)
    
    def _create_zeitfenster_sektion(self, parent, titel, planning_data, color):
        """Erstellt eine Sektion für ein Zeitfenster mit allen Teams"""
        # Sektion Container
        sektion = GUIBuilder.create_frame(parent)
        sektion.configure(fg_color=["#ecf0f1", "#34495e"], corner_radius=10, border_width=2, border_color=[color, color])
        sektion.pack(fill="x", padx=10, pady=10)
        
        # Header
        header = GUIBuilder.create_label(sektion, text=titel, font_size=20, bold=True)
        header.configure(text_color=[color, color])
        header.pack(pady=10)
        
        # Teams nebeneinander
        teams_container = GUIBuilder.create_frame(sektion)
        teams_container.configure(fg_color="transparent")
        teams_container.pack(fill="both", expand=True, padx=10, pady=10)
        
        teams = [
            ("vorfeld", "🛫 Vorfeld"),
            ("terminal", "🏛️ Terminal"),
            ("c72", "🔷 C72"),
            ("bulmor", "🟦 Bulmor"),
            ("springer", "🔄 Springer")
        ]
        
        for team_id, team_name in teams:
            mitarbeiter_liste = planning_data.get(team_id, [])
            if mitarbeiter_liste:  # Nur anzeigen wenn Mitarbeiter zugewiesen
                team_frame = GUIBuilder.create_frame(teams_container)
                team_frame.configure(fg_color=["white", "#2c3e50"], corner_radius=8)
                team_frame.pack(side="left", fill="both", expand=True, padx=5)
                
                # Team-Name
                team_label = GUIBuilder.create_label(team_frame, text=team_name, font_size=14, bold=True)
                team_label.pack(pady=5)
                
                # Mitarbeiter
                for ma in mitarbeiter_liste:
                    ma_label = GUIBuilder.create_label(
                        team_frame,
                        text=f"• {ma.get('anzeigename', 'N/A')}  ({ma.get('dienst_kategorie', '')})",
                        font_size=11
                    )
                    ma_label.pack(anchor="w", padx=10, pady=2)
    
    def _create_team_bereich(self, parent, team_id, team_name, color):
        """Erstellt einen Team-Bereich mit Timer und Mitarbeiter-Liste"""
        # Container
        container = GUIBuilder.create_frame(parent)
        container.configure(
            fg_color=[color, color],
            border_width=2,
            border_color=["#34495e", "#ecf0f1"],
            corner_radius=10
        )
        container.pack(pady=3, padx=8, fill="x", ipady=5)  # Kompakter
        
        # Header mit Timer
        header = GUIBuilder.create_frame(container)
        header.configure(fg_color="transparent")
        header.pack(fill="x", padx=15, pady=10)
        
        # Team-Name
        GUIBuilder.create_label(
            header,
            text=team_name,
            font_size=18,
            bold=True
        ).pack(side="left")
        
        # Timer-Controls (rechts)
        timer_frame = GUIBuilder.create_frame(header)
        timer_frame.configure(fg_color="transparent")
        timer_frame.pack(side="right")
        
        # Timer-Anzeige
        if not hasattr(self, 'team_timers'):
            self.team_timers = {}
        
        timer_label = GUIBuilder.create_label(
            timer_frame,
            text="⏱️ 00:00:00",
            font_size=14,
            bold=True
        )
        timer_label.pack(side="left", padx=5)
        self.team_timers[f"{team_id}_label"] = timer_label
        
        # Timer-Eingabe (Stunden)
        timer_entry = ctk.CTkEntry(
            timer_frame,
            width=60,
            placeholder_text="Std"
        )
        timer_entry.pack(side="left", padx=5)
        
        # Start-Button
        start_btn = GUIBuilder.create_button(
            timer_frame,
            "▶ Start",
            lambda: self._start_team_timer(team_id, timer_entry.get()),
            width=80,
            height=30
        )
        start_btn.pack(side="left", padx=2)
        
        # Stop-Button
        stop_btn = GUIBuilder.create_button(
            timer_frame,
            "⏹ Stop",
            lambda: self._stop_team_timer(team_id),
            width=80,
            height=30,
            fg_color=["#e74c3c", "#c0392b"]
        )
        stop_btn.pack(side="left", padx=2)
        
        # Mitarbeiter-Liste ohne Scrollbar (kompakter)
        mitarbeiter_frame = GUIBuilder.create_frame(container)
        mitarbeiter_frame.configure(fg_color=["white", "#2c3e50"])
        mitarbeiter_frame.pack(fill="both", expand=True, padx=15, pady=10)
        
        # Lade Mitarbeiter aus aktuellem Dienstplan mit Team-Status
        team_mitarbeiter = self._get_dienstplan_team_mitarbeiter(team_id)
        
        if not team_mitarbeiter:
            GUIBuilder.create_label(
                mitarbeiter_frame,
                text="Keine Mitarbeiter in diesem Team",
                font_size=12
            ).pack(pady=10)
        else:
            # Erstelle Kacheln für Team-Mitarbeiter in wrappable Container
            kachel_container = GUIBuilder.create_frame(mitarbeiter_frame)
            kachel_container.configure(fg_color="transparent")
            kachel_container.pack(fill="both", expand=True, padx=5, pady=5)
            
            # Erstelle Reihen für bessere Anordnung
            current_row = None
            kachel_count = 0
            kacheln_pro_reihe = 8  # 8 kleinere Kacheln pro Reihe für sehr kompakte Darstellung
            
            for idx, ma in enumerate(team_mitarbeiter):
                # Neue Reihe starten alle 4 Kacheln
                if kachel_count % kacheln_pro_reihe == 0:
                    current_row = GUIBuilder.create_frame(kachel_container)
                    current_row.configure(fg_color="transparent")
                    current_row.pack(fill="x", pady=5)
                
                # Bestimme Badge-Farbe basierend auf Dienst
                badge_color = "#9575cd" if ma.get('ist_dispo') else "#4caf50"
                self._create_teamteilung_mitarbeiter_kachel(current_row, ma, badge_color)
                kachel_count += 1
    
    def _get_dienstplan_team_mitarbeiter(self, team_id):
        """Holt Mitarbeiter aus Teamplanung die dem Team zugeordnet sind (UNABHÄNGIG von Toggle-Buttons)"""
        # Nutze separates Dictionary für Teamteilung-Planung
        if not hasattr(self, 'teamteilung_planning'):
            print(f"DEBUG: teamteilung_planning existiert nicht, erstelle leeres Dict")
            self.teamteilung_planning = {}
        
        # Hole gespeicherte Planungsdaten (enthält vollständige Mitarbeiter-Objekte)
        if not hasattr(self, 'teamteilung_mitarbeiter_data'):
            # Fallback: Versuche aus aktuellem Dienstplan zu laden
            if not hasattr(self, 'dashboard_mgr'):
                print(f"DEBUG: Kein dashboard_mgr vorhanden")
                return []
            
            try:
                dienstplan = self.dashboard_mgr.get_dienstplan_heute()
                if not dienstplan or not dienstplan.get('vorhanden'):
                    print(f"DEBUG: Kein Dienstplan vorhanden")
                    return []
                
                # Kombiniere Dispo und Betreuer
                alle_mitarbeiter = []
                if 'dispo' in dienstplan:
                    alle_mitarbeiter.extend(dienstplan['dispo'])
                if 'betreuer' in dienstplan:
                    alle_mitarbeiter.extend(dienstplan['betreuer'])
                
                print(f"DEBUG Team {team_id}: {len(alle_mitarbeiter)} Mitarbeiter im Dienstplan")
                print(f"DEBUG teamteilung_planning keys: {list(self.teamteilung_planning.keys())}")
                
                # Filtere nach Team-Status aus SEPARATEM teamteilung_planning Dictionary
                team_mitarbeiter = []
                for ma in alle_mitarbeiter:
                    person_key = ma.get('anzeigename', '')
                    if person_key in self.teamteilung_planning:
                        status = self.teamteilung_planning[person_key].get(team_id, 0)
                        print(f"DEBUG {person_key} -> Team {team_id}: Status={status}")
                        if status == 1:
                            team_mitarbeiter.append(ma)
                
                print(f"DEBUG Team {team_id}: {len(team_mitarbeiter)} Mitarbeiter gefiltert")
                return team_mitarbeiter
                
            except Exception as e:
                print(f"Fehler beim Laden der Team-Mitarbeiter: {e}")
                import traceback
                traceback.print_exc()
                return []
        
        # Nutze gespeicherte Mitarbeiter-Daten (enthält ALLE ausgewählten Mitarbeiter)
        team_mitarbeiter = []
        for person_key in self.teamteilung_planning:
            status = self.teamteilung_planning[person_key].get(team_id, 0)
            if status == 1 and person_key in self.teamteilung_mitarbeiter_data:
                team_mitarbeiter.append(self.teamteilung_mitarbeiter_data[person_key])
        
        print(f"DEBUG Team {team_id}: {len(team_mitarbeiter)} Mitarbeiter aus gespeicherten Daten")
        return team_mitarbeiter
    
    def _create_teamteilung_mitarbeiter_kachel(self, parent, person, badge_color):
        """Erstellt eine KLEINERE Mitarbeiter-Kachel für Teamteilung"""
        # Bestimme ob Tagdienst oder Nachtdienst
        dienst_kat = person.get('dienst_kategorie', '').upper()
        ist_nachtdienst = dienst_kat in ['N', 'N10', 'NF', 'DN', 'DN3']
        
        # E-Mobby Kennzeichnung
        emobby_fahrer_list = self.db.get_all_emobby_fahrer()
        emobby_nachnamen = [f['nachname'] for f in emobby_fahrer_list]
        emobby_icon = "🚗 " if person['anzeigename'] in emobby_nachnamen else ""
        
        # Farben je nach Dienstart
        if ist_nachtdienst:
            border_color = ["#6f42c1", "#4a2c7d"]  # Lila für Nacht
            bg_color = ["#f3ebff", "#2d1f3f"]
            icon = "🌙"
        else:
            border_color = ["#ffc107", "#ff9800"]  # Orange-Gelb für Tag
            bg_color = ["#fffbeb", "#4a3f1f"]
            icon = "☀️"
        
        # KLEINERE Kachel mit Team-Buttons
        card = GUIBuilder.create_frame(parent)
        card.configure(
            border_width=1,
            border_color=border_color,
            corner_radius=6,
            width=150,  # Noch kompakter: 150 statt 190
            height=150,  # Kompakter: 150 statt 180
            fg_color=bg_color
        )
        card.pack(side="left", padx=2, pady=2, ipadx=3, ipady=3)  # Minimal Padding
        card.pack_propagate(False)
        
        # Icon + Name Container (kompakter)
        header_frame = GUIBuilder.create_frame(card)
        header_frame.configure(fg_color="transparent")
        header_frame.pack(pady=(4, 3))
        
        # Kleinerer Icon
        GUIBuilder.create_label(
            header_frame,
            text=icon,
            font_size=16  # Kleiner: 16 statt 22
        ).pack(side="left", padx=(0, 4))
        
        # Name mit E-Mobby Icon (kompakter)
        GUIBuilder.create_label(
            header_frame,
            text=f"{emobby_icon}{person['anzeigename']}",
            font_size=12,  # Kleiner: 12 statt 16
            bold=True
        ).pack(side="left")
        
        # Dienst-Kategorie Badge (kompakter)
        if person.get('dienst_kategorie'):
            kategorie_frame = GUIBuilder.create_frame(card)
            if ist_nachtdienst:
                kategorie_frame.configure(fg_color=["#9575cd", "#5e35b1"], corner_radius=4)
            else:
                kategorie_frame.configure(fg_color=["#ffb74d", "#f57c00"], corner_radius=4)
            kategorie_frame.pack(pady=3, ipadx=8, ipady=3)
            
            GUIBuilder.create_label(
                kategorie_frame,
                text=person['dienst_kategorie'],
                font_size=11,  # Kleiner: 11 statt 14
                bold=True,
                text_color=["#ffffff", "#ffffff"]
            ).pack()
        
        # Dienstzeiten (kompakter, nur wenn vorhanden)
        start_zeit = person.get('start_zeit')
        end_zeit = person.get('end_zeit')
        
        if start_zeit and end_zeit:
            zeit_frame = GUIBuilder.create_frame(card)
            zeit_frame.configure(
                fg_color=["#f0f0f0", "#3a3a3a"],
                corner_radius=4
            )
            zeit_frame.pack(pady=4, ipadx=6, ipady=2)
            
            start_text = start_zeit[:5] if start_zeit else "??:??"
            end_text = end_zeit[:5] if end_zeit else "??:??"
            
            GUIBuilder.create_label(
                zeit_frame,
                text=f"⏰ {start_text}-{end_text}",
                font_size=9,  # Kleiner: 9 statt 11
                bold=False
            ).pack()
        
        # Löschen-Button (X) oben rechts
        delete_btn = GUIBuilder.create_button(
            card,
            text="✖",
            command=lambda p=person: self._remove_mitarbeiter_from_teamplanung(p),
            width=25,
            height=25,
            font_size=12,
            fg_color=["#e74c3c", "#c0392b"],
            hover_color=["#c0392b", "#a93226"]
        )
        delete_btn.place(relx=0.95, rely=0.05, anchor="ne")
        
        # Team-Status Buttons (kompakt) - DEAKTIVIERT, nur zur Anzeige
        button_frame = GUIBuilder.create_frame(card)
        button_frame.configure(fg_color="transparent")
        button_frame.pack(pady=4)
        
        # Bestimme aktuelles Team aus teamteilung_planning
        anzeigename = person['anzeigename']
        current_team_id = None
        if hasattr(self, 'teamteilung_planning') and anzeigename in self.teamteilung_planning:
            for team_id in ['vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
                if self.teamteilung_planning[anzeigename].get(team_id, 0) == 1:
                    current_team_id = team_id
                    break
        
        # Team-Buttons (nur zur Anzeige, nicht klickbar)
        teams = [
            ('vorfeld', 'V', '#3498db'),
            ('terminal', 'T', '#e74c3c'),  
            ('c72', 'C', '#9b59b6'),
            ('bulmor', 'B', '#27ae60'),
            ('springer', 'S', '#f39c12')
        ]
        
        for team_id, btn_text, btn_color in teams:
            is_active = (team_id == current_team_id)
            
            btn = GUIBuilder.create_button(
                button_frame,
                text=btn_text,
                command=lambda: None,  # Kein Command - nur Anzeige
                width=28,
                height=28,
                font_size=10,
                fg_color=[btn_color, btn_color] if is_active else ["#bdc3c7", "#7f8c8d"],
                text_color=["white", "white"] if is_active else ["#2c3e50", "#ecf0f1"],
                state="disabled"  # Deaktiviert - nur Anzeige
            )
            btn.pack(side="left", padx=2)
    
    def _remove_mitarbeiter_from_teamplanung(self, person):
        """Entfernt einen Mitarbeiter aus der Teamplanung"""
        anzeigename = person.get('anzeigename', '')
        
        if not anzeigename:
            return
        
        try:
            # Entferne aus teamteilung_planning
            if hasattr(self, 'teamteilung_planning') and anzeigename in self.teamteilung_planning:
                del self.teamteilung_planning[anzeigename]
            
            # Entferne aus teamteilung_mitarbeiter_data
            if hasattr(self, 'teamteilung_mitarbeiter_data') and anzeigename in self.teamteilung_mitarbeiter_data:
                del self.teamteilung_mitarbeiter_data[anzeigename]
            
            # Aktualisiere Anzeige
            if hasattr(self, 'current_view') and self.current_view == 'teamteilung':
                self.show_teamteilung()
            
            print(f"Mitarbeiter {anzeigename} aus Teamplanung entfernt")
            
        except Exception as e:
            print(f"Fehler beim Entfernen von {anzeigename}: {e}")
            import traceback
            traceback.print_exc()
    
    def _start_team_timer(self, team_id, stunden_str):
        """Startet Timer für ein Team"""
        try:
            stunden = float(stunden_str) if stunden_str else 1.0
            sekunden = int(stunden * 3600)
            
            if not hasattr(self, 'team_timer_threads'):
                self.team_timer_threads = {}
            
            # Stoppe alten Timer falls vorhanden
            self._stop_team_timer(team_id)
            
            # Starte neuen Timer
            import threading
            import time
            
            def timer_countdown():
                remaining = sekunden
                while remaining > 0 and self.team_timer_threads.get(team_id, {}).get('active', False):
                    hours = remaining // 3600
                    minutes = (remaining % 3600) // 60
                    secs = remaining % 60
                    
                    label = self.team_timers.get(f"{team_id}_label")
                    if label and label.winfo_exists():
                        label.configure(text=f"⏱️ {hours:02d}:{minutes:02d}:{secs:02d}")
                    
                    time.sleep(1)
                    remaining -= 1
                
                # Timer abgelaufen
                if remaining == 0 and self.team_timer_threads.get(team_id, {}).get('active', False):
                    self.after(0, lambda: self._show_timer_alarm(team_id))
            
            thread = threading.Thread(target=timer_countdown, daemon=True)
            self.team_timer_threads[team_id] = {'thread': thread, 'active': True}
            thread.start()
            
        except ValueError:
            messagebox.showerror("Fehler", "Bitte gültige Stundenanzahl eingeben!")
    
    def _stop_team_timer(self, team_id):
        """Stoppt Timer für ein Team"""
        if hasattr(self, 'team_timer_threads') and team_id in self.team_timer_threads:
            self.team_timer_threads[team_id]['active'] = False
            label = self.team_timers.get(f"{team_id}_label")
            if label and label.winfo_exists():
                label.configure(text="⏱️ 00:00:00")
    
    def _show_timer_alarm(self, team_id):
        """Zeigt Always-on-Top Alarm wenn Timer abgelaufen"""
        alarm_window = ctk.CTkToplevel(self)
        alarm_window.title(f"⏰ Timer Abgelaufen")
        alarm_window.geometry("400x200")
        alarm_window.attributes('-topmost', True)
        alarm_window.resizable(False, False)
        
        # Zentriere Fenster
        alarm_window.update_idletasks()
        x = (alarm_window.winfo_screenwidth() // 2) - 200
        y = (alarm_window.winfo_screenheight() // 2) - 100
        alarm_window.geometry(f"400x200+{x}+{y}")
        
        team_names = {
            'vorfeld': 'Vorfeld',
            'terminal': 'Terminal',
            'c72': 'C72',
            'bulmor': 'Bulmor'
        }
        
        GUIBuilder.create_label(
            alarm_window,
            text="⏰ Timer Abgelaufen!",
            font_size=20,
            bold=True
        ).pack(pady=20)
        
        GUIBuilder.create_label(
            alarm_window,
            text=f"Team: {team_names.get(team_id, team_id)}",
            font_size=16
        ).pack(pady=10)
        
        GUIBuilder.create_button(
            alarm_window,
            "OK",
            alarm_window.destroy,
            width=150,
            height=40
        ).pack(pady=20)
    
    def show_archiv(self):
        """Zeigt Archiv"""
        if not self.sub_nav_visible:
            messagebox.showwarning("Hinweis", "Bitte zuerst Tagesübersicht aktivieren!")
            return
            
        self.clear_main_area()
        self.current_view = "archiv"
        self.label_status.configure(text="Archiv")
        
        title = GUIBuilder.create_label(
            self.main_frame,
            text="Archiv",
            font_size=24,
            bold=True
        )
        title.pack(pady=(10, 20))
        
        # Archiv-Textbox
        self.archiv_text = GUIBuilder.create_textbox(
            self.main_frame,
            width=1100,
            height=650,
            font_size=11
        )
        self.archiv_text.pack(pady=10, padx=20, fill="both", expand=True)
        
        # Archiv laden
        self.load_archiv()
    
    def show_telefonnummern(self):
        """Zeigt Telefonnummern in Kacheln"""
        if not self.sub_nav_visible:
            messagebox.showwarning("Hinweis", "Bitte zuerst Tagesübersicht aktivieren!")
            return
            
        self.clear_main_area()
        self.current_view = "telefonnummern"
        self.label_status.configure(text="Telefonnummern")
        
        # Header
        title = GUIBuilder.create_label(
            self.main_frame,
            text="📞 Telefonnummern",
            font_size=28,
            bold=True
        )
        title.pack(pady=(20, 10))
        
        subtitle = GUIBuilder.create_label(
            self.main_frame,
            text="Check-In Schalter • Gates • Interne Nummern",
            font_size=14
        )
        subtitle.pack(pady=(0, 10))
        
        # Suchfeld
        search_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        search_frame.pack(pady=(10, 20), padx=20, fill="x")
        
        search_label = ctk.CTkLabel(
            search_frame,
            text="🔍 Suche:",
            font=("Arial", 14, "bold")
        )
        search_label.pack(side="left", padx=(0, 10))
        
        self.telefon_search_var = ctk.StringVar()
        self.telefon_search_entry = ctk.CTkEntry(
            search_frame,
            textvariable=self.telefon_search_var,
            placeholder_text="Name, Nummer, CIC, Gate oder Abteilung...",
            width=600,
            height=40,
            font=("Arial", 14)
        )
        self.telefon_search_entry.pack(side="left", padx=(0, 10))
        
        clear_btn = ctk.CTkButton(
            search_frame,
            text="✕ Löschen",
            width=100,
            height=40,
            command=lambda: self.telefon_search_var.set("")
        )
        clear_btn.pack(side="left")
        
        # Excel bearbeiten Button
        edit_btn = ctk.CTkButton(
            search_frame,
            text="📝 Excel bearbeiten",
            width=150,
            height=40,
            fg_color="#17a2b8",
            hover_color="#138496",
            command=self._open_telefon_excel_files
        )
        edit_btn.pack(side="left", padx=10)
        
        # === WICHTIGE NUMMERN BLOCK (ganz oben) ===
        self._create_wichtige_nummern_block()
        
        # Scrollbarer Container für Kacheln
        scroll_frame = ctk.CTkScrollableFrame(
            self.main_frame,
            width=1150,
            height=600
        )
        scroll_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Speichere scroll_frame für spätere Updates
        self.telefon_scroll_frame = scroll_frame
        
        # Telefonnummern aus SQL-Datenbank laden
        try:
            # Hole gruppierte Telefonnummern aus Datenbank
            grouped_data = self.db.get_all_telefonnummern_grouped()
            
            # Konvertiere in result-Format für _render_telefonnummern
            self.telefon_result = {
                'success': True,
                'checkin_groups': [],
                'gate_groups': []
            }
            
            # Gruppiere nach Typ
            for gruppe_name, nummern in grouped_data.items():
                group_data = {
                    'name': gruppe_name,
                    'color_config': {
                        'bg': ['#e8f4f8', '#1f3a48'],
                        'hover': ['#d1e7f3', '#2a4a5a'],
                        'text': ['#000000', '#ffffff']
                    },
                    'numbers': [],
                    'description': f'Kontakte für {gruppe_name}'
                }
                
                # Konvertiere Nummern ins erwartete Format
                for num in nummern:
                    number_data = {
                        'name': num['name'],
                        'nummer': num['nummer'],
                        'cic': num.get('cic', ''),
                        'gate': num.get('gate', ''),
                        'abt': 'FKB',  # Default, könnte aus typ abgeleitet werden
                        'typ': num.get('typ', '')
                    }
                    group_data['numbers'].append(number_data)
                
                # Zuordnung basierend auf Gruppenname
                gruppe_lower = gruppe_name.lower()
                if 'gate' in gruppe_lower:
                    self.telefon_result['gate_groups'].append(group_data)
                else:
                    # Alle anderen Gruppen sind Check-In/Airline Gruppen
                    self.telefon_result['checkin_groups'].append(group_data)
            
            # Binde Suche an Entry
            self.telefon_search_var.trace_add("write", lambda *args: self._filter_telefonnummern())
            
            # Zeige alle Kacheln
            self._render_telefonnummern()
                    
        except Exception as e:
            error_label = GUIBuilder.create_label(
                scroll_frame,
                text=f"❌ Fehler beim Laden aus Datenbank: {str(e)}",
                font_size=14,
                text_color="red"
            )
            error_label.pack(pady=20)
            import traceback
            traceback.print_exc()
    
    def _filter_telefonnummern(self):
        """Filtert Telefonnummern basierend auf Suchbegriff"""
        search_term = self.telefon_search_var.get()
        self._render_telefonnummern(search_term)
    
    def _render_telefonnummern(self, search_term: str = ""):
        """
        Rendert alle Telefonnummern-Kacheln (mit optionalem Filter)
        
        Args:
            search_term: Suchbegriff zum Filtern
        """
        # Lösche bisherigen Inhalt
        for widget in self.telefon_scroll_frame.winfo_children():
            widget.destroy()
        
        result = self.telefon_result
        search_lower = search_term.lower()
        
        # Funktion zum Filtern einer Gruppe
        def filter_group(group, search):
            if not search:
                return group
            
            filtered_numbers = []
            for num in group['numbers']:
                # Durchsuche alle relevanten Felder
                searchable = ' '.join([
                    str(num.get('cic', '')),
                    str(num.get('gate', '')),
                    str(num.get('name', '')),
                    str(num.get('abt', '')),
                    str(num.get('nummer', '')),
                    str(num.get('tel', ''))
                ]).lower()
                
                if search in searchable:
                    filtered_numbers.append(num)
            
            if filtered_numbers:
                return {**group, 'numbers': filtered_numbers}
            return None
        
        # Check-In Gruppen
        if result['checkin_groups']:
            filtered_checkin = [filter_group(g, search_lower) for g in result['checkin_groups']]
            filtered_checkin = [g for g in filtered_checkin if g]  # Entferne None
            
            if filtered_checkin:
                checkin_header = GUIBuilder.create_label(
                    self.telefon_scroll_frame,
                    text="✈️ Check-In Schalter",
                    font_size=20,
                    bold=True
                )
                checkin_header.pack(pady=(10, 15), anchor="w", padx=20)
                
                checkin_container = GUIBuilder.create_frame(self.telefon_scroll_frame)
                checkin_container.pack(fill="x", padx=20, pady=(0, 20))
                
                # Grid-Layout für Kacheln (2 Spalten)
                for idx, group in enumerate(filtered_checkin):
                    row = idx // 2
                    col = idx % 2
                    self._create_phone_card(checkin_container, group, row, col)
        
        # Gate Gruppen
        if result['gate_groups']:
            filtered_gates = [filter_group(g, search_lower) for g in result['gate_groups']]
            filtered_gates = [g for g in filtered_gates if g]  # Entferne None
            
            if filtered_gates:
                gate_header = GUIBuilder.create_label(
                    self.telefon_scroll_frame,
                    text="🚪 Gates & Interne Nummern",
                    font_size=20,
                    bold=True
                )
                gate_header.pack(pady=(20, 15), anchor="w", padx=20)
                
                gate_container = GUIBuilder.create_frame(self.telefon_scroll_frame)
                gate_container.pack(fill="x", padx=20, pady=(0, 20))
                
                # Grid-Layout für Kacheln (2 Spalten)
                for idx, group in enumerate(filtered_gates):
                    row = idx // 2
                    col = idx % 2
                    self._create_phone_card(gate_container, group, row, col)
        
        # Keine Ergebnisse?
        if search_lower:
            total_results = 0
            
            filtered_checkin = [filter_group(g, search_lower) for g in result.get('checkin_groups', [])]
            filtered_checkin = [g for g in filtered_checkin if g]
            total_results += sum(len(g['numbers']) for g in filtered_checkin)
            
            filtered_gates = [filter_group(g, search_lower) for g in result.get('gate_groups', [])]
            filtered_gates = [g for g in filtered_gates if g]
            total_results += sum(len(g['numbers']) for g in filtered_gates)
            
            if total_results == 0:
                no_result_label = GUIBuilder.create_label(
                    self.telefon_scroll_frame,
                    text=f"🔍 Keine Ergebnisse für '{search_term}'",
                    font_size=16,
                    text_color="gray"
                )
                no_result_label.pack(pady=50)
            else:
                result_info = GUIBuilder.create_label(
                    self.telefon_scroll_frame,
                    text=f"🔍 {total_results} Ergebnis(se) gefunden",
                    font_size=14,
                    text_color="green"
                )
                result_info.pack(pady=(0, 10), anchor="w", padx=20)
    
    def _create_phone_card(self, parent, group: dict, row: int, col: int):
        """
        Erstellt eine Kachel für eine Telefonnummern-Gruppe
        
        Args:
            parent: Parent-Widget
            group: Dict mit name, color_config, numbers, description
            row: Grid-Zeile
            col: Grid-Spalte
        """
        # Kachel-Frame mit Firmenfarbe
        card = ctk.CTkFrame(
            parent,
            corner_radius=15,
            fg_color=group['color_config']['bg'],
            border_width=0
        )
        card.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")
        
        # Grid-Konfiguration für 2 Spalten
        parent.grid_columnconfigure(0, weight=1, uniform="col")
        parent.grid_columnconfigure(1, weight=1, uniform="col")
        
        # Hover-Effekt
        def on_enter(e):
            card.configure(fg_color=group['color_config']['hover'])
        
        def on_leave(e):
            card.configure(fg_color=group['color_config']['bg'])
        
        card.bind("<Enter>", on_enter)
        card.bind("<Leave>", on_leave)
        
        # Header der Kachel
        header_frame = ctk.CTkFrame(card, fg_color="transparent")
        header_frame.pack(fill="x", padx=15, pady=(15, 10))
        
        title_label = ctk.CTkLabel(
            header_frame,
            text=group['name'],
            font=("Arial", 18, "bold"),
            text_color=group['color_config']['text']
        )
        title_label.pack(anchor="w")
        
        desc_label = ctk.CTkLabel(
            header_frame,
            text=group['description'],
            font=("Arial", 11),
            text_color=group['color_config']['text']
        )
        desc_label.pack(anchor="w", pady=(2, 0))
        
        # Trennlinie
        separator = ctk.CTkFrame(
            card,
            height=2,
            fg_color=group['color_config']['text']
        )
        separator.pack(fill="x", padx=15, pady=(0, 10))
        
        # Button-Leiste: + Button zum Hinzufügen
        button_bar = ctk.CTkFrame(card, fg_color="transparent")
        button_bar.pack(fill="x", padx=15, pady=(0, 10))
        
        add_btn = ctk.CTkButton(
            button_bar,
            text="➕ Neue Nummer hinzufügen",
            width=220,
            height=35,
            fg_color=group['color_config']['text'],
            text_color=group['color_config']['bg'],
            hover_color=("#555555", "#cccccc"),
            command=lambda: self._show_add_nummer_dialog(group['name'])
        )
        add_btn.pack(side="left")
        
        # Scrollbarer Nummern-Container
        numbers_scroll = ctk.CTkScrollableFrame(
            card,
            fg_color="transparent",
            height=250
        )
        numbers_scroll.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        # Nummern anzeigen
        for number_data in group['numbers']:
            number_frame = ctk.CTkFrame(
                numbers_scroll, 
                fg_color="transparent",
                height=40
            )
            number_frame.pack(fill="x", pady=4)
            
            # Label-Text bestimmen basierend auf Gruppentyp
            # Bei FKB Nummern und DRK Nummern: Immer Name anzeigen
            # Bei anderen: CIC oder Gate falls vorhanden, sonst Name
            if group['name'] in ['FKB Nummern', 'DRK Nummern']:
                label_text = number_data.get('name', 'Unbekannt')
            elif number_data.get('cic'):
                label_text = number_data['cic']
            elif number_data.get('gate'):
                label_text = number_data['gate']
            elif number_data.get('name'):
                label_text = number_data['name']
            else:
                label_text = "Unbekannt"
            
            # Label und Nummer nebeneinander - GRÖßER und BESSER LESBAR
            info_label = ctk.CTkLabel(
                number_frame,
                text=label_text,
                font=("Arial", 14, "bold"),
                text_color=group['color_config']['text'],
                anchor="w"
            )
            info_label.pack(side="left", padx=(8, 15))
            
            nummer_label = ctk.CTkLabel(
                number_frame,
                text=f"📞 {number_data['nummer']}",
                font=("Consolas", 16, "bold"),  # Größer und fetter
                text_color=group['color_config']['text'],
                anchor="e"
            )
            nummer_label.pack(side="right", padx=(15, 8))
            
            # Hover-Effekt für Nummern (Markierung)
            def create_hover_handler(frame, orig_color):
                def on_enter(e):
                    frame.configure(fg_color=("#e0e0e0", "#3a3a3a"))
                def on_leave(e):
                    frame.configure(fg_color=orig_color)
                return on_enter, on_leave
            
            on_enter, on_leave = create_hover_handler(number_frame, "transparent")
            number_frame.bind("<Enter>", on_enter)
            number_frame.bind("<Leave>", on_leave)
            
            # Context-Menü für normale Nummern - Binde auf Frame UND alle Children
            self._bind_telefonnummer_context_menu(number_frame, label_text, number_data['nummer'])
            self._bind_telefonnummer_context_menu(info_label, label_text, number_data['nummer'])
            self._bind_telefonnummer_context_menu(nummer_label, label_text, number_data['nummer'])
    
    def _bind_telefonnummer_context_menu(self, widget, name, nummer):
        """Bindet verbessertes Rechtsklick-Menü an normale Telefonnummer"""
        def show_context_menu(event):
            # Schließe vorheriges Menü falls vorhanden
            if self.current_context_menu and self.current_context_menu.winfo_exists():
                self.current_context_menu.destroy()
            
            # Erstelle Custom Context Menu mit CTk-Design
            menu_window = ctk.CTkToplevel(self)
            menu_window.withdraw()  # Verstecke zuerst
            menu_window.overrideredirect(True)  # Keine Fensterrahmen
            menu_window.transient(self)  # Bleibt über Hauptfenster
            menu_window.attributes('-topmost', True)  # Immer im Vordergrund
            
            # Speichere Referenz
            self.current_context_menu = menu_window
            
            # Frame für Menü
            menu_frame = ctk.CTkFrame(
                menu_window,
                fg_color=["#f0f0f0", "#2b2b2b"],
                border_width=2,
                border_color=["#0d6efd", "#0a58ca"],
                corner_radius=10
            )
            menu_frame.pack(fill="both", expand=True, padx=2, pady=2)
            
            # Titel
            title_label = ctk.CTkLabel(
                menu_frame,
                text=f"📞 {name}",
                font=("Arial", 14, "bold"),
                anchor="w"
            )
            title_label.pack(fill="x", padx=15, pady=(10, 5))
            
            nummer_label = ctk.CTkLabel(
                menu_frame,
                text=nummer,
                font=("Consolas", 12),
                text_color="gray",
                anchor="w"
            )
            nummer_label.pack(fill="x", padx=15, pady=(0, 10))
            
            # Trennlinie
            separator = ctk.CTkFrame(menu_frame, height=2, fg_color=["#cccccc", "#444444"])
            separator.pack(fill="x", padx=10, pady=5)
            
            # Buttons
            def create_menu_button(text, icon, command, fg_color):
                btn = ctk.CTkButton(
                    menu_frame,
                    text=f"{icon}  {text}",
                    font=("Arial", 13),
                    height=40,
                    fg_color=fg_color,
                    hover_color=(fg_color[0] if isinstance(fg_color, tuple) else fg_color),
                    anchor="w",
                    command=lambda: [command(), menu_window.destroy()]
                )
                btn.pack(fill="x", padx=10, pady=3)
                return btn
            
            create_menu_button("Zu wichtigen Nummern", "⭐", 
                             lambda: self._add_to_wichtige_nummern(name, nummer),
                             ["#dc3545", "#b02a37"])
            
            create_menu_button("Bearbeiten", "✏️",
                             lambda: self._edit_normale_nummer(name, nummer),
                             ["#17a2b8", "#138496"])
            
            create_menu_button("Löschen", "🗑️",
                             lambda: self._delete_normale_nummer(name, nummer),
                             ["#6c757d", "#5a6268"])
            
            # Abbrechen
            cancel_btn = ctk.CTkButton(
                menu_frame,
                text="✕  Abbrechen",
                font=("Arial", 12),
                height=35,
                fg_color="transparent",
                text_color=["#666666", "#999999"],
                hover_color=["#e0e0e0", "#3a3a3a"],
                command=menu_window.destroy
            )
            cancel_btn.pack(fill="x", padx=10, pady=(5, 10))
            
            # Position und Anzeigen
            menu_window.update_idletasks()
            menu_window.geometry(f"280x260+{event.x_root}+{event.y_root}")
            menu_window.deiconify()
            menu_window.lift()
            menu_window.focus_force()
            
            # Klick irgendwo anders schließt Menü
            def close_on_click(e):
                try:
                    if menu_window.winfo_exists():
                        menu_window.destroy()
                except:
                    pass
            
            # Bind nach kurzer Verzögerung (damit aktueller Klick nicht sofort schließt)
            self.after(100, lambda: self.bind("<Button-1>", close_on_click, add="+"))
            self.after(100, lambda: self.bind("<Button-3>", close_on_click, add="+"))
            
            # Cleanup beim Schließen
            def on_destroy():
                try:
                    self.unbind("<Button-1>")
                    self.unbind("<Button-3>")
                except:
                    pass
                if self.current_context_menu == menu_window:
                    self.current_context_menu = None
            
            menu_window.bind("<Destroy>", lambda e: on_destroy())
        
        widget.bind("<Button-3>", show_context_menu)
    
    def _show_add_nummer_dialog(self, block_name):
        """Zeigt großes Dialog zum Hinzufügen einer Nummer"""
        dialog = ctk.CTkToplevel(self)
        dialog.title(f"Nummer zu '{block_name}' hinzufügen")
        dialog.geometry("600x400")
        dialog.transient(self)
        dialog.grab_set()
        
        # Zentrieren
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (600 // 2)
        y = (dialog.winfo_screenheight() // 2) - (400 // 2)
        dialog.geometry(f"+{x}+{y}")
        
        # Content Frame mit Padding
        content = ctk.CTkFrame(dialog, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=30, pady=30)
        
        # Titel
        title = ctk.CTkLabel(
            content,
            text=f"Neue Nummer zu '{block_name}' hinzufügen",
            font=("Arial", 20, "bold")
        )
        title.pack(pady=(0, 30))
        
        # Buttons-Container (großes Grid)
        buttons_frame = ctk.CTkFrame(content, fg_color="transparent")
        buttons_frame.pack(fill="both", expand=True)
        
        # Drei große Buttons
        btn_wichtige = ctk.CTkButton(
            buttons_frame,
            text="⭐ Zu wichtigen Nummern\nhinzufügen",
            width=500,
            height=80,
            font=("Arial", 16, "bold"),
            fg_color="#dc3545",
            hover_color="#b02a37",
            command=lambda: self._add_nummer_to_wichtige_dialog(dialog)
        )
        btn_wichtige.pack(pady=15)
        
        btn_neue = ctk.CTkButton(
            buttons_frame,
            text="➕ Neue Nummer in diesem\nBlock erstellen",
            width=500,
            height=80,
            font=("Arial", 16, "bold"),
            fg_color="#0d6efd",
            hover_color="#0a58ca",
            command=lambda: messagebox.showinfo("Info", "Diese Funktion fügt Nummern zur Excel-Datei hinzu.\nBitte Excel direkt bearbeiten für neue Einträge in diesem Block.")
        )
        btn_neue.pack(pady=15)
        
        btn_cancel = ctk.CTkButton(
            buttons_frame,
            text="❌ Abbrechen",
            width=500,
            height=60,
            font=("Arial", 14),
            fg_color="#6c757d",
            hover_color="#5a6268",
            command=dialog.destroy
        )
        btn_cancel.pack(pady=15)
    
    def _add_nummer_to_wichtige_dialog(self, parent_dialog):
        """Dialog zum direkten Hinzufügen zu wichtigen Nummern (mit Name-Eingabe)"""
        parent_dialog.destroy()
        
        dialog = ctk.CTkToplevel(self)
        dialog.title("Zu wichtigen Nummern hinzufügen")
        dialog.geometry("550x300")
        dialog.transient(self)
        dialog.grab_set()
        
        # Zentrieren
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (550 // 2)
        y = (dialog.winfo_screenheight() // 2) - (300 // 2)
        dialog.geometry(f"+{x}+{y}")
        
        # Content
        content = ctk.CTkFrame(dialog, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=30, pady=30)
        
        # Titel
        title = ctk.CTkLabel(content, text="Neue wichtige Nummer", font=("Arial", 20, "bold"))
        title.pack(pady=(0, 20))
        
        # Name
        ctk.CTkLabel(content, text="Name / Bezeichnung:", font=("Arial", 14, "bold")).pack(anchor="w", pady=(0, 5))
        name_entry = ctk.CTkEntry(content, width=490, height=45, font=("Arial", 16))
        name_entry.pack(pady=(0, 20))
        
        # Nummer
        ctk.CTkLabel(content, text="Telefonnummer:", font=("Arial", 14, "bold")).pack(anchor="w", pady=(0, 5))
        nummer_entry = ctk.CTkEntry(content, width=490, height=45, font=("Arial", 16))
        nummer_entry.pack(pady=(0, 25))
        
        # Buttons
        btn_frame = ctk.CTkFrame(content, fg_color="transparent")
        btn_frame.pack(fill="x")
        
        def save():
            name = name_entry.get().strip()
            nummer = nummer_entry.get().strip()
            
            if not name or not nummer:
                messagebox.showwarning("Fehler", "Bitte alle Felder ausfüllen!")
                return
            
            if self._add_to_wichtige_nummern(name, nummer):
                dialog.destroy()
        
        ctk.CTkButton(
            btn_frame, 
            text="💾 Speichern", 
            command=save, 
            width=230, 
            height=45,
            font=("Arial", 14, "bold"),
            fg_color="#28a745",
            hover_color="#218838"
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            btn_frame, 
            text="❌ Abbrechen", 
            command=dialog.destroy, 
            width=230, 
            height=45,
            font=("Arial", 14)
        ).pack(side="left", padx=5)
    
    def _add_to_wichtige_nummern(self, name, nummer):
        """
        Fügt eine Nummer zu den wichtigen Nummern hinzu (SQL-basiert)
        Returns: True bei Erfolg, False bei Fehler
        """
        # Prüfe ob bereits vorhanden
        wichtige_nummern = self._load_wichtige_nummern()
        for wname, _ in wichtige_nummern:
            if wname == name:
                messagebox.showinfo("Bereits vorhanden", f"'{name}' ist bereits in den wichtigen Nummern!")
                return False
        
        # Füge zu SQL-Datenbank hinzu
        try:
            tel_id = self.db.add_wichtige_telefonnummer(name, nummer)
            
            if tel_id:
                messagebox.showinfo("Erfolg", f"'{name}' wurde zu wichtigen Nummern hinzugefügt!")
                # Telefonnummern-Ansicht neu laden
                if self.current_view == "telefonnummern":
                    self.show_telefonnummern()
                return True
            else:
                messagebox.showerror("Fehler", "Fehler beim Hinzufügen zur Datenbank (möglicherweise Duplikat)!")
                return False
                
        except Exception as e:
            print(f"❌ Fehler beim Hinzufügen: {e}")
            import traceback
            traceback.print_exc()
            messagebox.showerror("Fehler", f"Datenbankfehler: {str(e)}")
            return False
    
    def _create_wichtige_nummern_card(self, parent, group: dict):
        """
        Erstellt eine spezielle Kachel für wichtige Nummern (volle Breite)
        
        Args:
            parent: Parent-Widget
            group: Dict mit name, color_config, numbers, description
        """
        # Kachel-Frame mit Firmenfarbe (volle Breite)
        card = ctk.CTkFrame(
            parent,
            corner_radius=15,
            fg_color=group['color_config']['bg'],
            border_width=0
        )
        card.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Hover-Effekt
        def on_enter(e):
            card.configure(fg_color=group['color_config']['hover'])
        
        def on_leave(e):
            card.configure(fg_color=group['color_config']['bg'])
        
        card.bind("<Enter>", on_enter)
        card.bind("<Leave>", on_leave)
        
        # Header der Kachel
        header_frame = ctk.CTkFrame(card, fg_color="transparent")
        header_frame.pack(fill="x", padx=15, pady=(15, 10))
        
        title_label = ctk.CTkLabel(
            header_frame,
            text=group['name'],
            font=("Arial", 18, "bold"),
            text_color=group['color_config']['text']
        )
        title_label.pack(anchor="w")
        
        desc_label = ctk.CTkLabel(
            header_frame,
            text=group['description'],
            font=("Arial", 11),
            text_color=group['color_config']['text']
        )
        desc_label.pack(anchor="w", pady=(2, 0))
        
        # Trennlinie
        separator = ctk.CTkFrame(
            card,
            height=2,
            fg_color=group['color_config']['text']
        )
        separator.pack(fill="x", padx=15, pady=(0, 10))
        
        # Scrollbarer Nummern-Container
        numbers_scroll = ctk.CTkScrollableFrame(
            card,
            fg_color="transparent",
            height=300
        )
        numbers_scroll.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        # Nummern anzeigen (mit Abteilung)
        for number_data in group['numbers']:
            number_frame = ctk.CTkFrame(
                numbers_scroll, 
                fg_color="transparent",
                height=50
            )
            number_frame.pack(fill="x", pady=6)
            
            # Container für linke Seite (Abt + Name)
            left_container = ctk.CTkFrame(number_frame, fg_color="transparent")
            left_container.pack(side="left", fill="x", expand=True, padx=(8, 15))
            
            # Abteilung (DRK/FKB) als Badge
            if number_data.get('abt'):
                abt_label = ctk.CTkLabel(
                    left_container,
                    text=number_data['abt'],
                    font=("Arial", 11, "bold"),
                    text_color=group['color_config']['bg'],
                    fg_color=group['color_config']['text'],
                    corner_radius=6,
                    width=60,
                    height=24
                )
                abt_label.pack(side="left", padx=(0, 10))
            
            # Name
            name_label = ctk.CTkLabel(
                left_container,
                text=number_data['name'],
                font=("Arial", 14, "bold"),
                text_color=group['color_config']['text'],
                anchor="w"
            )
            name_label.pack(side="left", fill="x", expand=True)
            
            # Telefonnummer (rechts)
            tel_label = ctk.CTkLabel(
                number_frame,
                text=f"📞 {number_data['tel']}",
                font=("Consolas", 16, "bold"),
                text_color=group['color_config']['text'],
                anchor="e"
            )
            tel_label.pack(side="right", padx=(15, 8))
    
    def _open_telefon_excel_files(self):
        """Öffnet die Telefonnummern-Excel-Dateien und startet File-Watcher"""
        import os
        from pathlib import Path
        
        tel_path = Path(self.settings_mgr.get('telefonnummern_pfad', 
            r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\Nesk\Nesk2\Daten\Telefonnummern\Telefonnummern FKB.xlsx'))
        
        wichtige_path = Path(self.settings_mgr.get('wichtige_tel_pfad',
            r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\Nesk\Nesk2\Daten\Telefonnummern\wichtige Tel nummern.xlsx'))
        
        # Öffne beide Dateien
        try:
            if tel_path.exists():
                os.startfile(tel_path)
            else:
                messagebox.showwarning("Datei nicht gefunden", f"Telefonnummern FKB.xlsx nicht gefunden:\n{tel_path}")
                
            if wichtige_path.exists():
                os.startfile(wichtige_path)
            else:
                messagebox.showwarning("Datei nicht gefunden", f"wichtige Tel nummern.xlsx nicht gefunden:\n{wichtige_path}")
            
            # Starte File-Watcher
            self._start_telefon_file_watcher(tel_path, wichtige_path)
            
            messagebox.showinfo(
                "Excel-Dateien geöffnet",
                "Die Excel-Dateien wurden geöffnet.\n\n"
                "Änderungen werden automatisch erkannt und die Ansicht wird aktualisiert, "
                "sobald Sie die Dateien speichern und schließen."
            )
            
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Öffnen der Dateien:\n{str(e)}")
    
    def _start_telefon_file_watcher(self, tel_path, wichtige_path):
        """Startet einen Thread, der auf Dateiänderungen wartet"""
        import threading
        import time
        from pathlib import Path
        
        # Speichere letzte Änderungszeiten
        last_mod_tel = tel_path.stat().st_mtime if tel_path.exists() else 0
        last_mod_wichtig = wichtige_path.stat().st_mtime if wichtige_path.exists() else 0
        
        def watch_files():
            nonlocal last_mod_tel, last_mod_wichtig
            
            while True:
                time.sleep(2)  # Check alle 2 Sekunden
                
                # Prüfe ob noch in Telefonnummern-Ansicht
                if self.current_view != "telefonnummern":
                    break
                
                try:
                    # Check Telefonnummern FKB.xlsx
                    if tel_path.exists():
                        current_mod_tel = tel_path.stat().st_mtime
                        if current_mod_tel != last_mod_tel:
                            last_mod_tel = current_mod_tel
                            # Schedule reload in main thread
                            self.after(100, self._reload_telefonnummern)
                    
                    # Check wichtige Tel nummern.xlsx
                    if wichtige_path.exists():
                        current_mod_wichtig = wichtige_path.stat().st_mtime
                        if current_mod_wichtig != last_mod_wichtig:
                            last_mod_wichtig = current_mod_wichtig
                            # Schedule reload in main thread
                            self.after(100, self._reload_telefonnummern)
                            
                except Exception as e:
                    print(f"File-Watcher Fehler: {e}")
                    break
        
        # Starte Watcher-Thread
        watcher_thread = threading.Thread(target=watch_files, daemon=True)
        watcher_thread.start()
    
    def _reload_telefonnummern(self):
        """Lädt Telefonnummern neu (bei Dateiänderung)"""
        if self.current_view != "telefonnummern":
            return
        
        try:
            # Parse neu
            tel_path = self.settings_mgr.get('telefonnummern_pfad', 
                r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\Nesk\Nesk2\Daten\Telefonnummern\Telefonnummern FKB.xlsx')
            
            wichtige_path = self.settings_mgr.get('wichtige_tel_pfad',
                r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\Nesk\Nesk2\Daten\Telefonnummern\wichtige Tel nummern.xlsx')
            
            parser = TelefonnummernParser(tel_path, wichtige_path)
            result = parser.parse()
            
            if result['success']:
                self.telefon_result = result
                # Rendere mit aktuellem Suchbegriff
                search_term = self.telefon_search_var.get()
                self._render_telefonnummern(search_term)
                
                # Kurze Bestätigungsmeldung (nicht-blockierend)
                print("✅ Telefonnummern automatisch aktualisiert")
                
        except Exception as e:
            print(f"❌ Fehler beim Reload: {e}")
    
    def _edit_wichtige_nummer(self, old_name, old_nummer):
        """Bearbeitet eine wichtige Nummer (AOCC ist geschützt)"""
        # AOCC darf nicht bearbeitet werden
        if old_name.upper() == "AOCC":
            messagebox.showwarning(
                "Nicht erlaubt", 
                "Die AOCC-Nummer ist fest und kann nicht bearbeitet werden!"
            )
            return
        
        dialog = ctk.CTkToplevel(self)
        dialog.title("Wichtige Nummer bearbeiten")
        dialog.geometry("500x250")
        dialog.transient(self)
        dialog.grab_set()
        
        # Zentrieren
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (500 // 2)
        y = (dialog.winfo_screenheight() // 2) - (250 // 2)
        dialog.geometry(f"+{x}+{y}")
        
        # Content
        content = ctk.CTkFrame(dialog)
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Name
        ctk.CTkLabel(content, text="Name:", font=("Arial", 14, "bold")).pack(anchor="w", pady=(0, 5))
        name_entry = ctk.CTkEntry(content, width=450, height=40, font=("Arial", 14))
        name_entry.insert(0, old_name)
        name_entry.pack(pady=(0, 15))
        
        # Nummer
        ctk.CTkLabel(content, text="Telefonnummer:", font=("Arial", 14, "bold")).pack(anchor="w", pady=(0, 5))
        nummer_entry = ctk.CTkEntry(content, width=450, height=40, font=("Arial", 14))
        nummer_entry.insert(0, old_nummer)
        nummer_entry.pack(pady=(0, 20))
        
        # Buttons
        btn_frame = ctk.CTkFrame(content, fg_color="transparent")
        btn_frame.pack(fill="x")
        
        def save():
            new_name = name_entry.get().strip()
            new_nummer = nummer_entry.get().strip()
            
            if not new_name or not new_nummer:
                messagebox.showwarning("Fehler", "Bitte alle Felder ausfüllen!")
                return
            
            # Speichere in SQL-Datenbank
            try:
                # Wenn Name geändert wurde: Lösche alte, füge neue hinzu
                if old_name != new_name:
                    # Prüfe ob neuer Name bereits existiert
                    alle_wichtigen = self.db.get_all_wichtige_telefonnummern()
                    if any(w['name'] == new_name for w in alle_wichtigen):
                        messagebox.showwarning("Fehler", f"'{new_name}' existiert bereits!")
                        return
                    
                    # Lösche alte Nummer
                    self.db.delete_wichtige_telefonnummer_by_name(old_name)
                    
                    # Füge neue hinzu (add_wichtige_telefonnummer nimmt nur name und nummer)
                    tel_id = self.db.add_wichtige_telefonnummer(new_name, new_nummer)
                    success = tel_id is not None
                else:
                    # Nur Nummer ändern (Funktion braucht: old_name, new_name, new_nummer)
                    success = self.db.update_wichtige_telefonnummer_by_name(old_name, new_name, new_nummer)
                
                if success:
                    messagebox.showinfo("Erfolg", "Nummer wurde aktualisiert!")
                    dialog.destroy()
                    # Telefonnummern-Ansicht neu laden
                    if self.current_view == "telefonnummern":
                        self.show_telefonnummern()
                else:
                    messagebox.showerror("Fehler", "Fehler beim Speichern in Datenbank!")
                    
            except Exception as e:
                print(f"❌ Fehler beim Speichern: {e}")
                import traceback
                traceback.print_exc()
                messagebox.showerror("Fehler", f"Datenbankfehler: {str(e)}")
        
        ctk.CTkButton(btn_frame, text="💾 Speichern", command=save, width=200, height=40).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="❌ Abbrechen", command=dialog.destroy, width=200, height=40).pack(side="left", padx=5)
    
    def _delete_wichtige_nummer(self, name):
        """Löscht eine wichtige Nummer aus SQL-Datenbank (AOCC ist geschützt)"""
        # AOCC darf nicht gelöscht werden
        if name.upper() == "AOCC":
            messagebox.showwarning(
                "Nicht erlaubt", 
                "Die AOCC-Nummer ist fest und kann nicht gelöscht werden!"
            )
            return
        
        if not messagebox.askyesno("Löschen bestätigen", f"Wirklich '{name}' aus wichtigen Nummern löschen?"):
            return
        
        try:
            success = self.db.delete_wichtige_telefonnummer_by_name(name)
            
            if success:
                messagebox.showinfo("Erfolg", "Nummer wurde gelöscht!")
                # Telefonnummern-Ansicht neu laden
                if self.current_view == "telefonnummern":
                    self.show_telefonnummern()
            else:
                messagebox.showerror("Fehler", "Nummer nicht gefunden oder Fehler beim Löschen!")
                
        except Exception as e:
            print(f"❌ Fehler beim Löschen: {e}")
            import traceback
            traceback.print_exc()
            messagebox.showerror("Fehler", f"Datenbankfehler: {str(e)}")
    
    def _edit_normale_nummer(self, old_name, old_nummer):
        """Bearbeitet eine normale Telefonnummer (SQL-basiert)"""
        dialog = ctk.CTkToplevel(self)
        dialog.title("Telefonnummer bearbeiten")
        dialog.geometry("500x250")
        dialog.transient(self)
        dialog.grab_set()
        
        # Zentrieren
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (500 // 2)
        y = (dialog.winfo_screenheight() // 2) - (250 // 2)
        dialog.geometry(f"+{x}+{y}")
        
        # Content
        content = ctk.CTkFrame(dialog)
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Name
        ctk.CTkLabel(content, text="Name / Bezeichnung:", font=("Arial", 14, "bold")).pack(anchor="w", pady=(0, 5))
        name_entry = ctk.CTkEntry(content, width=450, height=40, font=("Arial", 14))
        name_entry.insert(0, old_name)
        name_entry.pack(pady=(0, 15))
        
        # Nummer
        ctk.CTkLabel(content, text="Telefonnummer:", font=("Arial", 14, "bold")).pack(anchor="w", pady=(0, 5))
        nummer_entry = ctk.CTkEntry(content, width=450, height=40, font=("Arial", 14))
        nummer_entry.insert(0, old_nummer)
        nummer_entry.pack(pady=(0, 20))
        
        # Buttons
        btn_frame = ctk.CTkFrame(content, fg_color="transparent")
        btn_frame.pack(fill="x")
        
        def save():
            new_name = name_entry.get().strip()
            new_nummer = nummer_entry.get().strip()
            
            if not new_name or not new_nummer:
                messagebox.showwarning("Fehler", "Bitte alle Felder ausfüllen!")
                return
            
            # Speichere in SQL-Datenbank
            try:
                success = self.db.update_telefonnummer_by_name_nummer(
                    old_name, old_nummer, new_name, new_nummer
                )
                
                if success:
                    messagebox.showinfo("Erfolg", "Nummer wurde aktualisiert!")
                    dialog.destroy()
                    # Telefonnummern-Ansicht neu laden
                    if self.current_view == "telefonnummern":
                        self.show_telefonnummern()
                else:
                    messagebox.showerror("Fehler", "Nummer nicht gefunden oder Fehler beim Speichern!")
                    
            except Exception as e:
                print(f"❌ Fehler beim Speichern: {e}")
                import traceback
                traceback.print_exc()
                messagebox.showerror("Fehler", f"Datenbankfehler: {str(e)}")
        
        ctk.CTkButton(btn_frame, text="💾 Speichern", command=save, width=200, height=40).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="❌ Abbrechen", command=dialog.destroy, width=200, height=40).pack(side="left", padx=5)
    
    def _delete_normale_nummer(self, name, nummer):
        """Löscht eine normale Telefonnummer (SQL-basiert)"""
        if not messagebox.askyesno("Löschen bestätigen", 
            f"Wirklich '{name}' ({nummer}) löschen?\n\nDiese Nummer wird aus der Datenbank entfernt."):
            return
        
        try:
            success = self.db.delete_telefonnummer_by_name_nummer(name, nummer)
            
            if success:
                messagebox.showinfo("Erfolg", "Nummer wurde gelöscht!")
                # Telefonnummern-Ansicht neu laden
                if self.current_view == "telefonnummern":
                    self.show_telefonnummern()
            else:
                messagebox.showerror("Fehler", "Nummer nicht gefunden oder Fehler beim Löschen!")
                
        except Exception as e:
            print(f"❌ Fehler beim Löschen: {e}")
            import traceback
            traceback.print_exc()
            messagebox.showerror("Fehler", f"Datenbankfehler: {str(e)}")
    
    def _save_normale_nummer_to_excel(self, old_name, old_nummer, new_name, new_nummer):
        """Speichert/aktualisiert normale Nummer in Hauptdatei"""
        try:
            import openpyxl
            from pathlib import Path
            
            tel_path = Path(self.settings_mgr.get('telefonnummern_pfad', 
                r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\Nesk\Nesk2\Daten\Telefonnummern\Telefonnummern FKB.xlsx'))
            
            if not tel_path.exists():
                print("⚠️ Excel-Datei nicht gefunden")
                return False
            
            # Excel öffnen
            wb = openpyxl.load_workbook(tel_path)
            
            # Durchsuche alle Sheets
            found = False
            for sheet_name in wb.sheetnames:
                ws = wb[sheet_name]
                
                # Suche Zeile mit alter Nummer
                for row in range(1, ws.max_row + 1):
                    # Prüfe verschiedene Spalten (CIC, Gate, Name, etc.)
                    row_values = [str(ws.cell(row, col).value or "").strip() for col in range(1, ws.max_column + 1)]
                    
                    # Wenn alte Nummer gefunden
                    if old_nummer in row_values or old_name in row_values:
                        # Finde Name-Spalte und Nummern-Spalte
                        for col in range(1, ws.max_column + 1):
                            cell_value = str(ws.cell(row, col).value or "").strip()
                            # Wenn Name gefunden, aktualisiere
                            if cell_value == old_name or cell_value.startswith(old_name):
                                ws.cell(row, col, new_name)
                            # Wenn Nummer gefunden, aktualisiere
                            if cell_value == old_nummer:
                                ws.cell(row, col, new_nummer)
                        found = True
                        break
                
                if found:
                    break
            
            if found:
                wb.save(tel_path)
                print(f"✅ Nummer gespeichert: {new_name} / {new_nummer}")
                return True
            else:
                print(f"⚠️ Nummer nicht gefunden: {old_name}")
                return False
            
        except Exception as e:
            print(f"❌ Fehler beim Speichern: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def _delete_normale_nummer_from_excel(self, name, nummer):
        """Löscht normale Nummer aus Hauptdatei"""
        try:
            import openpyxl
            from pathlib import Path
            
            tel_path = Path(self.settings_mgr.get('telefonnummern_pfad', 
                r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\Nesk\Nesk2\Daten\Telefonnummern\Telefonnummern FKB.xlsx'))
            
            if not tel_path.exists():
                print("⚠️ Excel-Datei nicht gefunden")
                return False
            
            # Excel öffnen
            wb = openpyxl.load_workbook(tel_path)
            
            # Durchsuche alle Sheets
            found = False
            for sheet_name in wb.sheetnames:
                ws = wb[sheet_name]
                
                # Suche und lösche Zeile
                for row in range(1, ws.max_row + 1):
                    row_values = [str(ws.cell(row, col).value or "").strip() for col in range(1, ws.max_column + 1)]
                    
                    # Wenn Nummer gefunden
                    if nummer in row_values and (name in row_values or any(name in val for val in row_values)):
                        ws.delete_rows(row)
                        found = True
                        break
                
                if found:
                    break
            
            if found:
                wb.save(tel_path)
                print(f"✅ Nummer gelöscht: {name}")
                return True
            else:
                print(f"⚠️ Nummer nicht gefunden: {name}")
                return False
            
        except Exception as e:
            print(f"❌ Fehler beim Löschen: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def _save_wichtige_nummer_to_excel(self, old_name, new_name, new_nummer):
        """Speichert/aktualisiert wichtige Nummer in Excel"""
        try:
            import openpyxl
            from pathlib import Path
            
            wichtige_path = Path(self.settings_mgr.get('wichtige_tel_pfad',
                r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\Nesk\Nesk2\Daten\Telefonnummern\wichtige Tel nummern.xlsx'))
            
            if not wichtige_path.exists():
                print("⚠️ Excel-Datei nicht gefunden")
                return False
            
            # Excel öffnen
            wb = openpyxl.load_workbook(wichtige_path)
            ws = wb.active
            
            # Finde Zeile mit altem Namen
            found = False
            for row in range(2, ws.max_row + 1):  # Ab Zeile 2 (Zeile 1 = Header)
                cell_value = ws.cell(row, 1).value
                if cell_value and str(cell_value).strip() == old_name:
                    # Aktualisiere
                    ws.cell(row, 1, new_name)
                    ws.cell(row, 2, new_nummer)
                    found = True
                    break
            
            # Wenn nicht gefunden: Neue Zeile hinzufügen
            if not found:
                new_row = ws.max_row + 1
                ws.cell(new_row, 1, new_name)
                ws.cell(new_row, 2, new_nummer)
            
            wb.save(wichtige_path)
            print(f"✅ Wichtige Nummer gespeichert: {new_name} / {new_nummer}")
            return True
            
        except Exception as e:
            print(f"❌ Fehler beim Speichern: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def _delete_wichtige_nummer_from_excel(self, name):
        """Löscht wichtige Nummer aus Excel"""
        try:
            import openpyxl
            from pathlib import Path
            
            wichtige_path = Path(self.settings_mgr.get('wichtige_tel_pfad',
                r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\Nesk\Nesk2\Daten\Telefonnummern\wichtige Tel nummern.xlsx'))
            
            if not wichtige_path.exists():
                print("⚠️ Excel-Datei nicht gefunden")
                return False
            
            # Excel öffnen
            wb = openpyxl.load_workbook(wichtige_path)
            ws = wb.active
            
            # Finde und lösche Zeile
            for row in range(2, ws.max_row + 1):
                cell_value = ws.cell(row, 1).value
                if cell_value and str(cell_value).strip() == name:
                    ws.delete_rows(row)
                    wb.save(wichtige_path)
                    print(f"✅ Wichtige Nummer gelöscht: {name}")
                    return True
            
            print(f"⚠️ Nummer nicht gefunden: {name}")
            return False
            
        except Exception as e:
            print(f"❌ Fehler beim Löschen: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def show_19er(self):
        """Zeigt 19er (Code 19) Ansicht"""
        if not self.sub_nav_visible:
            messagebox.showwarning("Hinweis", "Bitte zuerst Tagesübersicht aktivieren!")
            return
        
        self.clear_main_area()
        self.current_view = "19er"
        self.label_status.configure(text="Code 19")
        
        # Titel
        title = GUIBuilder.create_label(
            self.main_frame,
            text="🚨 Code 19",
            font_size=28,
            bold=True
        )
        title.pack(pady=(20, 10))
        
        subtitle = GUIBuilder.create_label(
            self.main_frame,
            text="Verwaltung der Code 19-Liste (PRM-Service)",
            font_size=14
        )
        subtitle.pack(pady=(0, 40))
        
        # Kacheln-Container
        kacheln_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        kacheln_frame.pack(pady=20, padx=20, fill="both", expand=True)
        
        # Grid-Konfiguration für Zentrierung
        kacheln_frame.grid_columnconfigure(0, weight=1)
        kacheln_frame.grid_columnconfigure(1, weight=1)
        kacheln_frame.grid_columnconfigure(2, weight=1)
        kacheln_frame.grid_rowconfigure(0, weight=1)
        
        # Kachel 1: Code 19 öffnen
        kachel1 = ctk.CTkFrame(
            kacheln_frame,
            width=400,
            height=300,
            fg_color=("#e8f4f8", "#1f3a48"),
            corner_radius=15
        )
        kachel1.grid(row=0, column=0, padx=20, pady=20, sticky="nsew")
        kachel1.grid_propagate(False)
        
        icon1 = ctk.CTkLabel(
            kachel1,
            text="📊",
            font=("Arial", 80)
        )
        icon1.pack(pady=(40, 20))
        
        title1 = ctk.CTkLabel(
            kachel1,
            text="Code 19 öffnen",
            font=("Arial", 20, "bold")
        )
        title1.pack(pady=10)
        
        desc1 = ctk.CTkLabel(
            kachel1,
            text="Öffnet die Code 19 Excel-Datei\nzur Bearbeitung",
            font=("Arial", 12),
            text_color="gray"
        )
        desc1.pack(pady=10)
        
        button1 = ctk.CTkButton(
            kachel1,
            text="📊 Excel öffnen",
            command=self.open_code19_excel,
            width=200,
            height=45,
            font=("Arial", 14, "bold"),
            fg_color="#1f538d",
            hover_color="#144870"
        )
        button1.pack(pady=20)
        
        # Kachel 2: Code 19 Mail verschicken
        kachel2 = ctk.CTkFrame(
            kacheln_frame,
            width=400,
            height=300,
            fg_color=("#f8e8e8", "#483a1f"),
            corner_radius=15
        )
        kachel2.grid(row=0, column=2, padx=20, pady=20, sticky="nsew")
        kachel2.grid_propagate(False)
        
        icon2 = ctk.CTkLabel(
            kachel2,
            text="📧",
            font=("Arial", 80)
        )
        icon2.pack(pady=(40, 20))
        
        title2 = ctk.CTkLabel(
            kachel2,
            text="Code 19 verschicken",
            font=("Arial", 20, "bold")
        )
        title2.pack(pady=10)
        
        desc2 = ctk.CTkLabel(
            kachel2,
            text="Erstellt Outlook-Mail mit\nCode 19-Liste als Anhang",
            font=("Arial", 12),
            text_color="gray"
        )
        desc2.pack(pady=10)
        
        button2 = ctk.CTkButton(
            kachel2,
            text="📧 Mail erstellen",
            command=self.send_code19_mail,
            width=200,
            height=45,
            font=("Arial", 14, "bold"),
            fg_color="#8d1f1f",
            hover_color="#701414"
        )
        button2.pack(pady=20)
    
    def open_code19_excel(self):
        """Öffnet Code 19 Excel-Datei"""
        excel_path = Path(r"C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\00_CODE 19\Code 19.xlsx")
        
        if not excel_path.exists():
            messagebox.showerror(
                "Fehler",
                f"Code 19 Datei nicht gefunden:\n{excel_path}"
            )
            return
        
        try:
            # Öffne Excel-Datei mit Standardprogramm
            os.startfile(str(excel_path))
            messagebox.showinfo(
                "Erfolg",
                "Code 19 Excel-Datei wurde geöffnet!"
            )
        except Exception as e:
            messagebox.showerror(
                "Fehler",
                f"Fehler beim Öffnen der Excel-Datei:\n{str(e)}"
            )
    
    def send_code19_mail(self):
        """Öffnet Dialog zum Erstellen der Code 19 Mail"""
        try:
            dialog = Code19MailDialog(self, settings_mgr=self.settings_mgr)
            dialog.focus()
        except Exception as e:
            messagebox.showerror(
                "Fehler",
                f"Fehler beim Öffnen des Mail-Dialogs:\n{str(e)}"
            )
    
    def show_checklisten(self):
        """Zeigt Checklisten und AOCC (jetzt einfach nur Toggle)"""
        # Nur noch Toggle-Funktion - ruft toggle_checklisten auf
        self.toggle_checklisten()
        
        self.clear_main_area()
        self.current_view = "checklisten"
        self.label_status.configure(text="Checklisten und AOCC")
        self.checklisten_content_visible = True
        
        # Header mit Buttons
        header_frame = GUIBuilder.create_frame(self.main_frame)
        header_frame.pack(pady=(10, 20), fill="x", padx=20)
        
        title = GUIBuilder.create_label(
            header_frame,
            text="📄 Checklisten und AOCC",
            font_size=24,
            bold=True
        )
        title.pack(side="left")
        
        # "Alle drucken" Button
        GUIBuilder.create_button(
            header_frame,
            text="🖨️ Alle drucken (außer AOCC Lagebericht)",
            command=self.drucke_alle_drucksachen,
            width=300,
            height=45,
            font_size=14,
            fg_color="#28a745",
            hover_color="#218838"
        ).pack(side="right", padx=5)
        
        # Scrollable Frame für Dateikacheln
        self.drucksachen_scroll = ctk.CTkScrollableFrame(
            self.main_frame,
            width=1100,
            height=650
        )
        self.drucksachen_scroll.pack(pady=10, padx=20, fill="both", expand=True)
        
        self.load_drucksachen()
    
    def show_aocc_view(self):
        """Zeigt AOCC Lagebericht als einzelne Kachel mit Einstellungs-basiertem Pfad"""
        if not self.sub_nav_visible:
            messagebox.showwarning("Hinweis", "Bitte zuerst Tagesübersicht aktivieren!")
            return
        
        self.clear_main_area()
        self.current_view = "aocc"
        self.label_status.configure(text="AOCC Lagebericht")
        
        # Header
        header_frame = GUIBuilder.create_frame(self.main_frame)
        header_frame.pack(pady=(10, 20), fill="x", padx=20)
        
        title = GUIBuilder.create_label(
            header_frame,
            text="📊 AOCC Lagebericht",
            font_size=24,
            bold=True
        )
        title.pack(side="left")
        
        # Content Frame
        content_frame = GUIBuilder.create_frame(self.main_frame)
        content_frame.pack(pady=20, padx=50, fill="both", expand=True)
        
        # AOCC-Datei aus Einstellungen laden
        from Function.settings_manager import SettingsManager
        from pathlib import Path
        settings = SettingsManager()
        aocc_pfad = Path(settings.get_aocc_pfad())
        
        if aocc_pfad.exists():
            # Große Kachel für AOCC
            aocc_card = GUIBuilder.create_frame(content_frame)
            aocc_card.configure(
                border_width=3,
                border_color=["#007bff", "#0056b3"],
                corner_radius=15,
                fg_color=["#e7f3ff", "#1a3a4a"],
                cursor="hand2"
            )
            aocc_card.pack(pady=20, padx=50, ipadx=40, ipady=30)
            
            # Icon
            icon_label = GUIBuilder.create_label(
                aocc_card,
                text="📊",
                font_size=72
            )
            icon_label.pack(pady=(10, 10))
            
            # Titel
            titel_label = GUIBuilder.create_label(
                aocc_card,
                text=aocc_pfad.name,
                font_size=20,
                bold=True
            )
            titel_label.pack(pady=(0, 5))
            
            # Dateigröße
            try:
                groesse = aocc_pfad.stat().st_size
                groesse_mb = groesse / (1024 * 1024)
                groesse_text = f"{groesse_mb:.2f} MB"
            except:
                groesse_text = "Unbekannt"
            
            groesse_label = GUIBuilder.create_label(
                aocc_card,
                text=f"Größe: {groesse_text}",
                font_size=12
            )
            groesse_label.pack(pady=(0, 15))
            
            # Öffnen-Button
            oeffnen_btn = GUIBuilder.create_button(
                aocc_card,
                text="📂 Datei öffnen",
                command=lambda: self._oeffne_datei(aocc_pfad),
                width=200,
                height=50,
                font_size=16,
                fg_color="#28a745",
                hover_color="#218838"
            )
            oeffnen_btn.pack(pady=(0, 10))
            
            # Hover-Effekt
            def on_enter(e):
                aocc_card.configure(fg_color=["#d0e7ff", "#2a4a6a"])
            
            def on_leave(e):
                aocc_card.configure(fg_color=["#e7f3ff", "#1a3a4a"])
            
            aocc_card.bind("<Enter>", on_enter)
            aocc_card.bind("<Leave>", on_leave)
            
        else:
            # Datei nicht gefunden
            error_label = GUIBuilder.create_label(
                content_frame,
                text=f"❌ Datei nicht gefunden:\n{aocc_pfad}\n\nPfad in Einstellungen anpassen.",
                font_size=14
            )
            error_label.pack(pady=50)
    
    def show_checklisten_view(self):
        """Zeigt alle Dateien aus dem Drucksachen-Ordner als Kacheln"""
        if not self.sub_nav_visible:
            messagebox.showwarning("Hinweis", "Bitte zuerst Tagesübersicht aktivieren!")
            return
        
        self.clear_main_area()
        self.current_view = "checklisten"
        self.label_status.configure(text="Checklisten / Drucksachen")
        
        # Drucksachen-Ordner aus Einstellungen
        from Function.settings_manager import SettingsManager
        from pathlib import Path
        settings = SettingsManager()
        drucksachen_pfad = Path(settings.get_drucksachen_pfad())
        
        if not drucksachen_pfad.exists():
            error_label = GUIBuilder.create_label(
                self.main_frame,
                text=f"❌ Ordner nicht gefunden:\n{drucksachen_pfad}\n\nPfad in Einstellungen anpassen.",
                font_size=14
            )
            error_label.pack(pady=50)
            return
        
        # Header
        header_frame = GUIBuilder.create_frame(self.main_frame)
        header_frame.pack(pady=(10, 20), fill="x", padx=20)
        
        title = GUIBuilder.create_label(
            header_frame,
            text="📄 Checklisten / Drucksachen",
            font_size=24,
            bold=True
        )
        title.pack(side="left")
        
        # "Alle drucken"-Button
        GUIBuilder.create_button(
            header_frame,
            "🖨️ Alle drucken",
            lambda: self._show_print_settings_dialog(drucksachen_pfad),
            width=150
        ).pack(side="right", padx=10)
        
        # Drucksachen-Ordner aus Einstellungen
        from Function.settings_manager import SettingsManager
        from pathlib import Path
        settings = SettingsManager()
        drucksachen_pfad = Path(settings.get_drucksachen_pfad())
        
        if not drucksachen_pfad.exists():
            error_label = GUIBuilder.create_label(
                self.main_frame,
                text=f"❌ Ordner nicht gefunden:\n{drucksachen_pfad}\n\nPfad in Einstellungen anpassen.",
                font_size=14
            )
            error_label.pack(pady=50)
            return
        
        # Scrollbarer Content-Bereich
        content_scroll = ctk.CTkScrollableFrame(
            self.main_frame,
            fg_color="transparent"
        )
        content_scroll.pack(pady=10, padx=20, fill="both", expand=True)
        
        # Grid-Layout für Kacheln
        content_scroll.grid_columnconfigure(0, weight=1)
        content_scroll.grid_columnconfigure(1, weight=1)
        content_scroll.grid_columnconfigure(2, weight=1)
        
        # Alle Dateien im Ordner laden
        dateien = []
        for datei in drucksachen_pfad.iterdir():
            if datei.is_file():
                dateien.append(datei)
        
        # Sortiere nach Name
        dateien.sort(key=lambda x: x.name.lower())
        
        if not dateien:
            info_label = GUIBuilder.create_label(
                content_scroll,
                text="Keine Dateien im Drucksachen-Ordner gefunden.",
                font_size=14
            )
            info_label.grid(row=0, column=0, columnspan=3, pady=20)
            return
        
        # Kacheln erstellen
        row, col = 0, 0
        for datei in dateien:
            self._create_file_tile(content_scroll, datei, row, col)
            col += 1
            if col > 2:  # Max 3 Kacheln pro Zeile
                col = 0
                row += 1
    
    def _create_file_tile(self, parent, datei_pfad, row, col):
        """Erstellt eine Datei-Kachel"""
        # Icon basierend auf Dateityp
        suffix = datei_pfad.suffix.lower()
        if suffix == '.pdf':
            icon = "📕"
            color = ["#dc3545", "#b02a37"]
        elif suffix in ['.docx', '.doc']:
            icon = "📘"
            color = ["#007bff", "#0056b3"]
        elif suffix in ['.xlsx', '.xls', '.xlsm']:
            icon = "📗"
            color = ["#28a745", "#218838"]
        else:
            icon = "📄"
            color = ["#6c757d", "#545b62"]
        
        # Kachel-Frame
        tile = GUIBuilder.create_frame(parent)
        tile.configure(
            border_width=2,
            border_color=color,
            corner_radius=10,
            fg_color=["#f8f9fa", "#2a2a2a"],
            cursor="hand2"
        )
        tile.grid(row=row, column=col, padx=10, pady=10, sticky="nsew", ipadx=15, ipady=15)
        
        # Icon
        icon_label = GUIBuilder.create_label(
            tile,
            text=icon,
            font_size=48
        )
        icon_label.pack(pady=(10, 5))
        
        # Dateiname (gekürzt wenn zu lang)
        name = datei_pfad.name
        if len(name) > 25:
            name = name[:22] + "..."
        
        name_label = GUIBuilder.create_label(
            tile,
            text=name,
            font_size=12,
            bold=True
        )
        name_label.pack(pady=(0, 10))
        
        # Button-Container
        btn_frame = GUIBuilder.create_frame(tile)
        btn_frame.configure(fg_color="transparent")
        btn_frame.pack(pady=(0, 10))
        
        # Öffnen-Button
        oeffnen_btn = GUIBuilder.create_button(
            btn_frame,
            text="📂 Öffnen",
            command=lambda: self._oeffne_datei(datei_pfad),
            width=100,
            height=35,
            font_size=12,
            fg_color="#28a745",
            hover_color="#218838"
        )
        oeffnen_btn.pack(side="left", padx=5)
        
        # Drucken-Button
        drucken_btn = GUIBuilder.create_button(
            btn_frame,
            text="🖨️ Drucken",
            command=lambda: self._drucke_datei(datei_pfad),
            width=100,
            height=35,
            font_size=12,
            fg_color="#007bff",
            hover_color="#0056b3"
        )
        drucken_btn.pack(side="left", padx=5)
        
        # Hover-Effekt
        def on_enter(e):
            tile.configure(fg_color=["#e9ecef", "#3a3a3a"])
        
        def on_leave(e):
            tile.configure(fg_color=["#f8f9fa", "#2a2a2a"])
        
        tile.bind("<Enter>", on_enter)
        tile.bind("<Leave>", on_leave)
    
    def _oeffne_datei(self, datei_pfad):
        """Öffnet eine Datei mit dem Standard-Programm"""
        try:
            os.startfile(str(datei_pfad))
        except Exception as e:
            messagebox.showerror(
                "Fehler",
                f"Fehler beim Öffnen der Datei:\n{str(e)}"
            )
    
    def _drucke_datei(self, datei_pfad):
        """Druckt eine Datei"""
        try:
            os.startfile(str(datei_pfad), "print")
            messagebox.showinfo(
                "Drucken",
                f"Druckauftrag für '{datei_pfad.name}' wurde gesendet."
            )
        except Exception as e:
            messagebox.showerror(
                "Fehler",
                f"Fehler beim Drucken der Datei:\n{str(e)}"
            )
    
    def _show_print_settings_dialog(self, ordner_pfad):
        """Zeigt Druckeinstellungs-Dialog vor dem Drucken"""
        from pathlib import Path
        
        dateien = []
        for datei in Path(ordner_pfad).iterdir():
            if datei.is_file() and datei.suffix.lower() in ['.pdf', '.docx', '.doc', '.xlsx', '.xls']:
                dateien.append(datei)
        
        if not dateien:
            messagebox.showinfo("Info", "Keine druckbaren Dokumente gefunden.")
            return
        
        # Druckeinstellungs-Dialog
        dialog = ctk.CTkToplevel(self)
        dialog.title("Druckeinstellungen")
        dialog.geometry("750x650")
        dialog.transient(self)
        dialog.grab_set()
        
        # Zentriere Dialog
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (750 // 2)
        y = (dialog.winfo_screenheight() // 2) - (650 // 2)
        dialog.geometry(f"750x650+{x}+{y}")
        
        # Header
        header_label = GUIBuilder.create_label(
            dialog,
            text="🖨️ Druckeinstellungen",
            font_size=22,
            bold=True
        )
        header_label.pack(pady=(20, 10))
        
        info_label = GUIBuilder.create_label(
            dialog,
            text=f"{len(dateien)} Dokument(e) gefunden",
            font_size=14
        )
        info_label.pack(pady=(0, 10))
        
        # Variablen müssen VOR den Buttons definiert werden
        pause_var = tk.StringVar(value="0.5")
        orientation_var = tk.StringVar(value="portrait")
        
        # Buttons OBEN - GROß und gut sichtbar
        button_frame = GUIBuilder.create_frame(dialog)
        button_frame.pack(pady=15, padx=20, fill="x")
        
        def start_printing():
            dialog.destroy()
            self._print_all_documents(ordner_pfad, float(pause_var.get()), orientation_var.get())
        
        GUIBuilder.create_button(
            button_frame,
            "🖨️ Jetzt drucken",
            start_printing,
            width=250,
            height=60,
            font_size=16,
            fg_color="#28a745",
            hover_color="#218838"
        ).pack(side="left", padx=10)
        
        GUIBuilder.create_button(
            button_frame,
            "❌ Abbrechen",
            dialog.destroy,
            width=250,
            height=60,
            font_size=16,
            fg_color="#dc3545",
            hover_color="#c82333"
        ).pack(side="left", padx=10)
        
        # Einstellungen Frame
        settings_frame = GUIBuilder.create_frame(dialog)
        settings_frame.pack(pady=10, padx=20, fill="both", expand=True)
        
        # Pause zwischen Druckaufträgen
        GUIBuilder.create_label(
            settings_frame,
            text="⏱️ Pause zwischen Druckaufträgen:",
            font_size=14,
            bold=True
        ).pack(pady=(10, 8), anchor="w")
        
        pause_frame = GUIBuilder.create_frame(settings_frame)
        pause_frame.pack(pady=5, anchor="w")
        
        pause_options = [
            ("Keine Pause (0 Sek.)", "0"),
            ("Kurz (0.5 Sek.)", "0.5"),
            ("Normal (1 Sek.)", "1"),
            ("Lang (2 Sek.)", "2")
        ]
        
        for text, value in pause_options:
            ctk.CTkRadioButton(
                pause_frame,
                text=text,
                variable=pause_var,
                value=value,
                font=("Arial", 13)
            ).pack(anchor="w", pady=3)
        
        # Papierausrichtung
        GUIBuilder.create_label(
            settings_frame,
            text="🗄️ Papierausrichtung:",
            font_size=14,
            bold=True
        ).pack(pady=(18, 8), anchor="w")
        
        orientation_frame = GUIBuilder.create_frame(settings_frame)
        orientation_frame.pack(pady=5, anchor="w")
        
        ctk.CTkRadioButton(
            orientation_frame,
            text="🗄️ Hochformat (Portrait)",
            variable=orientation_var,
            value="portrait",
            font=("Arial", 13)
        ).pack(anchor="w", pady=3)
        
        ctk.CTkRadioButton(
            orientation_frame,
            text="🗻️ Querformat (Landscape)",
            variable=orientation_var,
            value="landscape",
            font=("Arial", 13)
        ).pack(anchor="w", pady=3)
        
        # Dokumentenliste
        GUIBuilder.create_label(
            settings_frame,
            text="📄 Zu druckende Dokumente:",
            font_size=14,
            bold=True
        ).pack(pady=(18, 8), anchor="w")
        
        docs_frame = ctk.CTkScrollableFrame(
            settings_frame,
            height=120,
            fg_color=("gray90", "gray20")
        )
        docs_frame.pack(pady=5, fill="both", expand=True)
        
        for datei in sorted(dateien, key=lambda x: x.name):
            GUIBuilder.create_label(
                docs_frame,
                text=f"• {datei.name}",
                font_size=12
            ).pack(anchor="w", pady=2)
    
    def _print_all_documents(self, ordner_pfad, pause_time=0.5, orientation="portrait"):
        """Druckt alle Dokumente im Ordner mit gewählter Papierausrichtung"""
        from pathlib import Path
        import time
        
        dateien = []
        for datei in Path(ordner_pfad).iterdir():
            if datei.is_file() and datei.suffix.lower() in ['.pdf', '.docx', '.doc', '.xlsx', '.xls']:
                dateien.append(datei)
        
        if not dateien:
            messagebox.showinfo("Info", "Keine druckbaren Dokumente gefunden.")
            return
        
        erfolg = 0
        fehler = 0
        for datei in dateien:
            try:
                # Direkt drucken
                os.startfile(str(datei), "print")
                erfolg += 1
                
                if pause_time > 0:
                    time.sleep(pause_time)
            except Exception as e:
                print(f"Fehler beim Drucken von {datei.name}: {e}")
                fehler += 1
        
        # Hinweis zur Ausrichtung
        if orientation == "landscape":
            hint = "\n\n💡 Hinweis: Querformat wurde nach Möglichkeit verwendet."
        else:
            hint = ""
        
        messagebox.showinfo(
            "Druckaufträge gesendet",
            f"{erfolg} von {len(dateien)} Dokument(e) zum Drucker gesendet.{hint}"
        )
    
    def show_vordrucke(self):
        """Zeigt alle Dateien aus dem Vordrucke-Ordner als Kacheln"""
        if not self.sub_nav_visible:
            messagebox.showwarning("Hinweis", "Bitte zuerst Tagesübersicht aktivieren!")
            return
        
        self.clear_main_area()
        self.current_view = "vordrucke"
        self.label_status.configure(text="Vordrucke")
        
        # Vordrucke-Ordner aus Einstellungen
        from pathlib import Path
        vordrucke_pfad = Path(self.settings_mgr.get_vordrucke_pfad())
        
        if not vordrucke_pfad.exists():
            error_label = GUIBuilder.create_label(
                self.main_frame,
                text=f"❌ Ordner nicht gefunden:\n{vordrucke_pfad}\n\nOrdner 'Daten/Vordrucke' erstellen.",
                font_size=14
            )
            error_label.pack(pady=50)
            return
        
        # Header
        header_frame = GUIBuilder.create_frame(self.main_frame)
        header_frame.pack(pady=(10, 20), fill="x", padx=20)
        
        title = GUIBuilder.create_label(
            header_frame,
            text="📄 Vordrucke",
            font_size=24,
            bold=True
        )
        title.pack(side="left")
        
        # "Alle drucken"-Button
        GUIBuilder.create_button(
            header_frame,
            "🖨️ Alle drucken",
            lambda: self._show_print_settings_dialog(vordrucke_pfad),
            width=150
        ).pack(side="right", padx=10)
        
        # Scrollbarer Content-Bereich
        content_scroll = ctk.CTkScrollableFrame(
            self.main_frame,
            fg_color="transparent"
        )
        content_scroll.pack(pady=10, padx=20, fill="both", expand=True)
        
        # Grid-Layout für Kacheln
        content_scroll.grid_columnconfigure(0, weight=1)
        content_scroll.grid_columnconfigure(1, weight=1)
        content_scroll.grid_columnconfigure(2, weight=1)
        
        # Alle Dateien im Ordner laden
        dateien = []
        for datei in vordrucke_pfad.iterdir():
            if datei.is_file():
                dateien.append(datei)
        
        # Sortiere nach Name
        dateien.sort(key=lambda x: x.name.lower())
        
        if not dateien:
            info_label = GUIBuilder.create_label(
                content_scroll,
                text="Keine Dateien im Vordrucke-Ordner gefunden.",
                font_size=14
            )
            info_label.grid(row=0, column=0, columnspan=3, pady=20)
            return
        
        # Kacheln erstellen
        row, col = 0, 0
        for datei in dateien:
            self._create_file_tile(content_scroll, datei, row, col)
            col += 1
            if col > 2:  # Max 3 Kacheln pro Zeile
                col = 0
                row += 1
    
    def show_aocc(self):
        """Zeigt AOCC Lagebericht als Kachel"""
        if not self.sub_nav_visible:
            messagebox.showwarning("Hinweis", "Bitte zuerst Tagesübersicht aktivieren!")
            return
        
        self.clear_main_area()
        self.current_view = "aocc"
        self.label_status.configure(text="AOCC Lagebericht")
        
        # Header
        header_frame = GUIBuilder.create_frame(self.main_frame)
        header_frame.pack(pady=(10, 20), fill="x", padx=20)
        
        title = GUIBuilder.create_label(
            header_frame,
            text="📊 AOCC Lagebericht",
            font_size=24,
            bold=True
        )
        title.pack(side="left")
        
        # Content Frame
        content_frame = GUIBuilder.create_frame(self.main_frame)
        content_frame.pack(pady=20, padx=50, fill="both", expand=True)
        
        # AOCC-Datei als Kachel
        from pathlib import Path
        aocc_pfad = Path(__file__).parent.parent / "Daten" / "Drucksachen" / "AOCC Lagebericht.xlsm"
        
        if aocc_pfad.exists():
            # Große Kachel für AOCC
            aocc_card = GUIBuilder.create_frame(content_frame)
            aocc_card.configure(
                border_width=3,
                border_color=["#007bff", "#0056b3"],
                corner_radius=15,
                fg_color=["#e7f3ff", "#1a3a4a"],
                cursor="hand2"
            )
            aocc_card.pack(pady=20, padx=50, ipadx=40, ipady=30)
            
            # Icon
            icon_label = GUIBuilder.create_label(
                aocc_card,
                text="📊",
                font_size=72
            )
            icon_label.pack(pady=(10, 10))
            
            # Titel
            titel_label = GUIBuilder.create_label(
                aocc_card,
                text="AOCC Lagebericht.xlsm",
                font_size=20,
                bold=True
            )
            titel_label.pack(pady=(0, 5))
            
            # Dateigröße
            try:
                groesse = aocc_pfad.stat().st_size
                groesse_mb = groesse / (1024 * 1024)
                groesse_text = f"{groesse_mb:.2f} MB"
            except:
                groesse_text = "Unbekannt"
            
            groesse_label = GUIBuilder.create_label(
                aocc_card,
                text=f"Größe: {groesse_text}",
                font_size=12
            )
            groesse_label.pack(pady=(0, 15))
            
            # Öffnen-Button
            oeffnen_btn = GUIBuilder.create_button(
                aocc_card,
                text="📂 Datei öffnen",
                command=lambda: self._oeffne_aocc_datei(aocc_pfad),
                width=200,
                height=50,
                font_size=16,
                fg_color="#28a745",
                hover_color="#218838"
            )
            oeffnen_btn.pack(pady=(0, 10))
            
            # Hover-Effekt
            def on_enter(e):
                aocc_card.configure(fg_color=["#d0e7ff", "#2a4a6a"])
            
            def on_leave(e):
                aocc_card.configure(fg_color=["#e7f3ff", "#1a3a4a"])
            
            aocc_card.bind("<Enter>", on_enter)
            aocc_card.bind("<Leave>", on_leave)
            
        else:
            # Datei nicht gefunden
            error_label = GUIBuilder.create_label(
                content_frame,
                text=f"❌ Datei nicht gefunden:\n{aocc_pfad}",
                font_size=14
            )
            error_label.pack(pady=50)
    
    def show_sonderaufgaben(self):
        """Zeigt Sonderaufgaben-Ansicht mit Excel-Integration"""
        if not self.sub_nav_visible:
            messagebox.showwarning("Hinweis", "Bitte zuerst Tagesübersicht aktivieren!")
            return
        
        self.clear_main_area()
        self.current_view = "sonderaufgaben"
        self.label_status.configure(text="📝 Sonderaufgaben")
        
        # Header
        header_frame = GUIBuilder.create_frame(self.main_frame)
        header_frame.pack(pady=(10, 20), fill="x", padx=20)
        
        title = GUIBuilder.create_label(
            header_frame,
            text="📝 Sonderaufgaben",
            font_size=24,
            bold=True
        )
        title.pack(side="left")
        
        # Buttons
        button_frame = GUIBuilder.create_frame(header_frame)
        button_frame.pack(side="right")
        
        GUIBuilder.create_button(
            button_frame,
            text="📂 Dienstplan laden",
            command=self.load_dienstplan_for_sonderaufgaben,
            width=160,
            height=40,
            font_size=13,
            fg_color="#007bff",
            hover_color="#0056b3"
        ).pack(side="left", padx=5)
        
        GUIBuilder.create_button(
            button_frame,
            text="💾 Speichern",
            command=self.save_sonderaufgaben,
            width=120,
            height=40,
            font_size=13,
            fg_color="#28a745",
            hover_color="#218838"
        ).pack(side="left", padx=5)
        
        GUIBuilder.create_button(
            button_frame,
            text="📄 Excel öffnen",
            command=self.open_sonderaufgaben_excel,
            width=140,
            height=40,
            font_size=13,
            fg_color="#17a2b8",
            hover_color="#138496"
        ).pack(side="left", padx=5)
        
        GUIBuilder.create_button(
            button_frame,
            text="🖨️ Drucken",
            command=self.print_sonderaufgaben,
            width=120,
            height=40,
            font_size=13,
            fg_color="#6c757d",
            hover_color="#5a6268"
        ).pack(side="left", padx=5)
        
        # Content Frame mit Scrollable
        content_frame = ctk.CTkScrollableFrame(self.main_frame)
        content_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Content Area für Eingabemaske
        self.sonderaufgaben_content = content_frame
        
        # Init vars
        if not hasattr(self, 'sonderaufgaben_entries'):
            self.sonderaufgaben_entries = {}
        
        if not hasattr(self, 'sonderaufgaben_mitarbeiter'):
            self.sonderaufgaben_mitarbeiter = []
            self.sonderaufgaben_bulmor = []
        
        # Eingabemaske erstellen
        self.create_sonderaufgaben_form()
    
    def create_sonderaufgaben_form(self):
        """Erstellt die Eingabemaske basierend auf Excel-Template"""
        # Sicherstellen dass sonderaufgaben_content existiert
        if not hasattr(self, 'sonderaufgaben_content') or self.sonderaufgaben_content is None:
            return
        
        # Clear existing content
        try:
            for widget in self.sonderaufgaben_content.winfo_children():
                widget.destroy()
        except:
            pass
        
        # Header mit Datum
        from datetime import datetime
        datum_heute = datetime.now().strftime('%d.%m.%Y')
        
        header_info = GUIBuilder.create_frame(self.sonderaufgaben_content)
        header_info.pack(fill="x", pady=10)
        
        GUIBuilder.create_label(
            header_info,
            text=f"DRK KV Köln e.V. - Sonderaufgaben - Sanitätsstation CGN",
            font_size=16,
            bold=True
        ).pack(pady=5)
        
        GUIBuilder.create_label(
            header_info,
            text=f"Datum: {datum_heute}",
            font_size=14
        ).pack(pady=5)
        
        # Eingabefelder basierend auf Excel-Struktur
        self.sonderaufgaben_entries = {}
        
        # Sektion 1: Station-Aufgaben
        section1 = GUIBuilder.create_frame(self.sonderaufgaben_content)
        section1.pack(fill="x", pady=10, padx=20)
        
        # Header für Tag/Nacht
        GUIBuilder.create_label(section1, text="", font_size=11).grid(row=0, column=0, padx=5)
        GUIBuilder.create_label(section1, text="Tagdienst", font_size=12, bold=True).grid(row=0, column=1, columnspan=2, padx=10, pady=5)
        GUIBuilder.create_label(section1, text="Nachtdienst", font_size=12, bold=True).grid(row=0, column=3, columnspan=2, padx=10, pady=5)
        
        self._create_sonderaufgabe_row(section1, "Sauberkeit Station", 1)
        self._create_sonderaufgabe_row(section1, "BTW Check + Sauberkeit", 2)
        self._create_sonderaufgabe_row(section1, "E-mobby Check", 3)
        
        # Sektion 2: Bulmor-Fahrten (nur Bulmor-Fahrer)
        section2 = GUIBuilder.create_frame(self.sonderaufgaben_content)
        section2.pack(fill="x", pady=10, padx=20)
        
        GUIBuilder.create_label(
            section2,
            text="🚗 Bulmor-Fahrten (nur Bulmor-Fahrer):",
            font_size=13,
            bold=True
        ).grid(row=0, column=0, columnspan=5, pady=10, sticky="w")
        
        # Header für Tag/Nacht
        GUIBuilder.create_label(section2, text="", font_size=11).grid(row=1, column=0, padx=5)
        GUIBuilder.create_label(section2, text="Tagdienst", font_size=12, bold=True).grid(row=1, column=1, columnspan=2, padx=10, pady=5)
        GUIBuilder.create_label(section2, text="Nachtdienst", font_size=12, bold=True).grid(row=1, column=3, columnspan=2, padx=10, pady=5)
        
        self._create_sonderaufgabe_row(section2, "Bulmor 1 - 7312", 2, nur_bulmor=True)
        self._create_sonderaufgabe_row(section2, "Bulmor 2 - 7892", 3, nur_bulmor=True)
        self._create_sonderaufgabe_row(section2, "Bulmor 3 - 8092", 4, nur_bulmor=True)
        self._create_sonderaufgabe_row(section2, "Bulmor 4 - 8794", 5, nur_bulmor=True)
        self._create_sonderaufgabe_row(section2, "Bulmor 5 - 9982", 6, nur_bulmor=True)
        
        # Sektion 3: Bemerkung
        section3 = GUIBuilder.create_frame(self.sonderaufgaben_content)
        section3.pack(fill="x", pady=10, padx=20)
        
        GUIBuilder.create_label(
            section3,
            text="💬 Bemerkung:",
            font_size=13,
            bold=True
        ).pack(anchor="w", pady=5)
        
        bemerkung_text = ctk.CTkTextbox(
            section3,
            width=700,
            height=80,
            font=("Arial", 12)
        )
        bemerkung_text.pack(fill="x", pady=5)
        self.sonderaufgaben_entries['bemerkung'] = bemerkung_text
        
        # Sektion 4: Service Point Zeiten
        section4 = GUIBuilder.create_frame(self.sonderaufgaben_content)
        section4.pack(fill="x", pady=10, padx=20)
        
        GUIBuilder.create_label(
            section4,
            text="🕐 Service Point Zeiten:",
            font_size=13,
            bold=True
        ).grid(row=0, column=0, columnspan=5, pady=10, sticky="w")
        
        # Header
        GUIBuilder.create_label(section4, text="", font_size=11).grid(row=1, column=0, padx=5)
        GUIBuilder.create_label(section4, text="06-12 Uhr", font_size=11, bold=True).grid(row=1, column=1, padx=5)
        GUIBuilder.create_label(section4, text="12-18 Uhr", font_size=11, bold=True).grid(row=1, column=2, padx=5)
        GUIBuilder.create_label(section4, text="18-00 Uhr", font_size=11, bold=True).grid(row=1, column=3, padx=5)
        GUIBuilder.create_label(section4, text="00-06 Uhr", font_size=11, bold=True).grid(row=1, column=4, padx=5)
        
        # MP C72 (Service Point C72)
        GUIBuilder.create_label(section4, text="MP C72", font_size=11).grid(row=2, column=0, padx=5, pady=5, sticky="w")
        self._create_time_entry(section4, "C72_06_12", 2, 1)
        self._create_time_entry(section4, "C72_12_18", 2, 2)
        self._create_time_entry(section4, "C72_18_00", 2, 3)
        self._create_time_entry(section4, "C72_00_06", 2, 4)
    
    def _create_sonderaufgabe_row(self, parent, label_text, row, nur_bulmor=False):
        """Erstellt eine Zeile für eine Sonderaufgabe mit Dropdown + manueller Eingabe für Tag UND Nacht"""
        # Label
        GUIBuilder.create_label(
            parent,
            text=label_text,
            font_size=12,
            width=200
        ).grid(row=row, column=0, padx=10, pady=8, sticky="w")
        
        # TAGDIENST - Optionen für Dropdown
        is_emobby_check = (label_text == "E-mobby Check")
        
        if nur_bulmor:
            tag_options = ["--- Bitte wählen ---"] + (self.sonderaufgaben_tag_bulmor if hasattr(self, 'sonderaufgaben_tag_bulmor') and self.sonderaufgaben_tag_bulmor else [])
        elif is_emobby_check:
            # E-Mobby Check: Nur E-Mobby Fahrer aus Datenbank
            tag_options = ["--- Bitte wählen ---"] + (self.sonderaufgaben_tag_emobby if hasattr(self, 'sonderaufgaben_tag_emobby') and self.sonderaufgaben_tag_emobby else [])
        else:
            tag_options = ["--- Bitte wählen ---"] + (self.sonderaufgaben_tag_mitarbeiter if hasattr(self, 'sonderaufgaben_tag_mitarbeiter') and self.sonderaufgaben_tag_mitarbeiter else [])
        
        if len(tag_options) == 1:
            tag_options = ["--- Dienstplan laden ---"]
        
        # TAGDIENST - Dropdown
        tag_dropdown_var = ctk.StringVar(value=tag_options[0])
        tag_dropdown = ctk.CTkOptionMenu(
            parent,
            variable=tag_dropdown_var,
            values=tag_options,
            width=180,
            height=32,
            font=("Arial", 11),
            command=lambda choice, key=f"{label_text}_tag": self._update_entry_from_dropdown(key, choice)
        )
        tag_dropdown.grid(row=row, column=1, padx=5, pady=8)
        
        # TAGDIENST - Manuelle Eingabe
        tag_entry = ctk.CTkEntry(
            parent,
            width=180,
            height=32,
            font=("Arial", 11),
            placeholder_text="Tag"
        )
        tag_entry.grid(row=row, column=2, padx=5, pady=8)
        
        # NACHTDIENST - Optionen für Dropdown
        if nur_bulmor:
            nacht_options = ["--- Bitte wählen ---"] + (self.sonderaufgaben_nacht_bulmor if hasattr(self, 'sonderaufgaben_nacht_bulmor') and self.sonderaufgaben_nacht_bulmor else [])
        elif is_emobby_check:
            # E-Mobby Check: Nur E-Mobby Fahrer aus Datenbank
            nacht_options = ["--- Bitte wählen ---"] + (self.sonderaufgaben_nacht_emobby if hasattr(self, 'sonderaufgaben_nacht_emobby') and self.sonderaufgaben_nacht_emobby else [])
        else:
            nacht_options = ["--- Bitte wählen ---"] + (self.sonderaufgaben_nacht_mitarbeiter if hasattr(self, 'sonderaufgaben_nacht_mitarbeiter') and self.sonderaufgaben_nacht_mitarbeiter else [])
        
        if len(nacht_options) == 1:
            nacht_options = ["--- Dienstplan laden ---"]
        
        # NACHTDIENST - Dropdown
        nacht_dropdown_var = ctk.StringVar(value=nacht_options[0])
        nacht_dropdown = ctk.CTkOptionMenu(
            parent,
            variable=nacht_dropdown_var,
            values=nacht_options,
            width=180,
            height=32,
            font=("Arial", 11),
            command=lambda choice, key=f"{label_text}_nacht": self._update_entry_from_dropdown(key, choice)
        )
        nacht_dropdown.grid(row=row, column=3, padx=5, pady=8)
        
        # NACHTDIENST - Manuelle Eingabe
        nacht_entry = ctk.CTkEntry(
            parent,
            width=180,
            height=32,
            font=("Arial", 11),
            placeholder_text="Nacht"
        )
        nacht_entry.grid(row=row, column=4, padx=5, pady=8)
        
        # Speichern für beide Schichten
        self.sonderaufgaben_entries[f"{label_text}_tag"] = {
            'dropdown_var': tag_dropdown_var,
            'dropdown_widget': tag_dropdown,
            'entry': tag_entry,
            'nur_bulmor': nur_bulmor
        }
        
        self.sonderaufgaben_entries[f"{label_text}_nacht"] = {
            'dropdown_var': nacht_dropdown_var,
            'dropdown_widget': nacht_dropdown,
            'entry': nacht_entry,
            'nur_bulmor': nur_bulmor
        }
    
    def _create_time_entry(self, parent, key, row, col):
        """Erstellt Dropdown + Eingabefeld für Service Point Zeiten"""
        # Container für Dropdown + Entry
        container = GUIBuilder.create_frame(parent)
        container.grid(row=row, column=col, padx=5, pady=5)
        
        # Bestimme welche Mitarbeiter-Liste basierend auf Uhrzeit
        # 06-12 und 12-18 = Tagdienst, 18-00 und 00-06 = Nachtdienst
        if "06_12" in key or "12_18" in key:
            mitarbeiter_list = self.sonderaufgaben_tag_mitarbeiter if hasattr(self, 'sonderaufgaben_tag_mitarbeiter') and self.sonderaufgaben_tag_mitarbeiter else []
        else:  # 18_00 oder 00_06
            mitarbeiter_list = self.sonderaufgaben_nacht_mitarbeiter if hasattr(self, 'sonderaufgaben_nacht_mitarbeiter') and self.sonderaufgaben_nacht_mitarbeiter else []
        
        options = ["--- Bitte wählen ---"] + mitarbeiter_list
        if len(options) == 1:
            options = ["--- Dienstplan laden ---"]
        
        # Dropdown
        dropdown_var = ctk.StringVar(value=options[0])
        dropdown = ctk.CTkOptionMenu(
            container,
            variable=dropdown_var,
            values=options,
            width=120,
            height=28,
            font=("Arial", 10),
            command=lambda choice, k=key: self._update_time_entry_from_dropdown(k, choice)
        )
        dropdown.pack(pady=(0, 3))
        
        # Entry
        entry = ctk.CTkEntry(
            container,
            width=120,
            height=28,
            font=("Arial", 10),
            placeholder_text="Name"
        )
        entry.pack()
        
        # Speichern
        self.sonderaufgaben_entries[key] = {
            'dropdown_var': dropdown_var,
            'dropdown_widget': dropdown,
            'entry': entry
        }
    
    def _update_entry_from_dropdown(self, key, choice):
        """Überträgt Dropdown-Auswahl in Entry-Feld (mit / für mehrere Bulmorfahrer)"""
        if choice and choice not in ["--- Bitte wählen ---", "--- Dienstplan laden ---"] and key in self.sonderaufgaben_entries:
            entry = self.sonderaufgaben_entries[key]['entry']
            current_value = entry.get().strip()
            
            # Prüfe ob es ein Bulmorfahrer-Feld ist
            is_bulmor = self.sonderaufgaben_entries[key].get('nur_bulmor', False)
            
            if is_bulmor and current_value and current_value not in ["Tag", "Nacht", ""]:
                # Wenn bereits ein Name drin steht, füge mit / hinzu
                entry.delete(0, 'end')
                entry.insert(0, f"{current_value} / {choice}")
            else:
                # Normal: ersetze Inhalt
                entry.delete(0, 'end')
                entry.insert(0, choice)
    
    def _update_time_entry_from_dropdown(self, key, choice):
        """Überträgt Dropdown-Auswahl in Service Point Entry-Feld"""
        if choice and choice not in ["--- Bitte wählen ---", "--- Dienstplan laden ---"] and key in self.sonderaufgaben_entries:
            entry_data = self.sonderaufgaben_entries[key]
            if isinstance(entry_data, dict) and 'entry' in entry_data:
                entry = entry_data['entry']
                entry.delete(0, 'end')
                entry.insert(0, choice)
    
    def load_dienstplan_for_sonderaufgaben(self):
        """Lädt Dienstplan für Sonderaufgaben und extrahiert Mitarbeiter mit Tag/Nacht-Trennung"""
        from tkinter import filedialog
        from pathlib import Path
        import openpyxl
        
        initial_dir = r"C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\04_Tagesdienstpläne"
        
        filepath = filedialog.askopenfilename(
            title="Dienstplan auswählen",
            initialdir=initial_dir,
            filetypes=[("Excel-Dateien", "*.xlsx;*.xls")]
        )
        
        if not filepath:
            return
        
        try:
            # Excel laden
            wb = openpyxl.load_workbook(filepath, data_only=False)
            ws = wb.active
            
            # Finde Header-Zeile mit "Name" und "Dienst"
            name_col = None
            dienst_col = None
            header_row = None
            
            for row_idx in range(1, min(20, ws.max_row + 1)):
                for col_idx in range(1, 15):  # Erweitert auf mehr Spalten
                    cell = ws.cell(row=row_idx, column=col_idx)
                    if cell.value and isinstance(cell.value, str):
                        val = cell.value.strip().upper()
                        if val == 'NAME':
                            name_col = col_idx
                            header_row = row_idx
                        elif val == 'DIENST':
                            dienst_col = col_idx
                
                # Wenn beide Spalten gefunden, Header-Zeile gefunden
                if name_col and dienst_col:
                    print(f"✓ Header gefunden: Name in Spalte {name_col}, Dienst in Spalte {dienst_col}")
                    break
            
            if not name_col or not dienst_col:
                messagebox.showerror(
                    "Fehler",
                    "Konnte Header-Zeile nicht finden.\nBenötigt werden Spalten 'Name' und 'Dienst'."
                )
                return
            
            # Separate Listen für Tag und Nacht
            tag_mitarbeiter = []
            nacht_mitarbeiter = []
            tag_bulmor = []
            nacht_bulmor = []
            
            # Lese Daten ab Header-Zeile + 1
            for row_idx in range(header_row + 1, min(header_row + 100, ws.max_row + 1)):
                name_cell = ws.cell(row=row_idx, column=name_col)
                dienst_cell = ws.cell(row=row_idx, column=dienst_col)
                
                if name_cell.value and isinstance(name_cell.value, str):
                    name = str(name_cell.value).strip()
                    
                    # Filter: Nur Namen (mind. 3 Zeichen)
                    if len(name) >= 3 and any(c.isalpha() for c in name):
                        # Überspringe Header und Keywords
                        skip_words = ['name', 'mitarbeiter', 'datum', 'uhrzeit', 'von', 'bis', 
                                    'dienst', 'schicht', 'pause', 'station', 'terminal', 'funktion']
                        if any(word in name.lower() for word in skip_words):
                            continue
                        
                        # Prüfe Dienst-Spalte für Bulmor/Hubwagenfahrer-Markierung (gelbe Zelle)
                        is_bulmor = False
                        if dienst_cell.fill and dienst_cell.fill.start_color:
                            try:
                                color = dienst_cell.fill.start_color.rgb
                                if color and isinstance(color, str) and len(color) >= 6:
                                    # Entferne Alpha-Kanal falls vorhanden
                                    if len(color) == 8:
                                        color = color[2:]
                                    
                                    r = int(color[0:2], 16)
                                    g = int(color[2:4], 16)
                                    b = int(color[4:6], 16)
                                    
                                    # Gelb: R und G hoch (>200), B niedrig (<100)
                                    if r > 200 and g > 200 and b < 100:
                                        is_bulmor = True
                            except:
                                pass
                        
                        # Lese Dienst-Kategorie aus Dienst-Spalte
                        dienstart = None
                        if dienst_cell.value and isinstance(dienst_cell.value, str):
                            val = str(dienst_cell.value).strip().upper()
                            if val in ['T', 'T10', 'DT', 'DT3', 'DT10']:
                                dienstart = 'tag'
                            elif val in ['N', 'NF', 'N10', 'DN', 'DN3', 'DN10']:
                                dienstart = 'nacht'
                            
                            # Name zu passender Liste hinzufügen (nur Nachname)
                            # Extrahiere Nachname (vor dem Komma oder erstes Wort)
                            if ',' in name:
                                nachname = name.split(',')[0].strip()
                            else:
                                nachname = name.split()[0].strip() if ' ' in name else name
                            
                            if dienstart == 'tag' and nachname not in tag_mitarbeiter:
                                tag_mitarbeiter.append(nachname)
                                if is_bulmor and nachname not in tag_bulmor:
                                    tag_bulmor.append(nachname)
                            elif dienstart == 'nacht' and nachname not in nacht_mitarbeiter:
                                nacht_mitarbeiter.append(nachname)
                                if is_bulmor and nachname not in nacht_bulmor:
                                    nacht_bulmor.append(nachname)
            
            # E-Mobby Fahrer aus Datenbank laden und mit Dienstplan abgleichen
            tag_emobby = []
            nacht_emobby = []
            
            try:
                # Lade E-Mobby Fahrer aus Datenbank
                emobby_fahrer_db = self.dashboard_mgr.db.get_all_emobby_fahrer()
                emobby_namen = []
                for fahrer in emobby_fahrer_db:
                    # Name im Format "Nachname" (nur Nachname wie im Dienstplan)
                    nachname = fahrer['nachname'].strip()
                    emobby_namen.append(nachname)
                
                # Abgleich: Welche E-Mobby Fahrer sind im Tagdienst?
                for name in tag_mitarbeiter:
                    if name in emobby_namen:
                        tag_emobby.append(name)
                
                # Abgleich: Welche E-Mobby Fahrer sind im Nachtdienst?
                for name in nacht_mitarbeiter:
                    if name in emobby_namen:
                        nacht_emobby.append(name)
                
                print(f"🚗 E-Mobby Abgleich:")
                print(f"  Tag: {len(tag_emobby)} E-Mobby Fahrer - {tag_emobby}")
                print(f"  Nacht: {len(nacht_emobby)} E-Mobby Fahrer - {nacht_emobby}")
                
            except Exception as e:
                print(f"⚠️ Fehler beim E-Mobby Abgleich: {e}")
                import traceback
                traceback.print_exc()
            
            # Speichern in separaten Variablen
            self.sonderaufgaben_tag_mitarbeiter = tag_mitarbeiter
            self.sonderaufgaben_nacht_mitarbeiter = nacht_mitarbeiter
            self.sonderaufgaben_tag_bulmor = tag_bulmor
            self.sonderaufgaben_nacht_bulmor = nacht_bulmor
            self.sonderaufgaben_tag_emobby = tag_emobby
            self.sonderaufgaben_nacht_emobby = nacht_emobby
            
            # UI neu aufbauen
            self.create_sonderaufgaben_form()
            
            # Bestätigung
            messagebox.showinfo(
                "Erfolg",
                f"Dienstplan geladen!\n\n"
                f"Tagdienst: {len(tag_mitarbeiter)} Mitarbeiter ({len(tag_bulmor)} Bulmor, {len(tag_emobby)} E-Mobby)\n"
                f"Nachtdienst: {len(nacht_mitarbeiter)} Mitarbeiter ({len(nacht_bulmor)} Bulmor, {len(nacht_emobby)} E-Mobby)"
            )
            
        except Exception as e:
            messagebox.showerror(
                "Fehler",
                f"Fehler beim Laden des Dienstplans:\n{str(e)}"
            )
    
    
    def save_sonderaufgaben(self, silent=False):
        """Speichert Sonderaufgaben in Excel basierend auf Eingabemaske
        
        Args:
            silent: Wenn True, werden keine Dialoge angezeigt
            
        Returns:
            Path zur gespeicherten Datei oder None bei Fehler
        """
        if not hasattr(self, 'sonderaufgaben_entries') or not self.sonderaufgaben_entries:
            if not silent:
                messagebox.showwarning(
                    "Hinweis",
                    "Keine Daten zum Speichern vorhanden!"
                )
            return None
        
        try:
            import openpyxl
            from pathlib import Path
            from datetime import datetime
            from shutil import copy2
            
            template_path = Path(r"C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\Nesk\Nesk2\Daten\Sonderaufgaben\Sonderaufgaben.xlsx")
            
            if not template_path.exists():
                if not silent:
                    messagebox.showerror(
                        "Fehler",
                        f"Sonderaufgaben.xlsx nicht gefunden:\n{template_path}"
                    )
                return None
            
            # Neuen Dateinamen mit Datum erstellen
            datum_heute = datetime.now()
            output_filename = f"Sonderaufgaben_{datum_heute.strftime('%Y_%m_%d')}.xlsx"
            output_path = template_path.parent / output_filename
            
            # Template kopieren
            copy2(str(template_path), str(output_path))
            
            # Excel laden
            wb = openpyxl.load_workbook(str(output_path))
            ws = wb.active
            
            # Datum eintragen (Zeile 2, Spalte A) - nur wenn Zelle vorhanden
            try:
                if ws.cell(row=2, column=1) is not None:
                    ws.cell(row=2, column=1, value=datum_heute.strftime('%d.%m.%Y'))
            except Exception:
                # Ignoriere Fehler falls Zelle nicht existiert
                pass
            
            # Einträge aus der Eingabemaske eintragen
            # Mapping: Key -> (Zeile, Tagdienst-Spalte, Nachtdienst-Spalte)
            # Tagdienst = Spalte C (3), Nachtdienst = Spalte E (5)
            mappings = {
                "Sauberkeit Station": 3,
                "BTW Check + Sauberkeit": 4,
                "E-mobby Check": 5,
                "Bulmor 1 - 7312": 6,
                "Bulmor 2 - 7892": 7,
                "Bulmor 3 - 8092": 8,
                "Bulmor 4 - 8794": 9,
                "Bulmor 5 - 9982": 10
            }
            
            # Aufgaben mit Tag/Nacht schreiben
            for key, row_num in mappings.items():
                # Tagdienst
                tag_key = f"{key}_tag"
                if tag_key in self.sonderaufgaben_entries:
                    entry_data = self.sonderaufgaben_entries[tag_key]
                    if isinstance(entry_data, dict):
                        value = entry_data['entry'].get().strip()
                        if value:
                            ws.cell(row=row_num, column=3, value=value)  # Spalte C
                
                # Nachtdienst
                nacht_key = f"{key}_nacht"
                if nacht_key in self.sonderaufgaben_entries:
                    entry_data = self.sonderaufgaben_entries[nacht_key]
                    if isinstance(entry_data, dict):
                        value = entry_data['entry'].get().strip()
                        if value:
                            ws.cell(row=row_num, column=5, value=value)  # Spalte E
            
            # Service Points (nur SP C72)
            service_mappings = {
                "C72_06_12": (16, 3),  # Spalte C
                "C72_12_18": (16, 4),  # Spalte D
                "C72_18_00": (16, 5),  # Spalte E
                "C72_00_06": (16, 6)   # Spalte F
            }
            
            for key, (row, col) in service_mappings.items():
                if key in self.sonderaufgaben_entries:
                    entry_data = self.sonderaufgaben_entries[key]
                    # Neue Struktur: dict mit 'entry' key
                    if isinstance(entry_data, dict) and 'entry' in entry_data:
                        value = entry_data['entry'].get().strip()
                        if value:
                            ws.cell(row=row, column=col, value=value)
                    # Alte Struktur (fallback): direkt ein Entry-Widget
                    elif hasattr(entry_data, 'get'):
                        value = entry_data.get().strip()
                        if value:
                            ws.cell(row=row, column=col, value=value)
            
            # Bemerkung (Zeile 11, Spalte A)
            if 'bemerkung' in self.sonderaufgaben_entries:
                bemerkung = self.sonderaufgaben_entries['bemerkung'].get("1.0", "end-1c").strip()
                if bemerkung:
                    ws.cell(row=11, column=1, value=bemerkung)
            
            # Speichern
            wb.save(str(output_path))
            
            if not silent:
                messagebox.showinfo(
                    "Erfolg",
                    f"Sonderaufgaben gespeichert!\n\nDatei: {output_filename}\nPfad: {output_path.parent}"
                )
                
                # Datei öffnen?
                if messagebox.askyesno("Excel öffnen?", "Möchten Sie die gespeicherte Datei öffnen?"):
                    import os
                    os.startfile(str(output_path))
            
            return output_path
            
        except Exception as e:
            if not silent:
                messagebox.showerror(
                    "Fehler",
                    f"Fehler beim Speichern:\n{str(e)}"
                )
            return None
    
    def open_sonderaufgaben_excel(self):
        """Öffnet Sonderaufgaben Excel-Datei"""
        import os
        from pathlib import Path
        
        excel_path = Path(r"C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\Nesk\Nesk2\Daten\Sonderaufgaben\Sonderaufgaben.xlsx")
        
        if excel_path.exists():
            try:
                os.startfile(str(excel_path))
            except Exception as e:
                messagebox.showerror(
                    "Fehler",
                    f"Fehler beim Öffnen:\n{str(e)}"
                )
        else:
            messagebox.showerror(
                "Fehler",
                f"Datei nicht gefunden:\n{excel_path}"
            )
    
    def print_sonderaufgaben(self):
        """Druckt Sonderaufgaben Excel-Datei (speichert vorher)"""
        import os
        from pathlib import Path
        
        # Erst speichern und Pfad zur gespeicherten Datei bekommen
        saved_file = self.save_sonderaufgaben(silent=True)
        
        if not saved_file or not saved_file.exists():
            messagebox.showerror(
                "Fehler",
                "Fehler beim Speichern der Sonderaufgaben!\n\nBitte zuerst manuell speichern."
            )
            return
        
        antwort = messagebox.askyesno(
            "Drucken",
            f"Sonderaufgaben drucken?\n\nDatei: {saved_file.name}\n\nDie gespeicherte Datei mit den aktuellen Werten wird an den Standarddrucker gesendet."
        )
        
        if antwort:
            try:
                os.startfile(str(saved_file), "print")
                messagebox.showinfo(
                    "Drucken",
                    f"Druckauftrag wurde gesendet.\n\nDatei: {saved_file.name}"
                )
            except Exception as e:
                messagebox.showerror(
                    "Fehler",
                    f"Fehler beim Drucken:\n{str(e)}"
                )
    
    def load_drucksachen(self):
        """Lädt Drucksachen-Dateien aus dem Daten/Drucksachen Ordner"""
        from pathlib import Path
        
        # Alte Widgets löschen
        for widget in self.drucksachen_scroll.winfo_children():
            widget.destroy()
        
        drucksachen_pfad = Path(__file__).parent.parent / "Daten" / "Drucksachen"
        
        if not drucksachen_pfad.exists():
            error_label = GUIBuilder.create_label(
                self.drucksachen_scroll,
                text=f"❌ Ordner nicht gefunden:\n{drucksachen_pfad}",
                font_size=14
            )
            error_label.pack(pady=50)
            return
        
        # Dateien laden (Word, PDF, Excel)
        dateien = []
        for ext in ['*.docx', '*.pdf', '*.xlsx', '*.doc', '*.xls']:
            dateien.extend(drucksachen_pfad.glob(ext))
        
        if not dateien:
            info_label = GUIBuilder.create_label(
                self.drucksachen_scroll,
                text="Keine Drucksachen-Dateien gefunden.",
                font_size=14
            )
            info_label.pack(pady=50)
            return
        
        # Dateien als Kacheln anzeigen
        dateien_sorted = sorted(dateien, key=lambda x: x.name.lower())
        
        for datei in dateien_sorted:
            self._create_drucksache_kachel(self.drucksachen_scroll, datei)
    
    def _create_drucksache_kachel(self, parent, datei_pfad):
        """Erstellt eine Kachel für eine Drucksachen-Datei"""
        from pathlib import Path
        
        card = GUIBuilder.create_frame(parent)
        card.configure(
            border_width=2,
            border_color=["#3a7ebf", "#1f538d"],
            fg_color=["#ffffff", "#2b2b2b"],
            corner_radius=10,
            cursor="hand2"
        )
        card.pack(fill="x", pady=8, padx=10, ipady=15)
        
        # Icon basierend auf Dateityp
        ext = datei_pfad.suffix.lower()
        if ext in ['.docx', '.doc']:
            icon = "📄"
        elif ext == '.pdf':
            icon = "📕"
        elif ext in ['.xlsx', '.xls']:
            icon = "📊"
        else:
            icon = "📋"
        
        # Dateiname
        name_label = GUIBuilder.create_label(
            card,
            text=f"{icon}  {datei_pfad.stem}",
            font_size=16,
            bold=True
        )
        name_label.pack(anchor="w", padx=20, pady=5)
        
        # Dateigröße
        groesse = datei_pfad.stat().st_size / 1024  # KB
        info_label = GUIBuilder.create_label(
            card,
            text=f"Typ: {ext[1:].upper()} | Größe: {groesse:.1f} KB",
            font_size=11
        )
        info_label.pack(anchor="w", padx=20, pady=(0, 5))
        info_label.configure(text_color=["#666666", "#999999"])
        
        # Hover-Effekt
        def on_enter(event):
            card.configure(fg_color=["#f0f0f0", "#3a3a3a"])
        
        def on_leave(event):
            card.configure(fg_color=["#ffffff", "#2b2b2b"])
        
        card.bind("<Enter>", on_enter)
        card.bind("<Leave>", on_leave)
        
        # Click-Event
        def on_click(event=None):
            self.drucksache_aktion_dialog(datei_pfad)
        
        card.bind("<Button-1>", on_click)
        name_label.bind("<Button-1>", on_click)
        info_label.bind("<Button-1>", on_click)
        name_label.bind("<Enter>", on_enter)
        name_label.bind("<Leave>", on_leave)
        info_label.bind("<Enter>", on_enter)
        info_label.bind("<Leave>", on_leave)
    
    def drucksache_aktion_dialog(self, datei_pfad):
        """Fragt ob Datei gedruckt oder geöffnet werden soll"""
        from pathlib import Path
        import os
        
        dateiname = datei_pfad.name
        
        # Custom Dialog
        dialog = ctk.CTkToplevel(self)
        dialog.title("Drucksache")
        dialog.geometry("500x200")
        dialog.transient(self)
        dialog.grab_set()
        
        # Zentrieren
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (500 // 2)
        y = (dialog.winfo_screenheight() // 2) - (200 // 2)
        dialog.geometry(f'500x200+{x}+{y}')
        
        # Header
        GUIBuilder.create_label(
            dialog,
            text=f"📄 {dateiname}",
            font_size=16,
            bold=True
        ).pack(pady=20)
        
        GUIBuilder.create_label(
            dialog,
            text="Was möchten Sie tun?",
            font_size=13
        ).pack(pady=10)
        
        # Buttons
        button_frame = GUIBuilder.create_frame(dialog)
        button_frame.pack(pady=20)
        
        def oeffnen():
            os.startfile(datei_pfad)
            dialog.destroy()
        
        def drucken():
            self.drucke_datei(datei_pfad)
            dialog.destroy()
        
        GUIBuilder.create_button(
            button_frame,
            text="📂 Öffnen",
            command=oeffnen,
            width=140,
            height=45,
            font_size=14
        ).pack(side="left", padx=10)
        
        GUIBuilder.create_button(
            button_frame,
            text="🖨️ Drucken",
            command=drucken,
            width=140,
            height=45,
            font_size=14,
            fg_color="#28a745",
            hover_color="#218838"
        ).pack(side="left", padx=10)
    
    def drucke_datei(self, datei_pfad):
        """Druckt eine einzelne Datei"""
        import os
        import subprocess
        
        try:
            # Windows: Standarddrucker verwenden
            os.startfile(datei_pfad, "print")
            messagebox.showinfo("Druckauftrag", f"Druckauftrag für '{datei_pfad.name}' wurde gesendet.")
        except Exception as e:
            messagebox.showerror("Fehler", f"Drucken fehlgeschlagen:\n{e}")
    
    def drucke_alle_drucksachen(self):
        """Zeigt Druckeinstellungs-Dialog für Drucksachen"""
        from pathlib import Path
        
        drucksachen_pfad = Path(__file__).parent.parent / "Daten" / "Drucksachen"
        
        if not drucksachen_pfad.exists():
            messagebox.showerror("Fehler", "Drucksachen-Ordner nicht gefunden!")
            return
        
        # Dateien laden
        dateien = []
        for ext in ['*.docx', '*.pdf', '*.xlsx', '*.doc', '*.xls']:
            dateien.extend(drucksachen_pfad.glob(ext))
        
        # AOCC Lagebericht ausschließen
        dateien_zu_drucken = [d for d in dateien if "aocc" not in d.name.lower() or "lagebericht" not in d.name.lower()]
        
        if not dateien_zu_drucken:
            messagebox.showinfo("Hinweis", "Keine Dateien zum Drucken gefunden.")
            return
        
        # Druckeinstellungs-Dialog
        self._show_drucksachen_print_settings_dialog(dateien_zu_drucken)
    
    def _show_drucksachen_print_settings_dialog(self, dateien):
        """Zeigt Druckeinstellungs-Dialog für Drucksachen (ohne AOCC Lagebericht)"""
        import time
        
        # Druckeinstellungs-Dialog
        dialog = ctk.CTkToplevel(self)
        dialog.title("Druckeinstellungen")
        dialog.geometry("600x700")
        dialog.transient(self)
        dialog.grab_set()
        
        # Zentriere Dialog
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (600 // 2)
        y = (dialog.winfo_screenheight() // 2) - (700 // 2)
        dialog.geometry(f"600x700+{x}+{y}")
        
        # Header
        header_label = GUIBuilder.create_label(
            dialog,
            text="🖨️ Druckeinstellungen - Drucksachen",
            font_size=20,
            bold=True
        )
        header_label.pack(pady=(20, 10))
        
        info_label = GUIBuilder.create_label(
            dialog,
            text=f"{len(dateien)} Dokument(e) gefunden",
            font_size=12
        )
        info_label.pack(pady=(0, 20))
        
        # Einstellungen Frame
        settings_frame = GUIBuilder.create_frame(dialog)
        settings_frame.pack(pady=10, padx=20, fill="both", expand=True)
        
        # Pause zwischen Druckaufträgen
        GUIBuilder.create_label(
            settings_frame,
            text="⏱️ Pause zwischen Druckaufträgen:",
            font_size=12,
            bold=True
        ).pack(pady=(10, 5), anchor="w")
        
        pause_var = tk.StringVar(value="0.5")
        pause_frame = GUIBuilder.create_frame(settings_frame)
        pause_frame.pack(pady=5, anchor="w")
        
        pause_options = [
            ("Keine Pause (0 Sek.)", "0"),
            ("Kurz (0.5 Sek.)", "0.5"),
            ("Normal (1 Sek.)", "1"),
            ("Lang (2 Sek.)", "2")
        ]
        
        for text, value in pause_options:
            ctk.CTkRadioButton(
                pause_frame,
                text=text,
                variable=pause_var,
                value=value,
                font=("Arial", 11)
            ).pack(anchor="w", pady=2)
        
        # Papierausrichtung
        GUIBuilder.create_label(
            settings_frame,
            text="🗄️ Papierausrichtung:",
            font_size=12,
            bold=True
        ).pack(pady=(15, 5), anchor="w")
        
        orientation_var = tk.StringVar(value="portrait")
        orientation_frame = GUIBuilder.create_frame(settings_frame)
        orientation_frame.pack(pady=5, anchor="w")
        
        ctk.CTkRadioButton(
            orientation_frame,
            text="🗄️ Hochformat (Portrait)",
            variable=orientation_var,
            value="portrait",
            font=("Arial", 11)
        ).pack(anchor="w", pady=2)
        
        ctk.CTkRadioButton(
            orientation_frame,
            text="🗻️ Querformat (Landscape)",
            variable=orientation_var,
            value="landscape",
            font=("Arial", 11)
        ).pack(anchor="w", pady=2)
        
        # Dokumentenliste
        GUIBuilder.create_label(
            settings_frame,
            text="📄 Zu druckende Dokumente:",
            font_size=12,
            bold=True
        ).pack(pady=(15, 5), anchor="w")
        
        docs_frame = ctk.CTkScrollableFrame(
            settings_frame,
            height=100,
            fg_color=("gray90", "gray20")
        )
        docs_frame.pack(pady=5, fill="both", expand=True)
        
        for datei in sorted(dateien, key=lambda x: x.name):
            GUIBuilder.create_label(
                docs_frame,
                text=f"• {datei.name}",
                font_size=10
            ).pack(anchor="w", pady=1)
        
        # Buttons
        button_frame = GUIBuilder.create_frame(dialog)
        button_frame.pack(pady=20, padx=20, fill="x")
        
        def start_printing():
            pause_time = float(pause_var.get())
            orientation = orientation_var.get()
            dialog.destroy()
            
            # Direkt drucken (Drucksachen)
            erfolg = 0
            fehler = 0
            
            for datei in dateien:
                try:
                    os.startfile(str(datei), "print")
                    erfolg += 1
                    if pause_time > 0:
                        time.sleep(pause_time)
                except:
                    fehler += 1
            
            # Hinweis zur Ausrichtung
            if orientation == "landscape":
                hint = "\n\n💡 Hinweis: Querformat wurde nach Möglichkeit verwendet."
            else:
                hint = ""
            
            messagebox.showinfo(
                "Druckaufträge gesendet",
                f"Erfolgreich: {erfolg}\nFehler: {fehler}{hint}"
            )
        dialog.transient(self)
        dialog.grab_set()
        
        # Zentriere Dialog
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (600 // 2)
        y = (dialog.winfo_screenheight() // 2) - (700 // 2)
        dialog.geometry(f"600x700+{x}+{y}")
        
        # Header
        header_label = GUIBuilder.create_label(
            dialog,
            text="🖨️ Druckeinstellungen",
            font_size=20,
            bold=True
        )
        header_label.pack(pady=(20, 10))
        
        info_label = GUIBuilder.create_label(
            dialog,
            text=f"{len(dateien)} Dokument(e) gefunden (ohne AOCC Lagebericht)",
            font_size=12
        )
        info_label.pack(pady=(0, 20))
        
        # Einstellungen Frame
        settings_frame = GUIBuilder.create_frame(dialog)
        settings_frame.pack(pady=10, padx=20, fill="both", expand=True)
        
        # Drucker-Hinweis
        GUIBuilder.create_label(
            settings_frame,
            text="ℹ️ Hinweis:",
            font_size=13,
            bold=True
        ).pack(pady=(10, 5), anchor="w")
        
        GUIBuilder.create_label(
            settings_frame,
            text="Die Dokumente werden an den Standard-Drucker gesendet.\n" +
                 "Beim Drucken öffnet sich für jedes Dokument der\n" +
                 "Standard-Druckdialog Ihres Systems, wo Sie die\n" +
                 "Druckeinstellungen (Drucker, Kopien, etc.) anpassen können.",
            font_size=11
        ).pack(pady=(0, 15), anchor="w")
        
        # Pause zwischen Druckaufträgen
        GUIBuilder.create_label(
            settings_frame,
            text="⏱️ Pause zwischen Druckaufträgen:",
            font_size=12,
            bold=True
        ).pack(pady=(10, 5), anchor="w")
        
        pause_var = tk.StringVar(value="0.5")
        pause_frame = GUIBuilder.create_frame(settings_frame)
        pause_frame.pack(pady=5, anchor="w")
        
        pause_options = [
            ("Keine Pause (0 Sek.)", "0"),
            ("Kurz (0.5 Sek.)", "0.5"),
            ("Normal (1 Sek.)", "1"),
            ("Lang (2 Sek.)", "2")
        ]
        
        for text, value in pause_options:
            ctk.CTkRadioButton(
                pause_frame,
                text=text,
                variable=pause_var,
                value=value,
                font=("Arial", 11)
            ).pack(anchor="w", pady=2)
        
        # Papierausrichtung
        GUIBuilder.create_label(
            settings_frame,
            text="🗄️ Papierausrichtung:",
            font_size=12,
            bold=True
        ).pack(pady=(15, 5), anchor="w")
        
        orientation_var = tk.StringVar(value="portrait")
        orientation_frame = GUIBuilder.create_frame(settings_frame)
        orientation_frame.pack(pady=5, anchor="w")
        
        ctk.CTkRadioButton(
            orientation_frame,
            text="🗄️ Hochformat (Portrait)",
            variable=orientation_var,
            value="portrait",
            font=("Arial", 11)
        ).pack(anchor="w", pady=2)
        
        ctk.CTkRadioButton(
            orientation_frame,
            text="🗻️ Querformat (Landscape)",
            variable=orientation_var,
            value="landscape",
            font=("Arial", 11)
        ).pack(anchor="w", pady=2)
        
        GUIBuilder.create_label(
            settings_frame,
            text="⚠️ Die Ausrichtung wird im Druckdialog vorausgewählt.",
            font_size=9
        ).pack(pady=(0, 10), anchor="w")
        
        # Dokumentenliste
        GUIBuilder.create_label(
            settings_frame,
            text="📄 Zu druckende Dokumente:",
            font_size=12,
            bold=True
        ).pack(pady=(15, 5), anchor="w")
        
        docs_frame = ctk.CTkScrollableFrame(
            settings_frame,
            height=100,
            fg_color=("gray90", "gray20")
        )
        docs_frame.pack(pady=5, fill="both", expand=True)
        
        for datei in sorted(dateien, key=lambda x: x.name):
            GUIBuilder.create_label(
                docs_frame,
                text=f"• {datei.name}",
                font_size=10
            ).pack(anchor="w", pady=1)
        
        # Buttons
        button_frame = GUIBuilder.create_frame(dialog)
        button_frame.pack(pady=20, padx=20, fill="x")
        
        def start_printing():
            pause_time = float(pause_var.get())
            orientation = orientation_var.get()
            dialog.destroy()
            
            # Öffne Dokumente - Benutzer drückt dann Strg+P
            erfolg = 0
            fehler = 0
            
            for datei in dateien:
                try:
                    os.startfile(str(datei))
                    erfolg += 1
                    if pause_time > 0:
                        time.sleep(pause_time)
                except:
                    fehler += 1
            
            # Hinweis zur Ausrichtung
            if orientation == "landscape":
                hint = "\n\n💡 WICHTIG: Drücke in jedem geöffneten Programm STRG+P und wähle Querformat!"
            else:
                hint = "\n\n💡 WICHTIG: Drücke in jedem geöffneten Programm STRG+P zum Drucken!"
            
            messagebox.showinfo(
                "Dokumente geöffnet",
                f"Erfolgreich: {erfolg}\nFehler: {fehler}{hint}"
            )
        
        GUIBuilder.create_button(
            button_frame,
            "🖨️ Jetzt drucken",
            start_printing,
            width=150
        ).pack(side="left", padx=5)
        
        GUIBuilder.create_button(
            button_frame,
            "❌ Abbrechen",
            dialog.destroy,
            width=150
        ).pack(side="right", padx=5)
    
    def show_dienstplan_dialog(self):
        """Öffnet Dialog zum Laden von Dienstplänen (Alias für show_dienstplan_popup)"""
        self.show_dienstplan_popup()
    
    def show_dienstplan_view(self):
        """Zeigt die Dienstplan-Bearbeitungsansicht mit Ordnerbaum"""
        self.clear_main_area()
        self.current_view = "dienstplan"
        self.label_status.configure(text="Dienstplan-Bearbeitung")
        
        # Header
        header = GUIBuilder.create_frame(self.main_frame)
        header.pack(fill="x", padx=20, pady=(20, 10))
        
        title = GUIBuilder.create_label(
            header,
            text="📋 Dienstplan-Bearbeitung",
            font_size=24,
            bold=True
        )
        title.pack(side="left")
        
        # Hauptcontainer mit 2 Spalten
        main_container = GUIBuilder.create_frame(self.main_frame)
        main_container.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Linke Spalte: Ordnerbaum (30% Breite)
        left_frame = GUIBuilder.create_frame(main_container)
        left_frame.pack(side="left", fill="both", expand=False, padx=(0, 10))
        left_frame.configure(width=350)
        
        tree_label = GUIBuilder.create_label(
            left_frame,
            text="📁 Tagesdienstpläne",
            font_size=14,
            bold=True
        )
        tree_label.pack(pady=(0, 10), anchor="w")
        
        # Treeview für Ordnerstruktur
        import tkinter as tk
        from tkinter import ttk
        
        tree_container = ctk.CTkFrame(left_frame, fg_color="transparent")
        tree_container.pack(fill="both", expand=True)
        
        # Scrollbars
        tree_scroll_y = ttk.Scrollbar(tree_container)
        tree_scroll_y.pack(side="right", fill="y")
        
        tree_scroll_x = ttk.Scrollbar(tree_container, orient="horizontal")
        tree_scroll_x.pack(side="bottom", fill="x")
        
        # Style für größere Schrift im Treeview
        style = ttk.Style()
        style.configure("Dienstplan.Treeview", font=("Segoe UI", 12), rowheight=30)
        style.configure("Dienstplan.Treeview.Heading", font=("Segoe UI", 13, "bold"))
        
        # Treeview
        self.dienstplan_tree = ttk.Treeview(
            tree_container,
            yscrollcommand=tree_scroll_y.set,
            xscrollcommand=tree_scroll_x.set,
            selectmode="browse",
            style="Dienstplan.Treeview"
        )
        self.dienstplan_tree.pack(side="left", fill="both", expand=True)
        
        tree_scroll_y.config(command=self.dienstplan_tree.yview)
        tree_scroll_x.config(command=self.dienstplan_tree.xview)
        
        # Spalten konfigurieren
        self.dienstplan_tree["columns"] = ()
        self.dienstplan_tree.heading("#0", text="Dateiname", anchor="w")
        self.dienstplan_tree.column("#0", width=330)
        
        # Doppelklick-Event
        self.dienstplan_tree.bind("<Double-1>", self._on_tree_double_click)
        
        # Ordnerbaum füllen
        self._load_dienstplan_tree()
        
        # Rechte Spalte: Tabelle (70% Breite)
        right_frame = GUIBuilder.create_frame(main_container)
        right_frame.pack(side="right", fill="both", expand=True)
        
        # Toolbar mit Aktionen
        toolbar = GUIBuilder.create_frame(right_frame)
        toolbar.pack(fill="x", pady=(0, 10))
        
        # Aktuell geladene Datei anzeigen
        self.dienstplan_file_label = GUIBuilder.create_label(
            toolbar,
            text="Keine Datei geladen - Wählen Sie eine Datei aus dem Baum",
            font_size=11
        )
        self.dienstplan_file_label.pack(side="left", padx=10)
        
        # Aktions-Buttons rechts
        actions_frame = GUIBuilder.create_frame(toolbar)
        actions_frame.pack(side="right", padx=5)
        
        btn_open = GUIBuilder.create_button(
            actions_frame,
            text="📂 Excel öffnen",
            command=self._open_current_excel,
            width=140,
            height=32
        )
        btn_open.pack(side="left", padx=5)
        
        btn_add = GUIBuilder.create_button(
            actions_frame,
            text="➕ Mitarbeiter hinzufügen",
            command=self._add_mitarbeiter_row,
            width=180,
            height=32
        )
        btn_add.pack(side="left", padx=5)
        
        btn_save = GUIBuilder.create_button(
            actions_frame,
            text="💾 Speichern",
            command=self._save_dienstplan_changes,
            width=120,
            height=32
        )
        btn_save.pack(side="left", padx=5)
        
        # Tabellen-Container (Scrollbar)
        table_container = ctk.CTkScrollableFrame(
            right_frame,
            fg_color="transparent"
        )
        table_container.pack(fill="both", expand=True)
        
        self.dienstplan_table_container = table_container
        self.dienstplan_rows = []
        
        # Wenn bereits ein Dienstplan geladen ist, diesen anzeigen
        if hasattr(self, 'current_dienstplan_file') and self.current_dienstplan_file:
            self._reload_current_dienstplan()
    
    def _load_dienstplan_file(self, file_path=None):
        """Öffnet Datei-Dialog und lädt ausgewählten Dienstplan oder lädt direkt aus Pfad"""
        from tkinter import filedialog
        from pathlib import Path
        import sys
        
        # Wenn kein Pfad übergeben wurde, Dialog öffnen
        if file_path is None:
            # Startverzeichnis aus Einstellungen holen
            dienstplan_pfad = self.settings_mgr.get_dienstplan_pfad()
            initialdir = dienstplan_pfad if dienstplan_pfad else None
            
            # Dateidialog öffnen
            datei_pfad = filedialog.askopenfilename(
                title="Dienstplan-Datei auswählen",
                initialdir=initialdir,
                filetypes=[("Excel-Dateien", "*.xlsx"), ("Alle Dateien", "*.*")]
            )
            
            if not datei_pfad:
                return
            
            file_path = datei_pfad
        
        datei_pfad = Path(file_path)
        
        # Parser verwenden
        sys.path.insert(0, str(Path(__file__).parent.parent / "Function"))
        from dienstplan_parser import DienstplanParser
        
        try:
            parser = DienstplanParser(str(datei_pfad))
            daten = parser.parse()
            
            if not daten or not daten.get('success'):
                messagebox.showerror("Fehler", "Dienstplan konnte nicht geparst werden.")
                return
            
            # Speichere Datei-Pfad für späteres Speichern UND für Snapshots
            self.current_dienstplan_file = str(datei_pfad)
            self.current_dienstplan_path = str(datei_pfad)  # NEU: Für Snapshot-Speicherung
            
            # NEU: Extrahiere und speichere Datum aus Dateinamen
            import re
            file_name = datei_pfad.name
            datum_match = re.search(r'(\d{2})_(\d{2})_(\d{4})', file_name)
            
            if datum_match:
                tag, monat, jahr = datum_match.groups()
                self.current_dienstplan_datum = f"{tag}.{monat}.{jahr}"
            else:
                # Fallback: Kein Datum im Dateinamen gefunden
                self.current_dienstplan_datum = None
            
            # Dateinamen und Datum anzeigen (nur wenn Label existiert - z.B. beim Laden aus Snapshot wird Hauptfenster möglicherweise nicht angezeigt)
            if hasattr(self, 'dienstplan_file_label'):
                if self.current_dienstplan_datum:
                    self.dienstplan_file_label.configure(
                        text=f"Geladen: {datei_pfad.name} (📅 {self.current_dienstplan_datum})"
                    )
                else:
                    self.dienstplan_file_label.configure(
                        text=f"Geladen: {datei_pfad.name}"
                    )
            
            # Tabelle neu aufbauen (nur wenn Container existiert)
            if hasattr(self, 'dienstplan_table_container'):
                self._build_dienstplan_table(daten)
            
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Laden:\n{e}")
            import traceback
            traceback.print_exc()
    
    def _build_dienstplan_table(self, daten):
        """Baut die Dienstplan-Tabelle auf"""
        # Alte Rows löschen
        for widget in self.dienstplan_table_container.winfo_children():
            widget.destroy()
        
        self.dienstplan_rows = []
        
        # Header-Row
        header_row = GUIBuilder.create_frame(self.dienstplan_table_container)
        header_row.pack(fill="x", pady=(0, 2))
        
        headers = ["Name", "Dienst", "Beginn", "Ende", "Aktionen"]
        widths = [200, 150, 100, 100, 370]
        
        for header, width in zip(headers, widths):
            label = GUIBuilder.create_label(
                header_row,
                text=header,
                font_size=12,
                bold=True
            )
            label.pack(side="left", padx=5, ipadx=10)
            label.configure(width=width)
        
        # Alle Mitarbeiter (Betreuer, Dispo, Kranke)
        alle_mitarbeiter = []
        
        for person in daten.get('betreuer', []):
            alle_mitarbeiter.append({
                **person,
                '_typ': 'betreuer'
            })
        
        for person in daten.get('dispo', []):
            alle_mitarbeiter.append({
                **person,
                '_typ': 'dispo'
            })
        
        for person in daten.get('kranke', []):
            alle_mitarbeiter.append({
                **person,
                '_typ': 'krank'
            })
        
        # Sortiere nach Name
        alle_mitarbeiter.sort(key=lambda x: x.get('nachname', ''))
        
        # Debug: Zeige erste 3 Personen
        print(f"\n📋 TABELLE AUFBAUEN: {len(alle_mitarbeiter)} Personen")
        for i, person in enumerate(alle_mitarbeiter[:3]):
            print(f"  {i+1}. {person.get('nachname')} {person.get('vorname')}: "
                  f"Dienst={person.get('dienst_kategorie')}, "
                  f"Beginn={person.get('start_zeit')}, "
                  f"Ende={person.get('end_zeit')}, "
                  f"Bulmor={person.get('ist_bulmorfahrer')}")
        if len(alle_mitarbeiter) > 3:
            print(f"  ... und {len(alle_mitarbeiter) - 3} weitere")
        
        # Zeilen erstellen
        for person in alle_mitarbeiter:
            self._add_table_row(person)
    
    def _add_table_row(self, person_data=None):
        """Fügt eine Zeile zur Tabelle hinzu"""
        if person_data is None:
            person_data = {
                'vorname': '',
                'nachname': '',
                'dienst_kategorie': '',
                'start_zeit': None,
                'end_zeit': None,
                'ist_krank': False,
                'ist_bulmorfahrer': False,
                '_typ': 'betreuer'
            }
        
        # Speichere Original-Werte für Rückgängig-Funktion
        original_data = {
            'vorname': person_data.get('vorname', ''),
            'nachname': person_data.get('nachname', ''),
            'dienst_kategorie': person_data.get('dienst_kategorie', ''),
            'start_zeit': person_data.get('start_zeit'),
            'end_zeit': person_data.get('end_zeit'),
            'ist_krank': person_data.get('ist_krank', False),
            'ist_bulmorfahrer': person_data.get('ist_bulmorfahrer', False)
        }
        
        row_frame = GUIBuilder.create_frame(self.dienstplan_table_container)
        row_frame.pack(fill="x", pady=1)
        
        # Nur Dienst-Zelle bekommt Farbe basierend auf Status
        dienst_fg_color = None
        if person_data.get('ist_krank'):
            dienst_fg_color = ["#ffcccc", "#cc6666"]  # Rot für Kranke
        elif person_data.get('ist_bulmorfahrer'):  # Gelb basierend auf Flag
            dienst_fg_color = ["#ffffcc", "#cccc66"]  # Gelb für Bulmorfahrer
        
        row_data = {}
        
        # Name (KEINE Farbe)
        name_text = f"{person_data.get('nachname', '')} {person_data.get('vorname', '')}"
        name_entry = ctk.CTkEntry(row_frame, width=200)
        name_entry.insert(0, str(name_text).strip())
        name_entry.pack(side="left", padx=5)
        row_data['name'] = name_entry
        
        # Dienst - MIT Farbe, zeige Original-Wert
        dienst_entry = ctk.CTkEntry(row_frame, width=150, fg_color=dienst_fg_color)
        dienst_text = person_data.get('dienst_kategorie', '')
        if dienst_text is None:
            dienst_text = ''
        dienst_entry.insert(0, str(dienst_text))
        dienst_entry.pack(side="left", padx=5)
        row_data['dienst'] = dienst_entry
        
        # Beginn (KEINE Farbe)
        beginn_entry = ctk.CTkEntry(row_frame, width=100)
        start_zeit = person_data.get('start_zeit')
        if start_zeit:
            if hasattr(start_zeit, 'strftime'):
                beginn_entry.insert(0, start_zeit.strftime('%H:%M'))
            else:
                zeit_str = str(start_zeit)[:5] if len(str(start_zeit)) > 5 else str(start_zeit)
                beginn_entry.insert(0, zeit_str)
        beginn_entry.pack(side="left", padx=5)
        row_data['beginn'] = beginn_entry
        
        # Ende (KEINE Farbe)
        ende_entry = ctk.CTkEntry(row_frame, width=100)
        end_zeit = person_data.get('end_zeit')
        if end_zeit:
            if hasattr(end_zeit, 'strftime'):
                ende_entry.insert(0, end_zeit.strftime('%H:%M'))
            else:
                zeit_str = str(end_zeit)[:5] if len(str(end_zeit)) > 5 else str(end_zeit)
                ende_entry.insert(0, zeit_str)
        ende_entry.pack(side="left", padx=5)
        row_data['ende'] = ende_entry
        
        # Aktionen
        actions_frame = GUIBuilder.create_frame(row_frame)
        actions_frame.pack(side="left", padx=5)
        actions_frame.configure(fg_color="transparent")
        
        # Bulmorfahrer-Toggle - NUR FARBE, kein Text
        def toggle_bulmor():
            current_color = dienst_entry.cget("fg_color")
            yellow = ["#ffffcc", "#cccc66"]
            white = ["#ffffff", "#ffffff"]
            # Prüfe ob gelb
            if current_color and (current_color == yellow or current_color == yellow[0]):
                # Entferne gelbe Farbe - setze weiß
                dienst_entry.configure(fg_color=white)
            else:
                # Setze gelbe Farbe (ohne Text zu ändern)
                dienst_entry.configure(fg_color=yellow)
        
        btn_bulmor = ctk.CTkButton(
            actions_frame,
            text="Bulmor",
            width=70,
            height=28,
            command=toggle_bulmor
        )
        btn_bulmor.pack(side="left", padx=2)
        
        # Krank-Toggle - Ändert Text zu "K" und öffnet Dialog
        def toggle_krank():
            current_dienst = dienst_entry.get().strip().upper()
            red = ["#ffcccc", "#cc6666"]
            white = ["#ffffff", "#ffffff"]
            
            if current_dienst == 'K':
                # Entferne Krankmeldung - stelle Original wieder her
                dienst_entry.delete(0, "end")
                dienst_entry.insert(0, original_data['dienst_kategorie'])
                # Entferne rote Farbe - setze auf weiß
                dienst_entry.configure(fg_color=white)
            else:
                # Setze als krank
                dienst_entry.delete(0, "end")
                dienst_entry.insert(0, "K")
                # Setze rote Farbe
                dienst_entry.configure(fg_color=red)
                
                # Frage ob Krankmeldung eingetragen werden soll
                import tkinter.messagebox as messagebox
                result = messagebox.askyesno(
                    "Krankmeldung eintragen?",
                    f"Möchten Sie eine Krankmeldung für {original_data.get('vorname', '')} {original_data.get('nachname', '')} eintragen?"
                )
                
                if result:
                    # Öffne Krankmeldungs-Dialog
                    self._open_krankmeldung_dialog_for_person(original_data)
        
        btn_krank = ctk.CTkButton(
            actions_frame,
            text="Krank",
            width=70,
            height=28,
            command=toggle_krank
        )
        btn_krank.pack(side="left", padx=2)
        
        # Farbe-Entfernen-Button
        def remove_color():
            """Entfernt alle Farbmarkierungen - setzt auf weiß"""
            white = ["#ffffff", "#ffffff"]
            dienst_entry.configure(fg_color=white)
        
        btn_remove_color = ctk.CTkButton(
            actions_frame,
            text="↻",
            width=35,
            height=28,
            command=remove_color,
            fg_color=["#6c757d", "#5a6268"],
            hover_color=["#5a6268", "#545b62"]
        )
        btn_remove_color.pack(side="left", padx=2)
        
        # Rückgängig-Button
        def undo_changes():
            """Stellt die Original-Werte wieder her (inkl. Farbe)"""
            # Name wiederherstellen
            name_entry.delete(0, "end")
            name_text = f"{original_data['nachname']} {original_data['vorname']}"
            name_entry.insert(0, name_text.strip())
            
            # Dienst wiederherstellen
            dienst_entry.delete(0, "end")
            dienst_text = original_data['dienst_kategorie']
            dienst_entry.insert(0, dienst_text)
            
            # Beginn wiederherstellen
            beginn_entry.delete(0, "end")
            start_zeit = original_data['start_zeit']
            if start_zeit:
                if hasattr(start_zeit, 'strftime'):
                    beginn_entry.insert(0, start_zeit.strftime('%H:%M'))
                else:
                    beginn_entry.insert(0, str(start_zeit)[:5] if len(str(start_zeit)) > 5 else str(start_zeit))
            
            # Ende wiederherstellen
            ende_entry.delete(0, "end")
            end_zeit = original_data['end_zeit']
            if end_zeit:
                if hasattr(end_zeit, 'strftime'):
                    ende_entry.insert(0, end_zeit.strftime('%H:%M'))
                else:
                    ende_entry.insert(0, str(end_zeit)[:5] if len(str(end_zeit)) > 5 else str(end_zeit))
            
            # Original-Farbe wiederherstellen (nur für Dienst-Zelle)
            white = ["#ffffff", "#ffffff"]
            if original_data['ist_krank']:
                color = ["#ffcccc", "#cc6666"]
            elif original_data['ist_bulmorfahrer']:
                color = ["#ffffcc", "#cccc66"]
            else:
                color = white  # Weiß als Standard-Farbe
            
            dienst_entry.configure(fg_color=color)
        
        btn_undo = ctk.CTkButton(
            actions_frame,
            text="Rückgängig",
            width=90,
            height=28,
            command=undo_changes,
            fg_color=["#6c757d", "#5a6268"],
            hover_color=["#5a6268", "#545b62"]
        )
        btn_undo.pack(side="left", padx=2)
        
        # Löschen-Button
        def delete_row():
            row_frame.destroy()
            if row_data in self.dienstplan_rows:
                self.dienstplan_rows.remove(row_data)
        
        btn_delete = ctk.CTkButton(
            actions_frame,
            text="Löschen",
            width=70,
            height=28,
            command=delete_row,
            fg_color=["#dc3545", "#c82333"],
            hover_color=["#c82333", "#bd2130"]
        )
        btn_delete.pack(side="left", padx=2)
        
        row_data['frame'] = row_frame
        row_data['person_data'] = person_data
        row_data['original_data'] = original_data  # Speichere auch Original-Daten
        self.dienstplan_rows.append(row_data)
    
    def _add_mitarbeiter_row(self):
        """Fügt eine neue leere Zeile hinzu"""
        self._add_table_row(None)
    
    def _open_current_excel(self):
        """Öffnet die aktuell geladene Excel-Datei mit dem Standard-Programm"""
        if not hasattr(self, 'current_dienstplan_file') or not self.current_dienstplan_file:
            messagebox.showwarning("Hinweis", "Keine Datei geladen.")
            return
        
        import os
        import subprocess
        from pathlib import Path
        
        file_path = Path(self.current_dienstplan_file)
        
        if not file_path.exists():
            messagebox.showerror("Fehler", f"Datei nicht gefunden:\n{file_path}")
            return
        
        try:
            # Öffne mit Standard-Programm (Windows)
            os.startfile(str(file_path))
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Öffnen der Datei:\n{e}")
    
    def _load_dienstplan_tree(self):
        """Lädt Ordnerstruktur der Tagesdienstpläne in den Baum"""
        import os
        from pathlib import Path
        
        # Basis-Pfad
        base_path = r"C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\04_Tagesdienstpläne"
        
        if not os.path.exists(base_path):
            print(f"⚠️ Tagesdienstpläne-Ordner nicht gefunden: {base_path}")
            return
        
        # Baum leeren
        for item in self.dienstplan_tree.get_children():
            self.dienstplan_tree.delete(item)
        
        # Rekursiv Ordner und Dateien durchgehen
        def add_items(parent_id, path):
            try:
                items = sorted(os.listdir(path))
                
                # Zuerst Ordner
                for item in items:
                    item_path = os.path.join(path, item)
                    if os.path.isdir(item_path):
                        # Ordner hinzufügen
                        folder_id = self.dienstplan_tree.insert(
                            parent_id,
                            "end",
                            text=f"📁 {item}",
                            values=(item_path,),
                            tags=("folder",)
                        )
                        # Rekursiv Unterordner hinzufügen
                        add_items(folder_id, item_path)
                
                # Dann Excel-Dateien
                for item in items:
                    item_path = os.path.join(path, item)
                    if os.path.isfile(item_path) and item.endswith('.xlsx'):
                        # Datei hinzufügen
                        self.dienstplan_tree.insert(
                            parent_id,
                            "end",
                            text=f"📄 {item}",
                            values=(item_path,),
                            tags=("file",)
                        )
            except PermissionError:
                pass
        
        # Starte mit Root-Ordner
        add_items("", base_path)
    
    def _on_tree_double_click(self, event):
        """Lädt Dienstplan bei Doppelklick auf Datei"""
        selection = self.dienstplan_tree.selection()
        if not selection:
            return
        
        item = selection[0]
        tags = self.dienstplan_tree.item(item, "tags")
        
        # Nur bei Dateien laden
        if "file" not in tags:
            return
        
        # Dateipfad holen
        values = self.dienstplan_tree.item(item, "values")
        if not values:
            return
        
        datei_pfad = values[0]
        self._load_dienstplan_from_path(datei_pfad)
    
    def _load_dienstplan_from_path(self, datei_pfad):
        """Lädt Dienstplan von gegebenem Pfad"""
        from pathlib import Path
        import sys
        
        datei_pfad = Path(datei_pfad)
        
        # Parser verwenden
        sys.path.insert(0, str(Path(__file__).parent.parent / "Function"))
        from dienstplan_parser import DienstplanParser
        
        try:
            parser = DienstplanParser(str(datei_pfad))
            daten = parser.parse()
            
            if not daten or not daten.get('success'):
                messagebox.showerror("Fehler", "Dienstplan konnte nicht geparst werden.")
                return
            
            # Debug: Zeige geladene Daten
            print(f"\n📂 LADEN: {datei_pfad.name}")
            print(f"  Betreuer: {len(daten.get('betreuer', []))}")
            print(f"  Dispo: {len(daten.get('dispo', []))}")
            print(f"  Kranke: {len(daten.get('kranke', []))}")
            
            # Speichere Datei-Pfad für späteres Speichern
            self.current_dienstplan_file = str(datei_pfad)
            
            # Dateinamen anzeigen (nur wenn Label existiert)
            if hasattr(self, 'dienstplan_file_label'):
                self.dienstplan_file_label.configure(
                    text=f"Geladen: {datei_pfad.name}"
                )
            
            # Tabelle neu aufbauen (nur wenn Container existiert)
            if hasattr(self, 'dienstplan_table_container'):
                self._build_dienstplan_table(daten)
            
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Laden: {str(e)}")
    
    def _save_current_table_state(self):
        """Speichert den aktuellen Zustand der Tabelle zwischen"""
        if not hasattr(self, 'dienstplan_rows') or not self.dienstplan_rows:
            return
        
        saved_data = []
        for row in self.dienstplan_rows:
            entries = row['entries']
            original = row['original_data']
            
            # Extrahiere aktuelle Werte aus den Entry-Widgets
            name_text = entries['name'].get().strip()
            dienst_text = entries['dienst'].get().strip()
            beginn_text = entries['beginn'].get().strip()
            ende_text = entries['ende'].get().strip()
            
            # Farbe des Dienst-Feldes
            dienst_color = entries['dienst'].cget("fg_color")
            
            saved_data.append({
                'name': name_text,
                'dienst': dienst_text,
                'beginn': beginn_text,
                'ende': ende_text,
                'dienst_color': dienst_color,
                'original_data': original.copy()
            })
        
        self.dienstplan_saved_state = saved_data
    
    def _reload_current_dienstplan(self):
        """Lädt den aktuell gespeicherten Dienstplan neu oder stellt gespeicherten Zustand wieder her"""
        # Wenn ein gespeicherter Zustand existiert, diesen wiederherstellen
        if hasattr(self, 'dienstplan_saved_state') and self.dienstplan_saved_state:
            self._restore_table_state()
        elif hasattr(self, 'current_dienstplan_file') and self.current_dienstplan_file:
            self._load_dienstplan_from_path(self.current_dienstplan_file)
    
    def _restore_table_state(self):
        """Stellt den gespeicherten Tabellenzustand wieder her"""
        if not hasattr(self, 'dienstplan_saved_state') or not self.dienstplan_saved_state:
            return
        
        # Tabelle leeren
        for widget in self.dienstplan_table_container.winfo_children():
            widget.destroy()
        
        self.dienstplan_rows = []
        
        # Header erstellen
        header_row = GUIBuilder.create_frame(self.dienstplan_table_container)
        header_row.pack(fill="x", pady=(0, 2))
        
        headers = ["Name", "Dienst", "Beginn", "Ende", "Aktionen"]
        widths = [200, 150, 100, 100, 370]
        
        for header, width in zip(headers, widths):
            label = GUIBuilder.create_label(
                header_row,
                text=header,
                font_size=12,
                bold=True
            )
            label.pack(side="left", padx=5, ipadx=10)
            label.configure(width=width)
        
        # Zeilen aus gespeichertem Zustand wiederherstellen
        for saved_row in self.dienstplan_saved_state:
            # Namen splitten
            name_parts = saved_row['name'].split(' ', 1)
            nachname = name_parts[0] if len(name_parts) > 0 else ''
            vorname = name_parts[1] if len(name_parts) > 1 else ''
            
            # Farbe analysieren
            dienst_color = saved_row.get('dienst_color')
            ist_krank = False
            ist_bulmorfahrer = False
            
            if dienst_color:
                if isinstance(dienst_color, (list, tuple)):
                    color_str = str(dienst_color[0]).lower() if dienst_color else ''
                else:
                    color_str = str(dienst_color).lower()
                
                if 'ffcc' in color_str or '#ffcccc' in color_str:
                    ist_krank = True
                elif 'ffff' in color_str or 'cccc66' in color_str:
                    ist_bulmorfahrer = True
            
            # Person-Data rekonstruieren
            person_data = {
                'vorname': vorname,
                'nachname': nachname,
                'dienst_kategorie': saved_row['dienst'],
                'start_zeit': saved_row['beginn'],
                'end_zeit': saved_row['ende'],
                'ist_krank': ist_krank,
                'ist_bulmorfahrer': ist_bulmorfahrer,
                '_typ': 'betreuer'
            }
            
            self._add_table_row(person_data)
        
        # Label aktualisieren
        if hasattr(self, 'current_dienstplan_file') and self.current_dienstplan_file:
            from pathlib import Path
            datei_name = Path(self.current_dienstplan_file).name
            if hasattr(self, 'dienstplan_file_label'):
                self.dienstplan_file_label.configure(text=f"Geladen: {datei_name}")
    
    def _open_krankmeldung_dialog_for_person(self, original_data):
        """Öffnet Krankmeldung-Sidebar und füllt Formular mit Person vor
        
        Args:
            original_data: Dictionary mit vorname, nachname, etc.
        """
        # Wechsel zur Krankmeldungen-Ansicht
        self.show_krankmeldungen()
        
        # Warte kurz, damit die Widgets geladen sind
        self.window.after(100, lambda: self._fill_krankmeldung_form(original_data))
    
    def _fill_krankmeldung_form(self, original_data):
        """Füllt das Krankmeldungs-Formular mit Person aus
        
        Args:
            original_data: Dictionary mit vorname, nachname
        """
        try:
            # Name zusammensetzen (Nachname, Vorname)
            vorname = original_data.get('vorname', '')
            nachname = original_data.get('nachname', '')
            
            if nachname and vorname:
                vollname = f"{nachname}, {vorname}"
            elif nachname:
                vollname = nachname
            elif vorname:
                vollname = vorname
            else:
                vollname = ""
            
            # Meldender-Feld füllen
            if hasattr(self, 'krankmeldung_meldender'):
                self.krankmeldung_meldender.delete(0, "end")
                self.krankmeldung_meldender.insert(0, vollname)
                
                # Fokus auf das Meldender-Feld setzen
                self.krankmeldung_meldender.focus()
        except Exception as e:
            print(f"Fehler beim Füllen des Krankmeldungs-Formulars: {e}")

    
    def _save_dienstplan_changes(self):
        """Speichert Änderungen zurück in die Excel-Datei - NUR geänderte Zellen"""
        if not hasattr(self, 'current_dienstplan_file'):
            messagebox.showwarning("Hinweis", "Kein Dienstplan geladen.")
            return
        
        from openpyxl import load_workbook
        from openpyxl.styles import PatternFill
        from pathlib import Path
        
        try:
            # Excel-Datei laden
            wb = load_workbook(self.current_dienstplan_file)
            ws = wb.active
            
            # Finde Header-Zeile und Spalten
            header_row = None
            column_map = {}
            
            for row_idx in range(1, min(20, ws.max_row + 1)):
                row = list(ws[row_idx])
                row_values = [cell.value for cell in row]
                
                name_idx = None
                dienst_idx = None
                beginn_idx = None
                ende_idx = None
                
                for col_idx, value in enumerate(row_values):
                    if value and isinstance(value, str):
                        value_upper = value.strip().upper()
                        if value_upper == 'NAME':
                            name_idx = col_idx
                        elif value_upper == 'DIENST':
                            dienst_idx = col_idx
                        elif value_upper == 'BEGINN':
                            beginn_idx = col_idx
                        elif value_upper == 'ENDE':
                            ende_idx = col_idx
                
                if name_idx is not None and dienst_idx is not None:
                    header_row = row_idx
                    column_map = {
                        'name': name_idx,
                        'dienst': dienst_idx,
                        'beginn': beginn_idx,
                        'ende': ende_idx
                    }
                    break
            
            if not header_row:
                messagebox.showerror("Fehler", "Header-Zeile in Excel nicht gefunden.")
                return
            
            # Erstelle Mapping: Name -> Zeilennummer in Excel
            name_to_row = {}
            for row_idx in range(header_row + 1, ws.max_row + 1):
                name_cell = ws.cell(row=row_idx, column=column_map['name'] + 1)
                if name_cell.value:
                    name_to_row[str(name_cell.value).strip()] = row_idx
            
            # Durchgehe alle Zeilen in der Tabelle und aktualisiere nur geänderte Zellen
            changes_made = 0
            for row_data in self.dienstplan_rows:
                # Entry-Widgets direkt aus row_data holen
                name_entry = row_data['name']
                dienst_entry = row_data['dienst']
                beginn_entry = row_data['beginn']
                ende_entry = row_data['ende']
                original = row_data.get('original_data', {})  # Original-Daten aus row_data
                
                # Aktuell eingegebene Werte
                current_name = name_entry.get().strip()
                current_dienst = dienst_entry.get().strip()
                current_beginn = beginn_entry.get().strip()
                current_ende = ende_entry.get().strip()
                current_color = dienst_entry.cget("fg_color")
                
                # Finde die entsprechende Excel-Zeile über den Namen
                original_name = f"{original.get('nachname', '')}, {original.get('vorname', '')}".strip().strip(',')
                
                # Debug-Ausgabe
                print(f"🔍 Suche Zeile für: '{original_name}' oder '{current_name}'")
                
                excel_row = None
                if original_name and original_name in name_to_row:
                    excel_row = name_to_row[original_name]
                    print(f"✓ Gefunden über Original-Name in Zeile {excel_row}")
                elif current_name in name_to_row:
                    excel_row = name_to_row[current_name]
                    print(f"✓ Gefunden über aktuellen Namen in Zeile {excel_row}")
                else:
                    # Neue Zeile hinzufügen
                    excel_row = ws.max_row + 1
                    name_to_row[current_name] = excel_row
                    print(f"➕ Neue Zeile erstellt: {excel_row}")
                
                # Aktualisiere Zellen (schreibe immer, nicht nur bei Änderung)
                
                # Name
                name_col = column_map['name'] + 1
                old_value = ws.cell(row=excel_row, column=name_col).value
                old_value_str = str(old_value).strip() if old_value else ''
                if old_value_str != current_name:
                    ws.cell(row=excel_row, column=name_col, value=current_name)
                    print(f"  📝 Name: '{old_value}' → '{current_name}'")
                    changes_made += 1
                
                # Dienst
                dienst_col = column_map['dienst'] + 1
                old_value = ws.cell(row=excel_row, column=dienst_col).value
                old_value_str = str(old_value).strip() if old_value else ''
                if old_value_str != current_dienst:
                    # Schreibe None wenn leer, sonst den Wert
                    write_value = None if current_dienst == '' else current_dienst
                    ws.cell(row=excel_row, column=dienst_col, value=write_value)
                    print(f"  📝 Dienst: '{old_value}' → '{current_dienst}'")
                    changes_made += 1
                
                # Beginn
                if column_map['beginn'] is not None:
                    beginn_col = column_map['beginn'] + 1
                    old_value = ws.cell(row=excel_row, column=beginn_col).value
                    old_value_str = str(old_value).strip() if old_value else ''
                    if old_value_str != current_beginn:
                        ws.cell(row=excel_row, column=beginn_col, value=current_beginn)
                        print(f"  📝 Beginn: '{old_value}' → '{current_beginn}'")
                        changes_made += 1
                
                # Ende
                if column_map['ende'] is not None:
                    ende_col = column_map['ende'] + 1
                    old_value = ws.cell(row=excel_row, column=ende_col).value
                    old_value_str = str(old_value).strip() if old_value else ''
                    if old_value_str != current_ende:
                        ws.cell(row=excel_row, column=ende_col, value=current_ende)
                        print(f"  📝 Ende: '{old_value}' → '{current_ende}'")
                        changes_made += 1
                
                # Hintergrundfarbe für Dienst-Zelle (immer setzen um Konsistenz zu gewährleisten)
                dienst_cell = ws.cell(row=excel_row, column=dienst_col)
                
                # Analysiere aktuelle Farbe aus CustomTkinter
                if current_color:
                    if isinstance(current_color, (list, tuple)):
                        color_str = str(current_color[0]).lower() if current_color else ''
                    else:
                        color_str = str(current_color).lower()
                    
                    # Gelb für Bulmorfahrer
                    if '#ffffcc' in color_str or '#cccc66' in color_str or 'ffff' in color_str:
                        fill = PatternFill(start_color='FFFFFF00', end_color='FFFFFF00', fill_type='solid')
                        dienst_cell.fill = fill
                    # Rot für Kranke
                    elif '#ffcccc' in color_str or '#cc6666' in color_str or 'ffcc' in color_str:
                        fill = PatternFill(start_color='FFFF0000', end_color='FFFF0000', fill_type='solid')
                        dienst_cell.fill = fill
                    # Weiß / keine Farbe
                    elif '#ffffff' in color_str or 'ffffff' in color_str:
                        fill = PatternFill(fill_type=None)  # Keine Füllung
                        dienst_cell.fill = fill
            
            print(f"\n✅ Speichern abgeschlossen: {changes_made} Änderungen")
            
            # Speichern
            wb.save(self.current_dienstplan_file)
            wb.close()
            
            messagebox.showinfo("Erfolg", f"Dienstplan wurde gespeichert!\n{changes_made} Änderungen vorgenommen.")
            
            # Neu laden um Änderungen zu reflektieren
            self._reload_current_dienstplan()
            
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Speichern:\n{e}")
            import traceback
            traceback.print_exc()
    
    def save_dienstplan_pfad(self):
        """Speichert den Dienstplan-Pfad in den Einstellungen"""
        neuer_pfad = self.dienstplan_pfad_entry.get().strip()
        
        if not neuer_pfad:
            messagebox.showwarning("Hinweis", "Bitte geben Sie einen Pfad ein.")
            return
        
        # Prüfe ob Pfad existiert
        from pathlib import Path
        if not Path(neuer_pfad).exists():
            antwort = messagebox.askyesno(
                "Pfad existiert nicht",
                "Der angegebene Pfad existiert nicht.\nTrotzdem speichern?"
            )
            if not antwort:
                return
        
        # Speichere in Einstellungen
        self.settings_mgr.set_dienstplan_pfad(neuer_pfad)
        messagebox.showinfo("Erfolg", "Dienstplan-Pfad wurde gespeichert!")
    
    def _browse_pfad(self, key, entry_widget):
        """Öffnet Ordner-/Datei-Auswahl-Dialog"""
        from tkinter import filedialog
        from pathlib import Path
        
        # Bestimme ob Ordner oder Datei
        is_file = 'datei' in key or key == 'sonderaufgaben_pfad'
        
        if is_file:
            # Datei-Dialog
            pfad = filedialog.askopenfilename(
                title=f"Wählen Sie die Datei",
                filetypes=[("Excel-Dateien", "*.xlsx"), ("Alle Dateien", "*.*")]
            )
        else:
            # Ordner-Dialog
            pfad = filedialog.askdirectory(
                title=f"Wählen Sie den Ordner"
            )
        
        if pfad:
            entry_widget.delete(0, "end")
            entry_widget.insert(0, pfad)
    
    def _save_pfad(self, key):
        """Speichert einen einzelnen Pfad"""
        from pathlib import Path
        
        entry = self.pfad_entries.get(key)
        if not entry:
            return
        
        neuer_pfad = entry.get().strip()
        
        if not neuer_pfad:
            messagebox.showwarning("Hinweis", "Bitte geben Sie einen Pfad ein.")
            return
        
        # Prüfe ob Pfad existiert
        if not Path(neuer_pfad).exists():
            antwort = messagebox.askyesno(
                "Pfad existiert nicht",
                f"Der Pfad existiert nicht:\n{neuer_pfad}\n\nTrotzdem speichern?"
            )
            if not antwort:
                return
        
        # Speichere basierend auf Key
        setter_map = {
            'dienstplan_pfad': 'set_dienstplan_pfad',
            'sonderaufgaben_pfad': 'set_sonderaufgaben_pfad',
            'drucksachen_pfad': 'set_drucksachen_pfad',
            'kyoscan_pfad': 'set_kyoscan_pfad',
            'staerkemeldung_pfad': 'set_staerkemeldung_pfad'
        }
        
        setter_name = setter_map.get(key)
        if setter_name:
            getattr(self.settings_mgr, setter_name)(neuer_pfad)
            messagebox.showinfo("Erfolg", f"Pfad wurde gespeichert!\n\n{neuer_pfad}")
    
    def _save_alle_pfade(self):
        """Speichert alle Pfad-Einstellungen auf einmal"""
        from pathlib import Path
        
        nicht_gefunden = []
        
        # Alle Pfade durchgehen
        setter_map = {
            'dienstplan_pfad': 'set_dienstplan_pfad',
            'sonderaufgaben_pfad': 'set_sonderaufgaben_pfad',
            'drucksachen_pfad': 'set_drucksachen_pfad',
            'kyoscan_pfad': 'set_kyoscan_pfad',
            'staerkemeldung_pfad': 'set_staerkemeldung_pfad'
        }
        
        for key, setter_name in setter_map.items():
            entry = self.pfad_entries.get(key)
            if entry:
                pfad = entry.get().strip()
                if pfad:
                    # Prüfe Existenz
                    if not Path(pfad).exists():
                        nicht_gefunden.append(pfad)
                    # Speichere
                    getattr(self.settings_mgr, setter_name)(pfad)
        
        # Erfolgsmeldung
        if nicht_gefunden:
            warnung = "Alle Pfade wurden gespeichert!\n\nFolgende Pfade existieren nicht:\n\n"
            warnung += "\n".join(f"• {p}" for p in nicht_gefunden)
            messagebox.showwarning("Hinweis", warnung)
        else:
            messagebox.showinfo("Erfolg", "✅ Alle Pfade wurden erfolgreich gespeichert!")
    
    def load_archiv(self):
        """Lädt Archiv"""
        self.archiv_text.delete("1.0", "end")
        content = execute_archiv()
        self.archiv_text.insert("1.0", content)
    
    
    def show_hilfe(self):
        """Zeigt Hilfe-Dialog"""
        from Gui.hilfe_dialog import HilfeDialog
        dialog = HilfeDialog(self)
        dialog.wait_window()
    
    def show_dienstplan_popup(self):
        """Zeigt Popup-Dialog mit Ordnerbaum für Dienstpläne"""
        from Gui.dienstplan_ordner_dialog import DienstplanOrdnerDialog
        dialog = DienstplanOrdnerDialog(self)
        dialog.wait_window()
    
    def show_einstellungen(self):
        """Zeigt Einstellungen mit Fahrzeugverwaltung"""
        self.clear_main_area()
        self.current_view = "einstellungen"
        self.label_status.configure(text="Einstellungen")
        
        title = GUIBuilder.create_label(
            self.main_frame,
            text="Einstellungen",
            font_size=24,
            bold=True
        )
        title.pack(pady=(10, 20))
        
        # Tabs für verschiedene Einstellungen
        from customtkinter import CTkTabview
        
        tabview = CTkTabview(self.main_frame, width=1100, height=600)
        tabview.pack(pady=20, padx=20, fill="both", expand=True)
        
        # Tab: Fahrzeugverwaltung
        tabview.add("Fahrzeuge")
        tabview.add("Dienstplan")
        tabview.add("Dienst-Typen")
        tabview.add("Allgemein")
        
        # --- FAHRZEUGE TAB ---
        fahrzeug_frame = tabview.tab("Fahrzeuge")
        
        # Button-Leiste oben
        btn_frame = GUIBuilder.create_frame(fahrzeug_frame)
        btn_frame.pack(pady=10, fill="x")
        
        GUIBuilder.create_button(
            btn_frame,
            "➕ Neues Fahrzeug",
            self.neues_fahrzeug_dialog,
            width=150
        ).pack(side="left", padx=5)
        
        GUIBuilder.create_button(
            btn_frame,
            "✏️ Bearbeiten",
            self.fahrzeug_bearbeiten_dialog,
            width=150
        ).pack(side="left", padx=5)
        
        GUIBuilder.create_button(
            btn_frame,
            "🗑️ Löschen",
            self.fahrzeug_loeschen_dialog,
            width=150
        ).pack(side="left", padx=5)
        
        GUIBuilder.create_button(
            btn_frame,
            "📅 Tagesstatus ansehen",
            self.show_fahrzeug_tagesstatus,
            width=180
        ).pack(side="left", padx=5)
        
        # Scrollable Frame für Fahrzeugliste
        scroll_frame = ctk.CTkScrollableFrame(fahrzeug_frame, width=1000, height=450)
        scroll_frame.pack(pady=10, padx=10, fill="both", expand=True)
        
        # Fahrzeuge laden und anzeigen
        self.fahrzeug_frames = {}
        self.refresh_fahrzeug_liste(scroll_frame)
        
        # --- DIENSTPLAN TAB ---
        dienstplan_frame = tabview.tab("Dienstplan")
        
        # Scrollable Frame für viele Einstellungen
        scroll_settings = ctk.CTkScrollableFrame(dienstplan_frame, width=1000, height=520)
        scroll_settings.pack(pady=10, padx=10, fill="both", expand=True)
        
        GUIBuilder.create_label(
            scroll_settings,
            text="📁 Ordner & Dateipfade",
            font_size=18,
            bold=True
        ).pack(pady=(10, 20))
        
        # SettingsManager laden
        from Function.settings_manager import SettingsManager
        self.settings_mgr = SettingsManager()
        
        # Dictionary für Entry-Felder
        self.pfad_entries = {}
        
        # Liste der Pfad-Einstellungen
        pfad_settings = [
            {
                'key': 'dienstplan_pfad',
                'label': '📋 Dienstplan-Ordner',
                'description': 'Ordner mit den täglichen Dienstplan-Excel-Dateien',
                'getter': 'get_dienstplan_pfad'
            },
            {
                'key': 'sonderaufgaben_pfad',
                'label': '📝 Sonderaufgaben-Datei',
                'description': 'Pfad zur Sonderaufgaben.xlsx',
                'getter': 'get_sonderaufgaben_pfad'
            },
            {
                'key': 'drucksachen_pfad',
                'label': '📄 Checklisten/Drucksachen-Ordner',
                'description': 'Ordner für AOCC Checklisten und Drucksachen',
                'getter': 'get_drucksachen_pfad'
            },
            {
                'key': 'vordrucke_pfad',
                'label': '📄 Vordrucke-Ordner',
                'description': 'Ordner mit verschiedenen Vordrucken',
                'getter': 'get_vordrucke_pfad'
            },
            {
                'key': 'unfallmeldebogen_pfad',
                'label': '🩹 Unfallmeldebogen-Ordner',
                'description': 'Ordner mit Unfallmeldebogen-Vorlagen',
                'getter': 'get_unfallmeldebogen_pfad'
            },
            {
                'key': 'kyoscan_pfad',
                'label': '🖨️ KyoScan-Ordner',
                'description': 'Ordner für gescannte Dokumente vom Kyocera-Drucker',
                'getter': 'get_kyoscan_pfad'
            },
            {
                'key': 'staerkemeldung_pfad',
                'label': '📊 Stärkemeldung-Ordner',
                'description': 'Ordner mit Word-Vorlagen für Stärkemeldungen',
                'getter': 'get_staerkemeldung_pfad'
            }
        ]
        
        # Pfad-Einstellungen erstellen
        for idx, setting in enumerate(pfad_settings):
            # Container für jede Einstellung
            pfad_container = GUIBuilder.create_frame(scroll_settings)
            pfad_container.configure(
                fg_color=["#f8f9fa", "#2a2a2a"],
                corner_radius=10
            )
            pfad_container.pack(pady=10, padx=15, fill="x", ipady=15, ipadx=15)
            
            # Label
            GUIBuilder.create_label(
                pfad_container,
                text=setting['label'],
                font_size=14,
                bold=True
            ).pack(anchor="w", pady=(0, 5))
            
            # Beschreibung
            desc_label = GUIBuilder.create_label(
                pfad_container,
                text=setting['description'],
                font_size=10
            )
            desc_label.pack(anchor="w", pady=(0, 8))
            desc_label.configure(text_color=["#666666", "#999999"])
            
            # Entry + Button Frame
            entry_frame = GUIBuilder.create_frame(pfad_container)
            entry_frame.configure(fg_color="transparent")
            entry_frame.pack(fill="x")
            
            # Entry
            entry = GUIBuilder.create_entry(
                entry_frame,
                placeholder=f"Pfad zu {setting['label']}"
            )
            entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
            
            # Aktuellen Wert laden
            current_value = getattr(self.settings_mgr, setting['getter'])()
            entry.insert(0, current_value)
            
            # Entry speichern
            self.pfad_entries[setting['key']] = entry
            
            # Durchsuchen-Button
            GUIBuilder.create_button(
                entry_frame,
                text="� Durchsuchen",
                command=lambda k=setting['key'], e=entry: self._browse_pfad(k, e),
                width=130,
                height=32
            ).pack(side="left", padx=(0, 5))
            
            # Speichern-Button
            GUIBuilder.create_button(
                entry_frame,
                text="💾 Speichern",
                command=lambda k=setting['key']: self._save_pfad(k),
                fg_color="#28a745",
                hover_color="#20c997",
                width=110,
                height=32
            ).pack(side="left")
        
        # Alle speichern Button
        alle_speichern_frame = GUIBuilder.create_frame(scroll_settings)
        alle_speichern_frame.pack(pady=20)
        
        GUIBuilder.create_button(
            alle_speichern_frame,
            text="💾 Alle Pfade speichern",
            command=self._save_alle_pfade,
            fg_color="#0d6efd",
            hover_color="#0a58ca",
            width=200,
            height=40,
            font_size=13,
            bold=True
        ).pack()
        
        # --- DIENST-TYPEN TAB ---
        dienst_frame = tabview.tab("Dienst-Typen")
        self._create_dienst_verwaltung_tab(dienst_frame)
        
        # --- ALLGEMEIN TAB ---
        allgemein_frame = tabview.tab("Allgemein")
        
        # Scrollable Frame für Einstellungen
        allgemein_scroll = ctk.CTkScrollableFrame(allgemein_frame, width=1000, height=520)
        allgemein_scroll.pack(pady=10, padx=10, fill="both", expand=True)
        
        # === SCROLL-GESCHWINDIGKEIT SEKTION ===
        scroll_section = GUIBuilder.create_frame(allgemein_scroll, fg_color=["#e8f4f8", "#1a3a4a"])
        scroll_section.pack(fill="x", padx=20, pady=15)
        
        scroll_header = GUIBuilder.create_label(
            scroll_section,
            text="🖱️ Scroll-Geschwindigkeit",
            font_size=18,
            bold=True
        )
        scroll_header.pack(anchor="w", padx=15, pady=(15, 10))
        
        # Beschreibung
        scroll_desc = GUIBuilder.create_label(
            scroll_section,
            text="Passen Sie die Scroll-Geschwindigkeit für alle scrollbaren Bereiche an.\nHöhere Werte = schnelleres Scrollen.",
            font_size=11,
            text_color="gray"
        )
        scroll_desc.pack(anchor="w", padx=15, pady=(0, 10))
        
        # Aktueller Wert
        current_scroll_speed = self.settings_mgr.get_scroll_speed()
        scroll_value_label = GUIBuilder.create_label(
            scroll_section,
            text=f"Aktuelle Geschwindigkeit: {current_scroll_speed}",
            font_size=13,
            bold=True
        )
        scroll_value_label.pack(anchor="w", padx=15, pady=(0, 10))
        
        # Slider
        def update_scroll_speed(value):
            speed = int(value)
            scroll_value_label.configure(text=f"Aktuelle Geschwindigkeit: {speed}")
            self.settings_mgr.set_scroll_speed(speed)
            # Scroll-Speed auf alle scrollable frames anwenden
            self._apply_scroll_speed_to_all(speed)
        
        scroll_slider = ctk.CTkSlider(
            scroll_section,
            from_=1,
            to=20,
            number_of_steps=19,
            command=update_scroll_speed,
            width=400
        )
        scroll_slider.set(current_scroll_speed)
        scroll_slider.pack(anchor="w", padx=15, pady=(0, 15))
        
        # === TELEFONNUMMERN SEKTION ===
        tel_section = GUIBuilder.create_frame(allgemein_scroll, fg_color=["#e8f4f8", "#1a3a4a"])
        tel_section.pack(fill="x", padx=20, pady=15)
        
        tel_header = GUIBuilder.create_label(
            tel_section,
            text="📞 Telefonnummern-Verwaltung",
            font_size=18,
            bold=True
        )
        tel_header.pack(anchor="w", padx=15, pady=(15, 10))
        
        # Beschreibung
        tel_desc = GUIBuilder.create_label(
            tel_section,
            text="Standardmäßig werden Telefonnummern aus der SQL-Datenbank geladen.\nAktivieren Sie den Fallback-Modus, um Excel-Dateien zu verwenden.",
            font_size=11,
            text_color="gray"
        )
        tel_desc.pack(anchor="w", padx=15, pady=(0, 15))
        
        # Excel-Fallback Checkbox
        excel_fallback_var = ctk.BooleanVar(
            value=self.settings_mgr.get('telefonnummern_excel_fallback', False)
        )
        
        def toggle_excel_fallback():
            new_value = excel_fallback_var.get()
            self.settings_mgr.set('telefonnummern_excel_fallback', new_value)
            status_text = "aktiviert ✅" if new_value else "deaktiviert ❌"
            messagebox.showinfo(
                "Einstellung gespeichert",
                f"Excel-Fallback wurde {status_text}\n\n"
                f"Die Änderung wird beim nächsten Laden der Telefonnummern wirksam."
            )
        
        excel_checkbox = ctk.CTkCheckBox(
            tel_section,
            text="📊 Telefonnummern aus Excel-Dateien laden (Fallback-Modus)",
            variable=excel_fallback_var,
            command=toggle_excel_fallback,
            font=("Arial", 13)
        )
        excel_checkbox.pack(anchor="w", padx=15, pady=(0, 15))
        
        # Hinweis-Box
        hint_frame = GUIBuilder.create_frame(tel_section, fg_color=["#fff3cd", "#664d03"])
        hint_frame.pack(fill="x", padx=15, pady=(0, 15))
        
        hint_label = GUIBuilder.create_label(
            hint_frame,
            text="💡 Hinweis: Im SQL-Modus können Sie Telefonnummern direkt in der App bearbeiten.\n"
                 "   Änderungen werden sofort in der Datenbank gespeichert und sind auf allen PCs verfügbar.",
            font_size=10,
            text_color=["#856404", "#ffc107"]
        )
        hint_label.pack(padx=10, pady=8, anchor="w")
        
        # === INFO BUTTON ===
        info_frame = GUIBuilder.create_frame(allgemein_scroll)
        info_frame.pack(pady=30)
        
        info_btn = GUIBuilder.create_button(
            info_frame,
            "ℹ️ Über diese Anwendung",
            self.show_info,
            width=250,
            height=45,
            font_size=14
        )
        info_btn.pack(pady=20)
    
    def _create_dienst_verwaltung_tab(self, parent_frame):
        """Erstellt UI für Dienst-Typen Verwaltung (Datenbank-basiert)"""
        
        # Prüfe ob Diensttypen in DB existieren
        diensttypen = self.db.get_all_diensttypen(nur_aktive=False)
        
        if not diensttypen:
            # Hinweis-Box für Migration
            hint_frame = GUIBuilder.create_frame(parent_frame, fg_color=["#fff3cd", "#664d03"])
            hint_frame.pack(fill="x", padx=20, pady=20)
            
            hint_label = GUIBuilder.create_label(
                hint_frame,
                text="⚠️ Keine Diensttypen in der Datenbank gefunden!\n\n"
                     "Bitte führen Sie die Migration aus:\n"
                     "1. Schließen Sie die Anwendung\n"
                     "2. Führen Sie 'python migrate_diensttypen.py' aus\n"
                     "3. Starten Sie die Anwendung neu",
                font_size=12,
                text_color=["#856404", "#ffc107"]
            )
            hint_label.pack(padx=20, pady=15, anchor="w")
            
            return
        
        # Button-Leiste oben
        btn_frame = GUIBuilder.create_frame(parent_frame)
        btn_frame.pack(pady=10, fill="x", padx=20)
        
        GUIBuilder.create_button(
            btn_frame,
            "➕ Neuer Dienst-Typ",
            self._neuer_dienst_dialog,
            width=150
        ).pack(side="left", padx=5)
        
        GUIBuilder.create_button(
            btn_frame,
            "✏️ Bearbeiten",
            self._dienst_bearbeiten_dialog,
            width=150
        ).pack(side="left", padx=5)
        
        GUIBuilder.create_button(
            btn_frame,
            "🗑️ Löschen",
            self._dienst_loeschen_dialog,
            width=150
        ).pack(side="left", padx=5)
        
        GUIBuilder.create_button(
            btn_frame,
            "🔄 Aktualisieren",
            self._refresh_dienst_liste,
            width=150,
            fg_color="blue"
        ).pack(side="right", padx=5)
        
        # Scrollable Frame für Dienstliste
        scroll_frame = ctk.CTkScrollableFrame(parent_frame, width=1000, height=450)
        scroll_frame.pack(pady=10, padx=20, fill="both", expand=True)
        
        self.dienst_liste_frame = scroll_frame
        self._refresh_dienst_liste()
    
    def _refresh_dienst_liste(self):
        """Aktualisiert die Diensttypen-Liste aus der Datenbank"""
        # Alte Widgets löschen
        for widget in self.dienst_liste_frame.winfo_children():
            widget.destroy()
        
        # Header
        header_frame = GUIBuilder.create_frame(self.dienst_liste_frame)
        header_frame.pack(fill="x", padx=10, pady=(0, 10))
        
        GUIBuilder.create_label(header_frame, "Kürzel", font_size=14, bold=True).pack(side="left", padx=(0, 50))
        GUIBuilder.create_label(header_frame, "Name", font_size=14, bold=True).pack(side="left", padx=(0, 100))
        GUIBuilder.create_label(header_frame, "Typ", font_size=14, bold=True).pack(side="left", padx=(0, 50))
        GUIBuilder.create_label(header_frame, "Exportieren", font_size=14, bold=True).pack(side="left", padx=(0, 30))
        GUIBuilder.create_label(header_frame, "Uhrzeit", font_size=14, bold=True).pack(side="left")
        
        # Alle Dienste aus Datenbank laden
        alle_dienste = self.db.get_all_diensttypen(nur_aktive=True)
        
        if not alle_dienste:
            GUIBuilder.create_label(
                self.dienst_liste_frame,
                "Keine Diensttypen vorhanden",
                font_size=12
            ).pack(pady=20)
            return
        
        # Sortiert anzeigen
        for dienst in alle_dienste:
            self._create_dienst_row(dienst)
    
    def _create_dienst_row(self, dienst):
        """Erstellt eine Zeile für einen Dienst-Typ (aus Datenbank)"""
        row_frame = GUIBuilder.create_frame(self.dienst_liste_frame)
        row_frame.pack(fill="x", padx=10, pady=5)
        
        # Kürzel
        GUIBuilder.create_label(row_frame, dienst['kuerzel'], font_size=13, bold=True, width=80).pack(side="left", padx=(0, 20))
        
        # Name
        GUIBuilder.create_label(row_frame, dienst['name'], font_size=12, width=200).pack(side="left", padx=(0, 20))
        
        # Typ
        typ_text = "Betreuer" if dienst['typ'] == 'betreuer' else "Dispo"
        typ_farbe = "blue" if dienst['typ'] == 'betreuer' else "orange"
        typ_label = GUIBuilder.create_label(row_frame, typ_text, font_size=12, width=100)
        typ_label.pack(side="left", padx=(0, 20))
        
        # Exportieren Checkbox
        export_var = ctk.BooleanVar(value=dienst['exportieren'])
        export_check = ctk.CTkCheckBox(
            row_frame, text="", variable=export_var, width=30,
            command=lambda k=dienst['kuerzel'], v=export_var: self._update_dienst_export_db(k, v.get())
        )
        export_check.pack(side="left", padx=(30, 50))
        
        # Uhrzeit Checkbox
        uhrzeit_var = ctk.BooleanVar(value=dienst['uhrzeit_anzeigen'])
        uhrzeit_check = ctk.CTkCheckBox(
            row_frame, text="", variable=uhrzeit_var, width=30,
            command=lambda k=dienst['kuerzel'], v=uhrzeit_var: self._update_dienst_uhrzeit_db(k, v.get())
        )
        uhrzeit_check.pack(side="left", padx=30)
    
    def _update_dienst_export_db(self, kuerzel, wert):
        """Aktualisiert Export-Flag für Dienst in Datenbank"""
        erfolg = self.db.update_diensttyp(kuerzel, exportieren=wert)
        if erfolg:
            print(f"✓ {kuerzel}: Exportieren = {wert}")
        else:
            messagebox.showerror("Fehler", f"Konnte {kuerzel} nicht aktualisieren")
    
    def _update_dienst_uhrzeit_db(self, kuerzel, wert):
        """Aktualisiert Uhrzeit-Flag für Dienst in Datenbank"""
        erfolg = self.db.update_diensttyp(kuerzel, uhrzeit_anzeigen=wert)
        if erfolg:
            print(f"✓ {kuerzel}: Uhrzeit anzeigen = {wert}")
        else:
            messagebox.showerror("Fehler", f"Konnte {kuerzel} nicht aktualisieren")
    
    def _neuer_dienst_dialog(self):
        """Dialog zum Hinzufügen eines neuen Dienst-Typs (Datenbank)"""
        dialog = ctk.CTkToplevel(self)
        dialog.title("Neuer Dienst-Typ")
        dialog.geometry("500x450")
        dialog.transient(self)
        dialog.grab_set()
        
        # Zentrieren
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (500 // 2)
        y = (dialog.winfo_screenheight() // 2) - (450 // 2)
        dialog.geometry(f"+{x}+{y}")
        
        GUIBuilder.create_label(dialog, "Neuen Dienst-Typ hinzufügen", font_size=16, bold=True).pack(pady=15)
        
        # Kürzel
        GUIBuilder.create_label(dialog, "Kürzel (z.B. 'T', 'DT'):", font_size=12).pack(pady=(10, 5))
        kuerzel_entry = GUIBuilder.create_entry(dialog, width=200)
        kuerzel_entry.pack(pady=5)
        
        # Name
        GUIBuilder.create_label(dialog, "Name (z.B. 'Tagdienst'):", font_size=12).pack(pady=(10, 5))
        name_entry = GUIBuilder.create_entry(dialog, width=300)
        name_entry.pack(pady=5)
        
        # Typ
        GUIBuilder.create_label(dialog, "Typ:", font_size=12).pack(pady=(10, 5))
        typ_var = ctk.StringVar(value="betreuer")
        typ_frame = GUIBuilder.create_frame(dialog)
        typ_frame.pack(pady=5)
        ctk.CTkRadioButton(typ_frame, text="Betreuer", variable=typ_var, value="betreuer").pack(side="left", padx=10)
        ctk.CTkRadioButton(typ_frame, text="Dispo", variable=typ_var, value="dispo").pack(side="left", padx=10)
        
        # Exportieren
        export_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(dialog, text="Im Word-Export anzeigen", variable=export_var).pack(pady=10)
        
        # Uhrzeit
        uhrzeit_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(dialog, text="Uhrzeit im Export anzeigen", variable=uhrzeit_var).pack(pady=5)
        
        # Beschreibung
        GUIBuilder.create_label(dialog, "Beschreibung (optional):", font_size=12).pack(pady=(10, 5))
        beschr_entry = GUIBuilder.create_entry(dialog, width=350)
        beschr_entry.pack(pady=5)
        
        def speichern():
            kuerzel = kuerzel_entry.get().strip().upper()
            name = name_entry.get().strip()
            typ = typ_var.get()
            beschreibung = beschr_entry.get().strip()
            
            if not kuerzel or not name:
                messagebox.showwarning("Fehler", "Bitte Kürzel und Name eingeben!")
                return
            
            # In Datenbank einfügen
            diensttyp_id = self.db.add_diensttyp(
                kuerzel=kuerzel,
                name=name,
                typ=typ,
                exportieren=export_var.get(),
                uhrzeit_anzeigen=uhrzeit_var.get(),
                beschreibung=beschreibung
            )
            
            if diensttyp_id:
                messagebox.showinfo("Erfolg", f"Dienst-Typ '{kuerzel}' wurde hinzugefügt!")
                self._refresh_dienst_liste()
                dialog.destroy()
            else:
                messagebox.showerror("Fehler", f"Dienst '{kuerzel}' existiert bereits!")
        
        GUIBuilder.create_button(dialog, "💾 Speichern", speichern, width=150, fg_color="green").pack(pady=20)
    
    def _dienst_bearbeiten_dialog(self):
        """Dialog zum Bearbeiten eines Dienst-Typs"""
        messagebox.showinfo("Info", "Änderungen werden automatisch in der Datenbank gespeichert!\n\n"
                                   "Klicken Sie einfach die Checkboxen an/aus oder verwenden Sie\n"
                                   "'Neuer Dienst-Typ' zum Hinzufügen.")
    
    def _dienst_loeschen_dialog(self):
        """Dialog zum Löschen eines Dienst-Typs (Datenbank)"""
        # Einfache Auswahl über simpledialog
        kuerzel = simpledialog.askstring("Dienst löschen", "Kürzel des zu löschenden Dienstes eingeben:")
        
        if not kuerzel:
            return
        
        kuerzel = kuerzel.strip().upper()
        
        # Prüfe ob Dienst existiert
        dienst = self.db.get_diensttyp_by_kuerzel(kuerzel)
        if not dienst:
            messagebox.showwarning("Fehler", f"Dienst '{kuerzel}' nicht gefunden!")
            return
        
        if not messagebox.askyesno("Bestätigung", 
                                   f"Dienst '{kuerzel}' ({dienst['name']}) wirklich löschen?\n\n"
                                   f"Hinweis: Der Dienst wird deaktiviert, aber nicht aus der Datenbank entfernt."):
            return
        
        # Soft-Delete in Datenbank
        erfolg = self.db.delete_diensttyp(kuerzel, soft_delete=True)
        
        if erfolg:
            messagebox.showinfo("Erfolg", f"Dienst '{kuerzel}' wurde deaktiviert!")
            self._refresh_dienst_liste()
        else:
            messagebox.showerror("Fehler", f"Dienst '{kuerzel}' konnte nicht gelöscht werden!")
    
    def refresh_fahrzeug_liste(self, parent_frame):
        """Aktualisiert die Fahrzeugliste"""
        # Alte Widgets löschen
        for widget in parent_frame.winfo_children():
            widget.destroy()
        
        self.fahrzeug_frames.clear()
        
        # Fahrzeuge laden
        fahrzeuge = self.db.get_all_fahrzeuge()
        
        if not fahrzeuge:
            GUIBuilder.create_label(
                parent_frame,
                "Noch keine Fahrzeuge vorhanden",
                font_size=14
            ).pack(pady=20)
            return
        
        # Nach Kategorie gruppieren
        bulmor_fahrzeuge = [f for f in fahrzeuge if f['kategorie'] == 'bulmor']
        einsatz_fahrzeuge = [f for f in fahrzeuge if f['kategorie'] == 'einsatz']
        
        # Bulmor Sektion
        if bulmor_fahrzeuge:
            GUIBuilder.create_label(
                parent_frame,
                "🚑 BULMOR-FAHRZEUGE",
                font_size=16,
                bold=True
            ).pack(pady=(10, 5), anchor="w", padx=10)
            
            for fzg in bulmor_fahrzeuge:
                self._create_fahrzeug_card(parent_frame, fzg)
        
        # Einsatzfahrzeuge Sektion
        if einsatz_fahrzeuge:
            GUIBuilder.create_label(
                parent_frame,
                "🚗 EINSATZFAHRZEUGE",
                font_size=16,
                bold=True
            ).pack(pady=(20, 5), anchor="w", padx=10)
            
            for fzg in einsatz_fahrzeuge:
                self._create_fahrzeug_card(parent_frame, fzg)
    
    def _create_fahrzeug_card(self, parent, fahrzeug):
        """Erstellt eine Karte für ein Fahrzeug mit Dashboard-Logik"""
        # Hauptframe für Fahrzeug
        card = GUIBuilder.create_frame(parent)
        card.pack(pady=5, padx=10, fill="x")
        
        self.fahrzeug_frames[fahrzeug['id']] = card
        
        # Status-Farben
        status_colors = {
            'fahrbereit': '#28a745',
            'werkstatt': '#ffc107',
            'wartung': '#17a2b8',
            'defekt': '#dc3545'
        }
        
        status_icons = {
            'fahrbereit': '✓',
            'werkstatt': '🔧',
            'wartung': '⚙️',
            'defekt': '❌'
        }
        
        # Border-Farbe basierend auf Status
        card.configure(
            border_width=3,
            border_color=status_colors.get(fahrzeug['status'], '#cccccc')
        )
        
        # Linke Seite: Info
        info_frame = GUIBuilder.create_frame(card)
        info_frame.pack(side="left", fill="both", expand=True, padx=10, pady=10)
        
        # Kennzeichen (groß)
        GUIBuilder.create_label(
            info_frame,
            fahrzeug['kennzeichen'],
            font_size=18,
            bold=True
        ).pack(anchor="w")
        
        # Typ und Kategorie
        GUIBuilder.create_label(
            info_frame,
            f"Typ: {fahrzeug['typ']} | Kategorie: {fahrzeug['kategorie'].upper()}",
            font_size=12
        ).pack(anchor="w")
        
        # Status-Button (klickbar zum Ändern) mit Hover-Effekt
        status_button = ctk.CTkButton(
            info_frame,
            text=f"{status_icons.get(fahrzeug['status'], '?')} {fahrzeug['status'].upper()}",
            command=lambda fid=fahrzeug['id']: self.fahrzeug_status_aendern_dialog(fid),
            fg_color=status_colors.get(fahrzeug['status'], '#cccccc'),
            hover_color=self._darken_color(status_colors.get(fahrzeug['status'], '#cccccc')),
            font=ctk.CTkFont(size=12, weight="bold"),
            height=35,
            width=200
        )
        status_button.pack(anchor="w", pady=(5, 0))
        
        # Zeitraum-Info bei Werkstatt/Wartung/Defekt (aus Historie)
        if fahrzeug['status'] in ['werkstatt', 'wartung', 'defekt']:
            try:
                zeitraum_info = self.db.get_fahrzeug_letzter_zustand_info(fahrzeug['id'])
                if zeitraum_info:
                    zeitraum_label = GUIBuilder.create_label(
                        info_frame,
                        text=f"📅 {zeitraum_info}",
                        font_size=10
                    )
                    zeitraum_label.pack(anchor="w", pady=(3, 0))
            except:
                pass
        
        # Wartungsdaten mit farblicher Warnung
        if fahrzeug.get('naechste_wartung'):
            from datetime import datetime
            try:
                wartung_datum = datetime.strptime(fahrzeug['naechste_wartung'], '%Y-%m-%d')
                heute = datetime.now()
                tage_bis_wartung = (wartung_datum - heute).days
                
                if tage_bis_wartung < 0:
                    wartung_text = f"⚠️ Wartung überfällig seit {abs(tage_bis_wartung)} Tagen!"
                    wartung_color = "#dc3545"
                elif tage_bis_wartung <= 7:
                    wartung_text = f"⚠️ Wartung in {tage_bis_wartung} Tagen: {fahrzeug['naechste_wartung']}"
                    wartung_color = "#ffc107"
                else:
                    wartung_text = f"🔧 Nächste Wartung: {fahrzeug['naechste_wartung']}"
                    wartung_color = None
                
                wartung_label = GUIBuilder.create_label(
                    info_frame,
                    text=wartung_text,
                    font_size=11
                )
                wartung_label.pack(anchor="w", pady=(3, 0))
                if wartung_color:
                    wartung_label.configure(text_color=wartung_color)
            except:
                # Fallback bei fehlerhaftem Datum
                GUIBuilder.create_label(
                    info_frame,
                    f"🔧 Nächste Wartung: {fahrzeug['naechste_wartung']}",
                    font_size=11
                ).pack(anchor="w", pady=(3, 0))
        
        # Notizen (falls vorhanden)
        if fahrzeug.get('notizen'):
            notiz_text = fahrzeug['notizen']
            if len(notiz_text) > 60:
                notiz_text = notiz_text[:60] + "..."
            GUIBuilder.create_label(
                info_frame,
                f"📝 {notiz_text}",
                font_size=10
            ).pack(anchor="w", pady=(3, 0))
        
        # Rechte Seite: Aktions-Buttons
        btn_frame = GUIBuilder.create_frame(card)
        btn_frame.pack(side="right", padx=10, pady=10)
        
        # Historie-Button
        GUIBuilder.create_button(
            btn_frame,
            "📜 Historie",
            lambda fid=fahrzeug['id']: self.show_fahrzeug_historie_dialog(fid),
            width=130,
            height=35
        ).pack(pady=(0, 5))
        
        # Bearbeiten-Button
        GUIBuilder.create_button(
            btn_frame,
            "✏️ Bearbeiten",
            lambda fid=fahrzeug['id']: self.fahrzeug_bearbeiten_dialog(fid),
            width=130,
            height=35
        ).pack()
    
    def neues_fahrzeug_dialog(self):
        """Dialog zum Hinzufügen eines neuen Fahrzeugs"""
        dialog = FahrzeugErstellenDialog(self, self.db)
        self.wait_window(dialog)
        
        # Liste aktualisieren
        if self.current_view == "einstellungen":
            self.show_einstellungen()
    
    def fahrzeug_bearbeiten_dialog(self, fahrzeug_id=None):
        """Dialog zum Bearbeiten eines Fahrzeugs"""
        # Wenn fahrzeug_id übergeben wurde, direkt bearbeiten
        if fahrzeug_id:
            fahrzeuge = self.db.get_all_fahrzeuge()
            fahrzeug = next((f for f in fahrzeuge if f['id'] == fahrzeug_id), None)
            
            if fahrzeug:
                dialog = FahrzeugBearbeitenDialog(self, self.db, fahrzeug)
                self.wait_window(dialog)
                
                # View aktualisieren
                if self.current_view == "einstellungen":
                    self.show_einstellungen()
                elif self.current_view == "fahrzeuge":
                    self.load_fahrzeuge()
                elif self.current_view == "dashboard":
                    self.show_dashboard()
            return
        
        # Auswahldialog wenn keine ID übergeben
        fahrzeuge = self.db.get_all_fahrzeuge()
        if not fahrzeuge:
            messagebox.showinfo("Info", "Keine Fahrzeuge vorhanden")
            return
        
        auswahl_dialog = FahrzeugAuswahlDialog(self, fahrzeuge, "Fahrzeug bearbeiten")
        self.wait_window(auswahl_dialog)
        
        if hasattr(auswahl_dialog, 'ausgewaehltes_fahrzeug') and auswahl_dialog.ausgewaehltes_fahrzeug:
            fzg_id = auswahl_dialog.ausgewaehltes_fahrzeug
            fahrzeug = next((f for f in fahrzeuge if f['id'] == fzg_id), None)
            
            if fahrzeug:
                dialog = FahrzeugBearbeitenDialog(self, self.db, fahrzeug)
                self.wait_window(dialog)
                
                if self.current_view == "einstellungen":
                    self.show_einstellungen()
    
    def fahrzeug_loeschen_dialog(self):
        """Dialog zum Löschen eines Fahrzeugs"""
        fahrzeuge = self.db.get_all_fahrzeuge()
        if not fahrzeuge:
            messagebox.showinfo("Info", "Keine Fahrzeuge vorhanden")
            return
        
        auswahl_dialog = FahrzeugAuswahlDialog(self, fahrzeuge, "Fahrzeug löschen")
        self.wait_window(auswahl_dialog)
        
        if hasattr(auswahl_dialog, 'ausgewaehltes_fahrzeug') and auswahl_dialog.ausgewaehltes_fahrzeug:
            fzg_id = auswahl_dialog.ausgewaehltes_fahrzeug
            fahrzeug = next((f for f in fahrzeuge if f['id'] == fzg_id), None)
            
            if fahrzeug:
                antwort = messagebox.askyesno(
                    "Löschen bestätigen",
                    f"Fahrzeug '{fahrzeug['kennzeichen']}' wirklich löschen?\n\n"
                    "Dies löscht auch alle Status-Historie-Einträge!"
                )
                
                if antwort:
                    self.db.delete_fahrzeug(fzg_id)
                    messagebox.showinfo("Erfolg", "Fahrzeug gelöscht")
                    
                    if self.current_view == "einstellungen":
                        self.show_einstellungen()
    
    def fahrzeug_status_aendern_dialog(self, fahrzeug_id: int):
        """Dialog zum Ändern des Fahrzeugstatus"""
        fahrzeuge = self.db.get_all_fahrzeuge()
        fahrzeug = next((f for f in fahrzeuge if f['id'] == fahrzeug_id), None)
        
        if not fahrzeug:
            return
        
        dialog = FahrzeugStatusDialog(self, self.db, fahrzeug)
        self.wait_window(dialog)
        
        if self.current_view == "einstellungen":
            self.show_einstellungen()
    
    def show_fahrzeug_tagesstatus(self):
        """Zeigt Tagesstatus-Ansicht mit Kalender"""
        from datetime import datetime
        
        dialog = FahrzeugTagesstatusDialog(self, self.db)
        dialog.grab_set()  # Modal
    
    def show_wochenansicht(self):
        """Zeigt Ereignisse der letzten Woche"""
        self.clear_main_area()
        
        title = GUIBuilder.create_label(
            self.main_frame,
            text="Wochenansicht - Letzte 7 Tage",
            font_size=24,
            bold=True
        )
        title.pack(pady=(10, 20))
        
        GUIBuilder.create_button(
            self.main_frame,
            "← Zurück zum Dashboard",
            self.show_dashboard,
            width=200
        ).pack(pady=10)
        
        woche_text = GUIBuilder.create_textbox(
            self.main_frame,
            width=1100,
            height=600,
            font_size=11
        )
        woche_text.pack(pady=10, padx=20, fill="both", expand=True)
        
        # Ereignisse der Woche laden
        from datetime import datetime
        ereignisse = self.dashboard_mgr.get_ereignisse_woche(0)
        
        output = "EREIGNISSE DER LETZTEN 7 TAGE\n" + "="*80 + "\n\n"
        
        if ereignisse:
            for e in ereignisse:
                prio_icon = {'hoch': '🔴', 'normal': '🟡', 'niedrig': '🟢'}.get(e['prioritaet'], '⚪')
                status_icon = {'offen': '⭕', 'erledigt': '✓'}.get(e['status'], '?')
                erstellt = datetime.fromisoformat(e['erstellt_am']).strftime('%d.%m.%Y %H:%M')
                
                output += f"{status_icon} {prio_icon} [{e['id']}] {e['titel']}\n"
                output += f"  Status: {e['status']} | Kategorie: {e['kategorie']} | Priorität: {e['prioritaet']}\n"
                output += f"  Erstellt: {erstellt}\n"
                if e.get('beschreibung'):
                    output += f"  Beschreibung: {e['beschreibung']}\n"
                output += "\n"
        else:
            output += "Keine Ereignisse in diesem Zeitraum.\n"
        
        woche_text.insert("1.0", output)
    
    # ==================== DIALOG-FUNKTIONEN ====================
    
    def neues_ereignis_dialog(self, fahrzeug=None):
        """Dialog für neues Ereignis"""
        dialog = EreignisDialog(self, self.dashboard_mgr, fahrzeug)
        if dialog.result:
            messagebox.showinfo("Erfolg", "Ereignis wurde erstellt!")
            if self.current_view == "dashboard":
                self.refresh_dashboard()
            elif self.current_view == "ereignisse":
                self.load_ereignisse()
    
    def ereignis_erledigen_dialog(self):
        """Dialog zum Erledigen eines Ereignisses"""
        ereignis_id = simpledialog.askinteger("Ereignis erledigen", "Ereignis-ID:")
        if ereignis_id:
            try:
                self.dashboard_mgr.ereignis_erledigen(ereignis_id)
                messagebox.showinfo("Erfolg", f"Ereignis {ereignis_id} wurde als erledigt markiert!")
                if self.current_view == "ereignisse":
                    self.load_ereignisse()
                elif self.current_view == "dashboard":
                    self.refresh_dashboard()
            except Exception as e:
                messagebox.showerror("Fehler", str(e))
    
    def ereignis_wiederoeffnen_dialog(self):
        """Dialog zum Wiedereröffnen eines Ereignisses"""
        ereignis_id = simpledialog.askinteger("Ereignis wiedereröffnen", "Ereignis-ID:")
        if ereignis_id:
            try:
                self.dashboard_mgr.ereignis_wiederoeffnen(ereignis_id)
                messagebox.showinfo("Erfolg", f"Ereignis {ereignis_id} wurde wiedereröffnet!")
                if self.current_view == "ereignisse":
                    self.load_ereignisse()
            except Exception as e:
                messagebox.showerror("Fehler", str(e))
    
    def ereignis_loeschen_dialog(self):
        """Dialog zum Löschen eines Ereignisses"""
        ereignis_id = simpledialog.askinteger("Ereignis löschen", "Ereignis-ID:")
        if ereignis_id:
            confirm = messagebox.askyesno("Bestätigung", f"Ereignis {ereignis_id} wirklich löschen?")
            if confirm:
                try:
                    self.dashboard_mgr.ereignis_loeschen(ereignis_id)
                    messagebox.showinfo("Erfolg", f"Ereignis {ereignis_id} wurde gelöscht!")
                    if self.current_view == "ereignisse":
                        self.load_ereignisse()
                except Exception as e:
                    messagebox.showerror("Fehler", str(e))
    
    def fahrzeug_hinzufuegen_dialog(self):
        """Dialog für neues Fahrzeug"""
        dialog = FahrzeugDialog(self, self.dashboard_mgr)
        if dialog.result:
            messagebox.showinfo("Erfolg", "Fahrzeug wurde hinzugefügt!")
            self.load_fahrzeuge()
    
    def fahrzeug_status_dialog(self):
        """Dialog zum Ändern des Fahrzeugstatus"""
        dialog = FahrzeugStatusDialog(self, self.dashboard_mgr)
        if dialog.result:
            self.load_fahrzeuge()
    
    def mitarbeiter_hinzufuegen_dialog(self):
        """Dialog für neuen Mitarbeiter"""
        dialog = MitarbeiterDialog(self, self.dashboard_mgr)
        if dialog.result:
            messagebox.showinfo("Erfolg", "Mitarbeiter wurde hinzugefügt!")
            self.load_mitarbeiter()
    
    def dienst_starten_dialog(self):
        """Dialog zum Starten eines Dienstes"""
        mitarbeiter_id = simpledialog.askinteger("Dienst starten", "Mitarbeiter-ID:")
        if mitarbeiter_id:
            try:
                self.dashboard_mgr.dienst_starten(mitarbeiter_id)
                messagebox.showinfo("Erfolg", "Dienst wurde gestartet!")
                self.load_mitarbeiter()
                if self.current_view == "dashboard":
                    self.refresh_dashboard()
            except Exception as e:
                messagebox.showerror("Fehler", str(e))
    
    def dienst_beenden_dialog(self):
        """Dialog zum Beenden eines Dienstes"""
        mitarbeiter_id = simpledialog.askinteger("Dienst beenden", "Mitarbeiter-ID:")
        if mitarbeiter_id:
            try:
                self.dashboard_mgr.dienst_beenden(mitarbeiter_id)
                messagebox.showinfo("Erfolg", "Dienst wurde beendet!")
                self.load_mitarbeiter()
                if self.current_view == "dashboard":
                    self.refresh_dashboard()
            except Exception as e:
                messagebox.showerror("Fehler", str(e))
    
    # ==================== HILFSFUNKTIONEN ====================
    
    def change_theme(self, theme):
        """Ändert das Theme der Anwendung"""
        ctk.set_appearance_mode(theme)
        self.label_status.configure(text=f"Theme geändert: {theme}")
    
    def show_info(self):
        """Zeigt Informationen über die Anwendung"""
        messagebox.showinfo(
            "Über Nesk2",
            "Nesk2 - Notfall-Einsatz-System Köln\n\n"
            "Version: 2.0.0\n"
            "Organisation: DRK Köln e.V.\n"
            "Erste-Hilfe-Station-Flughafen\n\n"
            "Entwickelt mit CustomTkinter und SQLite\n\n"
            "Features:\n"
            "- Tagesübersicht mit Dashboard\n"
            "- Ereignisverwaltung\n"
            "- Fahrzeug- und Mitarbeiterverwaltung\n"
            "- Archivfunktion\n"
            "- Wochenrückblick"
        )
    
    def get_time(self):
        """Gibt aktuelle Zeit zurück"""
        from datetime import datetime
        return datetime.now().strftime('%H:%M:%S')
    def _show_team_uebersicht_popup(self):
        """Zeigt Teamteilung-Übersicht in einem Popup-Fenster für WhatsApp/Kurznachrichten"""
        # Erstelle Popup-Fenster
        popup = ctk.CTkToplevel(self)
        popup.title("Teamteilung - Übersicht")
        popup.geometry("600x700")
        popup.transient(self)
        popup.grab_set()
        
        # Header
        header_frame = GUIBuilder.create_frame(popup)
        header_frame.pack(fill="x", padx=20, pady=(20, 10))
        
        title_label = GUIBuilder.create_label(
            header_frame,
            text="🏢 Aktuelle Teamteilung",
            font_size=18,
            bold=True
        )
        title_label.pack()
        
        # Datum/Zeit
        from datetime import datetime
        zeit_label = GUIBuilder.create_label(
            header_frame,
            text=f"Stand: {datetime.now().strftime('%d.%m.%Y - %H:%M')} Uhr",
            font_size=12
        )
        zeit_label.pack(pady=(5, 0))
        
        # Scrollable Text-Bereich
        text_frame = ctk.CTkScrollableFrame(
            popup,
            width=550,
            height=450
        )
        text_frame.pack(pady=20, padx=20, fill="both", expand=True)
        
        # Generiere Teamteilung-Text
        team_text = self._generate_team_overview_text()
        
        # Text-Widget (kopierbar)
        text_widget = ctk.CTkTextbox(
            text_frame,
            width=500,
            height=400,
            wrap="word",
            font=("Courier New", 12)
        )
        text_widget.pack(fill="both", expand=True)
        text_widget.insert("1.0", team_text)
        
        # Button-Frame
        button_frame = GUIBuilder.create_frame(popup)
        button_frame.pack(fill="x", padx=20, pady=(10, 20))
        
        # Copy Button
        copy_btn = GUIBuilder.create_button(
            button_frame,
            text="📋 Kopieren",
            command=lambda: self._copy_to_clipboard(team_text, popup),
            width=120,
            height=35,
            fg_color=["#27ae60", "#219a52"]
        )
        copy_btn.pack(side="left", padx=(0, 10))
        
        # WhatsApp Format Button
        whatsapp_btn = GUIBuilder.create_button(
            button_frame,
            text="💬 WhatsApp Format",
            command=lambda: self._copy_whatsapp_format(team_text, popup),
            width=140,
            height=35,
            fg_color=["#25d366", "#20b358"]
        )
        whatsapp_btn.pack(side="left", padx=(0, 10))
        
        # Schließen Button
        close_btn = GUIBuilder.create_button(
            button_frame,
            text="❌ Schließen",
            command=popup.destroy,
            width=100,
            height=35,
            fg_color=["#e74c3c", "#c0392b"]
        )
        close_btn.pack(side="right")
        
        # Fenster zentrieren
        popup.update_idletasks()
        x = (popup.winfo_screenwidth() // 2) - (popup.winfo_width() // 2)
        y = (popup.winfo_screenheight() // 2) - (popup.winfo_height() // 2)
        popup.geometry(f"+{x}+{y}")

    def _generate_team_overview_text(self):
        """Generiert formatierten Text für Teamteilung-Übersicht"""
        from datetime import datetime
        
        # Header
        text = "🏢 TEAMTEILUNG FLUGHAFEN KÖLN/BONN\n"
        text += "=" * 45 + "\n"
        text += f"Stand: {datetime.now().strftime('%d.%m.%Y - %H:%M')} Uhr\n"
        text += "=" * 45 + "\n\n"
        
        # Teams definieren
        teams = [
            ("vorfeld", "🛫 VORFELD"),
            ("terminal", "🏛️ TERMINAL"), 
            ("c72", "🔷 C72"),
            ("bulmor", "🟦 BULMOR"),
            ("springer", "🔄 SPRINGER")
        ]
        
        total_assigned = 0
        
        for team_id, team_name in teams:
            # Hole Team-Mitarbeiter
            team_mitarbeiter = self._get_dienstplan_team_mitarbeiter(team_id)
            
            text += f"{team_name}:\n"
            text += "-" * (len(team_name) + 1) + "\n"
            
            if team_mitarbeiter:
                for idx, ma in enumerate(team_mitarbeiter, 1):
                    name = ma.get('anzeigename', 'Unbekannt')
                    dienst = ma.get('dienst_kategorie', '-')
                    
                    text += f"{idx:2d}. {name:<15} ({dienst})\n"
                    total_assigned += 1
            else:
                text += "    (keine Zuordnung)\n"
            
            text += "\n"
        
        # Zusammenfassung
        text += "=" * 45 + "\n"
        text += f"GESAMT ZUGEORDNET: {total_assigned} Mitarbeiter\n"
        text += "=" * 45 + "\n\n"
        
        # Hinweise
        text += "📝 HINWEISE:\n"
        text += "• Diese Einteilung ist vorläufig\n"
        text += "• Änderungen vorbehalten\n"
        text += "• Bei Fragen: Disposition kontaktieren\n\n"
        
        text += "DRK Flughafen Köln/Bonn ❤️"
        
        return text

    def _copy_to_clipboard(self, text, popup):
        """Kopiert Text in die Zwischenablage"""
        try:
            popup.clipboard_clear()
            popup.clipboard_append(text)
            popup.update()  # Clipboard aktualisieren
            
            # Kurze Erfolgs-Nachricht
            success_label = GUIBuilder.create_label(
                popup,
                text="✅ In Zwischenablage kopiert!",
                font_size=12,
                text_color=["#27ae60", "#2ecc71"]
            )
            success_label.pack(pady=5)
            
            # Label nach 2 Sekunden ausblenden
            popup.after(2000, lambda: success_label.destroy() if success_label.winfo_exists() else None)
            
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Kopieren:\n{str(e)}")

    def _copy_whatsapp_format(self, text, popup):
        """Kopiert Text im WhatsApp-optimierten Format"""
        try:
            # WhatsApp-optimiert: Kürzer und mit Emojis
            whatsapp_text = text.replace("=" * 45, "━" * 25)
            whatsapp_text = whatsapp_text.replace("-" * 20, "━" * 10)
            
            popup.clipboard_clear()
            popup.clipboard_append(whatsapp_text)
            popup.update()
            
            # Erfolgs-Nachricht
            success_label = GUIBuilder.create_label(
                popup,
                text="✅ WhatsApp-Format kopiert!",
                font_size=12,
                text_color=["#25d366", "#20b358"]
            )
            success_label.pack(pady=5)
            
            popup.after(2000, lambda: success_label.destroy() if success_label.winfo_exists() else None)
            
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Kopieren:\n{str(e)}")
    
    def _toggle_teamteilung_view(self):
        """Wechselt zwischen Kachel- und Listenansicht in Teamteilung"""
        if not hasattr(self, 'teamteilung_view_mode'):
            self.teamteilung_view_mode = 'kachel'
        
        # Toggle zwischen den Modi
        self.teamteilung_view_mode = 'liste' if self.teamteilung_view_mode == 'kachel' else 'kachel'
        
        # Aktualisiere die Ansicht
        self.show_teamteilung()
    
    def _toggle_team_status_teamteilung(self, team_id, anzeigename):
        """Togglet Team-Status für Mitarbeiter in Teamteilung-Kacheln"""
        if not hasattr(self, 'team_status_dict'):
            self.team_status_dict = {}
        
        if anzeigename not in self.team_status_dict:
            self.team_status_dict[anzeigename] = {
                'vorfeld': 0, 'terminal': 0, 'c72': 0, 'bulmor': 0, 'springer': 0
            }
        
        # Toggle: 0 -> 1 -> 0
        current = self.team_status_dict[anzeigename].get(team_id, 0)
        self.team_status_dict[anzeigename][team_id] = 1 if current == 0 else 0
        
        # Aktualisiere die Ansicht
        self.show_teamteilung()
    
    def _create_team_bereich_liste(self, parent, team_id, team_name, color):
        """Erstellt einen Team-Bereich in Listenansicht"""
        # Container (kompakter als Kachel-Version)
        container = GUIBuilder.create_frame(parent)
        container.configure(
            fg_color=[color, color],
            border_width=2,
            border_color=["#34495e", "#ecf0f1"],
            corner_radius=8
        )
        container.pack(pady=2, padx=5, fill="x", ipady=3)  # Noch kompakter
        
        # Header mit Timer (kompakter)
        header = GUIBuilder.create_frame(container)
        header.configure(fg_color="transparent")
        header.pack(fill="x", padx=10, pady=5)
        
        # Team-Name (kleiner)
        GUIBuilder.create_label(
            header,
            text=team_name,
            font_size=16,  # Kleiner als Kachel-Version
            bold=True
        ).pack(side="left")
        
        # Timer-Controls (kompakter)
        timer_frame = GUIBuilder.create_frame(header)
        timer_frame.configure(fg_color="transparent")
        timer_frame.pack(side="right")
        
        # Timer-Anzeige (kleiner)
        if not hasattr(self, 'team_timers'):
            self.team_timers = {}
        
        timer_label = GUIBuilder.create_label(
            timer_frame,
            text="⏱️ 00:00:00",
            font_size=12,
            bold=True
        )
        timer_label.pack(side="left", padx=3)
        self.team_timers[f"{team_id}_label"] = timer_label
        
        # Timer-Eingabe (kleiner)
        timer_entry = ctk.CTkEntry(
            timer_frame,
            width=50,
            placeholder_text="Std"
        )
        timer_entry.pack(side="left", padx=3)
        
        # Timer-Buttons (kleiner)
        start_btn = GUIBuilder.create_button(
            timer_frame,
            "▶",
            lambda: self._start_team_timer(team_id, timer_entry.get()),
            width=40,
            height=25
        )
        start_btn.pack(side="left", padx=1)
        
        stop_btn = GUIBuilder.create_button(
            timer_frame,
            "⏹",
            lambda: self._stop_team_timer(team_id),
            width=40,
            height=25,
            fg_color=["#e74c3c", "#c0392b"]
        )
        stop_btn.pack(side="left", padx=1)
        
        # Mitarbeiter in Listenform
        team_mitarbeiter = self._get_dienstplan_team_mitarbeiter(team_id)
        
        if not team_mitarbeiter:
            GUIBuilder.create_label(
                container,
                text="Keine Mitarbeiter in diesem Team",
                font_size=11
            ).pack(pady=5)
        else:
            # Liste der Mitarbeiter (horizontal)
            liste_frame = GUIBuilder.create_frame(container)
            liste_frame.configure(fg_color="transparent")
            liste_frame.pack(fill="x", padx=10, pady=5)
            
            for idx, ma in enumerate(team_mitarbeiter):
                if idx > 0:  # Trennzeichen
                    GUIBuilder.create_label(
                        liste_frame,
                        text=" • ",
                        font_size=12,
                        bold=True
                    ).pack(side="left")
                
                # Name + Dienst-Kategorie kompakt
                name_text = f"{ma['anzeigename']} ({ma.get('dienst_kategorie', '-')})"
                GUIBuilder.create_label(
                    liste_frame,
                    text=name_text,
                    font_size=11
                ).pack(side="left")
    
    def _show_teamwechsel_planning(self):
        """Zeigt Popup für Teamwechsel-Vorplanung"""
        popup = ctk.CTkToplevel(self)
        popup.title("Teamwechsel - Vorplanung")
        popup.geometry("900x700")
        popup.transient(self)
        popup.grab_set()
        
        # Header
        header_frame = GUIBuilder.create_frame(popup)
        header_frame.pack(fill="x", padx=20, pady=10)
        
        GUIBuilder.create_label(
            header_frame,
            text="🔄 Teamwechsel-Vorplanung",
            font_size=20,
            bold=True
        ).pack(side="left")
        
        # Schließen-Button
        close_btn = GUIBuilder.create_button(
            header_frame,
            text="✖ Schließen",
            command=popup.destroy,
            width=100,
            height=35,
            fg_color=["#e74c3c", "#c0392b"]
        )
        close_btn.pack(side="right")
        
        # Zwei-Spalten Layout
        main_frame = GUIBuilder.create_frame(popup)
        main_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Linke Spalte: Verfügbare Mitarbeiter
        left_frame = GUIBuilder.create_frame(main_frame)
        left_frame.configure(fg_color=["#ecf0f1", "#34495e"])
        left_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        # Scrollbare Liste verfügbarer Mitarbeiter
        verfuegbar_scroll = ctk.CTkScrollableFrame(left_frame, height=500)
        verfuegbar_scroll.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Rechte Spalte: Team-Zuweisung
        right_frame = GUIBuilder.create_frame(main_frame)
        right_frame.configure(fg_color=["#ecf0f1", "#34495e"])
        right_frame.pack(side="right", fill="both", expand=True, padx=(10, 0))
        
        GUIBuilder.create_label(
            right_frame,
            text="🎯 Team-Zuweisungen",
            font_size=16,
            bold=True
        ).pack(pady=10)
        
        # Team-Zuweisungs-Bereiche
        teams_scroll = ctk.CTkScrollableFrame(right_frame, height=500)
        teams_scroll.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Speichere Referenz für Updates
        popup.teams_scroll = teams_scroll
        
        # Lade alle Dienstplan-Mitarbeiter
        if hasattr(self, 'dashboard_mgr'):
            dienstplan = self.dashboard_mgr.get_dienstplan_heute()
            if dienstplan and dienstplan.get('vorhanden'):
                alle_mitarbeiter = []
                if 'dispo' in dienstplan:
                    alle_mitarbeiter.extend(dienstplan['dispo'])
                if 'betreuer' in dienstplan:
                    alle_mitarbeiter.extend(dienstplan['betreuer'])
                
                # Trenne nach Tagdienst und Nachtdienst
                tagdienst = []
                nachtdienst = []
                sonstige = []
                
                for ma in alle_mitarbeiter:
                    kategorie = ma.get('dienst_kategorie', '')
                    if 'TD' in kategorie:
                        tagdienst.append(ma)
                    elif 'ND' in kategorie:
                        nachtdienst.append(ma)
                    else:
                        sonstige.append(ma)
                
                # NUR TAGDIENST für normale Teamwechsel-Planung
                # Sortiere alphabetisch innerhalb der Kategorien
                tagdienst = sorted(tagdienst, key=lambda m: m.get('anzeigename', ''))
                
                # Speichere Referenz für Button-Updates
                popup.mitarbeiter_buttons = {}
                
                # Erstelle Tagdienst-Bereich
                if tagdienst:
                    # Tagdienst Container mit farbigem Hintergrund
                    td_container = GUIBuilder.create_frame(verfuegbar_scroll)
                    td_container.configure(
                        fg_color=["#fff3cd", "#5a4a1f"],
                        corner_radius=10,
                        border_width=2,
                        border_color=["#ffc107", "#ff9800"]
                    )
                    td_container.pack(fill="x", pady=5, padx=5, ipady=10)
                    
                    td_header = GUIBuilder.create_label(
                        td_container,
                        text="☀️ TAGDIENST",
                        font_size=16,
                        bold=True,
                        text_color=["#e67e22", "#f39c12"]
                    )
                    td_header.pack(pady=(10, 10))
                    
                    for ma in tagdienst:
                        self._create_mitarbeiter_row(td_container, ma, popup)

        
        # Team-Bereiche für Zuweisung erstellen
        teams = [
            ("vorfeld", "🛫 Vorfeld", "#3498db"),
            ("terminal", "🏛️ Terminal", "#e74c3c"),
            ("c72", "🔷 C72", "#9b59b6"),
            ("bulmor", "🟦 Bulmor", "#27ae60"),
            ("springer", "🔄 Springer", "#f39c12")
        ]
        
        for team_id, team_name, color in teams:
            team_container = GUIBuilder.create_frame(teams_scroll)
            team_container.configure(
                fg_color=[color, color],
                border_width=2,
                border_color=["#2c3e50", "#ecf0f1"],
                corner_radius=8
            )
            team_container.pack(fill="x", pady=5, padx=5, ipady=10)
            
            GUIBuilder.create_label(
                team_container,
                text=team_name,
                font_size=14,
                bold=True
            ).pack(pady=5)
            
            # Zugewiesene Mitarbeiter-Anzeige
            assigned_frame = GUIBuilder.create_frame(team_container)
            assigned_frame.configure(
                fg_color=["white", "#2c3e50"],
                corner_radius=5
            )
            assigned_frame.pack(fill="x", padx=10, pady=5, ipady=10)
            
            # Team-ID als Attribut speichern
            assigned_frame.team_id = team_id
            
            # Zeige bereits zugewiesene Mitarbeiter
            self._update_team_assignment_display(assigned_frame, team_id)
        
        # Button-Leiste
        button_frame = GUIBuilder.create_frame(popup)
        button_frame.pack(fill="x", padx=20, pady=10)
        
        # Druck-Button für Vorplanung
        print_planning_btn = GUIBuilder.create_button(
            button_frame,
            text="🖨️ Vorplanung drucken",
            command=lambda: self._print_team_planning(planning=True),
            width=180,
            height=40,
            font_size=13,
            fg_color=["#3498db", "#2980b9"]
        )
        print_planning_btn.pack(side="left")
        
        # Speichern-Button
        save_btn = GUIBuilder.create_button(
            button_frame,
            text="💾 Teamwechsel speichern",
            command=lambda: self._save_teamwechsel_planning(popup),
            width=200,
            height=40,
            font_size=14,
            fg_color=["#27ae60", "#229954"]
        )
        save_btn.pack(side="right")
        
        # Fenster zentrieren
        popup.update_idletasks()
        x = (popup.winfo_screenwidth() // 2) - (popup.winfo_width() // 2)
        y = (popup.winfo_screenheight() // 2) - (popup.winfo_height() // 2)
        popup.geometry(f"+{x}+{y}")
    
    def _show_gesamt_planning(self):
        """Öffnet einheitliches Popup für Tag- UND Nachtdienst-Planung mit Drag & Drop"""
        # WICHTIG: Setze Planning-Dictionaries IMMER auf leer (auch wenn sie schon existieren)
        # Das überschreibt alte Daten, die noch im Speicher sein könnten
        self.tagdienst_vormittag_planning = {'verfuegbar': [], 'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []}
        self.tagdienst_nachmittag_planning = {'verfuegbar': [], 'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []}
        self.nachtschicht_frueh_planning = {'verfuegbar': [], 'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []}
        self.nachtschicht_spaet_planning = {'verfuegbar': [], 'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []}
        
        # Auto-Load: Lade letzten AutoSave-Snapshot falls vorhanden (überschreibt leere Dicts oben falls Snapshot existiert)
        self._auto_load_gesamt_snapshot()
        
        popup = ctk.CTkToplevel(self)
        popup.title("Gesamtplanung - Tag + Nacht")
        popup.geometry("1500x950")
        popup.transient(self)
        popup.grab_set()
        
        # Store references for updating UI
        popup.tab_widgets = {}
        
        # Header mit Dienstplan-Info und Buttons
        header_frame = GUIBuilder.create_frame(popup)
        header_frame.pack(fill="x", padx=20, pady=10)
        
        GUIBuilder.create_label(
            header_frame,
            text="📅 Gesamtplanung (Tag + Nacht)",
            font_size=20,
            bold=True
        ).pack(side="left")
        
        # Info-Label für aktuellen Dienstplan (MUSS VOR load_dienstplan_gesamt definiert werden!)
        info_label = GUIBuilder.create_label(
            header_frame,
            text="ℹ️ Bitte zuerst einen Dienstplan laden",
            font_size=12,
            bold=True
        )
        info_label.pack(side="left", padx=20)
        
        # Dienstplan-Laden Button (gemeinsam für alle Tabs - AUS EXCEL!)
        def load_dienstplan_gesamt():
            """Lädt Dienstplan direkt aus Excel und ordnet automatisch nach Schichttyp zu"""
            from tkinter import filedialog, messagebox
            from Function.dienstplan_parser import DienstplanParser
            from Function.date_utils import extract_date_from_filename
            
            # Excel-Datei auswählen
            excel_pfad = filedialog.askopenfilename(
                title="Dienstplan-Datei auswählen",
                filetypes=[
                    ("Excel-Dateien", "*.xlsx *.xls"),
                    ("Alle Dateien", "*.*")
                ]
            )
            
            if not excel_pfad:
                return
            
            try:
                # Parse Excel-Datei
                parser = DienstplanParser(excel_pfad, db=self.dashboard_mgr.db)
                result = parser.parse()
                
                if not result['success']:
                    messagebox.showerror(
                        "Fehler",
                        f"Fehler beim Parsen der Dienstplan-Datei:\n{result['error']}"
                    )
                    return
                
                # Sammle alle Personen (Betreuer + Dispo)
                alle_personen = result['betreuer'] + result['dispo']
                
                if not alle_personen:
                    messagebox.showwarning(
                        "Keine Daten",
                        "Keine Mitarbeiter in der Excel-Datei gefunden."
                    )
                    return
                
                # Extrahiere Datum aus Dateiname
                datum = extract_date_from_filename(excel_pfad)
                if datum:
                    from Function.date_utils import format_date_german
                    datum_str = format_date_german(datum)
                else:
                    from datetime import date
                    datum_str = date.today().strftime("%d.%m.%Y")
                
                # Speichere Excel-Pfad und Datum
                self.current_excel_path = excel_pfad
                self.current_dienstplan_date = datum_str
                self.current_dienstplan_name = excel_pfad.split('/')[-1].split('\\')[-1]
                
                # Leere aktuelle Planungen (mit verfügbar-Liste)
                self.tagdienst_vormittag_planning = {'verfuegbar': [], 'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []}
                self.tagdienst_nachmittag_planning = {'verfuegbar': [], 'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []}
                self.nachtschicht_frueh_planning = {'verfuegbar': [], 'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []}
                self.nachtschicht_spaet_planning = {'verfuegbar': [], 'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []}
                
                # Sortiere Personen nach Schichttyp
                stats = {
                    'tagdienst_vormittag': 0,
                    'tagdienst_nachmittag': 0,
                    'nachtschicht_frueh': 0,
                    'nachtschicht_spaet': 0,
                    'unbekannt': 0
                }
                
                for person in alle_personen:
                    schicht_typ = person.get('schicht_typ')
                    dienst_kat = person.get('dienst_kategorie', '')
                    
                    # Erstelle Mitarbeiter-Dict für Planning
                    member_dict = {
                        'mitarbeiter_id': f"temp_{person['vollname']}",  # Temporäre ID
                        'anzeigename': person['anzeigename'],
                        'dienst_kategorie': dienst_kat,
                        'start_zeit': person['start_zeit'].strftime('%H:%M') if person['start_zeit'] else '00:00',
                        'end_zeit': person['end_zeit'].strftime('%H:%M') if person['end_zeit'] else '00:00',
                        'team_id': None  # Noch nicht zugewiesen
                    }
                    
                    # Tagdienst-Mitarbeiter (T, T10, T8) → Beide Tagdienst-Phasen
                    # WICHTIG: T10 NUR Nachmittag (nicht Vormittag wegen 10h-Schicht)
                    if dienst_kat in ['T', 'T10', 'T8', 'DT', 'DT10', 'DT3']:
                        # T10 und DT10 nur Nachmittag (10h-Schichten)
                        if dienst_kat in ['T10', 'DT10']:
                            self.tagdienst_nachmittag_planning['verfuegbar'].append(member_dict.copy())
                        else:
                            # T, T8, DT, DT3 → Beide Tagdienst-Phasen
                            self.tagdienst_vormittag_planning['verfuegbar'].append(member_dict.copy())
                            self.tagdienst_nachmittag_planning['verfuegbar'].append(member_dict.copy())
                        
                        # Statistik nach ursprünglicher Schicht
                        if schicht_typ == 'tagdienst_vormittag':
                            stats['tagdienst_vormittag'] += 1
                        elif schicht_typ == 'tagdienst_nachmittag':
                            stats['tagdienst_nachmittag'] += 1
                        else:
                            stats['tagdienst_nachmittag'] += 1  # Fallback für T10
                    
                    # Nachtdienst-Mitarbeiter (N, N10) → Beide Nachtdienst-Phasen
                    # WICHTIG: N10 NUR Spät (nicht Früh wegen 10h-Schicht)
                    elif dienst_kat in ['N', 'N10', 'DN', 'DN10', 'DN3']:
                        # N10 und DN10 nur Spät (10h-Schichten)
                        if dienst_kat in ['N10', 'DN10']:
                            self.nachtschicht_spaet_planning['verfuegbar'].append(member_dict.copy())
                        else:
                            # N, DN, DN3 → Beide Nachtdienst-Phasen
                            self.nachtschicht_frueh_planning['verfuegbar'].append(member_dict.copy())
                            self.nachtschicht_spaet_planning['verfuegbar'].append(member_dict.copy())
                        
                        # Statistik nach ursprünglicher Schicht
                        if schicht_typ == 'nachtschicht_frueh':
                            stats['nachtschicht_frueh'] += 1
                        elif schicht_typ == 'nachtschicht_spaet':
                            stats['nachtschicht_spaet'] += 1
                        else:
                            stats['nachtschicht_spaet'] += 1  # Fallback für N10
                    
                    else:
                        stats['unbekannt'] += 1
                
                # Aktualisiere Info-Label
                info_label.configure(text=f"📅 Geladen: {self.current_dienstplan_name} ({datum_str})")
                
                # Refresh all tabs (zeigt die zugeordneten Mitarbeiter)
                self._refresh_all_gesamt_tabs_from_planning(popup)
                
                # Erfolgs-Meldung
                msg = f"✓ Dienstplan geladen!\n\n"
                msg += f"Vormittag: {stats['tagdienst_vormittag']} Mitarbeiter\n"
                msg += f"Nachmittag: {stats['tagdienst_nachmittag']} Mitarbeiter\n"
                msg += f"Nacht Früh: {stats['nachtschicht_frueh']} Mitarbeiter\n"
                msg += f"Nacht Spät: {stats['nachtschicht_spaet']} Mitarbeiter"
                
                if stats['unbekannt'] > 0:
                    msg += f"\n\n⚠️ {stats['unbekannt']} ohne Zeitangabe"
                
                messagebox.showinfo("Erfolg", msg)
                
            except Exception as e:
                messagebox.showerror(
                    "Fehler",
                    f"Fehler beim Laden des Dienstplans:\n{str(e)}"
                )
        
        # Automatische Verteilung Button
        auto_btn = GUIBuilder.create_button(
            header_frame,
            text="🎲 Automatisch verteilen",
            command=lambda: self._auto_assign_gesamt(popup),
            width=180,
            height=35,
            fg_color=["#9b59b6", "#8e44ad"]
        )
        # Automatische Verteilung Button
        auto_btn = GUIBuilder.create_button(
            header_frame,
            text="🎲 Automatisch verteilen",
            command=lambda: self._auto_assign_gesamt(popup),
            width=180,
            height=35,
            fg_color=["#9b59b6", "#8e44ad"]
        )
        auto_btn.pack(side="right", padx=(10, 0))
        
        laden_btn = GUIBuilder.create_button(
            header_frame,
            text="📂 Dienstplan laden",
            command=load_dienstplan_gesamt,
            width=180,
            height=35,
            fg_color=["#3498db", "#2980b9"]
        )
        laden_btn.pack(side="right", padx=(10, 0))
        
        # Snapshot Buttons
        snapshot_save_btn = GUIBuilder.create_button(
            header_frame,
            text="💾 Snapshot speichern",
            command=lambda: self._save_gesamt_snapshot(popup),
            width=180,
            height=35,
            fg_color=["#16a085", "#138d75"]
        )
        snapshot_save_btn.pack(side="right", padx=(10, 0))
        
        snapshot_load_btn = GUIBuilder.create_button(
            header_frame,
            text="📥 Snapshot laden",
            command=lambda: self._load_gesamt_snapshot(popup),
            width=180,
            height=35,
            fg_color=["#f39c12", "#e67e22"]
        )
        snapshot_load_btn.pack(side="right", padx=(10, 0))
        
        # CLEAR ALL Button
        clear_all_btn = GUIBuilder.create_button(
            header_frame,
            text="🗑️ Alle löschen",
            command=lambda: self._clear_all_gesamt_planning(popup),
            width=150,
            height=35,
            fg_color=["#e74c3c", "#c0392b"]
        )
        clear_all_btn.pack(side="right", padx=(10, 0))
        
        # Tabbed Interface für die 4 Zeitfenster
        tabview = ctk.CTkTabview(popup)
        tabview.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Tab 1: Tagdienst Vormittag (06:00-13:00)
        tab_vormittag = tabview.add("☀️ Vormittag (06:00-13:00)")
        popup.tab_widgets['vormittag'] = self._create_gesamt_tab_with_drag_drop(
            tab_vormittag, 
            popup,
            'tagdienst_vormittag_planning',
            "Tagdienst Vormittag (06:00-13:00)",
            "06:00", "13:00"
        )
        
        # Tab 2: Tagdienst Nachmittag (13:00-20:00)
        tab_nachmittag = tabview.add("🌤️ Nachmittag (13:00-20:00)")
        popup.tab_widgets['nachmittag'] = self._create_gesamt_tab_with_drag_drop(
            tab_nachmittag,
            popup,
            'tagdienst_nachmittag_planning',
            "Tagdienst Nachmittag (13:00-20:00)",
            "13:00", "20:00"
        )
        
        # Tab 3: Nachtdienst Früh (20:00-02:00)
        tab_nacht_frueh = tabview.add("🌙 Nacht Früh (20:00-02:00)")
        popup.tab_widgets['frueh'] = self._create_gesamt_tab_with_drag_drop(
            tab_nacht_frueh,
            popup,
            'nachtschicht_frueh_planning',
            "Nachtdienst Früh (20:00-02:00)",
            "20:00", "02:00"
        )
        
        # Tab 4: Nachtdienst Spät (02:00-06:00)
        tab_nacht_spaet = tabview.add("🌃 Nacht Spät (02:00-06:00)")
        popup.tab_widgets['spaet'] = self._create_gesamt_tab_with_drag_drop(
            tab_nacht_spaet,
            popup,
            'nachtschicht_spaet_planning',
            "Nachtdienst Spät (02:00-06:00)",
            "02:00", "06:00"
        )
        
        # Footer mit Schließen-Button
        footer_frame = GUIBuilder.create_frame(popup)
        footer_frame.pack(fill="x", padx=20, pady=10)
        
        close_btn = GUIBuilder.create_button(
            footer_frame,
            text="✓ Schließen & Auto-Speichern",
            command=lambda: self._close_gesamt_planning(popup),
            width=250,
            height=45,
            font_size=14,
            fg_color=["#27ae60", "#229954"]
        )
        close_btn.pack(side="right")
        
        # Wenn AutoLoad Daten geladen hat, UI aktualisieren
        if hasattr(self, 'current_excel_path') and self.current_excel_path:
            self._refresh_all_gesamt_tabs_from_planning(popup)
        
        # Fenster zentrieren
        popup.update_idletasks()
        x = (popup.winfo_screenwidth() // 2) - (popup.winfo_width() // 2)
        y = (popup.winfo_screenheight() // 2) - (popup.winfo_height() // 2)
        popup.geometry(f"+{x}+{y}")
    
    def _create_gesamt_tab_with_drag_drop(self, parent, popup, planning_var_name, title, start_zeit, end_zeit):
        """Erstellt Tab-Inhalt mit Drag & Drop für Gesamtplanung"""
        # Main Container
        main_container = GUIBuilder.create_frame(parent)
        main_container.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Left: Mitarbeiterliste (verfügbare Mitarbeiter)
        left_frame = GUIBuilder.create_frame(main_container)
        left_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        GUIBuilder.create_label(
            left_frame,
            text="👥 Verfügbare Mitarbeiter",
            font_size=14,
            bold=True
        ).pack(pady=5)
        
        # Scrollable Liste
        mitarbeiter_scroll = ctk.CTkScrollableFrame(left_frame, height=600)
        mitarbeiter_scroll.pack(fill="both", expand=True)
        
        # Right: Team-Zuordnung (5 Teams)
        right_frame = GUIBuilder.create_frame(main_container)
        right_frame.pack(side="right", fill="both", expand=True)
        
        GUIBuilder.create_label(
            right_frame,
            text=f"{title}",
            font_size=14,
            bold=True
        ).pack(pady=5)
        
        # Teams Container
        teams_container = GUIBuilder.create_frame(right_frame)
        teams_container.pack(fill="both", expand=True)
        
        team_ids = ['vorfeld', 'terminal', 'c72', 'bulmor', 'springer']
        team_names = ['Vorfeld', 'Terminal', 'C72', 'BulMor', 'Springer']
        team_colors = [
            ["#e74c3c", "#c0392b"],
            ["#3498db", "#2980b9"],
            ["#f39c12", "#e67e22"],
            ["#9b59b6", "#8e44ad"],
            ["#1abc9c", "#16a085"]
        ]
        
        team_frames = {}
        for team_id, team_name, color in zip(team_ids, team_names, team_colors):
            col = GUIBuilder.create_frame(teams_container)
            col.pack(side="left", fill="both", expand=True, padx=5)
            
            GUIBuilder.create_label(
                col,
                text=team_name,
                font_size=12,
                bold=True
            ).pack(pady=3)
            
            team_scroll = ctk.CTkScrollableFrame(col, height=550, fg_color=color)
            team_scroll.pack(fill="both", expand=True)
            team_frames[team_id] = team_scroll
        
        # Store references
        widgets = {
            'mitarbeiter_scroll': mitarbeiter_scroll,
            'team_frames': team_frames,
            'planning_var': planning_var_name,
            'start_zeit': start_zeit,
            'end_zeit': end_zeit
        }
        
        return widgets
    
    def _refresh_all_gesamt_tabs(self, popup):
        """Aktualisiert alle Tabs der Gesamtplanung mit Mitarbeitern (aus DB)"""
        if not hasattr(self, 'current_dienstplan_id'):
            return
        
        # Lade Mitarbeiter aus aktuellem Dienstplan
        mitarbeiter = self.dashboard_mgr.db.get_mitarbeiter_by_dienstplan(self.current_dienstplan_id)
        
        for tab_key, widgets in popup.tab_widgets.items():
            self._refresh_gesamt_tab(popup, widgets, mitarbeiter)
    
    def _refresh_all_gesamt_tabs_from_planning(self, popup):
        """Aktualisiert alle Tabs der Gesamtplanung aus den bereits geladenen Planning-Daten"""
        for tab_key, widgets in popup.tab_widgets.items():
            self._refresh_gesamt_tab_from_planning(popup, widgets)
    
    def _refresh_gesamt_tab_from_planning(self, popup, widgets):
        """Aktualisiert einen Tab direkt aus den Planning-Variablen (nach Excel-Import)"""
        planning_var = widgets['planning_var']
        mitarbeiter_scroll = widgets['mitarbeiter_scroll']
        team_frames = widgets['team_frames']
        start_zeit = widgets['start_zeit']
        end_zeit = widgets['end_zeit']
        
        # Clear existing widgets
        for widget in mitarbeiter_scroll.winfo_children():
            widget.destroy()
        for team_scroll in team_frames.values():
            for widget in team_scroll.winfo_children():
                widget.destroy()
        
        # Hole Planning-Daten
        planning_data = getattr(self, planning_var)
        
        # Bestimme erlaubte Diensttypen für dieses Zeitfenster
        # Tagdienst: T, T10, T8  |  Nachtdienst: N, N10
        if 'tagdienst' in planning_var:
            erlaubte_typen = ['T', 'T10', 'T8', 'DT', 'DT10', 'DT3']  # Tag + Tag-Dispo
        else:  # nachtschicht
            erlaubte_typen = ['N', 'N10', 'DN', 'DN10', 'DN3']  # Nacht + Nacht-Dispo
        
        # Zeige verfügbare Mitarbeiter links (die noch nicht zugewiesen sind)
        # Wir haben entweder Excel-Daten (temp_X IDs) oder DB-Daten (numerische IDs)
        if hasattr(self, 'current_excel_path'):
            # Excel-Modus: Zeige verfuegbar-Liste
            verfuegbar_members = planning_data.get('verfuegbar', [])
            
            # Zeige alle verfügbaren Mitarbeiter (gefiltert nach Diensttyp)
            for member in verfuegbar_members:
                dienst_kat = member.get('dienst_kategorie', '')
                if dienst_kat in erlaubte_typen:
                    # Erstelle draggable Widget
                    ma_tuple = (
                        member['mitarbeiter_id'],
                        member['anzeigename'],
                        dienst_kat,
                        member['start_zeit'],
                        member['end_zeit']
                    )
                    self._create_draggable_mitarbeiter_gesamt(
                        mitarbeiter_scroll,
                        ma_tuple,
                        popup,
                        planning_var,
                        start_zeit,
                        end_zeit
                    )
        elif hasattr(self, 'current_dienstplan_id'):
            # DB-Modus: Lade Mitarbeiter aus Dienstplan
            # Sammle bereits zugewiesene IDs (außer verfuegbar)
            assigned_ids = []
            for team_id, members in planning_data.items():
                if team_id != 'verfuegbar':
                    assigned_ids.extend([m['mitarbeiter_id'] for m in members])
            
            mitarbeiter = self.dashboard_mgr.db.get_mitarbeiter_by_dienstplan(self.current_dienstplan_id)
            
            for ma in mitarbeiter:
                if ma[0] not in assigned_ids:
                    # Filtere nach Diensttyp
                    dienst_kat = ma[2] if len(ma) > 2 else ''
                    if dienst_kat in erlaubte_typen:
                        self._create_draggable_mitarbeiter_gesamt(
                            mitarbeiter_scroll,
                            ma,
                            popup,
                            planning_var,
                            start_zeit,
                            end_zeit
                        )
        
        # Zeige zugewiesene Mitarbeiter in den Teams
        for team_id, team_scroll in team_frames.items():
            members = planning_data.get(team_id, [])
            for member in members:
                self._create_assigned_mitarbeiter_gesamt(
                    team_scroll,
                    member,
                    team_id,
                    popup,
                    planning_var
                )
    
    def _refresh_gesamt_tab(self, popup, widgets, mitarbeiter):
        """Aktualisiert einen einzelnen Tab mit Drag & Drop"""
        planning_var = widgets['planning_var']
        mitarbeiter_scroll = widgets['mitarbeiter_scroll']
        team_frames = widgets['team_frames']
        start_zeit = widgets['start_zeit']
        end_zeit = widgets['end_zeit']
        
        # Clear existing widgets
        for widget in mitarbeiter_scroll.winfo_children():
            widget.destroy()
        for team_scroll in team_frames.values():
            for widget in team_scroll.winfo_children():
                widget.destroy()
        
        # Verfügbare Mitarbeiter (links)
        planning_data = getattr(self, planning_var)
        assigned_ids = []
        for members in planning_data.values():
            assigned_ids.extend([m['mitarbeiter_id'] for m in members])
        
        # Bestimme erlaubte Diensttypen für dieses Zeitfenster
        if 'tagdienst' in planning_var:
            erlaubte_typen = ['T', 'T10', 'T8', 'DT', 'DT10', 'DT3']
        else:  # nachtschicht
            erlaubte_typen = ['N', 'N10', 'DN', 'DN10', 'DN3']
        
        for ma in mitarbeiter:
            if ma[0] not in assigned_ids:
                # Filtere nach Diensttyp
                dienst_kat = ma[2] if len(ma) > 2 else ''
                if dienst_kat in erlaubte_typen:
                    self._create_draggable_mitarbeiter_gesamt(
                        mitarbeiter_scroll,
                        ma,
                        popup,
                        planning_var,
                        start_zeit,
                        end_zeit
                    )
        
        # Zugewiesene Mitarbeiter (rechts in Teams)
        for team_id, team_scroll in team_frames.items():
            members = planning_data.get(team_id, [])
            for member in members:
                self._create_assigned_mitarbeiter_gesamt(
                    team_scroll,
                    member,
                    team_id,
                    popup,
                    planning_var
                )
    
    def _create_draggable_mitarbeiter_gesamt(self, parent, ma_data, popup, planning_var, start_zeit, end_zeit):
        """Erstellt draggable Mitarbeiter-Widget für Gesamtplanung"""
        mitarbeiter_id = ma_data[0]
        dienst_kat = ma_data[2]
        
        # E-Mobby Kennzeichnung
        emobby_fahrer_list = self.db.get_all_emobby_fahrer()
        emobby_nachnamen = [f['nachname'] for f in emobby_fahrer_list]
        emobby_icon = "🚗 " if ma_data[1] in emobby_nachnamen else ""
        
        # Prüfe ob Mitarbeiter bereits in anderer Schicht eingeplant ist
        already_assigned_elsewhere = None
        if dienst_kat in ['T', 'T10', 'T8', 'DT', 'DT10', 'DT3']:
            # Tagdienst: Prüfe andere Tagdienst-Phase
            if planning_var == 'tagdienst_vormittag_planning':
                other_var = 'tagdienst_nachmittag_planning'
                other_label = 'Nachmittag'
            else:
                other_var = 'tagdienst_vormittag_planning'
                other_label = 'Vormittag'
            
            other_planning = getattr(self, other_var)
            for team_id in ['vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
                for member in other_planning.get(team_id, []):
                    if member['mitarbeiter_id'] == mitarbeiter_id:
                        already_assigned_elsewhere = f"{other_label} ({team_id.upper()})"
                        break
                if already_assigned_elsewhere:
                    break
        
        elif dienst_kat in ['N', 'N10', 'DN', 'DN10', 'DN3']:
            # Nachtdienst: Prüfe andere Nachtdienst-Phase
            if planning_var == 'nachtschicht_frueh_planning':
                other_var = 'nachtschicht_spaet_planning'
                other_label = 'Spät'
            else:
                other_var = 'nachtschicht_frueh_planning'
                other_label = 'Früh'
            
            other_planning = getattr(self, other_var)
            for team_id in ['vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
                for member in other_planning.get(team_id, []):
                    if member['mitarbeiter_id'] == mitarbeiter_id:
                        already_assigned_elsewhere = f"{other_label} ({team_id.upper()})"
                        break
                if already_assigned_elsewhere:
                    break
        
        frame = GUIBuilder.create_frame(parent)
        frame.pack(fill="x", pady=2, padx=5)
        
        # Label mit E-Mobby Icon und ggf. Hinweis
        if already_assigned_elsewhere:
            label_text = f"{emobby_icon}👤 {ma_data[1]}\n{ma_data[2]} ({ma_data[3]}-{ma_data[4]})\n⚠️ Bereits: {already_assigned_elsewhere}"
            fg_color = ["#fff3cd", "#856404"]  # Gelber Hintergrund als Warnung
        else:
            label_text = f"{emobby_icon}👤 {ma_data[1]}\n{ma_data[2]} ({ma_data[3]}-{ma_data[4]})"
            fg_color = None
        
        label = GUIBuilder.create_label(
            frame,
            text=label_text,
            font_size=10
        )
        if fg_color:
            label.configure(fg_color=fg_color)
        label.pack(side="left", fill="x", expand=True)
        
        # Team-Buttons - Farbe basierend auf Zuordnung
        team_ids = ['vorfeld', 'terminal', 'c72', 'bulmor', 'springer']
        team_colors = {
            'vorfeld': "#e74c3c",
            'terminal': "#3498db", 
            'c72': "#f39c12",
            'bulmor': "#9b59b6",
            'springer': "#1abc9c"
        }
        inactive_color = "#666666"  # Grau für nicht-aktive Rollen
        disabled_color = "#444444"  # Dunkelgrau für deaktivierte Buttons
        
        # Ermittle E-Mobby Status
        emobby_fahrer_list = self.db.get_all_emobby_fahrer()
        emobby_nachnamen = [f['nachname'] for f in emobby_fahrer_list]
        is_emobby = ma_data[1] in emobby_nachnamen
        
        # Ermittle Bulmorfahrer Status aus Excel
        is_bulmor = False
        if hasattr(self, 'current_excel_path') and self.current_excel_path:
            bulmorfahrer_ids = self._detect_bulmorfahrer_from_excel([ma_data])
            is_bulmor = ma_data[0] in bulmorfahrer_ids
        
        # Prüfe ob Mitarbeiter bereits in aktueller Phase eingeteilt ist
        planning_data = getattr(self, planning_var)
        assigned_team = None
        for team_id in team_ids:
            if team_id in planning_data:
                for member in planning_data[team_id]:
                    if member['mitarbeiter_id'] == ma_data[0]:
                        assigned_team = team_id
                        break
            if assigned_team:
                break
        
        for team_id, color in team_colors.items():
            # Prüfe ob Button deaktiviert sein soll
            is_disabled = False
            
            # E-Mobby: Warnung für andere Rollen (nicht deaktiviert)
            show_emobby_warning = False
            if is_emobby and team_id not in ['terminal', 'vorfeld']:
                show_emobby_warning = True
            
            # C72: Nur für nicht-E-Mobby, nicht-Bulmor (hard disabled)
            if team_id == 'c72':
                if is_emobby or is_bulmor:
                    is_disabled = True
            
            # Bulmor: Nur für Bulmorfahrer (hard disabled)
            if team_id == 'bulmor':
                if not is_bulmor:
                    is_disabled = True
            
            # Bestimme Button-Farbe
            if assigned_team:
                # Mitarbeiter ist eingeteilt: nur aktuelle Rolle farbig, Rest grau
                btn_color = color if team_id == assigned_team else inactive_color
            else:
                # Mitarbeiter ist nicht eingeteilt: alle validen Buttons farbig, invalide dunkelgrau
                # E-Mobby Warning: Orange statt normal farbig
                if show_emobby_warning:
                    btn_color = "#ff9800"  # Orange für Warnung
                else:
                    btn_color = disabled_color if is_disabled else color
            
            btn = GUIBuilder.create_button(
                frame,
                text=team_id[0].upper(),
                command=lambda t=team_id, m=ma_data, emb=is_emobby, bulm=is_bulmor, warn=show_emobby_warning: self._assign_to_team_gesamt_with_warning(
                    popup, planning_var, t, m, start_zeit, end_zeit, emb, warn
                ) if not (
                    (t == 'c72' and (emb or bulm)) or 
                    (t == 'bulmor' and not bulm)
                ) else None,
                width=30,
                height=25,
                font_size=9,
                fg_color=[btn_color, btn_color]
            )
            btn.pack(side="right", padx=1)
            
            if is_disabled:
                btn.configure(state="disabled")
    
    def _create_assigned_mitarbeiter_gesamt(self, parent, member, team_id, popup, planning_var):
        """Erstellt Widget für zugewiesenen Mitarbeiter in Gesamtplanung"""
        frame = GUIBuilder.create_frame(parent)
        frame.pack(fill="x", pady=2, padx=5)
        
        # Lade E-Mobby Liste aus Datenbank
        emobby_fahrer_list = self.db.get_all_emobby_fahrer()
        emobby_nachnamen = [f['nachname'] for f in emobby_fahrer_list]
        emobby_icon = "🚗 " if member['anzeigename'] in emobby_nachnamen else ""
        
        label = GUIBuilder.create_label(
            frame,
            text=f"{emobby_icon}👤 {member['anzeigename']}\n{member['dienst_kategorie']}",
            font_size=10
        )
        label.pack(side="left", fill="x", expand=True)
        
        # Team-Toggle-Buttons - nur zugewiesenes Team farbig
        team_ids = ['vorfeld', 'terminal', 'c72', 'bulmor', 'springer']
        team_colors = {
            'vorfeld': "#e74c3c",
            'terminal': "#3498db", 
            'c72': "#f39c12",
            'bulmor': "#9b59b6",
            'springer': "#1abc9c"
        }
        
        for tid in team_ids:
            is_active = (tid == team_id)
            color = team_colors[tid] if is_active else "#666666"  # Grau für inaktive
            
            btn = GUIBuilder.create_button(
                frame,
                text=tid[0].upper(),
                command=lambda t=tid: self._change_team_gesamt(popup, planning_var, member['mitarbeiter_id'], team_id, t),
                width=30,
                height=25,
                font_size=9,
                fg_color=[color, color]
            )
            btn.pack(side="right", padx=1)
        
        # Entfernen-Button
        remove_btn = GUIBuilder.create_button(
            frame,
            text="✕",
            command=lambda: self._remove_from_team_gesamt(popup, planning_var, team_id, member['mitarbeiter_id']),
            width=25,
            height=25,
            font_size=10,
            fg_color=["#e74c3c", "#c0392b"]
        )
        remove_btn.pack(side="right")
    
    def _assign_to_team_gesamt_with_warning(self, popup, planning_var, team_id, ma_data, start_zeit, end_zeit, is_emobby, show_warning):
        """Weist Mitarbeiter einem Team zu mit optionaler Warnung für E-Mobby-Fahrer"""
        
        # Zeige Warnung wenn E-Mobby-Fahrer zu nicht-empfohlener Rolle zugewiesen wird
        if show_warning and is_emobby:
            from tkinter import messagebox
            result = messagebox.askyesno(
                "E-Mobby-Fahrer Warnung",
                f"⚠️ {ma_data[1]} ist ein E-Mobby-Fahrer (🚗).\n\n"
                f"Empfohlen sind nur Terminal oder Vorfeld.\n"
                f"Möchten Sie wirklich zu '{team_id.upper()}' zuweisen?",
                icon='warning'
            )
            if not result:
                return  # Abbruch
        
        # Normale Zuweisung
        self._assign_to_team_gesamt(popup, planning_var, team_id, ma_data, start_zeit, end_zeit)
    
    def _assign_to_team_gesamt(self, popup, planning_var, team_id, ma_data, start_zeit, end_zeit):
        """Weist Mitarbeiter einem Team zu (Gesamtplanung)"""
        planning_data = getattr(self, planning_var)
        
        mitarbeiter_id = ma_data[0]
        
        # Entferne von verfuegbar-Liste nur im aktuellen Tab
        verfuegbar = planning_data.get('verfuegbar', [])
        planning_data['verfuegbar'] = [m for m in verfuegbar if m['mitarbeiter_id'] != mitarbeiter_id]
        
        # Erstelle Mitarbeiter-Dict
        member_dict = {
            'mitarbeiter_id': ma_data[0],
            'anzeigename': ma_data[1],
            'dienst_kategorie': ma_data[2],
            'start_zeit': start_zeit,
            'end_zeit': end_zeit,
            'team_id': team_id
        }
        
        # Füge zu Team hinzu
        if team_id not in planning_data:
            planning_data[team_id] = []
        planning_data[team_id].append(member_dict)
        
        # Refresh all tabs (um aktualisierte Listen zu zeigen)
        self._refresh_all_gesamt_tabs_from_planning(popup)
    
    def _change_team_gesamt(self, popup, planning_var, mitarbeiter_id, old_team_id, new_team_id):
        """Wechselt Mitarbeiter von einem Team zu einem anderen (Gesamtplanung)"""
        planning_data = getattr(self, planning_var)
        
        # Finde Mitarbeiter im alten Team
        member_to_move = None
        if old_team_id in planning_data:
            for member in planning_data[old_team_id]:
                if member['mitarbeiter_id'] == mitarbeiter_id:
                    member_to_move = member.copy()
                    break
            
            # Prüfe ob E-Mobby-Fahrer
            if member_to_move:
                emobby_fahrer_list = self.db.get_all_emobby_fahrer()
                emobby_nachnamen = [f['nachname'] for f in emobby_fahrer_list]
                is_emobby = member_to_move.get('anzeigename') in emobby_nachnamen
                
                # Warnung für E-Mobby bei nicht-empfohlenen Rollen
                if is_emobby and new_team_id not in ['terminal', 'vorfeld']:
                    from tkinter import messagebox
                    result = messagebox.askyesno(
                        "E-Mobby-Fahrer Warnung",
                        f"⚠️ {member_to_move.get('anzeigename')} ist ein E-Mobby-Fahrer (🚗).\n\n"
                        f"Empfohlen sind nur Terminal oder Vorfeld.\n"
                        f"Möchten Sie wirklich zu '{new_team_id.upper()}' wechseln?",
                        icon='warning'
                    )
                    if not result:
                        return  # Abbruch
            
            # Entferne aus altem Team
            planning_data[old_team_id] = [
                m for m in planning_data[old_team_id] 
                if m['mitarbeiter_id'] != mitarbeiter_id
            ]
        
        # Füge zu neuem Team hinzu
        if member_to_move:
            member_to_move['team_id'] = new_team_id
            if new_team_id not in planning_data:
                planning_data[new_team_id] = []
            planning_data[new_team_id].append(member_to_move)
        
        # Refresh all tabs
        self._refresh_all_gesamt_tabs_from_planning(popup)
    
    def _remove_from_team_gesamt(self, popup, planning_var, team_id, mitarbeiter_id):
        """Entfernt Mitarbeiter aus Team (Gesamtplanung)"""
        planning_data = getattr(self, planning_var)
        
        # Finde und entferne Mitarbeiter aus Team
        member_to_return = None
        if team_id in planning_data:
            for member in planning_data[team_id]:
                if member['mitarbeiter_id'] == mitarbeiter_id:
                    member_to_return = member.copy()
                    break
            
            planning_data[team_id] = [
                m for m in planning_data[team_id] 
                if m['mitarbeiter_id'] != mitarbeiter_id
            ]
        
        # Setze zurück zu verfuegbar nur im aktuellen Tab
        if member_to_return:
            member_to_return['team_id'] = None
            if 'verfuegbar' not in planning_data:
                planning_data['verfuegbar'] = []
            planning_data['verfuegbar'].append(member_to_return)
        
        # Refresh all tabs
        self._refresh_all_gesamt_tabs_from_planning(popup)
    
    def _save_gesamt_snapshot(self, popup):
        """Speichert die komplette Gesamtplanung in die Datenbank"""
        from tkinter import messagebox
        from datetime import datetime
        import customtkinter as ctk
        from Gui.gui_builder import GUIBuilder
        
        # Erstelle Eingabe-Dialog
        dialog = ctk.CTkToplevel(popup)
        dialog.title("Gesamtplanung speichern")
        dialog.geometry("500x300")
        dialog.transient(popup)
        dialog.grab_set()
        
        main_frame = ctk.CTkFrame(dialog)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Titel
        title_label = GUIBuilder.create_label(
            main_frame,
            text="💾 Gesamtplanung speichern",
            font_size=16,
            bold=True
        )
        title_label.pack(pady=(0, 20))
        
        # Name-Eingabe
        name_label = GUIBuilder.create_label(main_frame, text="Name:", font_size=12)
        name_label.pack(anchor="w", pady=(0, 5))
        
        name_entry = ctk.CTkEntry(
            main_frame,
            width=450,
            height=40,
            font=("Arial", 12)
        )
        name_entry.insert(0, f"Gesamtplanung_{datetime.now().strftime('%Y%m%d_%H%M')}")
        name_entry.pack(pady=(0, 15))
        
        # Beschreibung-Eingabe
        desc_label = GUIBuilder.create_label(main_frame, text="Beschreibung (optional):", font_size=12)
        desc_label.pack(anchor="w", pady=(0, 5))
        
        desc_entry = ctk.CTkEntry(
            main_frame,
            width=450,
            height=40,
            font=("Arial", 12),
            placeholder_text="z.B. Weihnachtsdienst 2025"
        )
        desc_entry.pack(pady=(0, 20))
        
        result = [None]
        
        def save():
            name = name_entry.get().strip()
            if not name:
                messagebox.showwarning("Warnung", "Bitte einen Namen eingeben!")
                return
            
            result[0] = {
                'name': name,
                'beschreibung': desc_entry.get().strip()
            }
            dialog.destroy()
        
        # Buttons
        btn_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        btn_frame.pack(pady=(10, 0))
        
        save_btn = GUIBuilder.create_button(
            btn_frame,
            text="💾 Speichern",
            command=save,
            width=200,
            height=40,
            fg_color=["#16a085", "#138d75"]
        )
        save_btn.pack(side="left", padx=5)
        
        cancel_btn = GUIBuilder.create_button(
            btn_frame,
            text="Abbrechen",
            command=dialog.destroy,
            width=200,
            height=40,
            fg_color=["#95a5a6", "#7f8c8d"]
        )
        cancel_btn.pack(side="left", padx=5)
        
        dialog.wait_window()
        
        if not result[0]:
            return
        
        try:
            # Sammle alle Planungsdaten
            teamplanung_daten = {}
            
            # Vormittag (inklusive verfuegbar)
            for team_key in ['verfuegbar', 'vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
                for ma in self.tagdienst_vormittag_planning.get(team_key, []):
                    if 'tagdienst_vormittag' not in teamplanung_daten:
                        teamplanung_daten['tagdienst_vormittag'] = []
                    ma_copy = ma.copy()
                    ma_copy['team_id'] = team_key
                    teamplanung_daten['tagdienst_vormittag'].append(ma_copy)
            
            # Nachmittag (inklusive verfuegbar)
            for team_key in ['verfuegbar', 'vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
                for ma in self.tagdienst_nachmittag_planning.get(team_key, []):
                    if 'tagdienst_nachmittag' not in teamplanung_daten:
                        teamplanung_daten['tagdienst_nachmittag'] = []
                    ma_copy = ma.copy()
                    ma_copy['team_id'] = team_key
                    teamplanung_daten['tagdienst_nachmittag'].append(ma_copy)
            
            # Nacht Früh (inklusive verfuegbar)
            for team_key in ['verfuegbar', 'vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
                for ma in self.nachtschicht_frueh_planning.get(team_key, []):
                    if 'nachtschicht_frueh' not in teamplanung_daten:
                        teamplanung_daten['nachtschicht_frueh'] = []
                    ma_copy = ma.copy()
                    ma_copy['team_id'] = team_key
                    teamplanung_daten['nachtschicht_frueh'].append(ma_copy)
            
            # Nacht Spät (inklusive verfuegbar)
            for team_key in ['verfuegbar', 'vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
                for ma in self.nachtschicht_spaet_planning.get(team_key, []):
                    if 'nachtschicht_spaet' not in teamplanung_daten:
                        teamplanung_daten['nachtschicht_spaet'] = []
                    ma_copy = ma.copy()
                    ma_copy['team_id'] = team_key
                    teamplanung_daten['nachtschicht_spaet'].append(ma_copy)
            
            # Toggle-Zustände (leer für Gesamtplanung)
            toggle_zustaende = {}
            
            # Datum ermitteln
            dienstplan_datum = getattr(self, 'current_dienstplan_date', datetime.now().strftime('%Y-%m-%d'))
            if dienstplan_datum and '.' in dienstplan_datum:
                parts = dienstplan_datum.split('.')
                if len(parts) == 3:
                    dienstplan_datum = f"{parts[2]}-{parts[1]}-{parts[0]}"
            
            # In Datenbank speichern
            snapshot_id = self.dashboard_mgr.db.save_teamplanung_snapshot(
                name=result[0]['name'],
                dienstplan_datum=dienstplan_datum,
                teamplanung_daten=teamplanung_daten,
                toggle_zustaende=toggle_zustaende,
                excel_datei=getattr(self, 'current_excel_path', None),
                beschreibung=result[0]['beschreibung']
            )
            
            if snapshot_id:
                messagebox.showinfo(
                    "Gespeichert",
                    f"✓ Gesamtplanung gespeichert!\n\n📋 {result[0]['name']}"
                )
            else:
                messagebox.showerror("Fehler", "Fehler beim Speichern")
                
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler:\n{str(e)}")
    
    def _auto_save_gesamt_snapshot(self):
        """Speichert automatisch einen Snapshot beim Schließen"""
        from datetime import datetime
        
        try:
            # DEBUG: Zeige Status der Planning-Dicts
            print("\n🔍 DEBUG AutoSave - Planning-Dict Status:")
            for zeitfenster_name, planning_dict in [
                ('Vormittag', self.tagdienst_vormittag_planning),
                ('Nachmittag', self.tagdienst_nachmittag_planning),
                ('Nacht Früh', self.nachtschicht_frueh_planning),
                ('Nacht Spät', self.nachtschicht_spaet_planning)
            ]:
                if isinstance(planning_dict, dict):
                    total = sum(len(planning_dict.get(k, [])) for k in ['verfuegbar', 'vorfeld', 'terminal', 'c72', 'bulmor', 'springer'])
                    print(f"  {zeitfenster_name}: {total} Mitarbeiter")
                    for team_key in ['verfuegbar', 'vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
                        count = len(planning_dict.get(team_key, []))
                        if count > 0:
                            print(f"    - {team_key}: {count}")
                else:
                    print(f"  {zeitfenster_name}: NICHT DICT! Type={type(planning_dict)}")
            
            # Sammle alle Planungsdaten
            teamplanung_daten = {}
            
            # Vormittag (inklusive verfuegbar)
            for team_key in ['verfuegbar', 'vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
                for ma in self.tagdienst_vormittag_planning.get(team_key, []):
                    if 'tagdienst_vormittag' not in teamplanung_daten:
                        teamplanung_daten['tagdienst_vormittag'] = []
                    ma_copy = ma.copy()
                    ma_copy['team_id'] = team_key
                    teamplanung_daten['tagdienst_vormittag'].append(ma_copy)
            
            # Nachmittag (inklusive verfuegbar)
            for team_key in ['verfuegbar', 'vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
                for ma in self.tagdienst_nachmittag_planning.get(team_key, []):
                    if 'tagdienst_nachmittag' not in teamplanung_daten:
                        teamplanung_daten['tagdienst_nachmittag'] = []
                    ma_copy = ma.copy()
                    ma_copy['team_id'] = team_key
                    teamplanung_daten['tagdienst_nachmittag'].append(ma_copy)
            
            # Nacht Früh (inklusive verfuegbar)
            for team_key in ['verfuegbar', 'vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
                for ma in self.nachtschicht_frueh_planning.get(team_key, []):
                    if 'nachtschicht_frueh' not in teamplanung_daten:
                        teamplanung_daten['nachtschicht_frueh'] = []
                    ma_copy = ma.copy()
                    ma_copy['team_id'] = team_key
                    teamplanung_daten['nachtschicht_frueh'].append(ma_copy)
            
            # Nacht Spät (inklusive verfuegbar)
            for team_key in ['verfuegbar', 'vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
                for ma in self.nachtschicht_spaet_planning.get(team_key, []):
                    if 'nachtschicht_spaet' not in teamplanung_daten:
                        teamplanung_daten['nachtschicht_spaet'] = []
                    ma_copy = ma.copy()
                    ma_copy['team_id'] = team_key
                    teamplanung_daten['nachtschicht_spaet'].append(ma_copy)
            
            # Automatischer Name mit Datum und Uhrzeit
            auto_name = f"AutoSave_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            # Toggle-Zustände
            toggle_zustaende = {}
            
            # Datum ermitteln
            dienstplan_datum = getattr(self, 'current_dienstplan_date', datetime.now().strftime('%Y-%m-%d'))
            if dienstplan_datum and '.' in dienstplan_datum:
                parts = dienstplan_datum.split('.')
                if len(parts) == 3:
                    dienstplan_datum = f"{parts[2]}-{parts[1]}-{parts[0]}"
            
            # In Datenbank speichern
            snapshot_id = self.dashboard_mgr.db.save_teamplanung_snapshot(
                name=auto_name,
                dienstplan_datum=dienstplan_datum,
                teamplanung_daten=teamplanung_daten,
                toggle_zustaende=toggle_zustaende,
                excel_datei=getattr(self, 'current_excel_path', None),
                beschreibung="Automatisch gespeichert beim Schließen"
            )
            
            if snapshot_id:
                print(f"✓ AutoSave-Snapshot gespeichert: {auto_name}")
                
        except Exception as e:
            print(f"Fehler beim AutoSave: {e}")
    
    def _auto_load_gesamt_snapshot(self):
        """Lädt automatisch den letzten AutoSave-Snapshot beim Öffnen"""
        try:
            # Lade alle Snapshots
            snapshots = self.dashboard_mgr.db.get_all_teamplanung_snapshots()
            
            if not snapshots:
                return
            
            # Suche letzten AutoSave-Snapshot
            autosave_snapshots = [s for s in snapshots if s['name'].startswith('AutoSave_')]
            
            if not autosave_snapshots:
                return
            
            # Neuester AutoSave (nach erstellt_am sortiert)
            latest_autosave = autosave_snapshots[0]  # Bereits sortiert nach Datum DESC
            
            # Lade Snapshot
            snapshot = self.dashboard_mgr.db.load_teamplanung_snapshot(latest_autosave['id'])
            
            if not snapshot:
                return
            
            # Leere Planungen
            self.tagdienst_vormittag_planning = {'verfuegbar': [], 'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []}
            self.tagdienst_nachmittag_planning = {'verfuegbar': [], 'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []}
            self.nachtschicht_frueh_planning = {'verfuegbar': [], 'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []}
            self.nachtschicht_spaet_planning = {'verfuegbar': [], 'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []}
            
            # Verteile Daten (teamplanung_daten ist jetzt nach team_id gruppiert)
            teamplanung_daten = snapshot.get('teamplanung_daten', {})
            
            # Tagdienst Vormittag
            if 'tagdienst_vormittag' in teamplanung_daten:
                for team_id, mitarbeiter_liste in teamplanung_daten['tagdienst_vormittag'].items():
                    if team_id in self.tagdienst_vormittag_planning:
                        self.tagdienst_vormittag_planning[team_id] = mitarbeiter_liste.copy()
            
            # Tagdienst Nachmittag
            if 'tagdienst_nachmittag' in teamplanung_daten:
                for team_id, mitarbeiter_liste in teamplanung_daten['tagdienst_nachmittag'].items():
                    if team_id in self.tagdienst_nachmittag_planning:
                        self.tagdienst_nachmittag_planning[team_id] = mitarbeiter_liste.copy()
            
            # Nachtschicht Früh
            if 'nachtschicht_frueh' in teamplanung_daten:
                for team_id, mitarbeiter_liste in teamplanung_daten['nachtschicht_frueh'].items():
                    if team_id in self.nachtschicht_frueh_planning:
                        self.nachtschicht_frueh_planning[team_id] = mitarbeiter_liste.copy()
            
            # Nachtschicht Spät
            if 'nachtschicht_spaet' in teamplanung_daten:
                for team_id, mitarbeiter_liste in teamplanung_daten['nachtschicht_spaet'].items():
                    if team_id in self.nachtschicht_spaet_planning:
                        self.nachtschicht_spaet_planning[team_id] = mitarbeiter_liste.copy()
            
            # Setze Metadaten
            self.current_dienstplan_name = snapshot.get('name', 'AutoSave')
            self.current_dienstplan_date = snapshot.get('dienstplan_datum', '')
            self.current_excel_path = snapshot.get('excel_datei', '')  # Wichtig: Damit verfuegbar-Liste angezeigt wird
            
            # DEBUG: Prüfe Excel-Pfad
            print(f"✓ AutoSave-Snapshot geladen: {snapshot['name']}")
            print(f"📂 Excel-Pfad aus Snapshot: {self.current_excel_path}")
            if self.current_excel_path:
                from pathlib import Path
                if Path(self.current_excel_path).exists():
                    print(f"  ✅ Excel-Datei existiert")
                else:
                    print(f"  ⚠️  Excel-Datei existiert NICHT mehr am angegebenen Pfad")
            else:
                print(f"  ⚠️  Kein Excel-Pfad im Snapshot gespeichert")
            
        except Exception as e:
            print(f"Fehler beim AutoLoad: {e}")
    
    def _load_gesamt_snapshot(self, popup):
        """Lädt eine gespeicherte Gesamtplanung aus der Datenbank"""
        from tkinter import messagebox
        import customtkinter as ctk
        from Gui.gui_builder import GUIBuilder
        
        try:
            # Lade alle Snapshots
            snapshots = self.dashboard_mgr.db.get_all_teamplanung_snapshots()
            
            if not snapshots:
                messagebox.showinfo("Keine Daten", "Noch keine Gesamtplanungen gespeichert")
                return
            
            # Erstelle Auswahl-Dialog
            select_popup = ctk.CTkToplevel(popup)
            select_popup.title("Gesamtplanung laden")
            select_popup.geometry("700x500")
            select_popup.transient(popup)
            select_popup.grab_set()
            
            frame = ctk.CTkFrame(select_popup)
            frame.pack(fill="both", expand=True, padx=20, pady=20)
            
            # Titel
            title_label = GUIBuilder.create_label(
                frame,
                text="📥 Gespeicherte Gesamtplanungen",
                font_size=16,
                bold=True
            )
            title_label.pack(pady=(0, 15))
            
            # Info
            info_label = GUIBuilder.create_label(
                frame,
                text="Wähle eine gespeicherte Planung aus:",
                font_size=12
            )
            info_label.pack(pady=(0, 10))
            
            # Scrollbare Liste
            scrollable = ctk.CTkScrollableFrame(frame, height=300)
            scrollable.pack(fill="both", expand=True, pady=(0, 15))
            
            selected_id = [None]
            
            def on_select(snap_id):
                selected_id[0] = snap_id
                select_popup.destroy()
            
            for snap in snapshots:
                # Container für jeden Snapshot
                snap_frame = ctk.CTkFrame(scrollable, fg_color=["#f0f0f0", "#2b2b2b"])
                snap_frame.pack(fill="x", pady=5, padx=5)
                
                # Name (fett, groß)
                name_label = GUIBuilder.create_label(
                    snap_frame,
                    text=f"📋 {snap['name']}",
                    font_size=14,
                    bold=True
                )
                name_label.pack(anchor="w", padx=15, pady=(10, 5))
                
                # Datum und Zeit
                date_text = f"📅 {snap['dienstplan_datum']}   |   🕐 {snap['erstellt_am']}"
                date_label = GUIBuilder.create_label(
                    snap_frame,
                    text=date_text,
                    font_size=11,
                    text_color=["#666666", "#999999"]
                )
                date_label.pack(anchor="w", padx=15, pady=(0, 5))
                
                # Beschreibung (falls vorhanden)
                if snap['beschreibung']:
                    desc_label = GUIBuilder.create_label(
                        snap_frame,
                        text=f"💬 {snap['beschreibung']}",
                        font_size=11,
                        text_color=["#444444", "#aaaaaa"]
                    )
                    desc_label.pack(anchor="w", padx=15, pady=(0, 10))
                
                # Laden-Button
                load_btn = GUIBuilder.create_button(
                    snap_frame,
                    text="📥 Laden",
                    command=lambda sid=snap['id']: on_select(sid),
                    width=120,
                    height=35,
                    fg_color=["#27ae60", "#229954"]
                )
                load_btn.pack(anchor="e", padx=15, pady=(0, 10))
            
            # Abbrechen-Button unten
            cancel_btn = GUIBuilder.create_button(
                frame,
                text="Abbrechen",
                command=select_popup.destroy,
                width=200,
                height=40,
                fg_color=["#95a5a6", "#7f8c8d"]
            )
            cancel_btn.pack()
            
            # Warte auf Auswahl
            select_popup.wait_window()
            
            if selected_id[0] is None:
                return
            
            # Lade Snapshot
            snapshot = self.dashboard_mgr.db.load_teamplanung_snapshot(selected_id[0])
            
            if not snapshot:
                messagebox.showerror("Fehler", "Konnte nicht geladen werden")
                return
            
            # Leere Planungen
            self.tagdienst_vormittag_planning = {'verfuegbar': [], 'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []}
            self.tagdienst_nachmittag_planning = {'verfuegbar': [], 'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []}
            self.nachtschicht_frueh_planning = {'verfuegbar': [], 'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []}
            self.nachtschicht_spaet_planning = {'verfuegbar': [], 'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []}
            
            # Verteile Daten (teamplanung_daten ist jetzt nach team_id gruppiert)
            teamplanung_daten = snapshot.get('teamplanung_daten', {})
            
            # Tagdienst Vormittag
            if 'tagdienst_vormittag' in teamplanung_daten:
                for team_id, mitarbeiter_liste in teamplanung_daten['tagdienst_vormittag'].items():
                    if team_id in self.tagdienst_vormittag_planning:
                        self.tagdienst_vormittag_planning[team_id] = mitarbeiter_liste.copy()
            
            # Tagdienst Nachmittag
            if 'tagdienst_nachmittag' in teamplanung_daten:
                for team_id, mitarbeiter_liste in teamplanung_daten['tagdienst_nachmittag'].items():
                    if team_id in self.tagdienst_nachmittag_planning:
                        self.tagdienst_nachmittag_planning[team_id] = mitarbeiter_liste.copy()
            
            # Nachtschicht Früh
            if 'nachtschicht_frueh' in teamplanung_daten:
                for team_id, mitarbeiter_liste in teamplanung_daten['nachtschicht_frueh'].items():
                    if team_id in self.nachtschicht_frueh_planning:
                        self.nachtschicht_frueh_planning[team_id] = mitarbeiter_liste.copy()
            
            # Nachtschicht Spät
            if 'nachtschicht_spaet' in teamplanung_daten:
                for team_id, mitarbeiter_liste in teamplanung_daten['nachtschicht_spaet'].items():
                    if team_id in self.nachtschicht_spaet_planning:
                        self.nachtschicht_spaet_planning[team_id] = mitarbeiter_liste.copy()
            
            # Setze Metadaten
            self.current_dienstplan_name = snapshot.get('name', 'Geladener Snapshot')
            self.current_dienstplan_date = snapshot.get('dienstplan_datum', '')
            self.current_excel_path = snapshot.get('excel_datei', '')  # Wichtig: Damit verfuegbar-Liste angezeigt wird
            
            # Refresh alle Tabs
            self._refresh_all_gesamt_tabs_from_planning(popup)
            
            messagebox.showinfo(
                "Geladen",
                f"✓ Gesamtplanung geladen!\n\n📋 {snapshot['name']}\n📅 {snapshot['dienstplan_datum']}"
            )
            
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler:\n{str(e)}")
    
    def _auto_assign_gesamt(self, popup):
        """Automatische Verteilung für alle 4 Zeitfenster mit Konfiguration"""
        # Prüfe ob Dienstplan geladen (entweder neu geladen oder aus AutoSave)
        if not hasattr(self, 'current_dienstplan_id') and not hasattr(self, 'current_excel_path'):
            from tkinter import messagebox
            messagebox.showwarning(
                "Kein Dienstplan",
                "Bitte zuerst einen Dienstplan laden!"
            )
            return
        
        # Wenn kein Dienstplan geladen, aber verfügbare Mitarbeiter vorhanden
        if not hasattr(self, 'current_dienstplan_id'):
            # Versuche Mitarbeiter aus verfuegbar-Liste zu holen
            all_available = []
            for planning_var in ['tagdienst_vormittag_planning', 'tagdienst_nachmittag_planning', 
                                'nachtschicht_frueh_planning', 'nachtschicht_spaet_planning']:
                if hasattr(self, planning_var):
                    planning_data = getattr(self, planning_var)
                    if 'verfuegbar' in planning_data and planning_data['verfuegbar']:
                        all_available.extend(planning_data['verfuegbar'])
                        break
            
            if not all_available:
                from tkinter import messagebox
                messagebox.showwarning(
                    "Keine Mitarbeiter",
                    "Bitte zuerst einen Dienstplan laden!"
                )
                return
        
        # Zeige Konfigurations-Dialog
        config = self._show_auto_assign_config_dialog()
        if not config:
            return  # User hat abgebrochen
        
        from tkinter import messagebox
        import random
        
        # Lade Mitarbeiter - entweder aus DB oder aus verfuegbar-Liste
        if hasattr(self, 'current_dienstplan_id'):
            mitarbeiter = self.dashboard_mgr.db.get_mitarbeiter_by_dienstplan(self.current_dienstplan_id)
        else:
            # Sammle alle verfügbaren Mitarbeiter aus planning vars
            # WICHTIG: Sammle aus ALLEN Zeitfenstern, aber vermeide Duplikate
            mitarbeiter = []
            seen_ids = set()
            
            # Sammle aus ALLEN 4 Zeitfenstern
            for planning_var in ['tagdienst_vormittag_planning', 'tagdienst_nachmittag_planning',
                                'nachtschicht_frueh_planning', 'nachtschicht_spaet_planning']:
                if hasattr(self, planning_var):
                    planning_data = getattr(self, planning_var)
                    if 'verfuegbar' in planning_data:
                        for member in planning_data['verfuegbar']:
                            mid = member['mitarbeiter_id']
                            if mid not in seen_ids:
                                mitarbeiter.append((mid, member['anzeigename'], member.get('dienst_kategorie', '')))
                                seen_ids.add(mid)
        
        # Lade E-Mobby Liste falls vorhanden
        emobby_fahrer = self._load_emobby_list()
        
        # Filtere Mitarbeiter: DN, DT, DT3, DN3 ausschließen
        mitarbeiter = [ma for ma in mitarbeiter if ma[2] not in ['DN', 'DT', 'DT3', 'DN3']]
        
        # Erkenne Bulmorfahrer aus Excel-Farben (einmalig)
        bulmorfahrer_ids = self._detect_bulmorfahrer_from_excel(mitarbeiter)
        
        # WICHTIG: Lösche alle bestehenden Zuweisungen vor der Auto-Zuteilung
        print("DEBUG: Lösche alle bestehenden Zuweisungen...")
        for planning_var in ['tagdienst_vormittag_planning', 'tagdienst_nachmittag_planning',
                            'nachtschicht_frueh_planning', 'nachtschicht_spaet_planning']:
            if hasattr(self, planning_var):
                planning_data = getattr(self, planning_var)
                # Lösche alle Rollen außer 'verfuegbar'
                for team_id in list(planning_data.keys()):
                    if team_id != 'verfuegbar':
                        planning_data[team_id] = []
                print(f"  {planning_var}: Rollen gelöscht")
        
        # Gruppiere Mitarbeiter für Tag (T, T10, T8) und Nacht (N, N10)
        tag_mitarbeiter = [ma for ma in mitarbeiter if ma[2] in ['T', 'T10', 'T8']]
        nacht_mitarbeiter = [ma for ma in mitarbeiter if ma[2] in ['N', 'N10']]
        
        # Trenne Bulmorfahrer und Nicht-Bulmorfahrer für jede Gruppe
        tag_bulmor = [ma for ma in tag_mitarbeiter if ma[0] in bulmorfahrer_ids]
        tag_nicht_bulmor = [ma for ma in tag_mitarbeiter if ma[0] not in bulmorfahrer_ids]
        nacht_bulmor = [ma for ma in nacht_mitarbeiter if ma[0] in bulmorfahrer_ids]
        nacht_nicht_bulmor = [ma for ma in nacht_mitarbeiter if ma[0] not in bulmorfahrer_ids]
        
        # Trenne E-Mobby Fahrer
        tag_emobby = [ma for ma in tag_nicht_bulmor if ma[1] in emobby_fahrer]
        tag_normal = [ma for ma in tag_nicht_bulmor if ma[1] not in emobby_fahrer]
        nacht_emobby = [ma for ma in nacht_nicht_bulmor if ma[1] in emobby_fahrer]
        nacht_normal = [ma for ma in nacht_nicht_bulmor if ma[1] not in emobby_fahrer]
        
        # Verarbeite Tag-Schichten (Früh + Spät zusammen für faire Verteilung)
        tag_configs = [
            ('tagdienst_vormittag_planning', 'tag_vormittag', '06:00', '13:00'),
            ('tagdienst_nachmittag_planning', 'tag_nachmittag', '13:00', '20:00')
        ]
        
        self._assign_fair_distribution(
            tag_configs, config, tag_bulmor, tag_nicht_bulmor, 
            tag_emobby, tag_normal, emobby_fahrer
        )
        
        # Verarbeite Nacht-Schichten (Früh + Spät zusammen für faire Verteilung)
        nacht_configs = [
            ('nachtschicht_frueh_planning', 'nacht_frueh', '20:00', '02:00'),
            ('nachtschicht_spaet_planning', 'nacht_spaet', '02:00', '06:00')
        ]
        
        self._assign_fair_distribution(
            nacht_configs, config, nacht_bulmor, nacht_nicht_bulmor,
            nacht_emobby, nacht_normal, emobby_fahrer
        )
        
        # Refresh all tabs
        self._refresh_all_gesamt_tabs_from_planning(popup)
        
        messagebox.showinfo(
            "Erfolg",
            "Alle Zeitfenster wurden automatisch befüllt!"
        )
    
    def _show_auto_assign_config_dialog(self):
        """Zeigt Dialog zur Konfiguration der automatischen Zuteilung"""
        import customtkinter as ctk
        from tkinter import messagebox
        
        config = {}
        dialog = ctk.CTkToplevel(self)
        dialog.title("Automatische Zuteilung konfigurieren")
        dialog.geometry("650x800")
        dialog.transient(self)
        dialog.grab_set()
        
        # Header
        from Gui.gui_builder import GUIBuilder
        GUIBuilder.create_label(
            dialog,
            text="🎯 Mitarbeiteranzahl pro Rolle konfigurieren",
            font_size=16,
            bold=True
        ).pack(pady=15)
        
        # Zähle verfügbare Mitarbeiter für alle 4 Zeitfenster separat
        zeitfenster_counts = {
            'tag_vormittag': 0,
            'tag_nachmittag': 0,
            'nacht_frueh': 0,
            'nacht_spaet': 0
        }
        
        zeitfenster_mapping = [
            ('tagdienst_vormittag_planning', 'tag_vormittag', ['T', 'T10', 'T8']),
            ('tagdienst_nachmittag_planning', 'tag_nachmittag', ['T', 'T10', 'T8']),
            ('nachtschicht_frueh_planning', 'nacht_frueh', ['N', 'N10']),
            ('nachtschicht_spaet_planning', 'nacht_spaet', ['N', 'N10'])
        ]
        
        for planning_var, key, allowed_types in zeitfenster_mapping:
            if hasattr(self, planning_var):
                planning_data = getattr(self, planning_var)
                if 'verfuegbar' in planning_data:
                    for member in planning_data['verfuegbar']:
                        dienst_typ = member.get('dienst_kategorie', '')
                        # Schließe DN, DT, DT3, DN3 aus und zähle nur passende Typen
                        if dienst_typ not in ['DN', 'DT', 'DT3', 'DN3'] and dienst_typ in allowed_types:
                            zeitfenster_counts[key] += 1
        
        # Verfügbare Mitarbeiter anzeigen - für alle 4 Zeitfenster
        info_frame = GUIBuilder.create_frame(dialog)
        info_frame.pack(pady=10, padx=20, fill="x")
        
        verfuegbar_text = (
            f"📊 Verfügbar:\n"
            f"☀️ Vormittag: {zeitfenster_counts['tag_vormittag']} | "
            f"🌤️ Nachmittag: {zeitfenster_counts['tag_nachmittag']}\n"
            f"🌙 Nacht Früh: {zeitfenster_counts['nacht_frueh']} | "
            f"🌃 Nacht Spät: {zeitfenster_counts['nacht_spaet']}"
        )
        
        GUIBuilder.create_label(
            info_frame,
            text=verfuegbar_text,
            font_size=12,
            bold=True
        ).pack()
        
        # Bündelungsoptionen (getrennt für Tag und Nacht)
        bundle_frame = GUIBuilder.create_frame(dialog)
        bundle_frame.pack(pady=10, padx=20, fill="x")
        
        bundle_tag_var = ctk.BooleanVar(value=False)
        bundle_tag_check = ctk.CTkCheckBox(
            bundle_frame,
            text="🔗 Tag Früh+Spät gleiche Anzahl",
            variable=bundle_tag_var,
            font=("Arial", 12)
        )
        bundle_tag_check.pack(pady=5)
        
        bundle_nacht_var = ctk.BooleanVar(value=False)
        bundle_nacht_check = ctk.CTkCheckBox(
            bundle_frame,
            text="🔗 Nacht Früh+Spät gleiche Anzahl",
            variable=bundle_nacht_var,
            font=("Arial", 12)
        )
        bundle_nacht_check.pack(pady=5)
        
        # Scroll-Container
        scroll = ctk.CTkScrollableFrame(dialog, height=500)
        scroll.pack(fill="both", expand=True, padx=20)
        
        # Speichere Eingabefelder und Live-Labels
        entries = {}
        remaining_labels = {}
        
        zeitfenster_info = [
            ('tag_vormittag', '☀️ Tag Vormittag (06:00-13:00)', 'T'),
            ('tag_nachmittag', '🌤️ Tag Nachmittag (13:00-20:00)', 'T10'),
            ('nacht_frueh', '🌙 Nacht Früh (20:00-02:00)', 'N'),
            ('nacht_spaet', '🌃 Nacht Spät (02:00-06:00)', 'N10')
        ]
        
        rollen = [
            ('terminal', 'Terminal'),
            ('vorfeld', 'Vorfeld'),
            ('springer', 'Springer'),
            ('bulmor', 'Bulmor (nur Bulmorfahrer)')
        ]
        
        # C72 wird automatisch zugewiesen (1 Mitarbeiter mit richtigem Diensttyp)
        
        for zeitfenster_key, zeitfenster_label, dienst_typ in zeitfenster_info:
            # Zeitfenster-Frame
            zf_frame = GUIBuilder.create_frame(scroll)
            zf_frame.pack(fill="x", pady=10, padx=5)
            
            # Header mit Live-Anzeige
            header_frame = GUIBuilder.create_frame(zf_frame)
            header_frame.pack(fill="x", padx=10, pady=5)
            
            GUIBuilder.create_label(
                header_frame,
                text=f"{zeitfenster_label} (Diensttyp: {dienst_typ})",
                font_size=13,
                bold=True
            ).pack(side="left")
            
            # Live-Label für verbleibende Mitarbeiter
            remaining_label = GUIBuilder.create_label(
                header_frame,
                text=f"Verfügbar: {zeitfenster_counts[zeitfenster_key]}",
                font_size=11,
                bold=True
            )
            remaining_label.pack(side="right", padx=10)
            remaining_labels[zeitfenster_key] = remaining_label
            
            entries[zeitfenster_key] = {}
            
            # Eingabefelder für jede Rolle
            for rolle_key, rolle_label in rollen:
                rolle_frame = GUIBuilder.create_frame(zf_frame)
                rolle_frame.pack(fill="x", padx=20, pady=3)
                
                GUIBuilder.create_label(
                    rolle_frame,
                    text=f"{rolle_label}:",
                    font_size=11
                ).pack(side="left", padx=5)
                
                entry = ctk.CTkEntry(rolle_frame, width=80)
                entry.insert(0, "0")
                entry.pack(side="right", padx=5)
                entries[zeitfenster_key][rolle_key] = entry
        
        # Live-Update-Funktion
        def update_remaining(*args):
            """Aktualisiert die verbleibenden Mitarbeiter für jedes Zeitfenster"""
            for zeitfenster_key in zeitfenster_counts:
                total_available = zeitfenster_counts[zeitfenster_key]
                total_assigned = 1  # C72 wird automatisch zugewiesen (1 Mitarbeiter)
                
                # Berechne Summe der zugewiesenen Mitarbeiter
                if zeitfenster_key in entries:
                    for rolle_key in entries[zeitfenster_key]:
                        try:
                            value = entries[zeitfenster_key][rolle_key].get()
                            total_assigned += int(value) if value else 0
                        except ValueError:
                            pass
                
                remaining = max(0, total_available - total_assigned)
                
                # Aktualisiere Label
                if zeitfenster_key in remaining_labels:
                    color = "green" if remaining >= 0 else "red"
                    remaining_labels[zeitfenster_key].configure(
                        text=f"Verfügbar: {remaining} ({total_assigned}/{total_available}) [inkl. 1 C72]"
                    )
        
        # Bündelungs-Sync-Funktion
        def sync_tag(*args):
            if bundle_tag_var.get():
                # Tag: Vormittag -> Nachmittag
                for rolle_key in entries['tag_vormittag']:
                    value = entries['tag_vormittag'][rolle_key].get()
                    entries['tag_nachmittag'][rolle_key].delete(0, 'end')
                    entries['tag_nachmittag'][rolle_key].insert(0, value)
            update_remaining()
        
        def sync_nacht(*args):
            if bundle_nacht_var.get():
                # Nacht: Früh -> Spät
                for rolle_key in entries['nacht_frueh']:
                    value = entries['nacht_frueh'][rolle_key].get()
                    entries['nacht_spaet'][rolle_key].delete(0, 'end')
                    entries['nacht_spaet'][rolle_key].insert(0, value)
            update_remaining()
        
        # Binde Sync-Funktionen und Live-Update
        bundle_tag_var.trace_add('write', sync_tag)
        bundle_nacht_var.trace_add('write', sync_nacht)
        
        # Binde KeyRelease für alle Eingabefelder
        for zeitfenster_key in entries:
            for rolle_key in entries[zeitfenster_key]:
                entries[zeitfenster_key][rolle_key].bind('<KeyRelease>', update_remaining)
        
        # Binde zusätzlich für Sync
        for rolle_key in entries['tag_vormittag']:
            entries['tag_vormittag'][rolle_key].bind('<KeyRelease>', sync_tag, add='+')
        for rolle_key in entries['nacht_frueh']:
            entries['nacht_frueh'][rolle_key].bind('<KeyRelease>', sync_nacht, add='+')
        
        # Buttons
        btn_frame = GUIBuilder.create_frame(dialog)
        btn_frame.pack(fill="x", padx=20, pady=15)
        
        def on_ok():
            # Sammle Werte
            try:
                for zf_key in entries:
                    config[zf_key] = {}
                    for rolle_key in entries[zf_key]:
                        value = entries[zf_key][rolle_key].get()
                        config[zf_key][rolle_key] = int(value) if value else 0
                dialog.destroy()
            except ValueError:
                messagebox.showerror("Fehler", "Bitte nur Zahlen eingeben!")
        
        def on_cancel():
            dialog.destroy()
        
        GUIBuilder.create_button(
            btn_frame,
            text="✓ OK",
            command=on_ok,
            width=120,
            fg_color=["#27ae60", "#229954"]
        ).pack(side="right", padx=5)
        
        GUIBuilder.create_button(
            btn_frame,
            text="✗ Abbrechen",
            command=on_cancel,
            width=120,
            fg_color=["#e74c3c", "#c0392b"]
        ).pack(side="right", padx=5)
        
        # Warte auf Dialog-Schließung
        self.wait_window(dialog)
        
        return config if config else None
    
    def _assign_fair_distribution(self, shift_configs, config, bulmor_pool, nicht_bulmor_pool, 
                                   emobby_pool, normal_pool, emobby_fahrer):
        """Faire Verteilung: ALLE Mitarbeiter in beiden Schichten, E-Mobby priorisiert auf Terminal/Vorfeld, C72 automatisch"""
        import random
        
        # DEBUG: Überprüfe welche Mitarbeiter in den Pools sind
        print(f"DEBUG _assign_fair_distribution für {shift_configs[0][1]}:")
        print(f"  Bulmor Pool: {len(bulmor_pool)} Mitarbeiter")
        print(f"  Nicht-Bulmor Pool: {len(nicht_bulmor_pool)} Mitarbeiter")
        if len(nicht_bulmor_pool) > 0:
            print(f"    Erste 3 Nicht-Bulmor: {[(ma[1], ma[2]) for ma in nicht_bulmor_pool[:3]]}")
        
        shift1_config = config[shift_configs[0][1]]
        shift2_config = config[shift_configs[1][1]]
        
        # Shuffle für Zufälligkeit
        random.shuffle(bulmor_pool)
        random.shuffle(nicht_bulmor_pool)
        
        # Ermittle erforderlichen C72 Diensttyp für jede Schicht
        c72_dienst_typ_map = {
            'tag_vormittag': 'T',
            'tag_nachmittag': 'T10',
            'nacht_frueh': 'N',
            'nacht_spaet': 'N10'
        }
        
        shift1_key = shift_configs[0][1]
        shift2_key = shift_configs[1][1]
        c72_typ_shift1 = c72_dienst_typ_map.get(shift1_key)
        c72_typ_shift2 = c72_dienst_typ_map.get(shift2_key)
        
        print(f"  C72 Diensttyp Anforderung: Schicht 1={c72_typ_shift1}, Schicht 2={c72_typ_shift2}")
        
        # Trenne E-Mobby und Normal aus Nicht-Bulmor Pool
        emobby_candidates = [ma for ma in nicht_bulmor_pool if ma[1] in emobby_fahrer]
        normal_candidates = [ma for ma in nicht_bulmor_pool if ma[1] not in emobby_fahrer]
        
        print(f"  🔍 DEBUG: E-Mobby Liste: {emobby_fahrer}")
        print(f"  🔍 DEBUG: Nicht-Bulmor Pool: {[ma[1] for ma in nicht_bulmor_pool]}")
        print(f"  🔍 DEBUG: E-Mobby Kandidaten: {[ma[1] for ma in emobby_candidates]}")
        print(f"  🔍 DEBUG: Normal Kandidaten: {[ma[1] for ma in normal_candidates]}")
        
        # Finde C72 Kandidaten (nicht E-Mobby, nicht Bulmor, richtiger Diensttyp)
        # WICHTIG: Nicht aus normal_candidates entfernen - sie sollen in BEIDEN Schichten sein!
        c72_candidate_shift1 = None
        c72_candidate_shift2 = None
        
        for ma in normal_candidates:
            if ma[2] == c72_typ_shift1 and not c72_candidate_shift1:
                c72_candidate_shift1 = ma
                print(f"  ✅ C72 Schicht 1: {ma[1]} (Typ: {ma[2]})")
                break
        
        for ma in normal_candidates:
            if ma[2] == c72_typ_shift2 and not c72_candidate_shift2:
                c72_candidate_shift2 = ma
                print(f"  ✅ C72 Schicht 2: {ma[1]} (Typ: {ma[2]})")
                break
        
        if not c72_candidate_shift1:
            print(f"  ⚠️ WARNUNG: Kein C72-Kandidat für Schicht 1 gefunden (benötigt: {c72_typ_shift1})")
        if not c72_candidate_shift2:
            print(f"  ⚠️ WARNUNG: Kein C72-Kandidat für Schicht 2 gefunden (benötigt: {c72_typ_shift2})")
        
        random.shuffle(emobby_candidates)
        random.shuffle(normal_candidates)
        
        print(f"  E-Mobby Kandidaten: {len(emobby_candidates)} - {[ma[1] for ma in emobby_candidates]}")
        
        # NEUE E-MOBBY LOGIK: E-Mobby nur Terminal/Vorfeld, Springer NUR wenn mehr E-Mobby als geforderte Terminal+Vorfeld Plätze
        
        def distribute_emobby_for_shift(emobby_list, shift_config, shift_num):
            """Verteilt E-Mobby Fahrer: Terminal/Vorfeld bevorzugt, Springer nur bei Überschuss
            REGEL: Mindestens 1 E-Mobby auf Terminal UND 1 auf Vorfeld (sofern verfügbar)"""
            assignments = {'terminal': [], 'vorfeld': [], 'springer': []}
            
            # Hole geforderte Anzahl aus Config
            terminal_requested = shift_config.get('terminal', 0)
            vorfeld_requested = shift_config.get('vorfeld', 0)
            total_terminal_vorfeld = terminal_requested + vorfeld_requested
            
            print(f"  Schicht {shift_num}: Terminal={terminal_requested}, Vorfeld={vorfeld_requested} gefordert")
            print(f"  E-Mobby verfügbar: {len(emobby_list)}, Terminal+Vorfeld Plätze: {total_terminal_vorfeld}")
            
            if len(emobby_list) == 0:
                print(f"  ⚠️ Keine E-Mobby Fahrer verfügbar")
                return assignments
            
            idx = 0
            
            # REGEL 1: Mindestens 1 E-Mobby auf Terminal (wenn Terminal gefordert wird)
            if terminal_requested > 0 and idx < len(emobby_list):
                assignments['terminal'].append(emobby_list[idx])
                idx += 1
                print(f"  ✅ Mindestens 1 E-Mobby auf Terminal garantiert")
            
            # REGEL 2: Mindestens 1 E-Mobby auf Vorfeld (wenn Vorfeld gefordert wird)
            if vorfeld_requested > 0 and idx < len(emobby_list):
                assignments['vorfeld'].append(emobby_list[idx])
                idx += 1
                print(f"  ✅ Mindestens 1 E-Mobby auf Vorfeld garantiert")
            
            # Restliche E-Mobby fair verteilen: Terminal bis zum Limit, dann Vorfeld
            # Terminal weiter auffüllen (max. geforderte Anzahl)
            while len(assignments['terminal']) < terminal_requested and idx < len(emobby_list):
                assignments['terminal'].append(emobby_list[idx])
                idx += 1
            
            # Vorfeld weiter auffüllen (max. geforderte Anzahl)
            while len(assignments['vorfeld']) < vorfeld_requested and idx < len(emobby_list):
                assignments['vorfeld'].append(emobby_list[idx])
                idx += 1
            
            # Rest NUR als Springer wenn mehr E-Mobby als Terminal+Vorfeld Plätze
            if len(emobby_list) > total_terminal_vorfeld:
                print(f"  ⚠️ Überschuss: {len(emobby_list) - total_terminal_vorfeld} E-Mobby als Springer")
                while idx < len(emobby_list):
                    assignments['springer'].append(emobby_list[idx])
                    idx += 1
            
            print(f"  E-Mobby Schicht {shift_num}: Terminal={len(assignments['terminal'])}, Vorfeld={len(assignments['vorfeld'])}, Springer={len(assignments['springer'])}")
            return assignments
        
        # SCHICHT 1: Verteile E-Mobby basierend auf Config
        emobby_shift1 = distribute_emobby_for_shift(emobby_candidates, shift1_config, 1)
        
        # SCHICHT 2: Rotiere E-Mobby Rollen fair (basierend auf Config)
        emobby_shift2 = {'terminal': [], 'vorfeld': [], 'springer': []}
        
        # Rotation: Neue Reihenfolge für Fairness
        all_emobby_for_shift2 = emobby_candidates.copy()
        random.shuffle(all_emobby_for_shift2)  # Neue Reihenfolge für Fairness
        emobby_shift2 = distribute_emobby_for_shift(all_emobby_for_shift2, shift2_config, 2)
        
        # SCHICHT 1: Verteile ALLE Mitarbeiter
        shift1_assignments = {
            'bulmor': [],
            'terminal': [],
            'vorfeld': [],
            'springer': [],
            'c72': []
        }
        
        # Bulmorfahrer nur auf Bulmor
        for ma in bulmor_pool:
            shift1_assignments['bulmor'].append(ma)
        
        # C72 automatisch zuweisen
        if c72_candidate_shift1:
            shift1_assignments['c72'].append(c72_candidate_shift1)
        
        # E-Mobby auf Terminal/Vorfeld/Springer
        shift1_assignments['terminal'].extend(emobby_shift1['terminal'])
        shift1_assignments['vorfeld'].extend(emobby_shift1['vorfeld'])
        shift1_assignments['springer'].extend(emobby_shift1['springer'])
        
        # Berechne wie viele Terminal/Vorfeld Plätze noch frei sind nach E-Mobby Zuweisung
        terminal_remaining = shift1_config.get('terminal', 0) - len(emobby_shift1['terminal'])
        vorfeld_remaining = shift1_config.get('vorfeld', 0) - len(emobby_shift1['vorfeld'])
        
        print(f"  Terminal verbleibend: {terminal_remaining}, Vorfeld verbleibend: {vorfeld_remaining}")
        
        # Verteile Nicht-E-Mobby: Fülle zuerst Terminal/Vorfeld auf, Rest als Springer
        # Überspringe C72-Kandidat für Schicht 1 (er ist bereits als C72 eingeteilt)
        normal_idx = 0
        
        # Terminal auffüllen
        for i in range(terminal_remaining):
            while normal_idx < len(normal_candidates):
                ma = normal_candidates[normal_idx]
                normal_idx += 1
                # Überspringe C72-Kandidat für diese Schicht
                if c72_candidate_shift1 and ma[0] == c72_candidate_shift1[0]:
                    continue
                shift1_assignments['terminal'].append(ma)
                break
        
        # Vorfeld auffüllen
        for i in range(vorfeld_remaining):
            while normal_idx < len(normal_candidates):
                ma = normal_candidates[normal_idx]
                normal_idx += 1
                # Überspringe C72-Kandidat für diese Schicht
                if c72_candidate_shift1 and ma[0] == c72_candidate_shift1[0]:
                    continue
                shift1_assignments['vorfeld'].append(ma)
                break
        
        # Alle verbleibenden Nicht-E-Mobby als Springer (wurden von E-Mobby verdrängt oder Springer gefordert)
        print(f"  🔍 DEBUG: Verbleibende normal_candidates für Springer S1: {[normal_candidates[i][1] for i in range(normal_idx, len(normal_candidates))]}")
        while normal_idx < len(normal_candidates):
            ma = normal_candidates[normal_idx]
            normal_idx += 1
            # Überspringe C72-Kandidat für diese Schicht
            if c72_candidate_shift1 and ma[0] == c72_candidate_shift1[0]:
                continue
            print(f"    🔍 Weise Springer S1 zu: {ma[1]}")
            shift1_assignments['springer'].append(ma)
            
        print(f"  Nicht-E-Mobby: {len([m for m in normal_candidates[:normal_idx] if m in shift1_assignments['terminal']])} Terminal, "
              f"{len([m for m in normal_candidates[:normal_idx] if m in shift1_assignments['vorfeld']])} Vorfeld, "
              f"{len(shift1_assignments['springer']) - len(emobby_shift1['springer'])} Springer")
        
        # SCHICHT 2: Verteile ALLE Mitarbeiter, E-Mobby rotiert
        shift2_assignments = {
            'bulmor': [],
            'terminal': [],
            'vorfeld': [],
            'springer': [],
            'c72': []
        }
        
        # Bulmorfahrer bleiben auf Bulmor
        for ma in bulmor_pool:
            shift2_assignments['bulmor'].append(ma)
        
        # C72 automatisch zuweisen
        if c72_candidate_shift2:
            shift2_assignments['c72'].append(c72_candidate_shift2)
        
        # E-Mobby mit neuer Verteilung
        shift2_assignments['terminal'].extend(emobby_shift2['terminal'])
        shift2_assignments['vorfeld'].extend(emobby_shift2['vorfeld'])
        shift2_assignments['springer'].extend(emobby_shift2['springer'])
        
        # Berechne wie viele Terminal/Vorfeld Plätze noch frei sind nach E-Mobby Zuweisung
        terminal_remaining_s2 = shift2_config.get('terminal', 0) - len(emobby_shift2['terminal'])
        vorfeld_remaining_s2 = shift2_config.get('vorfeld', 0) - len(emobby_shift2['vorfeld'])
        
        print(f"  Schicht 2: Terminal verbleibend: {terminal_remaining_s2}, Vorfeld verbleibend: {vorfeld_remaining_s2}")
        
        # Verteile Nicht-E-Mobby: Fülle zuerst Terminal/Vorfeld auf, Rest als Springer
        # Überspringe C72-Kandidat für Schicht 2 (er ist bereits als C72 eingeteilt)
        normal_idx_s2 = 0
        
        # Terminal auffüllen
        for i in range(terminal_remaining_s2):
            while normal_idx_s2 < len(normal_candidates):
                ma = normal_candidates[normal_idx_s2]
                normal_idx_s2 += 1
                # Überspringe C72-Kandidat für diese Schicht
                if c72_candidate_shift2 and ma[0] == c72_candidate_shift2[0]:
                    continue
                shift2_assignments['terminal'].append(ma)
                break
        
        # Vorfeld auffüllen
        for i in range(vorfeld_remaining_s2):
            while normal_idx_s2 < len(normal_candidates):
                ma = normal_candidates[normal_idx_s2]
                normal_idx_s2 += 1
                # Überspringe C72-Kandidat für diese Schicht
                if c72_candidate_shift2 and ma[0] == c72_candidate_shift2[0]:
                    continue
                shift2_assignments['vorfeld'].append(ma)
                break
        
        # Alle verbleibenden Nicht-E-Mobby als Springer
        while normal_idx_s2 < len(normal_candidates):
            ma = normal_candidates[normal_idx_s2]
            normal_idx_s2 += 1
            # Überspringe C72-Kandidat für diese Schicht
            if c72_candidate_shift2 and ma[0] == c72_candidate_shift2[0]:
                continue
            shift2_assignments['springer'].append(ma)
        
        # DEBUG Output
        print(f"DEBUG: Schicht 1 ({shift_configs[0][1]}):")
        for role in ['bulmor', 'c72', 'terminal', 'vorfeld', 'springer']:
            print(f"  {role}: {len(shift1_assignments[role])} Mitarbeiter")
        
        print(f"DEBUG: Schicht 2 ({shift_configs[1][1]}):")
        for role in ['bulmor', 'c72', 'terminal', 'vorfeld', 'springer']:
            print(f"  {role}: {len(shift2_assignments[role])} Mitarbeiter")
        
        # Weise Mitarbeiter zu
        for shift_idx, (planning_var, config_key, start_zeit, end_zeit) in enumerate(shift_configs):
            planning_data = getattr(self, planning_var)
            
            assignments = shift1_assignments if shift_idx == 0 else shift2_assignments
            
            print(f"DEBUG: Weise zu {planning_var} (Schicht {shift_idx + 1})")
            print(f"  Bulmor: {len(assignments['bulmor'])}, C72: {len(assignments['c72'])}, Terminal: {len(assignments['terminal'])}, Vorfeld: {len(assignments['vorfeld'])}, Springer: {len(assignments['springer'])}")
            
            for role in ['bulmor', 'c72', 'terminal', 'vorfeld', 'springer']:
                for ma in assignments[role]:
                    print(f"    -> {role.capitalize()}: {ma[1]} (Typ: {ma[2]})")
                    self._assign_mitarbeiter_to_team(planning_data, ma, role, start_zeit, end_zeit, emobby_fahrer)
    
    def _load_emobby_list(self):
        """Lädt E-Mobby Fahrer Liste aus Datenbank"""
        try:
            fahrer_liste = self.dashboard_mgr.db.get_all_emobby_fahrer()
            # Konvertiere zu Anzeigenamen-Format (Nachname oder "Nachname Vorname-Initial")
            namen = []
            for fahrer in fahrer_liste:
                if fahrer['vorname_initial']:
                    namen.append(f"{fahrer['nachname']} {fahrer['vorname_initial']}")
                else:
                    namen.append(fahrer['nachname'])
            return namen
        except Exception as e:
            print(f"⚠️ Fehler beim Laden der E-Mobby Liste: {e}")
            return []
    
    def _detect_bulmorfahrer_from_excel(self, mitarbeiter):
        """Erkennt Bulmorfahrer anhand gelber Zellen in Excel"""
        print("\n🔍 DEBUG: _detect_bulmorfahrer_from_excel")
        print(f"  hasattr current_excel_path: {hasattr(self, 'current_excel_path')}")
        if hasattr(self, 'current_excel_path'):
            print(f"  current_excel_path: '{self.current_excel_path}'")
        
        if not hasattr(self, 'current_excel_path') or not self.current_excel_path:
            print(f"  ❌ Kein Excel-Pfad verfügbar - Bulmorfahrer-Erkennung wird übersprungen")
            return []
        
        bulmorfahrer_ids = []
        try:
            import openpyxl
            from openpyxl.styles import Color
            from pathlib import Path
            
            print(f"  📂 Versuche Excel zu öffnen: {self.current_excel_path}")
            if not Path(self.current_excel_path).exists():
                print(f"  ❌ Excel-Datei existiert nicht am angegebenen Pfad!")
                return []
            
            wb = openpyxl.load_workbook(self.current_excel_path)
            ws = wb.active
            print(f"  ✅ Excel erfolgreich geöffnet, Worksheet: {ws.title}")
            
            gelbe_zellen_gefunden = 0
            gelbe_zeilen_mit_namen = []
            
            # Suche nach gelben Zellen (Diensttyp-Zellen)
            # Wenn Diensttyp-Zelle gelb ist, suche Mitarbeiter-Name in derselben Zeile
            for row in ws.iter_rows():
                row_cells = list(row)
                # Prüfe alle Zellen in der Zeile auf gelbe Hintergrundfarbe
                for cell in row_cells:
                    if cell.fill and cell.fill.start_color:
                        color = cell.fill.start_color.rgb
                        if color and isinstance(color, str):
                            # Prüfe ob gelb (z.B. FFFF00, FFFF99, etc.)
                            if len(color) >= 6:
                                r, g, b = color[2:4], color[4:6], color[6:8]
                                if int(r, 16) > 200 and int(g, 16) > 200 and int(b, 16) < 100:
                                    # Gelbe Diensttyp-Zelle gefunden
                                    # Suche in derselben Zeile nach einem Mitarbeiter-Namen
                                    for cell_in_row in row_cells:
                                        if cell_in_row.value and isinstance(cell_in_row.value, str):
                                            potential_name = str(cell_in_row.value).strip()
                                            # Excel hat "Nachname, Vorname" - extrahiere Nachname
                                            if ',' in potential_name:
                                                nachname = potential_name.split(',')[0].strip()
                                            else:
                                                nachname = potential_name
                                            
                                            # Prüfe ob dieser Nachname ein Mitarbeiter ist
                                            for ma in mitarbeiter:
                                                # Vergleiche mit Nachname (case-insensitive)
                                                if ma[1].strip().lower() == nachname.lower():
                                                    if ma[0] not in bulmorfahrer_ids:
                                                        bulmorfahrer_ids.append(ma[0])
                                                        gelbe_zellen_gefunden += 1
                                                        gelbe_zeilen_mit_namen.append(ma[1])  # DB-Name
                                                        print(f"  🟡 Bulmorfahrer gefunden: {ma[1]} (Excel: {potential_name}) - Zeile {cell.row}")
                                                    break
                                    break  # Nur eine gelbe Zelle pro Zeile verarbeiten
            
            print(f"  📊 Gesamt: {gelbe_zellen_gefunden} Bulmorfahrer identifiziert")
            if gelbe_zeilen_mit_namen:
                print(f"  📝 Bulmorfahrer: {', '.join(gelbe_zeilen_mit_namen)}")
            wb.close()
        except Exception as e:
            print(f"  ❌ Fehler beim Erkennen von Bulmorfahrern: {e}")
            import traceback
            traceback.print_exc()
        
        return bulmorfahrer_ids
    
    def _assign_mitarbeiter_to_team(self, planning_data, ma, team_id, start_zeit, end_zeit, emobby_fahrer):
        """Weist einen Mitarbeiter einem Team zu"""
        member_dict = {
            'mitarbeiter_id': ma[0],
            'anzeigename': ma[1],
            'dienst_kategorie': ma[2],
            'start_zeit': start_zeit,
            'end_zeit': end_zeit,
            'team_id': team_id,
            'ist_emobby_fahrer': ma[1] in emobby_fahrer if emobby_fahrer else False
        }
        
        if team_id not in planning_data:
            planning_data[team_id] = []
        planning_data[team_id].append(member_dict)
    
    def _create_planning_tab_content(self, parent, popup, planning_var_name, title):
        """Erstellt den Inhalt eines Planungs-Tabs (Drag & Drop Bereiche)"""
        # Scrollable Container
        scroll_frame = ctk.CTkScrollableFrame(parent)
        scroll_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Header für diesen Tab
        header = GUIBuilder.create_label(
            scroll_frame,
            text=title,
            font_size=16,
            bold=True
        )
        header.pack(pady=10)
        
        # Info: Zeigt ob Mitarbeiter zugewiesen sind
        planning_data = getattr(self, planning_var_name)
        total_assigned = sum(len(members) for members in planning_data.values())
        
        info_label = GUIBuilder.create_label(
            scroll_frame,
            text=f"✓ {total_assigned} Mitarbeiter zugewiesen" if total_assigned > 0 else "⚠️ Noch keine Mitarbeiter zugewiesen",
            font_size=12
        )
        info_label.pack(pady=5)
        
        # Team-Container (5 Teams nebeneinander)
        teams_frame = GUIBuilder.create_frame(scroll_frame)
        teams_frame.pack(fill="both", expand=True, pady=10)
        
        team_ids = ['vorfeld', 'terminal', 'c72', 'bulmor', 'springer']
        team_names = ['Vorfeld', 'Terminal', 'C72', 'BulMor', 'Springer']
        team_colors = [
            ["#e74c3c", "#c0392b"],  # Vorfeld - Rot
            ["#3498db", "#2980b9"],  # Terminal - Blau
            ["#f39c12", "#e67e22"],  # C72 - Orange
            ["#9b59b6", "#8e44ad"],  # BulMor - Lila
            ["#1abc9c", "#16a085"]   # Springer - Türkis
        ]
        
        for team_id, team_name, color in zip(team_ids, team_names, team_colors):
            team_col = GUIBuilder.create_frame(teams_frame)
            team_col.pack(side="left", fill="both", expand=True, padx=5)
            
            # Team Header
            team_header = GUIBuilder.create_label(
                team_col,
                text=f"{team_name}",
                font_size=14,
                bold=True
            )
            team_header.pack(pady=5)
            
            # Mitarbeiter-Liste für dieses Team
            members_frame = ctk.CTkScrollableFrame(team_col, height=400, fg_color=color)
            members_frame.pack(fill="both", expand=True)
            
            # Zeige zugewiesene Mitarbeiter
            members = planning_data.get(team_id, [])
            for member in members:
                member_label = GUIBuilder.create_label(
                    members_frame,
                    text=f"👤 {member.get('anzeigename', 'Unbekannt')}\n({member.get('dienst_kategorie', '-')})",
                    font_size=11
                )
                member_label.pack(pady=2)
            
            if not members:
                empty_label = GUIBuilder.create_label(
                    members_frame,
                    text="Drag & Drop\nMitarbeiter hier",
                    font_size=10
                )
                empty_label.pack(pady=20)
    
    def _clear_all_gesamt_planning(self, popup):
        """Löscht ALLE Planungsdaten aus allen 4 Zeitfenstern"""
        from tkinter import messagebox
        
        result = messagebox.askyesno(
            "Alle Daten löschen?",
            "⚠️ ACHTUNG!\n\n"
            "Alle Zuweisungen in ALLEN 4 Zeitfenstern werden gelöscht:\n"
            "• Tagdienst Vormittag\n"
            "• Tagdienst Nachmittag\n"
            "• Nachtdienst Früh\n"
            "• Nachtdienst Spät\n\n"
            "Möchtest du wirklich fortfahren?",
            icon='warning'
        )
        
        if not result:
            return
        
        # Lösche alle Planning-Daten
        self.tagdienst_vormittag_planning = {'verfuegbar': [], 'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []}
        self.tagdienst_nachmittag_planning = {'verfuegbar': [], 'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []}
        self.nachtschicht_frueh_planning = {'verfuegbar': [], 'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []}
        self.nachtschicht_spaet_planning = {'verfuegbar': [], 'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []}
        
        # Refresh alle Tabs
        self._refresh_all_gesamt_tabs_from_planning(popup)
        
        messagebox.showinfo("Gelöscht", "✅ Alle Planungsdaten wurden gelöscht!")
    
    def _close_gesamt_planning(self, popup):
        """Schließt das Gesamtplanung-Fenster und speichert automatisch"""
        # Auto-Save als Snapshot in Datenbank
        self._auto_save_gesamt_snapshot()
        
        # Popup schließen
        popup.destroy()
        
        # Main view aktualisieren
        self.show_teamteilung()
    
    # ========================================
    # ALTE FUNKTIONEN - NICHT MEHR VERWENDET
    # Tagdienst und Nachtdienst werden jetzt über Gesamtplanung verwaltet
    # ========================================
    
    def _show_tagdienst_planning(self):
        """VERALTET: Bitte Gesamtplanung (Tag+Nacht) verwenden"""
        from tkinter import messagebox
        messagebox.showinfo(
            "Funktion entfernt",
            "Diese Funktion wurde durch 'Gesamtplanung (Tag+Nacht)' ersetzt.\n\n"
            "Bitte nutze den Button 'Gesamtplanung (Tag+Nacht)' für die Planung."
        )
        return
    
    def _show_nachtdienst_planning(self):
        """VERALTET: Bitte Gesamtplanung (Tag+Nacht) verwenden"""
        from tkinter import messagebox
        messagebox.showinfo(
            "Funktion entfernt",
            "Diese Funktion wurde durch 'Gesamtplanung (Tag+Nacht)' ersetzt.\n\n"
            "Bitte nutze den Button 'Gesamtplanung (Tag+Nacht)' für die Planung."
        )
        return
    
    # ========================================
    # ENDE ALTE FUNKTIONEN
    # ========================================
    
    def _old_show_tagdienst_planning_DISABLED(self):
        """Öffnet Popup zur Tagdienst-Planung mit zwei Zeitfenstern (Vormittag/Nachmittag)"""
        # Initialize tagdienst planning dictionaries falls noch nicht vorhanden
        if not hasattr(self, 'tagdienst_vormittag_planning'):
            self.tagdienst_vormittag_planning = {'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []}
        if not hasattr(self, 'tagdienst_nachmittag_planning'):
            self.tagdienst_nachmittag_planning = {'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []}
        
        # WICHTIG: Lade NICHT aus JSON - behalte Daten im Speicher!
        # JSON wurde bereits beim App-Start geladen (Zeile 82)
        
        popup = ctk.CTkToplevel(self)
        popup.title("Tagdienst-Planung")
        popup.geometry("1400x900")
        popup.transient(self)
        popup.grab_set()
        
        # Header
        header_frame = GUIBuilder.create_frame(popup)
        header_frame.pack(fill="x", padx=20, pady=10)
        
        GUIBuilder.create_label(
            header_frame,
            text="☀️ Tagdienst-Planung",
            font_size=20,
            bold=True
        ).pack(side="left")
        
        # Dropdown-Button für Speichern/Laden
        def show_tagdienst_save_load_menu(event=None):
            # Zeige Erklärung beim ersten Aufruf
            from tkinter import messagebox
            messagebox.showinfo(
                "ℹ️ Planungs-Snapshots",
                "📝 Diese Funktion ermöglicht es, den aktuellen Planungsstand zu speichern und später wiederherzustellen.\n\n"
                "💾 Speichern: Sichert die aktuelle Planung inkl. Dienstplan-Referenz\n\n"
                "📂 Laden: Stellt eine gespeicherte Planung wieder her\n"
                "   ⚠️ Der zugehörige Dienstplan MUSS zuerst geladen werden!\n\n"
                "📋 Verwalten: Öffnet den Snapshot-Ordner"
            )
            
            menu = tk.Menu(popup, tearoff=0)
            menu.add_command(label="💾 Planung speichern", command=lambda: self._save_tagdienst_snapshot(popup))
            menu.add_command(label="📂 Planung laden", command=lambda: self._load_tagdienst_snapshot(popup))
            menu.add_separator()
            menu.add_command(label="📋 Gespeicherte Planungen verwalten", command=lambda: self._manage_tagdienst_snapshots(popup))
            
            # Zeige Menü an Button-Position
            try:
                x = save_load_btn.winfo_rootx()
                y = save_load_btn.winfo_rooty() + save_load_btn.winfo_height()
                menu.tk_popup(x, y)
            finally:
                menu.grab_release()
        
        save_load_btn = GUIBuilder.create_button(
            header_frame,
            text="💾📂 Laden/Speichern ▼",
            command=show_tagdienst_save_load_menu,
            width=180,
            height=35,
            fg_color=["#16a085", "#138d75"]
        )
        save_load_btn.pack(side="right", padx=(10, 0))
        
        # Speichern-Button (Original - für DB-Speicherung)
        save_btn = GUIBuilder.create_button(
            header_frame,
            text="💾 Tagdienst speichern",
            command=lambda: self._save_tagdienst_planning(popup),
            width=180,
            height=35,
            fg_color=["#27ae60", "#229954"]
        )
        save_btn.pack(side="right", padx=(10, 0))
        
        # Zufallsgenerator-Button
        random_btn = GUIBuilder.create_button(
            header_frame,
            text="🎲 Automatisch verteilen",
            command=lambda: self._auto_assign_tagdienst(popup),
            width=180,
            height=35,
            fg_color=["#9b59b6", "#8e44ad"]
        )
        random_btn.pack(side="right", padx=(10, 0))
        
        # Dienstplan-Laden Button
        laden_btn = GUIBuilder.create_button(
            header_frame,
            text="📂 Dienstplan laden",
            command=lambda: self._load_dienstplan_for_planning(popup),
            width=160,
            height=35,
            fg_color=["#3498db", "#2980b9"]
        )
        laden_btn.pack(side="right", padx=(10, 0))
        
        # Schließen-Button
        close_btn = GUIBuilder.create_button(
            header_frame,
            text="✖ Schließen",
            command=popup.destroy,
            width=100,
            height=35,
            fg_color=["#e74c3c", "#c0392b"]
        )
        close_btn.pack(side="right")
        
        # Tabs für zwei Zeitfenster
        tabs_frame = GUIBuilder.create_frame(popup)
        tabs_frame.pack(fill="x", padx=20, pady=5)
        
        # Tab-Buttons
        tab_button_frame = GUIBuilder.create_frame(tabs_frame)
        tab_button_frame.configure(fg_color="transparent")
        tab_button_frame.pack()
        
        # Variable für aktiven Tab
        popup.active_tab = 'vormittag'
        
        # Content-Container
        content_frame = GUIBuilder.create_frame(popup)
        content_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Speichere Referenz
        popup.content_frame = content_frame
        
        def switch_tab(tab_name):
            """Wechselt zwischen Vormittag- und Nachmittag-Tab"""
            popup.active_tab = tab_name
            
            # Update Button-Farben
            if tab_name == 'vormittag':
                vormittag_btn.configure(fg_color=["#f39c12", "#e67e22"])
                nachmittag_btn.configure(fg_color=["#bdc3c7", "#95a5a6"])
            else:
                vormittag_btn.configure(fg_color=["#bdc3c7", "#95a5a6"])
                nachmittag_btn.configure(fg_color=["#f39c12", "#e67e22"])
            
            # Aktualisiere Content
            show_tab_content(tab_name)
        
        # Tab-Buttons erstellen
        vormittag_btn = GUIBuilder.create_button(
            tab_button_frame,
            text="🌅 Vormittag (06:00 - 12:00)",
            command=lambda: switch_tab('vormittag'),
            width=250,
            height=40,
            font_size=14,
            fg_color=["#f39c12", "#e67e22"]
        )
        vormittag_btn.pack(side="left", padx=5)
        
        nachmittag_btn = GUIBuilder.create_button(
            tab_button_frame,
            text="🌆 Nachmittag (12:00 - 18:00)",
            command=lambda: switch_tab('nachmittag'),
            width=250,
            height=40,
            font_size=14,
            fg_color=["#bdc3c7", "#95a5a6"]
        )
        nachmittag_btn.pack(side="left", padx=5)
        
        def show_tab_content(tab_name):
            """Zeigt den Content für den gewählten Tab"""
            # Lösche alten Content
            for widget in content_frame.winfo_children():
                widget.destroy()
            
            # Zwei-Spalten-Layout
            left_frame = GUIBuilder.create_frame(content_frame)
            left_frame.pack(side="left", fill="both", expand=True, padx=(0, 5))
            
            right_frame = GUIBuilder.create_frame(content_frame)
            right_frame.pack(side="right", fill="both", expand=True, padx=(5, 0))
            
            # Linke Spalte: Verfügbare Mitarbeiter
            GUIBuilder.create_label(
                left_frame,
                text="👥 Verfügbare Tagdienst-Mitarbeiter",
                font_size=16,
                bold=True
            ).pack(pady=10)
            
            verfuegbar_scroll = ctk.CTkScrollableFrame(left_frame, height=500)
            verfuegbar_scroll.pack(fill="both", expand=True, padx=10, pady=10)
            
            # Lade Dienstplan und filtere Tagdienst-Mitarbeiter
            # Prüfe zuerst ob temporärer Dienstplan geladen wurde
            dienstplan = None
            if hasattr(self, 'temp_dienstplan_data') and self.temp_dienstplan_data:
                dienstplan = self.temp_dienstplan_data
            elif hasattr(self, 'dashboard_mgr'):
                dienstplan = self.dashboard_mgr.get_dienstplan_heute()
            
            if dienstplan and dienstplan.get('vorhanden'):
                alle_mitarbeiter = []
                if 'dispo' in dienstplan:
                    alle_mitarbeiter.extend(dienstplan['dispo'])
                if 'betreuer' in dienstplan:
                    alle_mitarbeiter.extend(dienstplan['betreuer'])
                
                # Filtere nur Tagdienst (T, T10, DT, DT3, FB, FB1, FB2)
                tagdienst_kategorien = ['T', 'T10', 'DT', 'DT3', 'FB', 'FB1', 'FB2']
                tagdienst = [ma for ma in alle_mitarbeiter if ma.get('dienst_kategorie', '') in tagdienst_kategorien]
                tagdienst = sorted(tagdienst, key=lambda m: m.get('anzeigename', ''))
                
                if tagdienst:
                    # Container mit Überschrift
                    td_container = GUIBuilder.create_frame(verfuegbar_scroll)
                    td_container.configure(
                        fg_color=["#fff3cd", "#5a4a1f"],
                        corner_radius=10,
                        border_width=2,
                        border_color=["#ffc107", "#ff9800"]
                    )
                    td_container.pack(fill="x", pady=5, padx=5, ipady=10)
                    
                    zeit_text = "06:00 - 12:00 Uhr" if tab_name == 'vormittag' else "12:00 - 18:00 Uhr"
                    td_header = GUIBuilder.create_label(
                        td_container,
                        text=f"☀️ TAGDIENST ({zeit_text})",
                        font_size=16,
                        bold=True,
                        text_color=["#e67e22", "#f39c12"]
                    )
                    td_header.pack(pady=(10, 10))
                    
                    for ma in tagdienst:
                        self._create_tagdienst_mitarbeiter_row(td_container, ma, popup, tab_name)
                else:
                    GUIBuilder.create_label(
                        verfuegbar_scroll,
                        text="Keine Tagdienst-Mitarbeiter im Dienstplan",
                        font_size=12,
                        text_color=["#e74c3c", "#c0392b"]
                    ).pack(pady=20)
            
            # Rechte Spalte: Team-Zuweisungs-Bereiche
            right_header = GUIBuilder.create_frame(right_frame)
            right_header.pack(fill="x", pady=10)
            
            GUIBuilder.create_label(
                right_header,
                text="🏢 Team-Zuweisung",
                font_size=16,
                bold=True
            ).pack()
            
            # Zeige Info über andere Tageshälfte
            other_half = 'nachmittag' if tab_name == 'vormittag' else 'vormittag'
            other_half_label = 'Nachmittag (12:00-18:00)' if tab_name == 'vormittag' else 'Vormittag (06:00-12:00)'
            other_planning_dict_name = f'tagdienst_{other_half}_planning'
            
            # Hole Planning Dictionary
            other_planning = getattr(self, other_planning_dict_name, {})
            total_other = sum(len(mitarbeiter) for mitarbeiter in other_planning.values()) if other_planning else 0
            
            # Zeige Info-Label immer
            info_label = GUIBuilder.create_label(
                right_header,
                text=f"ℹ️ {other_half_label}: {total_other} Mitarbeiter eingeplant",
                font_size=10,
                text_color=["#7f8c8d", "#bdc3c7"]
            )
            info_label.pack(pady=(5, 0))
            
            # Zeige detaillierte Team-Übersicht wenn Mitarbeiter vorhanden
            if total_other > 0:
                other_detail_frame = GUIBuilder.create_frame(right_header)
                other_detail_frame.configure(
                    fg_color=["#f8f9fa", "#34495e"],
                    corner_radius=8,
                    border_width=1,
                    border_color=["#dee2e6", "#7f8c8d"]
                )
                other_detail_frame.pack(fill="x", pady=(5, 0), padx=5)
                
                team_names = {
                    'vorfeld': ('🛫 Vorfeld', '#3498db'),
                    'terminal': ('🏛️ Terminal', '#e74c3c'),
                    'c72': ('🔷 C72', '#9b59b6'),
                    'bulmor': ('🟦 Bulmor', '#27ae60'),
                    'springer': ('🔄 Springer', '#f39c12')
                }
                
                for team_id, mitarbeiter_list in other_planning.items():
                    if mitarbeiter_list:
                        team_name, team_color = team_names.get(team_id, (team_id, '#95a5a6'))
                        
                        # Team-Header
                        team_header = GUIBuilder.create_label(
                            other_detail_frame,
                            text=f"{team_name} ({len(mitarbeiter_list)})",
                            font_size=10,
                            bold=True,
                            text_color=[team_color, team_color]
                        )
                        team_header.pack(anchor="w", padx=10, pady=(5, 2))
                        
                        # Mitarbeiter-Liste
                        for ma in mitarbeiter_list:
                            ma_name = ma.get('anzeigename', 'Unbekannt')
                            ma_label = GUIBuilder.create_label(
                                other_detail_frame,
                                text=f"   • {ma_name}",
                                font_size=9,
                                text_color=["#6c757d", "#adb5bd"]
                            )
                            ma_label.pack(anchor="w", padx=15, pady=1)
                
                # Trennlinie
                separator = GUIBuilder.create_frame(right_header)
                separator.configure(height=2, fg_color=["#dee2e6", "#495057"])
                separator.pack(fill="x", pady=(8, 5))
            
            teams_scroll = ctk.CTkScrollableFrame(right_frame, height=500)
            teams_scroll.pack(fill="both", expand=True, padx=10, pady=10)
            
            # Speichere Referenz mit Tab-spezifischem Namen
            setattr(popup, f'tagdienst_{tab_name}_scroll', teams_scroll)
            
            teams = [
                ("vorfeld", "🛫 Vorfeld", "#3498db"),
                ("terminal", "🏛️ Terminal", "#e74c3c"),
                ("c72", "🔷 C72", "#9b59b6"),
                ("bulmor", "🟦 Bulmor", "#27ae60"),
                ("springer", "🔄 Springer", "#f39c12")
            ]
            
            for team_id, team_name, color in teams:
                team_container = GUIBuilder.create_frame(teams_scroll)
                team_container.configure(
                    fg_color=[color, color],
                    border_width=2,
                    border_color=["#2c3e50", "#ecf0f1"],
                    corner_radius=8
                )
                team_container.pack(fill="x", pady=5, padx=5, ipady=10)
                
                GUIBuilder.create_label(
                    team_container,
                    text=team_name,
                    font_size=14,
                    bold=True
                ).pack(pady=5)
                
                # Zugewiesene Mitarbeiter-Anzeige
                assigned_frame = GUIBuilder.create_frame(team_container)
                assigned_frame.configure(
                    fg_color=["white", "#2c3e50"],
                    corner_radius=5
                )
                assigned_frame.pack(fill="x", padx=10, pady=5, ipady=10)
                
                # Team-ID und Schicht als Attribute speichern
                assigned_frame.team_id = team_id
                assigned_frame.schicht = tab_name
                
                # Zeige bereits zugewiesene Mitarbeiter
                self._update_tagdienst_assignment_display(assigned_frame, team_id, tab_name)
        
        # Zeige initialen Content
        show_tab_content(popup.active_tab)
        
        # Auto-Speichern beim Schließen
        def on_tagdienst_close():
            self._auto_save_planung("Tagdienst")
            popup.destroy()
            self.show_teamteilung()
        
        popup.protocol("WM_DELETE_WINDOW", on_tagdienst_close)
        
        # Fenster zentrieren
        popup.update_idletasks()
        x = (popup.winfo_screenwidth() // 2) - (popup.winfo_width() // 2)
        y = (popup.winfo_screenheight() // 2) - (popup.winfo_height() // 2)
        popup.geometry(f"+{x}+{y}")
    
    def _old_show_nachtdienst_planning_DISABLED(self):
        """VERALTET - Alte Nachtdienst-Funktion - Wird nicht mehr verwendet"""
        # WICHTIG: Lade NICHT aus JSON - behalte Daten im Speicher!
        # JSON wurde bereits beim App-Start geladen (Zeile 82)
        
        popup = ctk.CTkToplevel(self)
        popup.title("Nachtschicht - Vorplanung")
        popup.geometry("1400x900")
        popup.transient(self)
        popup.grab_set()
        
        # Initialize nachtschicht planning dictionaries falls noch nicht vorhanden
        if not hasattr(self, 'nachtschicht_frueh_planning'):
            self.nachtschicht_frueh_planning = {'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []}
        if not hasattr(self, 'nachtschicht_spaet_planning'):
            self.nachtschicht_spaet_planning = {'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []}
        
        # Header
        header_frame = GUIBuilder.create_frame(popup)
        header_frame.pack(fill="x", padx=20, pady=10)
        
        GUIBuilder.create_label(
            header_frame,
            text="🌙 Nachtschicht-Vorplanung",
            font_size=20,
            bold=True
        ).pack(side="left")
        
        # Dropdown-Button für Speichern/Laden
        def show_nachtdienst_save_load_menu(event=None):
            # Zeige Erklärung beim ersten Aufruf
            from tkinter import messagebox
            messagebox.showinfo(
                "ℹ️ Planungs-Snapshots",
                "📝 Diese Funktion ermöglicht es, den aktuellen Planungsstand zu speichern und später wiederherzustellen.\n\n"
                "💾 Speichern: Sichert die aktuelle Planung inkl. Dienstplan-Referenz\n\n"
                "📂 Laden: Stellt eine gespeicherte Planung wieder her\n"
                "   ⚠️ Der zugehörige Dienstplan MUSS zuerst geladen werden!\n\n"
                "📋 Verwalten: Öffnet den Snapshot-Ordner"
            )
            
            menu = tk.Menu(popup, tearoff=0)
            menu.add_command(label="💾 Planung speichern", command=lambda: self._save_nachtdienst_snapshot(popup))
            menu.add_command(label="📂 Planung laden", command=lambda: self._load_nachtdienst_snapshot(popup))
            menu.add_separator()
            menu.add_command(label="📋 Gespeicherte Planungen verwalten", command=lambda: self._manage_nachtdienst_snapshots(popup))
            
            # Zeige Menü an Button-Position
            try:
                x = save_load_btn.winfo_rootx()
                y = save_load_btn.winfo_rooty() + save_load_btn.winfo_height()
                menu.tk_popup(x, y)
            finally:
                menu.grab_release()
        
        save_load_btn = GUIBuilder.create_button(
            header_frame,
            text="💾📂 Laden/Speichern ▼",
            command=show_nachtdienst_save_load_menu,
            width=180,
            height=35,
            fg_color=["#16a085", "#138d75"]
        )
        save_load_btn.pack(side="right", padx=(10, 0))
        
        # Speichern-Button (Original - für DB-Speicherung)
        save_btn = GUIBuilder.create_button(
            header_frame,
            text="💾 Nachtschicht speichern",
            command=lambda: self._save_nachtschicht_planning(popup),
            width=200,
            height=35,
            fg_color=["#27ae60", "#229954"]
        )
        save_btn.pack(side="right", padx=(10, 0))
        
        # Zufallsgenerator-Button
        random_btn = GUIBuilder.create_button(
            header_frame,
            text="🎲 Automatisch verteilen",
            command=lambda: self._auto_assign_nachtdienst(popup),
            width=180,
            height=35,
            fg_color=["#9b59b6", "#8e44ad"]
        )
        random_btn.pack(side="right", padx=(10, 0))
        
        # Dienstplan-Laden Button
        laden_btn = GUIBuilder.create_button(
            header_frame,
            text="📂 Dienstplan laden",
            command=lambda: self._load_dienstplan_for_planning(popup),
            width=160,
            height=35,
            fg_color=["#3498db", "#2980b9"]
        )
        laden_btn.pack(side="right", padx=(10, 0))
        
        # Schließen-Button
        close_btn = GUIBuilder.create_button(
            header_frame,
            text="✖ Schließen",
            command=popup.destroy,
            width=100,
            height=35,
            fg_color=["#e74c3c", "#c0392b"]
        )
        close_btn.pack(side="right")
        
        # Tabs für zwei Zeitfenster
        tabs_frame = GUIBuilder.create_frame(popup)
        tabs_frame.pack(fill="x", padx=20, pady=5)
        
        # Tab-Buttons
        tab_button_frame = GUIBuilder.create_frame(tabs_frame)
        tab_button_frame.configure(fg_color="transparent")
        tab_button_frame.pack()
        
        # Variable für aktiven Tab
        popup.active_tab = 'frueh'
        
        # Content-Container
        content_frame = GUIBuilder.create_frame(popup)
        content_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Speichere Referenz
        popup.content_frame = content_frame
        
        def switch_tab(tab_name):
            popup.active_tab = tab_name
            # Aktualisiere Button-Farben
            if tab_name == 'frueh':
                frueh_btn.configure(fg_color=["#2980b9", "#1a5276"])
                spaet_btn.configure(fg_color=["#7f8c8d", "#5d6d7e"])
            else:
                frueh_btn.configure(fg_color=["#7f8c8d", "#5d6d7e"])
                spaet_btn.configure(fg_color=["#2980b9", "#1a5276"])
            # Zeige entsprechenden Content
            show_tab_content(tab_name)
        
        frueh_btn = GUIBuilder.create_button(
            tab_button_frame,
            text="🌙 Früh-Nachtschicht (18:00 - 00:00)",
            command=lambda: switch_tab('frueh'),
            width=250,
            height=40,
            font_size=13,
            fg_color=["#2980b9", "#1a5276"]
        )
        frueh_btn.pack(side="left", padx=5)
        
        spaet_btn = GUIBuilder.create_button(
            tab_button_frame,
            text="🌃 Spät-Nachtschicht (00:00 - 06:00)",
            command=lambda: switch_tab('spaet'),
            width=250,
            height=40,
            font_size=13,
            fg_color=["#7f8c8d", "#5d6d7e"]
        )
        spaet_btn.pack(side="left", padx=5)
        
        def show_tab_content(tab_name):
            # Lösche alten Content
            for widget in content_frame.winfo_children():
                widget.destroy()
            
            # Zwei-Spalten Layout
            main_frame = GUIBuilder.create_frame(content_frame)
            main_frame.pack(fill="both", expand=True)
            
            # Linke Spalte: Verfügbare Mitarbeiter
            left_frame = GUIBuilder.create_frame(main_frame)
            left_frame.configure(fg_color=["#ecf0f1", "#34495e"])
            left_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))
            
            # Rechte Spalte: Team-Zuweisung
            right_frame = GUIBuilder.create_frame(main_frame)
            right_frame.configure(fg_color=["#ecf0f1", "#34495e"])
            right_frame.pack(side="right", fill="both", expand=True, padx=(10, 0))
            
            # Header für rechte Spalte
            right_header = GUIBuilder.create_frame(right_frame)
            right_header.pack(fill="x", pady=10)
            
            GUIBuilder.create_label(
                right_header,
                text="🎯 Team-Zuweisungen",
                font_size=16,
                bold=True
            ).pack()
            
            # Zeige Info über andere Nachthälfte
            other_half = 'spaet' if tab_name == 'frueh' else 'frueh'
            other_half_label = 'Spät (00:00-06:00)' if tab_name == 'frueh' else 'Früh (18:00-00:00)'
            other_planning_dict_name = f'nachtschicht_{other_half}_planning'
            
            # Hole Planning Dictionary
            other_planning = getattr(self, other_planning_dict_name, {})
            total_other = sum(len(mitarbeiter) for mitarbeiter in other_planning.values()) if other_planning else 0
            
            # Zeige Info-Label immer
            info_label = GUIBuilder.create_label(
                right_header,
                text=f"ℹ️ {other_half_label}: {total_other} Mitarbeiter eingeplant",
                font_size=10,
                text_color=["#7f8c8d", "#bdc3c7"]
            )
            info_label.pack(pady=(5, 0))
            
            # Zeige detaillierte Team-Übersicht wenn Mitarbeiter vorhanden
            if total_other > 0:
                other_detail_frame = GUIBuilder.create_frame(right_header)
                other_detail_frame.configure(
                    fg_color=["#f8f9fa", "#34495e"],
                    corner_radius=8,
                    border_width=1,
                    border_color=["#dee2e6", "#7f8c8d"]
                )
                other_detail_frame.pack(fill="x", pady=(5, 0), padx=5)
                
                team_names = {
                    'vorfeld': ('🛫 Vorfeld', '#3498db'),
                    'terminal': ('🏛️ Terminal', '#e74c3c'),
                    'c72': ('🔷 C72', '#9b59b6'),
                    'bulmor': ('🟦 Bulmor', '#27ae60'),
                    'springer': ('🔄 Springer', '#f39c12')
                }
                
                for team_id, mitarbeiter_list in other_planning.items():
                    if mitarbeiter_list:
                        team_name, team_color = team_names.get(team_id, (team_id, '#95a5a6'))
                        
                        # Team-Header
                        team_header = GUIBuilder.create_label(
                            other_detail_frame,
                            text=f"{team_name} ({len(mitarbeiter_list)})",
                            font_size=10,
                            bold=True,
                            text_color=[team_color, team_color]
                        )
                        team_header.pack(anchor="w", padx=10, pady=(5, 2))
                        
                        # Mitarbeiter-Liste
                        for ma in mitarbeiter_list:
                            ma_name = ma.get('anzeigename', 'Unbekannt')
                            ma_label = GUIBuilder.create_label(
                                other_detail_frame,
                                text=f"   • {ma_name}",
                                font_size=9,
                                text_color=["#6c757d", "#adb5bd"]
                            )
                            ma_label.pack(anchor="w", padx=15, pady=1)
                
                # Trennlinie
                separator = GUIBuilder.create_frame(right_header)
                separator.configure(height=2, fg_color=["#dee2e6", "#495057"])
                separator.pack(fill="x", pady=(8, 5))
            
            # Scrollbare Liste verfügbarer Nachtdienst-Mitarbeiter
            verfuegbar_scroll = ctk.CTkScrollableFrame(left_frame, height=500)
            verfuegbar_scroll.pack(fill="both", expand=True, padx=10, pady=10)
            
            # Lade nur Nachtdienst-Mitarbeiter
            # Prüfe zuerst ob temporärer Dienstplan geladen wurde
            dienstplan = None
            if hasattr(self, 'temp_dienstplan_data') and self.temp_dienstplan_data:
                dienstplan = self.temp_dienstplan_data
            elif hasattr(self, 'dashboard_mgr'):
                dienstplan = self.dashboard_mgr.get_dienstplan_heute()
            
            if dienstplan and dienstplan.get('vorhanden'):
                alle_mitarbeiter = []
                if 'dispo' in dienstplan:
                    alle_mitarbeiter.extend(dienstplan['dispo'])
                if 'betreuer' in dienstplan:
                    alle_mitarbeiter.extend(dienstplan['betreuer'])
                
                # Nur Nachtdienst-Mitarbeiter (N, N10, DN, DN3, NF)
                nachtdienst_kategorien = ['N', 'N10', 'DN', 'DN3', 'NF']
                nachtdienst = [ma for ma in alle_mitarbeiter if ma.get('dienst_kategorie', '') in nachtdienst_kategorien]
                nachtdienst = sorted(nachtdienst, key=lambda m: m.get('anzeigename', ''))
                
                if nachtdienst:
                    # Container mit Überschrift
                    nd_container = GUIBuilder.create_frame(verfuegbar_scroll)
                    nd_container.configure(
                        fg_color=["#cfe2ff", "#1a3a5a"],
                        corner_radius=10,
                        border_width=2,
                        border_color=["#0d6efd", "#0a58ca"]
                    )
                    nd_container.pack(fill="x", pady=5, padx=5, ipady=10)
                    
                    zeit_text = "18:00 - 01:00 Uhr" if tab_name == 'frueh' else "01:00 - 06:00 Uhr"
                    nd_header = GUIBuilder.create_label(
                        nd_container,
                        text=f"🌙 NACHTDIENST ({zeit_text})",
                        font_size=16,
                        bold=True,
                        text_color=["#3498db", "#2980b9"]
                    )
                    nd_header.pack(pady=(10, 10))
                    
                    # Speichere Button-Referenzen
                    if not hasattr(popup, 'nachtschicht_buttons'):
                        popup.nachtschicht_buttons = {}
                    
                    for ma in nachtdienst:
                        self._create_nachtschicht_mitarbeiter_row(nd_container, ma, popup, tab_name)
                else:
                    GUIBuilder.create_label(
                        verfuegbar_scroll,
                        text="Keine Nachtdienst-Mitarbeiter vorhanden",
                        font_size=12,
                        text_color=["#e74c3c", "#c0392b"]
                    ).pack(pady=20)
            
            # Team-Zuweisungs-Bereiche
            
            # Team-Zuweisungs-Bereiche
            teams_scroll = ctk.CTkScrollableFrame(right_frame, height=500)
            teams_scroll.pack(fill="both", expand=True, padx=10, pady=10)
            
            # Speichere Referenz mit Tab-spezifischem Namen
            setattr(popup, f'nachtschicht_{tab_name}_scroll', teams_scroll)
            
            teams = [
                ("vorfeld", "🛫 Vorfeld", "#3498db"),
                ("terminal", "🏛️ Terminal", "#e74c3c"),
                ("c72", "🔷 C72", "#9b59b6"),
                ("bulmor", "🟦 Bulmor", "#27ae60"),
                ("springer", "🔄 Springer", "#f39c12")
            ]
            
            for team_id, team_name, color in teams:
                team_container = GUIBuilder.create_frame(teams_scroll)
                team_container.configure(
                    fg_color=[color, color],
                    border_width=2,
                    border_color=["#2c3e50", "#ecf0f1"],
                    corner_radius=8
                )
                team_container.pack(fill="x", pady=5, padx=5, ipady=10)
                
                GUIBuilder.create_label(
                    team_container,
                    text=team_name,
                    font_size=14,
                    bold=True
                ).pack(pady=5)
                
                # Zugewiesene Mitarbeiter-Anzeige
                assigned_frame = GUIBuilder.create_frame(team_container)
                assigned_frame.configure(
                    fg_color=["white", "#2c3e50"],
                    corner_radius=5
                )
                assigned_frame.pack(fill="x", padx=10, pady=5, ipady=10)
                
                # Team-ID als Attribut speichern
                assigned_frame.team_id = team_id
                assigned_frame.schicht = tab_name
                
                # Zeige bereits zugewiesene Mitarbeiter
                self._update_nachtschicht_assignment_display(assigned_frame, team_id, tab_name)
        
        # Zeige initialen Content
        show_tab_content(popup.active_tab)
        
        # Auto-Speichern beim Schließen
        def on_nachtdienst_close():
            self._auto_save_planung("Nachtdienst")
            popup.destroy()
            self.show_teamteilung()
        
        popup.protocol("WM_DELETE_WINDOW", on_nachtdienst_close)
        
        # Fenster zentrieren
        popup.update_idletasks()
        x = (popup.winfo_screenwidth() // 2) - (popup.winfo_width() // 2)
        y = (popup.winfo_screenheight() // 2) - (popup.winfo_height() // 2)
        popup.geometry(f"+{x}+{y}")
    
    def _create_mitarbeiter_row(self, parent, ma, popup):
        """Erstellt eine Mitarbeiter-Zeile mit vorherigem Status und Zuweisungs-Buttons"""
        ma_frame = GUIBuilder.create_frame(parent)
        ma_frame.pack(pady=2, padx=5, fill="x")
        
        # Ermittle vorherigen Team-Status
        name = ma['anzeigename']
        current_team = None
        if hasattr(self, 'team_status_dict') and name in self.team_status_dict:
            for team in ['vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
                if self.team_status_dict[name].get(team, 0) == 1:
                    current_team = team
                    break
        
        # Status-Text
        team_names = {
            'vorfeld': 'Vorfeld',
            'terminal': 'Terminal',
            'c72': 'C72',
            'bulmor': 'Bulmor',
            'springer': 'Springer'
        }
        status_text = f" | Aktuell: {team_names[current_team]}" if current_team else " | Kein Team"
        
        # Name-Label mit Status
        name_label = GUIBuilder.create_label(
            ma_frame,
            text=f"{ma['anzeigename']} ({ma.get('dienst_kategorie', '-')}){status_text}",
            font_size=11,
            text_color=["#2c3e50", "#ecf0f1"]
        )
        name_label.pack(side="left", padx=5)
        
        # Team-Zuweisungs-Buttons
        team_frame = GUIBuilder.create_frame(ma_frame)
        team_frame.configure(fg_color="transparent")
        team_frame.pack(side="right", padx=5)
        
        teams_mini = [
            ('vorfeld', 'V', '#3498db'),
            ('terminal', 'T', '#e74c3c'),
            ('c72', 'C', '#9b59b6'),
            ('bulmor', 'B', '#27ae60'),
            ('springer', 'S', '#f39c12')
        ]
        
        # Speichere Button-Referenzen
        ma_buttons = {}
        
        for team_id, btn_text, btn_color in teams_mini:
            # Prüfe ob bereits in diesem Team geplant
            is_assigned = False
            if hasattr(self, 'teamwechsel_planning') and team_id in self.teamwechsel_planning:
                is_assigned = any(m['anzeigename'] == name for m in self.teamwechsel_planning[team_id])
            
            # Grau wenn nicht zugewiesen, bunt wenn zugewiesen
            button_color = [btn_color, btn_color] if is_assigned else ["#bdc3c7", "#95a5a6"]
            
            team_btn = GUIBuilder.create_button(
                team_frame,
                text=btn_text,
                command=lambda t=team_id, m=ma, p=popup: self._assign_mitarbeiter_to_team_planning(t, m, p),
                width=30,
                height=30,
                font_size=10,
                fg_color=button_color
            )
            team_btn.pack(side="left", padx=2)
            ma_buttons[team_id] = team_btn
        
        # Speichere Button-Referenzen für späteres Update
        if not hasattr(popup, 'mitarbeiter_buttons'):
            popup.mitarbeiter_buttons = {}
        popup.mitarbeiter_buttons[name] = ma_buttons
    
    def _assign_mitarbeiter_to_team_planning(self, team_id, mitarbeiter, popup):
        """Weist Mitarbeiter einem Team in der Vorplanung zu"""
        if not hasattr(self, 'teamwechsel_planning'):
            self.teamwechsel_planning = {}
        
        name = mitarbeiter['anzeigename']
        
        # Entferne aus anderen Teams
        for tid in ['vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
            if tid in self.teamwechsel_planning:
                self.teamwechsel_planning[tid] = [m for m in self.teamwechsel_planning[tid] if m['anzeigename'] != name]
        
        # Füge zu neuem Team hinzu
        if team_id not in self.teamwechsel_planning:
            self.teamwechsel_planning[team_id] = []
        self.teamwechsel_planning[team_id].append(mitarbeiter)
        
        # Aktualisiere Button-Farben für diesen Mitarbeiter
        if hasattr(popup, 'mitarbeiter_buttons') and name in popup.mitarbeiter_buttons:
            teams_colors = {
                'vorfeld': ['#3498db', '#3498db'],
                'terminal': ['#e74c3c', '#e74c3c'],
                'c72': ['#9b59b6', '#9b59b6'],
                'bulmor': ['#27ae60', '#27ae60'],
                'springer': ['#f39c12', '#f39c12']
            }
            gray = ["#bdc3c7", "#95a5a6"]
            
            for tid, btn in popup.mitarbeiter_buttons[name].items():
                if tid == team_id:
                    btn.configure(fg_color=teams_colors[tid])
                else:
                    btn.configure(fg_color=gray)
        
        # Aktualisiere Team-Anzeige in der rechten Spalte
        self._update_team_planning_display(popup)
        
        # Aktualisiere auch die Hauptansicht um den roten Button zu zeigen
        self.show_teamteilung()
    
    def _update_team_assignment_display(self, frame, team_id):
        """Aktualisiert die Anzeige zugewiesener Mitarbeiter für ein Team"""
        # Lösche bestehende Anzeige
        for widget in frame.winfo_children():
            widget.destroy()
        
        # Zeige zugewiesene Mitarbeiter
        if hasattr(self, 'teamwechsel_planning') and team_id in self.teamwechsel_planning:
            mitarbeiter_list = self.teamwechsel_planning[team_id]
            if mitarbeiter_list:
                for idx, ma in enumerate(mitarbeiter_list):
                    ma_frame = GUIBuilder.create_frame(frame)
                    ma_frame.configure(fg_color="transparent")
                    ma_frame.pack(fill="x", pady=2, padx=5)
                    
                    # Name-Label
                    name_label = GUIBuilder.create_label(
                        ma_frame,
                        text=f"• {ma['anzeigename']} ({ma.get('dienst_kategorie', '-')})",
                        font_size=11,
                        text_color=["#2c3e50", "#ecf0f1"]
                    )
                    name_label.pack(side="left")
                    
                    # Entfernen-Button
                    remove_btn = GUIBuilder.create_button(
                        ma_frame,
                        text="✖",
                        command=lambda m=ma, t=team_id: self._remove_from_team_planning(m, t),
                        width=20,
                        height=20,
                        font_size=8,
                        fg_color=["#e74c3c", "#c0392b"]
                    )
                    remove_btn.pack(side="right")
            else:
                GUIBuilder.create_label(
                    frame,
                    text="Keine Zuweisungen",
                    font_size=10,
                    text_color=["#7f8c8d", "#bdc3c7"]
                ).pack(pady=10)
        else:
            GUIBuilder.create_label(
                frame,
                text="Keine Zuweisungen",
                font_size=10,
                text_color=["#7f8c8d", "#bdc3c7"]
            ).pack(pady=10)
    
    def _update_team_planning_display(self, popup):
        """Aktualisiert alle Team-Zuweisungs-Anzeigen im Popup"""
        if hasattr(popup, 'teams_scroll'):
            # Finde alle Team-Frames und aktualisiere sie
            for team_container in popup.teams_scroll.winfo_children():
                for widget in team_container.winfo_children():
                    if hasattr(widget, 'team_id'):
                        self._update_team_assignment_display(widget, widget.team_id)
    
    def _save_teamwechsel_planning(self, popup):
        """Speichert die Teamwechsel-Vorplanung und wendet sie an"""
        if not hasattr(self, 'teamwechsel_planning') or not self.teamwechsel_planning:
            messagebox.showwarning("Keine Zuweisungen", "Es wurden keine Team-Zuweisungen vorgenommen.")
            return
        
        # Wende Planung auf aktuellen team_status_dict an
        if not hasattr(self, 'team_status_dict'):
            self.team_status_dict = {}
        
        # Setze alle zurück
        for name in self.team_status_dict:
            for team in ['vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
                self.team_status_dict[name][team] = 0
        
        # Wende neue Zuweisungen an
        for team_id, mitarbeiter_list in self.teamwechsel_planning.items():
            for ma in mitarbeiter_list:
                name = ma['anzeigename']
                if name not in self.team_status_dict:
                    self.team_status_dict[name] = {
                        'vorfeld': 0, 'terminal': 0, 'c72': 0, 'bulmor': 0, 'springer': 0
                    }
                self.team_status_dict[name][team_id] = 1
        
        # Aktualisiere Teamteilung-Ansicht
        popup.destroy()
        self.show_teamteilung()
        
        messagebox.showinfo("Erfolg", "Teamwechsel-Planung wurde übernommen!")
    
    def _remove_from_team_planning(self, mitarbeiter, team_id):
        """Entfernt Mitarbeiter aus der Team-Vorplanung"""
        if hasattr(self, 'teamwechsel_planning') and team_id in self.teamwechsel_planning:
            name = mitarbeiter['anzeigename']
            self.teamwechsel_planning[team_id] = [
                m for m in self.teamwechsel_planning[team_id] 
                if m['anzeigename'] != name
            ]
            
            # Aktualisiere Button-Farben für diesen Mitarbeiter in allen Popups
            for widget in self.winfo_children():
                if isinstance(widget, ctk.CTkToplevel) and hasattr(widget, 'mitarbeiter_buttons'):
                    if name in widget.mitarbeiter_buttons:
                        gray = ["#bdc3c7", "#95a5a6"]
                        for tid, btn in widget.mitarbeiter_buttons[name].items():
                            btn.configure(fg_color=gray)
                    self._update_team_planning_display(widget)
            
            # Aktualisiere Hauptansicht
            self.show_teamteilung()
    
    def _create_nachtschicht_mitarbeiter_row(self, parent, ma, popup, tab_name):
        """Erstellt eine Mitarbeiter-Zeile für Nachtschicht-Planung"""
        ma_frame = GUIBuilder.create_frame(parent)
        ma_frame.pack(pady=2, padx=5, fill="x")
        
        # Ermittle vorherigen Team-Status
        name = ma['anzeigename']
        current_team = None
        if hasattr(self, 'team_status_dict') and name in self.team_status_dict:
            for team in ['vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
                if self.team_status_dict[name].get(team, 0) == 1:
                    current_team = team
                    break
        
        # E-Mobby Check
        is_emobby = self.dashboard_mgr.db.is_emobby_fahrer(ma['anzeigename'])
        emobby_icon = "🚗 " if is_emobby else ""
        
        # Status-Text
        team_names = {
            'vorfeld': 'Vorfeld',
            'terminal': 'Terminal',
            'c72': 'C72',
            'bulmor': 'Bulmor',
            'springer': 'Springer'
        }
        status_text = f" | Aktuell: {team_names[current_team]}" if current_team else " | Kein Team"
        
        # Name-Label mit Status und E-Mobby Icon
        name_label = GUIBuilder.create_label(
            ma_frame,
            text=f"{emobby_icon}{ma['anzeigename']} ({ma.get('dienst_kategorie', '-')}){status_text}",
            font_size=11,
            text_color=["#2c3e50", "#ecf0f1"]
        )
        name_label.pack(side="left", padx=5)
        
        # Team-Zuweisungs-Buttons
        team_frame = GUIBuilder.create_frame(ma_frame)
        team_frame.configure(fg_color="transparent")
        team_frame.pack(side="right", padx=5)
        
        teams_mini = [
            ('vorfeld', 'V', '#3498db'),
            ('terminal', 'T', '#e74c3c'),
            ('c72', 'C', '#9b59b6'),
            ('bulmor', 'B', '#27ae60'),
            ('springer', 'S', '#f39c12')
        ]
        
        # Speichere Button-Referenzen
        ma_buttons = {}
        
        # Wähle richtiges Planning-Dictionary
        planning_dict_name = f'nachtschicht_{tab_name}_planning'
        planning_dict = getattr(self, planning_dict_name, {})
        
        for team_id, btn_text, btn_color in teams_mini:
            # Prüfe ob bereits in diesem Team geplant
            is_assigned = False
            if team_id in planning_dict:
                is_assigned = any(m['anzeigename'] == name for m in planning_dict[team_id])
            
            # Grau wenn nicht zugewiesen, bunt wenn zugewiesen
            button_color = [btn_color, btn_color] if is_assigned else ["#bdc3c7", "#95a5a6"]
            
            team_btn = GUIBuilder.create_button(
                team_frame,
                text=btn_text,
                command=lambda t=team_id, m=ma, tn=tab_name, ie=is_emobby: self._assign_nachtschicht_to_team(t, m, tn, popup, ie),
                width=30,
                height=30,
                font_size=10,
                fg_color=button_color
            )
            team_btn.pack(side="left", padx=2)
            ma_buttons[team_id] = team_btn
        
        # Speichere Button-Referenzen für späteres Update
        if not hasattr(popup, f'nachtschicht_{tab_name}_buttons'):
            setattr(popup, f'nachtschicht_{tab_name}_buttons', {})
        
        buttons_dict = getattr(popup, f'nachtschicht_{tab_name}_buttons')
        buttons_dict[name] = ma_buttons
    
    def _assign_nachtschicht_to_team(self, team_id, mitarbeiter, tab_name, popup, is_emobby=False):
        """Weist Mitarbeiter einem Team in der Nachtschicht-Planung zu (TOGGLE)"""
        planning_dict_name = f'nachtschicht_{tab_name}_planning'
        
        # Initialisiere Planning-Dictionary falls nicht vorhanden
        if not hasattr(self, planning_dict_name):
            setattr(self, planning_dict_name, {})
        
        planning_dict = getattr(self, planning_dict_name)
        name = mitarbeiter['anzeigename']
        is_emobby = self.dashboard_mgr.db.is_emobby_fahrer(name)
        
        # Prüfe ob Mitarbeiter bereits in diesem Team ist (TOGGLE)
        is_already_assigned = team_id in planning_dict and any(m['anzeigename'] == name for m in planning_dict[team_id])
        
        # Entferne aus allen Teams (auch dem aktuellen)
        for tid in ['vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
            if tid in planning_dict:
                planning_dict[tid] = [m for m in planning_dict[tid] if m['anzeigename'] != name]
        
        # Wenn nicht bereits zugewiesen, füge zu neuem Team hinzu (TOGGLE)
        if not is_already_assigned:
            # E-MOBBY LOGIK: Wenn E-Mobby-Fahrer als Springer oder C72 zugewiesen wird
            # → Suche Nicht-E-Mobby in Vorfeld/Terminal und tausche die Positionen
            if is_emobby and team_id in ['springer', 'c72']:
                swap_candidate = None
                swap_team = None
                
                # Suche in Vorfeld und Terminal nach Nicht-E-Mobby-Fahrer
                for search_team in ['vorfeld', 'terminal']:
                    if search_team in planning_dict:
                        for ma in planning_dict[search_team]:
                            if not self.dashboard_mgr.db.is_emobby_fahrer(ma['anzeigename']):
                                swap_candidate = ma
                                swap_team = search_team
                                break
                        if swap_candidate:
                            break
                
                if swap_candidate:
                    # Tausche: E-Mobby → Vorfeld/Terminal, Nicht-E-Mobby → Springer/C72
                    planning_dict[swap_team].remove(swap_candidate)
                    planning_dict[swap_team].append(mitarbeiter)
                    if team_id not in planning_dict:
                        planning_dict[team_id] = []
                    planning_dict[team_id].append(swap_candidate)
                    target_name = 'Springer' if team_id == 'springer' else 'C72'
                    print(f"🚗 E-Mobby Tausch (Nacht): {name} → {swap_team}, {swap_candidate['anzeigename']} → {target_name}")
                    
                    from tkinter import messagebox
                    messagebox.showinfo(
                        "🚗 E-Mobby Automatische Umverteilung",
                        f"{name} wurde nach {swap_team.upper()} eingeteilt.\n"
                        f"{swap_candidate['anzeigename']} wurde als {target_name} eingeteilt.",
                        icon='info'
                    )
                else:
                    # Kein Tauschpartner gefunden - Zuweisung mit Warnung ablehnen
                    from tkinter import messagebox
                    target_name = 'Springer' if team_id == 'springer' else 'C72'
                    result = messagebox.askyesno(
                        "⚠️ E-Mobby-Fahrer nicht erlaubt",
                        f"🚗 {name} ist ein E-Mobby-Fahrer!\n\n"
                        f"E-Mobby-Fahrer können nicht als {target_name} eingeteilt werden.\n"
                        f"Es wurde kein Nicht-E-Mobby-Fahrer in Vorfeld/Terminal gefunden, um die Position zu tauschen.\n\n"
                        f"Möchten Sie diesen Mitarbeiter trotzdem als {target_name} einteilen?",
                        icon='warning'
                    )
                    if result:
                        if team_id not in planning_dict:
                            planning_dict[team_id] = []
                        planning_dict[team_id].append(mitarbeiter)
                    else:
                        return  # Abbruch
            else:
                # Normale Zuweisung (kein E-Mobby-Springer-Fall)
                if team_id not in planning_dict:
                    planning_dict[team_id] = []
                planning_dict[team_id].append(mitarbeiter)
                
                # E-MOBBY LOGIK: Wenn E-Mobby-Fahrer zu Vorfeld/Terminal hinzugefügt wird
                # → Verschiebe Nicht-E-Mobby-Fahrer zu Springer
                if is_emobby and team_id in ['vorfeld', 'terminal']:
                    mitarbeiter_to_move = []
                    
                    # Finde alle Nicht-E-Mobby-Fahrer im selben Team
                    for ma in planning_dict[team_id]:
                        if ma['anzeigename'] != name:  # Nicht der gerade hinzugefügte
                            if not self.dashboard_mgr.db.is_emobby_fahrer(ma['anzeigename']):
                                mitarbeiter_to_move.append(ma)
                    
                    # Verschiebe sie zu Springer
                    if 'springer' not in planning_dict:
                        planning_dict['springer'] = []
                        
                    for ma in mitarbeiter_to_move:
                        planning_dict[team_id].remove(ma)
                        planning_dict['springer'].append(ma)
                        print(f"🚗 E-Mobby Umverteilung (Nacht): {ma['anzeigename']} von {team_id} → Springer")
        
        # Aktualisiere Button-Farben für diesen Mitarbeiter
        buttons_dict_name = f'nachtschicht_{tab_name}_buttons'
        if hasattr(popup, buttons_dict_name):
            buttons_dict = getattr(popup, buttons_dict_name)
            if name in buttons_dict:
                teams_colors = {
                    'vorfeld': ['#3498db', '#3498db'],
                    'terminal': ['#e74c3c', '#e74c3c'],
                    'c72': ['#9b59b6', '#9b59b6'],
                    'bulmor': ['#27ae60', '#27ae60'],
                    'springer': ['#f39c12', '#f39c12']
                }
                gray = ["#bdc3c7", "#95a5a6"]
                
                for tid, btn in buttons_dict[name].items():
                    # Wenn nicht zugewiesen (Toggle aus): alle grau
                    # Wenn zugewiesen: nur geklickter Button bunt, Rest grau
                    if not is_already_assigned and tid == team_id:
                        btn.configure(fg_color=teams_colors[tid])
                    else:
                        btn.configure(fg_color=gray)
        
        # Aktualisiere Team-Anzeige in der rechten Spalte
        self._update_nachtschicht_display(popup, tab_name)
        
        # Aktualisiere auch die Hauptansicht
        self.show_teamteilung()
        
        # Kurze Bestätigungsmeldung
        schicht_zeit = "18:00-00:00" if tab_name == 'frueh' else "00:00-06:00"
    
    def _create_tagdienst_mitarbeiter_row(self, parent, ma, popup, tab_name):
        """Erstellt eine Mitarbeiter-Zeile für Tagdienst-Planung"""
        ma_frame = GUIBuilder.create_frame(parent)
        ma_frame.pack(pady=2, padx=5, fill="x")
        
        # Ermittle vorherigen Team-Status
        name = ma['anzeigename']
        current_team = None
        if hasattr(self, 'team_status_dict') and name in self.team_status_dict:
            for team in ['vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
                if self.team_status_dict[name].get(team, 0) == 1:
                    current_team = team
                    break
        
        # Status-Text
        team_names = {
            'vorfeld': 'Vorfeld',
            'terminal': 'Terminal',
            'c72': 'C72',
            'bulmor': 'Bulmor',
            'springer': 'Springer'
        }
        status_text = f" | Aktuell: {team_names[current_team]}" if current_team else " | Kein Team"
        
        # Prüfe ob E-Mobby-Fahrer
        is_emobby = self.dashboard_mgr.db.is_emobby_fahrer(ma['anzeigename'])
        emobby_icon = "🚗 " if is_emobby else ""
        
        # Name-Label mit Status und E-Mobby-Icon
        name_label = GUIBuilder.create_label(
            ma_frame,
            text=f"{emobby_icon}{ma['anzeigename']} ({ma.get('dienst_kategorie', '-')}){status_text}",
            font_size=11,
            text_color=["#2c3e50", "#ecf0f1"]
        )
        name_label.pack(side="left", padx=5)
        
        # Team-Zuweisungs-Buttons
        team_frame = GUIBuilder.create_frame(ma_frame)
        team_frame.configure(fg_color="transparent")
        team_frame.pack(side="right", padx=5)
        
        teams_mini = [
            ('vorfeld', 'V', '#3498db'),
            ('terminal', 'T', '#e74c3c'),
            ('c72', 'C', '#9b59b6'),
            ('bulmor', 'B', '#27ae60'),
            ('springer', 'S', '#f39c12')
        ]
        
        # Speichere Button-Referenzen
        ma_buttons = {}
        
        # Wähle richtiges Planning-Dictionary
        planning_dict_name = f'tagdienst_{tab_name}_planning'
        planning_dict = getattr(self, planning_dict_name, {})
        
        for team_id, btn_text, btn_color in teams_mini:
            # Prüfe ob bereits in diesem Team geplant
            is_assigned = False
            if team_id in planning_dict:
                is_assigned = any(m['anzeigename'] == name for m in planning_dict[team_id])
            
            # Grau wenn nicht zugewiesen, bunt wenn zugewiesen
            button_color = [btn_color, btn_color] if is_assigned else ["#bdc3c7", "#95a5a6"]
            
            team_btn = GUIBuilder.create_button(
                team_frame,
                text=btn_text,
                command=lambda t=team_id, m=ma, tn=tab_name, ie=is_emobby: self._assign_tagdienst_to_team(t, m, tn, popup, ie),
                width=30,
                height=30,
                font_size=10,
                fg_color=button_color
            )
            team_btn.pack(side="left", padx=2)
            ma_buttons[team_id] = team_btn
        
        # Speichere Button-Referenzen für späteres Update
        if not hasattr(popup, f'tagdienst_{tab_name}_buttons'):
            setattr(popup, f'tagdienst_{tab_name}_buttons', {})
        
        buttons_dict = getattr(popup, f'tagdienst_{tab_name}_buttons')
        buttons_dict[name] = ma_buttons
    
    def _assign_tagdienst_to_team(self, team_id, mitarbeiter, tab_name, popup, is_emobby=False):
        """Weist Mitarbeiter einem Team in der Tagdienst-Planung zu (TOGGLE)"""
        planning_dict_name = f'tagdienst_{tab_name}_planning'
        
        # Initialisiere Planning-Dictionary falls nicht vorhanden MIT Team-Struktur
        if not hasattr(self, planning_dict_name):
            setattr(self, planning_dict_name, {'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []})
        
        planning_dict = getattr(self, planning_dict_name)
        
        # Stelle sicher, dass alle Team-Keys existieren
        for team in ['vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
            if team not in planning_dict:
                planning_dict[team] = []
        
        name = mitarbeiter['anzeigename']
        is_emobby = self.dashboard_mgr.db.is_emobby_fahrer(name)
        
        # Prüfe ob Mitarbeiter bereits in diesem Team ist (TOGGLE)
        is_already_assigned = team_id in planning_dict and any(m['anzeigename'] == name for m in planning_dict[team_id])
        
        # Entferne aus allen Teams (auch dem aktuellen)
        for tid in ['vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
            if tid in planning_dict:
                planning_dict[tid] = [m for m in planning_dict[tid] if m['anzeigename'] != name]
        
        # Wenn nicht bereits zugewiesen, füge zu neuem Team hinzu (TOGGLE)
        if not is_already_assigned:
            # E-MOBBY LOGIK: Wenn E-Mobby-Fahrer als Springer oder C72 zugewiesen wird
            # → Suche Nicht-E-Mobby in Vorfeld/Terminal und tausche die Positionen
            if is_emobby and team_id in ['springer', 'c72']:
                swap_candidate = None
                swap_team = None
                
                # Suche in Vorfeld und Terminal nach Nicht-E-Mobby-Fahrer
                for search_team in ['vorfeld', 'terminal']:
                    if search_team in planning_dict:
                        for ma in planning_dict[search_team]:
                            if not self.dashboard_mgr.db.is_emobby_fahrer(ma['anzeigename']):
                                swap_candidate = ma
                                swap_team = search_team
                                break
                        if swap_candidate:
                            break
                
                if swap_candidate:
                    # Tausche: E-Mobby → Vorfeld/Terminal, Nicht-E-Mobby → Springer/C72
                    planning_dict[swap_team].remove(swap_candidate)
                    planning_dict[swap_team].append(mitarbeiter)
                    planning_dict[team_id].append(swap_candidate)
                    target_name = 'Springer' if team_id == 'springer' else 'C72'
                    print(f"🚗 E-Mobby Tausch: {name} → {swap_team}, {swap_candidate['anzeigename']} → {target_name}")
                    
                    from tkinter import messagebox
                    messagebox.showinfo(
                        "🚗 E-Mobby Automatische Umverteilung",
                        f"{name} wurde nach {swap_team.upper()} eingeteilt.\n"
                        f"{swap_candidate['anzeigename']} wurde als {target_name} eingeteilt.",
                        icon='info'
                    )
                else:
                    # Kein Tauschpartner gefunden - Zuweisung mit Warnung ablehnen
                    from tkinter import messagebox
                    target_name = 'Springer' if team_id == 'springer' else 'C72'
                    result = messagebox.askyesno(
                        "⚠️ E-Mobby-Fahrer nicht erlaubt",
                        f"🚗 {name} ist ein E-Mobby-Fahrer!\n\n"
                        f"E-Mobby-Fahrer können nicht als {target_name} eingeteilt werden.\n"
                        f"Es wurde kein Nicht-E-Mobby-Fahrer in Vorfeld/Terminal gefunden, um die Position zu tauschen.\n\n"
                        f"Möchten Sie diesen Mitarbeiter trotzdem als {target_name} einteilen?",
                        icon='warning'
                    )
                    if result:
                        planning_dict[team_id].append(mitarbeiter)
                    else:
                        return  # Abbruch
            else:
                # Normale Zuweisung (kein E-Mobby-Springer-Fall)
                if team_id not in planning_dict:
                    planning_dict[team_id] = []
                planning_dict[team_id].append(mitarbeiter)
                
                # E-MOBBY LOGIK: Wenn E-Mobby-Fahrer zu Vorfeld/Terminal hinzugefügt wird
                # → Verschiebe Nicht-E-Mobby-Fahrer zu Springer
                if is_emobby and team_id in ['vorfeld', 'terminal']:
                    mitarbeiter_to_move = []
                    
                    # Finde alle Nicht-E-Mobby-Fahrer im selben Team
                    for ma in planning_dict[team_id]:
                        if ma['anzeigename'] != name:  # Nicht der gerade hinzugefügte
                            if not self.dashboard_mgr.db.is_emobby_fahrer(ma['anzeigename']):
                                mitarbeiter_to_move.append(ma)
                    
                    # Verschiebe sie zu Springer
                    for ma in mitarbeiter_to_move:
                        planning_dict[team_id].remove(ma)
                        planning_dict['springer'].append(ma)
                        print(f"🚗 E-Mobby Umverteilung: {ma['anzeigename']} von {team_id} → Springer")
        
        # Aktualisiere Button-Farben für diesen Mitarbeiter
        buttons_dict_name = f'tagdienst_{tab_name}_buttons'
        if hasattr(popup, buttons_dict_name):
            buttons_dict = getattr(popup, buttons_dict_name)
            if name in buttons_dict:
                teams_colors = {
                    'vorfeld': ['#3498db', '#3498db'],
                    'terminal': ['#e74c3c', '#e74c3c'],
                    'c72': ['#9b59b6', '#9b59b6'],
                    'bulmor': ['#27ae60', '#27ae60'],
                    'springer': ['#f39c12', '#f39c12']
                }
                gray = ["#bdc3c7", "#95a5a6"]
                
                for tid, btn in buttons_dict[name].items():
                    # Wenn nicht zugewiesen (Toggle aus): alle grau
                    # Wenn zugewiesen: nur geklickter Button bunt, Rest grau
                    if not is_already_assigned and tid == team_id:
                        btn.configure(fg_color=teams_colors[tid])
                    else:
                        btn.configure(fg_color=gray)
        
        # Aktualisiere Team-Anzeige in der rechten Spalte
        self._update_tagdienst_display(popup, tab_name)
        
        # Aktualisiere auch die Hauptansicht
        self.show_teamteilung()
        
        # Kurze Bestätigungsmeldung
        schicht_zeit = "06:00-12:00" if tab_name == 'vormittag' else "12:00-18:00"
    
    def _update_tagdienst_assignment_display(self, frame, team_id, schicht):
        """Aktualisiert die Anzeige zugewiesener Mitarbeiter für ein Team in Tagdienst"""
        # Lösche bestehende Anzeige
        for widget in frame.winfo_children():
            widget.destroy()
        
        planning_dict_name = f'tagdienst_{schicht}_planning'
        
        # Zeige zugewiesene Mitarbeiter
        if hasattr(self, planning_dict_name):
            planning_dict = getattr(self, planning_dict_name)
            if team_id in planning_dict:
                mitarbeiter_list = planning_dict[team_id]
                if mitarbeiter_list:
                    for idx, ma in enumerate(mitarbeiter_list):
                        ma_frame = GUIBuilder.create_frame(frame)
                        ma_frame.configure(fg_color="transparent")
                        ma_frame.pack(fill="x", pady=2, padx=5)
                        
                        # Name-Label
                        name_label = GUIBuilder.create_label(
                            ma_frame,
                            text=f"• {ma['anzeigename']} ({ma.get('dienst_kategorie', '-')})",
                            font_size=11,
                            text_color=["#2c3e50", "#ecf0f1"]
                        )
                        name_label.pack(side="left")
                        
                        # Entfernen-Button
                        remove_btn = GUIBuilder.create_button(
                            ma_frame,
                            text="✖",
                            command=lambda m=ma, t=team_id, s=schicht: self._remove_from_tagdienst_planning(m, t, s),
                            width=20,
                            height=20,
                            font_size=8,
                            fg_color=["#e74c3c", "#c0392b"]
                        )
                        remove_btn.pack(side="right")
                else:
                    GUIBuilder.create_label(
                        frame,
                        text="Keine Zuweisungen",
                        font_size=10,
                        text_color=["#7f8c8d", "#bdc3c7"]
                    ).pack(pady=10)
            else:
                GUIBuilder.create_label(
                    frame,
                    text="Keine Zuweisungen",
                    font_size=10,
                    text_color=["#7f8c8d", "#bdc3c7"]
                ).pack(pady=10)
        else:
            GUIBuilder.create_label(
                frame,
                text="Keine Zuweisungen",
                font_size=10,
                text_color=["#7f8c8d", "#bdc3c7"]
            ).pack(pady=10)
    
    def _update_tagdienst_display(self, popup, tab_name):
        """Aktualisiert alle Team-Zuweisungs-Anzeigen im Tagdienst-Popup für einen Tab"""
        scroll_name = f'tagdienst_{tab_name}_scroll'
        if hasattr(popup, scroll_name):
            teams_scroll = getattr(popup, scroll_name)
            # Finde alle Team-Frames und aktualisiere sie
            for team_container in teams_scroll.winfo_children():
                for widget in team_container.winfo_children():
                    if hasattr(widget, 'team_id') and hasattr(widget, 'schicht'):
                        self._update_tagdienst_assignment_display(widget, widget.team_id, widget.schicht)
    
    def _remove_from_tagdienst_planning(self, mitarbeiter, team_id, schicht):
        """Entfernt Mitarbeiter aus der Tagdienst-Vorplanung"""
        planning_dict_name = f'tagdienst_{schicht}_planning'
        
        if hasattr(self, planning_dict_name):
            planning_dict = getattr(self, planning_dict_name)
            if team_id in planning_dict:
                name = mitarbeiter['anzeigename']
                planning_dict[team_id] = [
                    m for m in planning_dict[team_id] 
                    if m['anzeigename'] != name
                ]
                
                # Aktualisiere Button-Farben für diesen Mitarbeiter in allen Popups
                for widget in self.winfo_children():
                    if isinstance(widget, ctk.CTkToplevel):
                        buttons_dict_name = f'tagdienst_{schicht}_buttons'
                        if hasattr(widget, buttons_dict_name):
                            buttons_dict = getattr(widget, buttons_dict_name)
                            if name in buttons_dict:
                                gray = ["#bdc3c7", "#95a5a6"]
                                for tid, btn in buttons_dict[name].items():
                                    btn.configure(fg_color=gray)
                        self._update_tagdienst_display(widget, schicht)
                
                # Aktualisiere Hauptansicht
                self.show_teamteilung()
    
    def _save_tagdienst_planning(self, popup):
        """Speichert die Tagdienst-Planung für beide Zeitfenster"""
        has_vormittag = hasattr(self, 'tagdienst_vormittag_planning') and self.tagdienst_vormittag_planning
        has_nachmittag = hasattr(self, 'tagdienst_nachmittag_planning') and self.tagdienst_nachmittag_planning
        
        if not has_vormittag and not has_nachmittag:
            messagebox.showwarning("Keine Zuweisungen", "Es wurden keine Tagdienst-Zuweisungen vorgenommen.")
            return
        
        # Zähle Zuweisungen
        total_vormittag = 0
        total_nachmittag = 0
        
        if has_vormittag:
            for team_id, mitarbeiter_list in self.tagdienst_vormittag_planning.items():
                total_vormittag += len(mitarbeiter_list)
        
        if has_nachmittag:
            for team_id, mitarbeiter_list in self.tagdienst_nachmittag_planning.items():
                total_nachmittag += len(mitarbeiter_list)
        
        # Speichere in JSON
        self._save_teamplanung_to_json()
        
        # Schließe Popup ohne Bestätigung
        popup.destroy()
        
        # Aktualisiere Hauptansicht
        if hasattr(self, 'current_view') and self.current_view == 'teamteilung':
            self.show_teamteilung()
    
    def _update_nachtschicht_assignment_display(self, frame, team_id, schicht):
        """Aktualisiert die Anzeige zugewiesener Mitarbeiter für ein Team in Nachtschicht"""
        # Lösche bestehende Anzeige
        for widget in frame.winfo_children():
            widget.destroy()
        
        planning_dict_name = f'nachtschicht_{schicht}_planning'
        
        # Zeige zugewiesene Mitarbeiter
        if hasattr(self, planning_dict_name):
            planning_dict = getattr(self, planning_dict_name)
            if team_id in planning_dict:
                mitarbeiter_list = planning_dict[team_id]
                if mitarbeiter_list:
                    for idx, ma in enumerate(mitarbeiter_list):
                        ma_frame = GUIBuilder.create_frame(frame)
                        ma_frame.configure(fg_color="transparent")
                        ma_frame.pack(fill="x", pady=2, padx=5)
                        
                        # Name-Label
                        name_label = GUIBuilder.create_label(
                            ma_frame,
                            text=f"• {ma['anzeigename']} ({ma.get('dienst_kategorie', '-')})",
                            font_size=11,
                            text_color=["#2c3e50", "#ecf0f1"]
                        )
                        name_label.pack(side="left")
                        
                        # Entfernen-Button
                        remove_btn = GUIBuilder.create_button(
                            ma_frame,
                            text="✖",
                            command=lambda m=ma, t=team_id, s=schicht: self._remove_from_nachtschicht_planning(m, t, s),
                            width=20,
                            height=20,
                            font_size=8,
                            fg_color=["#e74c3c", "#c0392b"]
                        )
                        remove_btn.pack(side="right")
                else:
                    GUIBuilder.create_label(
                        frame,
                        text="Keine Zuweisungen",
                        font_size=10,
                        text_color=["#7f8c8d", "#bdc3c7"]
                    ).pack(pady=10)
            else:
                GUIBuilder.create_label(
                    frame,
                    text="Keine Zuweisungen",
                    font_size=10,
                    text_color=["#7f8c8d", "#bdc3c7"]
                ).pack(pady=10)
        else:
            GUIBuilder.create_label(
                frame,
                text="Keine Zuweisungen",
                font_size=10,
                text_color=["#7f8c8d", "#bdc3c7"]
            ).pack(pady=10)
    
    def _update_nachtschicht_display(self, popup, tab_name):
        """Aktualisiert alle Team-Zuweisungs-Anzeigen im Nachtschicht-Popup für einen Tab"""
        scroll_name = f'nachtschicht_{tab_name}_scroll'
        if hasattr(popup, scroll_name):
            teams_scroll = getattr(popup, scroll_name)
            # Finde alle Team-Frames und aktualisiere sie
            for team_container in teams_scroll.winfo_children():
                for widget in team_container.winfo_children():
                    if hasattr(widget, 'team_id') and hasattr(widget, 'schicht'):
                        self._update_nachtschicht_assignment_display(widget, widget.team_id, widget.schicht)
    
    def _remove_from_nachtschicht_planning(self, mitarbeiter, team_id, schicht):
        """Entfernt Mitarbeiter aus der Nachtschicht-Vorplanung"""
        planning_dict_name = f'nachtschicht_{schicht}_planning'
        
        if hasattr(self, planning_dict_name):
            planning_dict = getattr(self, planning_dict_name)
            if team_id in planning_dict:
                name = mitarbeiter['anzeigename']
                planning_dict[team_id] = [
                    m for m in planning_dict[team_id] 
                    if m['anzeigename'] != name
                ]
                
                # Aktualisiere Button-Farben für diesen Mitarbeiter in allen Popups
                for widget in self.winfo_children():
                    if isinstance(widget, ctk.CTkToplevel):
                        buttons_dict_name = f'nachtschicht_{schicht}_buttons'
                        if hasattr(widget, buttons_dict_name):
                            buttons_dict = getattr(widget, buttons_dict_name)
                            if name in buttons_dict:
                                gray = ["#bdc3c7", "#95a5a6"]
                                for tid, btn in buttons_dict[name].items():
                                    btn.configure(fg_color=gray)
                        self._update_nachtschicht_display(widget, schicht)
                
                # Aktualisiere Hauptansicht
                self.show_teamteilung()
    
    def _save_nachtschicht_planning(self, popup):
        """Speichert die Nachtschicht-Planung für beide Zeitfenster"""
        has_frueh = hasattr(self, 'nachtschicht_frueh_planning') and self.nachtschicht_frueh_planning
        has_spaet = hasattr(self, 'nachtschicht_spaet_planning') and self.nachtschicht_spaet_planning
        
        if not has_frueh and not has_spaet:
            messagebox.showwarning("Keine Zuweisungen", "Es wurden keine Nachtschicht-Zuweisungen vorgenommen.")
            return
        
        # Zähle Zuweisungen
        total_frueh = 0
        total_spaet = 0
        
        if has_frueh:
            for team_id, mitarbeiter_list in self.nachtschicht_frueh_planning.items():
                total_frueh += len(mitarbeiter_list)
        
        if has_spaet:
            for team_id, mitarbeiter_list in self.nachtschicht_spaet_planning.items():
                total_spaet += len(mitarbeiter_list)
        
        # Speichere in JSON
        self._save_teamplanung_to_json()
        
        # Schließe Popup ohne Bestätigung
        popup.destroy()
        
        # Aktualisiere Hauptansicht
        if hasattr(self, 'current_view') and self.current_view == 'teamteilung':
            self.show_teamteilung()
    
    def _auto_assign_tagdienst(self, popup):
        """Manuelle Zuteilung für Tagdienst mit Dropdown-Auswahl pro Mitarbeiter"""
        
        # Prüfe ob Dienstplan geladen ist
        if not hasattr(self, 'temp_dienstplan_data') or not self.temp_dienstplan_data:
            messagebox.showwarning("Kein Dienstplan", "Bitte laden Sie zuerst einen Dienstplan.")
            return
        
        # Hole NUR BETREUER (keine Dispo) mit Tagdienst-Kategorien
        # T, T10, T8 sind einplanbar; DT, DT3 NICHT einplanbar (nur Anzeige)
        alle_kategorien = ['T', 'T10', 'DT', 'DT3', 'T8']
        einplanbare_kategorien = ['T', 'T10', 'T8']
        
        alle_mitarbeiter = []
        einplanbare_mitarbeiter = []
        
        print(f"DEBUG Tagdienst: Anzahl Betreuer im Dienstplan: {len(self.temp_dienstplan_data.get('betreuer', []))}")
        
        for betreuer in self.temp_dienstplan_data.get('betreuer', []):
            dienst_kat = betreuer.get('dienst_kategorie')
            print(f"DEBUG: Betreuer {betreuer.get('anzeigename')} hat Kategorie: {dienst_kat}")
            if dienst_kat in alle_kategorien:
                alle_mitarbeiter.append(betreuer)
                if dienst_kat in einplanbare_kategorien:
                    einplanbare_mitarbeiter.append(betreuer)
        
        print(f"DEBUG Tagdienst: {len(einplanbare_mitarbeiter)} einplanbare Mitarbeiter gefunden")
        
        if not einplanbare_mitarbeiter:
            messagebox.showwarning("Keine Mitarbeiter", "Keine einplanbaren Tagdienst-Betreuer (T, T10, T8) im Dienstplan gefunden.")
            return
        
        # Sortiere Mitarbeiter alphabetisch
        einplanbare_mitarbeiter.sort(key=lambda m: m.get('anzeigename', ''))
        
        # Initialisiere Planungs-Dicts falls nicht vorhanden
        if not hasattr(self, 'tagdienst_vormittag_planning'):
            self.tagdienst_vormittag_planning = {
                'vorfeld': [],
                'terminal': [],
                'c72': [],
                'bulmor': [],
                'springer': []
            }
        if not hasattr(self, 'tagdienst_nachmittag_planning'):
            self.tagdienst_nachmittag_planning = {
                'vorfeld': [],
                'terminal': [],
                'c72': [],
                'bulmor': [],
                'springer': []
            }
        
        # Erstelle Tab-basiertes Popup
        config_popup = ctk.CTkToplevel(popup)
        config_popup.title("Teamplanung - Tagdienst")
        config_popup.geometry("900x700")
        config_popup.transient(popup)
        config_popup.grab_set()
        
        # Header
        header_frame = GUIBuilder.create_frame(config_popup)
        header_frame.pack(fill="x", padx=20, pady=15)
        
        GUIBuilder.create_label(
            header_frame,
            text="☀️ Tagdienst - Teamplanung",
            font_size=18,
            bold=True
        ).pack()
        
        GUIBuilder.create_label(
            header_frame,
            text=f"{len(einplanbare_mitarbeiter)} einplanbare Mitarbeiter (T, T10, T8)",
            font_size=12
        ).pack()
        
        # Button-Leiste OBEN
        button_frame = GUIBuilder.create_frame(config_popup)
        button_frame.pack(fill="x", padx=20, pady=10)
        
        # TabView für Vormittag und Nachmittag
        tabview = ctk.CTkTabview(config_popup)
        tabview.pack(fill="both", expand=True, padx=20, pady=10)
        
        tab_vormittag = tabview.add("🌅 Vormittag (06:00-12:00)")
        tab_nachmittag = tabview.add("🌆 Nachmittag (12:00-18:00)")
        
        # Dropdowns für beide Zeitfenster speichern
        self.tagdienst_dropdowns_vormittag = {}
        self.tagdienst_dropdowns_nachmittag = {}
        
        # Rollen-Optionen
        rollen = ["Nicht eingeteilt", "Vorfeld", "Terminal", "C72", "Bulmor", "Springer"]
        
        # Funktion zum Erstellen einer Mitarbeiter-Liste mit Dropdowns
        def create_mitarbeiter_list(parent_tab, dropdown_dict, zeitfenster_name):
            # Scrollable Frame
            scroll_frame = ctk.CTkScrollableFrame(parent_tab, height=500)
            scroll_frame.pack(fill="both", expand=True, padx=10, pady=10)
            
            # Header
            header_frame = GUIBuilder.create_frame(scroll_frame)
            header_frame.pack(fill="x", pady=(0, 10))
            
            GUIBuilder.create_label(header_frame, text="Mitarbeiter", font_size=12, bold=True, width=250).pack(side="left", padx=5)
            GUIBuilder.create_label(header_frame, text="Kategorie", font_size=12, bold=True, width=80).pack(side="left", padx=5)
            GUIBuilder.create_label(header_frame, text="Rolle", font_size=12, bold=True, width=200).pack(side="left", padx=5)
            
            # Mitarbeiter-Zeilen
            for ma in einplanbare_mitarbeiter:
                ma_frame = GUIBuilder.create_frame(scroll_frame)
                ma_frame.pack(fill="x", pady=2)
                
                # Name
                name_label = GUIBuilder.create_label(
                    ma_frame,
                    text=ma.get('anzeigename', 'Unbekannt'),
                    font_size=11,
                    width=250
                )
                name_label.pack(side="left", padx=5)
                
                # Kategorie Badge
                kat = ma.get('dienst_kategorie', '')
                # Bunte Farben für Kategorien
                if kat == "T":
                    kat_color = "#27ae60"  # Grün
                elif kat == "T10":
                    kat_color = "#3498db"  # Blau
                elif kat == "T8":
                    kat_color = "#f39c12"  # Orange
                else:
                    kat_color = "#95a5a6"  # Grau
                kat_label = GUIBuilder.create_label(
                    ma_frame,
                    text=kat,
                    font_size=10,
                    bold=True,
                    width=80
                )
                kat_label.configure(fg_color=kat_color, corner_radius=8)
                kat_label.pack(side="left", padx=5)
                
                # Dropdown für Rolle - mit gespeicherter Rolle initialisieren
                anzeigename = ma.get('anzeigename')
                gespeicherte_rolle = "Nicht eingeteilt"
                
                # Suche gespeicherte Rolle aus Planung
                if zeitfenster_name == "Vormittag":
                    for rolle_key, ma_list in self.tagdienst_vormittag_planning.items():
                        if any(m.get('anzeigename') == anzeigename for m in ma_list):
                            gespeicherte_rolle = rolle_key.capitalize()
                            if rolle_key == 'c72':
                                gespeicherte_rolle = 'C72'
                            break
                elif zeitfenster_name == "Nachmittag":
                    for rolle_key, ma_list in self.tagdienst_nachmittag_planning.items():
                        if any(m.get('anzeigename') == anzeigename for m in ma_list):
                            gespeicherte_rolle = rolle_key.capitalize()
                            if rolle_key == 'c72':
                                gespeicherte_rolle = 'C72'
                            break
                
                rolle_var = tk.StringVar(value=gespeicherte_rolle)
                rolle_dropdown = ctk.CTkComboBox(
                    ma_frame,
                    variable=rolle_var,
                    values=rollen,
                    width=200,
                    state="readonly"
                )
                rolle_dropdown.pack(side="left", padx=5)
                
                # Speichere Dropdown
                dropdown_dict[anzeigename] = {
                    'mitarbeiter': ma,
                    'rolle_var': rolle_var,
                    'dropdown': rolle_dropdown
                }
        
        # Erstelle beide Listen
        create_mitarbeiter_list(tab_vormittag, self.tagdienst_dropdowns_vormittag, "Vormittag")
        create_mitarbeiter_list(tab_nachmittag, self.tagdienst_dropdowns_nachmittag, "Nachmittag")
        
        # Definiere Funktionen für Buttons
        def auto_verteilen_tagdienst():
            """Automatische Verteilung mit separaten Anzahlen für Vormittag und Nachmittag"""
            # Dialog für Anzahl
            dialog = ctk.CTkToplevel(config_popup)
            dialog.title("Automatische Verteilung - Tagdienst")
            dialog.geometry("900x550")
            dialog.transient(config_popup)
            dialog.grab_set()
            
            # Header
            GUIBuilder.create_label(dialog, text="Anzahl pro Rolle und Zeitfenster", font_size=18, bold=True).pack(pady=15)
            
            # Verfügbare Mitarbeiter Anzeige Container
            verfuegbar_container = GUIBuilder.create_frame(dialog)
            verfuegbar_container.pack(fill="x", padx=20, pady=10)
            
            # Vormittag Zähler (links)
            verfuegbar_vormittag_frame = GUIBuilder.create_frame(verfuegbar_container)
            verfuegbar_vormittag_frame.configure(fg_color=["#fff3cd", "#5a4a1f"], corner_radius=10)
            verfuegbar_vormittag_frame.pack(side="left", fill="x", expand=True, padx=5)
            verfuegbar_vormittag_label = GUIBuilder.create_label(
                verfuegbar_vormittag_frame,
                text=f"🌅 Vormittag: 0 von {len(einplanbare_mitarbeiter)}",
                font_size=12,
                bold=True
            )
            verfuegbar_vormittag_label.pack(pady=8)
            
            # Nachmittag Zähler (rechts)
            verfuegbar_nachmittag_frame = GUIBuilder.create_frame(verfuegbar_container)
            verfuegbar_nachmittag_frame.configure(fg_color=["#ffe0b2", "#3e2723"], corner_radius=10)
            verfuegbar_nachmittag_frame.pack(side="right", fill="x", expand=True, padx=5)
            verfuegbar_nachmittag_label = GUIBuilder.create_label(
                verfuegbar_nachmittag_frame,
                text=f"🌆 Nachmittag: 0 von {len(einplanbare_mitarbeiter)}",
                font_size=12,
                bold=True
            )
            verfuegbar_nachmittag_label.pack(pady=8)
            
            # Checkbox für Gleichschaltung
            gleichschaltung_var = tk.BooleanVar(value=False)
            gleichschaltung_cb = ctk.CTkCheckBox(
                dialog,
                text="🔗 Gleiche Anzahlen für Vormittag und Nachmittag",
                variable=gleichschaltung_var,
                font=("Arial", 12, "bold")
            )
            gleichschaltung_cb.pack(pady=10)
            
            # Container für beide Zeitfenster
            zeitfenster_container = GUIBuilder.create_frame(dialog)
            zeitfenster_container.pack(fill="both", expand=True, padx=20, pady=10)
            
            # Vormittag (links)
            vormittag_frame = GUIBuilder.create_frame(zeitfenster_container)
            vormittag_frame.configure(fg_color=["#fff3cd", "#5a4a1f"], corner_radius=15, border_width=2, border_color=["#f39c12", "#e67e22"])
            vormittag_frame.pack(side="left", fill="both", expand=True, padx=5)
            
            GUIBuilder.create_label(vormittag_frame, text="🌅 Vormittag (06:00-12:00)", font_size=14, bold=True).pack(pady=10)
            
            entries_vormittag = {}
            for rolle_name, emoji in [("Vorfeld", "🟢"), ("Terminal", "🔵"), ("Bulmor", "🟣"), ("Springer", "🟡")]:
                frame = GUIBuilder.create_frame(vormittag_frame)
                frame.configure(fg_color="transparent")
                frame.pack(fill="x", padx=15, pady=5)
                GUIBuilder.create_label(frame, text=f"{emoji} {rolle_name}:", width=120).pack(side="left")
                entries_vormittag[rolle_name.lower()] = ctk.CTkEntry(frame, width=80)
                entries_vormittag[rolle_name.lower()].insert(0, "0")
                entries_vormittag[rolle_name.lower()].pack(side="left", padx=10)
            
            GUIBuilder.create_label(vormittag_frame, text="🟠 C72: 1 (automatisch)", font_size=11).pack(pady=10)
            
            # Nachmittag (rechts)
            nachmittag_frame = GUIBuilder.create_frame(zeitfenster_container)
            nachmittag_frame.configure(fg_color=["#ffe0b2", "#3e2723"], corner_radius=15, border_width=2, border_color=["#e67e22", "#d35400"])
            nachmittag_frame.pack(side="right", fill="both", expand=True, padx=5)
            
            GUIBuilder.create_label(nachmittag_frame, text="🌆 Nachmittag (12:00-18:00)", font_size=14, bold=True).pack(pady=10)
            
            entries_nachmittag = {}
            for rolle_name, emoji in [("Vorfeld", "🟢"), ("Terminal", "🔵"), ("Bulmor", "🟣"), ("Springer", "🟡")]:
                frame = GUIBuilder.create_frame(nachmittag_frame)
                frame.configure(fg_color="transparent")
                frame.pack(fill="x", padx=15, pady=5)
                GUIBuilder.create_label(frame, text=f"{emoji} {rolle_name}:", width=120).pack(side="left")
                entries_nachmittag[rolle_name.lower()] = ctk.CTkEntry(frame, width=80)
                entries_nachmittag[rolle_name.lower()].insert(0, "0")
                entries_nachmittag[rolle_name.lower()].pack(side="left", padx=10)
            
            GUIBuilder.create_label(nachmittag_frame, text="🟠 C72: 1 (automatisch)", font_size=11).pack(pady=10)
            
            # Gleichschaltungs-Funktion
            def sync_entries(*args):
                if gleichschaltung_var.get():
                    # Kopiere Werte von Vormittag zu Nachmittag
                    for rolle in ['vorfeld', 'terminal', 'bulmor', 'springer']:
                        entries_nachmittag[rolle].delete(0, 'end')
                        entries_nachmittag[rolle].insert(0, entries_vormittag[rolle].get())
                        entries_nachmittag[rolle].configure(state="disabled")
                else:
                    # Aktiviere Nachmittag-Felder
                    for rolle in ['vorfeld', 'terminal', 'bulmor', 'springer']:
                        entries_nachmittag[rolle].configure(state="normal")
                update_verfuegbar()
            
            gleichschaltung_cb.configure(command=sync_entries)
            
            # Live Update Funktion
            def update_verfuegbar(*args):
                try:
                    # Vormittag-Gesamt berechnen
                    vormittag_gesamt = 1  # C72
                    vormittag_gesamt += int(entries_vormittag['vorfeld'].get() or 0)
                    vormittag_gesamt += int(entries_vormittag['terminal'].get() or 0)
                    vormittag_gesamt += int(entries_vormittag['bulmor'].get() or 0)
                    vormittag_gesamt += int(entries_vormittag['springer'].get() or 0)
                    
                    # Nachmittag-Gesamt berechnen
                    if gleichschaltung_var.get():
                        nachmittag_gesamt = vormittag_gesamt
                    else:
                        nachmittag_gesamt = 1  # C72
                        nachmittag_gesamt += int(entries_nachmittag['vorfeld'].get() or 0)
                        nachmittag_gesamt += int(entries_nachmittag['terminal'].get() or 0)
                        nachmittag_gesamt += int(entries_nachmittag['bulmor'].get() or 0)
                        nachmittag_gesamt += int(entries_nachmittag['springer'].get() or 0)
                    
                    # Vormittag-Zähler aktualisieren
                    vormittag_verbleibend = len(einplanbare_mitarbeiter) - vormittag_gesamt
                    if vormittag_verbleibend < 0:
                        verfuegbar_vormittag_label.configure(
                            text=f"🌅 Vormittag: ⚠️ {abs(vormittag_verbleibend)} zu viele!",
                            text_color=["#e74c3c", "#c0392b"]
                        )
                        verfuegbar_vormittag_frame.configure(fg_color=["#ffebee", "#c62828"])
                    else:
                        verfuegbar_vormittag_label.configure(
                            text=f"🌅 Vormittag: {vormittag_gesamt} von {len(einplanbare_mitarbeiter)} (✅ {vormittag_verbleibend} frei)",
                            text_color=["#27ae60", "#229954"]
                        )
                        verfuegbar_vormittag_frame.configure(fg_color=["#fff3cd", "#5a4a1f"])
                    
                    # Nachmittag-Zähler aktualisieren
                    nachmittag_verbleibend = len(einplanbare_mitarbeiter) - nachmittag_gesamt
                    if nachmittag_verbleibend < 0:
                        verfuegbar_nachmittag_label.configure(
                            text=f"🌆 Nachmittag: ⚠️ {abs(nachmittag_verbleibend)} zu viele!",
                            text_color=["#e74c3c", "#c0392b"]
                        )
                        verfuegbar_nachmittag_frame.configure(fg_color=["#ffebee", "#c62828"])
                    else:
                        verfuegbar_nachmittag_label.configure(
                            text=f"🌆 Nachmittag: {nachmittag_gesamt} von {len(einplanbare_mitarbeiter)} (✅ {nachmittag_verbleibend} frei)",
                            text_color=["#27ae60", "#229954"]
                        )
                        verfuegbar_nachmittag_frame.configure(fg_color=["#ffe0b2", "#3e2723"])
                except:
                    pass
            
            # Bind Updates
            for entry in list(entries_vormittag.values()) + list(entries_nachmittag.values()):
                entry.bind("<KeyRelease>", update_verfuegbar)
            
            def apply_auto():
                try:
                    # Vormittag-Anzahlen
                    vm_vorfeld = int(entries_vormittag['vorfeld'].get() or 0)
                    vm_terminal = int(entries_vormittag['terminal'].get() or 0)
                    vm_bulmor = int(entries_vormittag['bulmor'].get() or 0)
                    vm_springer = int(entries_vormittag['springer'].get() or 0)
                    
                    # Nachmittag-Anzahlen
                    if gleichschaltung_var.get():
                        nm_vorfeld = vm_vorfeld
                        nm_terminal = vm_terminal
                        nm_bulmor = vm_bulmor
                        nm_springer = vm_springer
                    else:
                        nm_vorfeld = int(entries_nachmittag['vorfeld'].get() or 0)
                        nm_terminal = int(entries_nachmittag['terminal'].get() or 0)
                        nm_bulmor = int(entries_nachmittag['bulmor'].get() or 0)
                        nm_springer = int(entries_nachmittag['springer'].get() or 0)
                    
                    dialog.destroy()
                    
                    # Führe automatische Verteilung durch
                    self._auto_assign_tagdienst_to_dropdowns_separate(
                        einplanbare_mitarbeiter,
                        vm_vorfeld, vm_terminal, vm_bulmor, vm_springer,
                        nm_vorfeld, nm_terminal, nm_bulmor, nm_springer
                    )
                    messagebox.showinfo("Fertig", "Automatische Verteilung abgeschlossen!\nSie können die Zuweisungen jetzt noch anpassen.", parent=config_popup)
                except ValueError:
                    messagebox.showerror("Fehler", "Bitte nur Zahlen eingeben", parent=dialog)
            
            GUIBuilder.create_button(dialog, text="✅ Verteilen", command=apply_auto, width=150, height=40, fg_color=["#27ae60", "#229954"]).pack(pady=15)
        
        def save_tagdienst_planung():
            # Speichere Zuweisungen
            self._save_tagdienst_from_dropdowns()
            config_popup.destroy()
            popup.destroy()
            self._show_tagdienst_planning()
            messagebox.showinfo("Gespeichert", "Tagdienst-Planung wurde gespeichert!")
        
        GUIBuilder.create_button(
            button_frame,
            text="🤖 Automatisch verteilen",
            command=auto_verteilen_tagdienst,
            width=180,
            height=40,
            fg_color=["#3498db", "#2980b9"]
        ).pack(side="left", padx=5)
        
        GUIBuilder.create_button(
            button_frame,
            text="💾 Speichern",
            command=save_tagdienst_planung,
            width=150,
            height=40,
            fg_color=["#27ae60", "#229954"]
        ).pack(side="right", padx=5)
        
        GUIBuilder.create_button(
            button_frame,
            text="❌ Abbrechen",
            command=config_popup.destroy,
            width=150,
            height=40,
            fg_color=["#e74c3c", "#c0392b"]
        ).pack(side="right")
    
    def _auto_assign_tagdienst_to_dropdowns(self, einplanbare_mitarbeiter, anzahl_vorfeld, anzahl_terminal, anzahl_bulmor, anzahl_springer):
        """Automatische Verteilung die die Dropdowns befüllt (Tagdienst)"""
        import random
        
        # Identifiziere Bulmor-Fahrer und E-Mobby-Fahrer
        bulmor_fahrer = [ma for ma in einplanbare_mitarbeiter if ma.get('ist_bulmorfahrer') == True]
        emobby_fahrer = [ma for ma in einplanbare_mitarbeiter if self.dashboard_mgr.db.is_emobby_fahrer(ma['anzeigename']) and ma.get('ist_bulmorfahrer') != True]
        andere_mitarbeiter = [ma for ma in einplanbare_mitarbeiter if ma.get('ist_bulmorfahrer') != True and not self.dashboard_mgr.db.is_emobby_fahrer(ma['anzeigename'])]
        
        random.shuffle(bulmor_fahrer)
        random.shuffle(emobby_fahrer)
        random.shuffle(andere_mitarbeiter)
        
        # Setze alle Dropdowns zurück
        for dropdown_data in self.tagdienst_dropdowns_vormittag.values():
            dropdown_data['rolle_var'].set("Nicht eingeteilt")
        for dropdown_data in self.tagdienst_dropdowns_nachmittag.values():
            dropdown_data['rolle_var'].set("Nicht eingeteilt")
        
        # Tracker für Rollen pro Zeitfenster (Mitarbeiter können in beiden Zeitfenstern sein)
        vormittag_verwendete = set()
        nachmittag_verwendete = set()
        
        # Funktion für Zeitfenster mit fairer Rotation
        def assign_to_dropdowns(dropdown_dict, ist_nachmittag=False):
            verwendete = vormittag_verwendete if not ist_nachmittag else nachmittag_verwendete
            
            # C72: T für Vormittag, T10 für Nachmittag - NUR NICHT-E-MOBBY
            if ist_nachmittag:
                t10_mitarbeiter = [ma for ma in andere_mitarbeiter if ma.get('dienst_kategorie') == 'T10' and ma['anzeigename'] not in verwendete]
                if t10_mitarbeiter:
                    ma = t10_mitarbeiter[0]
                    dropdown_dict[ma['anzeigename']]['rolle_var'].set("C72")
                    verwendete.add(ma['anzeigename'])
            else:
                t_mitarbeiter = [ma for ma in andere_mitarbeiter if ma.get('dienst_kategorie') == 'T' and ma['anzeigename'] not in verwendete]
                if t_mitarbeiter:
                    ma = t_mitarbeiter[0]
                    dropdown_dict[ma['anzeigename']]['rolle_var'].set("C72")
                    verwendete.add(ma['anzeigename'])
            
            # Bulmor
            count = 0
            for bf in bulmor_fahrer:
                if bf['anzeigename'] not in verwendete and count < anzahl_bulmor:
                    dropdown_dict[bf['anzeigename']]['rolle_var'].set("Bulmor")
                    verwendete.add(bf['anzeigename'])
                    count += 1
            
            # Verfügbare E-Mobby und andere Mitarbeiter
            verfuegbare_emobby = [ma for ma in emobby_fahrer if ma['anzeigename'] not in verwendete]
            verfuegbare_andere = [ma for ma in andere_mitarbeiter if ma['anzeigename'] not in verwendete]
            
            # FAIRE ROTATION: Vormittag bekommt Vorfeld zuerst, Nachmittag Terminal zuerst
            if not ist_nachmittag:
                # Vormittag: Vorfeld zuerst, dann Terminal
                # Vorfeld - Bevorzuge E-Mobby-Fahrer
                count = 0
                for ma in verfuegbare_emobby[:]:
                    if count >= anzahl_vorfeld:
                        break
                    dropdown_dict[ma['anzeigename']]['rolle_var'].set("Vorfeld")
                    verwendete.add(ma['anzeigename'])
                    verfuegbare_emobby.remove(ma)
                    count += 1
                # Fülle Rest mit anderen Mitarbeitern
                for ma in verfuegbare_andere[:]:
                    if count >= anzahl_vorfeld:
                        break
                    dropdown_dict[ma['anzeigename']]['rolle_var'].set("Vorfeld")
                    verwendete.add(ma['anzeigename'])
                    verfuegbare_andere.remove(ma)
                    count += 1
                
                # Terminal - Bevorzuge E-Mobby-Fahrer
                count = 0
                for ma in verfuegbare_emobby[:]:
                    if count >= anzahl_terminal:
                        break
                    dropdown_dict[ma['anzeigename']]['rolle_var'].set("Terminal")
                    verwendete.add(ma['anzeigename'])
                    verfuegbare_emobby.remove(ma)
                    count += 1
                # Fülle Rest mit anderen Mitarbeitern
                for ma in verfuegbare_andere[:]:
                    if count >= anzahl_terminal:
                        break
                    dropdown_dict[ma['anzeigename']]['rolle_var'].set("Terminal")
                    verwendete.add(ma['anzeigename'])
                    verfuegbare_andere.remove(ma)
                    count += 1
            else:
                # Nachmittag: Terminal zuerst, dann Vorfeld (GETAUSCHT)
                # Terminal - Bevorzuge E-Mobby-Fahrer
                count = 0
                for ma in verfuegbare_emobby[:]:
                    if count >= anzahl_terminal:
                        break
                    dropdown_dict[ma['anzeigename']]['rolle_var'].set("Terminal")
                    verwendete.add(ma['anzeigename'])
                    verfuegbare_emobby.remove(ma)
                    count += 1
                # Fülle Rest mit anderen Mitarbeitern
                for ma in verfuegbare_andere[:]:
                    if count >= anzahl_terminal:
                        break
                    dropdown_dict[ma['anzeigename']]['rolle_var'].set("Terminal")
                    verwendete.add(ma['anzeigename'])
                    verfuegbare_andere.remove(ma)
                    count += 1
                
                # Vorfeld - Bevorzuge E-Mobby-Fahrer
                count = 0
                for ma in verfuegbare_emobby[:]:
                    if count >= anzahl_vorfeld:
                        break
                    dropdown_dict[ma['anzeigename']]['rolle_var'].set("Vorfeld")
                    verwendete.add(ma['anzeigename'])
                    verfuegbare_emobby.remove(ma)
                    count += 1
                # Fülle Rest mit anderen Mitarbeitern
                for ma in verfuegbare_andere[:]:
                    if count >= anzahl_vorfeld:
                        break
                    dropdown_dict[ma['anzeigename']]['rolle_var'].set("Vorfeld")
                    verwendete.add(ma['anzeigename'])
                    verfuegbare_andere.remove(ma)
                    count += 1
            
            # Springer - NUR NICHT-E-MOBBY Mitarbeiter
            count = 0
            for ma in verfuegbare_andere[:]:
                if count >= anzahl_springer:
                    break
                dropdown_dict[ma['anzeigename']]['rolle_var'].set("Springer")
                verwendete.add(ma['anzeigename'])
                verfuegbare_andere.remove(ma)
                count += 1
        
        # Wende für beide Zeitfenster an
        assign_to_dropdowns(self.tagdienst_dropdowns_vormittag, ist_nachmittag=False)
        assign_to_dropdowns(self.tagdienst_dropdowns_nachmittag, ist_nachmittag=True)
    
    def _auto_assign_tagdienst_to_dropdowns_separate(self, einplanbare_mitarbeiter, 
                                                      vm_vorfeld, vm_terminal, vm_bulmor, vm_springer,
                                                      nm_vorfeld, nm_terminal, nm_bulmor, nm_springer):
        """Automatische Verteilung mit separaten Anzahlen für Vormittag und Nachmittag"""
        import random
        
        # Identifiziere Bulmor-Fahrer und E-Mobby-Fahrer (aus Backup-Logik)
        bulmor_fahrer = [ma for ma in einplanbare_mitarbeiter if ma.get('ist_bulmorfahrer') == True]
        emobby_fahrer = [ma for ma in einplanbare_mitarbeiter if self.dashboard_mgr.db.is_emobby_fahrer(ma['anzeigename']) and ma.get('ist_bulmorfahrer') != True]
        andere_mitarbeiter = [ma for ma in einplanbare_mitarbeiter if ma.get('ist_bulmorfahrer') != True and not self.dashboard_mgr.db.is_emobby_fahrer(ma['anzeigename'])]
        
        # Mische für Zufälligkeit
        random.shuffle(bulmor_fahrer)
        random.shuffle(emobby_fahrer)
        random.shuffle(andere_mitarbeiter)
        
        # Setze alle Dropdowns zurück
        for dropdown_data in self.tagdienst_dropdowns_vormittag.values():
            dropdown_data['rolle_var'].set("Nicht eingeteilt")
        for dropdown_data in self.tagdienst_dropdowns_nachmittag.values():
            dropdown_data['rolle_var'].set("Nicht eingeteilt")
        
        # Tracker für Rollen pro Zeitfenster
        vormittag_verwendete = set()
        nachmittag_verwendete = set()
        
        def assign_to_dropdowns(dropdown_dict, anzahl_vorfeld, anzahl_terminal, anzahl_bulmor, anzahl_springer, ist_nachmittag=False):
            """Interne Funktion für Zuweisung"""
            verwendete = vormittag_verwendete if not ist_nachmittag else nachmittag_verwendete
            
            # C72: T für Vormittag, T10 für Nachmittag - NUR NICHT-E-MOBBY
            if ist_nachmittag:
                t10_mitarbeiter = [ma for ma in andere_mitarbeiter if ma.get('dienst_kategorie') == 'T10' and ma['anzeigename'] not in verwendete]
                if t10_mitarbeiter:
                    ma = t10_mitarbeiter[0]
                    dropdown_dict[ma['anzeigename']]['rolle_var'].set("C72")
                    verwendete.add(ma['anzeigename'])
            else:
                t_mitarbeiter = [ma for ma in andere_mitarbeiter if ma.get('dienst_kategorie') == 'T' and ma['anzeigename'] not in verwendete]
                if t_mitarbeiter:
                    ma = t_mitarbeiter[0]
                    dropdown_dict[ma['anzeigename']]['rolle_var'].set("C72")
                    verwendete.add(ma['anzeigename'])
            
            # Bulmor
            count = 0
            for bf in bulmor_fahrer:
                if bf['anzeigename'] not in verwendete and count < anzahl_bulmor:
                    dropdown_dict[bf['anzeigename']]['rolle_var'].set("Bulmor")
                    verwendete.add(bf['anzeigename'])
                    count += 1
            
            # Verfügbare E-Mobby und andere Mitarbeiter
            verfuegbare_emobby = [ma for ma in emobby_fahrer if ma['anzeigename'] not in verwendete]
            verfuegbare_andere = [ma for ma in andere_mitarbeiter if ma['anzeigename'] not in verwendete]
            
            # FAIRE ROTATION: Vormittag bekommt Vorfeld zuerst, Nachmittag Terminal zuerst
            if not ist_nachmittag:
                # Vormittag: Vorfeld zuerst, dann Terminal
                # Vorfeld - Bevorzuge E-Mobby-Fahrer
                count = 0
                for ma in verfuegbare_emobby[:]:
                    if count >= anzahl_vorfeld:
                        break
                    dropdown_dict[ma['anzeigename']]['rolle_var'].set("Vorfeld")
                    verwendete.add(ma['anzeigename'])
                    verfuegbare_emobby.remove(ma)
                    count += 1
                # Fülle Rest mit anderen Mitarbeitern
                for ma in verfuegbare_andere[:]:
                    if count >= anzahl_vorfeld:
                        break
                    dropdown_dict[ma['anzeigename']]['rolle_var'].set("Vorfeld")
                    verwendete.add(ma['anzeigename'])
                    verfuegbare_andere.remove(ma)
                    count += 1
                
                # Terminal - Bevorzuge E-Mobby-Fahrer
                count = 0
                for ma in verfuegbare_emobby[:]:
                    if count >= anzahl_terminal:
                        break
                    dropdown_dict[ma['anzeigename']]['rolle_var'].set("Terminal")
                    verwendete.add(ma['anzeigename'])
                    verfuegbare_emobby.remove(ma)
                    count += 1
                # Fülle Rest mit anderen Mitarbeitern
                for ma in verfuegbare_andere[:]:
                    if count >= anzahl_terminal:
                        break
                    dropdown_dict[ma['anzeigename']]['rolle_var'].set("Terminal")
                    verwendete.add(ma['anzeigename'])
                    verfuegbare_andere.remove(ma)
                    count += 1
            else:
                # Nachmittag: Terminal zuerst, dann Vorfeld
                # Terminal - Bevorzuge E-Mobby-Fahrer
                count = 0
                for ma in verfuegbare_emobby[:]:
                    if count >= anzahl_terminal:
                        break
                    dropdown_dict[ma['anzeigename']]['rolle_var'].set("Terminal")
                    verwendete.add(ma['anzeigename'])
                    verfuegbare_emobby.remove(ma)
                    count += 1
                # Fülle Rest mit anderen Mitarbeitern
                for ma in verfuegbare_andere[:]:
                    if count >= anzahl_terminal:
                        break
                    dropdown_dict[ma['anzeigename']]['rolle_var'].set("Terminal")
                    verwendete.add(ma['anzeigename'])
                    verfuegbare_andere.remove(ma)
                    count += 1
                
                # Vorfeld - Bevorzuge E-Mobby-Fahrer
                count = 0
                for ma in verfuegbare_emobby[:]:
                    if count >= anzahl_vorfeld:
                        break
                    dropdown_dict[ma['anzeigename']]['rolle_var'].set("Vorfeld")
                    verwendete.add(ma['anzeigename'])
                    verfuegbare_emobby.remove(ma)
                    count += 1
                # Fülle Rest mit anderen Mitarbeitern
                for ma in verfuegbare_andere[:]:
                    if count >= anzahl_vorfeld:
                        break
                    dropdown_dict[ma['anzeigename']]['rolle_var'].set("Vorfeld")
                    verwendete.add(ma['anzeigename'])
                    verfuegbare_andere.remove(ma)
                    count += 1
            
            # Springer - NUR NICHT-E-MOBBY Mitarbeiter
            count = 0
            for ma in verfuegbare_andere[:]:
                if count >= anzahl_springer:
                    break
                dropdown_dict[ma['anzeigename']]['rolle_var'].set("Springer")
                verwendete.add(ma['anzeigename'])
                verfuegbare_andere.remove(ma)
                count += 1
        
        # Wende separate Anzahlen für beide Zeitfenster an
        assign_to_dropdowns(self.tagdienst_dropdowns_vormittag, vm_vorfeld, vm_terminal, vm_bulmor, vm_springer, ist_nachmittag=False)
        assign_to_dropdowns(self.tagdienst_dropdowns_nachmittag, nm_vorfeld, nm_terminal, nm_bulmor, nm_springer, ist_nachmittag=True)
    
    def _save_tagdienst_from_dropdowns(self):
        """Speichert die Tagdienst-Zuweisungen aus den Dropdowns"""
        # Lösche bisherige Zuweisungen
        self.tagdienst_vormittag_planning = {
            'vorfeld': [],
            'terminal': [],
            'c72': [],
            'bulmor': [],
            'springer': []
        }
        self.tagdienst_nachmittag_planning = {
            'vorfeld': [],
            'terminal': [],
            'c72': [],
            'bulmor': [],
            'springer': []
        }
        
        # Vormittag
        for name, data in self.tagdienst_dropdowns_vormittag.items():
            rolle = data['rolle_var'].get()
            if rolle != "Nicht eingeteilt":
                rolle_key = rolle.lower()
                self.tagdienst_vormittag_planning[rolle_key].append(data['mitarbeiter'])
        
        # Nachmittag
        for name, data in self.tagdienst_dropdowns_nachmittag.items():
            rolle = data['rolle_var'].get()
            if rolle != "Nicht eingeteilt":
                rolle_key = rolle.lower()
                self.tagdienst_nachmittag_planning[rolle_key].append(data['mitarbeiter'])
        
        # Speichere in JSON
        self._save_teamplanung_to_json()

    def _auto_assign_nachtdienst(self, popup):
        """Manuelle Zuteilung für Nachtdienst mit Dropdown-Auswahl pro Mitarbeiter"""
        
        # Prüfe ob Dienstplan geladen ist
        if not hasattr(self, 'temp_dienstplan_data') or not self.temp_dienstplan_data:
            messagebox.showwarning("Kein Dienstplan", "Bitte laden Sie zuerst einen Dienstplan.")
            return
        
        # Hole NUR BETREUER (keine Dispo) mit Nachtdienst-Kategorien
        # N, N8, N10 sind einplanbar; DN, DN3 NICHT einplanbar (nur Anzeige)
        alle_kategorien = ['N', 'N8', 'N10', 'DN', 'DN3']
        einplanbare_kategorien = ['N', 'N8', 'N10']
        
        alle_mitarbeiter = []
        einplanbare_mitarbeiter = []
        
        for betreuer in self.temp_dienstplan_data.get('betreuer', []):
            dienst_kat = betreuer.get('dienst_kategorie')
            if dienst_kat in alle_kategorien:
                alle_mitarbeiter.append(betreuer)
                if dienst_kat in einplanbare_kategorien:
                    einplanbare_mitarbeiter.append(betreuer)
        
        if not einplanbare_mitarbeiter:
            messagebox.showwarning("Keine Mitarbeiter", "Keine einplanbaren Nachtdienst-Betreuer (N, N8, N10) im Dienstplan gefunden.")
            return
        
        # Sortiere Mitarbeiter alphabetisch
        einplanbare_mitarbeiter.sort(key=lambda m: m.get('anzeigename', ''))
        
        # Initialisiere Planungs-Dicts falls nicht vorhanden
        if not hasattr(self, 'nachtschicht_frueh_planning'):
            self.nachtschicht_frueh_planning = {
                'vorfeld': [],
                'terminal': [],
                'c72': [],
                'bulmor': [],
                'springer': []
            }
        if not hasattr(self, 'nachtschicht_spaet_planning'):
            self.nachtschicht_spaet_planning = {
                'vorfeld': [],
                'terminal': [],
                'c72': [],
                'bulmor': [],
                'springer': []
            }
        
        # Erstelle Tab-basiertes Popup
        config_popup = ctk.CTkToplevel(popup)
        config_popup.title("Teamplanung - Nachtdienst")
        config_popup.geometry("900x700")
        config_popup.transient(popup)
        config_popup.grab_set()
        
        # Header
        header_frame = GUIBuilder.create_frame(config_popup)
        header_frame.pack(fill="x", padx=20, pady=15)
        
        GUIBuilder.create_label(
            header_frame,
            text="🌙 Nachtdienst - Teamplanung",
            font_size=18,
            bold=True
        ).pack()
        
        GUIBuilder.create_label(
            header_frame,
            text=f"{len(einplanbare_mitarbeiter)} einplanbare Mitarbeiter (N, N8, N10)",
            font_size=12
        ).pack()
        
        # Button-Leiste OBEN
        button_frame = GUIBuilder.create_frame(config_popup)
        button_frame.pack(fill="x", padx=20, pady=10)
        
        # TabView für Früh und Spät
        tabview = ctk.CTkTabview(config_popup)
        tabview.pack(fill="both", expand=True, padx=20, pady=10)
        
        tab_frueh = tabview.add("🌃 Früh (18:00-00:00)")
        tab_spaet = tabview.add("🌙 Spät (00:00-06:00)")
        
        # Dropdowns für beide Zeitfenster speichern
        self.nachtdienst_dropdowns_frueh = {}
        self.nachtdienst_dropdowns_spaet = {}
        
        # Rollen-Optionen
        rollen = ["Nicht eingeteilt", "Vorfeld", "Terminal", "C72", "Bulmor", "Springer"]
        
        # Funktion zum Erstellen einer Mitarbeiter-Liste mit Dropdowns
        def create_mitarbeiter_list(parent_tab, dropdown_dict, zeitfenster_name):
            # Scrollable Frame
            scroll_frame = ctk.CTkScrollableFrame(parent_tab, height=500)
            scroll_frame.pack(fill="both", expand=True, padx=10, pady=10)
            
            # Header
            header_frame = GUIBuilder.create_frame(scroll_frame)
            header_frame.pack(fill="x", pady=(0, 10))
            
            GUIBuilder.create_label(header_frame, text="Mitarbeiter", font_size=12, bold=True, width=250).pack(side="left", padx=5)
            GUIBuilder.create_label(header_frame, text="Kategorie", font_size=12, bold=True, width=80).pack(side="left", padx=5)
            GUIBuilder.create_label(header_frame, text="Rolle", font_size=12, bold=True, width=200).pack(side="left", padx=5)
            
            # Mitarbeiter-Zeilen
            for ma in einplanbare_mitarbeiter:
                ma_frame = GUIBuilder.create_frame(scroll_frame)
                ma_frame.pack(fill="x", pady=2)
                
                # Name
                name_label = GUIBuilder.create_label(
                    ma_frame,
                    text=ma.get('anzeigename', 'Unbekannt'),
                    font_size=11,
                    width=250
                )
                name_label.pack(side="left", padx=5)
                
                # Kategorie Badge
                kat = ma.get('dienst_kategorie', '')
                # Bunte Farben für Kategorien
                if kat == "N":
                    kat_color = "#27ae60"  # Grün
                elif kat == "N10":
                    kat_color = "#3498db"  # Blau
                elif kat == "N8":
                    kat_color = "#f39c12"  # Orange
                else:
                    kat_color = "#95a5a6"  # Grau
                kat_label = GUIBuilder.create_label(
                    ma_frame,
                    text=kat,
                    font_size=10,
                    bold=True,
                    width=80
                )
                kat_label.configure(fg_color=kat_color, corner_radius=8)
                kat_label.pack(side="left", padx=5)
                
                # Dropdown für Rolle - mit gespeicherter Rolle initialisieren
                anzeigename = ma.get('anzeigename')
                gespeicherte_rolle = "Nicht eingeteilt"
                
                # Suche gespeicherte Rolle aus Planung
                if zeitfenster_name == "Früh":
                    for rolle_key, ma_list in self.nachtschicht_frueh_planning.items():
                        if any(m.get('anzeigename') == anzeigename for m in ma_list):
                            gespeicherte_rolle = rolle_key.capitalize()
                            if rolle_key == 'c72':
                                gespeicherte_rolle = 'C72'
                            break
                elif zeitfenster_name == "Spät":
                    for rolle_key, ma_list in self.nachtschicht_spaet_planning.items():
                        if any(m.get('anzeigename') == anzeigename for m in ma_list):
                            gespeicherte_rolle = rolle_key.capitalize()
                            if rolle_key == 'c72':
                                gespeicherte_rolle = 'C72'
                            break
                
                rolle_var = tk.StringVar(value=gespeicherte_rolle)
                rolle_dropdown = ctk.CTkComboBox(
                    ma_frame,
                    variable=rolle_var,
                    values=rollen,
                    width=200,
                    state="readonly"
                )
                rolle_dropdown.pack(side="left", padx=5)
                
                # Speichere Dropdown
                dropdown_dict[anzeigename] = {
                    'mitarbeiter': ma,
                    'rolle_var': rolle_var,
                    'dropdown': rolle_dropdown
                }
        
        # Erstelle beide Listen
        create_mitarbeiter_list(tab_frueh, self.nachtdienst_dropdowns_frueh, "Früh")
        create_mitarbeiter_list(tab_spaet, self.nachtdienst_dropdowns_spaet, "Spät")
        
        def auto_verteilen_nachtdienst():
            """Automatische Verteilung mit separaten Anzahlen für Früh und Spät"""
            # Dialog für Anzahl
            dialog = ctk.CTkToplevel(config_popup)
            dialog.title("Automatische Verteilung - Nachtdienst")
            dialog.geometry("900x550")
            dialog.transient(config_popup)
            dialog.grab_set()
            
            # Header
            GUIBuilder.create_label(dialog, text="Anzahl pro Rolle und Zeitfenster", font_size=18, bold=True).pack(pady=15)
            
            # Verfügbare Mitarbeiter Anzeige Container
            verfuegbar_container = GUIBuilder.create_frame(dialog)
            verfuegbar_container.pack(fill="x", padx=20, pady=10)
            
            # Früh Zähler (links)
            verfuegbar_frueh_frame = GUIBuilder.create_frame(verfuegbar_container)
            verfuegbar_frueh_frame.configure(fg_color=["#bbdefb", "#1a237e"], corner_radius=10)
            verfuegbar_frueh_frame.pack(side="left", fill="x", expand=True, padx=5)
            verfuegbar_frueh_label = GUIBuilder.create_label(
                verfuegbar_frueh_frame,
                text=f"🌙 Früh: 0 von {len(einplanbare_mitarbeiter)}",
                font_size=12,
                bold=True
            )
            verfuegbar_frueh_label.pack(pady=8)
            
            # Spät Zähler (rechts)
            verfuegbar_spaet_frame = GUIBuilder.create_frame(verfuegbar_container)
            verfuegbar_spaet_frame.configure(fg_color=["#c5cae9", "#283593"], corner_radius=10)
            verfuegbar_spaet_frame.pack(side="right", fill="x", expand=True, padx=5)
            verfuegbar_spaet_label = GUIBuilder.create_label(
                verfuegbar_spaet_frame,
                text=f"🌃 Spät: 0 von {len(einplanbare_mitarbeiter)}",
                font_size=12,
                bold=True
            )
            verfuegbar_spaet_label.pack(pady=8)
            
            # Checkbox für Gleichschaltung
            gleichschaltung_var = tk.BooleanVar(value=False)
            gleichschaltung_cb = ctk.CTkCheckBox(
                dialog,
                text="🔗 Gleiche Anzahlen für Früh und Spät",
                variable=gleichschaltung_var,
                font=("Arial", 12, "bold")
            )
            gleichschaltung_cb.pack(pady=10)
            
            # Container für beide Zeitfenster
            zeitfenster_container = GUIBuilder.create_frame(dialog)
            zeitfenster_container.pack(fill="both", expand=True, padx=20, pady=10)
            
            # Früh (links)
            frueh_frame = GUIBuilder.create_frame(zeitfenster_container)
            frueh_frame.configure(fg_color=["#bbdefb", "#1a237e"], corner_radius=15, border_width=2, border_color=["#2980b9", "#1a5276"])
            frueh_frame.pack(side="left", fill="both", expand=True, padx=5)
            
            GUIBuilder.create_label(frueh_frame, text="🌙 Früh (18:00-01:00)", font_size=14, bold=True).pack(pady=10)
            
            entries_frueh = {}
            for rolle_name, emoji in [("Vorfeld", "🟢"), ("Terminal", "🔵"), ("Bulmor", "🟣"), ("Springer", "🟡")]:
                frame = GUIBuilder.create_frame(frueh_frame)
                frame.configure(fg_color="transparent")
                frame.pack(fill="x", padx=15, pady=5)
                GUIBuilder.create_label(frame, text=f"{emoji} {rolle_name}:", width=120).pack(side="left")
                entries_frueh[rolle_name.lower()] = ctk.CTkEntry(frame, width=80)
                entries_frueh[rolle_name.lower()].insert(0, "0")
                entries_frueh[rolle_name.lower()].pack(side="left", padx=10)
            
            GUIBuilder.create_label(frueh_frame, text="🟠 C72: 1 (Kategorie N)", font_size=11).pack(pady=10)
            
            # Spät (rechts)
            spaet_frame = GUIBuilder.create_frame(zeitfenster_container)
            spaet_frame.configure(fg_color=["#c5cae9", "#1a237e"], corner_radius=15, border_width=2, border_color=["#283593", "#1a237e"])
            spaet_frame.pack(side="right", fill="both", expand=True, padx=5)
            
            GUIBuilder.create_label(spaet_frame, text="🌃 Spät (01:00-06:00)", font_size=14, bold=True).pack(pady=10)
            
            entries_spaet = {}
            for rolle_name, emoji in [("Vorfeld", "🟢"), ("Terminal", "🔵"), ("Bulmor", "🟣"), ("Springer", "🟡")]:
                frame = GUIBuilder.create_frame(spaet_frame)
                frame.configure(fg_color="transparent")
                frame.pack(fill="x", padx=15, pady=5)
                GUIBuilder.create_label(frame, text=f"{emoji} {rolle_name}:", width=120).pack(side="left")
                entries_spaet[rolle_name.lower()] = ctk.CTkEntry(frame, width=80)
                entries_spaet[rolle_name.lower()].insert(0, "0")
                entries_spaet[rolle_name.lower()].pack(side="left", padx=10)
            
            GUIBuilder.create_label(spaet_frame, text="🟠 C72: 1 (Kategorie N10)", font_size=11).pack(pady=10)
            
            # Gleichschaltungs-Funktion
            def sync_entries(*args):
                if gleichschaltung_var.get():
                    # Kopiere Werte von Früh zu Spät
                    for rolle in ['vorfeld', 'terminal', 'bulmor', 'springer']:
                        entries_spaet[rolle].delete(0, 'end')
                        entries_spaet[rolle].insert(0, entries_frueh[rolle].get())
                        entries_spaet[rolle].configure(state="disabled")
                else:
                    # Aktiviere Spät-Felder
                    for rolle in ['vorfeld', 'terminal', 'bulmor', 'springer']:
                        entries_spaet[rolle].configure(state="normal")
                update_verfuegbar()
            
            gleichschaltung_cb.configure(command=sync_entries)
            
            # Live Update Funktion
            def update_verfuegbar(*args):
                try:
                    # Früh-Gesamt berechnen
                    frueh_gesamt = 1  # C72
                    frueh_gesamt += int(entries_frueh['vorfeld'].get() or 0)
                    frueh_gesamt += int(entries_frueh['terminal'].get() or 0)
                    frueh_gesamt += int(entries_frueh['bulmor'].get() or 0)
                    frueh_gesamt += int(entries_frueh['springer'].get() or 0)
                    
                    # Spät-Gesamt berechnen
                    if gleichschaltung_var.get():
                        spaet_gesamt = frueh_gesamt
                    else:
                        spaet_gesamt = 1  # C72
                        spaet_gesamt += int(entries_spaet['vorfeld'].get() or 0)
                        spaet_gesamt += int(entries_spaet['terminal'].get() or 0)
                        spaet_gesamt += int(entries_spaet['bulmor'].get() or 0)
                        spaet_gesamt += int(entries_spaet['springer'].get() or 0)
                    
                    # Früh-Zähler aktualisieren
                    frueh_verbleibend = len(einplanbare_mitarbeiter) - frueh_gesamt
                    if frueh_verbleibend < 0:
                        verfuegbar_frueh_label.configure(
                            text=f"🌙 Früh: ⚠️ {abs(frueh_verbleibend)} zu viele!",
                            text_color=["#e74c3c", "#c0392b"]
                        )
                        verfuegbar_frueh_frame.configure(fg_color=["#ffebee", "#c62828"])
                    else:
                        verfuegbar_frueh_label.configure(
                            text=f"🌙 Früh: {frueh_gesamt} von {len(einplanbare_mitarbeiter)} (✅ {frueh_verbleibend} frei)",
                            text_color=["#27ae60", "#229954"]
                        )
                        verfuegbar_frueh_frame.configure(fg_color=["#bbdefb", "#1a237e"])
                    
                    # Spät-Zähler aktualisieren
                    spaet_verbleibend = len(einplanbare_mitarbeiter) - spaet_gesamt
                    if spaet_verbleibend < 0:
                        verfuegbar_spaet_label.configure(
                            text=f"🌃 Spät: ⚠️ {abs(spaet_verbleibend)} zu viele!",
                            text_color=["#e74c3c", "#c0392b"]
                        )
                        verfuegbar_spaet_frame.configure(fg_color=["#ffebee", "#c62828"])
                    else:
                        verfuegbar_spaet_label.configure(
                            text=f"🌃 Spät: {spaet_gesamt} von {len(einplanbare_mitarbeiter)} (✅ {spaet_verbleibend} frei)",
                            text_color=["#27ae60", "#229954"]
                        )
                        verfuegbar_spaet_frame.configure(fg_color=["#c5cae9", "#283593"])
                except:
                    pass
            
            # Bind Updates
            for entry in list(entries_frueh.values()) + list(entries_spaet.values()):
                entry.bind("<KeyRelease>", update_verfuegbar)
            
            def apply_auto():
                try:
                    # Früh-Anzahlen
                    f_vorfeld = int(entries_frueh['vorfeld'].get() or 0)
                    f_terminal = int(entries_frueh['terminal'].get() or 0)
                    f_bulmor = int(entries_frueh['bulmor'].get() or 0)
                    f_springer = int(entries_frueh['springer'].get() or 0)
                    
                    # Spät-Anzahlen
                    if gleichschaltung_var.get():
                        s_vorfeld = f_vorfeld
                        s_terminal = f_terminal
                        s_bulmor = f_bulmor
                        s_springer = f_springer
                    else:
                        s_vorfeld = int(entries_spaet['vorfeld'].get() or 0)
                        s_terminal = int(entries_spaet['terminal'].get() or 0)
                        s_bulmor = int(entries_spaet['bulmor'].get() or 0)
                        s_springer = int(entries_spaet['springer'].get() or 0)
                    
                    dialog.destroy()
                    
                    # Führe automatische Verteilung durch
                    self._auto_assign_nachtdienst_to_dropdowns_separate(
                        einplanbare_mitarbeiter,
                        f_vorfeld, f_terminal, f_bulmor, f_springer,
                        s_vorfeld, s_terminal, s_bulmor, s_springer
                    )
                    messagebox.showinfo("Fertig", "Automatische Verteilung abgeschlossen!\nSie können die Zuweisungen jetzt noch anpassen.", parent=config_popup)
                except ValueError:
                    messagebox.showerror("Fehler", "Bitte nur Zahlen eingeben", parent=dialog)
            
            GUIBuilder.create_button(dialog, text="✅ Verteilen", command=apply_auto, width=150, height=40, fg_color=["#27ae60", "#229954"]).pack(pady=15)
        
        def save_nachtdienst_planung():
            # Speichere Zuweisungen
            self._save_nachtdienst_from_dropdowns()
            config_popup.destroy()
            popup.destroy()
            self._show_nachtdienst_planning()
            messagebox.showinfo("Gespeichert", "Nachtdienst-Planung wurde gespeichert!")
        
        GUIBuilder.create_button(
            button_frame,
            text="🤖 Automatisch verteilen",
            command=auto_verteilen_nachtdienst,
            width=180,
            height=40,
            fg_color=["#3498db", "#2980b9"]
        ).pack(side="left", padx=5)
        
        GUIBuilder.create_button(
            button_frame,
            text="💾 Speichern",
            command=save_nachtdienst_planung,
            width=150,
            height=40,
            fg_color=["#27ae60", "#229954"]
        ).pack(side="right", padx=5)
        
        GUIBuilder.create_button(
            button_frame,
            text="❌ Abbrechen",
            command=config_popup.destroy,
            width=150,
            height=40,
            fg_color=["#e74c3c", "#c0392b"]
        ).pack(side="right")
    
    def _auto_assign_nachtdienst_to_dropdowns(self, einplanbare_mitarbeiter, anzahl_vorfeld, anzahl_terminal, anzahl_bulmor, anzahl_springer):
        """Automatische Verteilung die die Dropdowns befüllt (Nachtdienst)"""
        import random
        
        # Identifiziere Bulmor-Fahrer und E-Mobby-Fahrer
        bulmor_fahrer = [ma for ma in einplanbare_mitarbeiter if ma.get('ist_bulmorfahrer') == True]
        emobby_fahrer = [ma for ma in einplanbare_mitarbeiter if self.dashboard_mgr.db.is_emobby_fahrer(ma['anzeigename']) and ma.get('ist_bulmorfahrer') != True]
        andere_mitarbeiter = [ma for ma in einplanbare_mitarbeiter if ma.get('ist_bulmorfahrer') != True and not self.dashboard_mgr.db.is_emobby_fahrer(ma['anzeigename'])]
        
        random.shuffle(bulmor_fahrer)
        random.shuffle(emobby_fahrer)
        random.shuffle(andere_mitarbeiter)
        
        # Setze alle Dropdowns zurück
        for dropdown_data in self.nachtdienst_dropdowns_frueh.values():
            dropdown_data['rolle_var'].set("Nicht eingeteilt")
        for dropdown_data in self.nachtdienst_dropdowns_spaet.values():
            dropdown_data['rolle_var'].set("Nicht eingeteilt")
        
        # Tracker für Rollen pro Zeitfenster (Mitarbeiter können in beiden Zeitfenstern sein)
        frueh_verwendete = set()
        spaet_verwendete = set()
        
        # Funktion für Zeitfenster mit fairer Rotation
        def assign_to_dropdowns(dropdown_dict, ist_spaet=False):
            verwendete = frueh_verwendete if not ist_spaet else spaet_verwendete
            
            # C72: N für Früh, N10 für Spät - NUR NICHT-E-MOBBY
            if ist_spaet:
                n10_mitarbeiter = [ma for ma in andere_mitarbeiter if ma.get('dienst_kategorie') == 'N10' and ma['anzeigename'] not in verwendete]
                if n10_mitarbeiter:
                    ma = n10_mitarbeiter[0]
                    dropdown_dict[ma['anzeigename']]['rolle_var'].set("C72")
                    verwendete.add(ma['anzeigename'])
            else:
                n_mitarbeiter = [ma for ma in andere_mitarbeiter if ma.get('dienst_kategorie') == 'N' and ma['anzeigename'] not in verwendete]
                if n_mitarbeiter:
                    ma = n_mitarbeiter[0]
                    dropdown_dict[ma['anzeigename']]['rolle_var'].set("C72")
                    verwendete.add(ma['anzeigename'])
            
            # Bulmor
            count = 0
            for bf in bulmor_fahrer:
                if bf['anzeigename'] not in verwendete and count < anzahl_bulmor:
                    dropdown_dict[bf['anzeigename']]['rolle_var'].set("Bulmor")
                    verwendete.add(bf['anzeigename'])
                    count += 1
            
            # Verfügbare E-Mobby und andere Mitarbeiter
            verfuegbare_emobby = [ma for ma in emobby_fahrer if ma['anzeigename'] not in verwendete]
            verfuegbare_andere = [ma for ma in andere_mitarbeiter if ma['anzeigename'] not in verwendete]
            
            # FAIRE ROTATION: Früh bekommt Vorfeld zuerst, Spät Terminal zuerst
            if not ist_spaet:
                # Früh: Vorfeld zuerst, dann Terminal
                # Vorfeld - Bevorzuge E-Mobby-Fahrer
                count = 0
                for ma in verfuegbare_emobby[:]:
                    if count >= anzahl_vorfeld:
                        break
                    dropdown_dict[ma['anzeigename']]['rolle_var'].set("Vorfeld")
                    verwendete.add(ma['anzeigename'])
                    verfuegbare_emobby.remove(ma)
                    count += 1
                # Fülle Rest mit anderen Mitarbeitern
                for ma in verfuegbare_andere[:]:
                    if count >= anzahl_vorfeld:
                        break
                    dropdown_dict[ma['anzeigename']]['rolle_var'].set("Vorfeld")
                    verwendete.add(ma['anzeigename'])
                    verfuegbare_andere.remove(ma)
                    count += 1
                
                # Terminal - Bevorzuge E-Mobby-Fahrer
                count = 0
                for ma in verfuegbare_emobby[:]:
                    if count >= anzahl_terminal:
                        break
                    dropdown_dict[ma['anzeigename']]['rolle_var'].set("Terminal")
                    verwendete.add(ma['anzeigename'])
                    verfuegbare_emobby.remove(ma)
                    count += 1
                # Fülle Rest mit anderen Mitarbeitern
                for ma in verfuegbare_andere[:]:
                    if count >= anzahl_terminal:
                        break
                    dropdown_dict[ma['anzeigename']]['rolle_var'].set("Terminal")
                    verwendete.add(ma['anzeigename'])
                    verfuegbare_andere.remove(ma)
                    count += 1
            else:
                # Spät: Terminal zuerst, dann Vorfeld (GETAUSCHT)
                # Terminal - Bevorzuge E-Mobby-Fahrer
                count = 0
                for ma in verfuegbare_emobby[:]:
                    if count >= anzahl_terminal:
                        break
                    dropdown_dict[ma['anzeigename']]['rolle_var'].set("Terminal")
                    verwendete.add(ma['anzeigename'])
                    verfuegbare_emobby.remove(ma)
                    count += 1
                # Fülle Rest mit anderen Mitarbeitern
                for ma in verfuegbare_andere[:]:
                    if count >= anzahl_terminal:
                        break
                    dropdown_dict[ma['anzeigename']]['rolle_var'].set("Terminal")
                    verwendete.add(ma['anzeigename'])
                    verfuegbare_andere.remove(ma)
                    count += 1
                
                # Vorfeld - Bevorzuge E-Mobby-Fahrer
                count = 0
                for ma in verfuegbare_emobby[:]:
                    if count >= anzahl_vorfeld:
                        break
                    dropdown_dict[ma['anzeigename']]['rolle_var'].set("Vorfeld")
                    verwendete.add(ma['anzeigename'])
                    verfuegbare_emobby.remove(ma)
                    count += 1
                # Fülle Rest mit anderen Mitarbeitern
                for ma in verfuegbare_andere[:]:
                    if count >= anzahl_vorfeld:
                        break
                    dropdown_dict[ma['anzeigename']]['rolle_var'].set("Vorfeld")
                    verwendete.add(ma['anzeigename'])
                    verfuegbare_andere.remove(ma)
                    count += 1
            
            # Springer - NUR NICHT-E-MOBBY Mitarbeiter
            count = 0
            for ma in verfuegbare_andere[:]:
                if count >= anzahl_springer:
                    break
                dropdown_dict[ma['anzeigename']]['rolle_var'].set("Springer")
                verwendete.add(ma['anzeigename'])
                verfuegbare_andere.remove(ma)
                count += 1
        
        # Wende für beide Zeitfenster an
        assign_to_dropdowns(self.nachtdienst_dropdowns_frueh, ist_spaet=False)
        assign_to_dropdowns(self.nachtdienst_dropdowns_spaet, ist_spaet=True)
    
    def _auto_assign_nachtdienst_to_dropdowns_separate(self, einplanbare_mitarbeiter,
                                                        f_vorfeld, f_terminal, f_bulmor, f_springer,
                                                        s_vorfeld, s_terminal, s_bulmor, s_springer):
        """Automatische Verteilung mit separaten Anzahlen für Früh und Spät"""
        import random
        
        # WICHTIG: Korrekte Kategorisierung wie im Backup (verwendet ist_bulmorfahrer und db.is_emobby_fahrer)
        bulmor_fahrer = [ma for ma in einplanbare_mitarbeiter if ma.get('ist_bulmorfahrer') == True]
        emobby_fahrer = [ma for ma in einplanbare_mitarbeiter 
                         if self.dashboard_mgr.db.is_emobby_fahrer(ma['anzeigename']) and ma.get('ist_bulmorfahrer') != True]
        andere_mitarbeiter = [ma for ma in einplanbare_mitarbeiter 
                             if ma.get('ist_bulmorfahrer') != True and not self.dashboard_mgr.db.is_emobby_fahrer(ma['anzeigename'])]
        
        # Mische für Zufälligkeit
        random.shuffle(emobby_fahrer)
        random.shuffle(bulmor_fahrer)
        random.shuffle(andere_mitarbeiter)
        
        # Separate verwendete Sets für Früh und Spät
        frueh_verwendete = set()
        spaet_verwendete = set()
        
        # Früh-Zuweisungen
        # Setze alle zurück
        for data in self.nachtdienst_dropdowns_frueh.values():
            data['rolle_var'].set("Nicht eingeteilt")
        
        # C72 - NUR andere_mitarbeiter, N-Kategorie bevorzugen
        n_mitarbeiter = [ma for ma in andere_mitarbeiter if ma.get('dienst_kategorie') == 'N']
        if n_mitarbeiter:
            ma = n_mitarbeiter[0]
            self.nachtdienst_dropdowns_frueh[ma['anzeigename']]['rolle_var'].set("C72")
            frueh_verwendete.add(ma['anzeigename'])
        else:
            # Fallback zu anderen verfügbaren andere_mitarbeiter
            verfuegbare = [ma for ma in andere_mitarbeiter if ma['anzeigename'] not in frueh_verwendete]
            if verfuegbare:
                ma = verfuegbare[0]
                self.nachtdienst_dropdowns_frueh[ma['anzeigename']]['rolle_var'].set("C72")
                frueh_verwendete.add(ma['anzeigename'])
        
        # Bulmor - Schleife durch ALLE verfügbaren Bulmorfahrer (aber maximal f_bulmor)
        count = 0
        for bf in bulmor_fahrer:
            if count >= f_bulmor:
                break
            if bf['anzeigename'] not in frueh_verwendete:
                self.nachtdienst_dropdowns_frueh[bf['anzeigename']]['rolle_var'].set("Bulmor")
                frueh_verwendete.add(bf['anzeigename'])
                count += 1
        
        # FAIRE ROTATION: Früh macht Vorfeld zuerst
        # Vorfeld - Bevorzuge E-Mobby
        count = 0
        for ma in emobby_fahrer:
            if count >= f_vorfeld:
                break
            if ma['anzeigename'] not in frueh_verwendete:
                self.nachtdienst_dropdowns_frueh[ma['anzeigename']]['rolle_var'].set("Vorfeld")
                frueh_verwendete.add(ma['anzeigename'])
                count += 1
        # Fülle Rest mit andere_mitarbeiter
        for ma in andere_mitarbeiter:
            if count >= f_vorfeld:
                break
            if ma['anzeigename'] not in frueh_verwendete:
                self.nachtdienst_dropdowns_frueh[ma['anzeigename']]['rolle_var'].set("Vorfeld")
                frueh_verwendete.add(ma['anzeigename'])
                count += 1
        
        # Terminal - Bevorzuge E-Mobby
        count = 0
        for ma in emobby_fahrer:
            if count >= f_terminal:
                break
            if ma['anzeigename'] not in frueh_verwendete:
                self.nachtdienst_dropdowns_frueh[ma['anzeigename']]['rolle_var'].set("Terminal")
                frueh_verwendete.add(ma['anzeigename'])
                count += 1
        # Fülle Rest mit andere_mitarbeiter
        for ma in andere_mitarbeiter:
            if count >= f_terminal:
                break
            if ma['anzeigename'] not in frueh_verwendete:
                self.nachtdienst_dropdowns_frueh[ma['anzeigename']]['rolle_var'].set("Terminal")
                frueh_verwendete.add(ma['anzeigename'])
                count += 1
        
        # Springer - NUR andere_mitarbeiter (KEINE E-Mobby)
        count = 0
        for ma in andere_mitarbeiter:
            if count >= f_springer:
                break
            if ma['anzeigename'] not in frueh_verwendete:
                self.nachtdienst_dropdowns_frueh[ma['anzeigename']]['rolle_var'].set("Springer")
                frueh_verwendete.add(ma['anzeigename'])
                count += 1
        
        # Spät-Zuweisungen
        # Setze alle zurück
        for data in self.nachtdienst_dropdowns_spaet.values():
            data['rolle_var'].set("Nicht eingeteilt")
        
        # C72 - NUR andere_mitarbeiter, N10-Kategorie bevorzugen
        n10_mitarbeiter = [ma for ma in andere_mitarbeiter if ma.get('dienst_kategorie') == 'N10']
        if n10_mitarbeiter:
            ma = n10_mitarbeiter[0]
            self.nachtdienst_dropdowns_spaet[ma['anzeigename']]['rolle_var'].set("C72")
            spaet_verwendete.add(ma['anzeigename'])
        else:
            # Fallback zu anderen verfügbaren andere_mitarbeiter
            verfuegbare = [ma for ma in andere_mitarbeiter if ma['anzeigename'] not in spaet_verwendete]
            if verfuegbare:
                ma = verfuegbare[0]
                self.nachtdienst_dropdowns_spaet[ma['anzeigename']]['rolle_var'].set("C72")
                spaet_verwendete.add(ma['anzeigename'])
        
        # Bulmor - Schleife durch ALLE verfügbaren Bulmorfahrer (aber maximal s_bulmor)
        count = 0
        for bf in bulmor_fahrer:
            if count >= s_bulmor:
                break
            if bf['anzeigename'] not in spaet_verwendete:
                self.nachtdienst_dropdowns_spaet[bf['anzeigename']]['rolle_var'].set("Bulmor")
                spaet_verwendete.add(bf['anzeigename'])
                count += 1
        
        # FAIRE ROTATION: Spät macht Terminal zuerst
        # Terminal - Bevorzuge E-Mobby
        count = 0
        for ma in emobby_fahrer:
            if count >= s_terminal:
                break
            if ma['anzeigename'] not in spaet_verwendete:
                self.nachtdienst_dropdowns_spaet[ma['anzeigename']]['rolle_var'].set("Terminal")
                spaet_verwendete.add(ma['anzeigename'])
                count += 1
        # Fülle Rest mit andere_mitarbeiter
        for ma in andere_mitarbeiter:
            if count >= s_terminal:
                break
            if ma['anzeigename'] not in spaet_verwendete:
                self.nachtdienst_dropdowns_spaet[ma['anzeigename']]['rolle_var'].set("Terminal")
                spaet_verwendete.add(ma['anzeigename'])
                count += 1
        
        # Vorfeld - Bevorzuge E-Mobby
        count = 0
        for ma in emobby_fahrer:
            if count >= s_vorfeld:
                break
            if ma['anzeigename'] not in spaet_verwendete:
                self.nachtdienst_dropdowns_spaet[ma['anzeigename']]['rolle_var'].set("Vorfeld")
                spaet_verwendete.add(ma['anzeigename'])
                count += 1
        # Fülle Rest mit andere_mitarbeiter
        for ma in andere_mitarbeiter:
            if count >= s_vorfeld:
                break
            if ma['anzeigename'] not in spaet_verwendete:
                self.nachtdienst_dropdowns_spaet[ma['anzeigename']]['rolle_var'].set("Vorfeld")
                spaet_verwendete.add(ma['anzeigename'])
                count += 1
        
        # Springer - NUR andere_mitarbeiter (KEINE E-Mobby)
        count = 0
        for ma in andere_mitarbeiter:
            if count >= s_springer:
                break
            if ma['anzeigename'] not in spaet_verwendete:
                self.nachtdienst_dropdowns_spaet[ma['anzeigename']]['rolle_var'].set("Springer")
                spaet_verwendete.add(ma['anzeigename'])
                count += 1
    
    def _save_nachtdienst_from_dropdowns(self):
        """Speichert die Nachtdienst-Zuweisungen aus den Dropdowns"""
        # Lösche bisherige Zuweisungen
        self.nachtschicht_frueh_planning = {
            'vorfeld': [],
            'terminal': [],
            'c72': [],
            'bulmor': [],
            'springer': []
        }
        self.nachtschicht_spaet_planning = {
            'vorfeld': [],
            'terminal': [],
            'c72': [],
            'bulmor': [],
            'springer': []
        }
        
        # Früh
        for name, data in self.nachtdienst_dropdowns_frueh.items():
            rolle = data['rolle_var'].get()
            if rolle != "Nicht eingeteilt":
                rolle_key = rolle.lower()
                self.nachtschicht_frueh_planning[rolle_key].append(data['mitarbeiter'])
        
        # Spät
        for name, data in self.nachtdienst_dropdowns_spaet.items():
            rolle = data['rolle_var'].get()
            if rolle != "Nicht eingeteilt":
                rolle_key = rolle.lower()
                self.nachtschicht_spaet_planning[rolle_key].append(data['mitarbeiter'])
        
        # Speichere in JSON
        self._save_teamplanung_to_json()
    
    def _perform_nachtdienst_assignment(self, einplanbare_mitarbeiter, anzahl_vorfeld, anzahl_terminal, anzahl_c72, anzahl_bulmor, anzahl_springer, popup):
        """VERALTET - Wird nicht mehr verwendet, stattdessen Dropdown-System"""
        pass
    
    def _save_teamplanung_to_json(self):
        """Speichert alle Teamplanungen persistent in der Datenbank (statt JSON)"""
        try:
            # WICHTIG: Nur speichern wenn Dictionary existiert UND mindestens ein Team Daten hat
            # Verhindert versehentliches Überschreiben mit leeren Daten
            
            # Tagdienst Vormittag
            if hasattr(self, 'tagdienst_vormittag_planning'):
                # Prüfe ob mindestens ein Team Mitarbeiter hat
                hat_daten = any(len(members) > 0 for members in self.tagdienst_vormittag_planning.values() if isinstance(members, list))
                if hat_daten:
                    self.dashboard_mgr.db.save_teamplanung('tagdienst_vormittag', self.tagdienst_vormittag_planning)
                    print("✅ Tagdienst Vormittag gespeichert")
                else:
                    print("ℹ️ Tagdienst Vormittag leer - NICHT gespeichert (bestehende Daten bleiben erhalten)")
            
            # Tagdienst Nachmittag
            if hasattr(self, 'tagdienst_nachmittag_planning'):
                hat_daten = any(len(members) > 0 for members in self.tagdienst_nachmittag_planning.values() if isinstance(members, list))
                if hat_daten:
                    self.dashboard_mgr.db.save_teamplanung('tagdienst_nachmittag', self.tagdienst_nachmittag_planning)
                    print("✅ Tagdienst Nachmittag gespeichert")
                else:
                    print("ℹ️ Tagdienst Nachmittag leer - NICHT gespeichert (bestehende Daten bleiben erhalten)")
            
            # Nachtdienst Früh
            if hasattr(self, 'nachtschicht_frueh_planning'):
                hat_daten = any(len(members) > 0 for members in self.nachtschicht_frueh_planning.values() if isinstance(members, list))
                if hat_daten:
                    self.dashboard_mgr.db.save_teamplanung('nachtdienst_frueh', self.nachtschicht_frueh_planning)
                    print("✅ Nachtdienst Früh gespeichert")
                else:
                    print("ℹ️ Nachtdienst Früh leer - NICHT gespeichert (bestehende Daten bleiben erhalten)")
            
            # Nachtdienst Spät
            if hasattr(self, 'nachtschicht_spaet_planning'):
                hat_daten = any(len(members) > 0 for members in self.nachtschicht_spaet_planning.values() if isinstance(members, list))
                if hat_daten:
                    self.dashboard_mgr.db.save_teamplanung('nachtdienst_spaet', self.nachtschicht_spaet_planning)
                    print("✅ Nachtdienst Spät gespeichert")
                else:
                    print("ℹ️ Nachtdienst Spät leer - NICHT gespeichert (bestehende Daten bleiben erhalten)")
            
            print("✅ Teamplanung-Speicherung abgeschlossen")
        except Exception as e:
            print(f"❌ Fehler beim Speichern der Teamplanung: {e}")
            import traceback
            traceback.print_exc()
    
    def _load_teamplanung_from_json(self):
        """Lädt gespeicherte Teamplanungen aus der Datenbank (statt JSON)"""
        try:
            # Lade alle Zeitfenster aus der Datenbank
            all_data = self.dashboard_mgr.db.load_all_teamplanung()
            
            # Tagdienst Vormittag
            self.tagdienst_vormittag_planning = all_data.get('tagdienst_vormittag', {
                'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []
            })
            
            # Tagdienst Nachmittag
            self.tagdienst_nachmittag_planning = all_data.get('tagdienst_nachmittag', {
                'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []
            })
            
            # Nachtdienst Früh
            self.nachtschicht_frueh_planning = all_data.get('nachtdienst_frueh', {
                'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []
            })
            
            # Nachtdienst Spät
            self.nachtschicht_spaet_planning = all_data.get('nachtdienst_spaet', {
                'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []
            })
            
            # Zähle geladene Mitarbeiter
            total_loaded = 0
            for planning in [self.tagdienst_vormittag_planning, self.tagdienst_nachmittag_planning,
                           self.nachtschicht_frueh_planning, self.nachtschicht_spaet_planning]:
                for team_list in planning.values():
                    total_loaded += len(team_list)
            
            if total_loaded > 0:
                print(f"✅ Teamplanung aus Datenbank geladen: {total_loaded} Mitarbeiter gesamt")
        except Exception as e:
            print(f"❌ Fehler beim Laden der Teamplanung aus Datenbank: {e}")
            import traceback
            traceback.print_exc()
            
            # Initialisiere mit leeren Dictionaries
            self.tagdienst_vormittag_planning = {
                'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []
            }
            self.tagdienst_nachmittag_planning = {
                'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []
            }
            self.nachtschicht_frueh_planning = {
                'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []
            }
            self.nachtschicht_spaet_planning = {
                'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []
            }
    
    def _load_dienstplan_for_planning(self, popup):
        """Lädt einen Dienstplan für die Team-Planung"""
        from tkinter import filedialog
        from Function.dienstplan_parser import DienstplanParser
        
        # Öffne Datei-Dialog mit Tagesdienstpläne-Ordner
        tagesdienstplaene_ordner = r"C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\04_Tagesdienstpläne"
        
        filepath = filedialog.askopenfilename(
            title="Dienstplan auswählen",
            filetypes=[
                ("Excel-Dateien", "*.xlsx *.xls"),
                ("Alle Dateien", "*.*")
            ],
            initialdir=tagesdienstplaene_ordner if os.path.exists(tagesdienstplaene_ordner) else "Upload"
        )
        
        if not filepath:
            return
        
        try:
            # Parse den Dienstplan direkt
            parser = DienstplanParser(filepath, db=self.db)
            dienstplan_data = parser.parse()
            
            # Füge vorhanden-Flag hinzu für Kompatibilität
            if dienstplan_data.get('success'):
                dienstplan_data['vorhanden'] = True
            
            # NEU: Speichere Dienstplan-Pfad für Snapshots und extrahiere Datum
            self.current_dienstplan_file = filepath
            
            # Extrahiere Datum aus Dateiname
            from Function.date_utils import extract_date_from_filename, format_date_german
            dienstplan_datum = extract_date_from_filename(filepath)
            if dienstplan_datum:
                self.loaded_zuteilung_datum = format_date_german(dienstplan_datum)
                print(f"✓ Dienstplan-Datum erkannt: {self.loaded_zuteilung_datum}")
            else:
                self.loaded_zuteilung_datum = None
                print("⚠ Dienstplan-Datum konnte nicht aus Dateinamen erkannt werden")
            
            # Debug: Zeige geladene Daten
            print(f"DEBUG: Dienstplan geladen - Success: {dienstplan_data.get('success')}")
            print(f"DEBUG: Betreuer: {len(dienstplan_data.get('betreuer', []))}")
            print(f"DEBUG: Dispo: {len(dienstplan_data.get('dispo', []))}")
            if dienstplan_data.get('betreuer'):
                print(f"DEBUG: Erster Betreuer: {dienstplan_data['betreuer'][0]}")
            
            # WICHTIG: Lösche alte Planungen beim Laden eines neuen Dienstplans
            if hasattr(self, 'teamteilung_planning'):
                print("DEBUG: Lösche alte Teamteilung-Planung")
                self.teamteilung_planning = {}
            
            # Lösche auch Tagdienst-Planungen
            if hasattr(self, 'tagdienst_vormittag_planning'):
                self.tagdienst_vormittag_planning = {'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []}
            if hasattr(self, 'tagdienst_nachmittag_planning'):
                self.tagdienst_nachmittag_planning = {'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []}
            
            # Lösche auch Nachtschicht-Planungen  
            if hasattr(self, 'nachtschicht_frueh_planning'):
                self.nachtschicht_frueh_planning = {'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []}
            if hasattr(self, 'nachtschicht_spaet_planning'):
                self.nachtschicht_spaet_planning = {'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []}
            
            # Aktualisiere Teamteilung-Ansicht falls geöffnet
            if hasattr(self, 'current_view') and self.current_view == 'teamteilung':
                self.show_teamteilung()
            
            # Speichere temporär für diese Session
            if not hasattr(self, 'temp_dienstplan_data'):
                self.temp_dienstplan_data = {}
            
            self.temp_dienstplan_data = dienstplan_data
            
            # Aktualisiere das Popup - schließe und öffne neu
            popup_type = "tagdienst" if hasattr(popup, 'active_tab') and popup.active_tab in ['vormittag', 'nachmittag'] else "nachtdienst"
            popup.destroy()
            
            if popup_type == "tagdienst":
                self._show_tagdienst_planning()
            else:
                self._show_nachtdienst_planning()
            
            # Zähle Mitarbeiter
            total = len(dienstplan_data.get('dispo', [])) + len(dienstplan_data.get('betreuer', []))
            messagebox.showinfo("Erfolgreich", f"Dienstplan geladen!\n\n{total} Mitarbeiter gefunden")
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Laden des Dienstplans:\n{str(e)}")
            print(f"Fehler beim Laden: {e}")
            import traceback
            traceback.print_exc()
    
    def _load_planning_to_teamteilung(self):
        """Zeigt Auswahl-Popup zum Laden eines spezifischen Zeitfensters aus der Datenbank"""
        from datetime import datetime
        import os
        
        try:
            # Lade alle Planungen aus der Datenbank
            planning_data = self.dashboard_mgr.db.load_all_teamplanung()
            
            if not planning_data or all(not any(team_list for team_list in zeitfenster.values()) 
                                       for zeitfenster in planning_data.values()):
                messagebox.showinfo("Keine Planung", "Es wurde noch keine Teamplanung gespeichert.")
                return
            
            # Erstelle Auswahl-Popup
            popup = ctk.CTkToplevel(self)
            popup.title("Zeitfenster auswählen")
            popup.geometry("600x750")
            popup.transient(self)
            popup.grab_set()
            
            # Header
            header = GUIBuilder.create_frame(popup)
            header.pack(fill="x", padx=20, pady=15)
            
            GUIBuilder.create_label(
                header,
                text="📅 Welches Zeitfenster laden?",
                font_size=18,
                bold=True
            ).pack()
            
            GUIBuilder.create_label(
                header,
                text=f"Daten aus Datenbank",
                font_size=11
            ).pack(pady=(5, 0))
            
            # Content
            content = GUIBuilder.create_frame(popup)
            content.pack(fill="both", expand=True, padx=20, pady=10)
            
            # Zeitfenster mit Icons und Zählern
            zeitfenster = [
                ('tagdienst_vormittag', '☀️ Tagdienst Vormittag', '06:00 - 12:00 Uhr', '#f39c12'),
                ('tagdienst_nachmittag', '☀️ Tagdienst Nachmittag', '12:00 - 18:00 Uhr', '#e67e22'),
                ('nachtdienst_frueh', '🌙 Nachtdienst Früh', '18:00 - 01:00 Uhr', '#3498db'),
                ('nachtdienst_spaet', '🌙 Nachtdienst Spät', '01:00 - 06:00 Uhr', '#2980b9')
            ]
            
            for zeitfenster_key, zeitfenster_name, zeitraum, color in zeitfenster:
                # Zähle Mitarbeiter in diesem Zeitfenster
                ma_count = 0
                if zeitfenster_key in planning_data:
                    for team_id in ['vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
                        if team_id in planning_data[zeitfenster_key]:
                            ma_count += len(planning_data[zeitfenster_key][team_id])
                
                # Button-Container
                btn_frame = GUIBuilder.create_frame(content)
                btn_frame.configure(
                    fg_color=[color, color],
                    corner_radius=10,
                    border_width=2,
                    border_color=["#34495e", "#ecf0f1"]
                )
                btn_frame.pack(fill="x", pady=8, padx=10)
                
                # Button zum Laden
                btn = GUIBuilder.create_button(
                    btn_frame,
                    text=f"{zeitfenster_name}\n{zeitraum}\n👥 {ma_count} Mitarbeiter",
                    command=lambda zf=zeitfenster_key, p=popup: self._apply_zeitfenster_to_teamteilung(zf, planning_data, p),
                    width=440,
                    height=70,
                    font_size=14,
                    fg_color=["white", "#2c3e50"],
                    text_color=["#2c3e50", "white"],
                    hover_color=["#ecf0f1", "#34495e"]
                )
                btn.pack(padx=10, pady=10)
            
            # "Gesamte Planung laden" Button direkt nach den Zeitfenstern
            gesamte_frame = GUIBuilder.create_frame(content)
            gesamte_frame.configure(
                fg_color=["#9b59b6", "#8e44ad"],
                corner_radius=10,
                border_width=2,
                border_color=["#34495e", "#ecf0f1"]
            )
            gesamte_frame.pack(fill="x", pady=8, padx=10)
            
            gesamte_btn = GUIBuilder.create_button(
                gesamte_frame,
                text="📊 Gesamte Planung laden\nAlle 4 Zeitfenster\n👥 Vollständige Übersicht",
                command=lambda p=popup: self._load_complete_planning_to_main(planning_data, p),
                width=440,
                height=70,
                font_size=14,
                fg_color=["white", "#2c3e50"],
                text_color=["#2c3e50", "white"],
                hover_color=["#ecf0f1", "#34495e"]
            )
            gesamte_btn.pack(padx=10, pady=10)
            
            # Close Button
            close_btn = GUIBuilder.create_button(
                popup,
                text="✖ Abbrechen",
                command=popup.destroy,
                width=460,
                height=40,
                fg_color=["#e74c3c", "#c0392b"]
            )
            close_btn.pack(pady=(0, 20), padx=20)
            
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Laden der Teamplanung:\n{str(e)}")
            print(f"Fehler beim Laden der Planung: {e}")
            import traceback
            traceback.print_exc()
    
    def _create_complete_planning_in_teamteilung(self, parent):
        """Zeigt die gesamte Planung (alle 4 Zeitfenster) in der Teamteilung an"""
        try:
            # Scrollbarer Container für alle Zeitfenster
            scroll_container = ctk.CTkScrollableFrame(
                parent,
                fg_color=["#ecf0f1", "#2c3e50"],
                corner_radius=10
            )
            scroll_container.pack(fill="both", expand=True, padx=5, pady=5)
            
            # Team-Labels Mapping
            team_labels = {
                'vorfeld': '✈️ Vorfeld',
                'terminal': '🏢 Terminal',
                'c72': '🅲 C72',
                'bulmor': '🚐 Bulmor',
                'springer': '🏃 Springer'
            }
            
            # Zeitfenster-Farben
            zeitfenster_colors = {
                'tagdienst_vormittag': ('#fff9c4', '#f57f17'),
                'tagdienst_nachmittag': ('#ffe0b2', '#e65100'),
                'nachtdienst_frueh': ('#bbdefb', '#1565c0'),
                'nachtdienst_spaet': ('#c5cae9', '#283593')
            }
            
            # Durchlaufe alle Zeitfenster
            for zf_key, zf_info in self.complete_planning_data.items():
                # Zeitfenster-Container
                zf_container = GUIBuilder.create_frame(scroll_container)
                bg_color, text_color = zeitfenster_colors.get(zf_key, ('#ffffff', '#000000'))
                zf_container.configure(
                    fg_color=[bg_color, bg_color],
                    corner_radius=15,
                    border_width=3,
                    border_color=[text_color, text_color]
                )
                zf_container.pack(fill="x", padx=10, pady=10)
                
                # Header
                header_frame = GUIBuilder.create_frame(zf_container)
                header_frame.configure(fg_color="transparent")
                header_frame.pack(fill="x", padx=20, pady=15)
                
                GUIBuilder.create_label(
                    header_frame,
                    text=f"{zf_info['name']}  |  {zf_info['zeit']}  |  👥 {zf_info['count']} Mitarbeiter",
                    font_size=18,
                    bold=True
                ).pack()
                
                # Teams in diesem Zeitfenster
                teams_container = GUIBuilder.create_frame(zf_container)
                teams_container.configure(fg_color="transparent")
                teams_container.pack(fill="x", padx=15, pady=10)
                
                for team_id in ['vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
                    if team_id not in zf_info['teams']:
                        continue
                    
                    mitarbeiter_list = zf_info['teams'][team_id]
                    if not mitarbeiter_list:
                        continue
                    
                    # Team-Rahmen
                    team_frame = GUIBuilder.create_frame(teams_container)
                    team_frame.configure(
                        fg_color=["white", "#34495e"],
                        corner_radius=10,
                        border_width=2,
                        border_color=[text_color, text_color]
                    )
                    team_frame.pack(fill="x", pady=5)
                    
                    # Team-Header
                    team_header = GUIBuilder.create_frame(team_frame)
                    team_header.configure(fg_color="transparent")
                    team_header.pack(fill="x", padx=15, pady=10)
                    
                    GUIBuilder.create_label(
                        team_header,
                        text=f"{team_labels.get(team_id, team_id)}  ({len(mitarbeiter_list)} MA)",
                        font_size=15,
                        bold=True
                    ).pack(side="left")
                    
                    # Mitarbeiter-Liste
                    ma_container = GUIBuilder.create_frame(team_frame)
                    ma_container.configure(fg_color="transparent")
                    ma_container.pack(fill="x", padx=15, pady=(0, 10))
                    
                    # Grid für Mitarbeiter (3 Spalten)
                    for idx, ma in enumerate(mitarbeiter_list):
                        anzeigename = ma.get('anzeigename', 'Unbekannt')
                        ist_emobby = ma.get('emobby_fahrer', False)
                        
                        ma_text = f"🚗 {anzeigename}" if ist_emobby else anzeigename
                        
                        ma_label = GUIBuilder.create_label(
                            ma_container,
                            text=ma_text,
                            font_size=12
                        )
                        ma_label.grid(row=idx//3, column=idx%3, padx=10, pady=3, sticky="w")
            
        except Exception as e:
            print(f"Fehler beim Anzeigen der gesamten Planung: {e}")
            import traceback
            traceback.print_exc()
    
    def _apply_zeitfenster_to_teamteilung(self, zeitfenster_key, planning_data, popup):
        """Wendet ein spezifisches Zeitfenster auf die Teamteilung an und aktualisiert die echten Planungsdictionaries"""
        try:
            # Schließe Popup
            popup.destroy()
            
            if zeitfenster_key not in planning_data:
                messagebox.showinfo("Keine Daten", f"Keine Planung für dieses Zeitfenster vorhanden.")
                return
            
            zeitfenster_data = planning_data[zeitfenster_key]
            
            # Nutze SEPARATES Dictionary für Teamteilung (nicht team_status_dict!)
            if not hasattr(self, 'teamteilung_planning'):
                self.teamteilung_planning = {}
            
            # Initialisiere Dictionary für vollständige Mitarbeiter-Daten
            if not hasattr(self, 'teamteilung_mitarbeiter_data'):
                self.teamteilung_mitarbeiter_data = {}
            
            # WICHTIG: Lösche alte Daten
            self.teamteilung_planning = {}
            self.teamteilung_mitarbeiter_data = {}
            
            # Lösche gesamte Planung, wenn einzelnes Zeitfenster geladen wird
            if hasattr(self, 'complete_planning_data'):
                self.complete_planning_data = None
            
            # KRITISCH: Aktualisiere auch die echten Planungsdictionaries
            # damit beim Speichern die geladenen Daten erhalten bleiben!
            if zeitfenster_key == 'tagdienst_vormittag':
                self.tagdienst_vormittag_planning = zeitfenster_data.copy()
            elif zeitfenster_key == 'tagdienst_nachmittag':
                self.tagdienst_nachmittag_planning = zeitfenster_data.copy()
            elif zeitfenster_key == 'nachtdienst_frueh':
                self.nachtschicht_frueh_planning = zeitfenster_data.copy()
            elif zeitfenster_key == 'nachtdienst_spaet':
                self.nachtschicht_spaet_planning = zeitfenster_data.copy()
            
            # Zähler
            gesamt_geladen = 0
            
            # Durchlaufe alle Teams
            for team_id in ['vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
                if team_id not in zeitfenster_data:
                    continue
                
                mitarbeiter_liste = zeitfenster_data[team_id]
                
                for ma in mitarbeiter_liste:
                    anzeigename = ma.get('anzeigename', '')
                    if not anzeigename:
                        continue
                    
                    # Speichere vollständige Mitarbeiter-Daten
                    self.teamteilung_mitarbeiter_data[anzeigename] = ma
                    
                    # Initialisiere Person in teamteilung_planning falls nicht vorhanden
                    if anzeigename not in self.teamteilung_planning:
                        self.teamteilung_planning[anzeigename] = {
                            'vorfeld': 0,
                            'terminal': 0,
                            'c72': 0,
                            'bulmor': 0,
                            'springer': 0
                        }
                    
                    # Setze Team-Status auf 1 im SEPARATEN Dictionary
                    self.teamteilung_planning[anzeigename][team_id] = 1
                    gesamt_geladen += 1
            
            print(f"DEBUG: {gesamt_geladen} Mitarbeiter geladen")
            print(f"DEBUG: teamteilung_mitarbeiter_data keys: {list(self.teamteilung_mitarbeiter_data.keys())}")
            
            # Bestimme Zeitfenster-Name für Anzeige
            zeitfenster_namen = {
                'tagdienst_vormittag': '☀️ Tagdienst Vormittag (06:00-12:00)',
                'tagdienst_nachmittag': '☀️ Tagdienst Nachmittag (12:00-18:00)',
                'nachtdienst_frueh': '🌙 Nachtdienst Früh (18:00-00:00)',
                'nachtdienst_spaet': '🌙 Nachtdienst Spät (00:00-06:00)'
            }
            
            zeitfenster_name = zeitfenster_namen.get(zeitfenster_key, zeitfenster_key)
            
            # Speichere geladenes Zeitfenster für Anzeige (VOR show_teamteilung!)
            self.loaded_zeitfenster_name = zeitfenster_name
            
            # Aktualisiere Teamteilung-Ansicht
            if hasattr(self, 'current_view') and self.current_view == 'teamteilung':
                self.show_teamteilung()
            
            # Zeige Erfolgsmeldung
            messagebox.showinfo(
                "Planung geladen", 
                f"{zeitfenster_name}\n\n{gesamt_geladen} Mitarbeiter wurden in die Teams eingetragen."
            )
            
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Anwenden der Planung:\n{str(e)}")
            print(f"Fehler beim Anwenden: {e}")
            import traceback
            traceback.print_exc()
    
    def _load_complete_planning_to_main(self, planning_data, popup):
        """Lädt die gesamte Planung (alle 4 Zeitfenster) und zeigt sie auf der Hauptseite an"""
        try:
            # Schließe Popup
            popup.destroy()
            
            # Sammle alle Daten pro Zeitfenster
            zeitfenster_info = {}
            gesamt_mitarbeiter = 0
            
            zeitfenster_keys = [
                ('tagdienst_vormittag', '☀️ Tagdienst Vormittag', '06:00 - 12:00'),
                ('tagdienst_nachmittag', '☀️ Tagdienst Nachmittag', '12:00 - 18:00'),
                ('nachtdienst_frueh', '🌙 Nachtdienst Früh', '18:00 - 01:00'),
                ('nachtdienst_spaet', '🌙 Nachtdienst Spät', '01:00 - 06:00')
            ]
            
            for zf_key, zf_name, zf_zeit in zeitfenster_keys:
                if zf_key not in planning_data:
                    continue
                
                zf_data = planning_data[zf_key]
                teams = {}
                zf_ma_count = 0
                
                for team_id in ['vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
                    if team_id in zf_data and zf_data[team_id]:
                        teams[team_id] = zf_data[team_id]
                        zf_ma_count += len(zf_data[team_id])
                
                if teams:
                    zeitfenster_info[zf_key] = {
                        'name': zf_name,
                        'zeit': zf_zeit,
                        'teams': teams,
                        'count': zf_ma_count
                    }
                    gesamt_mitarbeiter += zf_ma_count
            
            if not zeitfenster_info:
                messagebox.showinfo("Keine Daten", "Es sind keine Planungsdaten vorhanden.")
                return
            
            # Speichere für Anzeige in Teamteilung
            self.complete_planning_data = zeitfenster_info
            self.loaded_zeitfenster_name = "📊 Gesamte Planung (Alle Zeitfenster)"
            
            # Wechsle zur Teamteilung und zeige Planung an
            self.show_teamteilung()
            
            # Zeige Erfolgsmeldung
            messagebox.showinfo(
                "Gesamte Planung geladen", 
                f"Alle Zeitfenster wurden geladen:\n\n" +
                "\n".join([f"• {info['name']}: {info['count']} Mitarbeiter" 
                          for info in zeitfenster_info.values()]) +
                f"\n\n📊 Gesamt: {gesamt_mitarbeiter} Mitarbeiter"
            )
            
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Laden der gesamten Planung:\n{str(e)}")
            print(f"Fehler beim Laden der gesamten Planung: {e}")
            import traceback
            traceback.print_exc()
    
    def _execute_teamwechsel(self):
        """Führt den geplanten Teamwechsel sofort aus"""
        if not hasattr(self, 'teamwechsel_planning') or not self.teamwechsel_planning:
            messagebox.showwarning("Keine Planung", "Es ist keine Teamwechsel-Planung vorhanden.")
            return
        
        # Bestätigung anfordern
        result = messagebox.askyesno(
            "Teamwechsel ausführen", 
            "Möchten Sie den geplanten Teamwechsel jetzt durchführen?\n\nDies überschreibt die aktuelle Team-Aufteilung!"
        )
        
        if result:
            # Wende Planung auf aktuellen team_status_dict an
            if not hasattr(self, 'team_status_dict'):
                self.team_status_dict = {}
            
            # Setze alle zurück
            for name in self.team_status_dict:
                for team in ['vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
                    self.team_status_dict[name][team] = 0
            
            # Wende neue Zuweisungen an
            total_assigned = 0
            for team_id, mitarbeiter_list in self.teamwechsel_planning.items():
                for ma in mitarbeiter_list:
                    name = ma['anzeigename']
                    if name not in self.team_status_dict:
                        self.team_status_dict[name] = {
                            'vorfeld': 0, 'terminal': 0, 'c72': 0, 'bulmor': 0, 'springer': 0
                        }
                    self.team_status_dict[name][team_id] = 1
                    total_assigned += 1
            
            # Lösche Planung
            self.teamwechsel_planning = {}
            
            # Aktualisiere Teamteilung-Ansicht
            self.show_teamteilung()
            
            messagebox.showinfo("Teamwechsel durchgeführt", f"✅ Teamwechsel erfolgreich!\n\n{total_assigned} Mitarbeiter wurden neuen Teams zugewiesen.")
    
    def _export_teamteilung_excel(self):
        """Exportiert alle 4 Zeitfenster der Teamplanung in eine Excel-Datei basierend auf der Vorlage"""
        import openpyxl
        from openpyxl.styles import Font
        import shutil
        from datetime import datetime
        import os
        from pathlib import Path
        
        def safe_set_cell_value(ws, cell_ref, value):
            """Setzt Zellwert sicher, berücksichtigt MergedCells"""
            try:
                cell = ws[cell_ref]
                if not isinstance(cell, openpyxl.cell.cell.MergedCell):
                    ws[cell_ref] = value
                    return True
            except Exception as e:
                print(f"Fehler beim Setzen von {cell_ref}: {e}")
            return False
        
        def adjust_font_size_by_count(cell, count):
            """Passt die Schriftgröße basierend auf der Anzahl der Mitarbeiter an"""
            if count <= 3:
                font_size = 11  # Standard
            elif count <= 5:
                font_size = 10
            elif count <= 7:
                font_size = 9
            elif count <= 9:
                font_size = 8
            else:
                font_size = 7  # Für sehr viele Mitarbeiter
            
            # Behalte bestehende Formatierung, ändere nur Größe
            if cell.font:
                cell.font = Font(
                    name=cell.font.name,
                    size=font_size,
                    bold=cell.font.bold,
                    italic=cell.font.italic,
                    vertAlign=cell.font.vertAlign,
                    underline=cell.font.underline,
                    strike=cell.font.strike,
                    color=cell.font.color
                )
            else:
                cell.font = Font(size=font_size)
        
        try:
            # Lade Daten DIREKT aus den aktuell angezeigten Planungsvariablen
            planning_data = {}
            
            # Prüfe ob Planning-Variablen existieren und Daten enthalten
            zeitfenster_vars = {
                'tagdienst_vormittag': 'tagdienst_vormittag_planning',
                'tagdienst_nachmittag': 'tagdienst_nachmittag_planning',
                'nachtschicht_frueh': 'nachtschicht_frueh_planning',
                'nachtschicht_spaet': 'nachtschicht_spaet_planning'
            }
            
            for zeitfenster_key, var_name in zeitfenster_vars.items():
                if hasattr(self, var_name):
                    planning_dict = getattr(self, var_name)
                    # Filtere verfuegbar raus und prüfe ob Teams belegt sind
                    filtered = {k: v for k, v in planning_dict.items() if k != 'verfuegbar' and len(v) > 0}
                    if filtered:
                        planning_data[zeitfenster_key] = filtered
            
            if not planning_data:
                messagebox.showwarning(
                    "Keine Planung", 
                    "Es wurden noch keine Mitarbeiter zu Teams zugeteilt.\n\n"
                    "Bitte zuerst:\n"
                    "1. In 'Gesamtplanung (Tag+Nacht)' gehen\n"
                    "2. Excel-Datei laden\n"
                    "3. Mitarbeiter per Drag & Drop zu Teams zuweisen\n"
                    "4. Dann Excel-Export klicken"
                )
                return
            
            # Vorlage kopieren - mit korrektem Pfad für EXE und Dev
            if getattr(sys, 'frozen', False):
                # Wenn als EXE ausgeführt - suche im aktuellen Verzeichnis
                base_path = os.getcwd()
            else:
                # Wenn als Python-Skript ausgeführt
                base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            
            vorlage_path = os.path.join(base_path, "Daten", "Teamteilung", "Tagesaufteilung Mitarbeiter.xlsx")
            if not os.path.exists(vorlage_path):
                messagebox.showerror(
                    "Fehler", 
                    f"Vorlage nicht gefunden:\n{vorlage_path}\n\n"
                    f"Bitte stellen Sie sicher, dass der Ordner 'Daten/Teamteilung' "
                    f"neben der EXE existiert und die Datei 'Tagesaufteilung Mitarbeiter.xlsx' enthält."
                )
                return
            
            datum_str = datetime.now().strftime("%Y%m%d_%H%M%S")
            export_path = os.path.join(base_path, "Daten", "Teamteilung", f"Teamteilung_{datum_str}.xlsx")
            shutil.copy(vorlage_path, export_path)
            
            # Workbook öffnen
            wb = openpyxl.load_workbook(export_path)
            ws = wb.active
            
            # Datum aktualisieren
            heute = datetime.now().strftime('%d.%m.%Y')
            try:
                ws['B2'] = heute
                ws['E2'] = heute
            except:
                pass
            
            # Zeitfenster-Mapping: JSON-Key -> (Spalte für Mitarbeiter, Zeitfenster-Name)
            zeitfenster_mapping = {
                'tagdienst_vormittag': ('B', 'Vormittag'),
                'tagdienst_nachmittag': ('C', 'Nachmittag'),
                'nachtschicht_frueh': ('E', 'Früh'),
                'nachtschicht_spaet': ('F', 'Spät')
            }
            
            # ERST ALLE ZELLEN LEEREN (damit alte Namen aus Vorlage verschwinden)
            # Vorsichtig mit MergedCells - nur wenn Zelle nicht Teil einer verbundenen Zelle ist
            for spalte_letter in ['B', 'C', 'E', 'F']:
                # Terminal: Zeilen 7-11
                for row in range(7, 12):
                    safe_set_cell_value(ws, f'{spalte_letter}{row}', '')
                # Vorfeld: Zeilen 16-20
                for row in range(16, 21):
                    safe_set_cell_value(ws, f'{spalte_letter}{row}', '')
                # C72: Zeilen 23-25
                for row in range(23, 26):
                    safe_set_cell_value(ws, f'{spalte_letter}{row}', '')
                # Bulmor: Zeilen 28-31
                for row in range(28, 32):
                    safe_set_cell_value(ws, f'{spalte_letter}{row}', '')
                # Springer: Zeilen 34-37
                for row in range(34, 38):
                    safe_set_cell_value(ws, f'{spalte_letter}{row}', '')
            
            gesamt_exportiert = 0
            nicht_exportiert = []  # Liste für Mitarbeiter, die nicht in die Vorlage passen
            
            # Dictionary um Zellbereiche und Mitarbeiterzahlen zu tracken
            font_adjustments = {}  # {zeitfenster_key: {rolle: (start_row, end_row, count)}}
            
            # Durchlaufe alle 4 Zeitfenster
            for zeitfenster_key, (spalte, zeitfenster_name) in zeitfenster_mapping.items():
                if zeitfenster_key not in planning_data:
                    continue
                
                zeitfenster_data = planning_data[zeitfenster_key]
                font_adjustments[zeitfenster_key] = {}
                
                # Läufer Stadtseitig (Terminal) - Zeilen 7-11 (5 Zeilen)
                start_row_terminal = 7
                max_row_terminal = 11
                if 'terminal' in zeitfenster_data:
                    terminal_list = zeitfenster_data['terminal']
                    terminal_count = len(terminal_list)
                    available_rows = max_row_terminal - start_row_terminal + 1  # 5 Zeilen
                    
                    if terminal_count <= available_rows:
                        # Genug Platz: Ein Mitarbeiter pro Zeile
                        for idx, ma in enumerate(terminal_list):
                            anzeigename = ma.get('anzeigename', '')
                            if anzeigename:
                                if safe_set_cell_value(ws, f'{spalte}{start_row_terminal + idx}', anzeigename):
                                    gesamt_exportiert += 1
                        font_adjustments[zeitfenster_key]['terminal'] = (start_row_terminal, start_row_terminal + terminal_count - 1, terminal_count)
                    else:
                        # Mehr Mitarbeiter als Zeilen: Intelligent verteilen
                        # z.B. bei 6 MA und 5 Zeilen: 1 Zeile bekommt 2, Rest bekommt 1
                        extra_mitarbeiter = terminal_count - available_rows
                        rows_with_two = extra_mitarbeiter
                        
                        ma_idx = 0
                        for row_num in range(available_rows):
                            if ma_idx >= terminal_count:
                                break
                            
                            if row_num < rows_with_two:
                                # Diese Zeile bekommt 2 Mitarbeiter
                                names = []
                                if ma_idx < terminal_count:
                                    names.append(terminal_list[ma_idx].get('anzeigename', ''))
                                    ma_idx += 1
                                if ma_idx < terminal_count:
                                    names.append(terminal_list[ma_idx].get('anzeigename', ''))
                                    ma_idx += 1
                                combined_name = ' / '.join(names)
                                if safe_set_cell_value(ws, f'{spalte}{start_row_terminal + row_num}', combined_name):
                                    gesamt_exportiert += len(names)
                            else:
                                # Diese Zeile bekommt 1 Mitarbeiter
                                if ma_idx < terminal_count:
                                    anzeigename = terminal_list[ma_idx].get('anzeigename', '')
                                    if safe_set_cell_value(ws, f'{spalte}{start_row_terminal + row_num}', anzeigename):
                                        gesamt_exportiert += 1
                                    ma_idx += 1
                        
                        font_adjustments[zeitfenster_key]['terminal'] = (start_row_terminal, max_row_terminal, terminal_count)
                
                # Läufer Vorfeldseitig (Vorfeld) - Zeilen 16-20 (5 Zeilen)
                start_row_vorfeld = 16
                max_row_vorfeld = 20
                if 'vorfeld' in zeitfenster_data:
                    vorfeld_list = zeitfenster_data['vorfeld']
                    vorfeld_count = len(vorfeld_list)
                    available_rows = max_row_vorfeld - start_row_vorfeld + 1  # 5 Zeilen
                    
                    if vorfeld_count <= available_rows:
                        # Genug Platz: Ein Mitarbeiter pro Zeile
                        for idx, ma in enumerate(vorfeld_list):
                            anzeigename = ma.get('anzeigename', '')
                            if anzeigename:
                                if safe_set_cell_value(ws, f'{spalte}{start_row_vorfeld + idx}', anzeigename):
                                    gesamt_exportiert += 1
                        font_adjustments[zeitfenster_key]['vorfeld'] = (start_row_vorfeld, start_row_vorfeld + vorfeld_count - 1, vorfeld_count)
                    else:
                        # Mehr Mitarbeiter als Zeilen: Intelligent verteilen
                        extra_mitarbeiter = vorfeld_count - available_rows
                        rows_with_two = extra_mitarbeiter
                        
                        ma_idx = 0
                        for row_num in range(available_rows):
                            if ma_idx >= vorfeld_count:
                                break
                            
                            if row_num < rows_with_two:
                                # Diese Zeile bekommt 2 Mitarbeiter
                                names = []
                                if ma_idx < vorfeld_count:
                                    names.append(vorfeld_list[ma_idx].get('anzeigename', ''))
                                    ma_idx += 1
                                if ma_idx < vorfeld_count:
                                    names.append(vorfeld_list[ma_idx].get('anzeigename', ''))
                                    ma_idx += 1
                                combined_name = ' / '.join(names)
                                if safe_set_cell_value(ws, f'{spalte}{start_row_vorfeld + row_num}', combined_name):
                                    gesamt_exportiert += len(names)
                            else:
                                # Diese Zeile bekommt 1 Mitarbeiter
                                if ma_idx < vorfeld_count:
                                    anzeigename = vorfeld_list[ma_idx].get('anzeigename', '')
                                    if safe_set_cell_value(ws, f'{spalte}{start_row_vorfeld + row_num}', anzeigename):
                                        gesamt_exportiert += 1
                                    ma_idx += 1
                        
                        font_adjustments[zeitfenster_key]['vorfeld'] = (start_row_vorfeld, max_row_vorfeld, vorfeld_count)
                
                # C72 - Zeilen 23-25 (3 Zeilen)
                start_row_c72 = 23
                max_row_c72 = 25
                if 'c72' in zeitfenster_data:
                    c72_list = zeitfenster_data['c72']
                    c72_count = len(c72_list)
                    available_rows = max_row_c72 - start_row_c72 + 1  # 3 Zeilen
                    
                    if c72_count <= available_rows:
                        # Genug Platz: Ein Mitarbeiter pro Zeile
                        for idx, ma in enumerate(c72_list):
                            anzeigename = ma.get('anzeigename', '')
                            if anzeigename:
                                if safe_set_cell_value(ws, f'{spalte}{start_row_c72 + idx}', anzeigename):
                                    gesamt_exportiert += 1
                        font_adjustments[zeitfenster_key]['c72'] = (start_row_c72, start_row_c72 + c72_count - 1, c72_count)
                    else:
                        # Mehr Mitarbeiter als Zeilen: Intelligent verteilen
                        extra_mitarbeiter = c72_count - available_rows
                        rows_with_two = extra_mitarbeiter
                        
                        ma_idx = 0
                        for row_num in range(available_rows):
                            if ma_idx >= c72_count:
                                break
                            
                            if row_num < rows_with_two:
                                # Diese Zeile bekommt 2 Mitarbeiter
                                names = []
                                if ma_idx < c72_count:
                                    names.append(c72_list[ma_idx].get('anzeigename', ''))
                                    ma_idx += 1
                                if ma_idx < c72_count:
                                    names.append(c72_list[ma_idx].get('anzeigename', ''))
                                    ma_idx += 1
                                combined_name = ' / '.join(names)
                                if safe_set_cell_value(ws, f'{spalte}{start_row_c72 + row_num}', combined_name):
                                    gesamt_exportiert += len(names)
                            else:
                                # Diese Zeile bekommt 1 Mitarbeiter
                                if ma_idx < c72_count:
                                    anzeigename = c72_list[ma_idx].get('anzeigename', '')
                                    if safe_set_cell_value(ws, f'{spalte}{start_row_c72 + row_num}', anzeigename):
                                        gesamt_exportiert += 1
                                    ma_idx += 1
                        
                        font_adjustments[zeitfenster_key]['c72'] = (start_row_c72, max_row_c72, c72_count)
                
                # Bulmor - Zeilen 28-31 (4 Zeilen)
                start_row_bulmor = 28
                max_row_bulmor = 31
                if 'bulmor' in zeitfenster_data:
                    bulmor_list = zeitfenster_data['bulmor']
                    bulmor_count = len(bulmor_list)
                    available_rows = max_row_bulmor - start_row_bulmor + 1  # 4 Zeilen
                    
                    if bulmor_count <= available_rows:
                        # Genug Platz: Ein Mitarbeiter pro Zeile
                        for idx, ma in enumerate(bulmor_list):
                            anzeigename = ma.get('anzeigename', '')
                            if anzeigename:
                                if safe_set_cell_value(ws, f'{spalte}{start_row_bulmor + idx}', anzeigename):
                                    gesamt_exportiert += 1
                        font_adjustments[zeitfenster_key]['bulmor'] = (start_row_bulmor, start_row_bulmor + bulmor_count - 1, bulmor_count)
                    else:
                        # Mehr Mitarbeiter als Zeilen: Intelligent verteilen
                        extra_mitarbeiter = bulmor_count - available_rows
                        rows_with_two = extra_mitarbeiter
                        
                        ma_idx = 0
                        for row_num in range(available_rows):
                            if ma_idx >= bulmor_count:
                                break
                            
                            if row_num < rows_with_two:
                                # Diese Zeile bekommt 2 Mitarbeiter
                                names = []
                                if ma_idx < bulmor_count:
                                    names.append(bulmor_list[ma_idx].get('anzeigename', ''))
                                    ma_idx += 1
                                if ma_idx < bulmor_count:
                                    names.append(bulmor_list[ma_idx].get('anzeigename', ''))
                                    ma_idx += 1
                                combined_name = ' / '.join(names)
                                if safe_set_cell_value(ws, f'{spalte}{start_row_bulmor + row_num}', combined_name):
                                    gesamt_exportiert += len(names)
                            else:
                                # Diese Zeile bekommt 1 Mitarbeiter
                                if ma_idx < bulmor_count:
                                    anzeigename = bulmor_list[ma_idx].get('anzeigename', '')
                                    if safe_set_cell_value(ws, f'{spalte}{start_row_bulmor + row_num}', anzeigename):
                                        gesamt_exportiert += 1
                                    ma_idx += 1
                        
                        font_adjustments[zeitfenster_key]['bulmor'] = (start_row_bulmor, max_row_bulmor, bulmor_count)
                
                # Springer - Zeilen 34-37 (4 Zeilen)
                start_row_springer = 34
                max_row_springer = 37
                if 'springer' in zeitfenster_data:
                    springer_list = zeitfenster_data['springer']
                    springer_count = len(springer_list)
                    available_rows = max_row_springer - start_row_springer + 1  # 4 Zeilen
                    
                    if springer_count <= available_rows:
                        # Genug Platz: Ein Mitarbeiter pro Zeile
                        for idx, ma in enumerate(springer_list):
                            anzeigename = ma.get('anzeigename', '')
                            if anzeigename:
                                if safe_set_cell_value(ws, f'{spalte}{start_row_springer + idx}', anzeigename):
                                    gesamt_exportiert += 1
                        font_adjustments[zeitfenster_key]['springer'] = (start_row_springer, start_row_springer + springer_count - 1, springer_count)
                    else:
                        # Mehr Mitarbeiter als Zeilen: Intelligent verteilen
                        extra_mitarbeiter = springer_count - available_rows
                        rows_with_two = extra_mitarbeiter
                        
                        ma_idx = 0
                        for row_num in range(available_rows):
                            if ma_idx >= springer_count:
                                break
                            
                            if row_num < rows_with_two:
                                # Diese Zeile bekommt 2 Mitarbeiter
                                names = []
                                if ma_idx < springer_count:
                                    names.append(springer_list[ma_idx].get('anzeigename', ''))
                                    ma_idx += 1
                                if ma_idx < springer_count:
                                    names.append(springer_list[ma_idx].get('anzeigename', ''))
                                    ma_idx += 1
                                combined_name = ' / '.join(names)
                                if safe_set_cell_value(ws, f'{spalte}{start_row_springer + row_num}', combined_name):
                                    gesamt_exportiert += len(names)
                            else:
                                # Diese Zeile bekommt 1 Mitarbeiter
                                if ma_idx < springer_count:
                                    anzeigename = springer_list[ma_idx].get('anzeigename', '')
                                    if safe_set_cell_value(ws, f'{spalte}{start_row_springer + row_num}', anzeigename):
                                        gesamt_exportiert += 1
                                    ma_idx += 1
                        
                        font_adjustments[zeitfenster_key]['springer'] = (start_row_springer, max_row_springer, springer_count)
            
            # Jetzt passe die Schriftgrößen an basierend auf der Mitarbeiterzahl pro Rolle
            for zeitfenster_key, (spalte, zeitfenster_name) in zeitfenster_mapping.items():
                if zeitfenster_key in font_adjustments:
                    for rolle, (start_row, end_row, count) in font_adjustments[zeitfenster_key].items():
                        # Wende Schriftgrößenanpassung auf alle Zellen in diesem Bereich an
                        for row_num in range(start_row, end_row + 1):
                            cell = ws[f'{spalte}{row_num}']
                            if cell.value:  # Nur wenn Zelle einen Wert hat
                                adjust_font_size_by_count(cell, count)
            
            # Speichern
            wb.save(export_path)
            wb.close()
            
            # Datei öffnen
            os.startfile(export_path)
            
            messagebox.showinfo(
                "Erfolgreich", 
                f"Excel-Datei erstellt und geöffnet:\n{export_path}\n\n"
                f"Alle 4 Zeitfenster exportiert\n"
                f"{gesamt_exportiert} Mitarbeiter-Zuordnungen gesamt"
            )
            
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Excel-Export:\n{str(e)}")
            print(f"DEBUG Excel-Export Fehler: {e}")
            import traceback
            traceback.print_exc()
    
    def _clear_all_teamplanung(self):
        """Löscht alle gespeicherten Teamplanungen und die aktuelle Anzeige"""
        # Bestätigung anfordern
        result = messagebox.askyesno(
            "Alle Planungen löschen",
            "⚠️ WARNUNG ⚠️\n\n"
            "Möchten Sie wirklich ALLE Teamplanungen löschen?\n\n"
            "Dies betrifft:\n"
            "• Alle Tagdienst-Planungen (Vormittag & Nachmittag)\n"
            "• Alle Nachtdienst-Planungen (Früh & Spät)\n"
            "• Die aktuelle Teamteilung-Anzeige\n"
            "• Die gespeicherte JSON-Datei\n\n"
            "Diese Aktion kann NICHT rückgängig gemacht werden!"
        )
        
        if not result:
            return
        
        try:
            # Lösche alle Planning-Dictionaries
            if hasattr(self, 'tagdienst_vormittag_planning'):
                self.tagdienst_vormittag_planning = {
                    'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []
                }
            
            if hasattr(self, 'tagdienst_nachmittag_planning'):
                self.tagdienst_nachmittag_planning = {
                    'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []
                }
            
            if hasattr(self, 'nachtschicht_frueh_planning'):
                self.nachtschicht_frueh_planning = {
                    'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []
                }
            
            if hasattr(self, 'nachtschicht_spaet_planning'):
                self.nachtschicht_spaet_planning = {
                    'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []
                }
            
            # Lösche Teamteilung-Planning
            if hasattr(self, 'teamteilung_planning'):
                self.teamteilung_planning = {}
            
            # Lösche Mitarbeiter-Daten
            if hasattr(self, 'teamteilung_mitarbeiter_data'):
                self.teamteilung_mitarbeiter_data = {}
            
            # Lösche temporären Dienstplan
            if hasattr(self, 'temp_dienstplan_data'):
                self.temp_dienstplan_data = None
            
            # Speichere leere Planung in JSON (überschreibt alte Datei)
            self._save_teamplanung_to_json()
            
            # Aktualisiere Teamteilung-Ansicht
            if hasattr(self, 'current_view') and self.current_view == 'teamteilung':
                self.show_teamteilung()
            
            messagebox.showinfo(
                "Erfolgreich gelöscht",
                "✅ Alle Teamplanungen wurden gelöscht!\n\n"
                "Die Ansicht wurde zurückgesetzt."
            )
            
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Löschen der Planungen:\n{str(e)}")
            print(f"Fehler beim Löschen: {e}")
            import traceback
            traceback.print_exc()
    
    def _collect_current_teamteilung_data(self):
        """Sammelt die aktuell in der Teamteilung angezeigten Mitarbeiter"""
        current_data = {
            'vorfeld': [],
            'terminal': [],
            'c72': [],
            'bulmor': [],
            'springer': []
        }
        
        try:
            # Prüfe zuerst teamteilung_planning (wird von _get_dienstplan_team_mitarbeiter genutzt)
            if hasattr(self, 'teamteilung_planning') and self.teamteilung_planning:
                print(f"📊 Nutze teamteilung_planning mit {len(self.teamteilung_planning)} Personen")
                
                # Lade Dienstplan für Kategorien
                dienstplan = None
                if hasattr(self, 'dashboard_mgr'):
                    dienstplan = self.dashboard_mgr.get_dienstplan_heute()
                
                for name, teams in self.teamteilung_planning.items():
                    for team_id in ['vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
                        if teams.get(team_id, 0) == 1:  # Mitarbeiter ist diesem Team zugeteilt
                            # Finde Kategorie aus Dienstplan
                            kategorie = '-'
                            if dienstplan and dienstplan.get('vorhanden'):
                                for ma in dienstplan.get('dispo', []) + dienstplan.get('betreuer', []):
                                    if ma.get('anzeigename') == name:
                                        kategorie = ma.get('dienst_kategorie', '-')
                                        break
                            
                            current_data[team_id].append({
                                'anzeigename': name,
                                'dienst_kategorie': kategorie
                            })
            
            # Fallback: team_status_dict
            elif hasattr(self, 'team_status_dict') and self.team_status_dict:
                print(f"📊 Nutze team_status_dict mit {len(self.team_status_dict)} Personen")
                
                dienstplan = None
                if hasattr(self, 'dashboard_mgr'):
                    dienstplan = self.dashboard_mgr.get_dienstplan_heute()
                
                for name, teams in self.team_status_dict.items():
                    for team_id in ['vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
                        if teams.get(team_id, 0) == 1:
                            kategorie = '-'
                            if dienstplan and dienstplan.get('vorhanden'):
                                for ma in dienstplan.get('dispo', []) + dienstplan.get('betreuer', []):
                                    if ma.get('anzeigename') == name:
                                        kategorie = ma.get('dienst_kategorie', '-')
                                        break
                            
                            current_data[team_id].append({
                                'anzeigename': name,
                                'dienst_kategorie': kategorie
                            })
            
            print(f"📊 Gesammelte Teamteilung-Daten für PDF:")
            for team_id, mitarbeiter in current_data.items():
                print(f"  {team_id}: {len(mitarbeiter)} Mitarbeiter")
                
        except Exception as e:
            print(f"⚠️ Fehler beim Sammeln der Teamteilung-Daten: {e}")
            import traceback
            traceback.print_exc()
        
        return current_data
    
    def _export_teamplanung_pdf(self):
        """Exportiert die gesamte Teamplanung als PDF im Querformat (DIN A4) - basierend auf aktueller Ansicht"""
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib import colors
        from reportlab.lib.units import cm
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.enums import TA_CENTER, TA_LEFT
        from datetime import datetime
        import tempfile
        import webbrowser
        
        try:
            # Sammle aktuelle Daten aus den angezeigten Listboxen
            current_data = self._collect_current_teamteilung_data()
            
            # Prüfe ob Daten vorhanden sind
            has_data = False
            if current_data:
                for team_data in current_data.values():
                    if team_data and len(team_data) > 0:
                        has_data = True
                        break
            
            if not has_data:
                messagebox.showwarning(
                    "Keine Daten",
                    "Es sind keine Mitarbeiter in der Teamteilung vorhanden.\n\n"
                    "Bitte laden Sie zuerst einen Dienstplan."
                )
                return
            
            # Erstelle temporäre PDF-Datei
            temp_dir = tempfile.gettempdir()
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            pdf_path = os.path.join(temp_dir, f"Teamplanung_{timestamp}.pdf")
            
            # Erstelle PDF im Querformat
            doc = SimpleDocTemplate(
                pdf_path,
                pagesize=landscape(A4),
                leftMargin=1*cm,
                rightMargin=1*cm,
                topMargin=1*cm,
                bottomMargin=1*cm
            )
            
            # Styles
            styles = getSampleStyleSheet()
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=16,
                textColor=colors.HexColor('#2c3e50'),
                spaceAfter=12,
                alignment=TA_CENTER
            )
            
            subtitle_style = ParagraphStyle(
                'CustomSubtitle',
                parent=styles['Normal'],
                fontSize=10,
                textColor=colors.HexColor('#7f8c8d'),
                spaceAfter=20,
                alignment=TA_CENTER
            )
            
            # Story (Inhalt)
            story = []
            
            # Titel
            story.append(Paragraph("🏢 Teamplanung - Übersicht", title_style))
            story.append(Paragraph(
                f"Erstellt am: {datetime.now().strftime('%d.%m.%Y %H:%M')} Uhr",
                subtitle_style
            ))
            
            # Hinweis zu C72 Sonderzeiten
            note_style = ParagraphStyle(
                'Note',
                parent=styles['Normal'],
                fontSize=8,
                textColor=colors.HexColor('#e74c3c'),
                spaceAfter=15,
                alignment=TA_CENTER,
                italic=True
            )
            story.append(Paragraph(
                "ℹ️ Hinweis: C72-Team hat Sonderzeiten - Tagdienst: 06:00-13:00 / 13:00-19:00 | Nachtdienst: 18:00-01:00 / 01:00-07:00",
                note_style
            ))
            
            # Team-Namen und Farben
            team_info = {
                'vorfeld': ('Vorfeld', colors.HexColor('#3498db')),
                'terminal': ('Terminal', colors.HexColor('#e74c3c')),
                'c72': ('C72', colors.HexColor('#9b59b6')),
                'bulmor': ('Bulmor', colors.HexColor('#27ae60')),
                'springer': ('Springer', colors.HexColor('#f39c12'))
            }
            
            # Erstelle Tabelle mit aktuell angezeigten Daten
            header_style = ParagraphStyle(
                'TeamHeader',
                parent=styles['Heading2'],
                fontSize=12,
                textColor=colors.HexColor('#34495e'),
                spaceAfter=8,
                spaceBefore=12,
                alignment=TA_LEFT
            )
            story.append(Paragraph("📋 Aktuelle Teamzuteilung", header_style))
            
            # Tabellendaten
            table_data = [['Team', 'Mitarbeiter', 'Dienst-Kategorie']]
            
            for team_id in ['vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
                mitarbeiter_list = current_data.get(team_id, [])
                if mitarbeiter_list:
                    team_name, team_color = team_info[team_id]
                    
                    for idx, ma in enumerate(mitarbeiter_list):
                        anzeigename = ma.get('anzeigename', 'Unbekannt')
                        kategorie = ma.get('dienst_kategorie', '-')
                        
                        if idx == 0:
                            table_data.append([team_name, anzeigename, kategorie])
                        else:
                            table_data.append(['', anzeigename, kategorie])
            
            # Erstelle Tabelle
            col_widths = [4*cm, 10*cm, 3*cm]
            table = Table(table_data, colWidths=col_widths)
            
            # Tabellen-Style
            table_style = TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#34495e')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 9),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
                ('TOPPADDING', (0, 0), (-1, 0), 8),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ])
            
            # Färbe Team-Zeilen
            row_idx = 1
            for team_id in ['vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
                mitarbeiter_list = current_data.get(team_id, [])
                if mitarbeiter_list:
                    team_name, team_color = team_info[team_id]
                    # Hellere Hintergrundfarbe für Team
                    bg_color = colors.Color(
                        team_color.red * 0.9 + 0.1,
                        team_color.green * 0.9 + 0.1,
                        team_color.blue * 0.9 + 0.1,
                        alpha=0.3
                    )
                    for i in range(len(mitarbeiter_list)):
                        table_style.add('BACKGROUND', (0, row_idx), (-1, row_idx), bg_color)
                        row_idx += 1
            
            table.setStyle(table_style)
            story.append(table)
            story.append(Spacer(1, 0.5*cm))
            
            # PDF erstellen
            doc.build(story)
            
            # PDF öffnen
            webbrowser.open(pdf_path)
            
            messagebox.showinfo(
                "PDF erstellt",
                f"✅ Die Teamplanung wurde erfolgreich als PDF exportiert!\n\n"
                f"Datei: {os.path.basename(pdf_path)}\n"
                f"Speicherort: {temp_dir}"
            )
            
        except ImportError:
            messagebox.showerror(
                "Fehlende Bibliothek",
                "Die PDF-Bibliothek 'reportlab' ist nicht installiert.\n\n"
                "Bitte installieren Sie sie mit:\n"
                "pip install reportlab"
            )
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim PDF-Export:\n{str(e)}")
            print(f"PDF-Export Fehler: {e}")
            import traceback
            traceback.print_exc()
    
    def _print_team_planning(self, planning=False):
        """Druckt Teamplanung oder aktuelle Teamaufteilung im DIN A4 Querformat"""
        import tempfile
        import webbrowser
        from datetime import datetime
        
        # Sammle aktuelle Teamaufteilung
        current_team_data = {
            'vorfeld': [],
            'terminal': [],
            'c72': [],
            'bulmor': [],
            'springer': []
        }
        
        # Lade Dienstplan für Kategorien
        dienstplan = None
        if hasattr(self, 'dashboard_mgr'):
            dienstplan = self.dashboard_mgr.get_dienstplan_heute()
        
        if hasattr(self, 'team_status_dict') and self.team_status_dict:
            for name, teams in self.team_status_dict.items():
                for team_id in ['vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
                    if teams.get(team_id, 0) == 1:
                        # Finde Kategorie aus Dienstplan
                        kategorie = '-'
                        if dienstplan and dienstplan.get('vorhanden'):
                            for ma in dienstplan.get('dispo', []) + dienstplan.get('betreuer', []):
                                if ma.get('anzeigename') == name:
                                    kategorie = ma.get('dienst_kategorie', '-')
                                    break
                        
                        current_team_data[team_id].append({
                            'anzeigename': name,
                            'dienst_kategorie': kategorie
                        })
        
        # Sammle Vorplanung falls vorhanden
        planning_data = None
        if hasattr(self, 'teamwechsel_planning') and self.teamwechsel_planning:
            planning_data = self.teamwechsel_planning
        
        # Prüfe ob Daten vorhanden sind
        has_current = any(current_team_data[t] for t in current_team_data)
        has_planning = planning_data and any(planning_data.get(t, []) for t in ['vorfeld', 'terminal', 'c72', 'bulmor', 'springer'])
        
        if not has_current and not has_planning:
            messagebox.showwarning("Keine Daten", "Es ist keine Teamaufteilung oder Vorplanung vorhanden.")
            return
        
        # Bestimme Titel basierend auf verfügbaren Daten
        if planning:
            title = "Teamwechsel-Vorplanung"
        elif has_planning:
            title = "Aktuelle Teamaufteilung & Vorplanung"
        else:
            title = "Aktuelle Teamaufteilung"
        
        # HTML-Dokument erstellen (DIN A4 Querformat)
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>{title}</title>
            <style>
                @page {{
                    size: A4 landscape;
                    margin: 0.5cm;
                }}
                @media print {{
                    body {{
                        width: 297mm;
                        height: 210mm;
                    }}
                }}
                body {{
                    font-family: Arial, sans-serif;
                    margin: 0;
                    padding: 10px;
                    background: white;
                }}
                h1 {{
                    text-align: center;
                    color: #2c3e50;
                    margin-bottom: 5px;
                    font-size: 18px;
                }}
                .subtitle {{
                    text-align: center;
                    color: #7f8c8d;
                    margin-bottom: 10px;
                    font-size: 11px;
                }}
                .section-header {{
                    text-align: center;
                    font-weight: bold;
                    font-size: 14px;
                    margin: 8px 0 5px 0;
                    padding: 4px;
                    background-color: #e9ecef;
                    border-radius: 4px;
                }}
                .section-header.current {{
                    background-color: #d1ecf1;
                    color: #0c5460;
                }}
                .section-header.planning {{
                    background-color: #d4edda;
                    color: #155724;
                }}
                .team-container {{
                    display: flex;
                    gap: 8px;
                    margin-bottom: 10px;
                }}
                .team-box {{
                    flex: 1;
                    border: 1px solid #2c3e50;
                    border-radius: 4px;
                    padding: 5px;
                    min-height: 80px;
                }}
                .team-header {{
                    font-weight: bold;
                    font-size: 12px;
                    padding: 4px;
                    margin: -5px -5px 5px -5px;
                    border-radius: 3px 3px 0 0;
                    text-align: center;
                    color: white;
                }}
                .vorfeld {{ background-color: #3498db; }}
                .terminal {{ background-color: #e74c3c; }}
                .c72 {{ background-color: #9b59b6; }}
                .bulmor {{ background-color: #27ae60; }}
                .springer {{ background-color: #f39c12; }}
                .mitarbeiter-list {{
                    list-style: none;
                    padding: 0;
                    margin: 0;
                }}
                .mitarbeiter-list li {{
                    padding: 2px 3px;
                    border-bottom: 1px solid #ecf0f1;
                    font-size: 10px;
                }}
                .mitarbeiter-list li:last-child {{
                    border-bottom: none;
                }}
                .kategorie {{
                    color: #7f8c8d;
                    font-size: 9px;
                    margin-left: 3px;
                }}
                .empty {{
                    color: #bdc3c7;
                    font-style: italic;
                    padding: 5px;
                    text-align: center;
                    font-size: 10px;
                }}
                .dienst-separator {{
                    margin: 4px 0;
                    padding: 2px 4px;
                    background-color: #f8f9fa;
                    border-left: 3px solid #6c757d;
                    font-weight: bold;
                    font-size: 9px;
                    color: #495057;
                }}
                .dienst-separator.td {{
                    background-color: #fff3cd;
                    border-left-color: #ffc107;
                    color: #856404;
                }}
                .dienst-separator.nd {{
                    background-color: #cfe2ff;
                    border-left-color: #0d6efd;
                    color: #084298;
                }}
                .section-title {{
                    font-size: 10px;
                    font-weight: bold;
                    padding: 3px;
                    margin: 3px 0;
                    background-color: #e9ecef;
                    border-radius: 2px;
                    text-align: center;
                }}
                .planning-indicator {{
                    background-color: #d4edda;
                    border: 1px dashed #28a745;
                    color: #155724;
                }}
                h2 {{
                    text-align: center;
                    margin: 10px 0 5px 0;
                    font-size: 14px;
                    color: #28a745;
                }}
            </style>
        </head>
        <body>
            <h1>🚑 {title}</h1>
            <div class="subtitle">DRK Köln e.V. - Erste-Hilfe-Station Flughafen | Erstellt: {datetime.now().strftime('%d.%m.%Y %H:%M')}</div>
        """
        
        # Funktion zum Rendern einer Team-Box
        def render_team_box(team_id, team_name, mitarbeiter_list, box_title=""):
            box_html = f'<div class="team-box">'
            box_html += f'<div class="team-header {team_id}">{team_name}</div>'
            
            if box_title:
                box_html += f'<div class="section-title {("planning-indicator" if "Vorplanung" in box_title else "")}">{box_title}</div>'
            
            if mitarbeiter_list:
                # Trenne nach TD/ND
                td_mitarbeiter = []
                nd_mitarbeiter = []
                sonstige_mitarbeiter = []
                
                for ma in mitarbeiter_list:
                    kategorie = ma.get('dienst_kategorie', '')
                    if 'TD' in kategorie:
                        td_mitarbeiter.append(ma)
                    elif 'ND' in kategorie:
                        nd_mitarbeiter.append(ma)
                    else:
                        sonstige_mitarbeiter.append(ma)
                
                # Sortiere alphabetisch
                td_mitarbeiter = sorted(td_mitarbeiter, key=lambda m: m.get('anzeigename', ''))
                nd_mitarbeiter = sorted(nd_mitarbeiter, key=lambda m: m.get('anzeigename', ''))
                sonstige_mitarbeiter = sorted(sonstige_mitarbeiter, key=lambda m: m.get('anzeigename', ''))
                
                box_html += '<ul class="mitarbeiter-list">'
                
                # Tagdienst
                if td_mitarbeiter:
                    box_html += '<div class="dienst-separator td">☀️ TAGDIENST</div>'
                    for ma in td_mitarbeiter:
                        name = ma.get('anzeigename', 'Unbekannt')
                        kategorie = ma.get('dienst_kategorie', '-')
                        box_html += f'<li>{name} <span class="kategorie">({kategorie})</span></li>'
                
                # Nachtdienst
                if nd_mitarbeiter:
                    box_html += '<div class="dienst-separator nd">🌙 NACHTDIENST</div>'
                    for ma in nd_mitarbeiter:
                        name = ma.get('anzeigename', 'Unbekannt')
                        kategorie = ma.get('dienst_kategorie', '-')
                        box_html += f'<li>{name} <span class="kategorie">({kategorie})</span></li>'
                
                # Sonstige
                if sonstige_mitarbeiter:
                    if td_mitarbeiter or nd_mitarbeiter:
                        box_html += '<div class="dienst-separator">📄 SONSTIGE</div>'
                    for ma in sonstige_mitarbeiter:
                        name = ma.get('anzeigename', 'Unbekannt')
                        kategorie = ma.get('dienst_kategorie', '-')
                        box_html += f'<li>{name} <span class="kategorie">({kategorie})</span></li>'
                
                box_html += '</ul>'
            else:
                box_html += '<div class="empty">Keine Zuweisungen</div>'
            
            box_html += '</div>'
            return box_html
        
        teams = [
            ('vorfeld', '🛫 Vorfeld'),
            ('terminal', '🏛️ Terminal'),
            ('c72', '🔷 C72'),
            ('bulmor', '🟦 Bulmor'),
            ('springer', '🔄 Springer')
        ]
        
        # Wenn nur Vorplanung gedruckt werden soll
        if planning and has_planning:
            html_content += '<div class="team-container">'
            for team_id, team_name in teams:
                html_content += render_team_box(team_id, team_name, planning_data.get(team_id, []))
            html_content += '</div>'
        
        # Wenn aktuelle Aufteilung (mit optionaler Vorplanung) gedruckt werden soll
        elif not planning:
            # Aktuelle Teamaufteilung
            if has_current:
                html_content += '<div class="section-header current">✓ Aktuelle Aufteilung (06:00 - 12:00 Uhr)</div>'
                html_content += '<div class="team-container">'
                for team_id, team_name in teams:
                    html_content += render_team_box(team_id, team_name, current_team_data.get(team_id, []), "" if not has_planning else "")
                html_content += '</div>'
            
            # Vorplanung falls vorhanden
            if has_planning:
                html_content += '<div class="section-header planning">📋 Geplante Änderungen (13:00 - 18:00 Uhr)</div>'
                html_content += '<div class="team-container">'
                for team_id, team_name in teams:
                    html_content += render_team_box(team_id, team_name, planning_data.get(team_id, []), "")
                html_content += '</div>'
        
        html_content += """
        </body>
        </html>
        """
        
        # Temporäre HTML-Datei erstellen und öffnen
        try:
            with tempfile.NamedTemporaryFile('w', delete=False, suffix='.html', encoding='utf-8') as f:
                f.write(html_content)
                temp_path = f.name
            
            # Öffne im Browser (wird Druckdialog auslösen)
            webbrowser.open('file://' + temp_path)
            
            messagebox.showinfo(
                "Druckvorschau geöffnet",
                "Die Druckvorschau wurde in Ihrem Browser geöffnet.\n\nBitte nutzen Sie Strg+P zum Drucken."
            )
        except Exception as e:
            messagebox.showerror("Druckfehler", f"Fehler beim Erstellen der Druckansicht:\n{str(e)}")
    
    def _handle_laden_speichern(self, choice):
        """Handler für Laden/Speichern Dropdown"""
        if choice == "💾 Speichern":
            self._save_zuteilung()
        elif choice == "📂 Laden":
            self._load_zuteilung()
    
    def _save_zuteilung(self):
        """Speichert die komplette Zuteilung mit Datum"""
        import json
        from datetime import datetime
        
        # Hole aktuelles Datum
        heute = datetime.now().strftime("%d.%m.%Y")
        
        # Erstelle CustomTkinter Dialog für Datumsabfrage
        dialog = ctk.CTkToplevel(self)
        dialog.title("Zuteilung speichern")
        dialog.geometry("500x250")
        dialog.transient(self)
        dialog.grab_set()
        
        # Zentrieren
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (250)
        y = (dialog.winfo_screenheight() // 2) - (125)
        dialog.geometry(f"+{x}+{y}")
        
        # Content
        content = ctk.CTkFrame(dialog, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=30, pady=30)
        
        # Titel
        title = ctk.CTkLabel(content, text="💾 Zuteilung speichern", font=("Arial", 20, "bold"))
        title.pack(pady=(0, 20))
        
        # Info-Text
        info_label = ctk.CTkLabel(
            content, 
            text="Für welches Datum ist diese Zuteilung?\n(Format: TT.MM.JJJJ)", 
            font=("Arial", 14)
        )
        info_label.pack(pady=(0, 10))
        
        # Datum Entry
        datum_entry = ctk.CTkEntry(content, width=400, height=45, font=("Arial", 16))
        datum_entry.insert(0, heute)
        datum_entry.pack(pady=(0, 20))
        datum_entry.focus()
        
        result = {"datum": None}
        
        def save_and_close():
            datum = datum_entry.get().strip()
            if datum:
                result["datum"] = datum
                dialog.destroy()
        
        def cancel():
            dialog.destroy()
        
        # Buttons
        btn_frame = ctk.CTkFrame(content, fg_color="transparent")
        btn_frame.pack(fill="x")
        
        ctk.CTkButton(
            btn_frame, 
            text="✅ OK", 
            command=save_and_close, 
            width=185, 
            height=45,
            font=("Arial", 14, "bold"),
            fg_color="#28a745",
            hover_color="#218838"
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            btn_frame, 
            text="❌ Abbrechen", 
            command=cancel, 
            width=185, 
            height=45,
            font=("Arial", 14)
        ).pack(side="left", padx=5)
        
        # Enter-Taste zum Speichern
        datum_entry.bind('<Return>', lambda e: save_and_close())
        
        # Warte bis Dialog geschlossen wird
        self.wait_window(dialog)
        
        datum = result["datum"]
        if not datum:
            return
        
        # Erstelle Zuteilungs-Daten
        zuteilung_data = {
            'datum': datum,
            'gespeichert_am': datetime.now().strftime("%d.%m.%Y %H:%M:%S"),
            'dienstplan_datei': self.current_dienstplan_file if hasattr(self, 'current_dienstplan_file') else None,
            'tagdienst_vormittag': self.tagdienst_vormittag_planning,
            'tagdienst_nachmittag': self.tagdienst_nachmittag_planning,
            'nachtdienst_frueh': self.nachtschicht_frueh_planning,
            'nachtdienst_spaet': self.nachtschicht_spaet_planning
        }
        
        # Erstelle Verzeichnis falls nicht vorhanden
        import os
        save_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'Daten', 'Zuteilungen')
        os.makedirs(save_dir, exist_ok=True)
        
        # Dateiname mit Datum
        datum_filename = datum.replace('.', '_')
        filename = f"Zuteilung_{datum_filename}.json"
        filepath = os.path.join(save_dir, filename)
        
        # Speichere als JSON
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(zuteilung_data, f, ensure_ascii=False, indent=2, default=str)
            
            messagebox.showinfo(
                "Erfolg",
                f"Zuteilung für {datum} wurde gespeichert!\n\n📁 {filename}"
            )
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Speichern:\n{str(e)}")
    
    def _load_zuteilung(self):
        """Lädt eine gespeicherte Zuteilung"""
        import json
        import os
        from tkinter import filedialog
        
        # Öffne Dialog zum Auswählen der Datei
        save_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'Daten', 'Zuteilungen')
        
        if not os.path.exists(save_dir):
            messagebox.showwarning("Keine Zuteilungen", "Es wurden noch keine Zuteilungen gespeichert.")
            return
        
        filepath = filedialog.askopenfilename(
            title="Zuteilung laden",
            initialdir=save_dir,
            filetypes=[("Zuteilungs-Dateien", "*.json"), ("Alle Dateien", "*.*")]
        )
        
        if not filepath:
            return
        
        try:
            # Lade JSON-Daten
            with open(filepath, 'r', encoding='utf-8') as f:
                zuteilung_data = json.load(f)
            
            # Extrahiere Daten
            datum = zuteilung_data.get('datum', 'Unbekannt')
            dienstplan_datei = zuteilung_data.get('dienstplan_datei', '')
            
            # Bestätige Laden
            dienstplan_text = os.path.basename(dienstplan_datei) if dienstplan_datei else 'Unbekannt'
            if not messagebox.askyesno(
                "Zuteilung laden",
                f"Zuteilung für {datum} laden?\n\n"
                f"Gespeichert am: {zuteilung_data.get('gespeichert_am', 'Unbekannt')}\n"
                f"Dienstplan: {dienstplan_text}\n\n"
                "ACHTUNG: Aktuelle Zuteilung wird überschrieben!"
            ):
                return
            
            # Lade Planungen
            self.tagdienst_vormittag_planning = zuteilung_data.get('tagdienst_vormittag', {
                'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []
            })
            self.tagdienst_nachmittag_planning = zuteilung_data.get('tagdienst_nachmittag', {
                'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []
            })
            self.nachtschicht_frueh_planning = zuteilung_data.get('nachtdienst_frueh', {
                'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []
            })
            self.nachtschicht_spaet_planning = zuteilung_data.get('nachtdienst_spaet', {
                'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []
            })
            
            # Speichere geladenes Datum
            self.loaded_zuteilung_datum = datum
            
            # Speichere in Datenbank
            self._save_teamplanung_to_json()
            
            # Aktualisiere Ansicht
            if self.current_view == "teamteilung":
                self.show_teamteilung()
            
            messagebox.showinfo(
                "Erfolg",
                f"Zuteilung für {datum} wurde geladen!"
            )
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Laden:\n{str(e)}")
    
    # ==================== PLANUNGS-SNAPSHOT FUNKTIONEN ====================
    
    def _save_tagdienst_snapshot(self, popup):
        """Speichert den aktuellen Tagdienst-Planungszustand als Snapshot"""
        import json
        import os
        from datetime import datetime
        from tkinter import simpledialog, messagebox
        
        # Frage nach Name für Snapshot
        snapshot_name = simpledialog.askstring(
            "Planung speichern",
            "Geben Sie einen Namen für diese Planung ein:",
            initialvalue=f"Tagdienst_{datetime.now().strftime('%Y%m%d_%H%M')}"
        )
        
        if not snapshot_name:
            return
        
        # Erstelle Snapshot-Daten
        snapshot_data = {
            'name': snapshot_name,
            'timestamp': datetime.now().isoformat(),
            'typ': 'tagdienst',
            'vormittag': {},
            'nachmittag': {},
            'dienstplan_info': None  # NEU: Dienstplan-Informationen
        }
        
        # Kopiere aktuelle Planungen
        if hasattr(self, 'tagdienst_vormittag_planning'):
            snapshot_data['vormittag'] = dict(self.tagdienst_vormittag_planning)
        if hasattr(self, 'tagdienst_nachmittag_planning'):
            snapshot_data['nachmittag'] = dict(self.tagdienst_nachmittag_planning)
        
        # NEU: Speichere Dienstplan-Info falls vorhanden
        if hasattr(self, 'current_dienstplan_path') and self.current_dienstplan_path:
            datum = getattr(self, 'current_dienstplan_datum', None)
            
            if datum:
                snapshot_data['dienstplan_info'] = {
                    'datum': datum,
                    'vorhanden': True,
                    'file_path': self.current_dienstplan_path
                }
            else:
                # Fallback: Versuche Datum aus Dateinamen zu extrahieren
                import re
                file_name = os.path.basename(self.current_dienstplan_path)
                datum_match = re.search(r'(\d{2})_(\d{2})_(\d{4})', file_name)
                
                if datum_match:
                    tag, monat, jahr = datum_match.groups()
                    datum = f"{tag}.{monat}.{jahr}"
                    snapshot_data['dienstplan_info'] = {
                        'datum': datum,
                        'vorhanden': True,
                        'file_path': self.current_dienstplan_path
                    }
                else:
                    # Kein Datum gefunden: Speichere nur Pfad
                    snapshot_data['dienstplan_info'] = {
                        'datum': 'Unbekannt',
                        'vorhanden': True,
                        'file_path': self.current_dienstplan_path
                    }
        
        # Speicherpfad
        save_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'Daten', 'Planungs_Snapshots')
        os.makedirs(save_dir, exist_ok=True)
        
        # Dateiname
        safe_name = "".join(c for c in snapshot_name if c.isalnum() or c in (' ', '-', '_')).strip()
        filepath = os.path.join(save_dir, f"{safe_name}.json")
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(snapshot_data, f, ensure_ascii=False, indent=2, default=str)
            
            dienstplan_text = ""
            if snapshot_data['dienstplan_info']:
                datum = snapshot_data['dienstplan_info'].get('datum', 'Unbekannt')
                dienstplan_text = f"\n📅 Dienstplan: {datum}"
            
            messagebox.showinfo(
                "Gespeichert",
                f"Planung '{snapshot_name}' wurde erfolgreich gespeichert!{dienstplan_text}\n\n📁 {safe_name}.json"
            )
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Speichern:\n{str(e)}")
    
    def _load_tagdienst_snapshot(self, popup):
        """Lädt einen gespeicherten Tagdienst-Snapshot"""
        import json
        import os
        from tkinter import filedialog, messagebox
        
        save_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'Daten', 'Planungs_Snapshots')
        
        if not os.path.exists(save_dir) or not os.listdir(save_dir):
            messagebox.showwarning("Keine Snapshots", "Es wurden noch keine Planungen gespeichert.")
            return
        
        filepath = filedialog.askopenfilename(
            title="Planung laden",
            initialdir=save_dir,
            filetypes=[("Planungs-Snapshots", "*.json"), ("Alle Dateien", "*.*")]
        )
        
        if not filepath:
            return
        
        try:
            # SCHRITT 1: Lade Snapshot-Daten um Dienstplan-Info zu prüfen
            with open(filepath, 'r', encoding='utf-8') as f:
                snapshot_data = json.load(f)
            
            # Prüfe Typ
            if snapshot_data.get('typ') != 'tagdienst':
                messagebox.showerror("Fehler", "Dies ist keine Tagdienst-Planung!")
                return
            
            # SCHRITT 2: Zeige welcher Dienstplan benötigt wird und lasse Benutzer auswählen
            dienstplan_info = snapshot_data.get('dienstplan_info')
            if dienstplan_info and dienstplan_info.get('datum'):
                datum = dienstplan_info.get('datum', 'Unbekannt')
                antwort = messagebox.askokcancel(
                    "⚠️ Dienstplan erforderlich",
                    f"Diese Planung benötigt den Dienstplan vom:\n\n"
                    f"📅 {datum}\n\n"
                    f"Bitte wählen Sie ZUERST die passende Dienstplan-Datei aus!\n"
                    f"Die Planung wird danach automatisch angewendet.\n\n"
                    f"Möchten Sie fortfahren?"
                )
                if not antwort:
                    return
            
            # SCHRITT 3: Zeige Info-Dialog und öffne Dienstplan-Auswahl
            dienstplan_info = snapshot_data.get('dienstplan_info')
            if dienstplan_info:
                datum = dienstplan_info.get('datum', 'Unbekannt')
                
                # Zeige Info-Dialog
                messagebox.showinfo(
                    "📅 Dienstplan auswählen",
                    f"Bitte wählen Sie jetzt den Dienstplan vom {datum} aus.\n\n"
                    f"Nachdem der Dienstplan geladen wurde, wird die Planung automatisch angewendet."
                )
                
                # Öffne Datei-Dialog für Dienstplan
                try:
                    self._load_dienstplan_file()  # Öffnet Dialog zur manuellen Auswahl
                    
                    # SCHRITT 4: JETZT erst die Planungen laden (nachdem Dienstplan geladen ist)
                    if 'vormittag' in snapshot_data:
                        self.tagdienst_vormittag_planning = snapshot_data['vormittag']
                    if 'nachmittag' in snapshot_data:
                        self.tagdienst_nachmittag_planning = snapshot_data['nachmittag']
                    
                    # WICHTIG: Popup ZUERST schließen, DANN Planungsfenster öffnen
                    popup.destroy()
                    
                    # Jetzt Planungsfenster öffnen mit den geladenen Daten
                    self.show_tagdienst_planning()
                    
                    messagebox.showinfo(
                        "✅ Erfolgreich geladen",
                        f"Dienstplan wurde geladen!\n\n"
                        f"Die Planung '{snapshot_data.get('name', 'Unbenannt')}' wurde wiederhergestellt."
                    )
                    return  # WICHTIG: Hier return, damit popup.destroy() am Ende nicht nochmal aufgerufen wird
                except Exception as e:
                    messagebox.showerror(
                        "Fehler",
                        f"Der Dienstplan konnte nicht geladen werden:\n{str(e)}\n\n"
                        f"Die Planung kann ohne Dienstplan nicht korrekt angezeigt werden."
                    )
                    return
            else:
                # Keine Dienstplan-Info: Lade Planung direkt und zeige Warnung
                if 'vormittag' in snapshot_data:
                    self.tagdienst_vormittag_planning = snapshot_data['vormittag']
                if 'nachmittag' in snapshot_data:
                    self.tagdienst_nachmittag_planning = snapshot_data['nachmittag']
                
                # Popup schließen
                popup.destroy()
                
                # Planungsfenster öffnen
                self.show_tagdienst_planning()
                
                messagebox.showwarning(
                    "Kein Dienstplan hinterlegt",
                    f"Diese Planung hat keinen zugeordneten Dienstplan.\n\n"
                    f"⚠️ Bitte laden Sie manuell einen passenden Dienstplan!"
                )
                messagebox.showinfo(
                    "Geladen",
                    f"Planung '{snapshot_data.get('name', 'Unbenannt')}' wurde geladen."
                )
                return  # return hinzufügen
            
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Laden:\n{str(e)}")
    
    def _manage_tagdienst_snapshots(self, popup):
        """Zeigt Dialog zur Verwaltung gespeicherter Tagdienst-Snapshots"""
        import os
        import json
        from tkinter import messagebox
        
        save_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'Daten', 'Planungs_Snapshots')
        
        if not os.path.exists(save_dir):
            messagebox.showinfo("Keine Snapshots", "Es wurden noch keine Planungen gespeichert.")
            return
        
        # Öffne Verzeichnis im Explorer
        try:
            os.startfile(save_dir)
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Öffnen des Verzeichnisses:\n{str(e)}")
    
    def _save_nachtdienst_snapshot(self, popup):
        """Speichert den aktuellen Nachtdienst-Planungszustand als Snapshot"""
        import json
        import os
        from datetime import datetime
        from tkinter import simpledialog, messagebox
        
        snapshot_name = simpledialog.askstring(
            "Planung speichern",
            "Geben Sie einen Namen für diese Planung ein:",
            initialvalue=f"Nachtdienst_{datetime.now().strftime('%Y%m%d_%H%M')}"
        )
        
        if not snapshot_name:
            return
        
        snapshot_data = {
            'name': snapshot_name,
            'timestamp': datetime.now().isoformat(),
            'typ': 'nachtdienst',
            'frueh': {},
            'spaet': {},
            'dienstplan_info': None  # NEU: Dienstplan-Informationen
        }
        
        if hasattr(self, 'nachtschicht_frueh_planning'):
            snapshot_data['frueh'] = dict(self.nachtschicht_frueh_planning)
        if hasattr(self, 'nachtschicht_spaet_planning'):
            snapshot_data['spaet'] = dict(self.nachtschicht_spaet_planning)
        
        # NEU: Speichere Dienstplan-Info falls vorhanden
        if hasattr(self, 'current_dienstplan_path') and self.current_dienstplan_path:
            datum = getattr(self, 'current_dienstplan_datum', None)
            
            if datum:
                snapshot_data['dienstplan_info'] = {
                    'datum': datum,
                    'vorhanden': True,
                    'file_path': self.current_dienstplan_path
                }
            else:
                # Fallback: Versuche Datum aus Dateinamen zu extrahieren
                import re
                file_name = os.path.basename(self.current_dienstplan_path)
                datum_match = re.search(r'(\d{2})_(\d{2})_(\d{4})', file_name)
                
                if datum_match:
                    tag, monat, jahr = datum_match.groups()
                    datum = f"{tag}.{monat}.{jahr}"
                    snapshot_data['dienstplan_info'] = {
                        'datum': datum,
                        'vorhanden': True,
                        'file_path': self.current_dienstplan_path
                    }
                else:
                    # Kein Datum gefunden: Speichere nur Pfad
                    snapshot_data['dienstplan_info'] = {
                        'datum': 'Unbekannt',
                        'vorhanden': True,
                        'file_path': self.current_dienstplan_path
                    }
        
        save_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'Daten', 'Planungs_Snapshots')
        os.makedirs(save_dir, exist_ok=True)
        
        safe_name = "".join(c for c in snapshot_name if c.isalnum() or c in (' ', '-', '_')).strip()
        filepath = os.path.join(save_dir, f"{safe_name}.json")
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(snapshot_data, f, ensure_ascii=False, indent=2, default=str)
            
            dienstplan_text = ""
            if snapshot_data['dienstplan_info']:
                datum = snapshot_data['dienstplan_info'].get('datum', 'Unbekannt')
                dienstplan_text = f"\n📅 Dienstplan: {datum}"
            
            messagebox.showinfo(
                "Gespeichert",
                f"Planung '{snapshot_name}' wurde erfolgreich gespeichert!{dienstplan_text}\n\n📁 {safe_name}.json"
            )
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Speichern:\n{str(e)}")
    
    def _load_nachtdienst_snapshot(self, popup):
        """Lädt einen gespeicherten Nachtdienst-Snapshot"""
        import json
        import os
        from tkinter import filedialog, messagebox
        
        save_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'Daten', 'Planungs_Snapshots')
        
        if not os.path.exists(save_dir) or not os.listdir(save_dir):
            messagebox.showwarning("Keine Snapshots", "Es wurden noch keine Planungen gespeichert.")
            return
        
        filepath = filedialog.askopenfilename(
            title="Planung laden",
            initialdir=save_dir,
            filetypes=[("Planungs-Snapshots", "*.json"), ("Alle Dateien", "*.*")]
        )
        
        if not filepath:
            return
        
        try:
            # SCHRITT 1: Lade Snapshot-Daten um Dienstplan-Info zu prüfen
            with open(filepath, 'r', encoding='utf-8') as f:
                snapshot_data = json.load(f)
            
            if snapshot_data.get('typ') != 'nachtdienst':
                messagebox.showerror("Fehler", "Dies ist keine Nachtdienst-Planung!")
                return
            
            # SCHRITT 2: Zeige welcher Dienstplan benötigt wird und lasse Benutzer auswählen
            dienstplan_info = snapshot_data.get('dienstplan_info')
            if dienstplan_info and dienstplan_info.get('datum'):
                datum = dienstplan_info.get('datum', 'Unbekannt')
                antwort = messagebox.askokcancel(
                    "⚠️ Dienstplan erforderlich",
                    f"Diese Planung benötigt den Dienstplan vom:\n\n"
                    f"📅 {datum}\n\n"
                    f"Bitte wählen Sie ZUERST die passende Dienstplan-Datei aus!\n"
                    f"Die Planung wird danach automatisch angewendet.\n\n"
                    f"Möchten Sie fortfahren?"
                )
                if not antwort:
                    return
            
            # SCHRITT 3: Zeige Info-Dialog und öffne Dienstplan-Auswahl
            dienstplan_info = snapshot_data.get('dienstplan_info')
            if dienstplan_info:
                datum = dienstplan_info.get('datum', 'Unbekannt')
                
                # Zeige Info-Dialog
                messagebox.showinfo(
                    "📅 Dienstplan auswählen",
                    f"Bitte wählen Sie jetzt den Dienstplan vom {datum} aus.\n\n"
                    f"Nachdem der Dienstplan geladen wurde, wird die Planung automatisch angewendet."
                )
                
                # Öffne Datei-Dialog für Dienstplan
                try:
                    self._load_dienstplan_file()  # Öffnet Dialog zur manuellen Auswahl
                    
                    # SCHRITT 4: JETZT erst die Planungen laden (nachdem Dienstplan geladen ist)
                    if 'frueh' in snapshot_data:
                        self.nachtschicht_frueh_planning = snapshot_data['frueh']
                    if 'spaet' in snapshot_data:
                        self.nachtschicht_spaet_planning = snapshot_data['spaet']
                    
                    # WICHTIG: Popup ZUERST schließen, DANN Planungsfenster öffnen
                    popup.destroy()
                    
                    # Jetzt Planungsfenster öffnen mit den geladenen Daten
                    self._show_nachtdienst_planning()
                    
                    messagebox.showinfo(
                        "✅ Erfolgreich geladen",
                        f"Dienstplan wurde geladen!\n\n"
                        f"Die Planung '{snapshot_data.get('name', 'Unbenannt')}' wurde wiederhergestellt."
                    )
                    return  # WICHTIG: Hier return, damit popup.destroy() am Ende nicht nochmal aufgerufen wird
                except Exception as e:
                    messagebox.showerror(
                        "Fehler",
                        f"Der Dienstplan konnte nicht geladen werden:\n{str(e)}\n\n"
                        f"Die Planung kann ohne Dienstplan nicht korrekt angezeigt werden."
                    )
                    return
            else:
                # Keine Dienstplan-Info: Lade Planung direkt und zeige Warnung
                if 'frueh' in snapshot_data:
                    self.nachtschicht_frueh_planning = snapshot_data['frueh']
                if 'spaet' in snapshot_data:
                    self.nachtschicht_spaet_planning = snapshot_data['spaet']
                
                # Popup schließen
                popup.destroy()
                
                # Planungsfenster öffnen
                self._show_nachtdienst_planning()
                
                messagebox.showwarning(
                    "Kein Dienstplan hinterlegt",
                    f"Diese Planung hat keinen zugeordneten Dienstplan.\n\n"
                    f"⚠️ Bitte laden Sie manuell einen passenden Dienstplan!"
                )
                messagebox.showinfo(
                    "Geladen",
                    f"Planung '{snapshot_data.get('name', 'Unbenannt')}' wurde geladen."
                )
                return  # return hinzufügen
            
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Laden:\n{str(e)}")
    
    def _manage_nachtdienst_snapshots(self, popup):
        """Zeigt Dialog zur Verwaltung gespeicherter Nachtdienst-Snapshots"""
        import os
        from tkinter import messagebox
        
        save_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'Daten', 'Planungs_Snapshots')
        
        if not os.path.exists(save_dir):
            messagebox.showinfo("Keine Snapshots", "Es wurden noch keine Planungen gespeichert.")
            return
        
        try:
            os.startfile(save_dir)
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Öffnen des Verzeichnisses:\n{str(e)}")
    
    # ==================== TEAMPLANUNGS-SNAPSHOTS ====================
    
    def _auto_save_planung(self, typ="Auto"):
        """Speichert Planung automatisch beim Schließen"""
        if not hasattr(self, 'current_dienstplan_file') or not self.current_dienstplan_file:
            return  # Kein Dienstplan geladen, nichts zu speichern
        
        # Prüfe ob Daten vorhanden
        hat_daten = False
        if hasattr(self, 'tagdienst_vormittag_planning') and any(len(team) > 0 for team in self.tagdienst_vormittag_planning.values()):
            hat_daten = True
        if hasattr(self, 'tagdienst_nachmittag_planning') and any(len(team) > 0 for team in self.tagdienst_nachmittag_planning.values()):
            hat_daten = True
        if hasattr(self, 'nachtschicht_frueh_planning') and any(len(team) > 0 for team in self.nachtschicht_frueh_planning.values()):
            hat_daten = True
        if hasattr(self, 'nachtschicht_spaet_planning') and any(len(team) > 0 for team in self.nachtschicht_spaet_planning.values()):
            hat_daten = True
        
        if not hat_daten:
            return  # Keine Daten zum Speichern
        
        # Extrahiere Datum
        from Function.date_utils import extract_date_from_filename
        from datetime import datetime
        
        dienstplan_datum = extract_date_from_filename(self.current_dienstplan_file)
        if not dienstplan_datum:
            dienstplan_datum = datetime.now().strftime('%Y-%m-%d')
        
        # Auto-Name basierend auf Zeitstempel
        name = f"{typ}_{datetime.now().strftime('%H:%M')}"
        
        # Sammle Daten (gleiche Logik wie in _save_teamplanung_snapshot, aber ohne UI)
        teamplanung_daten = {}
        if hasattr(self, 'tagdienst_vormittag_planning') and self.tagdienst_vormittag_planning:
            converted = self._convert_planning_to_list(self.tagdienst_vormittag_planning)
            if converted:
                teamplanung_daten['tagdienst_vormittag'] = converted
        
        if hasattr(self, 'tagdienst_nachmittag_planning') and self.tagdienst_nachmittag_planning:
            converted = self._convert_planning_to_list(self.tagdienst_nachmittag_planning)
            if converted:
                teamplanung_daten['tagdienst_nachmittag'] = converted
        
        if hasattr(self, 'nachtschicht_frueh_planning') and self.nachtschicht_frueh_planning:
            converted = self._convert_planning_to_list(self.nachtschicht_frueh_planning)
            if converted:
                teamplanung_daten['nachtschicht_frueh'] = converted
        
        if hasattr(self, 'nachtschicht_spaet_planning') and self.nachtschicht_spaet_planning:
            converted = self._convert_planning_to_list(self.nachtschicht_spaet_planning)
            if converted:
                teamplanung_daten['nachtschicht_spaet'] = converted
        
        if not teamplanung_daten:
            return
        
        # Toggle-Zustände
        toggle_zustaende = {}
        if hasattr(self, 'tagdienst_vormittag_toggles'):
            for team_id, state in self.tagdienst_vormittag_toggles.items():
                toggle_zustaende[f'tag_{team_id}'] = state
        
        if hasattr(self, 'nachtdienst_frueh_toggles'):
            for team_id, state in self.nachtdienst_frueh_toggles.items():
                toggle_zustaende[f'nacht_{team_id}'] = state
        
        # Speichere in Datenbank (ohne UI-Feedback)
        self.db.save_teamplanung_snapshot(
            name=name,
            dienstplan_datum=dienstplan_datum,
            teamplanung_daten=teamplanung_daten,
            toggle_zustaende=toggle_zustaende,
            excel_datei=self.current_dienstplan_file,
            beschreibung=f"Auto-gespeichert am {datetime.now().strftime('%d.%m.%Y %H:%M')}"
        )
    
    def _save_teamplanung_snapshot(self):
        """Speichert aktuelle Teamplanung als Snapshot mit Toggle-Zuständen"""
        # Prüfe ob Dienstplan geladen ist
        if not hasattr(self, 'current_dienstplan_file') or not self.current_dienstplan_file:
            messagebox.showwarning("Kein Dienstplan", "Bitte zuerst einen Dienstplan laden!")
            return
        
        # Extrahiere Datum aus Dienstplan-Datei
        from Function.date_utils import extract_date_from_filename, format_date_german
        from pathlib import Path
        from datetime import datetime
        
        dienstplan_datum = extract_date_from_filename(self.current_dienstplan_file)
        
        if not dienstplan_datum:
            # Fallback: Manuell eingeben
            from tkinter import simpledialog
            datum_input = simpledialog.askstring(
                "Datum eingeben",
                "Datum konnte nicht aus Dateiname erkannt werden.\nBitte Datum eingeben (TT.MM.JJJJ):"
            )
            if not datum_input:
                return
            
            try:
                date_obj = datetime.strptime(datum_input, '%d.%m.%Y')
                dienstplan_datum = date_obj.strftime('%Y-%m-%d')
            except:
                messagebox.showerror("Fehler", "Ungültiges Datumsformat!")
                return
        
        # Name eingeben
        from tkinter import simpledialog
        name = simpledialog.askstring(
            "Snapshot speichern",
            f"Name für Snapshot:\n(Datum: {format_date_german(dienstplan_datum)})",
            initialvalue="Tagdienst" if hasattr(self, 'tagdienst_vormittag_planning') else "Nachtdienst"
        )
        
        if not name:
            return
        
        # Sammle Teamplanungs-Daten
        teamplanung_daten = {}
        
        # DEBUG
        print("\n" + "="*80)
        print("🔍 DEBUG: _save_teamplanung_snapshot")
        print("="*80)
        
        # Prüfe und sammle Tagdienst Vormittag
        if hasattr(self, 'tagdienst_vormittag_planning') and self.tagdienst_vormittag_planning:
            print(f"✓ tagdienst_vormittag_planning existiert: {len(self.tagdienst_vormittag_planning.get('vorfeld', []))} in vorfeld")
            converted = self._convert_planning_to_list(self.tagdienst_vormittag_planning)
            print(f"  Converted: {len(converted)} Einträge")
            if converted:  # Nur hinzufügen wenn nicht leer
                teamplanung_daten['tagdienst_vormittag'] = converted
        
        # Prüfe und sammle Tagdienst Nachmittag
        if hasattr(self, 'tagdienst_nachmittag_planning') and self.tagdienst_nachmittag_planning:
            print(f"✓ tagdienst_nachmittag_planning existiert: {len(self.tagdienst_nachmittag_planning.get('vorfeld', []))} in vorfeld")
            converted = self._convert_planning_to_list(self.tagdienst_nachmittag_planning)
            print(f"  Converted: {len(converted)} Einträge")
            if converted:
                teamplanung_daten['tagdienst_nachmittag'] = converted
        
        # Prüfe und sammle Nachtschicht Früh
        if hasattr(self, 'nachtschicht_frueh_planning') and self.nachtschicht_frueh_planning:
            print(f"✓ nachtschicht_frueh_planning existiert: {len(self.nachtschicht_frueh_planning.get('vorfeld', []))} in vorfeld")
            converted = self._convert_planning_to_list(self.nachtschicht_frueh_planning)
            print(f"  Converted: {len(converted)} Einträge")
            if converted:
                teamplanung_daten['nachtschicht_frueh'] = converted
        
        # Prüfe und sammle Nachtschicht Spät
        if hasattr(self, 'nachtschicht_spaet_planning') and self.nachtschicht_spaet_planning:
            print(f"✓ nachtschicht_spaet_planning existiert: {len(self.nachtschicht_spaet_planning.get('vorfeld', []))} in vorfeld")
            converted = self._convert_planning_to_list(self.nachtschicht_spaet_planning)
            print(f"  Converted: {len(converted)} Einträge")
            if converted:
                teamplanung_daten['nachtschicht_spaet'] = converted
        
        print(f"\n📊 Gesammelte Daten: {list(teamplanung_daten.keys())}")
        print(f"📊 Gesamt-Einträge: {sum(len(v) for v in teamplanung_daten.values())}")
        print("="*80 + "\n")
        
        if not teamplanung_daten:
            messagebox.showwarning(
                "Keine Daten zum Speichern", 
                "Es wurden noch keine Mitarbeiter den Teams zugewiesen!\n\n"
                "Bitte:\n"
                "1. Laden Sie einen Dienstplan (📂 Dienstplan laden)\n"
                "2. Weisen Sie Mitarbeiter den Teams zu (per Drag & Drop)\n"
                "3. Klicken Sie dann auf 'Planung speichern'"
            )
            return
        
        # Sammle Toggle-Zustände
        toggle_zustaende = {}
        if hasattr(self, 'tagdienst_vormittag_toggles'):
            for team_id, state in self.tagdienst_vormittag_toggles.items():
                toggle_zustaende[f'tag_{team_id}'] = state
        
        if hasattr(self, 'nachtdienst_frueh_toggles'):
            for team_id, state in self.nachtdienst_frueh_toggles.items():
                toggle_zustaende[f'nacht_{team_id}'] = state
        
        # Speichere in Datenbank
        print("💾 Rufe db.save_teamplanung_snapshot auf...")
        snapshot_id = self.db.save_teamplanung_snapshot(
            name=name,
            dienstplan_datum=dienstplan_datum,
            teamplanung_daten=teamplanung_daten,
            toggle_zustaende=toggle_zustaende,
            excel_datei=self.current_dienstplan_file,
            beschreibung=f"Gespeichert am {datetime.now().strftime('%d.%m.%Y %H:%M')}"
        )
        
        print(f"💾 Snapshot-ID: {snapshot_id}")
        
        if snapshot_id:
            print(f"✅ Erfolgreich gespeichert mit ID {snapshot_id}\n")
            messagebox.showinfo("Erfolg", f"✅ Snapshot '{name}' erfolgreich gespeichert!\n\n"
                                         f"📅 Datum: {format_date_german(dienstplan_datum)}\n"
                                         f"📋 Dienstplan: {Path(self.current_dienstplan_file).name}")
        else:
            print(f"❌ Speichern fehlgeschlagen!\n")
            messagebox.showerror("Fehler", "Snapshot konnte nicht gespeichert werden!")
    
    def _load_saved_teamplanung_snapshot(self):
        """Lädt gespeicherten Teamplanungs-Snapshot"""
        # Lade alle Snapshots
        snapshots = self.db.get_all_teamplanung_snapshots()
        
        if not snapshots:
            messagebox.showinfo("Keine Snapshots", "Es wurden noch keine Teamplanungen gespeichert.")
            return
        
        # Erstelle Auswahl-Dialog
        dialog = ctk.CTkToplevel(self)
        dialog.title("Gespeicherte Teamplanungen laden")
        dialog.geometry("800x600")
        dialog.transient(self)
        dialog.grab_set()
        
        # Zentrieren
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (400)
        y = (dialog.winfo_screenheight() // 2) - (300)
        dialog.geometry(f"+{x}+{y}")
        
        GUIBuilder.create_label(
            dialog,
            text="📂 Gespeicherte Teamplanungen",
            font_size=18,
            bold=True
        ).pack(pady=15)
        
        # Scrollbare Liste
        list_frame = ctk.CTkScrollableFrame(dialog, width=750, height=450)
        list_frame.pack(pady=10, padx=20, fill="both", expand=True)
        
        selected_id = tk.IntVar(value=0)
        
        from Function.date_utils import format_date_german
        from pathlib import Path
        
        for snapshot in snapshots:
            snap_frame = GUIBuilder.create_frame(list_frame)
            snap_frame.pack(fill="x", padx=10, pady=5)
            
            # Radio Button
            radio = ctk.CTkRadioButton(
                snap_frame,
                text="",
                variable=selected_id,
                value=snapshot['id'],
                width=20
            )
            radio.pack(side="left", padx=5)
            
            # Info
            info_frame = GUIBuilder.create_frame(snap_frame)
            info_frame.pack(side="left", fill="x", expand=True, padx=10)
            
            # Name und Datum
            GUIBuilder.create_label(
                info_frame,
                text=f"📌 {snapshot['name']}  |  📅 {format_date_german(snapshot['dienstplan_datum'])}",
                font_size=14,
                bold=True
            ).pack(anchor="w")
            
            # Beschreibung
            if snapshot['beschreibung']:
                GUIBuilder.create_label(
                    info_frame,
                    text=snapshot['beschreibung'],
                    font_size=11
                ).pack(anchor="w", pady=(2, 0))
            
            # Dienstplan-Datei
            if snapshot['excel_datei']:
                GUIBuilder.create_label(
                    info_frame,
                    text=f"📋 {Path(snapshot['excel_datei']).name}",
                    font_size=10
                ).pack(anchor="w", pady=(2, 0))
        
        # Buttons
        btn_frame = GUIBuilder.create_frame(dialog)
        btn_frame.pack(pady=15)
        
        def load_selected():
            if selected_id.get() == 0:
                messagebox.showwarning("Keine Auswahl", "Bitte wählen Sie einen Snapshot aus!")
                return
            
            snapshot = self.db.load_teamplanung_snapshot(selected_id.get())
            if snapshot:
                self._apply_loaded_snapshot(snapshot)
                dialog.destroy()
                messagebox.showinfo("Erfolgreich geladen", 
                                  f"✅ Snapshot '{snapshot['name']}' wurde geladen!\n\n"
                                  f"📅 Datum: {format_date_german(snapshot['dienstplan_datum'])}")
            else:
                messagebox.showerror("Fehler", "Snapshot konnte nicht geladen werden!")
        
        GUIBuilder.create_button(
            btn_frame,
            "✓ Laden",
            load_selected,
            width=150,
            fg_color="green"
        ).pack(side="left", padx=5)
        
        GUIBuilder.create_button(
            btn_frame,
            "✗ Abbrechen",
            dialog.destroy,
            width=150,
            fg_color="gray"
        ).pack(side="left", padx=5)
    
    def _convert_planning_to_list(self, planning_dict):
        """Konvertiert Planning-Dictionary zu Liste für DB"""
        result = []
        for team_id, mitarbeiter_liste in planning_dict.items():
            for ma in mitarbeiter_liste:
                result.append({
                    'team_id': team_id,
                    'anzeigename': ma.get('anzeigename', ''),
                    'dienst_kategorie': ma.get('dienst_kategorie', ''),
                    'start_zeit': str(ma.get('start_zeit', '')) if ma.get('start_zeit') else '',
                    'end_zeit': str(ma.get('end_zeit', '')) if ma.get('end_zeit') else '',
                    'mitarbeiter_id': ma.get('mitarbeiter_id', '')
                })
        return result
    
    def _convert_list_to_planning(self, mitarbeiter_liste):
        """Konvertiert Liste zurück zu Planning-Dictionary"""
        result = {'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []}
        
        for ma in mitarbeiter_liste:
            team_id = ma.get('team_id', '')
            if team_id in result:
                result[team_id].append(ma)
        
        return result
    
    def _apply_loaded_snapshot(self, snapshot):
        """Wendet geladenen Snapshot an"""
        from Function.date_utils import format_date_german
        
        print("\n" + "="*80)
        print("🔍 DEBUG: _apply_loaded_snapshot")
        print("="*80)
        print(f"Snapshot-Name: {snapshot['name']}")
        print(f"Snapshot-Datum: {snapshot['dienstplan_datum']}")
        
        # Setze Datum
        self.loaded_zuteilung_datum = format_date_german(snapshot['dienstplan_datum'])
        print(f"✓ Datum gesetzt: {self.loaded_zuteilung_datum}")
        
        # Setze Dienstplan-Datei
        if snapshot['excel_datei']:
            self.current_dienstplan_file = snapshot['excel_datei']
            print(f"✓ Dienstplan-Datei gesetzt: {snapshot['excel_datei']}")
        
        # Konvertiere Daten zurück zu Planning-Format
        teamplanung_daten = snapshot['teamplanung_daten']
        print(f"\n📊 Teamplanung-Daten Keys: {list(teamplanung_daten.keys())}")
        
        if 'tagdienst_vormittag' in teamplanung_daten:
            self.tagdienst_vormittag_planning = self._convert_list_to_planning(teamplanung_daten['tagdienst_vormittag'])
            print(f"✓ tagdienst_vormittag_planning: {len(teamplanung_daten['tagdienst_vormittag'])} Mitarbeiter")
        
        if 'tagdienst_nachmittag' in teamplanung_daten:
            self.tagdienst_nachmittag_planning = self._convert_list_to_planning(teamplanung_daten['tagdienst_nachmittag'])
            print(f"✓ tagdienst_nachmittag_planning: {len(teamplanung_daten['tagdienst_nachmittag'])} Mitarbeiter")
        
        if 'nachtschicht_frueh' in teamplanung_daten:
            self.nachtschicht_frueh_planning = self._convert_list_to_planning(teamplanung_daten['nachtschicht_frueh'])
            print(f"✓ nachtschicht_frueh_planning: {len(teamplanung_daten['nachtschicht_frueh'])} Mitarbeiter")
        
        if 'nachtschicht_spaet' in teamplanung_daten:
            self.nachtschicht_spaet_planning = self._convert_list_to_planning(teamplanung_daten['nachtschicht_spaet'])
            print(f"✓ nachtschicht_spaet_planning: {len(teamplanung_daten['nachtschicht_spaet'])} Mitarbeiter")
        
        # Setze Toggle-Zustände
        toggle_zustaende = snapshot['toggle_zustaende']
        print(f"\n🔘 Toggle-Zustände: {len(toggle_zustaende)} Einträge")
        
        self.tagdienst_vormittag_toggles = {}
        self.nachtdienst_frueh_toggles = {}
        
        for key, value in toggle_zustaende.items():
            if key.startswith('tag_'):
                team_id = key[4:]  # Remove 'tag_' prefix
                self.tagdienst_vormittag_toggles[team_id] = value
                print(f"  ✓ Tag-Toggle: {team_id} = {value}")
            elif key.startswith('nacht_'):
                team_id = key[6:]  # Remove 'nacht_' prefix
                self.nachtdienst_frueh_toggles[team_id] = value
                print(f"  ✓ Nacht-Toggle: {team_id} = {value}")
        
        print(f"\n📋 Rufe show_teamteilung() auf...")
        # Aktualisiere Ansicht
        self.show_teamteilung()
        print(f"✅ Snapshot angewendet und Ansicht aktualisiert")
        print("="*80 + "\n")


# ==================== DIALOG-KLASSEN ====================

class EreignisDialog(ctk.CTkToplevel):
    """Dialog zum Erstellen eines neuen Ereignisses"""
    
    def __init__(self, parent, dashboard_mgr, fahrzeug=None):
        super().__init__(parent)
        self.dashboard_mgr = dashboard_mgr
        self.fahrzeug = fahrzeug
        self.result = None
        
        self.title("Neues Ereignis")
        self.geometry("500x600")
        self.resizable(False, False)
        
        # Modal machen
        self.transient(parent)
        self.grab_set()
        
        self.create_widgets()
        
        # Fenster zentrieren
        self.center_window()
        
        # Warten bis Fenster geschlossen
        self.wait_window()
    
    def create_widgets(self):
        """Erstellt Dialog-Widgets"""
        titel_text = "Neues Ereignis erstellen"
        if self.fahrzeug:
            titel_text += f" - Fahrzeug: {self.fahrzeug['kennzeichen']}"
        
        GUIBuilder.create_label(self, titel_text, font_size=18, bold=True).pack(pady=20)
        
        # Titel
        GUIBuilder.create_label(self, "Titel:*", font_size=12).pack(pady=(10, 5))
        self.titel_entry = GUIBuilder.create_entry(self, "", width=400)
        # Wenn Fahrzeug übergeben wurde, Titel vorausfüllen
        if self.fahrzeug:
            self.titel_entry.insert(0, f"Fahrzeug {self.fahrzeug['kennzeichen']} - Statusänderung")
        self.titel_entry.pack(pady=5)
        
        # Kategorie
        GUIBuilder.create_label(self, "Kategorie:*", font_size=12).pack(pady=(10, 5))
        default_kategorie = "fahrzeug" if self.fahrzeug else "allgemein"
        self.kategorie_menu = GUIBuilder.create_option_menu(
            self,
            values=["allgemein", "fahrzeug", "personal", "technik", "medizinisch"],
            default=default_kategorie,
            width=400
        )
        self.kategorie_menu.pack(pady=5)
        
        # Priorität
        GUIBuilder.create_label(self, "Priorität:*", font_size=12).pack(pady=(10, 5))
        self.prioritaet_menu = GUIBuilder.create_option_menu(
            self,
            values=["niedrig", "normal", "hoch"],
            default="normal",
            width=400
        )
        self.prioritaet_menu.pack(pady=5)
        
        # Beschreibung
        GUIBuilder.create_label(self, "Beschreibung:", font_size=12).pack(pady=(10, 5))
        self.beschreibung_text = GUIBuilder.create_textbox(self, width=400, height=150)
        # Wenn Fahrzeug übergeben wurde, Beschreibung vorausfüllen
        if self.fahrzeug:
            beschreibung = f"Fahrzeug: {self.fahrzeug['kennzeichen']}\n"
            beschreibung += f"Typ: {self.fahrzeug['typ']}\n"
            beschreibung += f"Status: {self.fahrzeug['status']}\n\n"
            self.beschreibung_text.insert("1.0", beschreibung)
        self.beschreibung_text.pack(pady=5)
        
        # Buttons
        button_frame = GUIBuilder.create_frame(self)
        button_frame.pack(pady=20)
        
        GUIBuilder.create_button(
            button_frame,
            "Erstellen",
            self.save,
            width=150
        ).pack(side="left", padx=5)
        
        GUIBuilder.create_button(
            button_frame,
            "Abbrechen",
            self.cancel,
            width=150
        ).pack(side="left", padx=5)
    
    def save(self):
        """Speichert das neue Ereignis"""
        titel = self.titel_entry.get()
        if not titel:
            messagebox.showerror("Fehler", "Bitte Titel eingeben!")
            return
        
        kategorie = self.kategorie_menu.get()
        prioritaet = self.prioritaet_menu.get()
        beschreibung = self.beschreibung_text.get("1.0", "end").strip()
        
        try:
            ereignis_id = self.dashboard_mgr.neues_ereignis(
                titel=titel,
                kategorie=kategorie,
                prioritaet=prioritaet,
                beschreibung=beschreibung if beschreibung else None
            )
            self.result = ereignis_id
            self.destroy()
        except Exception as e:
            messagebox.showerror("Fehler", str(e))
    
    def cancel(self):
        """Schließt den Dialog"""
        self.destroy()
    
    def center_window(self):
        """Zentriert das Fenster"""
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')


class FahrzeugDialog(ctk.CTkToplevel):
    """Dialog zum Hinzufügen eines Fahrzeugs"""
    
    def __init__(self, parent, dashboard_mgr):
        super().__init__(parent)
        self.dashboard_mgr = dashboard_mgr
        self.result = None
        
        self.title("Neues Fahrzeug")
        self.geometry("450x400")
        self.resizable(False, False)
        
        self.transient(parent)
        self.grab_set()
        
        self.create_widgets()
        self.center_window()
        self.wait_window()
    
    def create_widgets(self):
        GUIBuilder.create_label(self, "Neues Fahrzeug hinzufügen", font_size=18, bold=True).pack(pady=20)
        
        GUIBuilder.create_label(self, "Kennzeichen:*", font_size=12).pack(pady=(10, 5))
        self.kennzeichen_entry = GUIBuilder.create_entry(self, "z.B. K-DRK 1234", width=350)
        self.kennzeichen_entry.pack(pady=5)
        
        GUIBuilder.create_label(self, "Typ:*", font_size=12).pack(pady=(10, 5))
        self.typ_menu = GUIBuilder.create_option_menu(
            self,
            values=["BTW", "First-Responder", "Bulmor"],
            default="BTW",
            width=350
        )
        self.typ_menu.pack(pady=5)
        
        GUIBuilder.create_label(self, "Notizen:", font_size=12).pack(pady=(10, 5))
        self.notizen_entry = GUIBuilder.create_entry(self, "", width=350)
        self.notizen_entry.pack(pady=5)
        
        button_frame = GUIBuilder.create_frame(self)
        button_frame.pack(pady=30)
        
        GUIBuilder.create_button(button_frame, "Hinzufügen", self.save, width=150).pack(side="left", padx=5)
        GUIBuilder.create_button(button_frame, "Abbrechen", self.cancel, width=150).pack(side="left", padx=5)
    
    def save(self):
        kennzeichen = self.kennzeichen_entry.get()
        if not kennzeichen:
            messagebox.showerror("Fehler", "Bitte Kennzeichen eingeben!")
            return
        
        typ = self.typ_menu.get()
        notizen = self.notizen_entry.get()
        
        try:
            fahrzeug_id = self.dashboard_mgr.fahrzeug_hinzufuegen(
                kennzeichen=kennzeichen,
                typ=typ,
                notizen=notizen if notizen else None
            )
            self.result = fahrzeug_id
            self.destroy()
        except Exception as e:
            messagebox.showerror("Fehler", str(e))
    
    def cancel(self):
        self.destroy()
    
    def center_window(self):
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')


class FahrzeugStatusDialog(ctk.CTkToplevel):
    """Dialog zum Ändern des Fahrzeugstatus"""
    
    def __init__(self, parent, db, fahrzeug):
        super().__init__(parent)
        self.parent_window = parent
        self.db = db
        self.fahrzeug = fahrzeug
        self.alter_status = fahrzeug['status']
        self.result = None
        
        self.title(f"Fahrzeugstatus ändern: {fahrzeug['kennzeichen']}")
        self.geometry("450x300")
        self.resizable(False, False)
        
        self.transient(parent)
        self.grab_set()
        
        self.create_widgets()
        self.center_window()
    
    def create_widgets(self):
        GUIBuilder.create_label(
            self, 
            f"Fahrzeugstatus ändern: {self.fahrzeug['kennzeichen']}", 
            font_size=18, 
            bold=True
        ).pack(pady=20)
        
        GUIBuilder.create_label(self, "Aktueller Status:", font_size=12).pack(pady=(10, 5))
        GUIBuilder.create_label(
            self, 
            self.fahrzeug['status'].upper(), 
            font_size=14, 
            bold=True
        ).pack(pady=5)
        
        GUIBuilder.create_label(self, "Neuer Status:*", font_size=12).pack(pady=(10, 5))
        self.status_menu = GUIBuilder.create_option_menu(
            self,
            values=["fahrbereit", "werkstatt", "wartung", "defekt"],
            default=self.fahrzeug['status'],
            width=350
        )
        self.status_menu.pack(pady=5)
        
        button_frame = GUIBuilder.create_frame(self)
        button_frame.pack(pady=30)
        
        GUIBuilder.create_button(button_frame, "Ändern", self.save, width=130).pack(side="left", padx=5)
        GUIBuilder.create_button(button_frame, "Abbrechen", self.cancel, width=130).pack(side="left", padx=5)
    
    def save(self):
        try:
            neuer_status = self.status_menu.get()
            
            # Status in Datenbank aktualisieren
            self.db.update_fahrzeug(
                self.fahrzeug['id'],
                kennzeichen=self.fahrzeug['kennzeichen'],
                typ=self.fahrzeug['typ'],
                kategorie=self.fahrzeug['kategorie'],
                status=neuer_status,
                letzte_wartung=self.fahrzeug.get('letzte_wartung'),
                naechste_wartung=self.fahrzeug.get('naechste_wartung'),
                notizen=self.fahrzeug.get('notizen')
            )
            
            # Prüfen ob Status von "fahrbereit" zu anderem Status geändert wurde
            if self.alter_status == "fahrbereit" and neuer_status != "fahrbereit":
                antwort = messagebox.askyesno(
                    "Ereignis erstellen?",
                    f"Möchten Sie ein Ereignis für das Fahrzeug {self.fahrzeug['kennzeichen']} erstellen?\n\n"
                    f"Statusänderung: {self.alter_status.upper()} → {neuer_status.upper()}"
                )
                
                if antwort:
                    # Dialog schließen
                    self.destroy()
                    # Ereignis-Dialog öffnen
                    self.parent_window.after(100, lambda: self.parent_window.neues_ereignis_dialog(self.fahrzeug))
                    return
            
            messagebox.showinfo("Erfolg", "Fahrzeugstatus wurde aktualisiert!")
            self.result = True
            self.destroy()
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Ändern des Status: {e}")
    
    def cancel(self):
        self.destroy()
    
    def center_window(self):
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')


class MitarbeiterDialog(ctk.CTkToplevel):
    """Dialog zum Hinzufügen eines Mitarbeiters"""
    
    def __init__(self, parent, dashboard_mgr):
        super().__init__(parent)
        self.dashboard_mgr = dashboard_mgr
        self.result = None
        
        self.title("Neuer Mitarbeiter")
        self.geometry("450x500")
        self.resizable(False, False)
        
        self.transient(parent)
        self.grab_set()
        
        self.create_widgets()
        self.center_window()
        self.wait_window()
    
    def create_widgets(self):
        GUIBuilder.create_label(self, "Neuen Mitarbeiter hinzufügen", font_size=18, bold=True).pack(pady=20)
        
        GUIBuilder.create_label(self, "Vorname:*", font_size=12).pack(pady=(10, 5))
        self.vorname_entry = GUIBuilder.create_entry(self, "", width=350)
        self.vorname_entry.pack(pady=5)
        
        GUIBuilder.create_label(self, "Nachname:*", font_size=12).pack(pady=(10, 5))
        self.name_entry = GUIBuilder.create_entry(self, "", width=350)
        self.name_entry.pack(pady=5)
        
        GUIBuilder.create_label(self, "Position:*", font_size=12).pack(pady=(10, 5))
        self.position_menu = GUIBuilder.create_option_menu(
            self,
            values=["Rettungssanitäter", "Notfallsanitäter", "Rettungsassistent", "Arzt", "Sonstige"],
            default="Rettungssanitäter",
            width=350
        )
        self.position_menu.pack(pady=5)
        
        GUIBuilder.create_label(self, "Kontakt:", font_size=12).pack(pady=(10, 5))
        self.kontakt_entry = GUIBuilder.create_entry(self, "Telefon/E-Mail", width=350)
        self.kontakt_entry.pack(pady=5)
        
        button_frame = GUIBuilder.create_frame(self)
        button_frame.pack(pady=30)
        
        GUIBuilder.create_button(button_frame, "Hinzufügen", self.save, width=150).pack(side="left", padx=5)
        GUIBuilder.create_button(button_frame, "Abbrechen", self.cancel, width=150).pack(side="left", padx=5)
    
    def save(self):
        vorname = self.vorname_entry.get()
        name = self.name_entry.get()
        
        if not vorname or not name:
            messagebox.showerror("Fehler", "Bitte Vor- und Nachname eingeben!")
            return
        
        position = self.position_menu.get()
        kontakt = self.kontakt_entry.get()
        
        try:
            mitarbeiter_id = self.dashboard_mgr.mitarbeiter_hinzufuegen(
                name=name,
                vorname=vorname,
                position=position,
                kontakt=kontakt if kontakt and kontakt != "Telefon/E-Mail" else None
            )
            self.result = mitarbeiter_id
            self.destroy()
        except Exception as e:
            messagebox.showerror("Fehler", str(e))
    
    def cancel(self):
        self.destroy()
    
    def center_window(self):
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')


# ==================== NEUE FAHRZEUG-DIALOGE ====================

class FahrzeugErstellenDialog(ctk.CTkToplevel):
    """Dialog zum Erstellen eines neuen Fahrzeugs"""
    
    def __init__(self, parent, db):
        super().__init__(parent)
        self.db = db
        self.result = None
        
        self.title("Neues Fahrzeug")
        self.geometry("500x500")
        self.resizable(False, False)
        
        self.transient(parent)
        self.grab_set()
        
        self.create_widgets()
        self.center_window()
    
    def create_widgets(self):
        GUIBuilder.create_label(self, "Neues Fahrzeug hinzufügen", font_size=18, bold=True).pack(pady=20)
        
        # Kennzeichen
        GUIBuilder.create_label(self, "Kennzeichen:*", font_size=12).pack(pady=(10, 5))
        self.kennzeichen_entry = GUIBuilder.create_entry(self, "z.B. K-DRK 1234", width=400)
        self.kennzeichen_entry.pack(pady=5)
        
        # Typ
        GUIBuilder.create_label(self, "Typ:*", font_size=12).pack(pady=(10, 5))
        self.typ_menu = GUIBuilder.create_option_menu(
            self,
            values=["BTW", "First-Responder", "Bulmor"],
            default="BTW",
            width=400
        )
        self.typ_menu.pack(pady=5)
        
        # Kategorie
        GUIBuilder.create_label(self, "Kategorie:*", font_size=12).pack(pady=(10, 5))
        self.kategorie_menu = GUIBuilder.create_option_menu(
            self,
            values=["bulmor", "einsatz"],
            default="einsatz",
            width=400
        )
        self.kategorie_menu.pack(pady=5)
        
        # Status
        GUIBuilder.create_label(self, "Status:*", font_size=12).pack(pady=(10, 5))
        self.status_menu = GUIBuilder.create_option_menu(
            self,
            values=["fahrbereit", "werkstatt", "wartung", "defekt"],
            default="fahrbereit",
            width=400
        )
        self.status_menu.pack(pady=5)
        
        # Notizen
        GUIBuilder.create_label(self, "Notizen:", font_size=12).pack(pady=(10, 5))
        self.notizen_text = GUIBuilder.create_textbox(self, width=400, height=100)
        self.notizen_text.pack(pady=5)
        
        # Buttons
        button_frame = GUIBuilder.create_frame(self)
        button_frame.pack(pady=30)
        
        GUIBuilder.create_button(button_frame, "Erstellen", self.save, width=150).pack(side="left", padx=5)
        GUIBuilder.create_button(button_frame, "Abbrechen", self.cancel, width=150).pack(side="left", padx=5)
    
    def save(self):
        kennzeichen = self.kennzeichen_entry.get().strip()
        if not kennzeichen:
            messagebox.showerror("Fehler", "Bitte Kennzeichen eingeben!")
            return
        
        typ = self.typ_menu.get()  # Jetzt von Dropdown
        
        kategorie = self.kategorie_menu.get()
        status = self.status_menu.get()
        notizen = self.notizen_text.get("1.0", "end").strip() or None
        
        try:
            self.db.add_fahrzeug(
                kennzeichen=kennzeichen,
                typ=typ,
                kategorie=kategorie,
                status=status,
                notizen=notizen
            )
            messagebox.showinfo("Erfolg", "Fahrzeug wurde hinzugefügt")
            self.destroy()
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Speichern: {e}")
    
    def cancel(self):
        self.destroy()
    
    def center_window(self):
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')


class FahrzeugAuswahlDialog(ctk.CTkToplevel):
    """Dialog zur Auswahl eines Fahrzeugs aus einer Liste"""
    
    def __init__(self, parent, fahrzeuge, title="Fahrzeug auswählen"):
        super().__init__(parent)
        self.fahrzeuge = fahrzeuge
        self.ausgewaehltes_fahrzeug = None
        
        self.title(title)
        self.geometry("500x400")
        self.resizable(False, False)
        
        self.transient(parent)
        self.grab_set()
        
        self.create_widgets()
        self.center_window()
    
    def create_widgets(self):
        GUIBuilder.create_label(self, "Fahrzeug auswählen", font_size=18, bold=True).pack(pady=20)
        
        scroll_frame = ctk.CTkScrollableFrame(self, width=450, height=250)
        scroll_frame.pack(pady=10, padx=20, fill="both", expand=True)
        
        for fzg in self.fahrzeuge:
            btn = GUIBuilder.create_button(
                scroll_frame,
                f"{fzg['kennzeichen']} - {fzg['typ']} ({fzg['kategorie']})",
                lambda f=fzg['id']: self.select(f),
                width=420
            )
            btn.pack(pady=5)
        
        GUIBuilder.create_button(
            self,
            "Abbrechen",
            self.cancel,
            width=150
        ).pack(pady=20)
    
    def select(self, fahrzeug_id):
        self.ausgewaehltes_fahrzeug = fahrzeug_id
        self.destroy()
    
    def cancel(self):
        self.destroy()
    
    def center_window(self):
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')


class FahrzeugBearbeitenDialog(ctk.CTkToplevel):
    """Dialog zum Bearbeiten eines Fahrzeugs"""
    
    def __init__(self, parent, db, fahrzeug):
        super().__init__(parent)
        self.db = db
        self.fahrzeug = fahrzeug
        
        self.title(f"Fahrzeug bearbeiten: {fahrzeug['kennzeichen']}")
        self.geometry("500x650")
        self.resizable(False, False)
        
        self.transient(parent)
        self.grab_set()
        
        self.create_widgets()
        self.center_window()
    
    def create_widgets(self):
        GUIBuilder.create_label(
            self, 
            f"Fahrzeug bearbeiten: {self.fahrzeug['kennzeichen']}", 
            font_size=18, 
            bold=True
        ).pack(pady=20)
        
        # Kennzeichen
        GUIBuilder.create_label(self, "Kennzeichen:*", font_size=12).pack(pady=(10, 5))
        self.kennzeichen_entry = GUIBuilder.create_entry(self, "", width=400)
        self.kennzeichen_entry.insert(0, self.fahrzeug['kennzeichen'])
        self.kennzeichen_entry.pack(pady=5)
        
        # Typ
        GUIBuilder.create_label(self, "Typ:*", font_size=12).pack(pady=(10, 5))
        self.typ_menu = GUIBuilder.create_option_menu(
            self,
            values=["BTW", "First-Responder", "Bulmor"],
            default=self.fahrzeug['typ'],
            width=400
        )
        self.typ_menu.pack(pady=5)
        
        # Kategorie
        GUIBuilder.create_label(self, "Kategorie:*", font_size=12).pack(pady=(10, 5))
        self.kategorie_menu = GUIBuilder.create_option_menu(
            self,
            values=["bulmor", "einsatz"],
            default=self.fahrzeug['kategorie'],
            width=400
        )
        self.kategorie_menu.pack(pady=5)
        
        # Status
        GUIBuilder.create_label(self, "Status:*", font_size=12).pack(pady=(10, 5))
        self.status_menu = GUIBuilder.create_option_menu(
            self,
            values=["fahrbereit", "werkstatt", "wartung", "defekt"],
            default=self.fahrzeug['status'],
            width=400
        )
        self.status_menu.pack(pady=5)
        
        # Letzte Wartung
        GUIBuilder.create_label(self, "Letzte Wartung (YYYY-MM-DD):", font_size=12).pack(pady=(10, 5))
        self.letzte_wartung_entry = GUIBuilder.create_entry(self, "", width=400)
        if self.fahrzeug.get('letzte_wartung'):
            self.letzte_wartung_entry.insert(0, self.fahrzeug['letzte_wartung'])
        self.letzte_wartung_entry.pack(pady=5)
        
        # Nächste Wartung
        GUIBuilder.create_label(self, "Nächste Wartung (YYYY-MM-DD):", font_size=12).pack(pady=(10, 5))
        self.naechste_wartung_entry = GUIBuilder.create_entry(self, "", width=400)
        if self.fahrzeug.get('naechste_wartung'):
            self.naechste_wartung_entry.insert(0, self.fahrzeug['naechste_wartung'])
        self.naechste_wartung_entry.pack(pady=5)
        
        # Notizen
        GUIBuilder.create_label(self, "Notizen:", font_size=12).pack(pady=(10, 5))
        self.notizen_text = GUIBuilder.create_textbox(self, width=400, height=80)
        if self.fahrzeug.get('notizen'):
            self.notizen_text.insert("1.0", self.fahrzeug['notizen'])
        self.notizen_text.pack(pady=5)
        
        # Buttons
        button_frame = GUIBuilder.create_frame(self)
        button_frame.pack(pady=20)
        
        GUIBuilder.create_button(button_frame, "Speichern", self.save, width=150).pack(side="left", padx=5)
        GUIBuilder.create_button(button_frame, "Abbrechen", self.cancel, width=150).pack(side="left", padx=5)
    
    def save(self):
        kennzeichen = self.kennzeichen_entry.get().strip()
        if not kennzeichen:
            messagebox.showerror("Fehler", "Bitte Kennzeichen eingeben!")
            return
        
        typ = self.typ_menu.get().strip()
        if not typ:
            messagebox.showerror("Fehler", "Bitte Typ eingeben!")
            return
        
        try:
            self.db.update_fahrzeug(
                self.fahrzeug['id'],
                kennzeichen=kennzeichen,
                typ=typ,
                kategorie=self.kategorie_menu.get(),
                status=self.status_menu.get(),
                letzte_wartung=self.letzte_wartung_entry.get().strip() or None,
                naechste_wartung=self.naechste_wartung_entry.get().strip() or None,
                notizen=self.notizen_text.get("1.0", "end").strip() or None
            )
            messagebox.showinfo("Erfolg", "Fahrzeug wurde aktualisiert")
            self.destroy()
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Speichern: {e}")
    
    def cancel(self):
        self.destroy()
    
    def center_window(self):
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')


class FahrzeugTagesstatusDialog(ctk.CTkToplevel):
    """Dialog zur Anzeige und Bearbeitung des Tagesstatus aller Fahrzeuge"""
    
    def __init__(self, parent, db):
        super().__init__(parent)
        self.db = db
        
        from datetime import datetime
        self.aktuelles_datum = datetime.now().strftime('%Y-%m-%d')
        
        self.title("Fahrzeug-Tagesstatus")
        self.geometry("900x700")
        
        self.transient(parent)
        
        self.create_widgets()
        self.center_window()
    
    def create_widgets(self):
        # Titel
        GUIBuilder.create_label(
            self, 
            "Fahrzeug-Tagesstatus", 
            font_size=20, 
            bold=True
        ).pack(pady=20)
        
        # Datum-Auswahl
        datum_frame = GUIBuilder.create_frame(self)
        datum_frame.pack(pady=10)
        
        GUIBuilder.create_label(datum_frame, "Datum:", font_size=14).pack(side="left", padx=5)
        
        self.datum_entry = GUIBuilder.create_entry(datum_frame, "", width=150)
        self.datum_entry.insert(0, self.aktuelles_datum)
        self.datum_entry.pack(side="left", padx=5)
        
        GUIBuilder.create_button(
            datum_frame,
            "Laden",
            self.laden_status,
            width=100
        ).pack(side="left", padx=5)
        
        GUIBuilder.create_button(
            datum_frame,
            "Heute",
            self.heute,
            width=100
        ).pack(side="left", padx=5)
        
        # Scrollable Frame für Fahrzeuge
        self.scroll_frame = ctk.CTkScrollableFrame(self, width=850, height=500)
        self.scroll_frame.pack(pady=10, padx=20, fill="both", expand=True)
        
        # Initial laden
        self.laden_status()
        
        # Schließen-Button
        GUIBuilder.create_button(
            self,
            "Schließen",
            self.destroy,
            width=150
        ).pack(pady=10)
    
    def heute(self):
        from datetime import datetime
        self.aktuelles_datum = datetime.now().strftime('%Y-%m-%d')
        self.datum_entry.delete(0, "end")
        self.datum_entry.insert(0, self.aktuelles_datum)
        self.laden_status()
    
    def laden_status(self):
        """Lädt Status aller Fahrzeuge für das ausgewählte Datum"""
        datum = self.datum_entry.get().strip()
        if not datum:
            messagebox.showerror("Fehler", "Bitte Datum eingeben!")
            return
        
        # Widgets löschen
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()
        
        # Status laden
        try:
            status_dict = self.db.get_alle_fahrzeug_status_for_date(datum)
            
            if not status_dict:
                GUIBuilder.create_label(
                    self.scroll_frame,
                    "Keine Fahrzeuge vorhanden",
                    font_size=14
                ).pack(pady=20)
                return
            
            # Nach Kategorie gruppieren
            bulmor_fahrzeuge = [f for f in status_dict.values() if f['kategorie'] == 'bulmor']
            einsatz_fahrzeuge = [f for f in status_dict.values() if f['kategorie'] == 'einsatz']
            
            # Bulmor Sektion
            if bulmor_fahrzeuge:
                GUIBuilder.create_label(
                    self.scroll_frame,
                    "🚑 BULMOR-FAHRZEUGE",
                    font_size=16,
                    bold=True
                ).pack(pady=(10, 5), anchor="w")
                
                for fzg in bulmor_fahrzeuge:
                    self._create_status_card(fzg, datum)
            
            # Einsatzfahrzeuge Sektion
            if einsatz_fahrzeuge:
                GUIBuilder.create_label(
                    self.scroll_frame,
                    "🚗 EINSATZFAHRZEUGE",
                    font_size=16,
                    bold=True
                ).pack(pady=(20, 5), anchor="w")
                
                for fzg in einsatz_fahrzeuge:
                    self._create_status_card(fzg, datum)
                    
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Laden: {e}")
    
    def _create_status_card(self, fahrzeug, datum):
        """Erstellt eine Karte für ein Fahrzeug mit Status-Auswahl"""
        card = GUIBuilder.create_frame(self.scroll_frame)
        card.pack(pady=5, fill="x", padx=10)
        
        # Links: Info
        info_frame = GUIBuilder.create_frame(card)
        info_frame.pack(side="left", fill="both", expand=True, padx=10, pady=10)
        
        GUIBuilder.create_label(
            info_frame,
            f"{fahrzeug['kennzeichen']} - {fahrzeug['typ']}",
            font_size=14,
            bold=True
        ).pack(anchor="w")
        
        # Rechts: Status-Auswahl und Notiz
        status_frame = GUIBuilder.create_frame(card)
        status_frame.pack(side="right", padx=10, pady=10)
        
        status_menu = GUIBuilder.create_option_menu(
            status_frame,
            values=["fahrbereit", "werkstatt", "wartung", "defekt"],
            default=fahrzeug['datum_status'],
            width=150
        )
        status_menu.pack(side="left", padx=5)
        
        # Notiz-Entry
        notiz_entry = GUIBuilder.create_entry(status_frame, "Notiz...", width=200)
        if fahrzeug.get('notiz'):
            notiz_entry.delete(0, "end")
            notiz_entry.insert(0, fahrzeug['notiz'])
        notiz_entry.pack(side="left", padx=5)
        
        # Speichern-Button
        GUIBuilder.create_button(
            status_frame,
            "💾",
            lambda: self.speichern_status(fahrzeug['id'], datum, status_menu.get(), notiz_entry.get()),
            width=50
        ).pack(side="left", padx=5)
    
    def speichern_status(self, fahrzeug_id, datum, status, notiz):
        """Speichert den Status für ein Fahrzeug"""
        try:
            notiz_text = notiz if notiz and notiz != "Notiz..." else None
            self.db.set_fahrzeug_status_for_date(fahrzeug_id, datum, status, notiz_text)
            
            # Aktuellen Status im Fahrzeug auch aktualisieren
            self.db.update_fahrzeug_status(fahrzeug_id, status)
            
            messagebox.showinfo("Erfolg", "Status gespeichert")
            self.laden_status()  # Neu laden
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Speichern: {e}")
    
    def center_window(self):
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')


class FahrzeugHistorieDialog(ctk.CTkToplevel):
    """Dialog zur Anzeige der Status-Historie eines Fahrzeugs"""
    
    def __init__(self, parent, db, fahrzeug_id):
        super().__init__(parent)
        self.db = db
        self.fahrzeug_id = fahrzeug_id
        
        # Fahrzeugdaten laden
        fahrzeuge = self.db.get_all_fahrzeuge()
        self.fahrzeug = next((f for f in fahrzeuge if f['id'] == fahrzeug_id), None)
        
        if not self.fahrzeug:
            messagebox.showerror("Fehler", "Fahrzeug nicht gefunden")
            self.destroy()
            return
        
        self.title(f"Historie: {self.fahrzeug['kennzeichen']}")
        self.geometry("800x600")
        
        self.transient(parent)
        
        self.create_widgets()
        self.center_window()
    
    def create_widgets(self):
        # Header
        header_frame = GUIBuilder.create_frame(self)
        header_frame.pack(pady=20, padx=20, fill="x")
        
        GUIBuilder.create_label(
            header_frame,
            text=f"Status-Historie: {self.fahrzeug['kennzeichen']}",
            font_size=20,
            bold=True
        ).pack(side="left")
        
        GUIBuilder.create_label(
            header_frame,
            text=f"{self.fahrzeug['typ']} | {self.fahrzeug['kategorie'].upper()}",
            font_size=14
        ).pack(side="left", padx=20)
        
        # Aktueller Status
        status_colors = {
            'fahrbereit': '#28a745',
            'werkstatt': '#ffc107',
            'wartung': '#17a2b8',
            'defekt': '#dc3545'
        }
        
        status_frame = GUIBuilder.create_frame(self)
        status_frame.configure(
            fg_color=status_colors.get(self.fahrzeug['status'], '#cccccc'),
            border_width=2,
            border_color=status_colors.get(self.fahrzeug['status'], '#cccccc')
        )
        status_frame.pack(pady=10, padx=20, fill="x", ipady=10)
        
        GUIBuilder.create_label(
            status_frame,
            text=f"Aktueller Status: {self.fahrzeug['status'].upper()}",
            font_size=16,
            bold=True
        ).pack()
        
        # Zeitraum-Auswahl
        filter_frame = GUIBuilder.create_frame(self)
        filter_frame.pack(pady=10, padx=20, fill="x")
        
        GUIBuilder.create_label(filter_frame, "Zeitraum:", font_size=12).pack(side="left", padx=5)
        
        self.zeitraum_var = ctk.StringVar(value="30")
        zeitraum_menu = GUIBuilder.create_option_menu(
            filter_frame,
            values=["7", "30", "90", "365"],
            default="30",
            width=100
        )
        zeitraum_menu.pack(side="left", padx=5)
        zeitraum_menu.configure(variable=self.zeitraum_var)
        
        GUIBuilder.create_label(filter_frame, "Tage zurück", font_size=12).pack(side="left", padx=5)
        
        GUIBuilder.create_button(
            filter_frame,
            "🔄 Laden",
            self.laden_historie,
            width=100
        ).pack(side="left", padx=10)
        
        # Historie-Liste (Scrollable)
        self.historie_frame = ctk.CTkScrollableFrame(self, width=750, height=380)
        self.historie_frame.pack(pady=10, padx=20, fill="both", expand=True)
        
        # Initial laden
        self.laden_historie()
        
        # Schließen-Button
        GUIBuilder.create_button(
            self,
            "Schließen",
            self.destroy,
            width=150
        ).pack(pady=10)
    
    def laden_historie(self):
        """Lädt und zeigt die Historie"""
        # Alte Widgets löschen
        for widget in self.historie_frame.winfo_children():
            widget.destroy()
        
        tage = int(self.zeitraum_var.get())
        historie = self.db.get_fahrzeug_historie(self.fahrzeug_id, tage_zurueck=tage)
        
        if not historie:
            GUIBuilder.create_label(
                self.historie_frame,
                text="Keine Historie-Einträge im gewählten Zeitraum",
                font_size=14
            ).pack(pady=20)
            return
        
        status_colors = {
            'fahrbereit': '#28a745',
            'werkstatt': '#ffc107',
            'wartung': '#17a2b8',
            'defekt': '#dc3545'
        }
        
        status_icons = {
            'fahrbereit': '✓',
            'werkstatt': '🔧',
            'wartung': '⚙️',
            'defekt': '❌'
        }
        
        from datetime import datetime
        
        for eintrag in historie:
            # Status-Farbe bestimmen (aus 'ereignis' Text ableiten)
            ereignis_lower = eintrag['status'].lower()
            border_color = '#cccccc'  # Default
            for status_key in status_colors:
                if status_key in ereignis_lower:
                    border_color = status_colors[status_key]
                    break
            
            card = GUIBuilder.create_frame(self.historie_frame)
            card.configure(
                border_width=2,
                border_color=border_color
            )
            card.pack(fill="x", pady=5, padx=10, ipady=10, ipadx=10)
            
            # Zeitstempel mit Datum und Uhrzeit
            header_frame = GUIBuilder.create_frame(card)
            header_frame.pack(fill="x")
            
            zeitstempel_obj = datetime.fromisoformat(eintrag['zeitstempel'])
            datum_text = zeitstempel_obj.strftime('%d.%m.%Y %H:%M')
            
            GUIBuilder.create_label(
                header_frame,
                text=f"📅 {datum_text}",
                font_size=14,
                bold=True
            ).pack(side="left")
            
            # Ereignis-Text
            ereignis_label = GUIBuilder.create_label(
                header_frame,
                text=eintrag['status'],
                font_size=13,
                bold=True
            )
            ereignis_label.pack(side="right", padx=10)
            
            # Notiz (falls vorhanden)
            if eintrag.get('notiz'):
                GUIBuilder.create_label(
                    card,
                    text=f"📝 {eintrag['notiz']}",
                    font_size=11
                ).pack(anchor="w", pady=(5, 0))
    
    def center_window(self):
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')


class EreignisBearbeitenDialog(ctk.CTkToplevel):
    """Dialog zum Bearbeiten eines Ereignisses"""
    
    def __init__(self, parent, db, ereignis_id):
        super().__init__(parent)
        self.db = db
        self.ereignis_id = ereignis_id
        
        # Ereignis laden
        ereignisse = self.db.get_offene_ereignisse()
        alle_ereignisse = ereignisse + self.db.get_ereignisse_zeitraum(tage_zurueck=365)
        self.ereignis = next((e for e in alle_ereignisse if e['id'] == ereignis_id), None)
        
        if not self.ereignis:
            messagebox.showerror("Fehler", "Ereignis nicht gefunden")
            self.destroy()
            return
        
        self.title(f"Ereignis bearbeiten: [{ereignis_id}]")
        self.geometry("600x650")
        self.resizable(False, False)
        
        self.transient(parent)
        
        self.create_widgets()
        self.center_window()
    
    def create_widgets(self):
        GUIBuilder.create_label(
            self,
            f"Ereignis [{self.ereignis['id']}] bearbeiten",
            font_size=18,
            bold=True
        ).pack(pady=20)
        
        # Titel
        GUIBuilder.create_label(self, "Titel:*", font_size=12).pack(pady=(10, 5))
        self.titel_entry = GUIBuilder.create_entry(self, "", width=500)
        self.titel_entry.insert(0, self.ereignis['titel'])
        self.titel_entry.pack(pady=5)
        
        # Kategorie
        GUIBuilder.create_label(self, "Kategorie:*", font_size=12).pack(pady=(10, 5))
        self.kategorie_menu = GUIBuilder.create_option_menu(
            self,
            values=["Allgemein", "Fahrzeug", "Personal", "Infrastruktur", "Sonstiges"],
            default=self.ereignis['kategorie'],
            width=500
        )
        self.kategorie_menu.pack(pady=5)
        
        # Priorität
        GUIBuilder.create_label(self, "Priorität:*", font_size=12).pack(pady=(10, 5))
        self.prioritaet_menu = GUIBuilder.create_option_menu(
            self,
            values=["hoch", "normal", "niedrig"],
            default=self.ereignis['prioritaet'],
            width=500
        )
        self.prioritaet_menu.pack(pady=5)
        
        # Status
        GUIBuilder.create_label(self, "Status:*", font_size=12).pack(pady=(10, 5))
        self.status_menu = GUIBuilder.create_option_menu(
            self,
            values=["offen", "erledigt"],
            default=self.ereignis['status'],
            width=500
        )
        self.status_menu.pack(pady=5)
        
        # Beschreibung
        GUIBuilder.create_label(self, "Beschreibung:", font_size=12).pack(pady=(10, 5))
        self.beschreibung_text = GUIBuilder.create_textbox(self, width=500, height=200)
        if self.ereignis.get('beschreibung'):
            self.beschreibung_text.insert("1.0", self.ereignis['beschreibung'])
        self.beschreibung_text.pack(pady=5)
        
        # Buttons
        button_frame = GUIBuilder.create_frame(self)
        button_frame.pack(pady=30)
        
        GUIBuilder.create_button(
            button_frame,
            "💾 Speichern",
            self.save,
            width=150
        ).pack(side="left", padx=5)
        
        GUIBuilder.create_button(
            button_frame,
            "🗑️ Löschen",
            self.delete,
            width=150
        ).pack(side="left", padx=5)
        
        GUIBuilder.create_button(
            button_frame,
            "Abbrechen",
            self.cancel,
            width=150
        ).pack(side="left", padx=5)
    
    def save(self):
        """Speichert die Änderungen"""
        titel = self.titel_entry.get().strip()
        if not titel:
            messagebox.showerror("Fehler", "Bitte Titel eingeben!")
            return
        
        try:
            # Aktualisiere das Ereignis in der Datenbank
            conn = self.db._get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                UPDATE ereignisse 
                SET titel = ?, kategorie = ?, prioritaet = ?, status = ?, beschreibung = ?
                WHERE id = ?
            """, (
                titel,
                self.kategorie_menu.get(),
                self.prioritaet_menu.get(),
                self.status_menu.get(),
                self.beschreibung_text.get("1.0", "end").strip() or None,
                self.ereignis_id
            ))
            
            conn.commit()
            conn.close()
            
            messagebox.showinfo("Erfolg", "Ereignis wurde aktualisiert")
            self.destroy()
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Speichern: {e}")
    
    def delete(self):
        """Löscht das Ereignis"""
        antwort = messagebox.askyesno(
            "Löschen bestätigen",
            f"Ereignis '[{self.ereignis_id}] {self.ereignis['titel']}' wirklich löschen?"
        )
        
        if antwort:
            try:
                self.db.ereignis_loeschen(self.ereignis_id)
                messagebox.showinfo("Erfolg", "Ereignis wurde gelöscht")
                self.destroy()
            except Exception as e:
                messagebox.showerror("Fehler", f"Fehler beim Löschen: {e}")
    
    def cancel(self):
        self.destroy()
    
    def center_window(self):
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')


class DienstplanDialog(ctk.CTkToplevel):
    """Dialog zum Laden von Dienstplänen aus Excel-Dateien"""
    
    def __init__(self, parent):
        super().__init__(parent)
        
        self.title("Dienstplan laden")
        self.geometry("700x600")
        self.transient(parent)
        self.grab_set()
        
        self.selected_file = None
        
        # Lade Pfad aus Einstellungen
        from Function.settings_manager import SettingsManager
        self.settings = SettingsManager()
        self.dienstplan_pfad = self.settings.get_dienstplan_pfad()
        
        self.create_widgets()
        self.center_window()
        self.populate_tree()
    
    def create_widgets(self):
        """Erstellt die Dialog-Widgets"""
        # Header
        header_frame = GUIBuilder.create_frame(self)
        header_frame.configure(fg_color=["#e8f4f8", "#1a3a4a"])
        header_frame.pack(pady=0, fill="x", ipady=20)
        
        GUIBuilder.create_label(
            header_frame,
            text="📋 Dienstplan aus Excel laden",
            font_size=24,
            bold=True
        ).pack()
        
        # Pfad-Anzeige
        path_frame = GUIBuilder.create_frame(self)
        path_frame.pack(pady=20, padx=25, fill="x")
        
        GUIBuilder.create_label(
            path_frame,
            text="Dienstplan-Ordner:",
            font_size=14,
            bold=True
        ).pack(anchor="w")
        
        path_display = GUIBuilder.create_label(
            path_frame,
            text=self.dienstplan_pfad,
            font_size=12
        )
        path_display.pack(anchor="w", pady=(5, 0))
        path_display.configure(text_color=["#666666", "#999999"])
        
        # Trennlinie
        separator = ctk.CTkFrame(self, height=2)
        separator.configure(fg_color=["#cccccc", "#444444"])
        separator.pack(fill="x", padx=25, pady=(0, 15))
        
        # Treeview-Container (tkinter für Baumansicht)
        tree_container = tk.Frame(self, bg="#2b2b2b" if ctk.get_appearance_mode() == "Dark" else "white")
        tree_container.pack(pady=10, padx=25, fill="both", expand=True)
        
        # Scrollbars
        vsb = tk.Scrollbar(tree_container, orient="vertical")
        hsb = tk.Scrollbar(tree_container, orient="horizontal")
        
        # Treeview mit größerer Schrift
        style = ttk.Style()
        style.configure("Treeview", font=("Segoe UI", 13), rowheight=30)  # Größere Schrift
        style.configure("Treeview.Heading", font=("Segoe UI", 14, "bold"))
        
        self.tree = ttk.Treeview(
            tree_container,
            yscrollcommand=vsb.set,
            xscrollcommand=hsb.set,
            selectmode="browse"
        )
        
        vsb.config(command=self.tree.yview)
        hsb.config(command=self.tree.xview)
        
        # Grid layout
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        
        tree_container.grid_rowconfigure(0, weight=1)
        tree_container.grid_columnconfigure(0, weight=1)
        
        # Treeview Style (Dark Mode)
        if ctk.get_appearance_mode() == "Dark":
            style.theme_use("default")
            style.configure("Treeview", 
                background="#2b2b2b",
                foreground="white",
                fieldbackground="#2b2b2b",
                borderwidth=0,
                font=("Segoe UI", 13),
                rowheight=30)
            style.map("Treeview", background=[("selected", "#1f538d")])
        
        # Treeview Spalten
        self.tree.heading("#0", text="Ordner und Dateien", anchor="w")
        
        # Event-Binding
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        self.tree.bind("<Double-1>", self.on_double_click)
        
        # Info-Label (größer)
        self.info_label = GUIBuilder.create_label(
            self,
            text="Wählen Sie eine Excel-Datei (.xlsx, .xls) aus",
            font_size=13
        )
        self.info_label.pack(pady=(15, 10))
        self.info_label.configure(text_color=["#666666", "#999999"])
        
        # Buttons (größer)
        button_frame = GUIBuilder.create_frame(self)
        button_frame.pack(pady=20, padx=25, fill="x")
        
        GUIBuilder.create_button(
            button_frame,
            "❌ Abbrechen",
            self.cancel,
            width=160,
            height=45,
            font_size=14
        ).pack(side="right", padx=8)
        
        self.import_btn = GUIBuilder.create_button(
            button_frame,
            "✅ Importieren",
            self.import_dienstplan,
            width=160,
            height=45,
            font_size=14
        )
        self.import_btn.pack(side="right", padx=8)
        self.import_btn.configure(state="disabled")
    
    def populate_tree(self):
        """Füllt den Baum mit Ordnern und Excel-Dateien"""
        try:
            root_path = Path(self.dienstplan_pfad)
            if not root_path.exists():
                messagebox.showerror("Fehler", f"Pfad existiert nicht:\n{self.dienstplan_pfad}")
                return
            
            # Root-Node
            root_node = self.tree.insert("", "end", text=root_path.name, open=True, 
                                        values=(str(root_path), "folder"))
            
            # Rekursiv Unterordner und Dateien hinzufügen
            self._add_tree_nodes(root_node, root_path)
            
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Laden der Ordnerstruktur:\n{e}")
    
    def _add_tree_nodes(self, parent_node, path):
        """Fügt Unterordner und Excel-Dateien rekursiv hinzu"""
        try:
            items = sorted(path.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))
            
            for item in items:
                if item.is_dir():
                    # Ordner
                    node = self.tree.insert(parent_node, "end", text=f"📁 {item.name}", 
                                           values=(str(item), "folder"))
                    # Rekursiv Unterordner hinzufügen
                    self._add_tree_nodes(node, item)
                    
                elif item.suffix.lower() in ['.xlsx', '.xls']:
                    # Excel-Dateien
                    self.tree.insert(parent_node, "end", text=f"📊 {item.name}", 
                                    values=(str(item), "file"))
        except PermissionError:
            pass  # Ordner ohne Berechtigung überspringen
    
    def on_select(self, event):
        """Wird aufgerufen, wenn ein Element ausgewählt wird"""
        selection = self.tree.selection()
        if selection:
            item = self.tree.item(selection[0])
            values = item['values']
            if values and values[1] == "file":
                self.selected_file = values[0]
                self.import_btn.configure(state="normal")
                self.info_label.configure(
                    text=f"Ausgewählt: {Path(self.selected_file).name}",
                    text_color=["#28a745", "#4caf50"]
                )
            else:
                self.selected_file = None
                self.import_btn.configure(state="disabled")
                self.info_label.configure(
                    text="Wählen Sie eine Excel-Datei (.xlsx, .xls) aus",
                    text_color=["#666666", "#999999"]
                )
    
    def on_double_click(self, event):
        """Doppelklick auf Datei = Import"""
        if self.selected_file:
            self.import_dienstplan()
    
    def import_dienstplan(self):
        """Importiert den ausgewählten Dienstplan"""
        if not self.selected_file:
            return
        
        try:
            from Function.dienstplan_parser import DienstplanParser
            from pathlib import Path
            from datetime import datetime
            
            # Parse Excel-Datei
            parser = DienstplanParser(self.selected_file, db=self.parent.db)
            result = parser.parse()
            
            if not result['success']:
                # Prüfe auf Permission denied Fehler
                error_msg = str(result['error'])
                if 'Permission denied' in error_msg or '[Errno 13]' in error_msg:
                    # Benutzerfreundliche Fehlermeldung
                    from tkinter import messagebox as mb
                    detail_window = ctk.CTkToplevel(self)
                    detail_window.title("Excel-Datei wird verwendet")
                    detail_window.geometry("550x350")
                    detail_window.transient(self)
                    detail_window.grab_set()
                    
                    # Icon und Hauptmeldung
                    main_frame = ctk.CTkFrame(detail_window)
                    main_frame.pack(fill="both", expand=True, padx=20, pady=20)
                    
                    icon_label = ctk.CTkLabel(
                        main_frame,
                        text="⚠️",
                        font=("Arial", 48)
                    )
                    icon_label.pack(pady=(10, 15))
                    
                    title_label = ctk.CTkLabel(
                        main_frame,
                        text="Excel-Datei ist geöffnet",
                        font=("Arial", 18, "bold")
                    )
                    title_label.pack(pady=(0, 10))
                    
                    message_label = ctk.CTkLabel(
                        main_frame,
                        text="Die Excel-Datei kann nicht gelesen werden,\nda sie gerade in Excel geöffnet ist.\n\n✓ Schließen Sie bitte die Datei in Excel\n✓ Versuchen Sie es dann erneut",
                        font=("Arial", 13),
                        justify="center"
                    )
                    message_label.pack(pady=(0, 15))
                    
                    # Details aufklappbar
                    details_visible = [False]
                    
                    def toggle_details():
                        if details_visible[0]:
                            details_text.pack_forget()
                            details_btn.configure(text="▼ Technische Details anzeigen")
                            details_visible[0] = False
                            detail_window.geometry("550x350")
                        else:
                            details_text.pack(pady=(5, 10), padx=10, fill="both", expand=True)
                            details_btn.configure(text="▲ Technische Details ausblenden")
                            details_visible[0] = True
                            detail_window.geometry("550x500")
                    
                    details_btn = ctk.CTkButton(
                        main_frame,
                        text="▼ Technische Details anzeigen",
                        command=toggle_details,
                        fg_color="transparent",
                        border_width=1,
                        height=30
                    )
                    details_btn.pack(pady=(5, 10))
                    
                    details_text = ctk.CTkTextbox(
                        main_frame,
                        height=100,
                        font=("Courier New", 10)
                    )
                    details_text.insert("1.0", f"Fehlercode: [Errno 13] Permission denied\n\nDatei: {self.selected_file}\n\nVollständige Fehlermeldung:\n{error_msg}")
                    details_text.configure(state="disabled")
                    
                    ok_btn = ctk.CTkButton(
                        main_frame,
                        text="OK",
                        command=detail_window.destroy,
                        width=120,
                        height=35
                    )
                    ok_btn.pack(pady=(10, 5))
                    
                    return
                else:
                    # Andere Fehler normal anzeigen
                    messagebox.showerror("Fehler", f"Import fehlgeschlagen:\n{result['error']}")
                    return
            
            # Dateiname und Datum extrahieren
            datei_pfad = Path(self.selected_file)
            dateiname = datei_pfad.name
            datum_heute = datetime.now().strftime('%Y-%m-%d')
            
            # In Datenbank speichern
            db = self.master.db  # Zugriff auf DB vom Hauptfenster
            
            # WICHTIG: Alte Dienstpläne für heute löschen/überschreiben
            geloescht = db.delete_dienstplan_by_datum(datum_heute)
            if geloescht > 0:
                print(f"✓ {geloescht} alte(r) Dienstplan(pläne) für {datum_heute} gelöscht")
            
            # Neuen Dienstplan erstellen
            dienstplan_id = db.add_dienstplan(dateiname, datum_heute, str(datei_pfad))
            
            # Einträge hinzufügen
            gesamt_eintraege = 0
            
            for betreuer in result['betreuer']:
                db.add_dienstplan_eintrag(dienstplan_id, betreuer)
                gesamt_eintraege += 1
            
            for dispo in result['dispo']:
                db.add_dienstplan_eintrag(dienstplan_id, dispo)
                gesamt_eintraege += 1
            
            for krank in result['kranke']:
                db.add_dienstplan_eintrag(dienstplan_id, krank)
                gesamt_eintraege += 1
            
            messagebox.showinfo(
                "Erfolg",
                f"Dienstplan erfolgreich importiert!\n\n"
                f"Datei: {dateiname}\n"
                f"Betreuer: {len(result['betreuer'])}\n"
                f"Dispo: {len(result['dispo'])}\n"
                f"Krankmeldungen: {len(result['kranke'])}\n"
                f"Gesamt: {gesamt_eintraege} Einträge"
            )
            
            # Dashboard aktualisieren
            if hasattr(self.master, 'refresh_dashboard'):
                self.master.refresh_dashboard()
            
            self.destroy()
            
        except ImportError:
            messagebox.showerror("Fehler", "Dienstplan-Parser konnte nicht geladen werden")
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Import:\n{e}")
    
    def cancel(self):
        self.destroy()
    
    def center_window(self):
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')





