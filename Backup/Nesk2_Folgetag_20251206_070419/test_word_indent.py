"""Test für Word-Export mit Hanging Indent"""
from docx import Document
from docx.shared import Pt
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

doc = Document()

print("Erstelle Test-Word-Dokument mit Hanging Indent...")

# Titel
title = doc.add_heading('Test: Hanging Indent für Zeilenumbrüche', level=1)

# Erklärung
doc.add_paragraph("Diese Datei demonstriert den Hanging Indent:")
doc.add_paragraph("• Erste Zeile: Zeit + Tab + Namen")
doc.add_paragraph("• Folgende Zeilen: Nur Namen (ohne Einrückung)")
doc.add_paragraph()

# Test mit KURZEN Namen (sollte in eine Zeile passen)
section = doc.add_heading('Kurze Namen (eine Zeile)', level=2)
para1 = doc.add_paragraph()

pPr1 = para1._p.get_or_add_pPr()
tabs1 = OxmlElement('w:tabs')
tab1 = OxmlElement('w:tab')
tab1.set(qn('w:val'), 'left')
tab1.set(qn('w:pos'), '2550')
tabs1.append(tab1)
pPr1.append(tabs1)

ind1 = OxmlElement('w:ind')
ind1.set(qn('w:left'), '2550')
ind1.set(qn('w:hanging'), '2550')
pPr1.append(ind1)

zeit_run1 = para1.add_run("06:00 - 18:00\t")
zeit_run1.font.size = Pt(11)
namen_run1 = para1.add_run("Müller / Schmidt / Weber")
namen_run1.font.size = Pt(11)

# Test mit LANGEN Namen (sollte umbrechen)
section2 = doc.add_heading('Lange Namen (Zeilenumbruch)', level=2)
para2 = doc.add_paragraph()

pPr2 = para2._p.get_or_add_pPr()
tabs2 = OxmlElement('w:tabs')
tab2 = OxmlElement('w:tab')
tab2.set(qn('w:val'), 'left')
tab2.set(qn('w:pos'), '2550')
tabs2.append(tab2)
pPr2.append(tabs2)

ind2 = OxmlElement('w:ind')
ind2.set(qn('w:left'), '2550')
ind2.set(qn('w:hanging'), '2550')
pPr2.append(ind2)

zeit_run2 = para2.add_run("06:00 - 18:00\t")
zeit_run2.font.size = Pt(11)
namen_run2 = para2.add_run("Gablitschka / Lemper / Mohammadi / Geißelbrecht / Sauer / Secic / Kleeberg / Yildiz / Schmidt / Müller / Weber / Fischer / Wagner")
namen_run2.font.size = Pt(11)

# Vergleich OHNE Hanging Indent
section3 = doc.add_heading('OHNE Hanging Indent (alter Fehler)', level=2)
para3 = doc.add_paragraph()

pPr3 = para3._p.get_or_add_pPr()
tabs3 = OxmlElement('w:tabs')
tab3 = OxmlElement('w:tab')
tab3.set(qn('w:val'), 'left')
tab3.set(qn('w:pos'), '2550')
tabs3.append(tab3)
pPr3.append(tabs3)
# KEIN ind Element = alle Zeilen werden eingerückt

zeit_run3 = para3.add_run("06:00 - 18:00\t")
zeit_run3.font.size = Pt(11)
namen_run3 = para3.add_run("Gablitschka / Lemper / Mohammadi / Geißelbrecht / Sauer / Secic / Kleeberg / Yildiz / Schmidt / Müller / Weber / Fischer / Wagner")
namen_run3.font.size = Pt(11)

# Speichern
output_path = r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\Nesk\Nesk2\TEST_Hanging_Indent.docx'
doc.save(output_path)

print(f"✅ Test-Dokument erstellt: {output_path}")
print("\nÖffne das Dokument um den Unterschied zu sehen:")
print("• Mit Hanging Indent: Umgebrochene Zeilen linksbündig")
print("• Ohne Hanging Indent: Umgebrochene Zeilen eingerückt (alter Fehler)")
