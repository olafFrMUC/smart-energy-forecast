# Entscheidungs-Agenda – smart-energy-forecast

Stand: 2026-11-01
Status der Punkte M-001..M-005: **processed** (Follow-up-Handoff `handoffs/2026-11-01-m001-m005-decision-processing.md`, 2026-11-01)
Status der Punkte M-006..M-007: **decided** 2026-11-01 (experimenteller Qualitätsansatz; Datenquellen wie empfohlen)
Status des Punkts M-008: **decided** 2026-11-01 (B: Electricity Maps nur aktuell/historisch; 168 h intern). Energy-Charts wurde geprüft; kein CO₂-Endpunkt im aktuellen v2-Vertrag.
Meeting-Ziel: Fünf Entscheidungen für das Solution Concept und die nachfolgende Architektur treffen. Bis zur Protokollierung bleibt die Ausführung gestoppt.
Grundlage: `research/2026-11-01-phases-02-08-adaptation-plan.md`, Abschnitt 3; unabhängiges Transfer-Review F-04/F-05; gegatete Phase 01.

## M-001 – Welche technische Basis verwenden wir für Backend, Prognose und Optimierung?

**Lage in Klartext:** Wir brauchen jetzt eine belastbare technische Basis für die Architektur. Der übernommene Quellcode ist nicht nachweislich lauffähig; die Wahl der Prognose- und Optimierungsbibliotheken soll deshalb nicht vorschnell festgezogen werden.

**Was das für Sie bedeutet:** Eine zu frühe Komplettentscheidung kann spätere Umbauten teuer machen. Zu viel Offenheit blockiert dagegen Architektur und Implementierung.

**Constraints:**
- MVP: separates Kosten-/CO₂-Prognosemodul mit API und grafischer Ansicht.
- OQ-009 ist offen; kein Gemini-Technologiestack ist bereits genehmigt.
- 0/11 übertragene Python-Dateien sind derzeit statisch parsebar.
- Fahrzeug-Ladeoptimierung ist Folge-Release, nicht MVP.

**Optionen:**
- **A) Gesamten Quell-Stack festlegen** – Python 3.12+, FastAPI, LightGBM/scikit-learn/Pandas, SciPy/PuLP. Risiko/Folge: maximale Quellnähe, aber frühe Bindung an ungeprüfte ML- und Solver-Bibliotheken.
- **B) Python/FastAPI festlegen, ML/Solver austauschbar halten** – Risiko/Folge: konkrete Backend-Basis mit zusätzlichem Aufwand für Schnittstellen und gezielte Machbarkeitstests.
- **C) Gesamten Stack offen lassen** – Risiko/Folge: maximale Wahlfreiheit, aber keine belastbare Architektur oder Build-Planung.

**Empfehlung:** **B.** Backend konkretisieren, aber die beiden unsichersten Bibliotheksentscheidungen hinter klaren Schnittstellen reversibel halten.

**Deadline:** Benötigt vor U02.3 (finaler Concept-Vorschlag) und vor Phase 04.

**Reversibilität:** **Mittel.** Python/FastAPI ist eine frühe Basisbindung; austauschbare ML-/Solver-Komponenten bleiben gut reversibel.

**Prepared Q&A:**
- **Warum nicht den kompletten Stack übernehmen?** Quelltexttreue beweist weder Lauffähigkeit noch Eignung; 0/11 Python-Dateien sind parsebar (Transfer-Review F-04/F-09).
- **Warum nicht alles offen lassen?** Dann können Schnittstellen, Module und Tests nicht konkret geplant werden (Plan U02.3/U04.1).
- **Was bedeutet „hinter Interfaces“?** Prognose- und Solver-Bibliotheken können nach einem gezielten Vergleich ersetzt werden, ohne das Produkt umzuschreiben (OQ-009).

**Entscheidung:** **B**  
**Owner-Kommentar:** _kein weiterer Kommentar_

---

## M-002 – Welche Datenbank setzen wir zuerst ein?

