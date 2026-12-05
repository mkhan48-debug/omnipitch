export type CapabilityTier = 'events' | 'tracking' | 'tracking_pose' | 'validated_observation';
export type JobState = 'queued' | 'running' | 'succeeded' | 'failed' | 'cancelled';
export type EvidenceKind = 'measured' | 'estimated' | 'simulated' | 'unavailable';

export interface QualitySummary {
  trackingCoverage: number | null;
  poseCoverage: number | null;
  eventCoverage: number | null;
  warnings: string[];
  eligibility: Record<string, { eligible: boolean; reason?: string }>;
}

export interface MatchSummary {
  id: string;
  workspaceId: string;
  provider: string;
  sourceMatchId: string;
  kickoffUtc: string;
  competition?: string;
  homeTeam: string;
  awayTeam: string;
  pitchLengthM: number;
  pitchWidthM: number;
  revision: number;
  sourceHash: string;
  capability: CapabilityTier;
  analysisVersion?: string;
  importStatus: JobState;
  quality: QualitySummary;
  synthetic?: boolean;
}

export interface TrackingEntity {
  entityId: string;
  entityType: 'player' | 'ball';
  teamId?: string | null;
  shirtNumber?: number | null;
  xM: number | null;
  yM: number | null;
  zM?: number | null;
  observed: boolean;
  interpolated: boolean;
  quality: number | null;
}

export interface TrackingFrame {
  period: number;
  tMs: number;
  entities: TrackingEntity[];
}

export interface MatchEvent {
  id: string;
  period: number;
  startMs: number;
  endMs?: number | null;
  type: string;
  actorId?: string | null;
  receiverId?: string | null;
  outcome?: string | null;
  source: string;
  confidence: number | null;
  eligibility: { eligible: boolean; reasons: string[] };
}

export interface Estimate<T> {
  value: T | null;
  kind: EvidenceKind;
  unit?: string;
  lower?: number | null;
  upper?: number | null;
  coverage?: number | null;
  modelVersion: string;
  reason?: string;
}

export interface ActionOption {
  id: string;
  actionType: 'pass' | 'hold' | 'dribble' | 'shoot';
  targetId?: string | null;
  actual: boolean;
  supported: boolean;
  reason?: string;
  completion: Estimate<number>;
  turnoverRisk: Estimate<number>;
  utility: Estimate<number>;
  geometry: { distanceM?: number; laneClearanceM?: number; travelTimeS?: number };
}

export interface DecisionDetail {
  id: string;
  matchRevision: string;
  period: number;
  decisionTMs: number;
  playerId: string;
  capability: CapabilityTier;
  analysisVersion: string;
  actualAction: ActionOption | null;
  alternatives: ActionOption[];
  orientation: Estimate<number>;
  visibility: Estimate<Record<string, number>>;
  scanValue: Estimate<number>;
  evidenceRefs: string[];
  warnings: string[];
}

export interface JobDetail {
  id: string;
  state: JobState;
  progress: number;
  errorCode?: string | null;
  message?: string | null;
  retryable: boolean;
  resultRef?: string | null;
}

export interface ImportManifest {
  provider: string;
  source_match_id: string;
  source_hash: string;
  source_asset_key: string;
  schema_version: string;
  kickoff_utc: string;
  competition?: string;
  home_team: string;
  away_team: string;
  pitch_length_m: number;
  pitch_width_m: number;
  attribution: string;
  authorized: boolean;
  terms_confirmed: boolean;
  create_revision: boolean;
}

export interface ImportJobAccepted {
  job_id: string | null;
  match_id?: string;
  status: JobState;
  reused: boolean;
  queue_published?: boolean;
  message?: string;
}

export interface Page<T> { items: T[]; nextCursor?: string | null; total?: number; }

export interface ScenarioRequest {
  changedActionId?: string;
  reactionTimeS: number;
  passSpeedMps: number;
  scanAngleDeg: number;
  scanDurationS: number;
  rolloutCount: number;
  seed: number;
}

export interface ScenarioResult {
  id: string;
  state: JobState;
  simulated: true;
  simulatorVersion: string;
  seed: number;
  metrics: Record<string, Estimate<number>>;
  warnings: string[];
}
