"""
Dialog zum Ändern des Fahrzeugzustands mit Notiz und Datum
"""
import customtkinter as ctk
from tkinter import messagebox
from datetime import datetime
from tkcalendar import DateEntry


class FahrzeugZustandDialog(ctk.CTkToplevel):
    def __init__(self, parent, db, fahrzeug):
        super().__init__(parent)
        
        self.db = db
        self.fahrzeug = fahrzeug  # Ganzes Fahrzeug-Dict statt nur ID
        
        # Fenster-Einstellungen
        self.title("Fahrzeugzustand ändern")
        self.geometry("500x650")
        self.resizable(False, False)
        
        # Modal machen
        self.transient(parent)
        self.grab_set()
        
        # Zentrieren
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (500 // 2)
        y = (self.winfo_screenheight() // 2) - (650 // 2)
        self.geometry(f"+{x}+{y}")
        
        self.create_widgets()
    
    def create_widgets(self):
        """Erstellt die Dialog-Widgets"""
        # Header
        header = ctk.CTkFrame(self, fg_color="#3b8ed0", corner_radius=0)
        header.pack(fill="x", pady=(0, 20))
        
        title_label = ctk.CTkLabel(
            header,
            text=f"🚗 {self.fahrzeug['kennzeichen']}",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color="white"
        )
        title_label.pack(pady=15)
        
        subtitle_label = ctk.CTkLabel(
            header,
            text=f"{self.fahrzeug['typ']} - Aktueller Status: {self.fahrzeug['status'].upper()}",
            font=ctk.CTkFont(size=13),
            text_color="white"
        )
        subtitle_label.pack(pady=(0, 15))
        
        # Content Container
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=30, pady=10)
        
        # Status-Auswahl
        status_label = ctk.CTkLabel(
            content,
            text="Neuer Status:",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        status_label.pack(anchor="w", pady=(0, 5))
        
        self.status_var = ctk.StringVar(value=self.fahrzeug['status'])
        
        status_optionen = ['fahrbereit', 'werkstatt', 'wartung', 'defekt']
        self.status_menu = ctk.CTkOptionMenu(
            content,
            variable=self.status_var,
            values=status_optionen,
            width=200,
            height=35,
            font=ctk.CTkFont(size=13),
            command=self._on_status_changed
        )
        self.status_menu.pack(anchor="w", pady=(0, 20))
        
        # Datumsfelder (Von-Bis) - nur bei Werkstatt/Wartung/Defekt
        self.datum_frame = ctk.CTkFrame(content, fg_color="transparent")
        
        datum_label = ctk.CTkLabel(
            self.datum_frame,
            text="Zeitraum (optional):",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        datum_label.pack(anchor="w", pady=(0, 5))
        
        # Von-Datum
        von_frame = ctk.CTkFrame(self.datum_frame, fg_color="transparent")
        von_frame.pack(anchor="w", pady=(0, 10))
        
        von_label = ctk.CTkLabel(
            von_frame,
            text="Von:",
            font=ctk.CTkFont(size=12)
        )
        von_label.pack(side="left", padx=(0, 10))
        
        self.von_datum_entry = DateEntry(
            von_frame,
            width=15,
            background='darkblue',
            foreground='white',
            borderwidth=2,
            date_pattern='dd.mm.yyyy',
            font=('Arial', 11)
        )
        self.von_datum_entry.pack(side="left")
        
        # Bis-Datum
        bis_frame = ctk.CTkFrame(self.datum_frame, fg_color="transparent")
        bis_frame.pack(anchor="w", pady=(0, 15))
        
        bis_label = ctk.CTkLabel(
            bis_frame,
            text="Bis:",
            font=ctk.CTkFont(size=12)
        )
        bis_label.pack(side="left", padx=(0, 10))
        
        self.bis_datum_entry = DateEntry(
            bis_frame,
            width=15,
            background='darkblue',
            foreground='white',
            borderwidth=2,
            date_pattern='dd.mm.yyyy',
            font=('Arial', 11)
        )
        self.bis_datum_entry.pack(side="left")
        
        # Datum-Frame initial ausblenden (nur bei Werkstatt/Wartung/Defekt zeigen)
        if self.fahrzeug['status'] not in ['werkstatt', 'wartung', 'defekt']:
            self.datum_frame.pack_forget()
        else:
            self.datum_frame.pack(fill="x", pady=(0, 10))
        
        # Notiz
        notiz_label = ctk.CTkLabel(
            content,
            text="Notiz (optional):",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        notiz_label.pack(anchor="w", pady=(0, 5))
        
        self.notiz_textbox = ctk.CTkTextbox(
            content,
            width=440,
            height=80,
            font=ctk.CTkFont(size=12)
        )
        self.notiz_textbox.pack(pady=(0, 20))
        
        # Buttons
        button_frame = ctk.CTkFrame(content, fg_color="transparent")
        button_frame.pack(fill="x", pady=(10, 0))
        
        abbrechen_btn = ctk.CTkButton(
            button_frame,
            text="Abbrechen",
            command=self.destroy,
            width=150,
            height=40,
            font=ctk.CTkFont(size=13),
            fg_color="#6c757d",
            hover_color="#5a6268"
        )
        abbrechen_btn.pack(side="left")
        
        speichern_btn = ctk.CTkButton(
            button_frame,
            text="Speichern",
            command=self.speichern,
            width=150,
            height=40,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#28a745",
            hover_color="#218838"
        )
        speichern_btn.pack(side="right")
    
    def _on_status_changed(self, neuer_status):
        """Zeigt/versteckt Datumsfeld bei Werkstatt/Wartung/Defekt"""
        if neuer_status in ['werkstatt', 'wartung', 'defekt']:
            self.datum_frame.pack(fill="x", pady=(0, 10), before=self.notiz_textbox.master)
        else:
            self.datum_frame.pack_forget()
    
    def speichern(self):
        """Speichert den neuen Status, Von-Bis-Datum und die Notiz"""
        neuer_status = self.status_var.get()
        notiz = self.notiz_textbox.get("1.0", "end-1c").strip()
        
        # Von-Bis-Datum nur bei Werkstatt/Wartung/Defekt (optional)
        datum_info = None
        if neuer_status in ['werkstatt', 'wartung', 'defekt']:
            von_datum = self.von_datum_entry.get_date()
            bis_datum = self.bis_datum_entry.get_date()
            von_str = von_datum.strftime('%d.%m.%Y')
            bis_str = bis_datum.strftime('%d.%m.%Y')
            datum_info = f"Von: {von_str} - Bis: {bis_str}"
        
        # Status in DB aktualisieren
        try:
            self.db.update_fahrzeug_status(
                self.fahrzeug['id'],
                neuer_status
            )
            
            # Historie-Eintrag erstellen
            ereignis = f"Status geändert: {self.fahrzeug['status']} → {neuer_status}"
            
            # Datum und Notiz kombinieren
            finale_notiz = []
            if datum_info:
                finale_notiz.append(datum_info)
            if notiz:
                finale_notiz.append(notiz)
            
            finale_notiz_str = "\n".join(finale_notiz) if finale_notiz else None
            
            # Notiz in Historie eintragen
            self.db.add_fahrzeug_historie(
                self.fahrzeug['id'],
                ereignis,
                finale_notiz_str
            )
            
            messagebox.showinfo(
                "Erfolg",
                f"Fahrzeugzustand wurde auf '{neuer_status}' geändert."
            )
            
            # Parent-Fenster aktualisieren (Dashboard neu laden)
            if hasattr(self.master, 'show_dashboard'):
                self.master.show_dashboard()
            
            self.destroy()
            
        except Exception as e:
            messagebox.showerror(
                "Fehler",
                f"Fehler beim Speichern:\n{str(e)}"
            )
