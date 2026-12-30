export const studioKey = 'clip_studio_options_v1';
export const profiles = [
  ['windah', 'Windah Basudara', 'Gimik, karma instan, tatapan kamera dan jeda setelah kejadian absurd.'],
  ['gaming', 'Gaming', 'Pertahankan tantangan, aksi penentu dan reaksi pemain.'],
  ['reaction', 'Reaction', 'Hubungkan pemicu visual dengan respons kreator.'],
  ['podcast', 'Podcast', 'Pertahankan pertanyaan, konteks dan jawaban lengkap.'],
  ['education', 'Edukasi', 'Cari masalah, penjelasan, contoh dan solusi.'],
  ['general', 'Umum', 'Cerita mandiri dengan pembuka dan akhir yang jelas.'],
];
export function readStudio() {
  const defaults = { creator_profile: 'windah', visual_scan: true, face_region: 'auto', preview_youtube: false, vision_limit: 0 };
  try {
    return {...defaults, ...JSON.parse(localStorage.getItem(studioKey) || '{}')} as typeof defaults;
  } catch { return defaults; }
}
