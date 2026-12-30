import { useState } from 'react';
import { profiles, readStudio, studioKey } from '../studioOptions';

export function StudioOptions({ source, openAI, loading }: {source:string;openAI:boolean;loading:boolean}) {
  const [options,setOptions] = useState(readStudio);
  function save(change:Partial<typeof options>) {
    const next = {...options,...change};
    localStorage.setItem(studioKey,JSON.stringify(next));
    setOptions(next);
  }
  return <fieldset className="yc-options" disabled={loading} style={{display:'grid',gap:12,padding:16,border:'1px solid #2a444c',background:'#10161b',minWidth:0}}>
    <legend style={{color:'var(--secondary)',fontWeight:700,padding:'0 6px'}}>Preset</legend>
    <select aria-label="Profil kreator" className="form-input" value={options.creator_profile} onChange={e=>save({creator_profile:e.target.value})}>
      {profiles.map(([id,name])=><option key={id} value={id}>{name}</option>)}
    </select>
    <small style={{lineHeight:1.5,color:'#bdcbd4'}}>{profiles.find(p=>p[0]===options.creator_profile)?.[2]}</small>
    <label><input type="checkbox" checked={options.visual_scan} onChange={e=>save({visual_scan:e.target.checked})}/> Analisis visual lokal (1 frame/detik)</label>
    {options.visual_scan && <>
      {source==='upload' && <small>Video utuh dikirim ke server di Mac ini (maks. 4 GB). Untuk audio saja, nonaktifkan analisis visual.</small>}
      {source==='youtube' && <label><input type="checkbox" checked={options.preview_youtube} onChange={e=>save({preview_youtube:e.target.checked})}/> Unduh pratinjau YouTube jika video belum tersedia (480p)</label>}
      {(source==='twitch'||(source==='youtube'&&!options.preview_youtube)) && <small>Tanpa video di cache Mac, analisis menggunakan transkrip dan sinyal yang tersedia.</small>}
      <label>Posisi facecam
        <select className="form-input" value={options.face_region} onChange={e=>save({face_region:e.target.value})}>
          {Object.entries({auto:'Otomatis',tl:'Kiri atas',tr:'Kanan atas',bl:'Kiri bawah',br:'Kanan bawah',full:'Seluruh frame'}).map(([id,name])=><option key={id} value={id}>{name}</option>)}
        </select>
      </label>
      {openAI ? <label>Review OpenAI Vision
        <select className="form-input" value={options.vision_limit} onChange={e=>save({vision_limit:Number(e.target.value)})}>
          {[0,1,3,5,8].map(n=><option value={n} key={n}>{n ? 'Maks. '+n+' kandidat' : 'Nonaktif'}</option>)}
        </select>
      </label> : <small>Vision memerlukan endpoint resmi OpenAI.</small>}
      {openAI && options.vision_limit>0 && <small style={{color:'#ffc473'}}>Pilihan tersimpan. Hingga 6 frame per kandidat dan cuplikan transkrip dikirim ke OpenAI. Biaya API tambahan berlaku.</small>}
    </>}
    <small style={{color:'#9aafbb'}}>Hasil analisis lokal tersimpan hingga 7 hari.</small>
  </fieldset>
}
