import React from 'react';
import { Cookie, Trash2, RefreshCw, X } from 'lucide-react';
import { LanguageSwitcher } from '../LanguageSwitcher';
import { useLanguage } from '../../locales';

interface AppHeaderProps {
  toastMessage: string | null;
  onCloseToast: () => void;
  hasCookies: boolean;
  onOpenCookiesModal: () => void;
  allowAppUpdates: boolean;
  isClearingGlobalTemp: boolean;
  onOpenGlobalClearModal: () => void;
  onOpenUpdateModal: () => void;
}

export const AppHeader: React.FC<AppHeaderProps> = ({
  toastMessage,
  onCloseToast,
  hasCookies,
  onOpenCookiesModal,
  allowAppUpdates,
  isClearingGlobalTemp,
  onOpenGlobalClearModal,
  onOpenUpdateModal,
}) => {
  const { t } = useLanguage();

  return (
    <>
      {/* Toast Notification */}
      {toastMessage && (
        <div className="toast-msg" role="status" aria-live="polite">
          <span className="toast-text">{toastMessage}</span>
          <button type="button" onClick={onCloseToast} aria-label="Tutup"><X size={16}/></button>
        </div>
      )}
      <div className="yc-brand"><img src="/favicon.svg" width="36" height="36" alt=""/>YK Clip</div>
      <div className="yc-tools">
        <button type="button" aria-label={t.header.cookiesBtn} title={hasCookies ? t.header.cookiesTooltipActive : t.header.cookiesTooltipSetup} onClick={onOpenCookiesModal} className={hasCookies?'configured':''}><Cookie size={18}/></button>
        {allowAppUpdates&&<>
          <button type="button" aria-label={t.header.clearTempBtn} title={t.header.clearTempTooltip} onClick={onOpenGlobalClearModal} disabled={isClearingGlobalTemp}><Trash2 size={17}/></button>
          <button type="button" aria-label={t.header.updateBtn} title={t.header.updateBtnTooltip} onClick={onOpenUpdateModal}><RefreshCw size={16}/></button>
        </>}
        <LanguageSwitcher/>
        <a href="https://github.com/yukidamanik19" target="_blank" rel="noopener noreferrer" title="Yuki Resky Damanik (@yukidamanik19)" aria-label="GitHub Yuki Resky Damanik">YD</a>
      </div>
    </>
  );
};
