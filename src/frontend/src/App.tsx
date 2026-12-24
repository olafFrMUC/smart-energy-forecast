import { useEffect, useMemo, useState } from 'react';
import ReactECharts from 'echarts-for-react';
import { Forecast, ProspectiveArchiveSummary, seriesNames } from './types';
import './styles.css';

const labelsByLang: Record<'en' | 'de', Record<string, string>> = {
  en: { exchange_ct_kwh: 'Exchange ct/kWh', retail_ct_kwh: 'Retail ct/kWh', co2_g_kwh: 'CO₂ g/kWh', wind_mw: 'Wind MW', solar_mw: 'Solar MW', biomass_mw: 'Biomass MW', hydro_mw: 'Run-of-river MW', load_mw: 'Load (MW)', residual_load_mw: 'Residual load (MW)' },
  de: { exchange_ct_kwh: 'Börsenpreis ct/kWh', retail_ct_kwh: 'Endkundenpreis ct/kWh', co2_g_kwh: 'CO₂ g/kWh', wind_mw: 'Wind MW', solar_mw: 'Solar MW', biomass_mw: 'Biomasse MW', hydro_mw: 'Laufwasser MW', load_mw: 'Last (MW)', residual_load_mw: 'Residuallast (MW)' },
};
const WORKSHOP_URL = 'https://github.com/olafFrMUC/olafs-ai-sw-workshop';
const PROJECT_REPO_URL = 'https://github.com/olafFrMUC/smart-energy-forecast';
const uiText = {
  en: {
    langLabel: 'Language',
    demoBanner: {
      label: 'Demo notice',
      strong: 'Demo only:',
      body: ' This application demonstrates the capabilities of the AI Workshop. Workshop repository: ',
      linkText: 'github.com/olafFrMUC/olafs-ai-sw-workshop',
      repoPrefix: ' · Project repository: ',
      repoLinkText: 'github.com/olafFrMUC/smart-energy-forecast',
    },
    nav: { help: 'Help', archive: 'Archive & Accuracy', apiDocs: 'API Docs', backToForecast: 'Back to forecast' },
    mainTitle: 'Smart Energy Forecast',
    subtitlePrefix: '168 hours · 672 intervals',
    loadingForecast: 'Loading forecast…',
    forecastUnavailable: 'Forecast unavailable',
    incompleteForecast: 'Incomplete forecast',
    loadingArchive: 'Loading archive…',
    archiveUnavailable: 'Archive unavailable',
    sourceLimitationsLabel: 'Source limitations',
    recommendedWindowsLabel: 'Recommended windows',
    recommendedWindowsHeading: 'Recommendation-only windows',
    noRecommendedWindows: 'No recommended windows',
    exactInterval: 'Exact interval',
    interval: 'Interval',
    retail: { netEnergy: 'Net energy', fixedNet: 'fixed net', vat: 'VAT', gross: 'Gross' },
    chart: { timeAxis: 'Time (UTC)', priceAxis: 'Price (ct/kWh)', co2Axis: 'CO₂ (g/kWh)', genAxis: 'Generation (MW)', now: 'Now', estimatedFrom: 'Estimated from', currentTime: 'Current time', uncertaintyBand: 'Price uncertainty band' },
    archive: {
      title: 'Prospective Archive & Live Accuracy',
      introBeforePending: 'This read-only archive records prospective solar forecasts (baseline at issue time) and compares them only after Energy-Charts actuals are finalized. Open captures with status ',
      introBetween: ' are finalized (',
      introAfterFinal: ') no earlier than 24 hours after delivery end and only then enter MAE and bias.',
      notAvailable: 'No prospective archive available (not configured or directory missing).',
      summaryLabel: 'Archive summary',
      summaryHeading: 'Summary',
      total: 'Total',
      periodFinalLabel: 'Period (FINAL)',
      periodEmpty: 'No finalized captures yet',
      chartsSectionLabel: 'Forecast vs Observed (UTC)',
      chartsSectionHeading: 'Forecast vs Observed over time',
      predictedSeries: 'Predicted',
      observedSeries: 'Observed',
      exchangeLastEstimatedNote: 'Shows the last estimated model forecast before Energy-Charts day-ahead takeover (source_copy).',
      targetSectionLabel: 'Accuracy by target',
      targetSectionHeading: 'Accuracy by target (FINAL)',
      co2NoteBefore: 'CO₂ note: The reference value ',
      co2NoteStrong: 'CO₂ mix proxy (g/kWh)',
      co2NoteAfter: ' is derived from the Energy-Charts generation mix and IPCC emission factors and is not a measured grid intensity.',
      targetCol: 'Target',
      unitCol: 'Unit',
      countCol: 'Count (FINAL)',
      targets: {
        solar_mw: 'Solar',
        wind_mw: 'Wind',
        biomass_mw: 'Biomass',
        hydro_mw: 'Run-of-river',
        load_mw: 'Load',
        residual_load_mw: 'Residual load',
        exchange_ct_kwh: 'Exchange price',
        co2_g_kwh: 'CO₂ mix proxy',
      } as Record<string, string>,
      capturesLabel: 'Archive captures',
      capturesHeading: 'Captures',
      capturesToggle: 'Show/hide individual captures',
      noCaptures: 'No captures recorded yet.',
      cols: { captureId: 'Capture ID', issued: 'Issued (UTC)', delivery: 'Delivery (UTC)', status: 'Status', readiness: 'Readiness', forecast: 'Forecast (MW)', observed: 'Observed (MW)', error: 'Error (MW)' },
    },
  },
  de: {
    langLabel: 'Sprache',
    demoBanner: {
      label: 'Demo-Hinweis',
      strong: 'Nur eine Demo:',
      body: ' Diese Anwendung dient ausschließlich dazu, die Fähigkeiten des AI-Workshops zu demonstrieren. Veröffentlichter Workshop: ',
      linkText: 'github.com/olafFrMUC/olafs-ai-sw-workshop',
      repoPrefix: ' · Projekt-Repository: ',
      repoLinkText: 'github.com/olafFrMUC/smart-energy-forecast',
    },
    nav: { help: 'Hilfe', archive: 'Archiv & Genauigkeit', apiDocs: 'API-Doku', backToForecast: 'Zurück zur Prognose' },
    mainTitle: 'Wochenprognose Strompreis, CO₂ & Energie',
    subtitlePrefix: '168 Stunden · 672 Intervalle',
    loadingForecast: 'Lade Prognose…',
    forecastUnavailable: 'Prognose nicht verfügbar',
    incompleteForecast: 'Unvollständige Prognose',
    loadingArchive: 'Lade Archiv…',
    archiveUnavailable: 'Archiv nicht verfügbar',
    sourceLimitationsLabel: 'Quellenhinweise',
    recommendedWindowsLabel: 'Empfohlene Fenster',
    recommendedWindowsHeading: 'Nur-Empfehlungsfenster',
    noRecommendedWindows: 'Keine empfohlenen Fenster',
    exactInterval: 'Exaktes Intervall',
    interval: 'Intervall',
    retail: { netEnergy: 'Netto-Energie', fixedNet: 'feste Nettoanteile', vat: 'MwSt.', gross: 'Brutto' },
    chart: { timeAxis: 'Zeit (UTC)', priceAxis: 'Preis (ct/kWh)', co2Axis: 'CO₂ (g/kWh)', genAxis: 'Leistung (MW)', now: 'Jetzt', estimatedFrom: 'Schätzung ab', currentTime: 'Aktuelle Zeit', uncertaintyBand: 'Preis-Unsicherheitsband' },
    archive: {
      title: 'Prospektives Archiv & Live-Genauigkeit',
      introBeforePending: 'Dieses schreibgeschützte Archiv speichert prospektive Solarprognosen (Baseline zum Ausstellungszeitpunkt) und vergleicht sie erst nach Finalisierung der Energy-Charts-Istwerte. Offene Erfassungen mit Status ',
      introBetween: ' werden frühestens 24 Stunden nach Lieferende finalisiert (',
      introAfterFinal: ') und gehen erst dann in MAE und Bias ein.',
      notAvailable: 'Kein prospektives Archiv verfügbar (nicht konfiguriert oder Verzeichnis fehlt).',
      summaryLabel: 'Archiv-Zusammenfassung',
      summaryHeading: 'Zusammenfassung',
      total: 'Gesamt',
      periodFinalLabel: 'Zeitraum (FINAL)',
      periodEmpty: 'Noch keine finalisierten Erfassungen',
      chartsSectionLabel: 'Prognose vs. Ist-Wert (UTC)',
      chartsSectionHeading: 'Prognose vs. Ist-Wert im Zeitverlauf',
      predictedSeries: 'Prognose',
      observedSeries: 'Ist-Wert',
      exchangeLastEstimatedNote: 'Zeigt die letzte geschätzte Modellprognose vor Übernahme der Energy-Charts-Day-Ahead-Werte (source_copy).',
      targetSectionLabel: 'Genauigkeit je Zielgröße',
      targetSectionHeading: 'Genauigkeit je Zielgröße (FINAL)',
      co2NoteBefore: 'CO₂-Hinweis: Der Referenzwert ',
      co2NoteStrong: 'CO₂-Mix-Proxy (g/kWh)',
      co2NoteAfter: ' wird aus dem Energy-Charts-Erzeugungsmix und IPCC-Emissionsfaktoren abgeleitet und ist keine gemessene Netzintensität.',
      targetCol: 'Zielgröße',
      unitCol: 'Einheit',
      countCol: 'Anzahl (FINAL)',
      targets: {
        solar_mw: 'Solar',
        wind_mw: 'Wind',
        biomass_mw: 'Biomasse',
        hydro_mw: 'Laufwasser',
        load_mw: 'Last',
        residual_load_mw: 'Residuallast',
        exchange_ct_kwh: 'Börsenpreis',
        co2_g_kwh: 'CO₂-Mix-Proxy',
      } as Record<string, string>,
      capturesLabel: 'Archiv-Erfassungen',
      capturesHeading: 'Erfassungen',
      capturesToggle: 'Einzelne Erfassungen ein-/ausblenden',
      noCaptures: 'Noch keine Erfassungen vorhanden.',
      cols: { captureId: 'Capture-ID', issued: 'Ausgestellt (UTC)', delivery: 'Lieferung (UTC)', status: 'Status', readiness: 'Bereitschaft', forecast: 'Prognose (MW)', observed: 'Istwert (MW)', error: 'Fehler (MW)' },
    },
  },
} as const;
const colors: Record<string, string> = { exchange_ct_kwh: '#2563eb', retail_ct_kwh: '#f97316', co2_g_kwh: '#16a34a', wind_mw: '#7dd3fc', solar_mw: '#eab308', biomass_mw: '#65a30d', hydro_mw: '#1d4ed8', load_mw: '#0f172a', residual_load_mw: '#be123c' };
const energyNames = ['residual_load_mw', 'biomass_mw', 'hydro_mw', 'wind_mw', 'solar_mw'] as const;
const archiveTargets: readonly [string, string][] = [
  ['solar_mw', 'MW'],
  ['wind_mw', 'MW'],
  ['biomass_mw', 'MW'],
  ['hydro_mw', 'MW'],
  ['load_mw', 'MW'],
  ['residual_load_mw', 'MW'],
  ['exchange_ct_kwh', 'ct/kWh'],
  ['co2_g_kwh', 'g/kWh'],
];
const ARCHIVE_GAP_MS = 6 * 3600 * 1000;
const ARCHIVE_DEFAULT_WINDOW_MS = 14 * 24 * 3600 * 1000;
const withGapBreaks = (pts: { ts: string; value: number | null }[]): [string, number | null][] => {
  const out: [string, number | null][] = [];
  let prevMs: number | null = null;
  for (const p of pts) {
    const curMs = Date.parse(p.ts);
    if (prevMs !== null && Number.isFinite(prevMs) && Number.isFinite(curMs) && curMs - prevMs > ARCHIVE_GAP_MS) {
      out.push([new Date((prevMs + curMs) / 2).toISOString(), null]);
    }
    out.push([p.ts, p.value]);
    prevMs = curMs;
  }
  return out;
};

