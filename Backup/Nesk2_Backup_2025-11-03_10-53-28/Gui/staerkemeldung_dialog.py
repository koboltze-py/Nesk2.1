"""
Dialog für Stärkemeldung-Export mit Vorschau und Bearbeitung
"""
import customtkinter as ctk
from tkinter import messagebox, filedialog
from datetime import datetime
from tkcalendar import DateEntry


class StaerkemeldungAuswahlDialog(ctk.CTkToplevel):
    """Auswahl-Dialog: Mitarbeiter aussortieren oder manuell hinzufügen?"""
    
    def __init__(self, parent, dienstplan_data):
        super().__init__(parent)
        
        self.title("Stärkemeldung - Modus wählen")
        self.geometry("550x350")
        self.transient(parent)
        self.grab_set()
        
        self.dienstplan_data = dienstplan_data
        self.result = None  # 'aussortieren' oder 'manuell'
        
        self.create_widgets()
        self.center_window()
    
    def create_widgets(self):
        """Erstellt Dialog-Widgets"""
        # Header
        header_frame = ctk.CTkFrame(self, fg_color=["#e8f4f8", "#1a3a4a"])
        header_frame.pack(pady=0, fill="x", ipady=20)
        
        ctk.CTkLabel(
            header_frame,
            text="📄 Stärkemeldung erstellen",
            font=("Segoe UI", 24, "bold")
        ).pack()
        
        # Info
        info_frame = ctk.CTkFrame(self)
        info_frame.pack(pady=30, padx=30, fill="both", expand=True)
        
        ctk.CTkLabel(
            info_frame,
            text="Wie möchten Sie die Mitarbeiterliste bearbeiten?",
            font=("Segoe UI", 15),
            wraplength=450
        ).pack(pady=20)
        
        # Button 1: Aus Dienstplan aussortieren
        btn_aussortieren = ctk.CTkButton(
            info_frame,
            text="📋 Aus Dienstplan aussortieren\n(Mitarbeiter aus dem geladenen Dienstplan entfernen)",
            command=self.waehle_aussortieren,
            width=450,
            height=70,
            font=("Segoe UI", 14, "bold"),
            fg_color="#17a2b8",
            hover_color="#138496"
        )
        btn_aussortieren.pack(pady=10)
        
        # Button 2: Manuell erstellen
        btn_manuell = ctk.CTkButton(
            info_frame,
            text="✏️ Manuell hinzufügen\n(Leere Liste - Mitarbeiter selbst hinzufügen)",
            command=self.waehle_manuell,
            width=450,
            height=70,
            font=("Segoe UI", 14, "bold"),
            fg_color="#28a745",
            hover_color="#218838"
        )
        btn_manuell.pack(pady=10)
        
        # Abbrechen
        ctk.CTkButton(
            info_frame,
            text="❌ Abbrechen",
            command=self.destroy,
            width=150,
            height=40,
            font=("Segoe UI", 12),
            fg_color="#dc3545",
            hover_color="#c82333"
        ).pack(pady=20)
    
    def waehle_aussortieren(self):
        """Wählt Aussortier-Modus"""
        self.result = 'aussortieren'
        self.destroy()
    
    def waehle_manuell(self):
        """Wählt Manuell-Modus"""
        self.result = 'manuell'
        self.destroy()
    
    def center_window(self):
        """Zentriert das Fenster"""
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')


