#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import customtkinter as ctk
from tkinter import messagebox, filedialog
from pathlib import Path
from datetime import datetime
from tkcalendar import DateEntry
from Gui.gui_builder import GUIBuilder


class ScanEmailDialog(ctk.CTkToplevel):
    """Dialog zum Erstellen eines Email-Entwurfs mit Outlook"""
    
    def __init__(self, parent, kachel):
        super().__init__(parent)
        
        self.kachel = kachel
        self.selected_file = None
        
        self.title(f"Email-Entwurf: {kachel['name']}")
        self.geometry("750x750")
        self.resizable(True, True)  # Größenänderung erlauben
        
        # Modal machen
        self.transient(parent)
        self.grab_set()
        
        # Zentrieren
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (750 // 2)
        y = (self.winfo_screenheight() // 2) - (750 // 2)
        self.geometry(f"+{x}+{y}")
        
        self._create_widgets()
        
        # Vordefinierte Werte laden
        if kachel.get('email_adresse'):
            self.email_entry.insert(0, kachel['email_adresse'])
        if kachel.get('standard_text'):
            self.text_box.insert("1.0", kachel['standard_text'])
    
    def _create_widgets(self):
        """Erstellt die Widgets"""
        # Titel
        title = GUIBuilder.create_label(
            self,
            text=f"📧 {self.kachel['name']}",
            font_size=18,
            bold=True
        )
        title.pack(pady=(20, 20))
        
        # Email-Adresse
        email_frame = GUIBuilder.create_frame(self)
        email_frame.pack(pady=10, padx=30, fill="x")
        
        GUIBuilder.create_label(
            email_frame,
            text="An (Email-Adresse):",
            font_size=13
        ).pack(anchor="w", pady=(0, 5))
        
        self.email_entry = GUIBuilder.create_entry(
            email_frame,
            placeholder="email@beispiel.de",
            width=640
        )
        self.email_entry.pack(fill="x")
        
        # Email-Text
        text_frame = GUIBuilder.create_frame(self)
        text_frame.pack(pady=10, padx=30, fill="both", expand=True)
        
        GUIBuilder.create_label(
            text_frame,
            text="Email-Text:",
            font_size=13
        ).pack(anchor="w", pady=(0, 5))
        
        self.text_box = ctk.CTkTextbox(
            text_frame,
            width=640,
            height=180,
            font=("Segoe UI", 12)
        )
        self.text_box.pack(fill="both", expand=True)
        
        # Dateiauswahl
        file_frame = GUIBuilder.create_frame(self)
        file_frame.pack(pady=10, padx=30, fill="x")
        
        GUIBuilder.create_label(
            file_frame,
            text="Anhang (aus C:\\KyoScan):",
            font_size=13
        ).pack(anchor="w", pady=(0, 5))
        
        file_select_frame = GUIBuilder.create_frame(file_frame)
        file_select_frame.pack(fill="x")
        
        self.file_label = GUIBuilder.create_label(
            file_select_frame,
            text="Keine Datei ausgewählt",
            font_size=12
        )
        self.file_label.pack(side="left", fill="x", expand=True)
        
        GUIBuilder.create_button(
            file_select_frame,
            text="📁 Datei wählen",
            command=self.select_file,
            width=140,
            height=35,
            font_size=12,
            fg_color="#007bff",
            hover_color="#0056b3"
        ).pack(side="right", padx=(10, 0))
        
        # Dateiname (für Umbenennung)
        name_frame = GUIBuilder.create_frame(self)
        name_frame.pack(pady=10, padx=30, fill="x")
        
        GUIBuilder.create_label(
            name_frame,
            text="Dateiname (optional - für Umbenennung):",
            font_size=13
        ).pack(anchor="w", pady=(0, 5))
        
        self.filename_entry = GUIBuilder.create_entry(
            name_frame,
            placeholder="z.B. Checklisten_2024_01_15.pdf",
            width=640
        )
        self.filename_entry.pack(fill="x")
        
        # Checklisten-Button (wenn Name "Checklisten" enthält oder Typ "checks")
        if 'checklisten' in self.kachel['name'].lower() or self.kachel.get('typ') == 'checks':
            checklisten_frame = GUIBuilder.create_frame(self)
            checklisten_frame.pack(pady=10, padx=30, fill="x")
            
            button_text = "📅 Checks-Vorlage verwenden" if self.kachel.get('typ') == 'checks' else "📅 Checklisten-Vorlage verwenden"
            
            GUIBuilder.create_button(
                checklisten_frame,
                text=button_text,
                command=self.use_checklisten_template,
                width=300,
                height=40,
                font_size=13,
                fg_color="#17a2b8",
                hover_color="#138496"
            ).pack()
        
        # Buttons
        button_frame = GUIBuilder.create_frame(self)
        button_frame.pack(pady=20, padx=30, fill="x")
        
        GUIBuilder.create_button(
            button_frame,
            text="Abbrechen",
            command=self.destroy,
            width=300,
            height=45,
            fg_color="#6c757d",
            hover_color="#5a6268"
        ).pack(side="left", padx=5)
        
        GUIBuilder.create_button(
            button_frame,
            text="📧 Email-Entwurf erstellen",
            command=self.create_email_draft,
            width=300,
            height=45,
            fg_color="#28a745",
            hover_color="#218838"
        ).pack(side="right", padx=5)
    
    def select_file(self):
        """Datei aus KyoScan auswählen"""
        kyoscan_path = Path("C:/KyoScan")
        
        # Prüfen ob Ordner existiert
        if not kyoscan_path.exists():
            messagebox.showwarning(
                "Ordner nicht gefunden",
                f"Der Ordner {kyoscan_path} existiert nicht!\n\nBitte erstellen Sie den Ordner oder passen Sie den Pfad an.",
                parent=self
            )
            initial_dir = None
        else:
            initial_dir = str(kyoscan_path)
        
        filepath = filedialog.askopenfilename(
            parent=self,
            title="Datei auswählen",
            initialdir=initial_dir,
            filetypes=[
                ("Alle Dateien", "*.*"),
                ("PDF", "*.pdf"),
                ("Word", "*.docx;*.doc"),
                ("Excel", "*.xlsx;*.xls"),
                ("Bilder", "*.jpg;*.jpeg;*.png")
            ]
        )
        
        if filepath:
            self.selected_file = Path(filepath)
            self.file_label.configure(text=self.selected_file.name)
    
    def use_checklisten_template(self):
        """Checklisten/Checks-Vorlage mit Datum verwenden"""
        is_checks = self.kachel.get('typ') == 'checks'
        doc_type = "Checks" if is_checks else "Checklisten"
        
        # Datum-Auswahl Dialog
        date_dialog = ctk.CTkToplevel(self)
        date_dialog.title("Datum wählen")
        date_dialog.geometry("350x200")
        date_dialog.transient(self)
        date_dialog.grab_set()
        
        # Zentrieren
        date_dialog.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (350 // 2)
        y = (self.winfo_screenheight() // 2) - (200 // 2)
        date_dialog.geometry(f"+{x}+{y}")
        
        GUIBuilder.create_label(
            date_dialog,
            text=f"Datum der {doc_type}:",
            font_size=14,
            bold=True
        ).pack(pady=(20, 15))
        
        # DateEntry mit deutschem Format
        date_entry = DateEntry(
            date_dialog,
            width=25,
            background='#007bff',
            foreground='white',
            borderwidth=2,
            font=("Segoe UI", 12),
            date_pattern='dd.mm.yyyy',
            locale='de_DE'
        )
        date_entry.pack(pady=10)
        
        def apply_date():
            selected_date = date_entry.get_date()
            is_checks = self.kachel.get('typ') == 'checks'
            doc_type = "Checks" if is_checks else "Checklisten"
            
            # Dateiname nur Datum: JJJJ_MM_TT
            filename = f"{selected_date.strftime('%Y_%m_%d')}.pdf"
            self.filename_entry.delete(0, 'end')
            self.filename_entry.insert(0, filename)
            
            # Template-Text
            datum_text = selected_date.strftime('%d.%m.%Y')
            template = f"Hallo Herr Burghammer,\n\nanbei die {doc_type} vom {datum_text}.\n\n\nMit freundlichen Grüßen"
            
            self.text_box.delete("1.0", "end")
            self.text_box.insert("1.0", template)
            
            date_dialog.destroy()
        
        GUIBuilder.create_button(
            date_dialog,
            text="✓ Übernehmen",
            command=apply_date,
            width=200,
            height=40,
            fg_color="#28a745",
            hover_color="#218838"
        ).pack(pady=20)
    
    def create_email_draft(self):
        """Erstellt Email-Entwurf in Outlook"""
        email_to = self.email_entry.get().strip()
        email_text = self.text_box.get("1.0", "end-1c").strip()
        
        if not email_to:
            messagebox.showwarning(
                "Validierung",
                "Bitte geben Sie eine Email-Adresse ein!",
                parent=self
            )
            return
        
        if not email_text:
            messagebox.showwarning(
                "Validierung",
                "Bitte geben Sie einen Email-Text ein!",
                parent=self
            )
            return
        
        # Datei umbenennen falls gewünscht
        attachment_path = None
        if self.selected_file:
            new_filename = self.filename_entry.get().strip()
            
            if new_filename:
                # Endung beibehalten wenn nicht angegeben
                if '.' not in new_filename:
                    new_filename += self.selected_file.suffix
                
                # Neue Datei im gleichen Ordner
                new_path = self.selected_file.parent / new_filename
                
                try:
                    # Kopie erstellen (nicht verschieben)
                    import shutil
                    shutil.copy2(str(self.selected_file), str(new_path))
                    attachment_path = str(new_path)
                except Exception as e:
                    messagebox.showerror(
                        "Fehler",
                        f"Fehler beim Umbenennen:\n{str(e)}",
                        parent=self
                    )
                    return
            else:
                attachment_path = str(self.selected_file)
        
        # Outlook Email-Entwurf erstellen
        try:
            import win32com.client
            
            # Outlook verwenden (ohne explizites CoInitialize - wird automatisch gemacht)
            outlook = win32com.client.Dispatch("Outlook.Application")
            mail = outlook.CreateItem(0)  # 0 = MailItem
            
            mail.To = email_to
            
            # CC hinzufügen wenn vorhanden
            if self.kachel.get('cc'):
                mail.CC = self.kachel['cc']
            
            mail.Subject = f"{self.kachel['name']}"
            
            # Logo-Pfad
            logo_path = Path(__file__).parent.parent / "Daten" / "Email" / "Logo.jpg"
            
            # HTMLBody erstellen mit Text und Logo
            # Text mit Zeilenumbrüchen in <br> konvertieren
            html_text = email_text.replace('\n', '<br>')
            
            # Logo als Inline-Attachment einfügen
            if logo_path.exists():
                # Erst HTMLBody setzen
                mail.HTMLBody = f"""
                <html>
                <body>
                <div style="font-family: Calibri, Arial, sans-serif; font-size: 11pt;">
                {html_text}
                </div>
                <br><br>
                <img src="cid:logo_image" alt="Logo">
                </body>
                </html>
                """
                
                # Logo als Inline-Attachment hinzufügen
                logo_attachment = mail.Attachments.Add(str(logo_path))
                logo_attachment.PropertyAccessor.SetProperty(
                    "http://schemas.microsoft.com/mapi/proptag/0x3712001F",
                    "logo_image"
                )
            else:
                # Fallback ohne Logo
                mail.HTMLBody = f"""
                <html>
                <body>
                <div style="font-family: Calibri, Arial, sans-serif; font-size: 11pt;">
                {html_text}
                </div>
                </body>
                </html>
                """
            
            # Datei-Anhang hinzufügen (falls vorhanden)
            if attachment_path:
                mail.Attachments.Add(attachment_path)
            
            mail.Display()  # Entwurf anzeigen (nicht senden)
            
            messagebox.showinfo(
                "Erfolg",
                "Email-Entwurf wurde in Outlook geöffnet!",
                parent=self
            )
            self.destroy()
            
        except Exception as e:
            messagebox.showerror(
                "Fehler",
                f"Fehler beim Erstellen des Email-Entwurfs:\n{str(e)}\n\nStellen Sie sicher, dass Outlook installiert und konfiguriert ist.",
                parent=self
            )
