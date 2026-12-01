import { useEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import { createRoot } from 'react-dom/client';
import { DEFAULTS, makeLayout } from './layout.ts';
import type { Layout, Settings, Size } from './layout.ts';
import type { Reply, Request } from './protocol.ts';
import type { ErrorCode } from './protocol.ts';
import { browserLanguage, catalogs, isLanguage, rememberLanguage } from './i18n/index.ts';
import './style.css';

function icon(path: ReactNode, size = 20) {
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor"
    strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{path}</svg>;
}
const uploadIcon = icon(<><path d="M12 16V3m-5 5 5-5 5 5M4 16v4h16v-4"/></>);
const downloadIcon = icon(<><path d="M12 3v13m-5-5 5 5 5-5M4 17v4h16v-4"/></>);
const fileIcon = icon(<><path d="M6 3h8l4 4v14H6zm8 0v5h4M9 12h6m-6 4h6"/></>, 28);
const lockIcon = icon(<><rect x="6" y="10" width="12" height="10" rx="2"/><path d="M8 10V7a4 4 0 1 1 8 0v3"/></>, 17);

function workerJob(request: Request, callback: (data: Reply) => void) {
  let worker: Worker;
  try {
    worker = new Worker(new URL('./pdf-worker.ts', import.meta.url), { type: 'module' });
  } catch {
    queueMicrotask(() => callback({ type: 'error', code: 'browser' }));
    return () => {};
  }
  let live = true;
  const stop = () => { live = false; worker.terminate(); };
  worker.addEventListener('message', (event: MessageEvent<Reply>) => {
    if (!live) return;
    if (event.data.type !== 'progress') stop();
    callback(event.data);
  });
  worker.addEventListener('error', () => {
    if (!live) return;
    stop();
    callback({ type: 'error', code: 'browser' });
  }, { once: true });
  worker.postMessage(request);
  return stop;
}

function Segments<T extends string | number>({ label, options, value, change }: {
  label: string; options: [T, string][]; value: T; change: (value: T) => void;
}) {
  return <div className="field">
    <span>{label}</span>
    <div className="segments" role="group" aria-label={label}>
      {options.map(([key, name]) => <button key={key} type="button" aria-pressed={key === value}
        onClick={() => change(key)}>{name}</button>)}
    </div>
  </div>;
}

function App() {
  const [language, setLanguage] = useState(browserLanguage);
  const [helpOpen, setHelpOpen] = useState(false);
  const [settings, setSettings] = useState<Settings>(DEFAULTS);
  const [file, setFile] = useState<File>();
  const [demoFile, setDemoFile] = useState(false);
  const [sizes, setSizes] = useState<Size[]>([]);
  const [sheet, setSheet] = useState(0);
  const [zoom, setZoom] = useState('fit');
  const [compare, setCompare] = useState(true);
  const [proof, setProof] = useState<{ before?: Blob; after: Blob }>();
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [previewing, setPreviewing] = useState(false);
  const [drag, setDrag] = useState(false);
  const [status, setStatus] = useState<'loading' | 'loadingDemo' | 'exporting' | 'downloaded' | 'canceled'>();
  const [error, setError] = useState<ErrorCode | 'demoFailed'>();
  const [progress, setProgress] = useState<[number, number]>();
  const input = useRef<HTMLInputElement>(null);
  const active = useRef<() => void>(undefined);
  const demoRequest = useRef<AbortController>(undefined);
  const preview = useRef<() => void>(undefined);
  const fileVersion = useRef(0);
  const copy = catalogs[language];
  const fileName = demoFile ? copy.sampleName : file?.name;
  const sheetCount = Math.ceil(sizes.length / settings.nup);
  const index = Math.min(sheet, Math.max(0, sheetCount - 1));
  let layout: Layout | undefined;
  try { layout = makeLayout(settings, sizes); } catch { /* explained by the settings error below */ }

  useEffect(() => {
    document.documentElement.lang = copy.locale;
    document.querySelector('meta[name="description"]')?.setAttribute('content', copy.description);
  }, [copy]);

  useEffect(() => () => {
    active.current?.();
    preview.current?.();
    demoRequest.current?.abort();
  }, []);

  useEffect(() => {
    if (!file || !sizes.length || busy || !layout) {
      setPreviewing(false);
      return;
    }
    setProof(undefined);
    setPreviewing(true);
    const timer = window.setTimeout(() => {
      preview.current = workerJob({ type: 'preview', file, sizes, settings, sheet: index, compare,
        scale: Math.min(4, (zoom === 'fit' ? 1 : Number(zoom)) * Math.max(1.25, devicePixelRatio)) }, reply => {
        if (reply.type === 'previewed') {
          setProof({ before: reply.before, after: reply.after });
          setPreviewing(false);
        } else if (reply.type === 'error') {
          setError(reply.code);
          setPreviewing(false);
        }
      });
    }, 240);
    return () => {
      clearTimeout(timer);
      preview.current?.();
      preview.current = undefined;
    };
    // layout is derived from settings and sizes.
  }, [file, sizes, settings, index, compare, zoom, busy]);

  function update<K extends keyof Settings>(key: K, value: Settings[K]) {
    setError(undefined);
    setStatus(undefined);
    setSettings(current => ({ ...current, [key]: value }));
    if (key === 'nup') setSheet(0);
  }

  function open(next: File, sample = false) {
    fileVersion.current++;
    demoRequest.current?.abort();
    active.current?.();
    preview.current?.();
    setFile(next);
    setDemoFile(sample);
    setSheet(0);
    setSizes([]);
    setProof(undefined);
    setError(undefined);
    setStatus('loading');
    setProgress(undefined);
    setLoading(true);
    setBusy(false);
    active.current = workerJob({ type: 'inspect', file: next }, reply => {
      if (reply.type === 'progress') {
        setProgress([reply.done, reply.total]);
        return;
      }
      active.current = undefined;
      setLoading(false);
      setProgress(undefined);
      setStatus(undefined);
      if (reply.type === 'inspected') setSizes(reply.sizes);
      if (reply.type === 'error') setError(reply.code);
    });
  }

  async function demo() {
    const request = new AbortController();
    demoRequest.current?.abort();
    demoRequest.current = request;
    const version = ++fileVersion.current;
    setStatus('loadingDemo');
    try {
      const response = await fetch(import.meta.env.BASE_URL + 'pdf-assets/demo.pdf', { signal: request.signal });
      if (!response.ok) throw new Error();
      const pdf = await response.blob();
      if (version === fileVersion.current) open(new File([pdf], 'lecture-demo.pdf', { type: 'application/pdf' }), true);
    } catch {
      if (!request.signal.aborted && version === fileVersion.current) {
        setError('demoFailed');
        setStatus(undefined);
      }
    }
  }

  function download() {
    if (!file || !fileName || !sizes.length || !layout || busy) return;
    setError(undefined);
    setStatus('exporting');
    setBusy(true);
    setProgress([0, sizes.length]);
    active.current = workerJob({ type: 'export', file, settings, sizes }, reply => {
      if (reply.type === 'progress') {
        setProgress([reply.done, reply.total]);
        return;
      }
      active.current = undefined;
      setBusy(false);
      setProgress(undefined);
      setStatus(reply.type === 'exported' ? 'downloaded' : undefined);
      if (reply.type === 'error') setError(reply.code);
      if (reply.type === 'exported') {
        const url = URL.createObjectURL(reply.pdf);
        const link = document.createElement('a');
        link.href = url;
        link.download = fileName.replace(/\.pdf$/i, '') + '-printflow.pdf';
        document.body.append(link);
        link.click();
        link.remove();
        window.setTimeout(() => URL.revokeObjectURL(url), 10_000);
      }
    });
  }

  function cancel() {
    active.current?.();
    active.current = undefined;
    setLoading(false);
    setBusy(false);
    setProgress(undefined);
    setStatus('canceled');
  }

  const numberField = (key: 'margin' | 'gap') =>
    <label className="field">{copy[key]}<input type="number" min={0} step={0.5}
      value={Number.isNaN(settings[key]) ? '' : settings[key]}
      onChange={event => update(key, event.target.valueAsNumber)}/></label>;
  const slider = (key: 'contrast' | 'emphasis') =>
    <label key={key} className="slider"><span>{copy[key]} <output>{settings[key].toLocaleString(copy.locale,
      { minimumFractionDigits: 1, maximumFractionDigits: 1 })}</output></span>
      <input type="range" min={0} max={2} step={0.1} value={settings[key]} aria-label={copy[key]}
        onChange={event => update(key, event.target.valueAsNumber)}/></label>;

  return <>
    <header className="topbar">
      <div className="brand"><img src={import.meta.env.BASE_URL + 'printflow.svg'} alt="" width="36" height="36"/>
        <h1>PrintFlow</h1></div>
      <div className="top-actions"><span className="privacy">{lockIcon}{copy.local}</span>
        <button type="button" className="language" aria-controls="help" aria-expanded={helpOpen}
          onClick={() => setHelpOpen(!helpOpen)}>{copy.help}</button>
        <select className="language" aria-label={copy.language} value={language} onChange={event => {
          const next = event.target.value;
          if (isLanguage(next)) {
            setLanguage(next);
            rememberLanguage(next);
          }
        }}>
          {Object.entries(catalogs).map(([key, catalog]) =>
            <option key={key} value={key} lang={catalog.locale}>{catalog.name}</option>)}
        </select>
      </div>
    </header>
    <section id="help" className="quick-help" hidden={!helpOpen} aria-labelledby="help-title">
      <div><h2 id="help-title">{copy.guide}</h2>
        <ol>{copy.helpSteps.map((step, i) => <li key={i}>{step}</li>)}</ol></div>
      <button type="button" onClick={() => {
        setHelpOpen(false);
        document.querySelector<HTMLButtonElement>('[aria-controls="help"]')?.focus();
      }}>{copy.close}</button>
    </section>
    <main className="workspace">
      <aside className="controls" aria-label={copy.settings}>
        <h2>{copy.settings}</h2>
        <section className="section file-section" aria-label={copy.file}>
          <input hidden ref={input} type="file" accept=".pdf,application/pdf" aria-label={copy.file}
            onChange={event => { const next = event.target.files?.[0]; if (next) open(next); event.target.value = ''; }}/>
          <button type="button" className={`drop ${drag ? 'dragging' : ''}`}
            onClick={() => input.current?.click()}
            onDragOver={event => { event.preventDefault(); setDrag(true); }}
            onDragLeave={() => setDrag(false)}
            onDrop={event => { event.preventDefault(); setDrag(false); const next = event.dataTransfer.files[0]; if (next) open(next); }}>
            <span className="drop-icon">{file ? fileIcon : uploadIcon}</span>
            <span className="drop-text" title={fileName}>{fileName ?? copy.drop}
              {file && <small>{(file.size / 1024).toLocaleString(copy.locale, { maximumFractionDigits: 0 })} KB · {copy.change}</small>}
            </span>
          </button>
          {!file && <button type="button" className="text-button" onClick={demo}>{copy.demo}</button>}
        </section>
        <section className="section">
          <Segments label={copy.printMode} options={(['original', 'grayscale', 'enhanced'] as const).map(key => [key, copy[key]])}
            value={settings.mode} change={value => update('mode', value)}/>
        </section>
        <section className="section">
          <h3>{copy.layout}</h3>
          <Segments label={copy.nup} options={([1, 2, 4, 8] as const).map(n => [n, String(n)])}
            value={settings.nup} change={value => update('nup', value)}/>
          <Segments label={copy.orientation} options={(['auto', 'portrait', 'landscape'] as const).map(key => [key, copy[key]])}
            value={settings.orientation} change={value => update('orientation', value)}/>
          <label className="field">{copy.dpi}<select value={settings.dpi} disabled={settings.mode === 'original'}
            onChange={event => update('dpi', Number(event.target.value) as Settings['dpi'])}>
            {[150, 300, 600].map(dpi => <option key={dpi} value={dpi}>{dpi} DPI</option>)}
          </select></label>
          <div className="paired">{numberField('margin')}{numberField('gap')}</div>
          <label className="check"><input type="checkbox" checked={settings.border}
            onChange={event => update('border', event.target.checked)}/>{copy.border}</label>
        </section>
        <fieldset className="section" disabled={settings.mode !== 'enhanced'}>
          <legend>{copy.enhance}</legend>{slider('contrast')}{slider('emphasis')}
        </fieldset>
        <div className="actions">
          <button type="button" className="primary" disabled={!sizes.length || !layout || busy || loading}
            onClick={download}>{downloadIcon}{copy.download}</button>
          {(busy || loading) && <button type="button" className="cancel" onClick={cancel}>{copy.cancel}</button>}
        </div>
        {progress && <progress value={progress[0]} max={progress[1]} aria-label={busy ? copy.exporting : copy.loading}/>}
        {status && <p className="status" role="status">{copy[status]}{progress && ` ${progress[0]}/${progress[1]}`}</p>}
        {(error || !layout) && <p className="error" role="alert">{copy[error ?? 'spacing']}</p>}
      </aside>
      <section className="preview" aria-label={copy.preview}>
        <div className="preview-top">
          <div><h2>{copy.preview}</h2>
            {!!sizes.length && <p className="summary">{copy.summary(sizes.length, sheetCount)}{layout && ` · A4 ${copy[layout.orientation]}`}</p>}
          </div>
          <label className="check"><input type="checkbox" checked={compare} onChange={event => setCompare(event.target.checked)}/>
            {copy.compare}</label>
        </div>
        <div className="preview-tools">
          <div className="pagination">
            <button type="button" aria-label={copy.prev} disabled={index <= 0} onClick={() => setSheet(index - 1)}>‹</button>
            <input aria-label={copy.page} inputMode="numeric" type="number" value={sheetCount ? index + 1 : 0} min={1}
              max={sheetCount} disabled={!sheetCount} onChange={event => {
                const value = event.target.valueAsNumber;
                if (Number.isInteger(value)) setSheet(Math.max(0, Math.min(sheetCount - 1, value - 1)));
              }}/>
            <span>/ {sheetCount}</span>
            <button type="button" aria-label={copy.next} disabled={index + 1 >= sheetCount} onClick={() => setSheet(index + 1)}>›</button>
          </div>
          <select aria-label={copy.zoom} value={zoom} onChange={event => setZoom(event.target.value)}>
            <option value="fit">{copy.fit}</option><option value="0.75">75%</option><option value="1">100%</option>
            <option value="1.5">150%</option><option value="2">200%</option>
          </select>
        </div>
        <div className="preview-stage" aria-busy={previewing}>
          {proof ? <div className={`paper-grid ${compare && proof.before && settings.mode !== 'original' ? 'compare' : ''}`}>
            {compare && proof.before && settings.mode !== 'original' && <Paper title={copy.before} page={proof.before} zoom={zoom}/>}
            <Paper title={settings.mode === 'original' ? copy.before : copy.after} page={proof.after} zoom={zoom}/>
          </div> : <div className="empty"><span>{fileIcon}</span><h3>{copy.emptyTitle}</h3><p>{copy.emptyBody}</p></div>}
          {previewing && <p className="rendering" role="status">{copy.preparing}</p>}
        </div>
      </section>
    </main>
  </>;
}

function Paper({ title, page, zoom }: { title: string; page: Blob; zoom: string }) {
  const [url, setUrl] = useState('');
  useEffect(() => {
    const current = URL.createObjectURL(page);
    setUrl(current);
    return () => URL.revokeObjectURL(current);
  }, [page]);
  return <figure><figcaption>{title}</figcaption><div className="paper">
    {url && <img alt={title} src={url} style={zoom === 'fit' ? undefined : { width: `${100 * Number(zoom)}%` }}/>}
  </div></figure>;
}

createRoot(document.getElementById('root')!).render(<App/>);
