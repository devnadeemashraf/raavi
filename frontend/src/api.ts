export type Language = 'ur' | 'hi' | 'en';
export type Style =
  | 'main'
  | 'soft'
  | 'lively'
  | 'reverent'
  | 'calm'
  | 'tense'
  | 'mocking'
  | 'intense';
export type Quality = 'fast' | 'balanced' | 'best';
export type BedChoice = 'hum' | 'file' | 'none';
export type Status = 'queued' | 'running' | 'done' | 'failed' | 'cancelled';

export interface AppStatus {
  ready: boolean;
  step: string;
  progress: number;
  error: string;
  device: 'cuda' | 'cpu';
}

export interface Moods {
  moods: { style: Style; label: string; direction: string }[];
  /** The one line that is read in every mood. */
  lines: Record<Language, string>;
  roman: string;
}

export interface Voice {
  id: string;
  name: string;
  language: Language;
  clips: Partial<Record<Style, { transcript: string; seconds: number }>>;
}

export interface Project {
  id: string;
  name: string;
  voice_id: string;
  quality: Quality;
  speed: number;
  bed: BedChoice;
  pronunciations: Record<string, string>;
}

export interface Effect {
  kind: 'transition' | 'foley';
  description: string;
  options: string[];
  titles: string[];
  chosen: number;
  enabled: boolean;
}

export interface Line {
  text: string;
  style: Style;
  effects: Effect[];
  status: Status;
  pronunciation: number | null;
  similarity: number | null;
  weak_words: string[];
  heard: string;
  takes: number;
  version: number;
}

export interface Episode {
  id: string;
  project_id: string;
  title: string;
  lines: Line[];
  status: Status;
  stage: '' | 'voice' | 'sounds' | 'mix';
  progress: number;
  error: string;
  seconds: number;
  version: number;
  created: number;
}

export interface Sheet {
  title: string;
  chunks: { cues: unknown[] }[];
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const isForm = body instanceof FormData;
  const response = await fetch(`/api${path}`, {
    method,
    body: isForm ? body : body === undefined ? undefined : JSON.stringify(body),
    headers: body === undefined || isForm ? undefined : { 'Content-Type': 'application/json' },
  });
  if (!response.ok) {
    const problem = await response.json().catch(() => null);
    const detail = problem?.detail;
    throw new Error(typeof detail === 'string' ? detail : `Request failed (${response.status})`);
  }
  const text = await response.text();
  return (text ? JSON.parse(text) : undefined) as T;
}

function form(fields: Record<string, string | File | File[]>): FormData {
  const data = new FormData();
  for (const [name, value] of Object.entries(fields)) {
    [value].flat().forEach((item) => data.append(name, item));
  }
  return data;
}

export const api = {
  status: () => request<AppStatus>('GET', '/status'),
  retrySetup: () => request<void>('POST', '/setup'),

  moods: () => request<Moods>('GET', '/moods'),
  voices: () => request<Voice[]>('GET', '/voices'),
  /** With reading, the file is a recording of the app's own line. */
  addVoice: (name: string, language: Language, files: File[], reading: boolean) =>
    request<Voice>('POST', '/voices', form({ name, language, files, reading: String(reading) })),
  addVoiceClip: (id: string, style: Style, files: File[], reading: boolean) =>
    request<Voice>(
      'POST',
      `/voices/${id}/clips/${style}`,
      form({ files, reading: String(reading) }),
    ),
  changeVoice: (id: string, change: { name: string; transcripts: Partial<Record<Style, string>> }) =>
    request<Voice>('PATCH', `/voices/${id}`, change),
  deleteVoice: (id: string) => request<void>('DELETE', `/voices/${id}`),

  projects: () => request<Project[]>('GET', '/projects'),
  addProject: (name: string) => request<Project>('POST', '/projects', { name }),
  changeProject: ({ id, ...change }: Project) =>
    request<Project>('PATCH', `/projects/${id}`, change),
  deleteProject: (id: string) => request<void>('DELETE', `/projects/${id}`),
  uploadBed: (id: string, file: File) =>
    request<Project>('PUT', `/projects/${id}/bed`, form({ file })),

  readSheet: (script: string) => request<Sheet>('POST', '/sheet', { script }),
  episodes: (projectId: string) => request<Episode[]>('GET', `/projects/${projectId}/episodes`),
  addEpisode: (projectId: string, script: string) =>
    request<Episode>('POST', `/projects/${projectId}/episodes`, { script }),
  cancelEpisode: (id: string) => request<void>('POST', `/episodes/${id}/cancel`),
  mixAgain: (id: string) => request<Episode>('POST', `/episodes/${id}/mix`),
  openFolder: (id: string) => request<void>('POST', `/episodes/${id}/open`),
  deleteEpisode: (id: string) => request<void>('DELETE', `/episodes/${id}`),
  recordLine: (id: string, line: number, text: string) =>
    request<Episode>('POST', `/episodes/${id}/lines/${line}`, { text }),
  changeEffect: (id: string, line: number, effect: number, chosen: number, enabled: boolean) =>
    request<Episode>('PATCH', `/episodes/${id}/lines/${line}/effects/${effect}`, {
      chosen,
      enabled,
    }),
};

export const audioUrl = {
  example: (style: Style) => `/api/moods/${style}/example`,
  voice: (voice: Voice, style: Style) =>
    `/api/voices/${voice.id}/clips/${style}?v=${voice.clips[style]?.seconds}`,
  episode: (episode: Episode) => `/api/episodes/${episode.id}/audio?v=${episode.version}`,
  line: (episode: Episode, index: number) =>
    `/api/episodes/${episode.id}/lines/${index}/audio?v=${episode.lines[index].version}`,
  sound: (id: string) => `/api/sounds/${id}`,
};

export const isBusy = ({ status }: Episode) => status === 'queued' || status === 'running';
