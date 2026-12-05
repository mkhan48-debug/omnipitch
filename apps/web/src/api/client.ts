import type { DecisionDetail, ImportJobAccepted, ImportManifest, JobDetail, MatchEvent, MatchSummary, Page, ScenarioRequest, ScenarioResult, TrackingFrame } from './types';

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly code: string,
    message: string,
    public readonly requestId?: string,
    public readonly details?: unknown
  ) { super(message); }
}

export interface ClientOptions {
  baseUrl?: string;
  workspaceId: string;
  getToken?: () => string | null | Promise<string | null>;
}

export class OmniPitchClient {
  private readonly baseUrl: string;
  constructor(private readonly options: ClientOptions) {
    this.baseUrl = (options.baseUrl ?? '/api/v1').replace(/\/$/, '');
  }

  private async request<T>(path: string, init: RequestInit = {}): Promise<T> {
    const token = await this.options.getToken?.();
    const requestId = crypto.randomUUID();
    const response = await fetch(`${this.baseUrl}${path}`, {
      ...init,
      headers: {
        Accept: 'application/json',
        'Content-Type': 'application/json',
        'X-Request-ID': requestId,
        'X-Workspace-ID': this.options.workspaceId,
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...(init.headers ?? {})
      }
    });
    const responseRequestId = response.headers.get('X-Request-ID') ?? requestId;
    if (!response.ok) {
      const body = await response.json().catch(() => ({})) as { code?: string; message?: string; detail?: unknown };
      throw new ApiError(response.status, body.code ?? 'request_failed', body.message ?? `Request failed (${response.status})`, responseRequestId, body.detail);
    }
    if (response.status === 204) return undefined as T;
    return response.json() as Promise<T>;
  }

  listMatches(params: { cursor?: string; team?: string; dateFrom?: string; dateTo?: string } = {}) {
    const query = new URLSearchParams(Object.entries(params).filter(([, value]) => Boolean(value)) as [string, string][]);
    return this.request<Page<MatchSummary>>(`/matches?${query}`);
  }
  getMatch(id: string) { return this.request<MatchSummary>(`/matches/${encodeURIComponent(id)}`); }
  getFrames(id: string, period: number, startMs: number, endMs: number) {
    const query = new URLSearchParams({ period: String(period), start_ms: String(startMs), end_ms: String(endMs) });
    return this.request<Page<TrackingFrame>>(`/matches/${encodeURIComponent(id)}/frames?${query}`);
  }
  getEvents(id: string, cursor?: string) {
    const query = cursor ? `?cursor=${encodeURIComponent(cursor)}` : '';
    return this.request<Page<MatchEvent>>(`/matches/${encodeURIComponent(id)}/events${query}`);
  }
  getDecision(id: string) { return this.request<DecisionDetail>(`/decisions/${encodeURIComponent(id)}`); }
  getJob(id: string) { return this.request<JobDetail>(`/jobs/${encodeURIComponent(id)}`); }
  createImport(input: ImportManifest, idempotencyKey = `import:${input.source_hash}:${Number(input.create_revision)}`) {
    return this.request<ImportJobAccepted>(`/workspaces/${encodeURIComponent(this.options.workspaceId)}/imports`, {
      method: 'POST',
      headers: { 'Idempotency-Key': idempotencyKey },
      body: JSON.stringify(input)
    });
  }
  createAnalysis(matchId: string, config: Record<string, unknown>, idempotencyKey = crypto.randomUUID()) {
    return this.request<JobDetail>(`/matches/${encodeURIComponent(matchId)}/analyses`, { method: 'POST', headers: { 'Idempotency-Key': idempotencyKey }, body: JSON.stringify({ config }) });
  }
  createScenario(decisionId: string, input: ScenarioRequest, idempotencyKey = crypto.randomUUID()) {
    return this.request<ScenarioResult>(`/decisions/${encodeURIComponent(decisionId)}/scenarios`, { method: 'POST', headers: { 'Idempotency-Key': idempotencyKey }, body: JSON.stringify(input) });
  }
  saveBookmark(input: Record<string, unknown>) { return this.request('/bookmarks', { method: 'POST', body: JSON.stringify(input) }); }
  createAssignment(input: Record<string, unknown>) { return this.request('/assignments', { method: 'POST', body: JSON.stringify(input) }); }
  createReport(input: Record<string, unknown>) { return this.request<JobDetail>('/reports', { method: 'POST', body: JSON.stringify(input) }); }
}
