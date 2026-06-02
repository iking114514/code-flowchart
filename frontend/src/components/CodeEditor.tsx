import type { Language } from '../types';

interface CodeEditorProps {
  language: Language;
  code: string;
  onChange: (code: string) => void;
}

export default function CodeEditor({ language: _language, code, onChange }: CodeEditorProps) {
  return (
    <textarea
      className="code-textarea"
      value={code}
      onChange={(e) => onChange(e.target.value)}
      spellCheck={false}
      style={{
        width: '100%',
        height: '100%',
        background: '#1e293b',
        color: '#e2e8f0',
        border: 'none',
        resize: 'none',
        padding: '16px',
        fontSize: '14px',
        fontFamily: "'Cascadia Code', 'Fira Code', 'Consolas', monospace",
        lineHeight: 1.6,
        outline: 'none',
      }}
    />
  );
}