**Lage in Klartext:** Für Prognosen, historische Marktdaten und Konfiguration brauchen wir eine Datenbank. SQLite ist eine einfache lokale Datei; PostgreSQL/TimescaleDB ist ein separater Datenbankserver mit mehr Funktionen und höherem Betriebsaufwand.

**Was das für Sie bedeutet:** Die Wahl beeinflusst Speicherbedarf, Betrieb, spätere Cloud-Umstellung und Testaufwand.

**Constraints:**
- Local-first MVP; REQ-023 verlangt berücksichtigte lokale/Cloud-Portabilität.
- OQ-010 ist offen; keine Persistenztechnologie ist genehmigt.
- Eine spätere PostgreSQL/TimescaleDB-Variante bleibt möglich.
- Portabilität muss durch Tests bewiesen werden, nicht durch Austauschbarkeitsversprechen.

**Optionen:**
- **A) SQLite zuerst, PostgreSQL/TimescaleDB später** – Risiko/Folge: geringer lokaler Aufwand; Dialekt-, Migrations- und Portabilitätstests sind zwingend.
- **B) PostgreSQL/TimescaleDB von Anfang an überall** – Risiko/Folge: einheitlicher produktionsnaher Stack, aber mehr lokaler Ressourcen- und Betriebsaufwand.
- **C) Beide Datenbanken sofort gleichwertig unterstützen** – Risiko/Folge: maximale Flexibilität, aber höchster Schema-, Migrations- und Testaufwand.

**Empfehlung:** **A.** Für das lokale MVP reicht SQLite hinter einer getesteten Persistenzschnittstelle; die spätere Serverdatenbank bleibt vorgesehen.

**Deadline:** Benötigt vor U02.3 und dem Persistenzdesign in Phase 04.

**Reversibilität:** **Mittel.** Mit sauberer Abstraktion ist ein Wechsel möglich; Datenmigration und Dialektunterschiede verursachen später realen Aufwand.

**Prepared Q&A:**
- **Ist SQLite damit die endgültige Produktentscheidung?** Nein, nur die erste Baseline; PostgreSQL/TimescaleDB bleibt als Profil vorgesehen (OQ-010).
- **Warum nicht sofort PostgreSQL/TimescaleDB?** Es vereinfacht Dialekt- und Produktionsnähe, kostet aber lokal mehr Ressourcen und Betrieb (Plan D-01.2).
- **Was ist für REQ-023 zu beweisen?** Dass dieselbe Anwendung lokal und in der Cloud mit dokumentierter Konfiguration und getesteter Persistenz funktioniert (REQ-023/DEC-009).

**Entscheidung:** **A**  
**Owner-Kommentar:** _kein weiterer Kommentar_

---

## M-003 – Womit bauen wir die grafische Prognoseansicht?

**Lage in Klartext:** Das MVP enthält eine interaktive Ansicht für Preis-, CO₂- und Erzeugungsprognosen. React und Vue sind zwei etablierte Baukästen für solche Web-Oberflächen; ECharts erzeugt die Diagramme.

**Was das für Sie bedeutet:** Die Wahl bestimmt Entwicklungsaufwand, Wartbarkeit und wie gut die Diagramme auf Desktop und Smartphone funktionieren.

**Constraints:**
- REQ-019 ist MVP und verlangt interaktive Prognose-Diagramme.
- Eine übernommene `App.tsx` existiert, ist aber kein Qualitäts- oder Laufnachweis.
- OQ-011 ist offen; kein Frontend-Framework ist genehmigt.
- Desktop- und Smartphone-Tests bleiben verbindlich.

**Optionen:**
- **A) React + Vite + TypeScript + Apache ECharts** – Risiko/Folge: hohe Quellnähe und starke Diagrammunterstützung; vorhandener Code muss trotzdem neu geprüft und getestet werden.
- **B) Vue 3 + Vite + TypeScript + Apache ECharts** – Risiko/Folge: ebenfalls geeignet, aber weniger Quellkontinuität und mehr Neuaufbau.
- **C) Schlanke servergerenderte Oberfläche** – Risiko/Folge: kleiner Frontend-Werkzeugkasten, aber mehr Aufwand/Risiko für die interaktive Prognoseexploration.

