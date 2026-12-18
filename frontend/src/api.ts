export type Key = 'area' | 'age_years' | 'window' | 'language';
export type Source = { turn_id: string; quote: string; created_at: string };
export type Candidate = {
  key: Key;
  value: string | number | null;
  strength: 'must' | 'prefer' | null;
  source: Source;
};
export type Fact = Candidate & { id: string };
export type Turn = {
  id: string;
  request_id: string;
  state: 'review' | 'clarify' | 'saved_search' | 'unsupported';
  base_revision: number;
  created_at: string;
  applied_revision: number | null;
  question: { key: Key; text: string; language: { value: 'en' | 'es'; source: Source } | null } | null;
  notice: string | null;
  proposals: Candidate[];
};
type Reason = { text: string; fact_id: string | null };
export type Match = {
  provider_id: string;
  name: string;
  checked_on: string;
  source_id: string;
  source_label: string;
  reasons: Reason[];
  checks: Reason[];
};
export type Conversation = {
  id: string;
  profile_revision: number;
  facts: Fact[];
  turns: Turn[];
  matches: { state: 'ready' | 'need_details'; documented: Match[]; verify: Match[] };
};

export class ApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message);
  }
}

export async function request<T>(path: string, body?: object): Promise<T> {
  const res = await fetch('/api/' + path, body === undefined ? {} : {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  }).catch(() => { throw new ApiError('The app could not reach the server. Try again.', 0); });
  const data = await res.json().catch(() => null);
  if (!res.ok || data === null) {
    throw new ApiError(data?.error?.message ?? 'The app could not reach the server. Try again.', res.status);
  }
  return data as T;
}
