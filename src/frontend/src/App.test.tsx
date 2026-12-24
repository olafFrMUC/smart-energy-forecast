import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import App from './App';
import { Forecast, seriesNames } from './types';
import apiDocs from '../public/api-docs.html?raw';
import nginxConfig from '../nginx.conf?raw';

let chartOption: any;
let chartOptions: any[] = [];
vi.mock('echarts-for-react', () => ({ default: ({ option, ...rest }: any) => { chartOption = option; chartOptions.push(option); return <div data-testid={rest['data-testid'] ?? 'weekly-chart'} />; } }));

const stamp = (index: number) => new Date(Date.UTC(2026, 0, 1, 0, 15 * (index + 1))).toISOString();
const points = (offset = 0) => Array.from({ length: 672 }, (_, index) => ({ ts: stamp(index), value: index + offset, origin: 'derived' as const }));
const retailComponents = (exchange: number) => ({ exchange_ct_kwh: exchange, supplier_procurement_net_ct_kwh: 8, grid_net_ct_kwh: 7, concession_net_ct_kwh: 2, electricity_tax_net_ct_kwh: 2, stromnev_net_ct_kwh: 1, offshore_net_ct_kwh: 1, kwkg_net_ct_kwh: 1, other_taxes_net_ct_kwh: 1, other_levies_net_ct_kwh: 0, net_energy_ct_kwh: exchange + 8, fixed_net_ct_kwh: 15, net_subtotal_ct_kwh: exchange + 23, vat_rate: 0.19, vat_ct_kwh: (exchange + 23) * 0.19, gross_retail_ct_kwh: (exchange + 23) * 1.19 });
const bundle: Forecast = { issued_at: '2026-01-01T00:00:00Z', interval_seconds: 900, horizon_hours: 168, model_version: 'fixture-v1', data_mode: 'fixture_derived_not_live', exchange_ct_kwh: points(), retail_ct_kwh: points(34).map(point => ({ ...point, components: retailComponents(point.value - 34) })), co2_g_kwh: points(300), wind_mw: points(1000), solar_mw: points(500), biomass_mw: points(100), hydro_mw: points(50), load_mw: points(50000), residual_load_mw: points(48350).map(point => ({ ...point, value: point.value - 4 * (point.value - 48350) })), recommended_windows: [{ start: stamp(1), end: stamp(5), label: 'recommendation_only' }], night_intervals: [{ start: '2025-12-31T16:00:00Z', end: '2026-01-01T07:00:00Z', label: 'munich_night' }] };

beforeEach(() => { chartOptions = []; vi.restoreAllMocks(); vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => bundle })); });
afterEach(cleanup);