export default function App() {
  const [forecast, setForecast] = useState<Forecast | null>(null);
  const [error, setError] = useState('');
  const [selected, setSelected] = useState(0);
  const [page, setPage] = useState<'forecast' | 'help' | 'archive'>('forecast');
  const [lang, setLang] = useState<'en' | 'de'>('en');
  const [archiveSummary, setArchiveSummary] = useState<ProspectiveArchiveSummary | null>(null);
  const [archiveLoading, setArchiveLoading] = useState(false);
  const [archiveError, setArchiveError] = useState('');
  const t = uiText[lang];
  const labels = labelsByLang[lang];
  const langToggle = (
    <span role="group" aria-label={t.langLabel}>
      <button type="button" aria-pressed={lang === 'en'} onClick={() => setLang('en')}>English</button>
      <button type="button" aria-pressed={lang === 'de'} onClick={() => setLang('de')}>Deutsch</button>
    </span>
  );
  const demoBanner = (
    <aside data-testid="demo-workshop-banner" className="demo-banner" role="note" aria-label={t.demoBanner.label}>
      <strong>{t.demoBanner.strong}</strong>{t.demoBanner.body}<a href={WORKSHOP_URL} target="_blank" rel="noreferrer">{t.demoBanner.linkText}</a>{t.demoBanner.repoPrefix}<a href={PROJECT_REPO_URL} target="_blank" rel="noreferrer">{t.demoBanner.repoLinkText}</a>
    </aside>
  );
  const openArchive = () => {
    setPage('archive');
    setArchiveLoading(true);
    setArchiveError('');
    fetch('/api/v1/prospective-archive/summary')
      .then(async response => {
        if (!response.ok) throw new Error('archive_unavailable');
        const data: ProspectiveArchiveSummary = await response.json();
        setArchiveSummary(data);
      })
      .catch(reason => setArchiveError(reason.message))
      .finally(() => setArchiveLoading(false));
  };
  useEffect(() => {
    fetch('/api/v1/forecast').then(async response => {
      if (!response.ok) throw new Error('forecast_unavailable');
      const data: Forecast = await response.json();
      if (seriesNames.some(name => data[name].length !== 672)) throw new Error('incomplete_forecast');
      setForecast(data);
    }).catch(reason => setError(reason.message));
  }, []);
  const option = useMemo(() => {
    if (!forecast) return undefined;
    const times = forecast.exchange_ct_kwh.map(point => point.ts);
    const nightAreas = (forecast.night_intervals ?? []).map(night => [{ xAxis: night.start, itemStyle: { color: '#d1d5db', opacity: 0.35 } }, { xAxis: night.end }]);
    const areas = (windows: { start: string; end: string }[]) => windows.map(window => [{ xAxis: window.start }, { xAxis: window.end }]);
    const firstEstimate = forecast.exchange_ct_kwh.find(point => point.origin === 'estimated');
    const nowIso = new Date().toISOString();
    const nowMs = Date.parse(nowIso);
    const inForecastWindow = times.length > 0 && nowMs >= Date.parse(times[0]) && nowMs <= Date.parse(times[times.length - 1]);
    const timeMarkers = [
      { xAxis: forecast.issued_at, label: { formatter: t.chart.now } },
      ...(firstEstimate ? [{ xAxis: firstEstimate.ts, label: { formatter: t.chart.estimatedFrom } }] : []),
      ...(inForecastWindow ? [{ xAxis: nowIso, label: { formatter: t.chart.currentTime }, lineStyle: { type: 'dashed' } }] : []),
    ];
    const line = (name: (typeof seriesNames)[number], xAxisIndex: number, yAxisIndex: number) => ({ name: labels[name], type: 'line', xAxisIndex, yAxisIndex, showSymbol: false, lineStyle: { color: colors[name] }, itemStyle: { color: colors[name] }, data: forecast[name].map(point => [point.ts, point.value]) });
    return {
      animation: false, tooltip: { trigger: 'axis', axisPointer: { type: 'cross' } }, legend: { type: 'scroll' },
      axisPointer: { link: [{ xAxisIndex: 'all' }] },
      grid: [{ left: 65, right: 65, top: 45, height: 220 }, { left: 65, right: 65, top: 340, height: 220 }],
      dataZoom: [{ type: 'inside', xAxisIndex: [0, 1] }, { type: 'slider', xAxisIndex: [0, 1], bottom: 10 }],
      xAxis: [{ type: 'time', gridIndex: 0, min: times[0], name: t.chart.timeAxis, nameLocation: 'middle', nameGap: 30 }, { type: 'time', gridIndex: 1, min: times[0], name: t.chart.timeAxis, nameLocation: 'middle', nameGap: 30 }],
      yAxis: [{ type: 'value', gridIndex: 0, name: t.chart.priceAxis, position: 'left' }, { type: 'value', gridIndex: 0, name: t.chart.co2Axis, position: 'right' }, { type: 'value', gridIndex: 1, name: t.chart.genAxis, position: 'left' }],
      series: [
        { ...line('exchange_ct_kwh', 0, 0), markLine: { data: timeMarkers } },
        { ...line('retail_ct_kwh', 0, 0), markArea: { data: [...nightAreas, ...areas(forecast.recommended_windows)] } },
        line('co2_g_kwh', 0, 1),
        { name: t.chart.uncertaintyBand, type: 'line', xAxisIndex: 0, yAxisIndex: 0, data: forecast.exchange_ct_kwh.map((point, index) => [times[index], point.p90 ?? null]), lineStyle: { opacity: 0.25 }, showSymbol: false },
        ...energyNames.map((name, index) => ({ ...line(name, 1, 2), stack: 'energy', stackStrategy: 'all', areaStyle: { color: colors[name] }, z: index + 1, markArea: index === 0 ? { data: nightAreas } : undefined })),
        { ...line('load_mw', 1, 2), lineStyle: { color: colors.load_mw, width: 2 }, markLine: { data: timeMarkers } },
      ],
    };
  }, [forecast, lang]);
  if (page === 'help') return <main>{demoBanner}<nav><button onClick={() => setPage('forecast')}>{t.nav.backToForecast}</button><button onClick={openArchive}>{t.nav.archive}</button><a href="/api-docs.html">{t.nav.apiDocs}</a>{langToggle}</nav>{lang === 'en' ? (
    <article>
      <h1>Weekly Forecast Help</h1>
      <section><h2>Demo Notice</h2><p><strong>Demo only:</strong> This application demonstrates the capabilities of the AI Workshop. Workshop repository: <a href={WORKSHOP_URL} target="_blank" rel="noreferrer">github.com/olafFrMUC/olafs-ai-sw-workshop</a> · Project repository: <a href={PROJECT_REPO_URL} target="_blank" rel="noreferrer">github.com/olafFrMUC/smart-energy-forecast</a></p></section>
      <section><h2>Usage</h2><p>The forecast covers 168 hours in 672 intervals of 15 minutes each. All timestamps use UTC. Use the legend to toggle series visibility; tooltip, mouse/touch zoom, and the slider act jointly on the upper price/CO₂ chart and the lower energy chart. The axis pointer is also linked. Light-grey night shading follows Open-Meteo sunrise/sunset times for de_south/Munich; if absent, only the shading is omitted. Under &ldquo;Exact interval&rdquo; you can read the unchanged values of any single interval.</p></section>
      <section><h2>Values and Windows</h2><p>Exchange and retail prices use ct/kWh, CO₂ uses g/kWh, and all energy series use MW. In the lower chart, residual load, biomass, run-of-river, wind, and solar are stacked in that order; load remains a separate line. Pumped storage is not added. For the Munich owner analysis: gross retail price = (exchange + supplier/procurement net + fixed grid/levy/tax components net) × 1.19. Defaults in ct/kWh net: 2.000 supplier, 6.470 grid, 2.390 concession, 2.050 electricity tax, 1.559 StromNEV, 0.941 offshore, 0.446 KWKG; together 13.856 fixed net components. The gross markup is 18.86864; at exchange prices 0/10/20 this yields 18.86864/30.76864/42.66864 ct/kWh. The annual grid base fee of 63.27 EUR net as well as metering and supplier base fees are not included in the energy rate. This configurable owner analysis is not a universal tariff; other tariffs, postal codes, years, or contracts require different components. Recommended windows are recommendations only, not charging control. The data mode indicates fixture or live weather/market data.</p></section>
      <section><h2>Windows, Prices and Load</h2><p>Recommended windows consist only of contiguous 15-minute intervals; isolated low-price points create separate markers. &ldquo;Now&rdquo; marks the UTC issue time of the forecast; under &ldquo;stale_last_good&rdquo; this timestamp also lies in the past. A dashed &ldquo;Current time&rdquo; line marks the current UTC time in both charts whenever it falls within the 168-hour forecast window. &ldquo;Estimated from&rdquo; marks the first price actually flagged as &ldquo;estimated&rdquo;, while real future day-ahead values remain &ldquo;source_copy&rdquo;. The last day-ahead actual serves as a bias anchor: actual price minus model value, decaying linearly over 48 hours without altering source_copy. Negative prices and negative empirical quantiles are possible during surplus but uncertain; they are not artificially floored at zero. Biomass and run-of-river are visible with 672 existing model values each. Load and signed residual load also appear with 672 values on the MW axis; without storage or trade adjustments, residual load + biomass + run-of-river + wind + solar = load within rounding tolerance. Negative residual load is preserved.</p></section>
      <section><h2>How It Works and Architecture</h2><p>Swappable adapters provide weather and market data; live refresh uses a four-hour weather cache, hourly market updates, and next-day prices from 13:15. The independent forecast module generates 672 intervals, FastAPI serves the data, and React/ECharts renders them. On subsequent refresh failures, the last complete forecast remains visible as &ldquo;stale_last_good&rdquo;.</p></section>
      <section><h2>Forecast Formulas</h2><p>Per 15-minute interval, the live model selects the nearest hourly Open-Meteo weather sample in each of the six regions. The features are deterministic and physically inspired, not a neural network. For newly calibrated wind models (<code>tanh_sat_v1</code>), effective wind speed saturates via <code>v_eff = v_rated × tanh(max(0, wind_100m_ms) / v_rated)</code> with <code>v_rated = 11 m/s</code> onshore (<code>wind_onshore_raw = Σ_land weight × v_eff^3</code> across five weighted land regions) and <code>v_rated = 10 m/s</code> offshore (<code>wind_offshore_raw = v_eff^3</code>). Older persisted models without <code>wind_mode</code> retain their legacy cubic <code>max(0, wind_100m_ms)^3</code> shape until a new candidate passes the chronological holdout guard. Calibrated scale and monthly factors multiply these 100 m wind shapes. Non-negative outputs and planning caps of 70 GW onshore and 15 GW offshore apply without claiming exact installed capacity.</p><p>For newly calibrated solar models (<code>allsky_shifted_v2</code>), <code>solar_raw = Σ_land weight × max(0, radiation_wm2(t + 30 min))</code> uses the already cloud-adjusted Open-Meteo global radiation (<code>shortwave_radiation</code>) without double cloud or seasonal damping and phase-aligns the trailing hourly mean <code>[t - 1h, t]</code> via linear interpolation at <code>t + 30 min</code> (with safe boundary fallback). Older persisted models without <code>solar_mode</code> retain their legacy formula until a new candidate passes the chronological holdout guard. The physical capacity form is <code>solar_MW = capacity_mw / 1000 × performance × monthly_factor × solar_raw</code>, with non-negative output and a 130 GW planning cap. W/m² and MW are instantaneous power quantities; there is no 15-minute energy factor and no legacy factor 250. Solar elevation, day length, and cloud cover are primarily captured in the Open-Meteo radiation forecasts rather than a separate astronomical algorithm; learned monthly weights modulate additionally. Only the explicitly exempted fixture without a calibrated renewable_model uses the old three-point configuration with 45/22 for reproducible tests.</p><p>Existing day-ahead values remain unchanged as source_copy. In the live learning model, a configurable residual merit-order stack selects the marginal unit; historical data calibrate spread, residual, hourly, and monthly corrections. Only the documented fixture without a learned model uses <code>exchange = max(2, 24 - wind/5000 - solar/7000)</code> ct/kWh. Real candidates with constant/zero forecasts or worse holdout metrics are not activated.</p></section>
      <section><h2>Learning Over Time</h2><p>learning.py can compute 24 MAE/RMSE metrics, 90-day weighting, and retain/replace activation. <strong>LiveForecastRuntime calls WeeklyForecaster.generate directly and does not use this generic learning module.</strong> Separate renewable calibration learns scale/performance and monthly factors via robust median; guarded load/price calibration also learns daily/on-demand. Both activate only after their holdout checks; improvements and accuracy are not guaranteed. The 90 days exist only in sample_weights and are too short for seasonality. BKL-010/011 are closed on existing evidence; a continuous 24-month history is still missing. Price learning uses calendar profiles and residual load. Residual load = load − wind − solar − other renewables feeds the same merit-order stack even after storage and trade adjustments. An ML/neural model could only implicitly approximate such mechanisms with suitable features and data, not guarantee them; the current app contains no neural network.</p></section>
      <section><h2>Seasonal Generation Calibration</h2><p>Live mode uses six configurable regions: Coast/North, Inland-North, East, West/Ruhr, South/Munich, and separately Offshore. The five land regions carry planning weights 0.20/0.15/0.15/0.20/0.30; they are not plant coverage. A daily candidate computation uses chronologically 70% training and 30% later holdout. For each target, robust median calibration determines scale or solar performance and twelve monthly weights from ratios between observed generation and raw shape.</p><p>The guard decides separately for wind-onshore, wind-offshore, and solar. A candidate target is activated only if its MAE on the later holdout is at most as high as its predecessor&rsquo;s and at most as high as the seasonal baseline&rsquo;s; otherwise the complete previous calibration for that target is retained. An active composite selects candidate or predecessor per target and does not average models. If all targets fail, the active model and version remain unchanged. Persisted active models survive a restart. Version, target decisions, metrics, and activation time are stored; /health exposes version/status without a quality guarantee. Raw weather, market values, forecasts, and models remain separated and idempotently versioned; the SQL view renewable_analysis and CSV export enable reuse.</p></section>
      <section><h2>Capacity Growth and Fixed Planning Capacities</h2><p>Newer actuals can indirectly adjust scale/solar-performance and monthly factors after passing the target-specific guard. <strong>capacity_mw itself remains fixed and is neither learned nor updated by any provider.</strong> BKL-030 is closed; the offline evaluation BKL-037 is also closed. A national monthly Energy-Charts snapshot from /v2/installed_power was evaluated immutably and offline as latest-revised. The unfinalized current month is excluded; monthly values apply only at period end and strictly prior to observation. Solar-DC and Solar-AC are separate alternatives, not a sum. For wind, capacity is only a cap (cap-only), not a general capacity-dependent wind model.</p><p>On the same 2,902 later holdout rows, descriptive solar MAE was 2,496.265083 MW for DC and 2,501.301171 MW for AC versus 2,621.608508 MW with fixed physical capacity. Onshore remained worse than predecessor, offshore worse than baseline; all wind changes were clipping only. This is not a live accuracy claim or activation. <strong>Production integration remains NO-GO</strong> until point-in-time/revision evidence and AC/DC semantics are clarified. MaStR is the regional primary-registry follow-up; SMARD currently serves only for cross-checking. <a href="https://github.com/your-github-user/smart-energy-forecast/blob/main/research/2026-11-08-capacity-snapshot-evaluation.md" target="_blank" rel="noreferrer">Capacity evaluation</a></p></section>
      <section><h2>Calendar Load and Price Learning</h2><p>Load profiles use Europe/Berlin hour, weekday, holiday, and month; the comparison baseline is weekday/hour. Residual load = load − wind-onshore − offshore − solar − biomass − hydro; nuclear does not count as renewable. Negative values remain visible as surplus. Unknown prices optionally use the proven linear candidate, an explicit residual merit-order candidate, or the 3-regime ridge model (Q15/Q85 residual-load thresholds with causal 24h range/deviation, 1h/3h ramps, north/south wind contrast, and Europe/Berlin weekday/weekend hourly profile without 7-day price anchor, w = 0) with nuclear/hydro/biomass/wind/solar, lignite/hard coal/gas/imports. Renewables are already subtracted and are not dispatched twice; nuclear has zero capacity for DE after 2023. Surplus implies potential export/curtailment and can produce negative prices; beyond import capacity, a documented scarcity assumption applies. Spread, residual correction, weekday/weekend/month effects, and empirical residual quantiles are calibrated chronologically. The guard evaluates load (against predecessor and weekday/hour baseline) and price (against predecessor, linear candidate, and hourly baseline over 24/48/72/168 hours) independently; an improved target can activate as a composite while the other target retains its previous calibration. Daily candidates must beat predecessor and baseline on the later holdout; version/status appears in /health. Live accuracy guarantees do not follow. The long history spans 2024-11-01 to 2025-12-09: 943,753 raw rows, 14,647 learning examples, and 9,673 renewable examples. Real baseline/holdout metrics exist; weaker candidates were rejected, not activated. The 24-month target remains unmet.</p></section>
      <section><h2>Data Sources</h2><p>Open-Meteo provides weather for six live regions: five weighted German land regions plus separately offshore. By default, Open-Meteo is queried with the unified 7-day model <code>ecmwf_ifs025</code> (configurable via <code>SEF_OPEN_METEO_MODEL</code>) to avoid the ~120h model-seam jump in Open-Meteo&rsquo;s default <code>best_match</code> feed. Energy-Charts provides market, generation, and price data as well as physical cross-border flows (cbpf), from which import/export is derived. Electricity Maps is not connected; no live CO₂ values are taken from it.</p></section>
      <section><h2>CO₂ Transparency</h2><p>CO₂ is internally estimated, not an Electricity Maps or validated grid intensity. It is computed as emissions per carrier divided by load: configurable factors for coal (hard coal and lignite), gas, biomass, hydro, nuclear, wind, solar, and estimated imports; exports are subtracted. There is <strong>no artificial floor</strong>. Rolling-mix candidates calibrate lignite/hard-coal/gas shares and domestic coverage ratio per residual-load tier (Q25/Q75) only guarded against predecessor and base model; predecessors remain on weak evidence. Absolute values remain uncertain.</p></section>
      <section><h2>Storage and Trade Scenarios</h2><p>Storage scenarios are separate from generation; Storage default: none. They are programmatic assumptions, not battery telemetry or optimization. In production, dt = 0.25 h and eta_c = eta_d = sqrt(round-trip efficiency): charging increases SOC by charge_mw × eta_c × dt, discharging lowers it by discharge_mw × dt / eta_d. Capacity, charge/discharge power, and SOC are validated and bounded; charging and discharging are mutually exclusive. Charge headroom is (Capacity − SOC)/(eta_c × dt), available discharge power is eta_d × SOC/dt. The surplus heuristic modifies residual load, price features, and CO₂ without a terminal-SOC target. Initial SOC can create a horizon effect.</p><p>Trade default: none with F = 0 MW. The optional scenario is injected only internally via ForecastInput; there is no public scenario endpoint. Positive F means additional net import, negative F additional export demand. After storage, <code>R_scenario = R_after_storage - F</code> applies to residual load, bias anchor, and estimated prices. The CO₂ numerator additionally receives <code>F × current_import_factor</code>; load as denominator and source_copy prices remain unchanged. Actual national cbpf aggregates currently affect only CO₂; price retains its synthetic import stack. F is not an actual future cbpf value and not a total physical flow, but an additive sensitivity rather than a trade forecast.</p><p><strong>Frozen A/B comparison:</strong> At cutoff 2025-12-02T00:00Z, identical 168 hours, and scenario minus baseline, +2,000 MW incremental net import yielded a mean estimated-price difference of -0.634511 ct/kWh and a load-weighted CO₂-proxy difference of -4.131557 g/kWh. Storage-only with 2,000 MW/8,000 MWh, initial SOC 4,000 MWh, and round-trip efficiency 0.9 yielded +0.099094 ct/kWh and -0.717573 g/kWh. No percentage of real savings, no real SOC, curtailment, NTC, or partner-mix claim, no measured CO₂, and no accuracy or causal claim follow from this. <a href="https://github.com/your-github-user/smart-energy-forecast/blob/main/research/2026-11-08-storage-trade-sensitivity.md" target="_blank" rel="noreferrer">Scenario evidence</a></p></section>
      <section><h2>Optional Calibration Scheduler</h2><p>The scheduler is deterministic, not an LLM, and defaults to DISABLED. Activation requires the owner configuration SEF_CALIBRATION_SCHEDULE_ENABLED=true. The configurable worker starts by default at 01:00 Europe/Berlin and alters neither model formulas nor activation guards. A persistent run ledger with SHA256 input hash makes repeated runs idempotent; only incomplete model families are retried under the same run identity. An expiring SQLite lease with owner token and fencing allows only one writing worker. Catch-up executes only the latest due run; missed days are marked incomplete rather than caught up via bulk backfill. /health exposes safe run, family, input, active, stale, and degraded evidence. The scheduler does not guarantee learning. Request-driven recalibration on /health or /api/v1/forecast requests is decoupled via SEF_REQUEST_RECALIBRATION_ENABLED (default in Compose mode: false) and is exposed in /health as request_recalibration_enabled. <a href="https://github.com/your-github-user/smart-energy-forecast/blob/main/research/2026-11-08-recurring-recalibration-architecture.md" target="_blank" rel="noreferrer">Scheduler architecture</a></p></section>
      <section><h2>Limitations</h2><p>A continuous 24-month live history has not been proven. Physical PC/Android browser sign-offs as well as identical-digest x86_64/cloud journeys are still missing. The application contains no vehicle integration and no active charging control.</p></section>
    </article>
  ) : (<article><h1>Hilfe zur Wochenprognose</h1><section><h2>Demo-Hinweis</h2><p><strong>Nur eine Demo:</strong> Diese Anwendung dient ausschließlich dazu, die Fähigkeiten des AI-Workshops zu demonstrieren. Veröffentlichter Workshop: <a href={WORKSHOP_URL} target="_blank" rel="noreferrer">github.com/olafFrMUC/olafs-ai-sw-workshop</a> · Projekt-Repository: <a href={PROJECT_REPO_URL} target="_blank" rel="noreferrer">github.com/olafFrMUC/smart-energy-forecast</a></p></section><section><h2>Bedienung</h2><p>Die Prognose umfasst 168 Stunden in 672 Intervallen à 15 Minuten. Alle Zeitangaben verwenden UTC. Über die Legende blenden Sie Serien ein oder aus; Tooltip, Maus-/Touch-Zoom und Schieberegler wirken gemeinsam auf das obere Preis-/CO₂- und das untere Energiediagramm. Der Achsenzeiger ist ebenfalls verknüpft. Hellgraue Nächte folgen den Open-Meteo-Sonnenzeiten für de_south/München; fehlen sie, entfällt nur die Schattierung. Unter „Exact interval“ lesen Sie die unveränderten Werte eines Intervalls.</p></section><section><h2>Werte und Fenster</h2><p>Börsen- und Endkundenpreis verwenden ct/kWh, CO₂ g/kWh und alle Energiewerte MW. Unten sind Residuallast, Biomasse, Laufwasser, Wind und Solar in dieser Reihenfolge gestapelt; die Last bleibt eine separate Linie. Pumpspeicher wird nicht addiert. Für die Owner-Analyse München gilt: Endkundenpreis brutto = (Börse + Anbieter/Beschaffung netto + feste Netz-/Abgaben-/Steuerbestandteile netto) × 1.19. Defaults in ct/kWh netto: 2.000 Anbieter, 6.470 Netz, 2.390 Konzession, 2.050 Stromsteuer, 1.559 StromNEV, 0.941 Offshore, 0.446 KWKG; zusammen 13.856 feste Nettoanteile. Der Bruttoaufschlag ist 18.86864; bei Börsenpreisen 0/10/20 ergeben sich 18.86864/30.76864/42.66864 ct/kWh. Das jährliche Netzentgelt von 63.27 EUR netto sowie Metering- und Anbieter-Grundgebühren sind nicht im Arbeitspreis enthalten. Diese konfigurierbare Owner-Analyse ist kein universeller Tarif; andere Tarife, PLZ, Jahre oder Verträge benötigen andere Bestandteile. Empfohlene Fenster sind nur Empfehlungen, keine Ladesteuerung. Der Datenmodus zeigt Fixture oder Live-Wetter/Markt an.</p></section><section><h2>Fenster, Preise und Last</h2><p>Empfohlene Fenster bestehen nur aus zusammenhängenden 15-Minuten-Intervallen; isolierte günstige Punkte erzeugen getrennte Markierungen. „Jetzt“ markiert den UTC-Ausstellungszeitpunkt der Prognose; bei „stale_last_good“ liegt auch dieser Zeitpunkt in der Vergangenheit. Eine gestrichelte Linie „Aktuelle Zeit“ markiert in beiden Diagrammen die aktuelle UTC-Zeit, sofern sie im 168-Stunden-Prognosefenster liegt. „Schätzung ab“ markiert den ersten tatsächlich als „estimated“ markierten Preis, während echte zukünftige Day-ahead-Werte „source_copy“ bleiben. Der letzte Day-ahead-Istwert dient als Bias-Anker: tatsächlicher Preis minus Modellwert, linear über 48 Stunden abnehmend, ohne source_copy zu verändern. Negative Preise und negative empirische Quantile sind bei Überschuss möglich, aber unsicher; sie werden nicht künstlich auf null gesetzt. Biomasse und Laufwasser werden mit je 672 bestehenden Modellwerten sichtbar. Last und vorzeichenbehaftete Residuallast erscheinen ebenfalls mit 672 Werten auf der MW-Achse; ohne Speicher- oder Handelsanpassung gilt Residuallast + Biomasse + Laufwasser + Wind + Solar = Last innerhalb der Rundungstoleranz. Negative Residuallast bleibt erhalten.</p></section><section><h2>Funktionsweise und Architektur</h2><p>Austauschbare Adapter liefern Wetter- und Marktdaten; Live-Refresh nutzt vierstündigen Wetter-Cache, stündliche Marktaktualisierung und Next-Day-Preise ab 13:15 Uhr. Das unabhängige Prognosemodul erzeugt 672 Intervalle, FastAPI liefert die Daten und React/ECharts stellt sie dar. Bei späteren Refresh-Fehlern bleibt die letzte vollständige Prognose als „stale_last_good“ sichtbar.</p></section><section><h2>Prognoseformeln</h2><p>Pro 15-Minuten-Intervall wählt das Live-Modell in jeder der sechs Regionen die zeitlich nächste stündliche Open-Meteo-Wetterprobe. Die Merkmale sind deterministisch und physikalisch inspiriert, kein neuronales Netz. Für neu kalibrierte Wind-Modelle (<code>tanh_sat_v1</code>) sättigt die effektive Windgeschwindigkeit über <code>v_eff = v_rated × tanh(max(0, wind_100m_ms) / v_rated)</code> mit <code>v_rated = 11 m/s</code> Onshore (<code>wind_onshore_roh = Σ_Land gewicht × v_eff^3</code> über fünf gewichtete Landregionen) und <code>v_rated = 10 m/s</code> Offshore (<code>wind_offshore_roh = v_eff^3</code>). Ältere persistierte Modelle ohne <code>wind_mode</code> behalten ihre bisherige kubische Legacy-Form <code>max(0, wind_100m_ms)^3</code> bei, bis ein neuer Kandidat den chronologischen Holdout-Guard besteht. Kalibrierte Skalen- und Monatsfaktoren multiplizieren diese 100-m-Windformen. Nichtnegative Ausgaben und Planungsobergrenzen von 70 GW Onshore und 15 GW Offshore gelten ohne Anspruch auf exakte installierte Leistung.</p><p>Für neu kalibrierte Solar-Modelle (<code>allsky_shifted_v2</code>) nutzt <code>solar_roh = Σ_Land gewicht × max(0, radiation_wm2(t + 30 min))</code> die bereits bewölkungsbereinigte Open-Meteo-Globalstrahlung (<code>shortwave_radiation</code>) ohne doppelte Wolken- oder Jahresfaktordämpfung und richtet den nachlaufenden Stundenmittelwert <code>[t - 1h, t]</code> per linearer Interpolation bei <code>t + 30 min</code> phasenkorrekt aus (mit sicherem Rand-Fallback). Ältere persistierte Modelle ohne <code>solar_mode</code> behalten ihre bisherige Legacy-Formel bei, bis ein neuer Kandidat den chronologischen Holdout-Guard besteht. Die physische Kapazitätsform lautet <code>solar_MW = capacity_mw / 1000 × performance × monatsfaktor × solar_roh</code>, mit nichtnegativer Ausgabe und 130 GW Planungsobergrenze. W/m² und MW sind momentane Leistungsgrößen; es gibt keinen 15-Minuten-Energiefaktor und keinen alten Faktor 250. Sonnenstand, Tageslänge und Bewölkung stecken primär in den Open-Meteo-Strahlungsprognosen statt in einem separaten astronomischen Algorithmus; gelernte Monatsgewichte modulieren zusätzlich. Nur die ausdrücklich ausgenommene Fixture ohne kalibriertes renewable_model nutzt die alte Drei-Punkte-Konfiguration mit 45/22 für reproduzierbare Tests.</p><p>Vorhandene Day-ahead-Werte bleiben unverändert source_copy. Im Live-Lernmodell wählt ein konfigurierbarer Residual-Merit-Order-Stack die marginale Einheit; historische Daten kalibrieren Spread, Residual-, Stunden- und Monatskorrekturen. Nur die dokumentierte Fixture ohne gelerntes Modell nutzt <code>exchange = max(2, 24 - wind/5000 - solar/7000)</code> ct/kWh. Reale Kandidaten mit konstanten/Null-Prognosen oder schlechteren Holdout-Metriken werden nicht aktiviert.</p></section><section><h2>Lernen über Zeit</h2><p>learning.py kann 24 MAE/RMSE-Metriken, 90-Tage-Gewichtung und Retain/Replace-Aktivierung berechnen. <strong>LiveForecastRuntime ruft WeeklyForecaster.generate direkt auf und nutzt dieses generische Lernmodul nicht.</strong> Die separate Erneuerbaren-Kalibrierung lernt Skalen-/Performance- und Monatsfaktoren per robustem Median; die guarded Last-/Preiskalibrierung lernt ebenfalls täglich/on-demand. Beide aktivieren nur nach ihren Holdout-Nachweisen; Verbesserungen und Genauigkeit sind nicht garantiert. Die 90 Tage existieren nur in sample_weights und sind für Saisonalität zu kurz. BKL-010/011 sind auf der vorhandenen Evidenz geschlossen, die durchgehende 24-Monats-Historie fehlt weiter. Das Preislernen nutzt Kalenderprofile und Residuallast. Residuallast = Last − Wind − Solar − weitere EE speist denselben Merit-Order-Stack auch nach Speicher- und Handelsanpassung. Ein ML-/Neural-Modell könnte solche Mechanismen mit geeigneten Features und Daten nur implizit approximieren, nicht garantieren; die aktuelle App enthält kein neuronales Netz.</p></section><section><h2>Saisonale Erzeugungskalibrierung</h2><p>Der Live-Modus nutzt sechs konfigurierbare Regionen: Küste/Nord, Binnenland-Nord, Ost, West/Ruhr, Süd/München und separat Offshore. Die fünf Landregionen haben die Planungsgewichte 0,20/0,15/0,15/0,20/0,30; sie sind keine Anlagenabdeckung. Eine tägliche Kandidatenberechnung nutzt chronologisch 70 % Training und 30 % späteren Holdout. Für jedes Ziel bestimmt eine robuste Median-Kalibrierung Skala beziehungsweise Solar-Performance und zwölf Monatsgewichte aus Verhältnissen zwischen beobachteter Erzeugung und Rohform.</p><p>Der Guard entscheidet getrennt für Wind-onshore, Wind-offshore und Solar. Ein Kandidatenziel wird nur aktiviert, wenn sein MAE im späteren Holdout höchstens so hoch wie beim Vorgänger und höchstens so hoch wie bei der saisonalen Baseline ist; sonst bleibt die vollständige bisherige Kalibrierung dieses Ziels erhalten. Ein aktives Composite wählt je Ziel Kandidat oder Vorgänger aus und mittelt keine Modelle. Scheitern alle Ziele, bleiben aktives Modell und Version unverändert. Persistierte aktive Modelle überstehen einen Neustart. Version, Zielentscheidungen, Kennzahlen und Aktivierungszeit werden gespeichert; /health zeigt Version/Status ohne Qualitätsgarantie. Rohwetter, Marktwerte, Prognosen und Modelle bleiben getrennt und idempotent versioniert; die SQL-Sicht renewable_analysis und CSV-Export ermöglichen Wiederverwendung.</p></section><section><h2>Kapazitätswachstum und feste Planungskapazitäten</h2><p>Neuere Ist-Werte können nach bestandenem zielindividuellem Guard Skalen-/Solar-Performance- und Monatsfaktoren indirekt anpassen. <strong>capacity_mw selbst bleibt fest und wird weder gelernt noch durch einen Provider aktualisiert.</strong> BKL-030 ist abgeschlossen; die Offline-Auswertung BKL-037 ist ebenfalls abgeschlossen. Ein nationaler monatlicher Energy-Charts-Snapshot von /v2/installed_power wurde unveränderlich und offline als latest-revised ausgewertet. Der unfinalisierte aktuelle Monat ist ausgeschlossen; Monatswerte gelten erst am Periodenende und nur zeitlich vor der Beobachtung. Solar-DC und Solar-AC sind getrennte Alternativen, keine Summe. Für Wind ist Kapazität nur eine Obergrenze (cap-only), kein allgemein kapazitätsabhängiges Windmodell.</p><p>Auf denselben 2.902 späteren Holdout-Zeilen lag der deskriptive Solar-MAE für DC bei 2,496.265083 MW und für AC bei 2,501.301171 MW gegenüber 2,621.608508 MW mit fester physischer Kapazität. Onshore blieb hinter dem Vorgänger, Offshore hinter der Baseline; alle Windänderungen waren nur Clipping. Das ist keine produktive Genauigkeitsaussage oder Aktivierung. <strong>Die Produktionsintegration bleibt NO-GO</strong>, bis Point-in-time-/Revisionsnachweise und AC/DC-Semantik geklärt sind. MaStR ist der regionale Primärregister-Follow-up; SMARD dient aktuell nur zur Gegenprüfung. <a href="https://github.com/your-github-user/smart-energy-forecast/blob/main/research/2026-11-08-capacity-snapshot-evaluation.md" target="_blank" rel="noreferrer">Kapazitätsauswertung</a></p></section><section><h2>Kalenderlast und Preislernen</h2><p>Lastprofile nutzen Europe/Berlin-Stunde, Wochentag, Feiertag und Monat; Vergleichsbasis ist Wochentag/Stunde. Residuallast = Last − Wind-onshore − Offshore − Solar − Biomasse − Wasser, Kernenergie zählt nicht als erneuerbar. Negative Werte bleiben als Überschuss sichtbar. Unbekannte Preise verwenden wahlweise den bewährten linearen Kandidaten, einen expliziten Residual-Merit-Order-Kandidaten oder das 3-Regime-Ridge-Modell (Q15/Q85-Residuallast-Schwellen mit kausaler 24h-Spanne/-Abweichung, 1h/3h-Rampen, Nord/Süd-Windkontrast und Europe/Berlin-Werktags-/Wochenend-Stundenprofil ohne 7-Tage-Preisanker, w = 0) mit Kernkraft/Wasser/Biomasse/Wind/Solar, Braunkohle/Steinkohle/Gas/Importen. EE sind bereits abgezogen und werden nicht doppelt disponiert; Kernkraft hat für DE nach 2023 Kapazität null. Überschuss bedeutet potenziellen Export/Abregelung und kann negative Preise erzeugen; jenseits der Importkapazität greift eine dokumentierte Knappheitsannahme. Spread, Residualkorrektur, Werktags-/Wochenend-/Monatseffekte und empirische Residuenquantile werden chronologisch kalibriert. Der Guard prüft Last (gegen Vorgänger und Wochentag-/Stundenbaseline) und Preis (gegen Vorgänger, linearen Kandidaten und Stundenbaseline über 24/48/72/168 Stunden) unabhängig; ein verbessertes Ziel kann als Composite aktivieren, während das andere Ziel seine bisherige Kalibrierung behält. Tägliche Kandidaten müssen Vorgänger und Baseline im späteren Holdout schlagen; Version/Status erscheint in /health. Live-Genauigkeitszusagen folgen daraus nicht. Die Langhistorie umfasst 2024-11-01 bis 2025-12-09: 943753 Rohzeilen, 14647 Lern- und 9673 Erneuerbaren-Beispiele. Reale Baseline-/Holdout-Metriken liegen vor; schwächere Kandidaten wurden verworfen, nicht aktiviert. Das 24-Monatsziel fehlt weiter.</p></section><section><h2>Datenquellen</h2><p>Open-Meteo liefert Wetter für sechs Live-Regionen: fünf gewichtete deutsche Landregionen plus separat Offshore. Standardmäßig wird Open-Meteo mit dem einheitlichen 7-Tage-Modell <code>ecmwf_ifs025</code> abgefragt (konfigurierbar über <code>SEF_OPEN_METEO_MODEL</code>), um den Modellnaht-Sprung bei ~120 h im Open-Meteo-Standardfeed <code>best_match</code> zu vermeiden. Energy-Charts liefert Markt-, Erzeugungs- und Preisdaten sowie physische Grenzflüsse (cbpf), aus denen Import/Export abgeleitet wird. Electricity Maps ist nicht angebunden; daraus werden keine Live-CO₂-Werte übernommen.</p></section><section><h2>CO₂-Transparenz</h2><p>CO₂ ist intern geschätzt, keine Electricity-Maps- oder validierte Netzintensität. Es gilt Emissionen je Carrier geteilt durch Last: konfigurierbare Faktoren für Kohle (Stein- und Braunkohle), Gas, Biomasse, Wasser, Kernenergie, Wind, Solar und geschätzte Importe; Exporte werden abgezogen. Es gibt <strong>keinen künstlichen Mindestwert</strong>. Rolling-Mix-Kandidaten kalibrieren Braunkohle-/Steinkohle-/Gas-Anteile und den heimischen Deckungsgrad je Residuallast-Stufe (Q25/Q75) nur guarded gegen Vorgänger und Basismodell, Vorgänger bleiben bei schwacher Evidenz. Absolute Werte bleiben unsicher.</p></section><section><h2>Speicher- und Handelsszenarien</h2><p>Speicherszenarien sind getrennt von Erzeugung; Speicherstandard: none. Sie sind programmatische Annahmen, keine Batterietelemetrie oder Optimierung. In der Produktion gilt dt = 0,25 h sowie eta_c = eta_d = sqrt(Round-trip-Wirkungsgrad): Laden erhöht den SOC um charge_mw × eta_c × dt, Entladen senkt ihn um discharge_mw × dt / eta_d. Kapazität, Lade-/Entladeleistung und SOC werden validiert und begrenzt; Laden und Entladen schließen sich aus. Lade-Headroom ist (Kapazität − SOC)/(eta_c × dt), verfügbare Entladeleistung eta_d × SOC/dt. Die Überschussheuristik verändert Residuallast, Preismerkmale und CO₂ ohne Terminal-SOC-Vorgabe. Die Anfangsladung kann einen Horizonteffekt erzeugen.</p><p>Handelsstandard: none mit F = 0 MW. Das optionale Szenario wird nur intern über ForecastInput injiziert; es gibt keinen öffentlichen Szenario-Endpunkt. Positives F bedeutet zusätzlichen Nettoimport, negatives F zusätzlichen Exportbedarf. Nach dem Speicher gilt <code>R_szenario = R_nach_Speicher - F</code> für Residuallast, Bias-Anker und geschätzte Preise. Der CO₂-Zähler erhält zusätzlich <code>F × aktueller_Importfaktor</code>; Last als Nenner und source_copy-Preise bleiben unverändert. Tatsächliche nationale cbpf-Aggregate beeinflussen aktuell nur CO₂; der Preis behält seinen synthetischen Importstack. F ist kein tatsächlicher zukünftiger cbpf-Wert und kein totaler physischer Fluss, sondern eine additive Sensitivität statt einer Handelsprognose.</p><p><strong>Eingefrorener A/B-Vergleich:</strong> Beim Cutoff 2025-12-02T00:00Z, identischen 168 Stunden und Szenario minus Baseline ergaben +2.000 MW inkrementeller Nettoimport eine mittlere Differenz der geschätzten Preise von -0.634511 ct/kWh und des lastgewichteten CO₂-Proxys von -4.131557 g/kWh. Speicher-only mit 2.000 MW/8.000 MWh, initial SOC 4.000 MWh und Round-trip-Wirkungsgrad 0,9 ergab +0.099094 ct/kWh und -0.717573 g/kWh. Daraus folgen kein Prozentsatz realer Einsparungen, keine reale SOC-, Abregelungs-, NTC- oder Partnermix-Aussage, kein gemessenes CO₂ und keine Genauigkeits- oder Kausalaussage. <a href="https://github.com/your-github-user/smart-energy-forecast/blob/main/research/2026-11-08-storage-trade-sensitivity.md" target="_blank" rel="noreferrer">Szenario-Nachweis</a></p></section><section><h2>Optionaler Kalibrierungs-Scheduler</h2><p>Der Scheduler ist deterministisch, kein LLM und Standard ist DISABLED. Die Aktivierung erfordert die Owner-Konfiguration SEF_CALIBRATION_SCHEDULE_ENABLED=true. Der konfigurierbare Worker startet standardmäßig um 01:00 Uhr Europe/Berlin und verändert weder Modellformeln noch Aktivierungsguards. Ein persistentes Run-Ledger mit SHA256-Inputhash macht wiederholte Läufe idempotent; nur unvollständige Modellfamilien werden unter derselben Run-Identität wiederholt. Eine ablaufende SQLite-Lease mit Owner-Token und Fencing erlaubt nur einen schreibenden Worker. Catch-up führt nur den jüngsten fälligen Lauf aus; verpasste Tage werden unvollständig markiert, nicht per Bulk-Backfill nachgeholt. /health zeigt sichere Run-, Familien-, Input-, Active-, Stale- und Degraded-Nachweise. Der Scheduler garantiert kein Lernen. Request-getriebene Rekalibrierung beim Abruf von /health oder /api/v1/forecast ist über SEF_REQUEST_RECALIBRATION_ENABLED entkoppelt (Standard im Compose-Betrieb: false) und wird in /health als request_recalibration_enabled ausgewiesen. <a href="https://github.com/your-github-user/smart-energy-forecast/blob/main/research/2026-11-08-recurring-recalibration-architecture.md" target="_blank" rel="noreferrer">Scheduler-Architektur</a></p></section><section><h2>Limitierungen</h2><p>Eine durchgehende 24-Monats-Live-Historie ist nicht nachgewiesen. Physische PC-/Android-Browser-Sign-offs sowie identische-Digest-x86_64-/Cloud-Journeys fehlen noch. Die Anwendung enthält keine Fahrzeuganbindung und keine aktive Ladesteuerung.</p></section></article>)}</main>;
  if (page === 'archive') {
    const resolvedArchiveError = archiveError === 'archive_unavailable' ? t.archiveUnavailable : archiveError;
    return <main>
      {demoBanner}
      <nav><button onClick={() => setPage('forecast')}>{t.nav.backToForecast}</button><button onClick={() => setPage('help')}>{t.nav.help}</button><a href="/api-docs.html">{t.nav.apiDocs}</a>{langToggle}</nav>
      <article>
        <h1>{t.archive.title}</h1>
        <p>{t.archive.introBeforePending}<strong>PENDING</strong>{t.archive.introBetween}<strong>FINAL</strong>{t.archive.introAfterFinal}</p>
        {archiveLoading && <p>{t.loadingArchive}</p>}
        {resolvedArchiveError && <p role="alert">{resolvedArchiveError}</p>}
        {archiveSummary && !archiveSummary.available && <p>{t.archive.notAvailable}</p>}
        {archiveSummary && <>
          <section aria-label={t.archive.summaryLabel}>
            <h2>{t.archive.summaryHeading}</h2>
            <dl>
              <div data-testid="archive-card-total"><dt>{t.archive.total}</dt><dd>{archiveSummary.total_captures}</dd></div>
              <div data-testid="archive-card-pending"><dt>PENDING</dt><dd>{archiveSummary.pending_count}</dd></div>
              <div data-testid="archive-card-final"><dt>FINAL</dt><dd>{archiveSummary.final_count}</dd></div>
              <div data-testid="archive-card-mae"><dt>MAE</dt><dd>{archiveSummary.final_metrics.mae_mw !== null ? `${archiveSummary.final_metrics.mae_mw.toFixed(2)} MW` : '—'}</dd></div>
              <div data-testid="archive-card-bias"><dt>Bias</dt><dd>{archiveSummary.final_metrics.bias_mw !== null ? `${archiveSummary.final_metrics.bias_mw >= 0 ? '+' : ''}${archiveSummary.final_metrics.bias_mw.toFixed(2)} MW` : '—'}</dd></div>
              <div data-testid="archive-period-final"><dt>{t.archive.periodFinalLabel}</dt><dd>{archiveSummary.period_start && archiveSummary.period_end ? `${archiveSummary.period_start} – ${archiveSummary.period_end}` : t.archive.periodEmpty}</dd></div>
            </dl>
          </section>
          {archiveSummary.target_series && <section aria-label={t.archive.chartsSectionLabel}>
            <h2>{t.archive.chartsSectionHeading}</h2>
            <div data-testid="archive-charts-grid" style={{ display: 'grid', gridTemplateColumns: '1fr', gap: '1rem' }}>
              {archiveTargets.map(([key, unit]) => {
                const pts = archiveSummary.target_series?.[key] ?? [];
                const predictedData = withGapBreaks(pts.map(p => ({ ts: p.ts, value: p.predicted })));
                const observedData = withGapBreaks(pts.map(p => ({ ts: p.ts, value: p.observed })));
                const firstMs = pts.length > 0 ? Date.parse(pts[0].ts) : NaN;
                const lastMs = pts.length > 0 ? Date.parse(pts[pts.length - 1].ts) : NaN;
                const startValue = Number.isFinite(firstMs) && Number.isFinite(lastMs) && lastMs - firstMs > ARCHIVE_DEFAULT_WINDOW_MS
                  ? new Date(lastMs - ARCHIVE_DEFAULT_WINDOW_MS).toISOString()
                  : undefined;
                const chartOpt = {
                  animation: false,
                  tooltip: {
                    trigger: 'axis',
                    formatter: (params: any[]) => {
                      if (!Array.isArray(params) || params.length === 0) return '';
                      const header = params[0].axisValueLabel || (Array.isArray(params[0].value) ? String(params[0].value[0]) : '');
                      const lines = [header];
                      let predVal: number | null = null;
                      let obsVal: number | null = null;
                      for (const item of params) {
                        const raw = Array.isArray(item.value) ? item.value[1] : item.value;
                        const num = typeof raw === 'number' && Number.isFinite(raw) ? raw : null;
                        if (item.seriesName === t.archive.predictedSeries) predVal = num;
                        if (item.seriesName === t.archive.observedSeries) obsVal = num;
                        lines.push(`${item.seriesName}: ${num !== null ? `${num.toFixed(2)} ${unit}` : '—'}`);
                      }
                      if (predVal !== null && obsVal !== null) {
                        const diff = predVal - obsVal;
                        const errLabel = lang === 'de' ? 'Fehler' : 'Error';
                        lines.push(`${errLabel}: ${diff >= 0 ? '+' : ''}${diff.toFixed(2)} ${unit}`);
                      }
                      return lines.join('<br/>');
                    },
                  },
                  legend: { data: [t.archive.predictedSeries, t.archive.observedSeries] },
                  grid: { left: 60, right: 24, top: 38, bottom: 68 },
                  dataZoom: startValue
                    ? [{ type: 'inside', startValue }, { type: 'slider', bottom: 8, startValue }]
                    : [{ type: 'inside' }, { type: 'slider', bottom: 8 }],
                  xAxis: { type: 'time', name: t.chart.timeAxis, nameLocation: 'middle', nameGap: 28 },
                  yAxis: { type: 'value', name: unit },
                  series: [
                    { name: t.archive.predictedSeries, type: 'line', showSymbol: true, symbol: 'circle', symbolSize: 3, lineStyle: { color: '#ea580c', type: 'dashed', width: 2 }, itemStyle: { color: '#ea580c' }, data: predictedData },
                    { name: t.archive.observedSeries, type: 'line', showSymbol: true, symbol: 'circle', symbolSize: 4, lineStyle: { color: '#0f172a', type: 'solid', width: 2.2 }, itemStyle: { color: '#0f172a' }, data: observedData },
                  ],
                };
                return <div key={key}>
                  <h3>{t.archive.targets[key]} ({unit})</h3>
                  {key === 'exchange_ct_kwh' && archiveSummary.exchange_price_mode === 'last_estimated' && (
                    <p data-testid="exchange-last-estimated-note">{t.archive.exchangeLastEstimatedNote}</p>
                  )}
                  <ReactECharts data-testid={`archive-chart-${key}`} option={chartOpt} style={{ height: 290, width: '100%' }} />
                </div>;
              })}
            </div>
          </section>}
          <section aria-label={t.archive.targetSectionLabel}>
            <h2>{t.archive.targetSectionHeading}</h2>
            <p>{t.archive.co2NoteBefore}<strong>{t.archive.co2NoteStrong}</strong>{t.archive.co2NoteAfter}</p>
            <div style={{ overflowX: 'auto' }}>
              <table aria-label={t.archive.targetSectionLabel}>
                <thead>
                  <tr><th>{t.archive.targetCol}</th><th>{t.archive.unitCol}</th><th>{t.archive.countCol}</th><th>MAE</th><th>Bias</th></tr>
                </thead>
                <tbody>
                  {archiveTargets.map(([key, unit]) => {
                    const m = archiveSummary.target_metrics?.[key];
                    return <tr key={key}>
                      <td>{t.archive.targets[key]}</td>
                      <td>{unit}</td>
                      <td>{m ? m.count : 0}</td>
                      <td>{m && m.mae !== null ? m.mae.toFixed(2) : '—'}</td>
                      <td>{m && m.bias !== null ? `${m.bias >= 0 ? '+' : ''}${m.bias.toFixed(2)}` : '—'}</td>
                    </tr>;
                  })}
                </tbody>
              </table>
            </div>
          </section>
          <section aria-label={t.archive.capturesLabel}>
            <h2>{t.archive.capturesHeading}</h2>
            {archiveSummary.captures.length === 0 ? <p>{t.archive.noCaptures}</p> : <details>
              <summary>{t.archive.capturesToggle} ({archiveSummary.captures.length})</summary>
              <div style={{ overflowX: 'auto' }}>
              <table>
                <thead>
                  <tr><th>{t.archive.cols.captureId}</th><th>{t.archive.cols.issued}</th><th>{t.archive.cols.delivery}</th><th>{t.archive.cols.status}</th><th>{t.archive.cols.readiness}</th><th>{t.archive.cols.forecast}</th><th>{t.archive.cols.observed}</th><th>{t.archive.cols.error}</th></tr>
                </thead>
                <tbody>
                  {archiveSummary.captures.map(item => <tr key={item.capture_id}>
                    <td>{item.capture_id}</td>
                    <td>{item.issue_time ?? '—'}</td>
                    <td>{item.delivery_start ?? '—'} – {item.delivery_end ?? '—'}</td>
                    <td>{item.finality_status}</td>
                    <td>{item.readiness_status ?? '—'}</td>
                    <td>{item.baseline_solar_mw !== null ? item.baseline_solar_mw.toFixed(2) : '—'}</td>
                    <td>{item.observed_solar_mw !== null ? item.observed_solar_mw.toFixed(2) : '—'}</td>
                    <td>{item.error_mw !== null ? `${item.error_mw >= 0 ? '+' : ''}${item.error_mw.toFixed(2)}` : '—'}</td>
                  </tr>)}
                </tbody>
              </table>
              </div>
            </details>}
          </section>
        </>}
      </article>
    </main>;
  }
  const resolvedError = error === 'forecast_unavailable' ? t.forecastUnavailable : error === 'incomplete_forecast' ? t.incompleteForecast : error;
  if (resolvedError) return <main>{demoBanner}<nav>{langToggle}</nav><h1>{t.mainTitle}</h1><p role="alert">{resolvedError}</p></main>;
  if (!forecast) return <main>{demoBanner}<nav>{langToggle}</nav><h1>{t.mainTitle}</h1><p>{t.loadingForecast}</p></main>;
  return <main>
    {demoBanner}
    <nav><button onClick={() => setPage('help')}>{t.nav.help}</button><button onClick={openArchive}>{t.nav.archive}</button><a href="/api-docs.html">{t.nav.apiDocs}</a>{langToggle}</nav>
    <header><h1>{t.mainTitle}</h1><p>{t.subtitlePrefix} · {forecast.data_mode}</p>{forecast.source_limitations && <ul aria-label={t.sourceLimitationsLabel}>{forecast.source_limitations.map(limitation => <li key={limitation}>{limitation}</li>)}</ul>}</header>
    <section aria-label={t.recommendedWindowsLabel}><h2>{t.recommendedWindowsHeading}</h2>{forecast.recommended_windows.length ? forecast.recommended_windows.map(window => <p key={window.start}>{window.start} – {window.end}</p>) : <p>{t.noRecommendedWindows}</p>}</section>
    <ReactECharts option={option} style={{ height: '650px', width: '100%' }} onEvents={{ click: (event: { dataIndex: number }) => setSelected(event.dataIndex) }} />
    <section className="inspection"><h2>{t.exactInterval}</h2><label>{t.interval} <select value={selected} onChange={event => setSelected(Number(event.target.value))}>{forecast.exchange_ct_kwh.map((point, index) => <option value={index} key={point.ts}>{point.ts}</option>)}</select></label>
      <dl>{seriesNames.map(name => <div key={name}><dt>{labels[name]}</dt><dd data-testid={`value-${name}`}>{forecast[name][selected].value} ({forecast[name][selected].origin})</dd></div>)}</dl>
      {forecast.retail_ct_kwh[selected].components && <p data-testid="retail-components">{t.retail.netEnergy} {forecast.retail_ct_kwh[selected].components!.net_energy_ct_kwh} + {t.retail.fixedNet} {forecast.retail_ct_kwh[selected].components!.fixed_net_ct_kwh}; {t.retail.vat} {forecast.retail_ct_kwh[selected].components!.vat_ct_kwh} ({forecast.retail_ct_kwh[selected].components!.vat_rate * 100}%); {t.retail.gross} {Number(forecast.retail_ct_kwh[selected].components!.gross_retail_ct_kwh.toFixed(6))} ct/kWh.</p>}
    </section>
  </main>;
}
