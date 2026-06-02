import type { Language } from '../types';
import { LANGUAGE_LABELS } from '../types';

interface ToolbarProps {
  language: Language;
  onLanguageChange: (lang: Language) => void;
  onGenerate: () => void;
  generating: boolean;
}

export default function Toolbar({
  language,
  onLanguageChange,
  onGenerate,
  generating,
}: ToolbarProps) {
  const languages: Language[] = ['python', 'c', 'cpp', 'java'];

  return (
    <div className="toolbar">
      <div className="toolbar-left">
        <span className="toolbar-title">📊 Code Flowchart</span>
      </div>
      <div className="toolbar-center">
        <div className="language-selector">
          {languages.map((lang) => (
            <button
              key={lang}
              className={`lang-btn ${language === lang ? 'active' : ''}`}
              onClick={() => onLanguageChange(lang)}
            >
              {LANGUAGE_LABELS[lang]}
            </button>
          ))}
        </div>
      </div>
      <div className="toolbar-right">
        <button
          className="generate-btn"
          onClick={onGenerate}
          disabled={generating}
        >
          {generating ? '⏳ Parsing...' : '⚡ Generate'}
        </button>
      </div>
    </div>
  );
}
