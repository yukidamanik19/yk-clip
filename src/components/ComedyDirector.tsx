import {ClipOrder, stamp, type Order} from './ClipOrder';
import {useEffect,useRef,useState} from 'react';
import type {ViralClip} from '../types';
import {getStoredCookies} from '../utils/cookieUtils';
import '../styles/comedy.css';

type Row = {origin:number;asset:string;title:string;start:number;end:number;duration:number;punch:number;why:string;callback:string;caption:string;locked:boolean;camera:string;face:boolean;zoom?:number;focus?:number};
const defaults={creator:'Windah',minimum:10,target:15,maximum:20,ai:true,trim:true,punchline:true,hold:true,reorder:true,callback:true,captions:true,emoji:true,language:'Indonesia',mode:'comedy',title:'',intro:true,introSeconds:2,narrate:true,narrator:"meme",faceHeight:47,transition:true,gap:.5,sound:'buzz',soundId:'',last:true,volume:75,fps:30,cpu:false};
type Options=typeof defaults;
type Props={order:Order;onOrder:(o:Order)=>void;original:ViralClip[];videoId:string;sourceTitle?:string;clips:ViralClip[];getWords:(clip:ViralClip)=>unknown};
const api='/api/comedy/';
function read(key:string){
 try{return JSON.parse(localStorage.getItem(key)||'null')}catch{return null}
}
async function response(r:Response){
 const data=await r.json();
 if(!r.ok)throw Error(typeof data.detail==='string'?data.detail:'Periksa durasi, teks dan pengaturan video.');
 return data;
}
export function ComedyDirector({order,onOrder,original,videoId,sourceTitle,clips,getWords}:Props){
 const storage='comedy-v1:'+JSON.stringify([videoId,original.map(c=>[c.start_time,c.end_time])]);
 const [saved]=useState(()=>read(storage));
 const [o,set]=useState<Options>(()=>{
  const previous=saved?.o;
  const options={...defaults,...previous};
  // Older drafts stored false even when the user had never chosen a voice.
  if(!saved?.voiceChoice && !previous?.narrate){
   options.narrate=true;
   options.narrator='meme';
  }else if(previous?.narrate && !previous.narrator)options.narrator='mac';
  if(!saved?.memePreset && options.narrator==='deadpan' && options.narrate)options.narrator='meme';
  return options;
 });
 const [draft,update]=useState<Row[]>(saved?.rows||[]);
 const fixed=order!=='auto';
 const rank=(row:Row)=>clips.findIndex(c=>c.start_time===row.origin && c.title.slice(0,350)===row.title);
 const rows=fixed?[...draft].sort((a,b)=>order==='time'?a.origin-b.origin:rank(a)-rank(b)):draft;
 const [game,setGame]=useState<string>(saved?.game||'');
 const [stage,status]=useState('');
 const [note,notify]=useState<string>(saved?.note||'');
 const [error,fail]=useState('');
 const [movie,show]=useState<{token:string;duration:number;index?:number;intro:boolean}>();
 const currentOrder=useRef(order);
 useEffect(()=>{currentOrder.current=order;show(undefined)},[order]);
 const control=useRef<AbortController|null>(null);
 const preview=useRef<HTMLVideoElement>(null);
 const title=o.title.trim()||[o.creator,o.language==='English'?'Plays':'Main',game||'Game'].join(' ').trim().slice(0,100);
 const playFromStart=async()=>{
  const player=preview.current;
  if(!player)return;
  try{
   player.currentTime=0;
   player.muted=false;
   if(player.volume===0)player.volume=1;
   await player.play();
  }catch{fail('Gunakan tombol putar pada video dan periksa ikon suara tab browser.')}
 };
 const meme=o.narrate&&o.narrator==='meme';
 const exact=meme&&title.trim().toLowerCase().replace(/\s+/g,' ')==='windah mount sumbing';
 const voiceLabel=!o.narrate?'Tanpa suara':exact?'Rekaman asli':meme?'Meme · AI':o.narrator==='deadpan'?'Pemuda · 1,35×':'Damayanti';
 const edit=(change:Partial<Options>)=>{set({...o,...change});show(undefined)};
 const change=(next:Row[])=>{update(next);show(undefined)};
 const patch=(i:number,part:Partial<Row>)=>change(rows.map((r,n)=>i===n?{...r,...part}:r));
 useEffect(()=>{try{localStorage.setItem(storage,JSON.stringify({o,rows:draft,game,note,voiceChoice:true,memePreset:true}))}catch{/* Optional draft */}},[storage,o,draft,game,note]);
 useEffect(()=>()=>control.current?.abort(),[]);
 useEffect(()=>{if(movie)preview.current?.scrollIntoView?.({behavior:'smooth',block:'center'})},[movie]);
 function shortenDraft(){
  const icons=['😭','🤣','😹','😸'];
  change(rows.map((r,i)=>{
   if(r.locked)return r;
   const words=r.caption.match(/[\p{L}\p{N}]+(?:[-'][\p{L}\p{N}]+)*/gu)??[];
   const icon=Array.from(r.caption).find(c=>icons.includes(c))??icons[i%icons.length];
   const short=words.length>=2?words.slice(0,3).join(' '):o.language==='English'?'Wait what':'Lah kok gitu';
   return {...r,caption:short+(o.emoji?' '+icon:'')};
  }));
 }
 function move(i:number,j:number){
  if(fixed||!rows[i]||!rows[j]||rows[i].locked||rows[j].locked||i===j)return;
  const free=rows.filter(r=>!r.locked);
  free.splice(free.indexOf(rows[j]),0,...free.splice(free.indexOf(rows[i]),1));
  change(rows.map(r=>r.locked?r:free.shift()!));
 }
 async function run(action:'plan'|'caption'|'export'|'intro'|'sound',index?:number,file?:File){
  if(control.current)return;
  const controller=new AbortController();
  control.current=controller;
  const uid=crypto.randomUUID();
  const signal=controller.signal;
  fail('');status('Menyiapkan…');
  const timer=window.setInterval(async()=>{
   try{const data=await fetch(api+'progress/'+uid,{signal}).then(response);if(!signal.aborted && control.current===controller)status(data.stage||'Memproses…')}catch{/* Next poll */}
  },1000);
  try{
   if(action==='sound'&&file){
    const body=new FormData();body.append('file',file);
    const result=await fetch(api+'sound',{body,method:'POST',signal}).then(response);
    edit({soundId:result.token,sound:'custom'});return;
   }
   const options={...o,reorder:!fixed&&o.reorder,title,sourceTitle:sourceTitle?.slice(0,350)||'',...(index===undefined?{}:{intro:false,transition:false})};
   const body=JSON.stringify({action,videoId,options,...(action==='plan'?{
    clips:clips.map(c=>({title:c.title.slice(0,350),start:c.start_time,end:c.end_time,words:getWords(c)})),
    cookies:/^[\w-]{11}$/.test(videoId)?getStoredCookies()||null:null
   }:{rows:action==="intro"?[]:index===undefined?rows:[rows[index]]})});
   const data=await fetch(api+'job/'+uid,{method:'POST',headers:{'Content-Type':'application/json'},body,signal}).then(response);
   if(action==='plan'){
    const next:Row[]=data.rows;
    rows.forEach((r,i)=>{
     if(!r.locked)return;
     const found=next.findIndex(x=>x.asset===r.asset);
     if(found>=0){next.splice(found,1);next.splice(i,0,r)}
    });
    change(next);setGame(data.game||'');
    notify((data.ai?'Momen dianalisis OpenAI.':'Analisis lokal. Periksa caption dari judul klip.')+
      (o.ai&&o.captions&&o.mode!=='dialogue'&&!data.polished?' Penulisan ulang caption gagal.':''));
   }else if(action==='caption'&&index!==undefined)patch(index,{caption:data.caption});
   else if(currentOrder.current===order)show({...data,index,intro:action==="intro"});
   else fail('Urutan berubah selama render. Render kembali untuk urutan terbaru.');
  }catch(e){if(!signal.aborted)fail(e instanceof Error?e.message:'Proses gagal')}
  finally{clearInterval(timer);control.current=null;status('')}
 }
 const toggle=(k:keyof Options,label:string)=><label><input type="checkbox" checked={!!o[k]} onChange={e=>edit({[k]:e.target.checked})}/>{label}</label>;
 const num=(k:keyof Options,label:string,min:number,max:number,step=1)=><label>{label}<input type="number" min={min} max={max} step={step} value={Number(o[k])} onChange={e=>edit({[k]:Number(e.target.value)})}/></label>;
 const invalid=rows.some(r=>r.end-r.start<.4||r.end>r.duration+.01||r.start<0);
 const seconds=rows.reduce((s,r)=>s+r.end-r.start,0)+(o.intro?o.introSeconds:0)+(o.transition?Math.max(0,rows.length-(o.last?0:1))*o.gap:0);
 return <section id="comedy-director">
 <header><strong>Comedy Director</strong><span>{clips.length} dipilih · 9∶16</span></header>
 <fieldset disabled={!!stage}>
 <div><label>Kreator<input value={o.creator} maxLength={70} onChange={e=>edit({creator:e.target.value})}/></label>
 {toggle('ai','Gunakan OpenAI')}</div>
 <small>{o.ai?'OpenAI menerima judul, dialog, dan data momen saat menyusun atau menulis ulang. Biaya API berlaku.':'Mode lokal memakai sinyal wajah dan audio serta judul klip.'}</small>
 <details open><summary>Momen & urutan</summary>
 <ClipOrder value={order} onChange={onOrder}/>
 {fixed&&<small>Urutan ini berlaku sampai ekspor, termasuk klip terkunci. Pilih Bawaan untuk menyusun manual atau dengan AI.</small>}
 <div>{toggle('trim','Trim otomatis')}{toggle('punchline','Cari punchline')}{toggle('hold','Tahan reaksi diam')}{!fixed&&toggle('reorder','Susun otomatis')}{toggle('callback','Hubungkan lelucon')}</div>
 {o.trim&&<div>{num('minimum','Min (d)',2,60)}{num('target','Target',2,60)}{num('maximum','Maks',2,60)}</div>}
 </details>
 <details open><summary>Caption & pembuka</summary>
 <div><select aria-label="Gaya caption" value={o.mode} onChange={e=>edit({mode:e.target.value})}><option value="comedy">Caption meme</option><option value="dialogue">Dialog saja</option><option value="hybrid">Meme + dialog</option></select>
 <select aria-label="Bahasa caption" value={o.language} onChange={e=>edit({language:e.target.value})}><option>Indonesia</option><option>English</option></select>
 {o.mode!=='dialogue'&&toggle('captions','Caption')}{toggle('emoji','Emoji 😭 🤣 😹 😸')}</div>
 {o.captions&&o.mode!=='dialogue'&&<small>Caption otomatis · 2–3 kata{o.emoji?' + satu emoji':''}. Edit manual tetap bebas.</small>}
 <div>{toggle('intro','Intro hitam')}{o.intro&&<>{num('introSeconds','Detik',.5,8,.1)}<label>Suara intro
 <select aria-label="Suara intro" value={o.narrate?o.narrator:'off'} onChange={e=>edit({narrate:e.target.value!=='off',narrator:e.target.value==='off'?o.narrator:e.target.value})}>
 <option value="off">Tanpa suara</option>
 <option value="meme">Meme · Referensi Windah</option>
 <option value="deadpan">Pemuda datar · AI · 1,35×</option>
 <option value="mac">Damayanti · macOS</option>
 </select></label></>}</div>
 {o.intro&&<input aria-label="Judul pembuka" maxLength={100} value={o.title} onChange={e=>edit({title:e.target.value})} placeholder={title}/>}
 {o.intro&&!game&&!o.title&&<small>Isi judul jika nama game belum terdeteksi.</small>}
 </details>
 {o.intro&&!o.narrate&&<small role="alert">Narasi mati. Intro dan hasil kompilasi akan dibuka tanpa suara.</small>}
 {o.intro&&meme&&<><small>{exact?'Rekaman asli dari video Anda · 2 detik · tanpa biaya TTS.':'Nada naik lalu turun · tempo sekitar 1,58× · jeda akhir 0,65 detik.'}</small>
 {!exact&&<button type="button" onClick={()=>edit({title:'Windah Mount Sumbing',introSeconds:2})}>Pakai judul & suara asli</button>}</>}
 {o.intro&&o.narrate&&<small>Intro mengikuti panjang narasi. {((meme&&!exact)||o.narrator==='deadpan')&&'Judul dikirim ke OpenAI saat preview intro atau render kompilasi, termasuk saat analisis AI mati. Biaya TTS berlaku. Suara AI dipakai ulang selama tersimpan di cache.'}</small>}
 {o.intro&&<button type="button" onClick={()=>run('intro')}>Preview intro · {voiceLabel}</button>}
 <details><summary>Transisi, facecam & kualitas</summary>
 <div>{toggle('transition','Jeda hitam')}{o.transition&&<>{num('gap','Detik',.1,2,.1)}{toggle('last','Tutup dengan jeda')}</>}</div>
 {o.transition&&<div><select aria-label="Efek suara" value={o.sound} onChange={e=>edit({sound:e.target.value})}><option value="buzz">Getar referensi</option><option value="silent">Senyap</option><option value="custom">Audio sendiri</option></select>
 {o.sound==='custom'&&<label>{o.soundId?'Ganti audio':'Unggah audio'}<input type="file" accept="audio/*" onChange={e=>{const f=e.target.files?.[0];if(f)void run('sound',undefined,f)}}/></label>}
 {o.sound!=='silent'&&<>{num('volume','Volume %',0,100)}<button type="button" disabled={o.sound==='custom'&&!o.soundId} onClick={()=>{
 const a=new Audio(api+'file/'+(o.sound==='buzz'?'buzz':o.soundId));a.volume=Math.min(1,Math.max(0,o.volume/100));a.play().then(()=>setTimeout(()=>a.pause(),o.gap*1000)).catch(()=>fail('Audio tidak tersedia.'));
 }}>Dengar</button></>}</div>}
 <div>{num('faceHeight','Facecam %',30,60)}<select aria-label="FPS" value={o.fps} onChange={e=>edit({fps:+e.target.value})}><option value={30}>30 fps</option><option value={60}>60 fps</option></select>{toggle('cpu','Gunakan CPU')}</div>
 </details>
 <button type="button" className="cd-main" disabled={!clips.length} onClick={()=>run('plan')}>{rows.length?'Susun ulang':'Buat timeline'} · {clips.length} klip</button>
 <small>Susun ulang menerapkan pengaturan analisis dan mengganti edit yang belum dikunci. Sumber tersimpan sementara selama 24 jam.</small>
 {note&&<small>{note}</small>}
 {rows.length>0&&<header><strong>Timeline · {rows.length} klip</strong><span>≈ {seconds.toFixed(1)} d</span></header>}
 {o.captions&&o.mode!=='dialogue'&&rows.some(r=>!r.locked)&&<details>
 <summary>Ringkas caption lama</summary>
 <small>Mengambil maksimal tiga kata pertama dan menyesuaikan emoji tanpa biaya API. Caption yang terkunci tetap sama.</small>
 <button type="button" onClick={shortenDraft}>Ringkas semua yang tidak terkunci</button>
 </details>}
 {rows.map((r,i)=><article key={r.asset} draggable={!fixed&&!r.locked&&!stage} onDragStart={e=>e.dataTransfer.setData('text/plain',String(i))} onDragOver={e=>e.preventDefault()} onDrop={e=>{e.preventDefault();if(!stage)move(parseInt(e.dataTransfer.getData('text/plain')),i)}}>
 <strong>{!fixed&&'⠿ '}{i+1} · {r.title}</strong>
 <small>Video asli · {stamp(r.origin+r.start)} – {stamp(r.origin+r.end)}</small>
 <div><button type="button" disabled={fixed||r.locked||!i||rows[i-1]?.locked} onClick={()=>move(i,i-1)}>↑</button><button type="button" disabled={fixed||r.locked||i===rows.length-1||rows[i+1]?.locked} onClick={()=>move(i,i+1)}>↓</button>
 <button type="button" aria-pressed={r.locked} onClick={()=>patch(i,{locked:!r.locked})}>{r.locked?'Buka kunci':'Kunci'}</button>
 <button type="button" disabled={r.locked} onClick={()=>change(rows.filter(x=>x!==r))}>Hapus</button>
 <button type="button" disabled={invalid} onClick={()=>run('export',i)}>Preview klip</button></div>
 <small>Punchline {r.punch} d · {r.why} {o.callback&&r.callback}</small>
 <fieldset disabled={r.locked}>
 {o.mode!=='dialogue'&&o.captions&&<><input aria-label={'Caption '+(i+1)} value={r.caption} maxLength={100} onChange={e=>patch(i,{caption:e.target.value})}/>
 {o.ai&&<button type="button" onClick={()=>run('caption',i)}>Tulis ulang dengan AI</button>}</>}
 <div>{(['start','end'] as const).map(k=><label key={k}>{k==='start'?'Mulai':'Akhir'}<input type="number" min={0} max={r.duration} step="0.01" value={r[k]} onChange={e=>patch(i,{[k]:+e.target.value})}/></label>)}<span>{(r.end-r.start).toFixed(2)} d</span></div>
 {(r.punch<r.start||r.punch>=r.end)&&<small>Punchline di luar trim.</small>}
 <details><summary>Framing · {r.face?'Wajah terdeteksi':'Periksa posisi kamera'}</summary><div>
 <select aria-label="Posisi kamera" value={r.camera} onChange={e=>patch(i,{camera:e.target.value})}><option value="auto">Otomatis</option><option value="tl">Kiri atas</option><option value="tr">Kanan atas</option><option value="bl">Kiri bawah</option><option value="br">Kanan bawah</option></select>
 <label>Zoom<input type="range" min=".6" max="1.8" step=".05" value={r.zoom??1} onChange={e=>patch(i,{zoom:+e.target.value})}/></label>
 <label>Fokus game<input type="range" min="0" max="100" value={r.focus??50} onChange={e=>patch(i,{focus:+e.target.value})}/></label>
 </div></details>
 </fieldset></article>)}
 {invalid&&<small role="alert">Periksa trim. Durasi minimum 0,4 detik dan akhir harus dalam klip.</small>}
 {!!rows.length&&<button type="button" className="cd-main" disabled={invalid} onClick={()=>run('export')}>Render & preview kompilasi</button>}
 </fieldset>
 {stage&&<header role="status">{stage}<button type="button" onClick={()=>control.current?.abort()}>Batalkan</button></header>}
 {error&&<p role="alert">{error}</p>}
 {movie&&<><small>{movie.intro?'Intro':movie.index===undefined?'Kompilasi':'Klip '+(movie.index+1)} · {movie.duration.toFixed(2)} d</small>
 {movie.index===undefined&&o.intro&&<strong>Intro · {voiceLabel}</strong>}
 <button type="button" className="cd-main" onClick={playFromStart}>{movie.intro&&!o.narrate?'Putar intro senyap':'Putar dari awal dengan suara'}</button>
 <video key={movie.token} ref={preview} controls playsInline src={api+'file/'+movie.token} onError={()=>fail('Preview tidak tersedia. Render kembali.')}/>
 {!movie.intro&&movie.index===undefined&&<a className="cd-main" href={api+'file/'+movie.token+'?download=true'} download>Unduh MP4 · 1080 × 1920</a>}</>}
 </section>
}