class StaerkemeldungExportDialog(ctk.CTkToplevel):
    """Dialog zur Konfiguration und Vorschau des Stärkemeldung-Exports"""
    
    def __init__(self, parent, dienstplan_data, modus='aussortieren', parser=None, settings_mgr=None):
        super().__init__(parent)
        
        self.title("Stärkemeldung exportieren")
        self.geometry("900x750")
        self.transient(parent)
        self.parent_window = parent
        self.parser = parser  # Parser für Export-Konfiguration
        self.settings_mgr = settings_mgr  # SettingsManager für Pfade
        
        # Daten je nach Modus
        if modus == 'manuell':
            # Leere Listen - Benutzer fügt manuell hinzu
            self.dispo_liste = []
            self.betreuer_liste = []
        else:
            # Aussortieren - Dienstplan laden (Kranke ausschließen)
            if dienstplan_data is None:
                dienstplan_data = {}
            
            # Sichere Extraktion mit None-Check und Fehlerprotokoll
            fehlerhafte_eintraege = []
            
            kranke = dienstplan_data.get('kranke', [])
            kranke_ids = []
            for k in kranke:
                if k and isinstance(k, dict) and 'id' in k:
                    kranke_ids.append(k['id'])
                elif k:
                    fehlerhafte_eintraege.append(f"Kranker Eintrag ohne ID: {k}")
            
            dispo_raw = dienstplan_data.get('dispo', [])
            betreuer_raw = dienstplan_data.get('betreuer', [])
            
            # Filtere None-Einträge und Kranke, protokolliere Fehler
            self.dispo_liste = []
            for m in dispo_raw:
                if not m:
                    fehlerhafte_eintraege.append("Dispo: None-Eintrag gefunden")
                elif not isinstance(m, dict):
                    fehlerhafte_eintraege.append(f"Dispo: Kein Dictionary: {type(m)}")
                elif 'id' not in m:
                    fehlerhafte_eintraege.append(f"Dispo: Eintrag ohne ID: {m.get('anzeigename', 'Unbekannt')}")
                elif m['id'] not in kranke_ids:
                    self.dispo_liste.append(m)
            
            self.betreuer_liste = []
            for m in betreuer_raw:
                if not m:
                    fehlerhafte_eintraege.append("Betreuer: None-Eintrag gefunden")
                elif not isinstance(m, dict):
                    fehlerhafte_eintraege.append(f"Betreuer: Kein Dictionary: {type(m)}")
                elif 'id' not in m:
                    fehlerhafte_eintraege.append(f"Betreuer: Eintrag ohne ID: {m.get('anzeigename', 'Unbekannt')}")
                elif m['id'] not in kranke_ids:
                    self.betreuer_liste.append(m)
            
            # Warnung anzeigen wenn fehlerhafte Einträge gefunden wurden
            if fehlerhafte_eintraege:
                from tkinter import messagebox
                fehler_text = "\n".join(fehlerhafte_eintraege[:10])  # Max 10 Fehler
                if len(fehlerhafte_eintraege) > 10:
                    fehler_text += f"\n\n... und {len(fehlerhafte_eintraege) - 10} weitere Fehler"
                
                messagebox.showwarning(
                    "Fehlerhafte Dienstplan-Einträge",
                    f"⚠️ {len(fehlerhafte_eintraege)} fehlerhafte Einträge gefunden und übersprungen:\n\n{fehler_text}\n\n✓ {len(self.dispo_liste)} Dispo und {len(self.betreuer_liste)} Betreuer erfolgreich geladen."
                )
        
        # Standardwerte
        self.von_datum = datetime.now()
        self.bis_datum = datetime.now()
        self.pax_zahl = ctk.StringVar(value="0")
        
        self.create_widgets()
        self.center_window()
        self.update_vorschau()
    
    def create_widgets(self):
        """Erstellt Dialog-Widgets"""
        # Header
        header_frame = ctk.CTkFrame(self, fg_color=["#e8f4f8", "#1a3a4a"])
        header_frame.pack(pady=0, fill="x", ipady=15)
        
        ctk.CTkLabel(
            header_frame,
            text="📄 Stärkemeldung exportieren",
            font=("Segoe UI", 22, "bold")
        ).pack()
        
        # Eingabebereich
        input_frame = ctk.CTkFrame(self)
        input_frame.pack(pady=20, padx=25, fill="x")
        
        # Datumsbereich
        datum_frame = ctk.CTkFrame(input_frame)
        datum_frame.pack(pady=10, fill="x")
        
        ctk.CTkLabel(
            datum_frame,
            text="Zeitraum:",
            font=("Segoe UI", 14, "bold")
        ).pack(side="left", padx=(10, 20))
        
        ctk.CTkLabel(datum_frame, text="Von:", font=("Segoe UI", 12)).pack(side="left", padx=5)
        
        try:
            self.von_entry = DateEntry(
                datum_frame,
                width=12,
                background='darkblue',
                foreground='white',
                borderwidth=2,
                date_pattern='dd.mm.yyyy',
                font=("Segoe UI", 11)
            )
            self.von_entry.pack(side="left", padx=5)
        except:
            # Fallback wenn tkcalendar nicht verfügbar
            self.von_entry = ctk.CTkEntry(datum_frame, width=120)
            self.von_entry.insert(0, datetime.now().strftime("%d.%m.%Y"))
            self.von_entry.pack(side="left", padx=5)
        
        ctk.CTkLabel(datum_frame, text="Bis:", font=("Segoe UI", 12)).pack(side="left", padx=5)
        
        try:
            self.bis_entry = DateEntry(
                datum_frame,
                width=12,
                background='darkblue',
                foreground='white',
                borderwidth=2,
                date_pattern='dd.mm.yyyy',
                font=("Segoe UI", 11)
            )
            self.bis_entry.pack(side="left", padx=5)
        except:
            self.bis_entry = ctk.CTkEntry(datum_frame, width=120)
            self.bis_entry.insert(0, datetime.now().strftime("%d.%m.%Y"))
            self.bis_entry.pack(side="left", padx=5)
        
        # PAX-Zahl
        pax_frame = ctk.CTkFrame(input_frame)
        pax_frame.pack(pady=10, fill="x")
        
        ctk.CTkLabel(
            pax_frame,
            text="Passagierzahl (PAX):",
            font=("Segoe UI", 14, "bold")
        ).pack(side="left", padx=(10, 20))
        
        self.pax_entry = ctk.CTkEntry(
            pax_frame,
            textvariable=self.pax_zahl,
            width=150,
            font=("Segoe UI", 13)
        )
        self.pax_entry.pack(side="left", padx=5)
        
        # Vorschau-Button
        ctk.CTkButton(
            input_frame,
            text="🔄 Vorschau aktualisieren",
            command=self.update_vorschau,
            font=("Segoe UI", 12),
            height=35
        ).pack(pady=15)
        
        # Mitarbeiter-Vorschau
        vorschau_label = ctk.CTkLabel(
            self,
            text="Mitarbeiter im Export:",
            font=("Segoe UI", 16, "bold")
        )
        vorschau_label.pack(pady=(10, 5))
        
        # Scrollable Frame für Mitarbeiterliste
        self.vorschau_scroll = ctk.CTkScrollableFrame(
            self,
            width=850,
            height=350
        )
        self.vorschau_scroll.pack(pady=10, padx=25, fill="both", expand=True)
        
        # Button-Frame
        button_frame = ctk.CTkFrame(self)
        button_frame.pack(pady=20, padx=25, fill="x")
        
        ctk.CTkButton(
            button_frame,
            text="❌ Abbrechen",
            command=self.destroy,
            width=140,
            height=45,
            font=("Segoe UI", 14)
        ).pack(side="right", padx=8)
        
        ctk.CTkButton(
            button_frame,
            text="➕ Mitarbeiter hinzufügen",
            command=self.add_mitarbeiter,
            width=200,
            height=45,
            font=("Segoe UI", 14),
            fg_color="#17a2b8",
            hover_color="#138496"
        ).pack(side="right", padx=8)
        
        ctk.CTkButton(
            button_frame,
            text="💾 Word exportieren",
            command=self.export_word,
            width=180,
            height=45,
            font=("Segoe UI", 14),
            fg_color="#28a745",
            hover_color="#218838"
        ).pack(side="right", padx=8)
    
    def update_vorschau(self):
        """Aktualisiert die Mitarbeiter-Vorschau"""
        # Alte Widgets löschen
        for widget in self.vorschau_scroll.winfo_children():
            widget.destroy()
        
        # Filtere None-Einträge aus den Listen
        self.dispo_liste = [p for p in self.dispo_liste if p and isinstance(p, dict)]
        self.betreuer_liste = [p for p in self.betreuer_liste if p and isinstance(p, dict)]
        
        # Disposition
        if self.dispo_liste:
            dispo_header = ctk.CTkFrame(self.vorschau_scroll, fg_color=["#d1ecf1", "#1a3a4a"])
            dispo_header.pack(pady=(5, 8), fill="x", ipady=8)
            
            ctk.CTkLabel(
                dispo_header,
                text=f"📱 DISPOSITION ({len(self.dispo_liste)})",
                font=("Segoe UI", 14, "bold")
            ).pack()
            
            for person in self.dispo_liste:
                if person and isinstance(person, dict):  # Zusätzlicher Check
                    self._create_person_row(self.vorschau_scroll, person, "dispo")
        
        # Betreuer
        if self.betreuer_liste:
            betreuer_header = ctk.CTkFrame(self.vorschau_scroll, fg_color=["#fff3cd", "#4a3a1a"])
            betreuer_header.pack(pady=(15, 8), fill="x", ipady=8)
            
            ctk.CTkLabel(
                betreuer_header,
                text=f"👥 BEHINDERTENBETREUER ({len(self.betreuer_liste)})",
                font=("Segoe UI", 14, "bold")
            ).pack()
            
            for person in self.betreuer_liste:
                if person and isinstance(person, dict):  # Zusätzlicher Check
                    self._create_person_row(self.vorschau_scroll, person, "betreuer")
        
        # Gesamt-Info
        gesamt = len(self.dispo_liste) + len(self.betreuer_liste)
        info_frame = ctk.CTkFrame(self.vorschau_scroll, fg_color=["#e8f4f8", "#1a3a4a"])
        info_frame.pack(pady=(15, 5), fill="x", ipady=10)
        
        ctk.CTkLabel(
            info_frame,
            text=f"Gesamt: {gesamt} Mitarbeiter",
            font=("Segoe UI", 14, "bold")
        ).pack()
    
    def _create_person_row(self, parent, person, kategorie):
        """Erstellt eine Zeile für eine Person"""
        # Sicherheitscheck
        if not person or not isinstance(person, dict):
            return
        
        row = ctk.CTkFrame(parent, fg_color=["#ffffff", "#2b2b2b"])
        row.pack(fill="x", pady=2, padx=5, ipady=8)
        
        # Name und Zeit
        info_frame = ctk.CTkFrame(row)
        info_frame.pack(side="left", fill="x", expand=True, padx=10)
        
        name_text = f"{person.get('anzeigename', 'Unbekannt')}"
        ctk.CTkLabel(
            info_frame,
            text=name_text,
            font=("Segoe UI", 12, "bold"),
            anchor="w"
        ).pack(side="left")
        
        # Sichere Zeit-Extraktion
        start_zeit = person.get('start_zeit') or ''
        end_zeit = person.get('end_zeit') or ''
        start_str = start_zeit[:5] if start_zeit else '--:--'
        end_str = end_zeit[:5] if end_zeit else '--:--'
        zeit_text = f"  ⏰ {start_str} - {end_str} Uhr"
        
        ctk.CTkLabel(
            info_frame,
            text=zeit_text,
            font=("Segoe UI", 11),
            text_color=["#666666", "#999999"]
        ).pack(side="left", padx=10)
        
        # Entfernen-Button
        ctk.CTkButton(
            row,
            text="❌",
            command=lambda: self.remove_person(person, kategorie),
            width=40,
            height=30,
            fg_color="#dc3545",
            hover_color="#c82333"
        ).pack(side="right", padx=5)
    
    def remove_person(self, person, kategorie):
        """Entfernt eine Person aus der Liste"""
        if kategorie == "dispo":
            self.dispo_liste.remove(person)
        else:
            self.betreuer_liste.remove(person)
        
        self.update_vorschau()
    
    def add_mitarbeiter(self):
        """Öffnet Dialog zum Hinzufügen eines Mitarbeiters"""
        dialog = MitarbeiterHinzufuegenDialog(self, self.dispo_liste, self.betreuer_liste)
        self.wait_window(dialog)
        
        if dialog.result:
            # Mitarbeiter wurde hinzugefügt
            self.update_vorschau()
    
    def export_word(self):
        """Führt den Word-Export durch"""
        try:
            from Function.staerkemeldung_export import StaerkemeldungExport
            
            # Datumswerte extrahieren
            try:
                if hasattr(self.von_entry, 'get_date'):
                    self.von_datum = self.von_entry.get_date()
                    self.bis_datum = self.bis_entry.get_date()
                else:
                    von_str = self.von_entry.get()
                    bis_str = self.bis_entry.get()
                    self.von_datum = datetime.strptime(von_str, "%d.%m.%Y")
                    self.bis_datum = datetime.strptime(bis_str, "%d.%m.%Y")
            except:
                self.von_datum = datetime.now()
                self.bis_datum = datetime.now()
            
            # PAX-Zahl
            try:
                pax = int(self.pax_zahl.get())
            except:
                pax = 0
            
            # Speicherort wählen
            von_str = self.von_datum.strftime("%d.%m.%Y")
            bis_str = self.bis_datum.strftime("%d.%m.%Y")
            default_name = f"Stärkemeldung {von_str} bis {bis_str}.docx"
            
            ausgabe_pfad = filedialog.asksaveasfilename(
                title="Stärkemeldung speichern",
                defaultextension=".docx",
                initialfile=default_name,
                filetypes=[("Word-Dokument", "*.docx"), ("Alle Dateien", "*.*")]
            )
            
            if not ausgabe_pfad:
                return  # Abgebrochen
            
            # Daten vorbereiten
            export_data = {
                'dispo': self.dispo_liste,
                'betreuer': self.betreuer_liste,
                'kranke': [],
                'vorhanden': True
            }
            
            # Export durchführen
            exporter = StaerkemeldungExport(
                export_data,
                ausgabe_pfad,
                von_datum=self.von_datum,
                bis_datum=self.bis_datum,
                pax_zahl=pax,
                parser=self.parser,  # Parser für Export-Filter übergeben
                settings_mgr=self.settings_mgr  # SettingsManager für Pfade übergeben
            )
            gespeichert = exporter.export()
            
            messagebox.showinfo(
                "Export erfolgreich",
                f"Stärkemeldung wurde erstellt:\n\n{gespeichert}"
            )
            
            self.destroy()
            
        except Exception as e:
            messagebox.showerror("Fehler", f"Export fehlgeschlagen:\n{e}")
    
    def center_window(self):
        """Zentriert das Fenster"""
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')


