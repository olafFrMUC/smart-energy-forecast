# Entscheidungsvorlage Research-Follow-up – 2026-11-01

Status: **processed** – Owner decisions recorded in DEC-014..016 and the phase-02 closure registers on 2026-11-01
Grundlagen: `research/2026-11-01-oq-004-forecast-quality-targets.md` und `research/2026-11-01-oq-007-source-capability-verification.md`  
Hinweis: Zahlen aus Research sind Kandidaten/Messregeln, keine nachgewiesene Produktqualität.

## M-006 – Wie bewerten wir Prognosequalität sinnvoll?

**Lage in Klartext:** Kurzfristige Prognosen sollen genauer sein als langfristige. Ein reiner Vergleich mit dem Vorgängermodell kann aber ein dauerhaft schwaches Modell durchlassen. Deshalb brauchen wir zusätzlich einen Vergleich mit einer einfachen Referenzprognose.

**Empfehlung:** **Option 2 – messbasierte Baseline-Parität.** Für Strompreis, Netzlast und CO₂-Intensität muss das Modell in jedem Zeithorizont mindestens so gut wie die eingefrorene saisonale Referenz sein (`rMAE <= 1,00`) und darf gegenüber dem Vorgänger nicht über die Kandidatengrenze 1,02 fallen. Das ist eine Mindestanforderung, noch kein Qualitätsversprechen.

**Alternativen:**
- **Option 1 – konkrete rMAE-Korridore je Horizont:** konkrete Kandidatenwerte, aber derzeit unzureichend vergleichbare Evidenz für alle drei Ziele.
- **Option 3 – späteres Champion-Gate:** Vergleich mit der stärksten freigegebenen Referenz; mehr Qualitätsschutz, aber höherer Daten-/Governance-Aufwand.

**Zusatzentscheidungen:**
1. Horizonte: **A) getrennte 24/48/72/168-h-Bänder (empfohlen)** oder B) kumulative 0–H-Fenster.
2. Steuerung: **A) jede Zielgröße muss separat bestehen (empfohlen)** oder B) normalisierte Gesamtnote darf ebenfalls aktivieren.
3. Vorgängergewichtung: A) 0,40/0,30/0,20/0,10 zugunsten kurzer Horizonte oder **B) gleiche 0,25 je Band (einfachere Alternative; keine Research-Priorität)**.
4. Preisbasis: A) nur Börsenpreismodell als Aktivierungsgate oder **B) Börsenpreismodell und konfigurierte Endkundentransformation getrennt bewerten (empfohlen)**.
5. Numerische Endziele: **A) erst nach Backtesting/Holdout endgültig festlegen (empfohlen)** oder B) Kandidatenwerte sofort als Release-Gate verwenden.

**Was das für Sie bedeutet:** Option 2 verhindert ein nachweisbar nutzloses Modell ohne unrealistische Startwerte. Sie kostet einen kontrollierten Backtest, bevor Qualitätsaussagen möglich sind.

**Deadline:** Vor finaler Modellaktivierung und jeder Qualitätsaussage.  
**Reversibilität:** Hoch vor dem Backtest; spätere Verschärfung ist möglich.

**M-006 Verdict:** **Experimentelles Projekt mit kleinem Aufwand; messen, welche Qualität sinnvoll möglich ist. Kein hartes MVP-Qualitätsziel und kein schweres Release-Gate.**  
**Zusatzwahl 1..5:** Durch den experimentellen Owner-Ansatz überlagert; numerische Endziele erst nach späterer Messung.  
**Owner-Kommentar:** Qualität mit kleinem Aufwand erkunden.

---

## M-007 – Welche externen Datenquellen verwenden wir?

**Lage in Klartext:** Open-Meteo + Energy-Charts zeigen die beste belegte Abdeckung für 15-Minuten-Markt-/Netzdaten. Beide Hauptoptionen haben keine ausreichende CO₂-Quelle. Bright Sky + SMARD hat zusätzliche Einschränkungen bei 15-Minuten-Wetter, 100-m-Wind, API-Nachweisen und der SMARD-Preisnutzungswarnung.

**Empfehlung:** **Option 1 – A plus gezielte CO₂-Ergänzung:** Open-Meteo + Energy-Charts und später ein begrenzt verifizierter CO₂-Anbieter. Diese Option hat die wenigsten zusätzlichen Abhängigkeiten bei der besten belegten Datenabdeckung.

**Alternativen:**
- **Option 2 – B plus CO₂-Ergänzung:** Bright Sky/DWD + SMARD + CO₂-Anbieter; mehr offene technische und rechtliche Fragen.
- **Option 3 – gemischte Quellen:** nutzt Stärken mehrerer Anbieter, verursacht aber die meisten Adapter-, Lizenz- und Fallbackfälle.
- **DEFER:** Auswahl verschieben; blockiert den finalen Datenvertrag.

