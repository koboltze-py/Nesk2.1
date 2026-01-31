# GUI Builder Anleitung

## Übersicht

Der GUI Builder vereinfacht die Erstellung von CustomTkinter Widgets mit vorgefertigten Funktionen und Templates.

## Verwendung

### 1. Import

```python
from Gui.gui_builder import GUIBuilder, LayoutHelper, Templates
```

### 2. Widgets erstellen

#### Button
```python
button = GUIBuilder.create_button(
    parent=self,
    text="Klick mich",
    command=self.on_button_click,
    width=200,
    height=40,
    font_size=14
)
button.pack(pady=10)
```

#### Label
```python
label = GUIBuilder.create_label(
    parent=self,
    text="Überschrift",
    font_size=18,
    bold=True
)
label.pack(pady=5)
```

#### Textbox
```python
textbox = GUIBuilder.create_textbox(
    parent=self,
    width=600,
    height=300,
    font_size=12
)
textbox.pack(pady=10)
```

#### Eingabefeld (Entry)
```python
entry = GUIBuilder.create_entry(
    parent=self,
    placeholder="Bitte eingeben...",
    width=300
)
entry.pack(pady=5)
```

#### Dropdown-Menü
```python
menu = GUIBuilder.create_option_menu(
    parent=self,
    values=["Option 1", "Option 2", "Option 3"],
    command=self.on_selection_changed,
    default="Option 1",
    width=200
)
menu.pack(pady=10)
```

#### Checkbox
```python
checkbox = GUIBuilder.create_checkbox(
    parent=self,
    text="Diese Option aktivieren",
    command=self.on_checkbox_changed
)
checkbox.pack(pady=5)
```

#### Switch/Toggle
```python
switch = GUIBuilder.create_switch(
    parent=self,
    text="Feature aktivieren",
    command=self.on_switch_toggled
)
switch.pack(pady=5)
```

#### Slider
```python
slider = GUIBuilder.create_slider(
    parent=self,
    from_=0,
    to=100,
    command=self.on_slider_changed,
    width=300
)
slider.pack(pady=10)
```

#### Fortschrittsanzeige
```python
progress = GUIBuilder.create_progress_bar(
    parent=self,
    width=300
)
progress.pack(pady=10)
progress.set(0.5)  # 50%
```

#### Frame (Container)
```python
frame = GUIBuilder.create_frame(
    parent=self,
    width=600,
    height=400
)
frame.pack(pady=10)
```

#### TabView
```python
tabview = GUIBuilder.create_tabview(
    parent=self,
    tabs=["Tab 1", "Tab 2", "Tab 3"],
    width=800,
    height=500
)
tabview.pack(pady=10)

# Zugriff auf einzelne Tabs
tab1 = tabview.tab("Tab 1")
```

### 3. Layout-Helper

#### Formular-Zeile erstellen
```python
# Erstellt Label + Entry in einer Zeile
label, entry = LayoutHelper.create_form_row(
    parent=form_frame,
    label_text="Name:",
    entry_placeholder="Bitte Namen eingeben",
    row=0
)
```

#### Button-Zeile erstellen
```python
buttons = [
    ("Speichern", self.save),
    ("Laden", self.load),
    ("Zurücksetzen", self.reset)
]

button_frame = LayoutHelper.create_button_row(
    parent=self,
    buttons=buttons,
    pady=20
)
```

### 4. Templates verwenden

#### Dateneingabe-Tab
```python
def on_submit():
    print("Formular abgeschickt!")

widgets = Templates.create_data_entry_tab(
    parent=my_tab,
    title="Neue Daten eingeben",
    on_submit=on_submit
)

# Zugriff auf Widgets
name = widgets['name_entry'].get()
```

#### Einstellungen-Tab
```python
widgets = Templates.create_settings_tab(parent=settings_tab)

# Zugriff auf Theme-Menü
current_theme = widgets['theme_menu'].get()
```

## Beispiel: Komplette Tab-Erstellung

```python
import customtkinter as ctk
from Gui.gui_builder import GUIBuilder, LayoutHelper, Templates

class MeineFenster(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Meine App")
        self.geometry("900x700")
        
        # TabView erstellen
        self.tabview = GUIBuilder.create_tabview(
            self,
            tabs=["Übersicht", "Dateneingabe", "Einstellungen"],
            width=850,
            height=600
        )
        self.tabview.pack(pady=20)
        
        # Übersichts-Tab
        self.create_overview_tab()
        
        # Dateneingabe-Tab mit Template
        widgets = Templates.create_data_entry_tab(
            self.tabview.tab("Dateneingabe"),
            "Daten eingeben",
            self.on_submit
        )
        self.data_widgets = widgets
        
        # Einstellungen-Tab mit Template
        self.settings_widgets = Templates.create_settings_tab(
            self.tabview.tab("Einstellungen")
        )
    
    def create_overview_tab(self):
        tab = self.tabview.tab("Übersicht")
        
        # Titel
        title = GUIBuilder.create_label(
            tab, 
            "Willkommen!", 
            font_size=24, 
            bold=True
        )
        title.pack(pady=20)
        
        # Button
        btn = GUIBuilder.create_button(
            tab,
            text="Aktion ausführen",
            command=self.do_something,
            width=250,
            height=50,
            font_size=16
        )
        btn.pack(pady=30)
        
        # Textbox für Ausgabe
        self.output = GUIBuilder.create_textbox(
            tab,
            width=700,
            height=350
        )
        self.output.pack(pady=10)
    
    def do_something(self):
        self.output.insert("end", "Aktion ausgeführt!\n")
    
    def on_submit(self):
        name = self.data_widgets['name_entry'].get()
        email = self.data_widgets['email_entry'].get()
        self.data_widgets['status_textbox'].insert(
            "end",
            f"Daten empfangen:\nName: {name}\nE-Mail: {email}\n\n"
        )

if __name__ == "__main__":
    app = MeineFenster()
    app.mainloop()
```

## Tipps

1. **Wiederverwendbarkeit**: Nutzen Sie die Builder-Funktionen für konsistentes Design
2. **Templates**: Verwenden Sie Templates für häufige Layouts
3. **Anpassung**: Alle Funktionen akzeptieren `**kwargs` für erweiterte Anpassungen
4. **Layout**: Kombinieren Sie `pack()`, `grid()` oder `place()` je nach Bedarf

## Erweitern

Fügen Sie eigene Helper-Funktionen in `gui_builder.py` hinzu:

```python
@staticmethod
def create_my_custom_widget(parent, **kwargs):
    # Ihr eigenes Widget
    pass
```
