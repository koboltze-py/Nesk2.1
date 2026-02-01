"""
Ordnerbaum-Dialog für Dienstplan-Bearbeitung
"""
import customtkinter as ctk
from tkinter import ttk, messagebox
import tkinter as tk
import os
from pathlib import Path


class DienstplanOrdnerDialog(ctk.CTkToplevel):
    """Dialog mit Ordnerbaum für Dienstplan-Auswahl"""
    
    def __init__(self, parent):
        super().__init__(parent)
        
        self.title("Dienstplan öffnen - Datei auswählen")
        self.geometry("700x600")
        
        # Modal machen
        self.transient(parent)
        self.grab_set()
        
        # Zentrieren
        self.update_idletasks()
        x = parent.winfo_x() + (parent.winfo_width() - 700) // 2
        y = parent.winfo_y() + (parent.winfo_height() - 600) // 2
        self.geometry(f"+{x}+{y}")
        
        # Base-Pfad für Dienstpläne
        self.base_path = r"C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\04_Tagesdienstpläne"
        
        self.parent_window = parent
        self.selected_file = None
        
        self.create_widgets()
        
        # Ordnerbaum laden
        self._load_folder_tree()
    
    def create_widgets(self):
        """Erstellt die Dialog-Inhalte"""
        
        # Header
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.pack(fill="x", padx=20, pady=(20, 10))
        
        title_label = ctk.CTkLabel(
            header_frame,
            text="📋 Dienstplan öffnen",
            font=ctk.CTkFont(size=20, weight="bold")
        )
        title_label.pack()
        
        info_label = ctk.CTkLabel(
            header_frame,
            text="Wählen Sie eine Excel-Datei aus, um sie in das Programm zu laden",
            font=ctk.CTkFont(size=12)
        )
        info_label.pack(pady=(5, 0))
        
        # Pfad-Anzeige
        path_frame = ctk.CTkFrame(self)
        path_frame.pack(fill="x", padx=20, pady=10)
        
        path_label = ctk.CTkLabel(
            path_frame,
            text="📁 Basis-Ordner:",
            font=ctk.CTkFont(size=11, weight="bold")
        )
        path_label.pack(side="left", padx=(10, 5), pady=10)
        
        # Gekürzte Pfadanzeige
        short_path = "...04_Tagesdienstpläne"
        path_value = ctk.CTkLabel(
            path_frame,
            text=short_path,
            font=ctk.CTkFont(size=11),
            text_color="gray"
        )
        path_value.pack(side="left", padx=5, pady=10)
        
        # Treeview für Ordnerstruktur
        tree_frame = ctk.CTkFrame(self)
        tree_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Scrollbars
        tree_scroll_y = ttk.Scrollbar(tree_frame, orient="vertical")
        tree_scroll_y.pack(side="right", fill="y")
        
        tree_scroll_x = ttk.Scrollbar(tree_frame, orient="horizontal")
        tree_scroll_x.pack(side="bottom", fill="x")
        
        # Treeview mit größerer Schrift
        style = ttk.Style()
        style.configure("Treeview", font=("Segoe UI", 12), rowheight=30)
        style.configure("Treeview.Heading", font=("Segoe UI", 13, "bold"))
        
        self.tree = ttk.Treeview(
            tree_frame,
            yscrollcommand=tree_scroll_y.set,
            xscrollcommand=tree_scroll_x.set,
            show="tree"
        )
        self.tree.pack(fill="both", expand=True)
        
        tree_scroll_y.config(command=self.tree.yview)
        tree_scroll_x.config(command=self.tree.xview)
        
        # Doppelklick-Event
        self.tree.bind("<Double-Button-1>", self._on_double_click)
        
        # Button-Leiste
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=(10, 20))
        
        cancel_btn = ctk.CTkButton(
            btn_frame,
            text="Abbrechen",
            command=self.destroy,
            width=150,
            height=40,
            font=ctk.CTkFont(size=14)
        )
        cancel_btn.pack(side="right", padx=(10, 0))
        
        select_btn = ctk.CTkButton(
            btn_frame,
            text="Laden",
            command=self._open_selected,
            width=150,
            height=40,
            font=ctk.CTkFont(size=14),
            fg_color="#2FA572",
            hover_color="#1F8A5F"
        )
        select_btn.pack(side="right")
    
    def _load_folder_tree(self):
        """Lädt Ordnerstruktur in Treeview"""
        if not os.path.exists(self.base_path):
            self.tree.insert("", "end", text="❌ Ordner nicht gefunden", tags=("error",))
            return
        
        try:
            self._add_tree_items("", self.base_path)
            # Ersten Ordner aufklappen
            if self.tree.get_children():
                first_item = self.tree.get_children()[0]
                self.tree.item(first_item, open=True)
        except Exception as e:
            print(f"Fehler beim Laden des Ordnerbaums: {e}")
            self.tree.insert("", "end", text=f"❌ Fehler: {str(e)}", tags=("error",))
    
    def _add_tree_items(self, parent_id, path):
        """Fügt Ordner und Dateien zum Baum hinzu (rekursiv)"""
        try:
            items = os.listdir(path)
            
            # Sortiere: Erst Ordner, dann Dateien
            folders = sorted([item for item in items if os.path.isdir(os.path.join(path, item))])
            files = sorted([item for item in items if os.path.isfile(os.path.join(path, item)) and item.endswith('.xlsx')])
            
            # Ordner hinzufügen
            for folder in folders:
                folder_path = os.path.join(path, folder)
                folder_id = self.tree.insert(
                    parent_id,
                    "end",
                    text=f"📁 {folder}",
                    values=(folder_path,),
                    tags=("folder",)
                )
                # Rekursiv Unterordner hinzufügen
                self._add_tree_items(folder_id, folder_path)
            
            # Dateien hinzufügen
            for file in files:
                file_path = os.path.join(path, file)
                self.tree.insert(
                    parent_id,
                    "end",
                    text=f"📄 {file}",
                    values=(file_path,),
                    tags=("file",)
                )
        except PermissionError:
            self.tree.insert(parent_id, "end", text="⚠️ Zugriff verweigert", tags=("error",))
        except Exception as e:
            print(f"Fehler beim Durchsuchen von {path}: {e}")
    
    def _on_double_click(self, event):
        """Behandelt Doppelklick auf Datei"""
        selection = self.tree.selection()
        if not selection:
            return
        
        item = selection[0]
        tags = self.tree.item(item, "tags")
        
        # Nur Dateien können geöffnet werden
        if "file" in tags:
            self._open_selected()
        elif "folder" in tags:
            # Ordner auf-/zuklappen
            if self.tree.item(item, "open"):
                self.tree.item(item, open=False)
            else:
                self.tree.item(item, open=True)
    
    def _open_selected(self):
        """Lädt die ausgewählte Datei in das Programm"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning(
                "Keine Auswahl",
                "Bitte wählen Sie eine Excel-Datei aus.",
                parent=self
            )
            return
        
        item = selection[0]
        tags = self.tree.item(item, "tags")
        
        # Prüfen ob es eine Datei ist
        if "file" not in tags:
            messagebox.showwarning(
                "Keine Datei",
                "Bitte wählen Sie eine Excel-Datei (nicht einen Ordner).",
                parent=self
            )
            return
        
        # Pfad abrufen
        values = self.tree.item(item, "values")
        if values:
            file_path = values[0]
            self.selected_file = file_path
            
            # Dienstplan in das Programm laden
            try:
                from pathlib import Path
                from datetime import datetime
                import sys
                import os
                import re
                from tkinter import simpledialog
                
                # Extrahiere Datum aus Dateiname
                filename = Path(file_path).stem  # ohne .xlsx
                datum = None
                erkanntes_format = None
                
                # Versuche verschiedene Formate
                # 4-stelliges Jahr
                date_formats = [
                    ("%d.%m.%Y", "TT.MM.JJJJ"),
                    ("%Y_%m_%d", "JJJJ_MM_TT"),
                    ("%d-%m-%Y", "TT-MM-JJJJ"),
                    ("%Y-%m-%d", "JJJJ-MM-TT"),
                    ("%d.%m.%y", "TT.MM.JJ"),  # 2-stelliges Jahr
                    ("%y_%m_%d", "JJ_MM_TT"),
                    ("%d-%m-%y", "TT-MM-JJ"),
                    ("%y-%m-%d", "JJ-MM-TT")
                ]
                
                for fmt, fmt_name in date_formats:
                    try:
                        datum = datetime.strptime(filename, fmt)
                        erkanntes_format = fmt_name
                        print(f"✓ Datum aus Dateiname erkannt: {datum.strftime('%d.%m.%Y')} (Format: {fmt_name})")
                        break
                    except ValueError:
                        continue
                
                # Wenn direktes Parsen fehlschlägt, versuche Datum im Dateinamen zu finden
                if datum is None:
                    # Suche nach Datumsmustern im Dateinamen
                    patterns = [
                        (r'(\d{2})\.(\d{2})\.(\d{4})', lambda m: datetime(int(m.group(3)), int(m.group(2)), int(m.group(1)))),
                        (r'(\d{2})\.(\d{2})\.(\d{2})', lambda m: datetime(2000 + int(m.group(3)), int(m.group(2)), int(m.group(1)))),
                        (r'(\d{4})[-_](\d{2})[-_](\d{2})', lambda m: datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)))),
                        (r'(\d{2})[-_](\d{2})[-_](\d{4})', lambda m: datetime(int(m.group(3)), int(m.group(2)), int(m.group(1)))),
                        (r'(\d{2})[-_](\d{2})[-_](\d{2})', lambda m: datetime(2000 + int(m.group(3)), int(m.group(2)), int(m.group(1)))),
                    ]
                    
                    for pattern, date_func in patterns:
                        match = re.search(pattern, filename)
                        if match:
                            try:
                                datum = date_func(match)
                                print(f"✓ Datum im Dateinamen gefunden: {datum.strftime('%d.%m.%Y')}")
                                break
                            except (ValueError, IndexError):
                                continue
                
                # Wenn immer noch kein Datum gefunden, Benutzer fragen
                if datum is None:
                    print(f"⚠️ Konnte Datum nicht aus Dateiname extrahieren: {filename}")
                    
                    # Benutzer nach Datum fragen
                    datum_input = simpledialog.askstring(
                        "Datum eingeben",
                        f"Dateiname: {filename}\n\nBitte geben Sie das Datum für diesen Dienstplan ein:\n(Format: TT.MM.JJJJ oder TT.MM.JJ)",
                        parent=self
                    )
                    
                    if not datum_input:
                        print("Abgebrochen - kein Datum eingegeben")
                        return
                    
                    # Versuche Eingabe zu parsen
                    for fmt in ["%d.%m.%Y", "%d.%m.%y", "%d-%m-%Y", "%d-%m-%y"]:
                        try:
                            datum = datetime.strptime(datum_input.strip(), fmt)
                            print(f"✓ Datum aus Benutzereingabe: {datum.strftime('%d.%m.%Y')}")
                            break
                        except ValueError:
                            continue
                    
                    if datum is None:
                        messagebox.showerror(
                            "Fehler",
                            f"Ungültiges Datumsformat: {datum_input}\n\nBitte verwenden Sie TT.MM.JJJJ oder TT.MM.JJ",
                            parent=self
                        )
                        return
                
                # Importiere Parser
                sys.path.insert(0, str(Path(__file__).parent.parent / "Function"))
                from dienstplan_parser import DienstplanParser
                
                # Parse Datei
                print(f"📋 Lade Dienstplan: {file_path}")
                parser = DienstplanParser(file_path)
                daten = parser.parse()
                
                if not daten:
                    messagebox.showerror(
                        "Fehler",
                        "Dienstplan konnte nicht gelesen werden.",
                        parent=self
                    )
                    return
                
                # Speichere in Datenbank (über parent window)
                if hasattr(self.parent_window, 'dashboard_mgr'):
                    db = self.parent_window.dashboard_mgr.db
                    
                    # Lösche alte Einträge für dieses Datum
                    datum_str = datum.strftime('%Y-%m-%d')
                    db.delete_dienstplan_by_datum(datum_str)
                    
                    # Erstelle neuen Dienstplan
                    dienstplan_id = db.add_dienstplan(datum.date(), Path(file_path).name, file_path)
                    
                    # Füge Einträge hinzu
                    for person in daten['betreuer']:
                        db.add_dienstplan_eintrag(dienstplan_id, person)
                    
                    for person in daten['dispo']:
                        db.add_dienstplan_eintrag(dienstplan_id, person)
                    
                    for person in daten['kranke']:
                        db.add_dienstplan_eintrag(dienstplan_id, person)
                    
                    print(f"✅ Dienstplan erfolgreich geladen: {Path(file_path).name}")
                    print(f"   Betreuer: {len(daten['betreuer'])}, Dispo: {len(daten['dispo'])}, Kranke: {len(daten['kranke'])}")
                    
                    # Setze diesen Dienstplan als aktiven Dienstplan für das Dashboard
                    from Function.dashboard import DashboardManager
                    dashboard_mgr = DashboardManager()
                    dashboard_mgr.set_aktiver_dienstplan(dienstplan_id)
                    
                    # Erfolgsmeldung
                    messagebox.showinfo(
                        "Erfolg",
                        f"Dienstplan erfolgreich geladen:\n\n{Path(file_path).name}\n\nBetreuer: {len(daten['betreuer'])}\nDispo: {len(daten['dispo'])}\nKranke: {len(daten['kranke'])}",
                        parent=self
                    )
                    
                    # Dashboard neu laden
                    if hasattr(self.parent_window, 'refresh_dashboard'):
                        self.parent_window.refresh_dashboard()
                    
                    self.destroy()
                else:
                    messagebox.showerror(
                        "Fehler",
                        "Dashboard Manager nicht verfügbar.",
                        parent=self
                    )
                    
            except Exception as e:
                import traceback
                traceback.print_exc()
                messagebox.showerror(
                    "Fehler",
                    f"Fehler beim Laden der Datei:\n{str(e)}",
                    parent=self
                )
                print(f"❌ Fehler beim Laden: {e}")
