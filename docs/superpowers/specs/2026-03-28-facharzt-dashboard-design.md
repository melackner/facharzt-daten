# Facharztdaten Dashboard — Design-Spezifikation

**Datum:** 2026-03-28
**Status:** Genehmigt

---

## Überblick

Statische Webanwendung zur Visualisierung der Facharzt- und Zusatzbezeichnungsdaten der Ärztekammer Baden-Württemberg (2019–2024). Die Seite richtet sich an Mitarbeitende der Kammer und gesundheitspolitische Stakeholder und soll Trends, Kammervergleiche und Einzelbezeichnungen auf einen Blick zugänglich machen. Die Sprache ist Deutsch.

---

## Datengrundlage

Die Seite basiert auf den bereits prozessierten CSVs aus dem bestehenden Python-Pipeline:

- `tableau-project/data/processed/facharztbezeichnung_all_years_long_mapped.csv`
- `tableau-project/data/processed/zusatzbezeichnung_all_years_long.csv`

Spalten: `year`, `canonical_name` (bzw. `Facharztbezeichnung` / `Zusatzbezeichnung`), `chamber` (`NW`, `SW`, `NB`, `SB`), `count`.

---

## Architektur

### Statische Seite (kein Backend)

Ein Python-Build-Skript (`build_site.py`) liest die CSVs, konvertiert sie zu eingebettetem JSON und schreibt eine einzelne `index.html`. Die fertige Seite funktioniert ohne Server — sie kann lokal geöffnet oder auf GitHub Pages / beliebigem Webserver gehostet werden.

```
tableau-project/
  data/processed/          ← Quelldaten (CSVs)
  build_site.py            ← Build-Skript
  site/
    index.html             ← generierte Ausgabe (nicht commiten oder optional)
```

Das Build-Skript wird als letzter Schritt nach dem Daten-Processing ausgeführt:
```
python build_site.py
```

### Frontend-Stack

- **HTML/CSS** — kein Framework, kein Build-Tool
- **Chart.js** (via CDN) — Linien- und Balkendiagramme
- **Vanilla JS** — Filterlogik, CSV-Export, Tab-Wechsel

---

## UI-Design

### Farbschema: Clean Grün

- Hintergrund: `#f3f4f6` (Seite), `#ffffff` (Karten)
- Akzentfarbe: `#10b981` (Emerald-Grün)
- Kartenborder: `#d1fae5`
- Text: `#111111` (primär), `#6b7280` (sekundär)
- Kammer-Farbpalette: NW `#10b981`, SW `#34d399`, NB `#6ee7b7`, SB `#a7f3d0`
- Negativtrend: `#ef4444`

### Layout: Übersichts-Dashboard (Layout C)

#### 1. Header / Navigation

- Titel: „Ärztekammer Baden-Württemberg · Facharztdaten 2019–2024"
- Tabs: **Facharztbezeichnungen** | Zusatzbezeichnungen (umschalten zwischen den zwei Datensätzen)

#### 2. KPI- und Mini-Chart-Zeile (4 Kacheln)

| Kachel | Inhalt |
|---|---|
| Gesamt | Gesamtanzahl Ärzte im gewählten Jahr und Kammer, mit %-Veränderung zum Vorjahr |
| Bezeichnungen | Anzahl der erfassten Fachrichtungen |
| Top 3 | Horizontale Minibalken der drei häufigsten Bezeichnungen |
| Kammervergleich | Vertikales Balkendiagramm, alle 4 Kammern nebeneinander |

KPI-Kacheln reagieren auf die aktiven Filter (Kammer, Jahr).

#### 3. Filterleiste

- **Suchfeld**: Freitextsuche über Bezeichnungsnamen (client-seitig, debounced)
- **Kammer-Dropdown**: Alle / NW / SW / NB / SB
- **Jahres-Dropdown**: 2019–2024 (Einzeljahr oder Bereich)
- **Anwenden-Button** (optional — Filter können auch live reagieren)

#### 4. Hauptchart: Entwicklung über Zeit

- Liniendiagramm (Chart.js), umschaltbar auf Balkendiagramm
- X-Achse: Jahre 2019–2024
- Y-Achse: Anzahl Ärzte
- Je Kammer eine Linie (farbkodiert laut Palette oben)
- Wenn eine Bezeichnung gesucht wird: zeigt nur diese Bezeichnung
- Wenn keine Suche: zeigt Summe aller Bezeichnungen pro Kammer

#### 5. Detailtabelle

- Spalten: Bezeichnung | Kammer | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | Trend (▲▼)
- Sortierbar nach jeder Spalte (client-seitig)
- Reagiert auf aktive Filter
- **CSV-Export**: lädt die aktuell gefilterte Ansicht als `.csv` herunter
- Paginierung: 25 Einträge pro Seite

---

## Datenfluss

```
CSVs (processed/)
  └─► build_site.py
        └─► JSON einbetten in index.html
              └─► Browser lädt Seite
                    ├─► Filter/Suche → gefilterte Daten
                    ├─► Chart.js rendert Diagramme
                    └─► Tabelle zeigt Detaildaten
```

---

## Tests

### Build-Skript (`build_site.py`)
- **Unit-Tests** (pytest): CSV-Parsing, JSON-Einbettung, korrekte Ausgabe bei Randfällen (leere Kammer, fehlende Jahre, Sonderzeichen in Bezeichnungsnamen)

### Frontend-Logik (Vanilla JS)
- **Unit-Tests** (Vitest oder Jest mit jsdom): Filterlogik, Suchfunktion, CSV-Export-Generierung, Tab-Wechsel, Trendpfeil-Berechnung

### End-to-End / UI-Tests (Playwright)
- Dashboard lädt und zeigt KPI-Kacheln
- Tab-Wechsel zwischen Facharzt- und Zusatzbezeichnungen
- Suchfeld filtert Tabelle und Chart korrekt
- Kammer-Dropdown filtert Ergebnisse
- Jahres-Dropdown filtert Ergebnisse
- CSV-Export lädt Datei herunter
- Tabellensortierung funktioniert
- Trendpfeile korrekt (▲ bei Zunahme, ▼ bei Abnahme)
- Paginierung (weiterblättern, Einträge zählen)

Playwright-Tests laufen gegen die generierte `index.html` (lokal via `file://` oder kleinem HTTP-Server).

---

## Nicht im Scope

- Authentifizierung / Login
- Serverseitige Verarbeitung
- Mehrsprachigkeit
- Automatische Aktualisierung (Build muss manuell angestoßen werden)
- Mobile-optimiertes Layout (Desktop-first, aber grundlegend responsiv)

---

## Offene Entscheidungen

Keine — alle wesentlichen Fragen wurden im Brainstorming geklärt.