**Empfehlung:** **A.** React nutzt die begrenzte Quellkontinuität; ECharts passt zu den benötigten Zeitreihen- und Prognoseansichten.

**Deadline:** Benötigt vor U02.3 und den Frontend-Modulspezifikationen.

**Reversibilität:** **Mittel bis hoch.** Vor Implementierung gut änderbar; nach Aufbau der Oberfläche wird ein Frameworkwechsel zunehmend teuer.

**Prepared Q&A:**
- **Ist der vorhandene React-Code bereits verwendbar?** Nicht nachgewiesen; die Datei ist Quellmaterial und muss normale Modul-/UI-Tests durchlaufen (Plan D-01.3).
- **Warum nicht Vue?** Vue ist fachlich ebenso möglich, bietet hier aber weniger Wiederverwendung des vorhandenen Ausgangsmaterials (OQ-011).
- **Warum keine rein serverseitige UI?** Die geforderte interaktive Exploration mit Zeitauswahl und mehreren Serien wäre damit aufwendiger (REQ-019).

**Entscheidung:** **A**  
**Owner-Kommentar:** _kein weiterer Kommentar_

---

## M-004 – Wie stellen wir lokale und Cloud-Bereitstellung sicher?

**Lage in Klartext:** Dasselbe Produkt soll lokal und in einer Cloudumgebung betrieben werden können. Container sind standardisierte Pakete für Anwendung und Abhängigkeiten; Compose beschreibt deren Zusammenspiel.

**Was das für Sie bedeutet:** Eine gemeinsame Paketierung reduziert spätere Umstellungsrisiken, verlangt aber frühe Investition in Builds und Umgebungstests.

**Constraints:**
- REQ-023 ist außerhalb des automatischen MVP-Umfangs, aber verbindliche Architekturvorgabe.
- OQ-012 ist offen; keine Deployment-Technologie ist genehmigt.
- Die von Compose referenzierten Dockerfiles fehlen derzeit; kein integrierter Build wurde nachgewiesen.
- Unterschiede zwischen lokal und Cloud sollen konfigurativ, nicht durch zwei Produkte entstehen.

**Optionen:**
- **A) Gleiche Container-Images mit lokalen/Cloud-Profilen** – Risiko/Folge: reproduzierbare Bereitstellung und gute REQ-023-Abdeckung; früher Build-/Testaufwand.
- **B) Local-first paketieren, Cloud-Paket später** – Risiko/Folge: weniger Anfangsaufwand, aber Nachrüst- und Drift-Risiko; REQ-023 bleibt trotzdem Architekturvorgabe.
- **C) Getrennte native lokale und Cloud-Implementierungen** – Risiko/Folge: umgebungsspezifische Optimierung, aber hohe Divergenz und erheblicher Konflikt mit REQ-023.

**Empfehlung:** **A.** Gemeinsame Images und nur konfigurative Unterschiede bieten die geringste langfristige Drift.

**Deadline:** Benötigt vor U02.3 und verbindlich vor Phase 04.

**Reversibilität:** **Mittel bis niedrig.** Früh gut steuerbar; getrennte Deployment-Pfade sind später aufwendig zurückzuführen.

**Prepared Q&A:**
- **Bedeutet Option A sofortigen Cloud-Betrieb?** Nein. Es geht zunächst um dieselbe paketierte Produktform und nachweisbare Portabilität; ein Cloud-Deployment ist ein separater Schritt (REQ-023).
- **Warum nicht nur lokal beginnen?** Das ist möglich, erhöht aber das Risiko nachträglicher Anpassungen und widerspricht nicht der weiterhin bindenden Architekturvorgabe (Plan D-01.4).
- **Ist Docker/Compose bereits lauffähig?** Nein. Die erwarteten Dockerfiles fehlen; die aktuelle Quelle enthält keine funktionierende Build-Evidenz (Transfer-Review F-10).

