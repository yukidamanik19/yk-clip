import type {ViralClip} from '../types';

export type Order = 'auto' | 'time' | 'virality';

export function ordered(clips: ViralClip[], order: Order) {
  if (order === 'auto') return clips;
  return [...clips].sort((a,b) =>
    (order === 'virality' ? (b.virality_score ?? 0) - (a.virality_score ?? 0) : 0)
    || a.start_time - b.start_time || a.end_time - b.end_time);
}

export function stamp(seconds:number) {
  const s=Math.floor(seconds);
  return Math.floor(s/60)+':'+String(s%60).padStart(2,'0');
}

export function ClipOrder({value,onChange}:{value:Order;onChange:(order:Order)=>void}) {
  return <label style={{display:'flex',alignItems:'center',gap:8,flexWrap:'wrap',fontSize:13,margin:'8px 0'}}>
    Urutkan klip
    <select className="preview-clip-select" style={{flex:'1 1 155px',maxWidth:'100%',minWidth:0}}
      value={value} onChange={e=>onChange(e.target.value as Order)}>
      <option value="auto">Bawaan / AI Comedy</option>
      <option value="time">Waktu · awal → akhir</option>
      <option value="virality">Skor · tertinggi dulu</option>
    </select>
  </label>
}