class MitarbeiterHinzufuegenDialog(ctk.CTkToplevel):
    """Dialog zum Hinzufügen eines Mitarbeiters zur Stärkemeldung"""
    
    def __init__(self, parent, dispo_liste, betreuer_liste):
        super().__init__(parent)
        
        self.title("Mitarbeiter hinzufügen")
        self.geometry("500x400")
        self.transient(parent)
        self.grab_set()
        
        self.dispo_liste = dispo_liste
        self.betreuer_liste = betreuer_liste
        self.result = False
        
        self.create_widgets()
        self.center_window()
    
    def create_widgets(self):
        """Erstellt Dialog-Widgets"""
        # Header
        header_frame = ctk.CTkFrame(self, fg_color=["#e8f4f8", "#1a3a4a"])
        header_frame.pack(pady=0, fill="x", ipady=12)
        
        ctk.CTkLabel(
            header_frame,
            text="➕ Mitarbeiter hinzufügen",
            font=("Segoe UI", 18, "bold")
        ).pack()
        
        # Eingabefelder
        input_frame = ctk.CTkFrame(self)
        input_frame.pack(pady=20, padx=25, fill="both", expand=True)
        
        # Name
        ctk.CTkLabel(
            input_frame,
            text="Name:",
            font=("Segoe UI", 13, "bold")
        ).pack(anchor="w", pady=(10, 5))
        
        self.name_entry = ctk.CTkEntry(
            input_frame,
            placeholder_text="Nachname, Vorname",
            font=("Segoe UI", 12),
            height=35
        )
        self.name_entry.pack(fill="x", pady=(0, 15))
        
        # Kategorie
        ctk.CTkLabel(
            input_frame,
            text="Kategorie:",
            font=("Segoe UI", 13, "bold")
        ).pack(anchor="w", pady=(10, 5))
        
        self.kategorie_var = ctk.StringVar(value="Disposition")
        
        kategorie_frame = ctk.CTkFrame(input_frame)
        kategorie_frame.pack(fill="x", pady=(0, 15))
        
        ctk.CTkRadioButton(
            kategorie_frame,
            text="Disposition",
            variable=self.kategorie_var,
            value="Disposition",
            font=("Segoe UI", 12)
        ).pack(side="left", padx=10)
        
        ctk.CTkRadioButton(
            kategorie_frame,
            text="Behindertenbetreuer",
            variable=self.kategorie_var,
            value="Betreuer",
            font=("Segoe UI", 12)
        ).pack(side="left", padx=10)
        
        # Zeiten
        zeit_frame = ctk.CTkFrame(input_frame)
        zeit_frame.pack(fill="x", pady=(10, 15))
        
        # Von
        von_frame = ctk.CTkFrame(zeit_frame)
        von_frame.pack(side="left", expand=True, fill="x", padx=(0, 10))
        
        ctk.CTkLabel(
            von_frame,
            text="Von (HH:MM):",
            font=("Segoe UI", 12, "bold")
        ).pack(anchor="w", pady=(0, 5))
        
        self.von_entry = ctk.CTkEntry(
            von_frame,
            placeholder_text="07:00",
            font=("Segoe UI", 12),
            height=35
        )
        self.von_entry.pack(fill="x")
        
        # Bis
        bis_frame = ctk.CTkFrame(zeit_frame)
        bis_frame.pack(side="left", expand=True, fill="x")
        
        ctk.CTkLabel(
            bis_frame,
            text="Bis (HH:MM):",
            font=("Segoe UI", 12, "bold")
        ).pack(anchor="w", pady=(0, 5))
        
        self.bis_entry = ctk.CTkEntry(
            bis_frame,
            placeholder_text="19:00",
            font=("Segoe UI", 12),
            height=35
        )
        self.bis_entry.pack(fill="x")
        
        # Buttons
        button_frame = ctk.CTkFrame(self)
        button_frame.pack(pady=15, padx=25, fill="x")
        
        ctk.CTkButton(
            button_frame,
            text="❌ Abbrechen",
            command=self.cancel,
            width=120,
            height=40,
            font=("Segoe UI", 13)
        ).pack(side="right", padx=5)
        
        ctk.CTkButton(
            button_frame,
            text="✅ Hinzufügen",
            command=self.add_person,
            width=140,
            height=40,
            font=("Segoe UI", 13),
            fg_color="#28a745",
            hover_color="#218838"
        ).pack(side="right", padx=5)
    
    def add_person(self):
        """Fügt Person zur Liste hinzu"""
        name = self.name_entry.get().strip()
        von = self.von_entry.get().strip()
        bis = self.bis_entry.get().strip()
        kategorie = self.kategorie_var.get()
        
        if not name:
            messagebox.showwarning("Fehler", "Bitte geben Sie einen Namen ein.")
            return
        
        if not von or not bis:
            messagebox.showwarning("Fehler", "Bitte geben Sie Zeiten ein (Format: HH:MM).")
            return
        
        # Person-Dict erstellen
        person = {
            'anzeigename': name,
            'start_zeit': von + ":00" if len(von) == 5 else von,
            'end_zeit': bis + ":00" if len(bis) == 5 else bis,
            'id': f'manual_{len(self.dispo_liste) + len(self.betreuer_liste)}'
        }
        
        # Zur richtigen Liste hinzufügen
        if kategorie == "Disposition":
            self.dispo_liste.append(person)
        else:
            self.betreuer_liste.append(person)
        
        self.result = True
        self.destroy()
    
    def cancel(self):
        """Bricht ab"""
        self.result = False
        self.destroy()
    
    def center_window(self):
        """Zentriert das Fenster"""
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')
