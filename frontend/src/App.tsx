import { useState, useCallback } from 'react';
import CodeEditor from './components/CodeEditor';
import FlowchartView from './components/FlowchartView';
import Toolbar from './components/Toolbar';
import { parseCode } from './api';
import type { Language, FlowchartData } from './types';
import { SAMPLE_CODE } from './types';
import './App.css';

export default function App() {
  const [language, setLanguage] = useState<Language>('python');
  const [code, setCode] = useState(SAMPLE_CODE.python);
  const [flowchart, setFlowchart] = useState<FlowchartData | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleLanguageChange = useCallback((lang: Language) => {
    setLanguage(lang);
    // Load sample code for the new language if no custom code exists
    const samples = Object.values(SAMPLE_CODE);
    if (samples.includes(code)) {
      setCode(SAMPLE_CODE[lang]);
    }
  }, [code]);

  const handleGenerate = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await parseCode(language, code);
      if (result.success && result.flowchart) {
        setFlowchart(result.flowchart);
        setError(null);
      } else {
        setFlowchart(null);
        setError(result.error || 'Unknown parse error');
      }
    } catch (err: unknown) {
      setFlowchart(null);
      const message = err instanceof Error ? err.message
        : (typeof err === 'object' && err !== null && 'message' in err)
        ? String((err as { message: unknown }).message)
        : 'Failed to connect to server';
      setError(message);
    } finally {
      setLoading(false);
    }
  }, [language, code]);

  return (
    <div className="app">
      <Toolbar
        language={language}
        onLanguageChange={handleLanguageChange}
        onGenerate={handleGenerate}
        generating={loading}
      />
      <div className="main-content">
        <div className="panel panel-left">
          <CodeEditor
            language={language}
            code={code}
            onChange={setCode}
          />
        </div>
        <div className="panel panel-right">
          <FlowchartView
            data={flowchart}
            loading={loading}
            error={error}
          />
        </div>
      </div>
    </div>
  );
}
