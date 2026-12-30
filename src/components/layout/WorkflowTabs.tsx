import React from 'react';
import {useLanguage} from '../../locales';
import { FileVideo, Film, Lock, RefreshCw, Scissors, Unlock, X } from 'lucide-react';
import type { AnalyzeResponse } from '../../types';

interface WorkflowTabsProps {
  workflowTab: 'source' | 'clips' | 'clipper';
  setWorkflowTab: (tab: 'source' | 'clips' | 'clipper') => void;
  result: AnalyzeResponse | null;
  loading: boolean;
  overallProgress: number;
  historyCount: number;
  markedClipsCount: number;
  isLocalhost: boolean;
  isDevUnlocked: boolean;
  onNavigateToClipper: () => void;
  onDeselectActiveVideo: () => void;
  onResetAdminStatus: () => void;
}

export const WorkflowTabs: React.FC<WorkflowTabsProps> = ({
  workflowTab,
  setWorkflowTab,
  result,
  loading,
  overallProgress,
  historyCount,
  markedClipsCount,
  isLocalhost,
  isDevUnlocked,
  onNavigateToClipper,
  onDeselectActiveVideo,
  onResetAdminStatus,
}) => {
  const id=useLanguage().language==="id";
  return (
    <>
      {/* Tester / Dev Mode Active Banner in Deployment */}
      {!isLocalhost && isDevUnlocked && (
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            flexWrap: 'wrap',
            padding: '0.45rem 0.85rem',
            background: 'rgba(16, 185, 129, 0.12)',
            border: '1.5px solid #10b981',
            borderRadius: 0,
            color: '#34d399',
            fontSize: '0.74rem',
            fontWeight: 700,
            marginBottom: '0.9rem',
            boxShadow: '0 0 12px rgba(16, 185, 129, 0.25)',
            gap: '0.6rem',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
            <Unlock size={14} color="#10b981" />
            <span>[MODE TESTER / DEVELOPER AKTIF] — Tab 03 Auto Clipper Terbuka di Deployment</span>
          </div>
          <button
            type="button"
            onClick={onResetAdminStatus}
            style={{
              background: 'linear-gradient(135deg, #ef4444, #dc2626)',
              border: '1px solid #b91c1c',
              color: '#fff',
              padding: '0.3rem 0.75rem',
              fontSize: '0.72rem',
              fontWeight: 700,
              borderRadius: 2,
              cursor: 'pointer',
              display: 'inline-flex',
              alignItems: 'center',
              gap: '0.35rem',
              boxShadow: '0 0 8px rgba(239, 68, 68, 0.35)',
            }}
            title="Kembali ke mode user biasa untuk menguji tampilan pemeliharaan"
          >
            <Lock size={12} color="#fff" />
            <span>Reset Status Admin (Tes Mode User Biasa)</span>
          </button>
        </div>
      )}

      <nav className="yc-workflow" aria-label={id?'Alur kerja':'Workflow'}>
        <button id="tab-step-source" type="button" aria-current={workflowTab==='source'?'step':undefined} onClick={()=>setWorkflowTab('source')}>
          <FileVideo size={17}/>{id?'Sumber':'Source'}
        </button>
        <button id="tab-step-clips" type="button" aria-current={workflowTab==='clips'?'step':undefined} onClick={()=>setWorkflowTab('clips')} disabled={!loading&&!result&&!historyCount} title={!result&&!historyCount?(id?'Analisis video terlebih dahulu':'Analyze a video first'):undefined}>
          {loading?<RefreshCw size={17} className="spinner-icon"/>:<Film size={17}/>}
          {loading?overallProgress+'%':result?(id?'Pilihan klip':'Clips'):(id?'Riwayat':'History')}
          {!loading&&!!(result?.clips?.length||historyCount)&&<b>{result?.clips?.length??historyCount}</b>}
        </button>
        <button id="tab-step-clipper" type="button" aria-current={workflowTab==='clipper'?'step':undefined} onClick={onNavigateToClipper} disabled={!result&&(isLocalhost||isDevUnlocked)}>
          <Scissors size={17}/>Studio{!!markedClipsCount&&<b>{markedClipsCount}</b>}
        </button>
      </nav>
      {result&&<div className="yc-current">
        <FileVideo size={16}/><span>{result.title}</span>
        <small>{result.clips?.length||0} {id?'klip':'clips'}</small>
        <button type="button" onClick={onDeselectActiveVideo} aria-label={id?'Tutup video':'Close video'}><X size={18}/></button>
      </div>}
    </>
  );
};
