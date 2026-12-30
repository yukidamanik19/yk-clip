import { useEffect, useMemo, useRef, useState } from 'react';
import type { ViralClip, TranscriptLine } from '../types';
import { getStoredCookies } from '../utils/cookieUtils';
import '../styles/subtitle-editor.css';

import { correctDraft, labels, loadOptions, optionKeys, prefKey, type Draft, type Word } from '../subtitleCorrection';
type Source = 'captions' | 'whisper';
const glossary = 'Windah Basudara, Brando, bocil kematian, ges, gua, lu, anjir, bjir, anjay, buset, NPC, jumpscare, respawn, checkpoint, go let=gua liat';

function read(key: string): Draft | undefined {
  try { return JSON.parse(localStorage.getItem(key) || 'null') || undefined; } catch { return undefined; }
}
function invalid(words: Word[], duration: number) {
  return words.some((w, i) => !w.word.trim() || /[{}\\\n\r]/.test(w.word) ||
    !(w.start >= (words[i-1]?.end || 0) && w.start < w.end && w.end <= duration + .001));
}
async function post(path: string, body: unknown, signal: AbortSignal) {
  const response = await fetch('/api/studio/subtitles' + path, {
    method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(body), signal,
  });
  const data = await response.json();
  if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Subtitle tidak tersedia.');
  return data;
}

