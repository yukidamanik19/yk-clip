import { useEffect } from 'react';
import { ArrowLeft, ArrowRight, Check, Download, Scissors, Film, Plus } from 'lucide-react';
import type { ViralClip } from '../types';
import { useLanguage } from '../locales';
import type { useRawDownload } from '../hooks/useRawDownload';
import '../styles/preview-actions.css';

export type PreviewBridge = Pick<ReturnType<typeof useRawDownload>, 'handleDownloadRawClip' | 'clipDownloadStates'> & {
  enabled: boolean;
  activate: (clip: ViralClip) => void;
  trim: (clip: ViralClip) => void;
};

type Props = {
  bridge: PreviewBridge;
  clip: ViralClip;
  index: number;
  total: number;
  selected: boolean;
  count: number;
  busy: boolean;
  comedy?: boolean;
  merged: boolean;
  title: string;
  go: (index:number) => void;
  mark: () => void;
  trim: () => void;
  play: () => void;
  launch: (single:boolean) => void;
};

export function PreviewActions({bridge,clip,index,total,selected,count,busy,comedy,merged,title,go,mark,trim,play,launch}:Props) {
  const id = useLanguage().language === 'id';
  const raw = bridge.clipDownloadStates[clip.start_time+'_'+clip.end_time];
  const downloading = raw?.status === 'downloading';
  const download = () => bridge.handleDownloadRawClip(clip);
  const prev = id ? 'Klip sebelumnya' : 'Previous clip';
  const next = id ? 'Klip berikutnya' : 'Next clip';

  useEffect(() => {
    if (!bridge.enabled) return;
    function shortcut(e:KeyboardEvent) {
      if (e.defaultPrevented || e.repeat || e.metaKey || e.altKey || e.ctrlKey || e.isComposing) return;
      const target = e.target;
      if (target instanceof HTMLElement && (target.isContentEditable || target.closest('input,select,textarea,video,[role="textbox"]'))) return;
      if (document.querySelector('[aria-modal="true"],dialog[open],.modal-backdrop')) return;
      if (e.shiftKey) return;
      switch(e.key.toLowerCase()) {
        case 'arrowleft': if (index>0) go(index-1); break;
        case 'arrowright': if (index+1<total) go(index+1); break;
        case 'm': mark(); break;
        case 't': if (!busy) trim(); break;
        case ' ':
          if (target instanceof HTMLElement && target.closest('button,a')) return;
          play(); break;
        default: return;
      }
      e.preventDefault();
    }
    window.addEventListener('keydown',shortcut);
    return () => window.removeEventListener('keydown',shortcut);
  },[bridge.enabled,busy,index,total,go,mark,trim,play]);

  return <section className="clip-quick" aria-label={id?'Aksi pratinjau':'Preview actions'}>
    <div className="cq-nav">
      <button type="button" aria-label={prev} title={prev+' (←)'} disabled={!index} onClick={()=>go(index-1)}><ArrowLeft size={17}/></button>
      <div aria-live="polite">
        <strong>{id?'Klip':'Clip'} {index+1} / {total}</strong>
        <span>{Math.round((clip.end_time-clip.start_time)*10)/10}s · {id?'Skor':'Score'} {clip.virality_score}/100</span>
      </div>
      <button type="button" aria-label={next} title={next+' (→)'} disabled={index+1>=total} onClick={()=>go(index+1)}><ArrowRight size={17}/></button>
    </div>
    <div className="cq-title" title={title}>{title}</div>
    <div className="cq-row">
      <button type="button" aria-pressed={selected} onClick={mark} aria-keyshortcuts="M">
        {selected?<Check size={15}/>:<Plus size={15}/>}
        {selected?(id?'Terpilih':'Selected'):(id?'Pilih klip ini':'Select clip')}
      </button>
      <button type="button" onClick={trim} disabled={busy} aria-keyshortcuts="T"><Scissors size={14}/> Trim</button>
    </div>
    <button type="button" disabled={downloading} onClick={download}><Download size={15}/>
      {downloading ? (id?'Mengunduh':'Downloading')+(raw.percent==null?'…':' '+Math.round(raw.percent)+'%') : id?'Unduh klip asli':'Download original clip'}
    </button>
    {raw?.status==='error' && <small role="alert">{raw.error}</small>}
    <button type="button" className="cq-render" disabled={busy} onClick={()=>launch(true)}>
      <Film size={15}/>{busy?(id?'Render berlangsung…':'Rendering…'):id?'Render & unduh klip ini':'Render & download this clip'}
    </button>
    <button type="button" disabled={busy||!count} onClick={()=>launch(false)}>
      {comedy?'Comedy Director':merged?(id?'Gabung & render':'Merge & render'):(id?'Render pilihan':'Render selected')} · {count}/{total}
    </button>
    <small>← → {id?'navigasi':'navigate'} · M {id?'pilih':'select'} · T trim · {id?'Spasi putar':'Space play'}</small>
  </section>;
}