**Zusatzentscheidungen:**
1. 168-h-Wind-/Solar-MW: **A) produktseitig aus Wetter modellieren (empfohlen)** oder B) direkter externer Forecast ist Pflicht und ENTSO-E muss geprüft werden.
2. Im-/Export: A) signierte Werte in getrennte, gekennzeichnete Serien ableiten oder B) nur native getrennte Serien akzeptieren. Zusätzlich Semantik wählen: `cbet` geplanter Handel oder `cbpf` physischer Fluss; **keine Empfehlung ohne weitere Fachabwägung**.
3. Abgeleitete Daten: **A) gekennzeichnete Interpolation/15-min-Ableitung und historische Stundenpreise akzeptieren (empfohlen)** oder B) nur native Werte zulassen.
4. SMARD-Preiswarnung: **A) vorerst Energy-Charts als Preisquelle verwenden (empfohlen)** oder B) Warnung vor Auswahl klären lassen.
5. Weitere Verifikation: **A) einen CO₂-Anbieter begrenzt prüfen; ENTSO-E nur bei direktem MW-Bedarf (empfohlen)** oder B) weitere Quellenprüfung verschieben.

**Was das für Sie bedeutet:** Option 1 benötigt eine zusätzliche CO₂-Quelle und kontrollierte Vollständigkeits-/Lizenztests, vermeidet aber die größten derzeit belegten technischen Hürden.

**Deadline:** Vor finalen Datenverträgen und Integrationstests.  
**Reversibilität:** Mittel; Adaptergrenzen erleichtern Wechsel, Datenhistorie und Lizenzentscheidungen sind nachträglich aufwendiger.

**M-007 Verdict:** **Wie empfohlen: Option 1, Open-Meteo + Energy-Charts + gezielter CO₂-Anbieter.**  
**Zusatzwahl 1..5:** 1=A produktseitig modellierte 168-h-MW; 2=signierte Werte ableiten, aber `cbet` vs `cbpf` weiter offen; 3=A gekennzeichnete Ableitungen akzeptieren; 4=A Energy-Charts-Preis; 5=A begrenzte CO₂-Verifikation.  
**Owner-Kommentar:** `cbet`/`cbpf`-Semantik bleibt separat zu entscheiden.

**Closure-Addendum 2026-11-01:** Der Owner hat die verbleibende Zusatzwahl 2 mit **B: `cbpf` physischer Fluss** entschieden; `cbet` und die Verwendung beider Semantiken sind nicht ausgewählt. Der ursprüngliche Verdict-Verlauf oben bleibt unverändert.

## M-008 – Welchen CO₂-Anbieter evaluieren wir?

**Lage in Klartext:** Electricity Maps bietet die passende deutsche CO₂eq-Methodik und Einheiten, benötigt aber API-Token und Rechteklärung. Die externe Prognose ist typischerweise auf 72 Stunden begrenzt; Echtzeit-Historie nur drei Monate. GrünStromIndex liefert im Sample keine verwendbaren CO₂-Werte und ist daher kein gleichwertiger Fallback.

**Optionen:**
- **A) Electricity Maps evaluieren; externe 72 h mit internem Modell auf 168 h ergänzen** – kombiniert externe aktuelle Daten mit der Wochenprognose, erfordert aber klare Kennzeichnung des Modellteils.
- **B) Electricity Maps nur aktuell/historisch; 168 h vollständig intern prognostizieren** – klarere Datenhoheit, aber History-Rechte/-Produkt und Prognosequalität bleiben zu prüfen.
- **C) Auswahl verschieben und andere Quelle suchen** – sinnvoll, falls native 168 h oder offenere Nutzungsrechte zwingend sind; verzögert den Datenvertrag.

**Empfehlung:** Keine vor Rechte-/Preisprüfung. A oder B nur evaluieren, wenn kommerzielle Nutzung, ML/ETL/REQ-030 und 24-monatige Speicherung schriftlich zulässig und bezahlbar sind.

**Deadline:** Vor CO₂-Vertrag und externer Prognoseintegration.  
**Reversibilität:** Mittel; Anbieteradapter ist wechselbar, Rechte-/Historienentscheidungen sind nachträglich aufwendiger.

**Prepared Q&A:**
- **Ist Electricity Maps schon nutzbar?** Nein, API-Token und schriftliche Rechte für ML/ETL/externe API/History sind offen (Research E1/E2/E4/E5).
- **Liefert irgendeine Quelle native 168 h?** Nicht verifiziert; Electricity Maps typischerweise 72 h, GSI-Sample ca. 101 h und ohne CO₂-Werte (Q1/Q2).
- **Ist GrünStromIndex ein gleichwertiger Fallback?** Nein, im Sample sind `co2_avg` und `co2_g_standard` null (Q2).

**M-008 Verdict:** **B – Electricity Maps nur aktuell/historisch; gesamte 168-h-Prognose intern.**  
**Owner-Kommentar:** Energy-Charts wurde berücksichtigt: im verifizierten aktuellen v2-Vertrag existiert kein CO₂-Intensitäts-Endpunkt (Research E2).

## Zusätzlich benötigte Owner-Informationen (keine Optionen)

1. **OQ-005:** konkrete Fallback-Defaults für Mobilitäts-/Verbrauchsprofile.
2. **OQ-013:** tatsächlicher Desktop, Smartphone und Browser als UI-Testreferenz.
3. Verbleibende Gate-Felder in `reviews/2026-11-01-phase-02-owner-gate.md`: SC-/Alternatives-Verdicts, fünf Bestätigungen, vier Content-Bewertungen und finales Gate-Verdict.

Nach den Entscheidungen werden DEC/OQ-Antworten und Konzeptänderungen durch eine eigene Verarbeitungseinheit eingearbeitet und unabhängig geprüft.
