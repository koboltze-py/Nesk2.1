"""
GUI Builder - Vereinfacht das Erstellen von CustomTkinter Widgets
"""
import customtkinter as ctk
from typing import Callable, Optional, Dict, Any


class GUIBuilder:
    """Helper-Klasse zum einfachen Erstellen von GUI-Elementen"""
    
    @staticmethod
    def create_button(
        parent,
        text: str,
        command: Callable,
        width: int = 200,
        height: int = 40,
        font_size: int = 14,
        bold: bool = False,
        **kwargs
    ) -> ctk.CTkButton:
        """
        Erstellt einen Button mit Standard-Einstellungen
        
        Args:
            parent: Eltern-Widget
            text: Button-Text
            command: Callback-Funktion
            width: Breite
            height: Höhe
            font_size: Schriftgröße
            bold: Fett gedruckt
            **kwargs: Weitere CTkButton-Parameter
            
        Returns:
            CTkButton
        """
        weight = "bold" if bold else "normal"
        return ctk.CTkButton(
            parent,
            text=text,
            command=command,
            width=width,
            height=height,
            font=ctk.CTkFont(size=font_size, weight=weight),
            **kwargs
        )
    
    @staticmethod
    def create_label(
        parent,
        text: str,
        font_size: int = 12,
        bold: bool = False,
        **kwargs
    ) -> ctk.CTkLabel:
        """
        Erstellt ein Label mit Standard-Einstellungen
        
        Args:
            parent: Eltern-Widget
            text: Label-Text
            font_size: Schriftgröße
            bold: Fett gedruckt
            **kwargs: Weitere CTkLabel-Parameter
            
        Returns:
            CTkLabel
        """
        weight = "bold" if bold else "normal"
        return ctk.CTkLabel(
            parent,
            text=text,
            font=ctk.CTkFont(size=font_size, weight=weight),
            **kwargs
        )
    
    @staticmethod
    def create_textbox(
        parent,
        width: int = 400,
        height: int = 300,
        font_size: int = 12,
        **kwargs
    ) -> ctk.CTkTextbox:
        """
        Erstellt eine Textbox mit Standard-Einstellungen
        
        Args:
            parent: Eltern-Widget
            width: Breite
            height: Höhe
            font_size: Schriftgröße
            **kwargs: Weitere CTkTextbox-Parameter
            
        Returns:
            CTkTextbox
        """
        return ctk.CTkTextbox(
            parent,
            width=width,
            height=height,
            font=ctk.CTkFont(size=font_size),
            **kwargs
        )
    
    @staticmethod
    def create_entry(
        parent,
        placeholder: str = "",
        width: int = 200,
        **kwargs
    ) -> ctk.CTkEntry:
        """
        Erstellt ein Eingabefeld
        
        Args:
            parent: Eltern-Widget
            placeholder: Platzhalter-Text
            width: Breite
            **kwargs: Weitere CTkEntry-Parameter
            
        Returns:
            CTkEntry
        """
        return ctk.CTkEntry(
            parent,
            placeholder_text=placeholder,
            width=width,
            **kwargs
        )
    
    @staticmethod
    def create_frame(
        parent,
        width: Optional[int] = None,
        height: Optional[int] = None,
        **kwargs
    ) -> ctk.CTkFrame:
        """
        Erstellt einen Frame-Container
        
        Args:
            parent: Eltern-Widget
            width: Breite (optional)
            height: Höhe (optional)
            **kwargs: Weitere CTkFrame-Parameter
            
        Returns:
            CTkFrame
        """
        frame_kwargs = kwargs.copy()
        if width:
            frame_kwargs['width'] = width
        if height:
            frame_kwargs['height'] = height
            
        return ctk.CTkFrame(parent, **frame_kwargs)
    
    @staticmethod
    def create_option_menu(
        parent,
        values: list,
        command: Optional[Callable] = None,
        default: Optional[str] = None,
        width: int = 200,
        **kwargs
    ) -> ctk.CTkOptionMenu:
        """
        Erstellt ein Dropdown-Menü
        
        Args:
            parent: Eltern-Widget
            values: Liste der Optionen
            command: Callback-Funktion
            default: Standard-Wert
            width: Breite
            **kwargs: Weitere CTkOptionMenu-Parameter
            
        Returns:
            CTkOptionMenu
        """
        menu = ctk.CTkOptionMenu(
            parent,
            values=values,
            command=command,
            width=width,
            **kwargs
        )
        if default and default in values:
            menu.set(default)
        return menu
    
    @staticmethod
    def create_checkbox(
        parent,
        text: str,
        command: Optional[Callable] = None,
        **kwargs
    ) -> ctk.CTkCheckBox:
        """
        Erstellt eine Checkbox
        
        Args:
            parent: Eltern-Widget
            text: Label-Text
            command: Callback-Funktion
            **kwargs: Weitere CTkCheckBox-Parameter
            
        Returns:
            CTkCheckBox
        """
        return ctk.CTkCheckBox(
            parent,
            text=text,
            command=command,
            **kwargs
        )
    
    @staticmethod
    def create_switch(
        parent,
        text: str,
        command: Optional[Callable] = None,
        **kwargs
    ) -> ctk.CTkSwitch:
        """
        Erstellt einen Switch/Toggle
        
        Args:
            parent: Eltern-Widget
            text: Label-Text
            command: Callback-Funktion
            **kwargs: Weitere CTkSwitch-Parameter
            
        Returns:
            CTkSwitch
        """
        return ctk.CTkSwitch(
            parent,
            text=text,
            command=command,
            **kwargs
        )
    
    @staticmethod
    def create_slider(
        parent,
        from_: float = 0,
        to: float = 100,
        command: Optional[Callable] = None,
        width: int = 200,
        **kwargs
    ) -> ctk.CTkSlider:
        """
        Erstellt einen Slider
        
        Args:
            parent: Eltern-Widget
            from_: Minimum-Wert
            to: Maximum-Wert
            command: Callback-Funktion
            width: Breite
            **kwargs: Weitere CTkSlider-Parameter
            
        Returns:
            CTkSlider
        """
        return ctk.CTkSlider(
            parent,
            from_=from_,
            to=to,
            command=command,
            width=width,
            **kwargs
        )
    
    @staticmethod
    def create_progress_bar(
        parent,
        width: int = 200,
        **kwargs
    ) -> ctk.CTkProgressBar:
        """
        Erstellt eine Fortschrittsanzeige
        
        Args:
            parent: Eltern-Widget
            width: Breite
            **kwargs: Weitere CTkProgressBar-Parameter
            
        Returns:
            CTkProgressBar
        """
        return ctk.CTkProgressBar(
            parent,
            width=width,
            **kwargs
        )
    
    @staticmethod
    def create_tabview(
        parent,
        tabs: list,
        width: int = 800,
        height: int = 500,
        **kwargs
    ) -> ctk.CTkTabview:
        """
        Erstellt ein Tab-Widget mit mehreren Tabs
        
        Args:
            parent: Eltern-Widget
            tabs: Liste der Tab-Namen
            width: Breite
            height: Höhe
            **kwargs: Weitere CTkTabview-Parameter
            
        Returns:
            CTkTabview
        """
        tabview = ctk.CTkTabview(parent, width=width, height=height, **kwargs)
        for tab_name in tabs:
            tabview.add(tab_name)
        return tabview


