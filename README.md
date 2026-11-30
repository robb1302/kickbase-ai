# kickbase-ai

## Kickbase-Dashboard

Die Streamlit-App ist in vier Seiten gegliedert: Übersicht, Marktbewegung, Spielersuche und Spielervergleich. Gemeinsame Filter stehen in der Seitenleiste. In der Spielersuche lassen sich weitere numerische Kennzahlen per Drag-and-drop als Min-/Max-Filter auswählen; der LigaInsider-Profillink steht direkt in der Spielerauswahl. Der Spielervergleich zeigt standardmäßig die fünf größten positiven Marktanstiege; du kannst bis zu zehn Spieler auswählen. Der Regler ergänzt beim Erhöhen weitere Spieler nach Marktanstieg und passt sich an, wenn du Spieler entfernst. Numerische Kennzahlen aus den Spielertabellen sind per Drag-and-drop als Spider-Achsen hinzufügbar, entfernbar und sortierbar; die Achsenauswahl ist einklappbar und die bisherigen sechs Achsen sind standardmäßig ausgewählt. Die Skalen lassen sich am gesamten Spielerbestand oder nur an der aktuellen Auswahl ausrichten. Ein einblendbarer Durchschnittsspieler verwendet denselben Bezugspool. Die Originalwerte bleiben sichtbar. Das Diagramm nutzt kompakte Achsenbeschriftungen und eine Legende unter dem Graphen für schmale Ansichten; die Hervorhebung bleibt verfügbar. Lokal startest du die App mit:

Im Bereich „Echtdaten“ werden standardmäßig nur bekannte Ausfälle angezeigt. Der Filter blendet „Fit / verfügbar“ und unbekannte Status aus; über „Nur bekannte Ausfälle anzeigen“ lässt sich die vollständige Liste wieder einblenden.

```powershell
streamlit run streamlit_app.py
```

## Lokales Kickbase-Update

1. Den neuen `Strg+A`-Export als `data/raw/kickbase-22-09-26` ablegen und die vorhandene Datei ersetzen.
2. Im Projektordner einen Dry-Run starten:

```powershell
py -3 update_kickbase.py --dry-run
```

3. Wenn die Zahlen stimmen, das Update ausführen:

```powershell
py -3 update_kickbase.py
```

Das Script erstellt automatisch ein Backup von `data/final/ht.csv`. Es aktualisiert Kickbase-Werte, behält manuelle Maik-Scores, Team-Scores, Kader-Markierungen und manuelle Spieler bei. Dauerhaft entfernte Spieler werden nicht wieder hinzugefügt.

## LigaInsider-Alternativen

Der wöchentliche Workflow liest die auf den LigaInsider-Teamseiten gespeicherten Alternativen aus und schreibt sie nach `data/matchday/bundesliga_alternativen.csv`. In der Streamlit-App filtert „Nur Startelf“ standardmäßig nach der voraussichtlichen Startelf. „Nur Alternativen“ ergänzt einen separaten Filter; sind beide aktiviert, werden Startelf und Alternativen gemeinsam angezeigt. Sind beide deaktiviert, wird nicht nach Aufstellungsstatus gefiltert.