describe('TC-013 weekly exploration', () => {
  it('links the standalone API documentation from the main navigation', async () => {
    render(<App />);
    await screen.findByTestId('weekly-chart');
    expect(screen.getByRole('link', { name: 'API Docs' })).toHaveAttribute('href', '/api-docs.html');
    expect(apiDocs).toContain('<html lang="en">');
    expect(apiDocs).toContain('<a href="/">Back to forecast</a>');
    expect(apiDocs).toContain('<a href="/">Zurück zur Prognose</a>');
  });

  it('documents actual API contracts and proxies OpenAPI routes', () => {
    const document = new DOMParser().parseFromString(apiDocs, 'text/html');
    const text = (document.body.textContent ?? '').replace(/\s+/g, ' ');
    expect(apiDocs).not.toMatch(/<\/([a-z][a-z0-9]*)>\s*<\/\1>/i);
    expect(apiDocs).not.toContain('<</code>');
    for (const content of [
      'GET /health', 'GET /api/v1/forecast', 'GET /api/v1/external/forecast',
      'X-API-Key', 'exchange_ct_kwh', 'retail_ct_kwh', 'co2_g_kwh',
      'invalid_api_key', 'external_access_disabled', 'forecast_not_found',
      'invalid_interval', 'abuse_limit', 'forecast_unavailable',
      'standardmäßig 60 Aufrufe pro gleitendem 60-Sekunden-Fenster',
      'stale_last_good', 'Electricity Maps ist nicht angebunden',
      '<IHR_API_SCHLUESSEL>',
    ]) expect(text).toContain(content);
    expect(document.querySelectorAll('a[href="/docs"]').length).toBeGreaterThan(0);
    expect(document.querySelectorAll('a[href="/openapi.json"]').length).toBeGreaterThan(0);
    expect(nginxConfig).toMatch(/location = \/health\s*{\s*proxy_pass http:\/\/backend:8000;/);
    expect(nginxConfig).toMatch(/location = \/docs\s*{\s*proxy_pass http:\/\/backend:8000\/openapi;/);
    expect(nginxConfig).toMatch(/location = \/openapi\.json\s*{\s*proxy_pass http:\/\/backend:8000;/);
  });

  it('renders every series, all 672 values and recommendation-only windows', async () => {
    render(<App />);
    await screen.findByTestId('weekly-chart');
    expect(chartOption.series.map((series: any) => series.name)).toEqual(['Exchange ct/kWh', 'Retail ct/kWh', 'CO₂ g/kWh', 'Price uncertainty band', 'Residual load (MW)', 'Biomass MW', 'Run-of-river MW', 'Wind MW', 'Solar MW', 'Load (MW)']);
    chartOption.series.forEach((series: any) => expect(series.data).toHaveLength(672));
    expect(chartOption).not.toHaveProperty('markArea');
    expect(chartOption.series[1].markArea.data.slice(1)).toEqual([[{ xAxis: stamp(1) }, { xAxis: stamp(5) }]]);
    expect(screen.getByText(/Recommendation-only windows/)).toBeInTheDocument();
    expect(screen.getByText(/fixture_derived_not_live/)).toBeInTheDocument();
  });

  it('shows the actual live weather/market and derived CO2 source limitations', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => ({ ...bundle, data_mode: 'live_weather_market_derived_co2', source_limitations: ['CO2 is internally estimated; no Electricity Maps claim.'] }) }));
    render(<App />);
    await screen.findByText(/live_weather_market_derived_co2/);
    expect(screen.getByLabelText('Source limitations')).toHaveTextContent('no Electricity Maps claim');
  });

  it('opens and reads German help and returns to the forecast', async () => {
    render(<App />);
    await screen.findByTestId('weekly-chart');
    fireEvent.click(screen.getByRole('button', { name: 'Help' }));
    expect(screen.getByRole('heading', { name: 'Weekly Forecast Help' })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Deutsch' }));
    expect(screen.getByRole('heading', { name: 'Hilfe zur Wochenprognose' })).toBeInTheDocument();
    expect(screen.getByText(/672 Intervallen/)).toBeInTheDocument();
    for (const heading of ['Bedienung', 'Funktionsweise und Architektur', 'Datenquellen', 'CO₂-Transparenz', 'Speicher- und Handelsszenarien', 'Optionaler Kalibrierungs-Scheduler', 'Limitierungen']) {
      expect(screen.getByRole('heading', { name: heading })).toBeInTheDocument();
    }
    expect(screen.getByText(/wind_onshore_roh = Σ_Land/)).toBeInTheDocument();
    expect(screen.getByText(/exchange = max/)).toBeInTheDocument();
    expect(screen.getAllByText(/kein neuronales Netz/).length).toBeGreaterThan(0);
    expect(screen.getByText(/LiveForecastRuntime ruft WeeklyForecaster.generate direkt auf/)).toBeInTheDocument();
    expect(screen.getByText(/fünf gewichtete Landregionen/)).toBeInTheDocument();
    expect(screen.getAllByText(/Planungsobergrenzen/).length).toBeGreaterThan(0);
    expect(screen.getByText(/90 Tage existieren nur in sample_weights/)).toBeInTheDocument();
    expect(screen.getAllByText(/Residuallast = Last/).length).toBeGreaterThan(0);
    expect(screen.getByText(/sechs konfigurierbare Regionen/)).toBeInTheDocument();
    expect(screen.getByText(/ecmwf_ifs025/)).toBeInTheDocument();
    expect(screen.getByText(/SEF_OPEN_METEO_MODEL/)).toBeInTheDocument();
    expect(screen.getByText(/best_match/)).toBeInTheDocument();
    expect(screen.getAllByText(/späteren Holdout/).length).toBeGreaterThan(0);
    expect(screen.getByText(/renewable_analysis/)).toBeInTheDocument();
    expect(screen.getByText(/empirische Residuenquantile/)).toBeInTheDocument();
    expect(screen.getByText(/Kernenergie zählt nicht/)).toBeInTheDocument();
    expect(screen.getByText(/konfigurierbare Faktoren für Kohle/)).toBeInTheDocument();
    expect(screen.getByText(/Netz-\/Abgaben-\/Steuerbestandteile netto/)).toBeInTheDocument();
    expect(screen.getAllByText(/Residual-Merit-Order-Stack/).length).toBeGreaterThan(0);
    expect(screen.getByText(/3-Regime-Ridge-Modell/)).toBeInTheDocument();
    expect(screen.getByText(/ohne 7-Tage-Preisanker/)).toBeInTheDocument();
    expect(screen.getByText(/2.000 Anbieter/)).toBeInTheDocument();
    expect(screen.getByText(/13.856/)).toBeInTheDocument();
    expect(screen.getByText(/63.27 EUR netto/)).toBeInTheDocument();
    expect(screen.getByText(/kein universeller Tarif/)).toBeInTheDocument();
    expect(screen.getAllByText(/Bias-Anker/).length).toBeGreaterThan(0);
    expect(screen.getByText(/Negative Preise und negative empirische Quantile/)).toBeInTheDocument();
    expect(screen.getByText(/zusammenhängenden 15-Minuten-Intervallen/)).toBeInTheDocument();
    expect(screen.getByText(/keinen künstlichen Mindestwert/)).toBeInTheDocument();
    expect(screen.getByText(/Speicherszenarien sind getrennt/)).toBeInTheDocument();
    expect(screen.getByText(/Speicherstandard: none/)).toBeInTheDocument();
    expect(screen.getByText(/Handelsstandard: none mit F = 0 MW/)).toBeInTheDocument();
    expect(screen.getByText(/dt = 0,25 h/)).toBeInTheDocument();
    expect(screen.getByText(/Anfangsladung kann einen Horizonteffekt/)).toBeInTheDocument();
    expect(screen.getByText(/R_szenario = R_nach_Speicher - F/)).toBeInTheDocument();
    expect(screen.getByText(/F × aktueller_Importfaktor/)).toBeInTheDocument();
    expect(screen.getByText(/keinen öffentlichen Szenario-Endpunkt/)).toBeInTheDocument();
    expect(screen.getByText(/kein tatsächlicher zukünftiger cbpf-Wert/)).toBeInTheDocument();
    expect(screen.getByText(/nationale cbpf-Aggregate beeinflussen aktuell nur CO₂/)).toBeInTheDocument();
    expect(screen.getByText(/-0.634511 ct\/kWh/)).toBeInTheDocument();
    expect(screen.getByText(/-4.131557 g\/kWh/)).toBeInTheDocument();
    expect(screen.getByText(/\+0.099094 ct\/kWh/)).toBeInTheDocument();
    expect(screen.getByText(/-0.717573 g\/kWh/)).toBeInTheDocument();
    expect(screen.getByText(/kein Prozentsatz realer Einsparungen/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Szenario-Nachweis' })).toHaveAttribute('href', 'https://github.com/your-github-user/smart-energy-forecast/blob/main/research/2026-11-08-storage-trade-sensitivity.md');
    fireEvent.click(screen.getByRole('button', { name: 'Zurück zur Prognose' }));
    expect(screen.getByTestId('weekly-chart')).toBeInTheDocument();
  });

  it('explains current renewable calibration and fixed-capacity limits truthfully', async () => {
    render(<App />);
    await screen.findByTestId('weekly-chart');
    fireEvent.click(screen.getByRole('button', { name: 'Help' }));
    expect(screen.getByRole('heading', { name: 'Weekly Forecast Help' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'English' })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByRole('button', { name: 'Deutsch' })).toHaveAttribute('aria-pressed', 'false');
    expect(screen.getByText(/allsky_shifted_v2/)).toBeInTheDocument();
    expect(screen.getByText(/tanh_sat_v1/)).toBeInTheDocument();
    expect(screen.getAllByText(/t \+ 30 min/).length).toBeGreaterThan(0);
    expect(screen.getByText(/production integration remains NO-GO/i)).toBeInTheDocument();
    expect(screen.getByText(/ecmwf_ifs025/)).toBeInTheDocument();
    expect(screen.getByText(/SEF_OPEN_METEO_MODEL/)).toBeInTheDocument();
    expect(screen.getByText(/best_match/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Deutsch' }));
    expect(screen.getAllByText(/kein neuronales Netz/).length).toBeGreaterThan(0);
    expect(screen.getByText(/solar_MW = capacity_mw \/ 1000/)).toBeInTheDocument();
    expect(screen.getByText(/allsky_shifted_v2/)).toBeInTheDocument();
    expect(screen.getByText(/tanh_sat_v1/)).toBeInTheDocument();
    expect(screen.getAllByText(/t \+ 30 min/).length).toBeGreaterThan(0);
    expect(screen.getByText(/keinen 15-Minuten-Energiefaktor/)).toBeInTheDocument();
    expect(screen.getByText(/Open-Meteo-Strahlungsprognosen/)).toBeInTheDocument();
    expect(screen.getByText(/chronologisch 70 % Training und 30 % späteren Holdout/)).toBeInTheDocument();
    expect(screen.getByText(/robuste Median-Kalibrierung/)).toBeInTheDocument();
    expect(screen.getByText(/Der Guard entscheidet getrennt für Wind-onshore, Wind-offshore und Solar/)).toBeInTheDocument();
    expect(screen.getByText(/höchstens so hoch wie beim Vorgänger/)).toBeInTheDocument();
    expect(screen.getByText(/mittelt keine Modelle/)).toBeInTheDocument();
    expect(screen.getByText(/Persistierte aktive Modelle überstehen einen Neustart/)).toBeInTheDocument();
    expect(screen.getByText(/capacity_mw selbst bleibt fest/)).toBeInTheDocument();
    expect(screen.getByText(/BKL-030 ist abgeschlossen/)).toBeInTheDocument();
    expect(screen.getByText(/latest-revised/)).toBeInTheDocument();
    expect(screen.getByText(/Solar-DC und Solar-AC sind getrennte Alternativen/)).toBeInTheDocument();
    expect(screen.getByText(/Produktionsintegration bleibt NO-GO/)).toBeInTheDocument();
    expect(screen.getByText(/kein LLM und Standard ist DISABLED/)).toBeInTheDocument();
    expect(screen.getByText(/Run-Ledger mit SHA256-Inputhash/)).toBeInTheDocument();
    expect(screen.getByText(/nur einen schreibenden Worker/)).toBeInTheDocument();
    expect(screen.getByText(/01:00 Uhr Europe\/Berlin/)).toBeInTheDocument();
    expect(screen.getByText(/nicht per Bulk-Backfill/)).toBeInTheDocument();
    expect(screen.getByText(/Scheduler garantiert kein Lernen/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Scheduler-Architektur' })).toHaveAttribute('href', 'https://github.com/your-github-user/smart-energy-forecast/blob/main/research/2026-11-08-recurring-recalibration-architecture.md');
    expect(screen.getByRole('link', { name: 'Kapazitätsauswertung' })).toHaveAttribute('href', 'https://github.com/your-github-user/smart-energy-forecast/blob/main/research/2026-11-08-capacity-snapshot-evaluation.md');
  });

  it('labels UTC and assigns price, CO2 and generation to three unit-correct axes', async () => {
    const exchange = bundle.exchange_ct_kwh.map((point, index) => ({ ...point, origin: (index === 1 ? 'estimated' : 'source_copy') as 'estimated' | 'source_copy' }));
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => ({ ...bundle, exchange_ct_kwh: exchange }) }));
    render(<App />);
    await screen.findByTestId('weekly-chart');
    expect(chartOption.xAxis.map((axis: any) => axis.name)).toEqual(['Time (UTC)', 'Time (UTC)']);
    expect(chartOption.yAxis.map((axis: any) => axis.name)).toEqual(['Price (ct/kWh)', 'CO₂ (g/kWh)', 'Generation (MW)']);
    expect(chartOption.series.map((series: any) => series.yAxisIndex)).toEqual([0, 0, 1, 0, 2, 2, 2, 2, 2, 2]);
    expect(chartOption.series[1].markArea.data).toHaveLength(2);
    expect(chartOption.series[0].markLine.data).toEqual([
      { xAxis: bundle.issued_at, label: { formatter: 'Now' } },
      { xAxis: stamp(1), label: { formatter: 'Estimated from' } },
    ]);
    expect(chartOption.series[0].data[0]).toEqual([stamp(0), 0]);
    expect(exchange[0].origin).toBe('source_copy');
  });

  it('selects an exact interval and displays its unchanged underlying values', async () => {
    render(<App />);
    await screen.findByTestId('weekly-chart');
    fireEvent.change(screen.getByLabelText('Interval'), { target: { value: '17' } });
    expect(screen.getByTestId('value-exchange_ct_kwh')).toHaveTextContent('17 (derived)');
    expect(screen.getByTestId('value-retail_ct_kwh')).toHaveTextContent('51 (derived)');
    expect(screen.getByTestId('value-co2_g_kwh')).toHaveTextContent('317 (derived)');
    expect(screen.getByTestId('value-wind_mw')).toHaveTextContent('1017 (derived)');
    expect(screen.getByTestId('value-solar_mw')).toHaveTextContent('517 (derived)');
        expect(screen.getByTestId('value-biomass_mw')).toHaveTextContent('117 (derived)');
        expect(screen.getByTestId('value-hydro_mw')).toHaveTextContent('67 (derived)');
        expect(screen.getByTestId('value-load_mw')).toHaveTextContent('50017 (derived)');
        expect(screen.getByTestId('value-residual_load_mw')).toHaveTextContent('48299 (derived)');
  });

  it('shows visible net, fixed, VAT and gross retail components for BEH-016', async () => {
    render(<App />);
    await screen.findByTestId('weekly-chart');
    fireEvent.change(screen.getByLabelText('Interval'), { target: { value: '17' } });
    expect(screen.getByTestId('retail-components')).toHaveTextContent('Net energy 25 + fixed net 15');
    expect(screen.getByTestId('retail-components')).toHaveTextContent('VAT 7.6 (19%)');
    expect(screen.getByTestId('retail-components')).toHaveTextContent('Gross 47.6 ct/kWh');
  });

  it('links both grids, zoom and cursor and shades explicit Munich night intervals', async () => {
    render(<App />);
    await screen.findByTestId('weekly-chart');
    expect(chartOption.grid).toHaveLength(2);
    expect(chartOption.axisPointer.link).toEqual([{ xAxisIndex: 'all' }]);
    expect(chartOption.dataZoom.every((zoom: any) => zoom.xAxisIndex.join() === '0,1')).toBe(true);
    expect(chartOption.series[4].stack).toBe('energy');
    expect(chartOption.series.slice(4, 9).map((series: any) => series.name)).toEqual(['Residual load (MW)', 'Biomass MW', 'Run-of-river MW', 'Wind MW', 'Solar MW']);
    for (const [index, color] of [[6, '#1d4ed8'], [7, '#7dd3fc']] as const) {
      expect(chartOption.series[index].lineStyle.color).toBe(color);
      expect(chartOption.series[index].itemStyle.color).toBe(color);
      expect(chartOption.series[index].areaStyle.color).toBe(color);
    }
    expect(chartOption.series[9].stack).toBeUndefined();
    expect(chartOption.series[1].markArea.data[0]).toEqual([{ xAxis: '2025-12-31T16:00:00Z', itemStyle: { color: '#d1d5db', opacity: 0.35 } }, { xAxis: '2026-01-01T07:00:00Z' }]);
    expect(chartOption.series[4].markArea.data).toHaveLength(1);
    expect(bundle.residual_load_mw[17].value + bundle.biomass_mw[17].value + bundle.hydro_mw[17].value + bundle.wind_mw[17].value + bundle.solar_mw[17].value).toBe(bundle.load_mw[17].value);
  });

  it('stacks mixed-sign energy algebraically and preserves load identity', async () => {
    const mixed = structuredClone(bundle);
    mixed.residual_load_mw[17].value = -100;
    mixed.load_mw[17].value = -100 + mixed.biomass_mw[17].value + mixed.hydro_mw[17].value + mixed.wind_mw[17].value + mixed.solar_mw[17].value;
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => mixed }));
    render(<App />);
    await screen.findByTestId('weekly-chart');
    expect(chartOption.series.slice(4, 9).every((series: any) => series.stackStrategy === 'all')).toBe(true);
    expect(chartOption.series[4].data[17][1]).toBe(-100);
    expect(mixed.residual_load_mw[17].value + mixed.biomass_mw[17].value + mixed.hydro_mw[17].value + mixed.wind_mw[17].value + mixed.solar_mw[17].value).toBe(mixed.load_mw[17].value);
  });

  it('omits night shading when solar times are absent', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => ({ ...bundle, night_intervals: [] }) }));
    render(<App />);
    await screen.findByTestId('weekly-chart');
    expect(chartOption.series[4].markArea.data).toEqual([]);
    expect(chartOption.series[1].markArea.data).toHaveLength(1);
  });

  it('shows an empty recommendation list without rejecting a complete forecast', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => ({ ...bundle, recommended_windows: [] }) }));
    render(<App />);
    await screen.findByText('No recommended windows');
    expect(screen.getByTestId('weekly-chart')).toBeInTheDocument();
  });

  it('rejects an incomplete required series instead of presenting it as complete', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => ({ ...bundle, solar_mw: bundle.solar_mw.slice(1) }) }));
    render(<App />);
    await screen.findByRole('alert');
    expect(screen.getByRole('alert')).toHaveTextContent('Incomplete forecast');
    expect(screen.queryByTestId('weekly-chart')).not.toBeInTheDocument();
  });

  it('opens prospective archive & live-accuracy page, renders German summary cards and table, and returns to forecast', async () => {
    const archiveSummary = {
      available: true,
      total_captures: 2,
      pending_count: 1,
      final_count: 1,
      final_metrics: { count: 1, mae_mw: 50.0, bias_mw: 50.0 },
      captures: [
        {
          capture_id: 'cap-111111111111111111111111',
          schema_version: 'prospective-feed-in-archive-v2',
          target: 'solar',
          issue_time: '2026-11-14T10:00:00+00:00',
          delivery_start: '2026-11-14T11:00:00+00:00',
          delivery_end: '2026-11-14T11:15:00+00:00',
          collected_at: '2026-11-14T10:05:00+00:00',
          finality_status: 'PENDING',
          readiness_status: 'NOT_READY',
          baseline_solar_mw: 1200.0,
          observed_solar_mw: null,
          error_mw: null,
          abs_error_mw: null,
        },
        {
          capture_id: 'cap-222222222222222222222222',
          schema_version: 'prospective-feed-in-archive-v2',
          target: 'solar',
          issue_time: '2026-11-14T10:00:00+00:00',
          delivery_start: '2026-11-14T10:45:00+00:00',
          delivery_end: '2026-11-14T11:00:00+00:00',
          collected_at: '2026-11-14T10:05:00+00:00',
          finality_status: 'FINAL',
          readiness_status: 'ELIGIBLE',
          baseline_solar_mw: 850.5,
          observed_solar_mw: 800.5,
          error_mw: 50.0,
          abs_error_mw: 50.0,
        },
      ],
    };
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes('/api/v1/prospective-archive/summary')) {
        return { ok: true, json: async () => archiveSummary };
      }
      return { ok: true, json: async () => bundle };
    });
    vi.stubGlobal('fetch', fetchMock);

    render(<App />);
    await screen.findByTestId('weekly-chart');

    fireEvent.click(screen.getByRole('button', { name: 'Archive & Accuracy' }));
    await screen.findByRole('heading', { name: 'Prospective Archive & Live Accuracy' });
    expect(fetchMock).toHaveBeenCalledWith('/api/v1/prospective-archive/summary');

    expect(screen.getByTestId('archive-card-total')).toHaveTextContent('Total');
    expect(screen.getByTestId('archive-card-total')).toHaveTextContent('2');
    expect(screen.getByTestId('archive-card-pending')).toHaveTextContent('PENDING');
    expect(screen.getByTestId('archive-card-pending')).toHaveTextContent('1');
    expect(screen.getByTestId('archive-card-final')).toHaveTextContent('FINAL');
    expect(screen.getByTestId('archive-card-final')).toHaveTextContent('1');
    expect(screen.getByTestId('archive-card-mae')).toHaveTextContent('MAE');
    expect(screen.getByTestId('archive-card-mae')).toHaveTextContent('50.00 MW');
    expect(screen.getByTestId('archive-card-bias')).toHaveTextContent('Bias');
    expect(screen.getByTestId('archive-card-bias')).toHaveTextContent('+50.00 MW');

    expect(screen.getByText(/24 hours/)).toBeInTheDocument();
    const tables = screen.getAllByRole('table');
    const table = tables[tables.length - 1];
    expect(table).toHaveTextContent('cap-111111111111111111111111');
    expect(table).toHaveTextContent('cap-222222222222222222222222');
    expect(table).toHaveTextContent('850.50');
    expect(table).toHaveTextContent('800.50');

    fireEvent.click(screen.getByRole('button', { name: 'Back to forecast' }));
    expect(screen.getByTestId('weekly-chart')).toBeInTheDocument();
  });

  it('renders multi-target accuracy table and honest CO2-proxy disclaimer on archive page', async () => {
    const archiveSummary = {
      available: true,
      total_captures: 1,
      pending_count: 0,
      final_count: 1,
      final_metrics: { count: 1, mae_mw: 50.0, bias_mw: 50.0 },
      target_metrics: {
        solar_mw: { count: 1, mae: 50.0, bias: 50.0 },
        wind_mw: { count: 1, mae: 500.0, bias: -500.0 },
        biomass_mw: { count: 1, mae: 100.0, bias: 100.0 },
        hydro_mw: { count: 1, mae: 50.0, bias: 50.0 },
        load_mw: { count: 1, mae: 1000.0, bias: -1000.0 },
        residual_load_mw: { count: 1, mae: 700.0, bias: -700.0 },
        exchange_ct_kwh: { count: 1, mae: 1.5, bias: -1.5 },
        co2_g_kwh: { count: 1, mae: 20.0, bias: -20.0 },
      },
      captures: [],
    };
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      if (String(input).includes('/api/v1/prospective-archive/summary')) {
        return { ok: true, json: async () => archiveSummary };
      }
      return { ok: true, json: async () => bundle };
    });
    vi.stubGlobal('fetch', fetchMock);

    render(<App />);
    await screen.findByTestId('weekly-chart');
    fireEvent.click(screen.getByRole('button', { name: 'Archive & Accuracy' }));
    const targetTable = await screen.findByRole('table', { name: /Accuracy by target/i });
    expect(targetTable).toHaveTextContent('Solar');
    expect(targetTable).toHaveTextContent('Wind');
    expect(targetTable).toHaveTextContent('Biomass');
    expect(targetTable).toHaveTextContent('Run-of-river');
    expect(targetTable).toHaveTextContent('Load');
    expect(targetTable).toHaveTextContent('Residual load');
    expect(targetTable).toHaveTextContent('Exchange price');
    expect(targetTable).toHaveTextContent('ct/kWh');
    expect(targetTable).toHaveTextContent('CO₂ mix proxy');
    expect(targetTable).toHaveTextContent('g/kWh');
    expect(targetTable).toHaveTextContent('1.50');
    expect(screen.getByText(/not a measured grid intensity/i)).toBeInTheDocument();
  });

  it('displays FINAL period, 8 target comparison charts, and collapsible captures table on archive page in EN and DE', async () => {
    const targetKeys = ['solar_mw', 'wind_mw', 'biomass_mw', 'hydro_mw', 'load_mw', 'residual_load_mw', 'exchange_ct_kwh', 'co2_g_kwh'];
    const target_series = Object.fromEntries(
      targetKeys.map(key => [
        key,
        [
          { ts: '2026-11-14T10:00:00+00:00', predicted: 100, observed: 95, finality_status: 'FINAL' },
          { ts: '2026-11-15T11:00:00+00:00', predicted: 120, observed: null, finality_status: 'PENDING' },
        ],
      ]),
    );
    const archiveSummary = {
      available: true,
      total_captures: 2,
      pending_count: 1,
      final_count: 1,
      period_start: '2026-11-14T10:00:00+00:00',
      period_end: '2026-11-14T10:00:00+00:00',
      final_metrics: { count: 1, mae_mw: 5.0, bias_mw: 5.0 },
      target_series,
      captures: [
        {
          capture_id: 'cap-111111111111111111111111',
          schema_version: 'prospective-feed-in-archive-v2',
          target: 'solar',
          issue_time: '2026-11-14T09:00:00+00:00',
          delivery_start: '2026-11-14T10:00:00+00:00',
          delivery_end: '2026-11-14T10:15:00+00:00',
          collected_at: '2026-11-14T09:05:00+00:00',
          finality_status: 'FINAL',
          readiness_status: 'ELIGIBLE',
          baseline_solar_mw: 100.0,
          observed_solar_mw: 95.0,
          error_mw: 5.0,
          abs_error_mw: 5.0,
        },
      ],
    };
    vi.stubGlobal('fetch', vi.fn(async (input: RequestInfo | URL) => {
      if (String(input).includes('/api/v1/prospective-archive/summary')) {
        return { ok: true, json: async () => archiveSummary };
      }
      return { ok: true, json: async () => bundle };
    }));

    render(<App />);
    await screen.findByTestId('weekly-chart');
    chartOptions = [];
    fireEvent.click(screen.getByRole('button', { name: 'Archive & Accuracy' }));
    await screen.findByRole('heading', { name: 'Prospective Archive & Live Accuracy' });

    expect(screen.getByTestId('archive-period-final')).toHaveTextContent('Period (FINAL)');
    expect(screen.getByTestId('archive-period-final')).toHaveTextContent('2026-11-14T10:00:00+00:00');

    const chartsGrid = screen.getByTestId('archive-charts-grid');
    expect(chartsGrid.style.gridTemplateColumns).toBe('1fr');

    for (const key of targetKeys) {
      expect(screen.getByTestId(`archive-chart-${key}`)).toBeInTheDocument();
    }
    const allSeriesNamesEn = chartOptions.flatMap(opt => (opt?.series ?? []).map((s: any) => s.name));
    expect(allSeriesNamesEn).toContain('Predicted');
    expect(allSeriesNamesEn).toContain('Observed');

    const capturesSection = screen.getByRole('region', { name: 'Archive captures' });
    const detailsEl = capturesSection.querySelector('details');
    expect(detailsEl).not.toBeNull();
    expect(detailsEl?.querySelector('summary')).not.toBeNull();

    chartOptions = [];
    fireEvent.click(screen.getByRole('button', { name: 'Deutsch' }));
    expect(screen.getByTestId('archive-period-final')).toHaveTextContent('Zeitraum (FINAL)');
    const allSeriesNamesDe = chartOptions.flatMap(opt => (opt?.series ?? []).map((s: any) => s.name));
    expect(allSeriesNamesDe).toContain('Prognose');
    expect(allSeriesNamesDe).toContain('Ist-Wert');
  });

  it('displays EN/DE note on exchange-price chart when exchange_price_mode is last_estimated', async () => {
    const targetKeys = ['solar_mw', 'wind_mw', 'biomass_mw', 'hydro_mw', 'load_mw', 'residual_load_mw', 'exchange_ct_kwh', 'co2_g_kwh'];
    const target_series = Object.fromEntries(
      targetKeys.map(key => [
        key,
        [{ ts: '2026-11-14T10:00:00+00:00', predicted: 10, observed: 9, finality_status: 'FINAL' }],
      ]),
    );
    const archiveSummary = {
      available: true,
      total_captures: 1,
      pending_count: 0,
      final_count: 1,
      period_start: '2026-11-14T10:00:00+00:00',
      period_end: '2026-11-14T10:00:00+00:00',
      exchange_price_mode: 'last_estimated' as const,
      final_metrics: { count: 1, mae_mw: 1.0, bias_mw: 1.0 },
      target_series,
      captures: [],
    };
    vi.stubGlobal('fetch', vi.fn(async (input: RequestInfo | URL) => {
      if (String(input).includes('/api/v1/prospective-archive/summary')) {
        return { ok: true, json: async () => archiveSummary };
      }
      return { ok: true, json: async () => bundle };
    }));

    render(<App />);
    await screen.findByTestId('weekly-chart');
    fireEvent.click(screen.getByRole('button', { name: 'Archive & Accuracy' }));
    await screen.findByRole('heading', { name: 'Prospective Archive & Live Accuracy' });

    const noteEl = screen.getByTestId('exchange-last-estimated-note');
    expect(noteEl).toHaveTextContent(/last estimated/i);
    expect(noteEl).toHaveTextContent(/Energy-Charts/i);

    fireEvent.click(screen.getByRole('button', { name: 'Deutsch' }));
    expect(screen.getByTestId('exchange-last-estimated-note')).toHaveTextContent(/letzte geschätzte/i);
    expect(screen.getByTestId('exchange-last-estimated-note')).toHaveTextContent(/Energy-Charts/i);
  });

  it('configures archive charts with dataZoom, contrast colors, >6h gap breaks, 14d default window, and error tooltip', async () => {
    const targetKeys = ['solar_mw', 'wind_mw', 'biomass_mw', 'hydro_mw', 'load_mw', 'residual_load_mw', 'exchange_ct_kwh', 'co2_g_kwh'];
    const target_series = Object.fromEntries(
      targetKeys.map(key => [
        key,
        [
          { ts: '2026-11-10T10:00:00+00:00', predicted: 100, observed: 90, finality_status: 'FINAL' },
          { ts: '2026-11-28T12:00:00+00:00', predicted: 200, observed: 195, finality_status: 'FINAL' },
          { ts: '2026-12-02T12:00:00+00:00', predicted: 150, observed: 160, finality_status: 'FINAL' },
          { ts: '2026-12-02T15:00:00+00:00', predicted: 140, observed: 138, finality_status: 'FINAL' },
        ],
      ]),
    );
    const archiveSummary = {
      available: true,
      total_captures: 4,
      pending_count: 0,
      final_count: 4,
      period_start: '2026-11-10T10:00:00+00:00',
      period_end: '2026-12-02T15:00:00+00:00',
      final_metrics: { count: 4, mae_mw: 6.75, bias_mw: 1.75 },
      target_series,
      captures: [],
    };
    vi.stubGlobal('fetch', vi.fn(async (input: RequestInfo | URL) => {
      if (String(input).includes('/api/v1/prospective-archive/summary')) {
        return { ok: true, json: async () => archiveSummary };
      }
      return { ok: true, json: async () => bundle };
    }));

    render(<App />);
    await screen.findByTestId('weekly-chart');
    chartOptions = [];
    fireEvent.click(screen.getByRole('button', { name: 'Archive & Accuracy' }));
    await screen.findByRole('heading', { name: 'Prospective Archive & Live Accuracy' });

    const latestCharts = chartOptions.slice(-8);
    expect(latestCharts).toHaveLength(8);
    const expectedStartMs = Date.parse('2026-12-02T15:00:00+00:00') - 14 * 24 * 3600 * 1000;

    for (const opt of latestCharts) {
      expect(Array.isArray(opt.dataZoom)).toBe(true);
      const inside = opt.dataZoom.find((dz: any) => dz.type === 'inside');
      const slider = opt.dataZoom.find((dz: any) => dz.type === 'slider');
      expect(inside).toBeDefined();
      expect(slider).toBeDefined();
      expect(slider.bottom).toBe(8);
      expect(Date.parse(inside.startValue)).toBe(expectedStartMs);
      expect(Date.parse(slider.startValue)).toBe(expectedStartMs);
      expect(opt.grid.bottom).toBe(68);

      const predicted = opt.series.find((s: any) => s.name === 'Predicted');
      const observed = opt.series.find((s: any) => s.name === 'Observed');
      expect(predicted.lineStyle).toMatchObject({ color: '#ea580c', type: 'dashed', width: 2 });
      expect(predicted.itemStyle).toMatchObject({ color: '#ea580c' });
      expect(predicted.showSymbol).toBe(true);
      expect(predicted.symbolSize).toBe(3);

      expect(observed.lineStyle).toMatchObject({ color: '#0f172a', type: 'solid', width: 2.2 });
      expect(observed.itemStyle).toMatchObject({ color: '#0f172a' });
      expect(observed.showSymbol).toBe(true);
      expect(observed.symbolSize).toBe(4);

      // Two >6h gaps (Nov 10 -> Nov 28, Nov 28 -> Dec 02), one <=6h gap (Dec 02 12:00 -> 15:00)
      const predNulls = predicted.data.filter((d: any) => d[1] === null);
      const obsNulls = observed.data.filter((d: any) => d[1] === null);
      expect(predNulls).toHaveLength(2);
      expect(obsNulls).toHaveLength(2);
      expect(predicted.data).toHaveLength(6);
      expect(observed.data).toHaveLength(6);

      // Tooltip formatter shows timestamp, Predicted, Observed, and Error (Predicted - Observed)
      expect(typeof opt.tooltip.formatter).toBe('function');
      const html = opt.tooltip.formatter([
        { axisValueLabel: '2026-12-02 12:00', seriesName: 'Predicted', value: ['2026-12-02T12:00:00+00:00', 200] },
        { axisValueLabel: '2026-12-02 12:00', seriesName: 'Observed', value: ['2026-12-02T12:00:00+00:00', 195] },
      ]);
      expect(html).toContain('2026-12-02');
      expect(html).toContain('Predicted');
      expect(html).toContain('Observed');
      expect(html).toContain('+5.00');
    }
  });

  it('uses English primary UI, loading state, and toggleable EN/DE help defaulting to English', async () => {
    let resolveFetch!: (value: any) => void;
    vi.stubGlobal('fetch', vi.fn().mockImplementation(() => new Promise(resolve => { resolveFetch = resolve; })));
    render(<App />);
    expect(screen.getByText('Loading forecast…')).toBeInTheDocument();

    resolveFetch({ ok: true, json: async () => bundle });
    await screen.findByTestId('weekly-chart');
    expect(screen.getByRole('button', { name: 'Help' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Archive & Accuracy' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'API Docs' })).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Help' }));
    expect(screen.getByRole('heading', { name: 'Weekly Forecast Help' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'English' })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByRole('button', { name: 'Deutsch' })).toHaveAttribute('aria-pressed', 'false');
    expect(screen.getByText(/allsky_shifted_v2/)).toBeInTheDocument();
    expect(screen.getByText(/3-regime ridge model/i)).toBeInTheDocument();
    expect(screen.getByText(/Q25\/Q75/)).toBeInTheDocument();
    expect(screen.getByText(/Storage default: none/i)).toBeInTheDocument();
    expect(screen.getByText(/scheduler is deterministic, not an LLM, and defaults to DISABLED/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Deutsch' }));
    expect(screen.getByRole('heading', { name: 'Hilfe zur Wochenprognose' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'English' })).toHaveAttribute('aria-pressed', 'false');
    expect(screen.getByRole('button', { name: 'Deutsch' })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByText(/3-Regime-Ridge-Modell/)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'English' }));
    expect(screen.getByRole('heading', { name: 'Weekly Forecast Help' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'English' })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByRole('button', { name: 'Deutsch' })).toHaveAttribute('aria-pressed', 'false');

    fireEvent.click(screen.getByRole('button', { name: 'Back to forecast' }));
    expect(screen.getByTestId('weekly-chart')).toBeInTheDocument();
  });

  it('toggles the entire app between English and German from the global top navigation', async () => {
    const exchange = bundle.exchange_ct_kwh.map((point, index) => ({ ...point, origin: (index === 1 ? 'estimated' : 'source_copy') as 'estimated' | 'source_copy' }));
    const archiveSummary = {
      available: true,
      total_captures: 1,
      pending_count: 0,
      final_count: 1,
      final_metrics: { count: 1, mae_mw: 50.0, bias_mw: 50.0 },
      target_metrics: { solar_mw: { count: 1, mae: 50.0, bias: 50.0 } },
      captures: [],
    };
    vi.stubGlobal('fetch', vi.fn(async (input: RequestInfo | URL) => {
      if (String(input).includes('/api/v1/prospective-archive/summary')) {
        return { ok: true, json: async () => archiveSummary };
      }
      return { ok: true, json: async () => ({ ...bundle, exchange_ct_kwh: exchange }) };
    }));

    render(<App />);
    await screen.findByTestId('weekly-chart');

    expect(screen.getByRole('button', { name: 'English' })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByRole('button', { name: 'Deutsch' })).toHaveAttribute('aria-pressed', 'false');

    fireEvent.click(screen.getByRole('button', { name: 'Deutsch' }));
    expect(screen.getByRole('button', { name: 'English' })).toHaveAttribute('aria-pressed', 'false');
    expect(screen.getByRole('button', { name: 'Deutsch' })).toHaveAttribute('aria-pressed', 'true');

    expect(screen.getByRole('button', { name: 'Hilfe' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Archiv & Genauigkeit' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'API-Doku' })).toBeInTheDocument();
    expect(screen.getByText('Nur-Empfehlungsfenster')).toBeInTheDocument();
    expect(screen.getByText('Exaktes Intervall')).toBeInTheDocument();
    expect(screen.getByTestId('retail-components')).toHaveTextContent('Netto-Energie');
    expect(chartOption.series.map((s: any) => s.name)).toContain('Biomasse MW');
    expect(chartOption.series.map((s: any) => s.name)).toContain('Laufwasser MW');
    expect(chartOption.series.map((s: any) => s.name)).toContain('Last (MW)');
    expect(chartOption.series.map((s: any) => s.name)).toContain('Residuallast (MW)');
    expect(chartOption.series[0].markLine.data).toEqual([
      { xAxis: bundle.issued_at, label: { formatter: 'Jetzt' } },
      { xAxis: stamp(1), label: { formatter: 'Schätzung ab' } },
    ]);

    fireEvent.click(screen.getByRole('button', { name: 'Archiv & Genauigkeit' }));
    await screen.findByRole('heading', { name: 'Prospektives Archiv & Live-Genauigkeit' });
    expect(screen.getByRole('heading', { name: 'Zusammenfassung' })).toBeInTheDocument();
    expect(screen.getByTestId('archive-card-total')).toHaveTextContent('Gesamt');
    expect(screen.getByRole('heading', { name: 'Genauigkeit je Zielgröße (FINAL)' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Erfassungen' })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Zurück zur Prognose' }));
    expect(screen.getByTestId('weekly-chart')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Hilfe' }));
    expect(screen.getByRole('heading', { name: 'Hilfe zur Wochenprognose' })).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'English' }));
    expect(screen.getByRole('heading', { name: 'Weekly Forecast Help' })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Back to forecast' }));
    expect(screen.getByTestId('weekly-chart')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Help' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Archive & Accuracy' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'API Docs' })).toBeInTheDocument();
    expect(screen.getByText('Recommendation-only windows')).toBeInTheDocument();
    expect(screen.getByText('Exact interval')).toBeInTheDocument();
  });

  it('shows a dashed current-time marker in both grids (EN and DE) within the forecast window and aligns xAxis min to times[0]', async () => {
    const fakeNow = stamp(10);
    const exchange = bundle.exchange_ct_kwh.map((point, index) => ({ ...point, origin: (index === 1 ? 'estimated' : 'source_copy') as 'estimated' | 'source_copy' }));
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => ({ ...bundle, exchange_ct_kwh: exchange }) }));

    vi.useFakeTimers({ toFake: ['Date'] });
    try {
      vi.setSystemTime(new Date(fakeNow));
      render(<App />);
      await screen.findByTestId('weekly-chart');

      expect(chartOption.xAxis[0].min).toBe(stamp(0));
      expect(chartOption.xAxis[1].min).toBe(stamp(0));

      const expectedEn = [
        { xAxis: bundle.issued_at, label: { formatter: 'Now' } },
        { xAxis: stamp(1), label: { formatter: 'Estimated from' } },
        { xAxis: fakeNow, label: { formatter: 'Current time' }, lineStyle: { type: 'dashed' } },
      ];
      expect(chartOption.series[0].markLine.data).toEqual(expectedEn);
      expect(chartOption.series[9].markLine.data).toEqual(expectedEn);

      fireEvent.click(screen.getByRole('button', { name: 'Deutsch' }));
      const expectedDe = [
        { xAxis: bundle.issued_at, label: { formatter: 'Jetzt' } },
        { xAxis: stamp(1), label: { formatter: 'Schätzung ab' } },
        { xAxis: fakeNow, label: { formatter: 'Aktuelle Zeit' }, lineStyle: { type: 'dashed' } },
      ];
      expect(chartOption.series[0].markLine.data).toEqual(expectedDe);
      expect(chartOption.series[9].markLine.data).toEqual(expectedDe);
    } finally {
      vi.useRealTimers();
    }
  });

  it('omits the current-time marker when system time is outside the forecast window', async () => {
    vi.useFakeTimers({ toFake: ['Date'] });
    try {
      vi.setSystemTime(new Date('2026-01-10T00:00:00Z'));
      render(<App />);
      await screen.findByTestId('weekly-chart');

      expect(chartOption.xAxis[0].min).toBe(stamp(0));
      expect(chartOption.xAxis[1].min).toBe(stamp(0));
      expect(chartOption.series[0].markLine.data).toEqual([
        { xAxis: bundle.issued_at, label: { formatter: 'Now' } },
      ]);
      expect(chartOption.series[9].markLine.data).toEqual([
        { xAxis: bundle.issued_at, label: { formatter: 'Now' } },
      ]);
    } finally {
      vi.useRealTimers();
    }
  });

  it('provides bilingual EN/DE api-docs.html with /api/v1/prospective-archive/summary and /health recalibration', () => {
    const document = new DOMParser().parseFromString(apiDocs, 'text/html');
    const text = (document.body.textContent ?? '').replace(/\s+/g, ' ');
    expect(document.documentElement.getAttribute('lang')).toBe('en');

    const enSection = document.querySelector('[data-lang="en"]');
    const deSection = document.querySelector('[data-lang="de"]');
    expect(enSection).not.toBeNull();
    expect(deSection).not.toBeNull();
    expect(deSection?.hasAttribute('hidden')).toBe(true);

    const langButtons = Array.from(document.querySelectorAll('nav button[data-set-lang]')).map(el => el.textContent?.trim());
    expect(langButtons).toEqual(['English', 'Deutsch']);

    for (const content of [
      'Smart Energy Forecast: API Documentation',
      'Back to forecast',
      'GET /api/v1/prospective-archive/summary',
      'recalibration',
      'request_recalibration_enabled',
      'Smart Energy Forecast: API-Dokumentation',
      'Zurück zur Prognose',
    ]) {
      expect(text).toContain(content);
    }

    const enText = (enSection?.textContent ?? '').replace(/\s+/g, ' ');
    const deText = (deSection?.textContent ?? '').replace(/\s+/g, ' ');
    expect(enText).toContain('GET /api/v1/prospective-archive/summary');
    expect(enText).toContain('request_recalibration_enabled');
    expect(deText).toContain('GET /api/v1/prospective-archive/summary');
    expect(deText).toContain('request_recalibration_enabled');
  });

  it('renders the EN/DE demo & AI-workshop banner first in main across forecast, archive, help, loading, and error states', async () => {
    const workshopUrl = 'https://github.com/olafFrMUC/olafs-ai-sw-workshop';
    const projectRepoUrl = 'https://github.com/olafFrMUC/smart-energy-forecast';
    const archiveSummary = {
      available: true,
      total_captures: 0,
      pending_count: 0,
      final_count: 0,
      final_metrics: { count: 0, mae_mw: null, bias_mw: null },
      captures: [],
    };
    let resolveFetch!: (value: any) => void;
    vi.stubGlobal('fetch', vi.fn().mockImplementation((input: RequestInfo | URL) => {
      if (String(input).includes('/api/v1/prospective-archive/summary')) {
        return Promise.resolve({ ok: true, json: async () => archiveSummary });
      }
      return new Promise(resolve => { resolveFetch = resolve; });
    }));

    render(<App />);
    const expectBannerFirst = (pattern: RegExp) => {
      const main = document.querySelector('main');
      const banner = screen.getByTestId('demo-workshop-banner');
      expect(main?.firstElementChild).toBe(banner);
      expect(banner).toHaveTextContent(pattern);
      const hrefs = Array.from(banner.querySelectorAll('a')).map(a => a.getAttribute('href'));
      expect(hrefs).toContain(workshopUrl);
      expect(hrefs).toContain(projectRepoUrl);
    };

    expectBannerFirst(/demo only/i);
    fireEvent.click(screen.getByRole('button', { name: 'Deutsch' }));
    expectBannerFirst(/nur eine demo/i);
    fireEvent.click(screen.getByRole('button', { name: 'English' }));

    resolveFetch({ ok: true, json: async () => bundle });
    await screen.findByTestId('weekly-chart');
    expectBannerFirst(/demo only/i);
    fireEvent.click(screen.getByRole('button', { name: 'Deutsch' }));
    expectBannerFirst(/nur eine demo/i);

    fireEvent.click(screen.getByRole('button', { name: 'Archiv & Genauigkeit' }));
    await screen.findByRole('heading', { name: 'Prospektives Archiv & Live-Genauigkeit' });
    expectBannerFirst(/nur eine demo/i);
    fireEvent.click(screen.getByRole('button', { name: 'English' }));
    expectBannerFirst(/demo only/i);

    fireEvent.click(screen.getByRole('button', { name: 'Help' }));
    expectBannerFirst(/demo only/i);
    fireEvent.click(screen.getByRole('button', { name: 'Deutsch' }));
    expectBannerFirst(/nur eine demo/i);

    cleanup();
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false }));
    render(<App />);
    await screen.findByRole('alert');
    expectBannerFirst(/demo only/i);
    fireEvent.click(screen.getByRole('button', { name: 'Deutsch' }));
    expectBannerFirst(/nur eine demo/i);
  });

  it('includes the demo & AI-workshop notice and link in both EN and DE Help sections', async () => {
    const workshopUrl = 'https://github.com/olafFrMUC/olafs-ai-sw-workshop';
    const projectRepoUrl = 'https://github.com/olafFrMUC/smart-energy-forecast';
    render(<App />);
    await screen.findByTestId('weekly-chart');
    fireEvent.click(screen.getByRole('button', { name: 'Help' }));
    const enArticle = screen.getByRole('heading', { name: 'Weekly Forecast Help' }).closest('article');
    expect(enArticle).toHaveTextContent(/demo only/i);
    expect(enArticle).toHaveTextContent(/AI Workshop/i);
    expect(enArticle).not.toHaveTextContent(/clean copy without historical or personal data/i);
    const enHrefs = Array.from(enArticle?.querySelectorAll('a') ?? []).map(a => a.getAttribute('href'));
    expect(enHrefs).toContain(workshopUrl);
    expect(enHrefs).toContain(projectRepoUrl);

    fireEvent.click(screen.getByRole('button', { name: 'Deutsch' }));
    const deArticle = screen.getByRole('heading', { name: 'Hilfe zur Wochenprognose' }).closest('article');
    expect(deArticle).toHaveTextContent(/nur eine demo/i);
    expect(deArticle).toHaveTextContent(/AI-Workshop/i);
    expect(deArticle).not.toHaveTextContent(/bereinigte Kopie ohne historische oder personenbezogene Daten/i);
    const deHrefs = Array.from(deArticle?.querySelectorAll('a') ?? []).map(a => a.getAttribute('href'));
    expect(deHrefs).toContain(workshopUrl);
    expect(deHrefs).toContain(projectRepoUrl);
  });

  it('includes the demo & AI-workshop notice and link in both EN and DE sections of api-docs.html', () => {
    const workshopUrl = 'https://github.com/olafFrMUC/olafs-ai-sw-workshop';
    const projectRepoUrl = 'https://github.com/olafFrMUC/smart-energy-forecast';
    const document = new DOMParser().parseFromString(apiDocs, 'text/html');
    const enSection = document.querySelector('[data-lang="en"]');
    const deSection = document.querySelector('[data-lang="de"]');
    expect(enSection).not.toBeNull();
    expect(deSection).not.toBeNull();

    const enText = (enSection?.textContent ?? '').replace(/\s+/g, ' ');
    const deText = (deSection?.textContent ?? '').replace(/\s+/g, ' ');
    expect(enText).toMatch(/demo only/i);
    expect(enText).toMatch(/AI Workshop/i);
    expect(enText).not.toMatch(/clean copy without historical or personal data/i);
    const enHrefs = Array.from(enSection?.querySelectorAll('a') ?? []).map(a => a.getAttribute('href'));
    expect(enHrefs).toContain(workshopUrl);
    expect(enHrefs).toContain(projectRepoUrl);

    expect(deText).toMatch(/nur eine demo/i);
    expect(deText).toMatch(/AI-Workshop/i);
    expect(deText).not.toMatch(/bereinigte Kopie ohne historische oder personenbezogene Daten/i);
    const deHrefs = Array.from(deSection?.querySelectorAll('a') ?? []).map(a => a.getAttribute('href'));
    expect(deHrefs).toContain(workshopUrl);
    expect(deHrefs).toContain(projectRepoUrl);
  });
});