export function useSubtitleEditor(video: string, clip: ViralClip | null, lines: TranscriptLine[] | undefined,
                                  source: Source, enabled: boolean) {
  const [options, setOptions] = useState(loadOptions);
  const [report, setReport] = useState<string[]>([]);
  const toggle = (name: keyof typeof options) => {
    const next = {...options, [name]: !options[name]};
    setOptions(next);
    try { localStorage.setItem(prefKey, JSON.stringify(next)); } catch { setStorageError(true); }
  };
  const [language, setLanguage] = useState(() => localStorage.getItem('studio-speech-language') || 'id');
  const [isolate, setIsolate] = useState(() => localStorage.getItem('studio-speech-vocals') !== 'false');
  useEffect(() => {
    try {
      localStorage.setItem('studio-speech-language', language);
      localStorage.setItem('studio-speech-vocals', String(isolate));
    } catch { /* Keep working in private browsing. */ }
  }, [language, isolate]);
  const [terms, setTerms] = useState(() => localStorage.getItem('studio-glossary') ?? glossary);
  const [drafts, setDrafts] = useState<Record<string, Draft>>({});
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [storageError, setStorageError] = useState(false);
  const controller = useRef<AbortController | null>(null);
  const keyOf = (c: ViralClip) => 'studio-words-v2:' + JSON.stringify([video, c.start_time, c.end_time, source, language, isolate, terms]);
  const key = clip ? keyOf(clip) : '';
  const draft = useMemo(() => drafts[key] || read(key), [key, drafts]);
  const duration = clip ? clip.end_time - clip.start_time : 0;
  const save = (id: string, next: Draft) => {
    setDrafts(d => ({...d, [id]: next}));
    try { localStorage.setItem(id, JSON.stringify(next)); } catch { setStorageError(true); }
  };
  const edit = (words: Word[]) => {
    if (draft) save(key, {...draft, words, previous: draft.words, correction: undefined});
  };
  useEffect(() => () => controller.current?.abort(), [video]);
  const run = async <T,>(work: (signal: AbortSignal) => Promise<T>) => {
    if (controller.current) return;
    attempted.current = key;
    const task = new AbortController();
    controller.current = task;
    setError('');
    try {
      const result = await work(task.signal);
      if (!task.signal.aborted) return result;
    } catch (e) {
      if (!task.signal.aborted) setError(e instanceof Error ? e.message : 'Gagal membuat subtitle.');
    } finally {
      controller.current = null;
      setMessage('');
    }
  };
  const prepare = (queue: ViralClip[], regenerate = false, rendering = false) => run(async signal => {
    if (rendering) setReport([]);
    const output: ViralClip[] = [];
    for (const c of queue) {
      signal.throwIfAborted();
      const id = keyOf(c);
      const label = (output.length+1) + '/' + queue.length + ' · ' + c.title;
      let data = drafts[id] || read(id);
      if (!data || regenerate) {
        setMessage(label + (source === 'captions' ? ' · Caption video…' : ' · Menyiapkan klip…'));
        const progress_id = crypto.randomUUID();
        const stages: Record<string, string> = {
          slice: 'Pemotongan klip', vocals: 'Pemisahan vokal · Demucs', whisper: 'Transkripsi · Whisper',
        };
        let done = false;
        const timer = window.setInterval(async () => {
          try {
            const status = await fetch('/api/studio/subtitles/progress/' + progress_id, {signal, cache: 'no-store'});
            const {stage} = await status.json();
            if (!done && stages[stage]) setMessage(label + ' · ' + stages[stage] + '…');
          } catch { /* Progress is optional. The main request reports failures. */ }
        }, 850);
        const response = await post('', {
          progress_id, video_id: video, start: c.start_time, end: c.end_time, source, language, isolate,
          glossary: terms, cookies: getStoredCookies() || null,
          lines: source === 'captions' ? lines?.filter(l => l.end > c.start_time && l.start < c.end_time) : [],
        }, signal).finally(() => { done = true; window.clearInterval(timer); });
        signal.throwIfAborted();
        if (!Array.isArray(response.words)) throw new Error('Model subtitle belum siap.');
        data = {...response, original: response.words, previous: data?.words} as Draft;
        save(id, data);
      }
      if (invalid(data.words, c.end_time - c.start_time)) throw new Error('Periksa teks dan waktu subtitle di klip ' + c.title);
      if (rendering && options.auto) {
        signal.throwIfAborted();
        try {
          const result = await correctDraft(data, terms, options, request => {
            setMessage(label + ' · AI Subtitle Correction…');
            return post('/correct', request, signal);
          });
          signal.throwIfAborted();
          if (result.draft !== data) save(id, result.draft);
          data = result.draft;
          setReport(rows => [...rows, label + ' · ' + result.status]);
        } catch (err) {
          if (signal.aborted) throw err;
          if (!options.fallback) throw new Error(label + ' · Koreksi gagal. Render dihentikan.');
          setReport(rows => [...rows, label + ' · API gagal, memakai draf tanpa koreksi baru']);
        }
      }
      output.push({...c, subtitle_words: data.words.map(({word, start, end}) => ({word, start, end}))});
    }
    return output;
  });
  // Preview alone never invokes the paid correction endpoint.
  const attempted = useRef('');
  useEffect(() => {
    if (!enabled || !clip || !video || draft || message || attempted.current === key) return;
    const timer = window.setTimeout(() => {
      attempted.current = key;
      void prepare([clip]);
    }, 2000);
    return () => window.clearTimeout(timer);
  }, [key, enabled, draft, message]);
  const correct = () => run(async signal => {
    if (!draft) return;
    setMessage('Mengoreksi teks dengan OpenAI…');
    const result = await correctDraft(draft, terms, options, body => post('/correct', body, signal), true);
    if (!signal.aborted) {
      save(key, result.draft);
      setReport([clip?.title + ' · ' + result.status]);
    }
  });
  const configure = (value: string) => {
    setTerms(value);
    try { localStorage.setItem('studio-glossary', value); } catch { setStorageError(true); }
  };
  return {getWords: (c: ViralClip) => (drafts[keyOf(c)] || read(keyOf(c)))?.words, active: enabled && !!video, clip, draft, duration, language, setLanguage, isolate, setIsolate,
    terms, configure, prepare, edit, correct, message, error, storageError, options, toggle, report,
    cancel: () => controller.current?.abort()};
}

