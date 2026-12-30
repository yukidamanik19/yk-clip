export type Word = { word: string; start: number; end: number; manual?: boolean };
export type Draft = {
  engine: string; warnings: string[]; words: Word[]; original: Word[]; previous?: Word[];
  correction?: string;
};
export const labels = {
  auto: 'Auto AI Subtitle Correction',
  slang: 'Pertahankan bahasa gaul',
  mixed: 'Pertahankan bahasa campuran',
  expression: 'Pertahankan ekspresi dan pengulangan',
  protect: 'Lindungi edit manual',
  fallback: 'Lanjutkan dengan draf jika API gagal',
  cache: 'Gunakan kembali hasil koreksi',
};
export type Options = Record<keyof typeof labels, boolean>;
export const optionKeys = Object.keys(labels) as (keyof Options)[];
export const prefKey = 'studio-auto-correction-v1';

export function loadOptions(): Options {
  let stored: Partial<Options> = {};
  try { stored = JSON.parse(localStorage.getItem(prefKey) || '{}') || {}; } catch { /* Defaults */ }
  return Object.fromEntries(optionKeys.map(k => [k, stored[k] !== false])) as Options;
}

type Request = {
  words: string[]; glossary: string; locked: number[];
  preserve_slang: boolean; preserve_mixed: boolean; preserve_expression: boolean;
};
type Send = (request: Request) => Promise<{words: string[]}>;

export async function correctDraft(draft: Draft, terms: string, options: Options, send: Send, force = false) {
  // Older drafts have no edit flags. Treat changed words as manual until explicitly regenerated.
  const words = draft.words.map((w, i) => ({
    ...w, manual: w.manual ?? (draft.original[i]?.word !== w.word),
  }));
  const locked = options.protect ? words.flatMap((w, i) => w.manual ? [i] : []) : [];
  const signature = JSON.stringify(['gpt-4o-mini-v1', options.slang, options.mixed,
    options.expression, options.protect, terms]);
  // An edit removes the signature. Styling, trim-independent layout and export options do not.
  if (!words.length || locked.length === words.length) return {draft, status: 'Dilewati'};
  if (!force && options.cache && draft.correction === signature) return {draft, status: 'Cache'};
  const result = await send({
    words: words.map(w => w.word), glossary: terms, locked,
    preserve_slang: options.slang, preserve_mixed: options.mixed, preserve_expression: options.expression,
  });
  if (!Array.isArray(result?.words) || result.words.length !== words.length ||
      result.words.some((t, i) => typeof t !== 'string' || !t.trim() || t.length > 100 ||
        /[{}\\\r\n]/.test(t) || (t !== words[i].word && /\s/.test(t)))) {
    throw new Error('Hasil koreksi tidak valid.');
  }
  const revised = words.map((w, i) => locked.includes(i) ? w : {...w, word: result.words[i]});
  const count = revised.filter((w,i) => w.word !== words[i].word).length;
  const next = {...draft, words: revised, previous: count ? draft.words : draft.previous,
    correction: options.cache ? signature : undefined};
  return {draft: next, status: count ? count + ' kata diperbaiki' : 'Sudah diperiksa'};
}
