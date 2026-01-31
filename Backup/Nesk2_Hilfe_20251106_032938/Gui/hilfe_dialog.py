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
        
        # Hilfe-Inhalte
        self._add_section(scroll_frame, "🏠 Tagesübersicht", [
            "• Zentrale Dashboard-Ansicht mit wichtigen Informationen",
            "• Ereignisse des Tages anzeigen und verwalten",
            "• Fahrzeugstatus und Kilometerstand erfassen",
            "• Mitarbeiter-Anwesenheit überprüfen",
            "• Schnellzugriff auf häufig genutzte Funktionen"
        ])
        
        self._add_section(scroll_frame, "📋 Ereignisse", [
            "• Ereignisse erfassen (Patient, Sonstiges, Hilfeleistung)",
            "• Details eingeben: Uhrzeit, Beschreibung, Betreuer",
            "• Ereignisse bearbeiten und löschen",
            "• Automatische Speicherung in Datenbank",
            "• Alte Ereignisse werden automatisch bereinigt"
        ])
        
        self._add_section(scroll_frame, "🚗 Fahrzeuge", [
            "• Fahrzeug hinzufügen/bearbeiten/löschen",
            "• Kilometerstand erfassen und verfolgen",
            "• Checklisten für Fahrzeuge erstellen",
            "• Status-Übersicht (verfügbar, im Einsatz, Wartung)"
        ])
        
        self._add_section(scroll_frame, "👥 Mitarbeiter", [
            "• Mitarbeiter-Stammdaten verwalten",
            "• Anwesenheit erfassen",
            "• Dienstkategorien zuweisen (Betreuer, Dispo, etc.)",
            "• Kontaktdaten speichern"
        ])
        
        self._add_section(scroll_frame, "📞 AOCC Lagerbericht", [
            "• Lagerbericht für Airport Operations Control Center",
            "• Tägliche Meldungen erstellen",
            "• Automatische Formatierung",
            "• Direkter Versand oder Kopieren"
        ])
        
        self._add_section(scroll_frame, "📄 Checklisten & Vordrucke", [
            "• Vordefinierte Checklisten für verschiedene Aufgaben",
            "• Vordrucke öffnen und bearbeiten",
            "• Neue Checklisten erstellen",
            "• PDF-Dokumente direkt öffnen"
        ])
        
        self._add_section(scroll_frame, "🩹 Unfallmeldebogen", [
            "• Unfälle dokumentieren",
            "• Strukturierte Erfassung aller relevanten Daten",
            "• Automatische Nummerierung",
            "• Export als Word-Dokument"
        ])
        
        self._add_section(scroll_frame, "🤒 Krankmeldungen", [
            "• Krankmeldungen erfassen",
            "• Zeiträume festlegen",
            "• Automatische Benachrichtigungen",
            "• Übersicht aller Krankmeldungen"
        ])
        
        self._add_section(scroll_frame, "📧 Mail und Scan", [
            "• E-Mails direkt aus der Anwendung versenden",
            "• Dokumente scannen und anhängen",
            "• Vorlagen für häufige Mails",
            "• Automatische Signatur"
        ])
        
        self._add_section(scroll_frame, "📦 Sonderaufgaben", [
            "• Spezielle Aufgaben erfassen",
            "• Verantwortliche zuweisen",
            "• Status verfolgen (offen, in Bearbeitung, erledigt)",
            "• Erinnerungen und Fristen setzen"
        ])
        
        self._add_section(scroll_frame, "🚨 19er (Code19)", [
            "• Code19-Meldungen erstellen",
            "• Automatische E-Mail-Generierung",
            "• Vorlagen für verschiedene Situationen",
            "• Schnelle Benachrichtigung"
        ])
        
        self._add_section(scroll_frame, "📞 Telefonnummern", [
            "• Zentrale Kontaktdatenbank",
            "• Wichtige Nummern schnell finden",
            "• Kategorien (intern, extern, Notfall)",
            "• Suche und Filter-Funktionen"
        ])
        
        self._add_section(scroll_frame, "📦 Archiv", [
            "• Alte Daten archivieren",
            "• Archiv durchsuchen",
            "• Daten wiederherstellen",
            "• Platzsparende Speicherung"
        ])
        
        self._add_section(scroll_frame, "📋 Dienstplan laden", [
            "• Excel-Dienstpläne laden",
            "• Automatische Analyse der Mitarbeiter",
            "• Erkennung von Diensten und Zeiten",
            "• Anzeige von Betreuer, Dispo, Kranken"
        ])
        
        self._add_section(scroll_frame, "✏️ Dienstplan bearbeiten", [
            "• Geladene Dienstpläne bearbeiten",
            "• Farb-Markierungen für Bulmorfahrer (gelb)",
            "• Krankmeldungen markieren (rot)",
            "• Änderungen in Excel-Datei zurückschreiben",
            "• Ordnerbaum zur Navigation durch Dienstpläne",
            "• Excel-Datei direkt öffnen",
            "• Rückgängig-Funktion für Markierungen",
            "• Struktur-erhaltende Speicherung"
        ])
        
        self._add_section(scroll_frame, "⚙️ Einstellungen", [
            "• Benutzereinstellungen anpassen",
            "• Theme wechseln (Hell, Dunkel, System)",
            "• Standardwerte festlegen",
            "• Datenbank-Pfade konfigurieren"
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
            "• Die Dienstplan-Bearbeitung erhält die Excel-Struktur vollständig",
            "• Leere Dienst-Felder bei kranken Mitarbeitern sind korrekt",
            "• Debug-Ausgaben erscheinen im Terminal (für Fehlersuche)"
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