class LayoutHelper:
    """Helper-Klasse für Layout-Management"""
    
    @staticmethod
    def pack_with_padding(widget, padx: int = 10, pady: int = 10, **kwargs):
        """Pack mit Standard-Padding"""
        widget.pack(padx=padx, pady=pady, **kwargs)
    
    @staticmethod
    def grid_centered(widget, row: int, column: int, padx: int = 10, pady: int = 10, **kwargs):
        """Grid mit Zentrierung"""
        widget.grid(row=row, column=column, padx=padx, pady=pady, **kwargs)
    
    @staticmethod
    def create_form_row(
        parent,
        label_text: str,
        entry_placeholder: str = "",
        row: int = 0
    ) -> tuple:
        """
        Erstellt eine Formular-Zeile mit Label und Entry
        
        Args:
            parent: Eltern-Widget
            label_text: Text für das Label
            entry_placeholder: Platzhalter für Entry
            row: Grid-Zeile
            
        Returns:
            Tuple (Label, Entry)
        """
        label = GUIBuilder.create_label(parent, label_text)
        label.grid(row=row, column=0, padx=10, pady=5, sticky="e")
        
        entry = GUIBuilder.create_entry(parent, entry_placeholder)
        entry.grid(row=row, column=1, padx=10, pady=5, sticky="w")
        
        return label, entry
    
    @staticmethod
    def create_button_row(
        parent,
        buttons: list,
        pady: int = 10
    ):
        """
        Erstellt eine Zeile mit mehreren Buttons
        
        Args:
            parent: Eltern-Widget
            buttons: Liste von (text, command) Tupeln
            pady: Vertikales Padding
        """
        button_frame = GUIBuilder.create_frame(parent)
        button_frame.pack(pady=pady)
        
        for text, command in buttons:
            btn = GUIBuilder.create_button(button_frame, text, command, width=150)
            btn.pack(side="left", padx=5)
        
        return button_frame


