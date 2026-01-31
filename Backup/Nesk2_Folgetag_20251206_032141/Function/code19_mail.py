"""
Code 19 Mail Versand - Python Version mit Kalender-Auswahl
Erstellt eine vorbereitete Outlook-Mail mit Code 19 Excel-Anhang
"""

import win32com.client
from pathlib import Path
from datetime import datetime, timedelta
import customtkinter as ctk
from tkinter import messagebox
from tkcalendar import Calendar


class Code19MailDialog(ctk.CTkToplevel):
    """Dialog für Code 19 Mail-Erstellung mit Kalender-Auswahl"""
    
    def __init__(self, parent, settings_mgr=None):
        super().__init__(parent)
        
        self.title("Code 19 Mail erstellen")
        self.geometry("800x600")
        self.settings_mgr = settings_mgr
        
        # Zentriere Fenster
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (800 // 2)
        y = (self.winfo_screenheight() // 2) - (600 // 2)
        self.geometry(f"800x600+{x}+{y}")
        
        # Modal
        self.grab_set()
        self.focus_set()
        
        # Standardwerte: letzte 7 Tage bis heute
        self.von_datum = datetime.now() - timedelta(days=7)
        self.bis_datum = datetime.now()
        
        # Pfad zur Excel-Datei aus Settings oder Fallback
        if settings_mgr:
            self.excel_path = Path(settings_mgr.get_code19_pfad())
        else:
            # Fallback: Suche im OneDrive-Ordner
            self.excel_path = Path(__file__).parent.parent.parent / "00_CODE 19" / "Code 19.xlsx"
        
        self.create_widgets()
    
    def create_widgets(self):
        """Erstellt GUI-Widgets"""
        
        # Titel
        title_label = ctk.CTkLabel(
            self,
            text="📧 Code 19 Mail erstellen",
            font=("Arial", 24, "bold")
        )
        title_label.pack(pady=20)
        
        # Info-Text
        info_label = ctk.CTkLabel(
            self,
            text="Wählen Sie den Zeitraum für die Code 19-Liste:",
            font=("Arial", 14)
        )
        info_label.pack(pady=10)
        
        # Frame für Datum-Auswahl
        datum_frame = ctk.CTkFrame(self)
        datum_frame.pack(pady=20, padx=20, fill="both", expand=True)
        
        # Von-Datum
        von_label = ctk.CTkLabel(
            datum_frame,
            text="Von Datum:",
            font=("Arial", 14, "bold")
        )
        von_label.grid(row=0, column=0, pady=10, padx=10, sticky="w")
        
        self.von_calendar = Calendar(
            datum_frame,
            selectmode='day',
            date_pattern='dd.mm.yyyy',
            locale='de_DE',
            showweeknumbers=False,
            font=("Arial", 11),
            background='#1f538d',
            foreground='white',
            bordercolor='#1f538d',
            headersbackground='#144870',
            normalbackground='white',
            normalforeground='black',
            weekendbackground='#e0e0e0',
            weekendforeground='black',
            othermonthbackground='#f0f0f0',
            othermonthforeground='gray',
            selectbackground='#1f538d',
            selectforeground='white'
        )
        self.von_calendar.selection_set(self.von_datum)
        self.von_calendar.grid(row=1, column=0, pady=10, padx=20, sticky="nsew")
        
        # Bis-Datum
        bis_label = ctk.CTkLabel(
            datum_frame,
            text="Bis Datum:",
            font=("Arial", 14, "bold")
        )
        bis_label.grid(row=0, column=1, pady=10, padx=10, sticky="w")
        
        self.bis_calendar = Calendar(
            datum_frame,
            selectmode='day',
            date_pattern='dd.mm.yyyy',
            locale='de_DE',
            showweeknumbers=False,
            font=("Arial", 11),
            background='#1f538d',
            foreground='white',
            bordercolor='#1f538d',
            headersbackground='#144870',
            normalbackground='white',
            normalforeground='black',
            weekendbackground='#e0e0e0',
            weekendforeground='black',
            othermonthbackground='#f0f0f0',
            othermonthforeground='gray',
            selectbackground='#1f538d',
            selectforeground='white'
        )
        self.bis_calendar.selection_set(self.bis_datum)
        self.bis_calendar.grid(row=1, column=1, pady=10, padx=20, sticky="nsew")
        
        # Grid-Konfiguration
        datum_frame.grid_columnconfigure(0, weight=1)
        datum_frame.grid_columnconfigure(1, weight=1)
        datum_frame.grid_rowconfigure(1, weight=1)
        
        # Info-Box
        info_frame = ctk.CTkFrame(self)
        info_frame.pack(pady=10, padx=20, fill="x")
        
        info_text = ctk.CTkLabel(
            info_frame,
            text="📎 Anhang: Code 19.xlsx\n"
                 "📧 An: hildegard.eichler@koeln-bonn-airport.de\n"
                 "📋 CC: erste-hilfe-station-flughafen@drk-koeln.de; flughafen@drk-koeln.de",
            font=("Arial", 11),
            justify="left"
        )
        info_text.pack(pady=10, padx=10)
        
        # Buttons
        button_frame = ctk.CTkFrame(self)
        button_frame.pack(pady=20, padx=20, fill="x")
        
        cancel_button = ctk.CTkButton(
            button_frame,
            text="Abbrechen",
            command=self.destroy,
            width=150,
            height=40,
            font=("Arial", 14)
        )
        cancel_button.pack(side="left", padx=10)
        
        create_button = ctk.CTkButton(
            button_frame,
            text="📧 Mail erstellen",
            command=self.create_mail,
            width=200,
            height=40,
            font=("Arial", 14, "bold"),
            fg_color="#1f538d",
            hover_color="#144870"
        )
        create_button.pack(side="right", padx=10)
    
    def create_mail(self):
        """Erstellt die Outlook-Mail"""
        try:
            # Hole gewählte Daten
            von_str = self.von_calendar.get_date()
            bis_str = self.bis_calendar.get_date()
            
            # Konvertiere zu datetime
            von_datum = datetime.strptime(von_str, "%d.%m.%Y")
            bis_datum = datetime.strptime(bis_str, "%d.%m.%Y")
            
            # Validierung
            if von_datum > bis_datum:
                messagebox.showerror(
                    "Fehler",
                    "'Von'-Datum darf nicht nach dem 'Bis'-Datum liegen!",
                    parent=self
                )
                return
            
            # Prüfe ob Excel-Datei existiert
            if not self.excel_path.exists():
                messagebox.showerror(
                    "Fehler",
                    f"Code 19 Excel-Datei nicht gefunden:\n{self.excel_path}",
                    parent=self
                )
                return
            
            # Erstelle Outlook-Mail
            self._create_outlook_mail(von_datum, bis_datum)
            
            # Erfolgsmeldung
            messagebox.showinfo(
                "Erfolg",
                "Outlook-Mail wurde erstellt und geöffnet!\n\n"
                "Bitte prüfen Sie die Mail und senden Sie sie ab.",
                parent=self
            )
            
            # Dialog schließen
            self.destroy()
            
        except Exception as e:
            messagebox.showerror(
                "Fehler",
                f"Fehler beim Erstellen der Mail:\n{str(e)}",
                parent=self
            )
    
    def _create_outlook_mail(self, von_datum, bis_datum):
        """Erstellt die Outlook-Mail mit allen Details"""
        
        # Outlook starten/verbinden
        try:
            outlook = win32com.client.GetActiveObject("Outlook.Application")
        except:
            outlook = win32com.client.Dispatch("Outlook.Application")
        
        # Neue Mail erstellen
        mail = outlook.CreateItem(0)  # 0 = olMailItem
        
        # Mail anzeigen (lädt Signatur)
        mail.Display()
        signatur = mail.HTMLBody  # Signatur speichern
        
        # Empfänger
        mail.To = "hildegard.eichler@koeln-bonn-airport.de"
        mail.CC = "erste-hilfe-station-flughafen@drk-koeln.de; flughafen@drk-koeln.de"
        
        # Betreff
        mail.Subject = f"Code 19-Liste vom {von_datum.strftime('%d.%m.%Y')} bis {bis_datum.strftime('%d.%m.%Y')}"
        
        # HTML-Body
        body_html = f"""
        <html>
        <head>
            <meta http-equiv='Content-Type' content='text/html; charset=utf-8'>
        </head>
        <body style='font-family:Arial,sans-serif;font-size:12pt;color:#000;'>
            <p>Sehr geehrte Frau Eichler,</p>
            <p>anbei die <strong>Code&nbsp;19-Liste</strong> vom {von_datum.strftime('%d.%m.%Y')} bis {bis_datum.strftime('%d.%m.%Y')}.</p>
            <p>Mit freundlichen Grüßen<br>Ihr Team vom <strong>PRM-Service</strong></p>
            <hr style='border:none;border-top:1px solid #cccccc;margin:16px 0;'>
            <p>
                <strong>Am Köln-Bonn-Airport</strong><br>
                Kennedystraße<br>
                51147 Köln<br>
                Telefon: +49&nbsp;2203&nbsp;40&nbsp;–&nbsp;2323<br>
                E-Mail: <a href='mailto:flughafen@drk-koeln.de'>flughafen@drk-koeln.de</a>
            </p>
        </body>
        </html>
        """
        
        # Body + Signatur zusammenführen
        mail.HTMLBody = body_html + signatur
        
        # Anhang hinzufügen
        mail.Attachments.Add(str(self.excel_path))
        
        # Mail erneut anzeigen (mit allem gefüllt)
        mail.Display()


def create_code19_mail():
    """Haupt-Funktion zum Öffnen des Dialogs"""
    # Wird von main_window.py aufgerufen
    pass  # Dialog wird direkt in main_window erstellt


if __name__ == "__main__":
    # Test
    root = ctk.CTk()
    root.withdraw()
    dialog = Code19MailDialog(root)
    root.mainloop()