export function SubtitleEditor({ editor: e, seek }: {editor: ReturnType<typeof useSubtitleEditor>; seek: (time:number)=>void}) {
  const {clip, draft, duration, message} = e;
  if (!clip) return null;
  const words = draft?.words || [];
  const update = (i: number, fields: Partial<Word>) => e.edit(words.map((w,j) => i === j ? {...w,...fields,manual:true} : w));
  return <div className="speech-editor">
    <strong>Subtitle klip · {clip.title}</strong>
    <fieldset disabled={!!message}>
      <div className="speech-ai">
        <label><input type="checkbox" checked={e.options.auto} onChange={()=>e.toggle('auto')}/> {labels.auto}</label>
        <small>{e.options.auto ? 'Saat render, teks dan kamus klip terpilih dikirim ke OpenAI. Biaya API berlaku.' : 'Koreksi otomatis saat render dinonaktifkan.'}</small>
        <details>
          <summary>Pengaturan koreksi</summary>
          {optionKeys.filter(k=>k!=='auto').map(k=>
            <label key={k}><input type="checkbox" checked={e.options[k]} onChange={()=>e.toggle(k)}/> {labels[k]}</label>)}
        </details>
      </div>
      <div className="speech-controls">
        <select aria-label="Bahasa subtitle" value={e.language} onChange={ev=>e.setLanguage(ev.target.value)}>
          <option value="id">Indonesia</option><option value="auto">Deteksi bahasa</option><option value="en">English</option>
        </select>
        <label><input type="checkbox" checked={e.isolate} onChange={ev=>e.setIsolate(ev.target.checked)} /> Pisahkan vokal · Demucs</label>
      </div>
      <label>Kamus kreator · pisahkan dengan koma
        <textarea rows={2} value={e.terms} maxLength={400} onChange={ev=>e.configure(ev.target.value)} />
      </label>
      <small>Aturan “go let=gua liat” mengganti frasa dengan jumlah kata yang sama.</small>
      <div className="speech-controls">
        <button type="button" onClick={()=>e.configure(glossary)}>Windah</button>
        <button type="button" onClick={()=>e.configure('')}>Kosongkan kamus</button>
        <button type="button" className="speech-primary" onClick={()=>e.prepare([clip],true)}>{draft?'Buat ulang':'Buat subtitle'}</button>
      </div>
      {!draft && <small>Whisper Large-v3 Turbo · MLX. Saat render, klip tanpa draf diproses otomatis.</small>}
      {draft && <>
        <small>{draft.engine} · {words.length} kata · {e.storageError?'tersimpan di sesi ini':'tersimpan lokal'}</small>
        {draft.warnings.map(w=><p key={w}>{w}</p>)}
        <div className="speech-controls">
          <button type="button" disabled={!words.length || invalid(words,duration)} onClick={e.correct}>Koreksi OpenAI</button>
          <button type="button" disabled={!draft.previous} onClick={()=>draft.previous && e.edit(draft.previous)}>Urungkan</button>
          <button type="button" onClick={()=>e.edit(draft.original)}>Teks awal</button>
        </div>
        <small>Koreksi mengirim teks dan kamus ke OpenAI. Biaya API berlaku. Waktu dihitung dari awal klip.</small>
        {invalid(words,duration) && <p role="alert">Isi kata dan periksa urutan waktu. Rentang tidak boleh bertumpuk.</p>}
        <div className="speech-rows">
          <div className="speech-row"><span/><span>Kata</span><span>Mulai (d)</span><span>Akhir (d)</span></div>
          {words.map((w,i)=><div key={i} className="speech-row">
            <button type="button" aria-label={'Ke kata '+(i+1)} onClick={()=>seek(clip.start_time+w.start)}>▶</button>
            <input aria-label={'Kata '+(i+1)} maxLength={100} style={{color:draft.original[i]?.word !== w.word ? "#5eead4" : undefined}} value={w.word} onChange={ev=>update(i,{word:ev.target.value})}/>
            {(['start','end'] as const).map(k=><input key={k} type="number" min={0} max={duration} step=".01"
              aria-label={k+' '+(i+1)} value={w[k]} onChange={ev=>update(i,{[k]:Number(ev.target.value)})}/>)}
            <button type="button" title="Hapus kata" onClick={()=>e.edit(words.filter((_,j)=>j!==i))}>×</button>
          </div>)}
        </div>
        <button type="button" onClick={()=>{
          const start = words.at(-1)?.end || 0;
          e.edit([...words,{word:'',manual:true,start,end:Math.min(duration,start+.3)}]);
        }} disabled={(words.at(-1)?.end || 0)>=duration}>+ Tambah kata</button>
      </>}
    </fieldset>
    {e.report.length > 0 && <div className="speech-report" role="status">{e.report.map((line,i)=><div key={i}>{line}</div>)}</div>}
    {message && <button type="button" onClick={e.cancel}>{message} Batalkan</button>}
    {e.error && <p role="alert">{e.error}</p>}
  </div>;
}