**Entscheidung:** **A**  
**Owner-Kommentar:** Erstes Deployment auf lokalem Raspberry Pi unter `raspberrypi.local`.

---

## M-005 – Darf das System aktiv laden starten und stoppen?

**Lage in Klartext:** Die aktuelle Produktentscheidung erlaubt nur Ladeempfehlungen. Der übernommene Quelltext enthält zusätzlich eine aktive Start-/Stopp-Steuerung, die nicht zum freigegebenen Umfang passt.

**Was das für Sie bedeutet:** Die Entscheidung steuert Sicherheitsrisiko, Integrationsaufwand und den Umfang späterer Releases.

**Constraints:**
- DEC-003: aktuell nur Empfehlungen; aktive Steuerung kann ein späteres Release-Thema sein.
- REQ-021 erhält „Sofort laden“ als nutzergesteuerte Aktion/Empfehlung.
- Quellcode und Konzept enthalten eine nicht freigegebene aktive Steuerung.
- Eine Scope-Erweiterung erfordert neue Requirement-, Sicherheits- und Validierungsentscheidungen.

**Optionen:**
- **A) Nur Empfehlungen beibehalten** – Risiko/Folge: minimaler Sicherheits- und Integrationsumfang; aktive Steuerung kann später separat beschlossen werden.
- **B) Aktiven Code nur deaktiviert als Experiment behalten** – Risiko/Folge: Material bleibt erhalten, aber toter Code, Sicherheits- und Wartungslast dürfen nicht als Produktfunktion oder Testnachweis gelten.
- **C) Aktive Start-/Stopp-Steuerung als Produktfunktion aufnehmen** – Risiko/Folge: mehr Komfort, aber neue Sicherheits-, Schnittstellen-, Validierungs- und Release-Anforderungen sowie Änderung der gegateten Baseline.

**Empfehlung:** **A.** Das entspricht DEC-003 und hält das MVP sicher und fokussiert; eine spätere aktive Steuerung bleibt möglich.

**Deadline:** Benötigt vor U02.3 und jeder Code-/Interface-Anpassung.

**Reversibilität:** **Hoch für A/B**, weil aktive Steuerung später ergänzt werden kann; **niedriger für C**, weil damit Scope, Sicherheitsarbeit und Releaseplanung geändert werden.

**Prepared Q&A:**
- **Bedeutet „nur Empfehlungen“, dass „Sofort laden“ entfällt?** Nein. Der Nutzer kann weiterhin selbst sofort laden beziehungsweise diese Empfehlung auslösen; das System steuert nicht eigenständig das Fahrzeug (DEC-003/REQ-021).
- **Warum nicht den aktiven Code nur deaktiviert behalten?** Das ist möglich, erzeugt aber toten Code und zusätzliche Sicherheits-/Wartungslast; er darf nie als aktuelle Fähigkeit dokumentiert werden (D-02).
- **Was wäre für aktive Steuerung später nötig?** Explizite Owner-Änderung, gegebenenfalls Supersession von DEC-003, neue Sicherheits-/Interface-/Validierungsanforderungen und angepasste Releaseplanung (D-02/C).

**Entscheidung:** **A**  
**Owner-Kommentar:** _kein weiterer Kommentar_

---

## Nach dem Meeting

1. Verdicts und Owner-Kommentare sofort in `decision-meetings/2026-11-01-meeting.md` protokollieren.
2. Keine Projektdokumente während des Meetings ändern.
3. Danach eine Verarbeitungseinheit für DEC/OQ-Antworten und U02.3 briefen; anschließend U02.1 und den geordneten Ausführungsplan starten.
4. Nicht entschiedene Punkte bleiben blockierend für die davon abhängigen Units.
