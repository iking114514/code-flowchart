import axios from 'axios';
import type { ParseResponse, Language } from '../types';

const API_BASE = '';

export async function parseCode(
  language: Language,
  code: string
): Promise<ParseResponse> {
  const { data } = await axios.post<ParseResponse>(`${API_BASE}/api/parse`, {
    language,
    code,
  });
  return data;
}
