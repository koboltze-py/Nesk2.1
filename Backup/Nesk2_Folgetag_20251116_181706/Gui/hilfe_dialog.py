"""
Hilfe-Dialog für Nesk2 mit allen Funktionen und Features
"""
import customtkinter as ctk
from tkinter import ttk
import tkinter as tk


class HilfeDialog(ctk.CTkToplevel):
    """Hilfe-Fenster mit Programmfunktionen"""
    
    def __init__(self, parent):
        super().__init__(parent)
        
        self.title("Hilfe - Nesk2")
        self.geometry("900x700")
        
        # Modal machen
        self.transient(parent)
        self.grab_set()
        
        # Zentrieren
        self.update_idletasks()
        x = parent.winfo_x() + (parent.winfo_width() - 900) // 2
        y = parent.winfo_y() + (parent.winfo_height() - 700) // 2
        self.geometry(f"+{x}+{y}")
        
        self.create_widgets()
    
    def create_widgets(self):
        """Erstellt die Hilfe-Inhalte"""
        
        # Header
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.pack(fill="x", padx=20, pady=(20, 10))
        
        title_label = ctk.CTkLabel(
            header_frame,
            text="📖 Nesk2 - Hilfe & Funktionen",
            font=ctk.CTkFont(size=24, weight="bold")
        )
        title_label.pack()
        
        subtitle_label = ctk.CTkLabel(
            header_frame,
            text="DRK Köln e.V. - Erste-Hilfe-Station Flughafen",
            font=ctk.CTkFont(size=12)
        )
        subtitle_label.pack(pady=(5, 0))
        
        # Scrollbarer Bereich
        scroll_frame = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent"
        )
        scroll_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        # === SCHNELLSTART-ANLEITUNG ===
        self._add_quickstart_section(scroll_frame)
        
        self._add_separator(scroll_frame)
        
        # Hilfe-Inhalte
        self._add_section(scroll_frame, "🏠 Tagesübersicht", [
            "• Zentrale Dashboard-Ansicht mit wichtigen Informationen",
            "• Ereignisse des Tages anzeigen und verwalten",
            "• Fahrzeugstatus und Kilometerstand erfassen",
            "• Mitarbeiter-Anwesenheit überprüfen",
            "• Schnellzugriff auf häufig genutzte Funktionen",
            "",
            "📖 So verwenden Sie das Dashboard:",
            "1. Nach dem Start sehen Sie automatisch die Tagesübersicht",
            "2. Klicken Sie auf die Kacheln für schnellen Zugriff",
            "3. Nutzen Sie die Sidebar links für detaillierte Ansichten"
        ])
        
        self._add_section(scroll_frame, "📋 Ereignisse erfassen", [
            "• Ereignisse erfassen (Patient, Sonstiges, Hilfeleistung)",
            "• Details eingeben: Uhrzeit, Beschreibung, Betreuer",
            "• Ereignisse bearbeiten und löschen",
            "• Automatische Speicherung in Datenbank",
            "",
            "📖 Schritt-für-Schritt:",
            "1. Klicken Sie in der Sidebar auf '📋 Ereignisse'",
            "2. Wählen Sie den Ereignis-Typ (Patient/Sonstiges/Hilfeleistung)",
            "3. Füllen Sie alle erforderlichen Felder aus",
            "4. Klicken Sie auf 'Speichern'",
            "5. Das Ereignis erscheint in der Liste unten"
        ])
        
        self._add_section(scroll_frame, "🚗 Fahrzeuge verwalten", [
            "• Fahrzeug hinzufügen/bearbeiten/löschen",
            "• Kilometerstand erfassen und verfolgen",
            "• Checklisten für Fahrzeuge erstellen",
            "• Status-Übersicht (verfügbar, im Einsatz, Wartung)",
            "",
            "📖 Fahrzeug hinzufügen:",
            "1. Sidebar → '🚗 Fahrzeuge'",
            "2. Button 'Fahrzeug hinzufügen' klicken",
            "3. Kennzeichen, Typ und Details eingeben",
            "4. 'Speichern' klicken",
            "",
            "📖 Kilometerstand aktualisieren:",
            "1. Fahrzeug in der Liste auswählen",
            "2. 'Bearbeiten' klicken",
            "3. Neuen Kilometerstand eingeben",
            "4. Mit 'Speichern' bestätigen"
        ])
        
        self._add_section(scroll_frame, "👥 Mitarbeiter-Verwaltung", [
            "• Mitarbeiter-Stammdaten verwalten",
            "• Anwesenheit erfassen",
            "• Dienstkategorien zuweisen (Betreuer, Dispo, etc.)",
            "• Kontaktdaten speichern",
            "",
            "📖 Neuen Mitarbeiter anlegen:",
            "1. Sidebar → '👥 Mitarbeiter'",
            "2. 'Mitarbeiter hinzufügen'",
            "3. Vor- und Nachname eingeben",
            "4. Dienstkategorie wählen",
            "5. Optional: Kontaktdaten ergänzen",
            "6. 'Speichern'"
        ])
        
        self._add_section(scroll_frame, "📞 AOCC Lagerbericht erstellen", [
            "• Lagerbericht für Airport Operations Control Center",
            "• Tägliche Meldungen erstellen",
            "• Automatische Formatierung",
            "• Direkter Versand oder Kopieren",
            "",
            "📖 Lagerbericht erstellen:",
            "1. Sidebar → '📞 AOCC Lagerbericht'",
            "2. Formular ausfüllen (Personal, Fahrzeuge, Ereignisse)",
            "3. Button 'Bericht generieren'",
            "4. Vorschau prüfen",
            "5. 'In Zwischenablage kopieren' oder 'Per E-Mail senden'"
        ])
        
        self._add_section(scroll_frame, "📄 Checklisten & Vordrucke", [
            "• Vordefinierte Checklisten für verschiedene Aufgaben",
            "• Vordrucke öffnen und bearbeiten",
            "• Neue Checklisten erstellen",
            "• PDF-Dokumente direkt öffnen",
            "",
            "📖 Checkliste verwenden:",
            "1. Sidebar → '📄 Checklisten'",
            "2. Gewünschte Checkliste auswählen",
            "3. Punkte durchgehen und abhaken",
            "4. Bei Bedarf: PDF öffnen oder drucken"
        ])
        
        self._add_section(scroll_frame, "🩹 Unfallmeldebogen", [
            "• Unfälle dokumentieren",
            "• Strukturierte Erfassung aller relevanten Daten",
            "• Automatische Nummerierung",
            "• Export als Word-Dokument",
            "",
            "📖 Unfall dokumentieren:",
            "1. Sidebar → '🩹 Unfallmeldebogen'",
            "2. 'Neuer Unfallbogen' klicken",
            "3. Alle Felder sorgfältig ausfüllen:",
            "   - Datum, Uhrzeit, Ort",
            "   - Beteiligte Personen",
            "   - Unfallhergang beschreiben",
            "   - Zeugen eintragen",
            "4. 'Als Word-Dokument exportieren'",
            "5. Dokument ausdrucken und unterschreiben lassen"
        ])
        
        self._add_section(scroll_frame, "🤒 Krankmeldungen", [
            "• Krankmeldungen erfassen",
            "• Zeiträume festlegen",
            "• Automatische Benachrichtigungen",
            "• Übersicht aller Krankmeldungen",
            "",
            "📖 Krankmeldung erfassen:",
            "1. Sidebar → '🤒 Krankmeldungen'",
            "2. 'Neue Krankmeldung'",
            "3. Mitarbeiter auswählen",
            "4. Von-Datum und Bis-Datum eingeben",
            "5. Optional: Grund/Notizen",
            "6. 'Speichern' - System markiert Person automatisch als krank"
        ])
        
        self._add_section(scroll_frame, "📧 Mail und Scan", [
            "• E-Mails direkt aus der Anwendung versenden",
            "• Dokumente scannen und anhängen",
            "• Vorlagen für häufige Mails",
            "• Automatische Signatur",
            "",
            "📖 E-Mail versenden:",
            "1. Sidebar → '📧 Mail und Scan'",
            "2. Empfänger eingeben",
            "3. Betreff und Text verfassen",
            "4. Optional: Dokument scannen und anhängen",
            "5. 'Senden' klicken"
        ])
        
        self._add_section(scroll_frame, "📦 Sonderaufgaben", [
            "• Spezielle Aufgaben erfassen",
            "• Verantwortliche zuweisen",
            "• Status verfolgen (offen, in Bearbeitung, erledigt)",
            "• Erinnerungen und Fristen setzen",
            "",
            "📖 Aufgabe anlegen:",
            "1. Sidebar → '📦 Sonderaufgaben'",
            "2. 'Neue Aufgabe'",
            "3. Titel und Beschreibung eingeben",
            "4. Verantwortlichen zuweisen",
            "5. Frist setzen",
            "6. Status: 'Offen' auswählen",
            "7. 'Speichern'",
            "",
            "📖 Aufgabe abschließen:",
            "1. Aufgabe in Liste finden",
            "2. Status auf 'Erledigt' ändern",
            "3. Optional: Abschlusskommentar hinzufügen"
        ])
        
        self._add_section(scroll_frame, "🚨 19er (Code19)", [
            "• Code19-Meldungen erstellen",
            "• Automatische E-Mail-Generierung",
            "• Vorlagen für verschiedene Situationen",
            "• Schnelle Benachrichtigung",
            "",
            "📖 Code19 melden:",
            "1. Sidebar → '🚨 19er'",
            "2. Situation auswählen (z.B. medizinischer Notfall)",
            "3. Details eingeben",
            "4. 'Code19 auslösen' - E-Mail wird automatisch versendet"
        ])
        
        self._add_section(scroll_frame, "📞 Telefonnummern", [
            "• Zentrale Kontaktdatenbank",
            "• Wichtige Nummern schnell finden",
            "• Kategorien (intern, extern, Notfall)",
            "• Suche und Filter-Funktionen",
            "",
            "📖 Nummer finden:",
            "1. Sidebar → '📞 Telefonnummern'",
            "2. Suchfeld: Namen oder Abteilung eingeben",
            "3. Enter drücken",
            "4. Nummer aus Liste kopieren",
            "",
            "📖 Neue Nummer hinzufügen:",
            "1. Button 'Nummer hinzufügen'",
            "2. Name, Nummer, Kategorie eingeben",
            "3. 'Speichern'"
        ])
        
        self._add_section(scroll_frame, "📋 Dienstplan laden", [
            "• Excel-Dienstpläne laden",
            "• Automatische Analyse der Mitarbeiter",
            "• Erkennung von Diensten und Zeiten",
            "• Anzeige von Betreuer, Dispo, Kranken",
            "",
            "📖 Dienstplan laden:",
            "1. Sidebar → '📋 Dienstplan laden'",
            "2. 'Datei auswählen' klicken",
            "3. Excel-Datei (.xlsx) auswählen",
            "4. 'Öffnen' - Programm analysiert automatisch",
            "5. Warten bis 'Erfolgreich geladen' erscheint",
            "6. Mitarbeiter werden in Kategorien sortiert:",
            "   - Betreuer (normale Dienste)",
            "   - Dispo (Disposition)",
            "   - Kranke (rot markiert)",
            "7. Ansicht zeigt: Name, Dienst, Beginn, Ende"
        ])
        
        self._add_section(scroll_frame, "✏️ Dienstplan öffnen", [
            "• Excel-Dienstpläne direkt mit Excel öffnen",
            "• Ordnerbaum zur schnellen Navigation",
            "• Monatsordner durchsuchen",
            "• Dateien per Doppelklick öffnen",
            "",
            "📖 Dienstplan öffnen:",
            "1. Sidebar → '✏️ Dienstplan bearbeiten'",
            "2. Dialog öffnet sich mit Ordnerbaum",
            "3. Navigation:",
            "   📁 = Ordner (klicken zum Auf-/Zuklappen)",
            "   📄 = Excel-Datei",
            "4. Ordner aufklappen (z.B. '11_November')",
            "5. Gewünschte Datei finden (z.B. '06.11.2025.xlsx')",
            "6. Doppelklick auf Datei ODER",
            "7. Datei markieren + 'Öffnen'-Button",
            "8. Excel startet automatisch mit der Datei",
            "",
            "💡 Tipp: Sie können die Datei dann direkt in Excel bearbeiten!"
        ])
        
        self._add_section(scroll_frame, "⚙️ Einstellungen", [
            "• Benutzereinstellungen anpassen",
            "• Theme wechseln (Hell, Dunkel, System)",
            "• Fahrzeuge verwalten",
            "• Standardwerte festlegen",
            "",
            "📖 Theme ändern:",
            "1. Sidebar → '⚙️ Einstellungen'",
            "2. Tab 'Allgemein'",
            "3. Theme auswählen (Light/Dark/System)",
            "4. Änderung wird sofort übernommen",
            "",
            "ODER schneller:",
            "1. Ganz unten in Sidebar: Theme-Dropdown",
            "2. Auswahl treffen - fertig!"
        ])
        
        self._add_separator(scroll_frame)
        
        # Tipps und Hinweise
        tips_frame = ctk.CTkFrame(scroll_frame)
        tips_frame.pack(fill="x", pady=(20, 10))
        
        tips_title = ctk.CTkLabel(
            tips_frame,
            text="💡 Tipps & Hinweise",
            font=ctk.CTkFont(size=16, weight="bold"),
            anchor="w"
        )
        tips_title.pack(padx=15, pady=(15, 5), anchor="w")
        
        tips = [
            "• Alle Daten werden automatisch in einer SQLite-Datenbank gespeichert",
            "• Nutzen Sie die Suchfunktionen, um schnell Daten zu finden",
            "• Regelmäßige Backups werden empfohlen",
            "• Bei Problemen: Anwendung neu starten",
            "• Theme ändern: Sidebar ganz unten → Dropdown-Menü",
            "• Shortcuts: Viele Dialoge können mit Enter/ESC geschlossen werden",
            "• Dienstplan direkt in Excel bearbeiten: Schneller als in der App",
            "• Excel-Änderungen werden sofort gespeichert (beim Schließen)",
            "• Telefonnummern: Suche ist case-insensitive (Groß-/Kleinschreibung egal)",
            "• AOCC-Bericht: Generieren → Kopieren → In E-Mail einfügen"
        ]
        
        for tip in tips:
            tip_label = ctk.CTkLabel(
                tips_frame,
                text=tip,
                font=ctk.CTkFont(size=12),
                anchor="w",
                justify="left"
            )
            tip_label.pack(padx=20, pady=2, anchor="w", fill="x")
        
        # Version und Info
        info_frame = ctk.CTkFrame(scroll_frame)
        info_frame.pack(fill="x", pady=(20, 10))
        
        version_label = ctk.CTkLabel(
            info_frame,
            text="Version: 2.0 | © 2025 DRK Köln e.V.",
            font=ctk.CTkFont(size=11),
            text_color="gray"
        )
        version_label.pack(pady=15)
        
        # Schließen-Button
        close_btn = ctk.CTkButton(
            self,
            text="Schließen",
            command=self.destroy,
            width=200,
            height=40,
            font=ctk.CTkFont(size=14)
        )
        close_btn.pack(pady=(10, 20))
    
    def _add_section(self, parent, title, items):
        """Fügt einen Hilfe-Abschnitt hinzu"""
        section_frame = ctk.CTkFrame(parent)
        section_frame.pack(fill="x", pady=(10, 5))
        
        # Titel
        title_label = ctk.CTkLabel(
            section_frame,
            text=title,
            font=ctk.CTkFont(size=14, weight="bold"),
            anchor="w"
        )
        title_label.pack(padx=15, pady=(10, 5), anchor="w")
        
        # Items
        for item in items:
            item_label = ctk.CTkLabel(
                section_frame,
                text=item,
                font=ctk.CTkFont(size=12),
                anchor="w",
                justify="left"
            )
            item_label.pack(padx=20, pady=2, anchor="w", fill="x")
        
        # Abstand nach Sektion
        spacer = ctk.CTkLabel(section_frame, text="", height=5)
        spacer.pack()
    
    def _add_separator(self, parent):
        """Fügt Trennlinie hinzu"""
        separator = ctk.CTkFrame(parent, height=2, fg_color="gray30")
        separator.pack(fill="x", pady=15, padx=20)
    
    def _add_quickstart_section(self, parent):
        """Fügt Schnellstart-Anleitung hinzu"""
        quickstart_frame = ctk.CTkFrame(parent, fg_color="#1a5f3f")
        quickstart_frame.pack(fill="x", pady=(10, 5))
        
        title = ctk.CTkLabel(
            quickstart_frame,
            text="🚀 Schnellstart-Anleitung",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="white"
        )
        title.pack(padx=20, pady=(15, 10))
        
        steps = [
            "1️⃣ Programmstart: Das Dashboard zeigt Ihnen die Tagesübersicht",
            "2️⃣ Navigation: Nutzen Sie die Sidebar links für alle Funktionen",
            "3️⃣ Ereignis erfassen: Sidebar → Ereignisse → Typ wählen → Speichern",
            "4️⃣ Fahrzeug eintragen: Sidebar → Fahrzeuge → Hinzufügen",
            "5️⃣ Dienstplan öffnen: Sidebar → Dienstplan bearbeiten → Datei wählen",
            "6️⃣ Hilfe: Jederzeit durch Klick auf diesen Button (❓ Hilfe) verfügbar"
        ]
        
        for step in steps:
            step_label = ctk.CTkLabel(
                quickstart_frame,
                text=step,
                font=ctk.CTkFont(size=13),
                anchor="w",
                justify="left",
                text_color="white"
            )
            step_label.pack(padx=25, pady=3, anchor="w", fill="x")
        
        tip_label = ctk.CTkLabel(
            quickstart_frame,
            text="💡 Tipp: Alle Änderungen werden automatisch gespeichert!",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#90EE90"
        )
        tip_label.pack(padx=20, pady=(10, 15))
