"""
Stärkemeldung Export nach Word
Basierend auf DRK-Vorlage mit Kopfzeile, Fußzeile und Datumsbereich
"""
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from datetime import datetime
from pathlib import Path
from tkinter import messagebox


class StaerkemeldungExport:
    """Exportiert Dienstplan als Stärkemeldung im Word-Format"""
    
    def __init__(self, dienstplan_data, ausgabe_pfad=None, von_datum=None, bis_datum=None, pax_zahl=None, parser=None, settings_mgr=None):
        """
        Args:
            dienstplan_data: Dictionary mit betreuer, dispo, kranke Listen
            ausgabe_pfad: Pfad für die Word-Datei (optional)
            von_datum: Start-Datum (datetime)
            bis_datum: End-Datum (datetime)
            pax_zahl: Passagierzahl
            parser: DienstplanParser-Instanz für Export-Konfiguration (optional)
            settings_mgr: SettingsManager für Pfade (optional)
        """
        self.data = dienstplan_data
        self.ausgabe_pfad = ausgabe_pfad or self._get_default_path(settings_mgr)
        self.von_datum = von_datum or datetime.now()
        self.bis_datum = bis_datum or datetime.now()
        self.pax_zahl = pax_zahl or 0
        self.parser = parser
        self.settings_mgr = settings_mgr
        self.settings_mgr = settings_mgr
        
    def _get_default_path(self, settings_mgr=None):
        """Generiert Standard-Ausgabepfad"""
        heute = datetime.now().strftime("%d.%m.%Y")
        dateiname = f"Stärkemeldung {heute}.docx"
        
        # Desktop-Pfad aus Settings oder fallback auf User-Desktop
        if settings_mgr:
            desktop = Path(settings_mgr.get_export_desktop_pfad())
        else:
            desktop = Path.home() / "Desktop"
        
        return str(desktop / dateiname)
    
    def export(self):
        """Erstellt Word-Dokument mit Stärkemeldung"""
        # WARNUNGEN VOR EXPORT PRÜFEN UND ANZEIGEN
        warnungen = []
        
        # Hole aktive Mitarbeiter für Prüfungen (ohne Kranke)
        dispo_check = [m for m in self.data['dispo'] if m not in self.data.get('kranke', [])]
        betreuer_check = [m for m in self.data['betreuer'] if m not in self.data.get('kranke', [])]
        
        # Export-Filter anwenden
        if self.parser:
            dispo_check = [m for m in dispo_check if self.parser.soll_exportiert_werden(m.get('dienst_kategorie', ''))]
            betreuer_check = [m for m in betreuer_check if self.parser.soll_exportiert_werden(m.get('dienst_kategorie', ''))]
        
        # Export-Ausschluss-Liste prüfen
        if self.settings_mgr:
            exclusions = self.settings_mgr.get_export_exclusions()
            dispo_check = [m for m in dispo_check 
                          if f"{m['anzeigename']}_{m.get('dienst_kategorie', '')}" not in exclusions]
            betreuer_check = [m for m in betreuer_check 
                            if f"{m['anzeigename']}_{m.get('dienst_kategorie', '')}" not in exclusions]
        
        alle_mitarbeiter = dispo_check + betreuer_check
        
        # 1. Prüfe auf nicht-standard Diensttypen
        standard_dienste = ['N', 'DN3', 'NF', 'N10', 'T', 'DT3', 'T10', 'T8']
        nicht_standard = [m for m in alle_mitarbeiter if m.get('dienst_kategorie', '') not in standard_dienste]
        
        if nicht_standard:
            namen_str = ", ".join([m['anzeigename'] for m in nicht_standard])
            warnungen.append(f"⚠️ Mitarbeiter mit nicht-standard Diensttypen:\n{namen_str}")
        
        # 2. Prüfe auf doppelte Moeeni
        moeeni_liste = [m for m in alle_mitarbeiter if 'moeeni' in m['anzeigename'].lower()]
        if len(moeeni_liste) >= 2:
            moeeni_namen = ", ".join([m['anzeigename'] for m in moeeni_liste])
            warnungen.append(f"⚠️ Beide Moeeni im Dienst:\n{moeeni_namen}")
        
        # Warnungen als Popup anzeigen (falls vorhanden)
        if warnungen:
            warnung_text = "\n\n".join(warnungen)
            messagebox.showwarning(
                "Hinweise zum Export",
                f"Bitte beachten Sie folgende Punkte:\n\n{warnung_text}"
            )
        
        # Word-Dokument erstellen
        doc = Document()
        
        # Kopfzeile hinzufügen
        self._add_header(doc)
        
        # Fußzeile hinzufügen
        self._add_footer(doc)
        
        # Datumsbereich-Header
        von_str = self.von_datum.strftime("%d.%m.%Y")
        bis_str = self.bis_datum.strftime("%d.%m.%Y")
        
        datum_para = doc.add_paragraph()
        datum_para.add_run(f"Zeitraum:\t{von_str} bis {bis_str}")
        datum_para.runs[0].font.size = Pt(12)
        datum_para.runs[0].font.bold = True
        
        doc.add_paragraph()  # Leerzeile
        
        # DISPOSITION (Kranke ausschließen + Export-Filter + Exclusion-Liste)
        dispo_aktiv = [m for m in self.data['dispo'] if m not in self.data.get('kranke', [])]
        
        # Export-Filter anwenden wenn Parser vorhanden
        if self.parser:
            dispo_aktiv = [m for m in dispo_aktiv if self.parser.soll_exportiert_werden(m.get('dienst_kategorie', ''))]
        
        # Export-Ausschluss-Liste prüfen
        if self.settings_mgr:
            exclusions = self.settings_mgr.get_export_exclusions()
            dispo_aktiv = [m for m in dispo_aktiv 
                          if f"{m['anzeigename']}_{m.get('dienst_kategorie', '')}" not in exclusions]
        
        # Sortiere nach Anfangszeit (start_zeit) - None-Werte ans Ende
        dispo_aktiv = sorted(dispo_aktiv, key=lambda x: x.get('start_zeit') or 'ZZZZ')
        
        if dispo_aktiv:
            doc.add_paragraph("Disposition").runs[0].font.bold = True
            self._add_dienst_gruppe(doc, dispo_aktiv, ist_dispo=True)
            doc.add_paragraph()  # Leerzeile
        
        # BETREUER (Kranke ausschließen + Export-Filter + Exclusion-Liste)
        betreuer_aktiv = [m for m in self.data['betreuer'] if m not in self.data.get('kranke', [])]
        
        # Export-Filter anwenden wenn Parser vorhanden
        if self.parser:
            betreuer_aktiv = [m for m in betreuer_aktiv if self.parser.soll_exportiert_werden(m.get('dienst_kategorie', ''))]
        
        # Export-Ausschluss-Liste prüfen
        if self.settings_mgr:
            exclusions = self.settings_mgr.get_export_exclusions()
            betreuer_aktiv = [m for m in betreuer_aktiv 
                            if f"{m['anzeigename']}_{m.get('dienst_kategorie', '')}" not in exclusions]
        
        # Sortiere nach Anfangszeit (start_zeit) - None-Werte ans Ende
        betreuer_aktiv = sorted(betreuer_aktiv, key=lambda x: x.get('start_zeit') or 'ZZZZ')
        
        if betreuer_aktiv:
            doc.add_paragraph("Behindertenbetreuer").runs[0].font.bold = True
            self._add_dienst_gruppe(doc, betreuer_aktiv, ist_dispo=False)
            doc.add_paragraph()  # Leerzeile
        
        # Abschlussnummer mit PAX-Zahl
        anzahl_gesamt = len(dispo_aktiv) + len(betreuer_aktiv)
        abschluss_para = doc.add_paragraph(f"- {self.pax_zahl} -")
        abschluss_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        abschluss_para.runs[0].font.size = Pt(12)
        abschluss_para.runs[0].font.bold = True
        
        # Speichern
        doc.save(self.ausgabe_pfad)
        return self.ausgabe_pfad
    
    def _add_header(self, doc):
        """Fügt Kopfzeile mit Logo und Text hinzu"""
        section = doc.sections[0]
        header = section.header
        
        # Logo-Pfad aus Settings oder Fallback
        if self.settings_mgr:
            logo_pfad = Path(self.settings_mgr.get_drk_logo_pfad())
        else:
            # Fallback: Suche im Nesk2/Daten Ordner
            logo_pfad = Path(__file__).parent.parent / "Daten" / "Drk logo.png"
        
        # Tabelle für Layout (Logo links, Text rechts)
        header_table = header.add_table(rows=1, cols=2, width=Inches(6.5))
        header_table.autofit = False
        
        # Logo in linke Zelle
        if logo_pfad.exists():
            logo_cell = header_table.rows[0].cells[0]
            logo_para = logo_cell.paragraphs[0]
            run = logo_para.add_run()
            run.add_picture(str(logo_pfad), width=Inches(1.2))
        else:
            print(f"⚠ Logo nicht gefunden: {logo_pfad}")
        
        # Text in rechte Zelle
        text_cell = header_table.rows[0].cells[1]
        text_para = text_cell.paragraphs[0]
        text_para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        
        line1 = text_para.add_run("Deutsches Rotes Kreuz Kreisverband Köln e.V.\n")
        line1.font.size = Pt(10)
        line1.font.bold = True
        
        line2 = text_para.add_run("- Unfallhilfsstelle und Betreuungsstelle für Behinderte am Flughafen Köln/Bonn")
        line2.font.size = Pt(9)
        
        # Trennlinie unter Header
        header.add_paragraph("_" * 80)
    
    def _add_footer(self, doc):
        """Fügt Fußzeile mit Kontaktdaten hinzu"""
        section = doc.sections[0]
        footer = section.footer
        
        footer_para = footer.paragraphs[0]
        footer_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        footer_text = footer_para.add_run(
            "Telefon: +49 220340 – 2323\t\temail: flughafen@drk-koeln.de\t\tStationsleitung: Lars Peters"
        )
        footer_text.font.size = Pt(9)
        footer_text.font.color.rgb = RGBColor(128, 128, 128)
    
    def _add_dienst_gruppe(self, doc, mitarbeiter_liste, ist_dispo=False):
        """Fügt eine Dienst-Gruppe hinzu (nach Zeiten gruppiert, einheitlich eingerückt)"""
        from docx.shared import Pt
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
        
        # Doppelte Namen erkennen und Vornamens-Initialen hinzufügen
        namen_count = {}
        for person in mitarbeiter_liste:
            name = person['anzeigename']
            namen_count[name] = namen_count.get(name, 0) + 1
        
        # Namen mit Initialen versehen bei Dopplung
        verarbeitete_namen = {}
        for person in mitarbeiter_liste:
            name = person['anzeigename']
            
            if namen_count[name] > 1:
                # Name ist doppelt - Initialen hinzufügen
                if name not in verarbeitete_namen:
                    verarbeitete_namen[name] = []
                
                # Versuche Vorname zu extrahieren (Format: "Nachname, Vorname")
                if ',' in name:
                    teile = name.split(',')
                    nachname = teile[0].strip()
                    vorname = teile[1].strip() if len(teile) > 1 else ""
                    
                    if len(vorname) >= 2:
                        initialen = vorname[:2].upper()
                        person['display_name'] = f"{nachname} {initialen}"
                    else:
                        person['display_name'] = name
                else:
                    person['display_name'] = name
                
                verarbeitete_namen[name].append(person)
            else:
                person['display_name'] = name
        
        # Nach Zeiten gruppieren
        zeiten_gruppen = {}
        
        for person in mitarbeiter_liste:
            start = person.get('start_zeit', '')
            end = person.get('end_zeit', '')
            
            # Zeit-String normalisieren (HH:MM:SS -> HH:MM oder HH:MM bleiben)
            if start and len(start) >= 5:
                start = start[:5]  # "HH:MM"
            if end and len(end) >= 5:
                end = end[:5]
            
            # Bei Dispo: Zeiten abrunden (19:15 -> 19:00, 19:45 -> 19:00)
            if ist_dispo:
                if start and ':' in start:
                    try:
                        stunde = int(start.split(':')[0])
                        start = f"{stunde:02d}:00"
                    except:
                        pass
                
                if end and ':' in end:
                    try:
                        stunde = int(end.split(':')[0])
                        end = f"{stunde:02d}:00"
                    except:
                        pass
            
            # Spezielle Behandlung für NF-Schicht
            if start == "16:00" and (end == "04:00" or end == "04"):
                zeit_key = "16:00 bis 04:00"
            else:
                zeit_key = f"{start} bis {end}"
            
            if zeit_key not in zeiten_gruppen:
                zeiten_gruppen[zeit_key] = []
            
            zeiten_gruppen[zeit_key].append(person.get('display_name', person['anzeigename']))
        
        # Gruppen ausgeben mit Tabulator für einheitliche Einrückung
        for zeit, namen in sorted(zeiten_gruppen.items()):
            namen_text = " / ".join(namen)
            
            # Paragraph mit Tabulator-Stop erstellen
            para = doc.add_paragraph()
            
            # Tabulator-Stop bei 4.5cm setzen UND Hanging Indent für Zeilenumbrüche
            pPr = para._p.get_or_add_pPr()
            tabs = OxmlElement('w:tabs')
            tab = OxmlElement('w:tab')
            tab.set(qn('w:val'), 'left')
            tab.set(qn('w:pos'), '2550')  # 4.5cm in Twips (1cm = 567 Twips)
            tabs.append(tab)
            pPr.append(tabs)
            
            # Hanging Indent: Erste Zeile bei 0, folgende Zeilen bei 2550 (4.5cm)
            ind = OxmlElement('w:ind')
            ind.set(qn('w:left'), '2550')  # Linke Einrückung für alle Zeilen
            ind.set(qn('w:hanging'), '2550')  # Erste Zeile zurück auf 0
            pPr.append(ind)
            
            # Zeit mit Tabulator
            zeit_run = para.add_run(f"{zeit}\t")
            zeit_run.font.size = Pt(11)
            
            # Namen
            namen_run = para.add_run(namen_text)
            namen_run.font.size = Pt(11)
