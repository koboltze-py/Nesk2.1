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
            text="Wählen Sie eine Excel-Datei aus (wird direkt mit Excel geöffnet)",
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
            text="Öffnen",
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
        """Öffnet die ausgewählte Datei mit Excel"""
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
            
            # Datei direkt mit Excel öffnen
            try:
                import os
                os.startfile(file_path)
                print(f"✅ Excel-Datei geöffnet: {file_path}")
                
                # Info-Message (optional)
                messagebox.showinfo(
                    "Datei geöffnet",
                    f"Die Datei wurde mit Excel geöffnet:\n\n{os.path.basename(file_path)}",
                    parent=self
                )
                
                self.destroy()
            except Exception as e:
                messagebox.showerror(
                    "Fehler",
                    f"Fehler beim Öffnen der Datei:\n{str(e)}",
                    parent=self
                )
                print(f"❌ Fehler beim Öffnen: {e}")
