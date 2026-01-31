#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import customtkinter as ctk
from tkinter import messagebox, filedialog
from Gui.gui_builder import GUIBuilder


class ScanKachelDialog(ctk.CTkToplevel):
    """Dialog zum Erstellen einer neuen Scan-Kachel"""
    
    def __init__(self, parent, db):
        super().__init__(parent)
        
        self.db = db
        self.title("Neue Scan-Kachel erstellen")
        self.geometry("550x850")
        self.resizable(False, False)
        
        # Modal machen
        self.transient(parent)
        self.grab_set()
        
        # Zentrieren
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (550 // 2)
        y = (self.winfo_screenheight() // 2) - (850 // 2)
        self.geometry(f"+{x}+{y}")
        
        self._create_widgets()
    
    def _create_widgets(self):
        """Erstellt die Widgets"""
        # Titel
        title = GUIBuilder.create_label(
            self,
            text="➕ Neue Scan-Kachel erstellen",
            font_size=18,
            bold=True
        )
        title.pack(pady=(20, 30))
        
        # Name
        name_frame = GUIBuilder.create_frame(self)
        name_frame.pack(pady=10, padx=30, fill="x")
        
        GUIBuilder.create_label(
            name_frame,
            text="Name der Kachel:",
            font_size=13
        ).pack(anchor="w", pady=(0, 5))
        
        self.name_entry = GUIBuilder.create_entry(
            name_frame,
            placeholder="z.B. Checklisten an Burghammer",
            width=490
        )
        self.name_entry.pack(fill="x")
        
        # Typ
        typ_frame = GUIBuilder.create_frame(self)
        typ_frame.pack(pady=10, padx=30, fill="x")
        
        GUIBuilder.create_label(
            typ_frame,
            text="Typ:",
            font_size=13
        ).pack(anchor="w", pady=(0, 5))
        
        self.typ_var = ctk.StringVar(value="email")
        typ_radioframe = GUIBuilder.create_frame(typ_frame)
        typ_radioframe.pack(fill="x")
        
        ctk.CTkRadioButton(
            typ_radioframe,
            text="📧 Email-Entwurf",
            variable=self.typ_var,
            value="email",
            font=("Segoe UI", 13)
        ).pack(side="left", padx=(0, 20))
        
        ctk.CTkRadioButton(
            typ_radioframe,
            text="📄 Datei öffnen",
            variable=self.typ_var,
            value="datei",
            font=("Segoe UI", 13)
        ).pack(side="left")
        
        # Checks-Option (Mehrfachauswahl möglich)
        checks_frame = GUIBuilder.create_frame(self)
        checks_frame.pack(pady=10, padx=30, fill="x")
        
        GUIBuilder.create_label(
            checks_frame,
            text="Optionen:",
            font_size=13
        ).pack(anchor="w", pady=(0, 5))
        
        self.checks_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            checks_frame,
            text="✅ Checks (Auto-Umbenennung nach Datum: JJJJ_MM_TT)",
            variable=self.checks_var,
            font=("Segoe UI", 13)
        ).pack(anchor="w")
        
        # Email-Adresse
        email_frame = GUIBuilder.create_frame(self)
        email_frame.pack(pady=10, padx=30, fill="x")
        
        GUIBuilder.create_label(
            email_frame,
            text="Email-Adresse (An):",
            font_size=13
        ).pack(anchor="w", pady=(0, 5))
        
        self.email_entry = GUIBuilder.create_entry(
            email_frame,
            placeholder="z.B. burghammer@drk.de",
            width=490
        )
        self.email_entry.pack(fill="x")
        
        # CC Email-Adresse
        cc_frame = GUIBuilder.create_frame(self)
        cc_frame.pack(pady=10, padx=30, fill="x")
        
        GUIBuilder.create_label(
            cc_frame,
            text="CC Email-Adresse (optional):",
            font_size=13
        ).pack(anchor="w", pady=(0, 5))
        
        self.cc_entry = GUIBuilder.create_entry(
            cc_frame,
            placeholder="z.B. sekretariat@drk.de",
            width=490
        )
        self.cc_entry.pack(fill="x")
        
        # Anhang-Ordner
        anhang_frame = GUIBuilder.create_frame(self)
        anhang_frame.pack(pady=10, padx=30, fill="x")
        
        GUIBuilder.create_label(
            anhang_frame,
            text="Anhang-Ordner (optional):",
            font_size=13
        ).pack(anchor="w", pady=(0, 5))
        
        anhang_row = GUIBuilder.create_frame(anhang_frame)
        anhang_row.pack(fill="x")
        
        self.anhang_entry = GUIBuilder.create_entry(
            anhang_row,
            placeholder="Ordner mit Dateien auswählen...",
            width=380
        )
        self.anhang_entry.pack(side="left", fill="x", expand=True)
        
        GUIBuilder.create_button(
            anhang_row,
            text="📁 Durchsuchen",
            command=self._select_anhang_ordner,
            width=100,
            height=35,
            fg_color="#17a2b8",
            hover_color="#138496"
        ).pack(side="right", padx=(5, 0))
        
        # Standard-Text
        text_frame = GUIBuilder.create_frame(self)
        text_frame.pack(pady=10, padx=30, fill="x")
        
        GUIBuilder.create_label(
            text_frame,
            text="Standard-Text (optional):",
            font_size=13
        ).pack(anchor="w", pady=(0, 5))
        
        self.text_box = ctk.CTkTextbox(
            text_frame,
            width=490,
            height=120,
            font=("Segoe UI", 12)
        )
        self.text_box.pack(fill="x")
        
        # Buttons
        button_frame = GUIBuilder.create_frame(self)
        button_frame.pack(pady=20, padx=30, fill="x")
        
        GUIBuilder.create_button(
            button_frame,
            text="Abbrechen",
            command=self.destroy,
            width=200,
            height=40,
            fg_color="#6c757d",
            hover_color="#5a6268"
        ).pack(side="left", padx=5)
        
        GUIBuilder.create_button(
            button_frame,
            text="✓ Erstellen",
            command=self.save,
            width=200,
            height=40,
            fg_color="#28a745",
            hover_color="#218838"
        ).pack(side="right", padx=5)
    
    def _select_anhang_ordner(self):
        """Öffnet Ordner-Auswahl-Dialog"""
        ordner = filedialog.askdirectory(
            parent=self,
            title="Ordner mit Anhängen auswählen"
        )
        if ordner:
            self.anhang_entry.delete(0, "end")
            self.anhang_entry.insert(0, ordner)
    
    def save(self):
        """Speichert die neue Kachel"""
        name = self.name_entry.get().strip()
        
        if not name:
            messagebox.showwarning(
                "Validierung",
                "Bitte geben Sie einen Namen ein!",
                parent=self
            )
            return
        
        # Typ: wenn Checks aktiviert ist, setze typ auf "checks", sonst den gewählten Typ
        if self.checks_var.get():
            typ = "checks"
        else:
            typ = self.typ_var.get()
        
        email = self.email_entry.get().strip() or None
        cc = self.cc_entry.get().strip() or None
        anhang_ordner = self.anhang_entry.get().strip() or None
        text = self.text_box.get("1.0", "end-1c").strip() or None
        
        try:
            self.db.add_scan_kachel(name, typ, email, cc, anhang_ordner, text)
            messagebox.showinfo(
                "Erfolg",
                "Scan-Kachel erfolgreich erstellt!",
                parent=self
            )
            self.destroy()
        except Exception as e:
            messagebox.showerror(
                "Fehler",
                f"Fehler beim Erstellen:\n{str(e)}",
                parent=self
            )