# Beispiel-Templates
class Templates:
    """Vordefinierte GUI-Templates"""
    
    @staticmethod
    def create_data_entry_tab(parent, title: str, on_submit: Callable) -> Dict[str, Any]:
        """
        Template für Dateneingabe-Tab
        
        Args:
            parent: Eltern-Widget
            title: Titel des Tabs
            on_submit: Callback für Submit-Button
            
        Returns:
            Dict mit allen Widgets
        """
        widgets = {}
        
        # Titel
        widgets['title'] = GUIBuilder.create_label(
            parent, title, font_size=18, bold=True
        )
        widgets['title'].pack(pady=20)
        
        # Formular-Frame
        form_frame = GUIBuilder.create_frame(parent)
        form_frame.pack(pady=10)
        widgets['form_frame'] = form_frame
        
        # Beispiel-Felder
        widgets['name_label'], widgets['name_entry'] = LayoutHelper.create_form_row(
            form_frame, "Name:", "Bitte Namen eingeben", 0
        )
        
        widgets['email_label'], widgets['email_entry'] = LayoutHelper.create_form_row(
            form_frame, "E-Mail:", "beispiel@email.de", 1
        )
        
        # Submit Button
        widgets['submit_btn'] = GUIBuilder.create_button(
            parent, "Absenden", on_submit
        )
        widgets['submit_btn'].pack(pady=20)
        
        # Status Textbox
        widgets['status_textbox'] = GUIBuilder.create_textbox(
            parent, width=600, height=200
        )
        widgets['status_textbox'].pack(pady=10)
        
        return widgets
    
    @staticmethod
    def create_settings_tab(parent) -> Dict[str, Any]:
        """
        Template für Einstellungen-Tab
        
        Args:
            parent: Eltern-Widget
            
        Returns:
            Dict mit allen Widgets
        """
        widgets = {}
        
        # Titel
        widgets['title'] = GUIBuilder.create_label(
            parent, "Einstellungen", font_size=18, bold=True
        )
        widgets['title'].pack(pady=20)
        
        # Theme-Auswahl
        theme_frame = GUIBuilder.create_frame(parent)
        theme_frame.pack(pady=10)
        
        widgets['theme_label'] = GUIBuilder.create_label(
            theme_frame, "Erscheinungsbild:", font_size=14
        )
        widgets['theme_label'].pack(pady=10)
        
        widgets['theme_menu'] = GUIBuilder.create_option_menu(
            theme_frame,
            values=["System", "Dark", "Light"],
            default="System",
            command=lambda choice: ctk.set_appearance_mode(choice)
        )
        widgets['theme_menu'].pack(pady=10)
        
        # Auto-Save Checkbox
        widgets['autosave_checkbox'] = GUIBuilder.create_checkbox(
            parent, "Automatisch speichern"
        )
        widgets['autosave_checkbox'].pack(pady=10)
        
        return widgets


if __name__ == "__main__":
    # Test des GUI Builders
    app = ctk.CTk()
    app.title("GUI Builder Test")
    app.geometry("800x600")
    
    # Test-Button erstellen
    def test_action():
        print("Button geklickt!")
    
    btn = GUIBuilder.create_button(app, "Test Button", test_action)
    btn.pack(pady=20)
    
    # Test-Label
    label = GUIBuilder.create_label(app, "Dies ist ein Test-Label", font_size=16, bold=True)
    label.pack(pady=10)
    
    app.mainloop()
