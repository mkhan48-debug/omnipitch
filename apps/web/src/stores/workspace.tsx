import { createContext, useContext, useMemo, useReducer, type Dispatch, type PropsWithChildren } from 'react';

export type Route = 'command' | 'matches' | 'studio' | 'players' | 'coaching' | 'reports' | 'models';
export type InspectorTab = 'options' | 'context' | 'perception' | 'simulate';

export interface Assumptions {
  reactionTimeS: number;
  passSpeedMps: number;
  scanAngleDeg: number;
  scanDurationS: number;
  rolloutCount: number;
  seed: number;
}

interface WorkspaceState {
  workspaceId: string;
  route: Route;
  matchId: string | null;
  selectedEventId: string | null;
  selectedPlayerId: string | null;
  inspectorTab: InspectorTab;
  playing: boolean;
  clockMs: number;
  speed: number;
  assumptions: Assumptions;
}

type Action =
  | { type: 'route'; route: Route }
  | { type: 'select-match'; matchId: string }
  | { type: 'select-event'; eventId: string; playerId?: string | null; clockMs: number }
  | { type: 'select-player'; playerId: string }
  | { type: 'inspector'; tab: InspectorTab }
  | { type: 'playing'; playing: boolean }
  | { type: 'clock'; clockMs: number }
  | { type: 'speed'; speed: number }
  | { type: 'assumption'; key: keyof Assumptions; value: number }
  | { type: 'reset-assumptions' };

export const defaultAssumptions: Assumptions = {
  reactionTimeS: 0.65,
  passSpeedMps: 18,
  scanAngleDeg: 35,
  scanDurationS: 0.45,
  rolloutCount: 64,
  seed: 42
};

const initialState: WorkspaceState = {
  workspaceId: 'sample-workspace',
  route: 'studio',
  matchId: 'synthetic-rivermouth-northstar',
  selectedEventId: 'event-3104000',
  selectedPlayerId: 'home-8',
  inspectorTab: 'options',
  playing: false,
  clockMs: 1_864_000,
  speed: 1,
  assumptions: defaultAssumptions
};

function reducer(state: WorkspaceState, action: Action): WorkspaceState {
  switch (action.type) {
    case 'route': return { ...state, route: action.route };
    case 'select-match': return { ...state, matchId: action.matchId, route: 'studio' };
    case 'select-event': return { ...state, selectedEventId: action.eventId, selectedPlayerId: action.playerId ?? state.selectedPlayerId, clockMs: action.clockMs, playing: false };
    case 'select-player': return { ...state, selectedPlayerId: action.playerId };
    case 'inspector': return { ...state, inspectorTab: action.tab };
    case 'playing': return { ...state, playing: action.playing };
    case 'clock': return { ...state, clockMs: action.clockMs };
    case 'speed': return { ...state, speed: action.speed };
    case 'assumption': return { ...state, assumptions: { ...state.assumptions, [action.key]: action.value } };
    case 'reset-assumptions': return { ...state, assumptions: defaultAssumptions };
  }
}

const WorkspaceContext = createContext<{ state: WorkspaceState; dispatch: Dispatch<Action> } | null>(null);

export function WorkspaceProvider({ children }: PropsWithChildren) {
  const [state, dispatch] = useReducer(reducer, initialState);
  const value = useMemo(() => ({ state, dispatch }), [state]);
  return <WorkspaceContext.Provider value={value}>{children}</WorkspaceContext.Provider>;
}

export function useWorkspace() {
  const value = useContext(WorkspaceContext);
  if (!value) throw new Error('useWorkspace must be used inside WorkspaceProvider');
  return value;
}
