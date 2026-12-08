export type StateFields = Record<string, { value: string; status: string; refs: number[]; pendingClaim?: string }>;

type ModelRole = 'planner' | 'executor';
export interface ToolCall { id: string; type?: string; function: { name: string; arguments: string } }
export interface InputMessage { role: string; content: string | null; tool_call_id?: string; tool_calls?: ToolCall[] }
export interface ModelResponse {
  text?: string | null; reasoning?: string; reasoning_content?: string; finish_reason?: string;
  model?: string; id?: string; seconds?: number; tool_calls?: ToolCall[];
  usage?: { prompt_tokens?: number; completion_tokens?: number; total_tokens?: number };
}

interface PlanUpdate { kind: 'initial' | 'revision'; steps: string[]; reason?: string }
export interface PlannerPlan extends PlanUpdate {
  feedback?: { id: number; kind?: 'request_help' | 'complete_stage'; summary: string; refs: number[] };
}

export type ChatMessage = { id: number; raw: unknown } & (
  | { kind: 'model'; role: ModelRole; messages: InputMessage[]; response?: ModelResponse; error?: string; plan?: PlannerPlan }
  | { kind: 'environment'; observationId?: number; action?: string; observation: string; dispatched?: boolean; valid?: boolean }
  | { kind: 'stage'; stageId: number; remaining?: number; observationId?: number; fields: StateFields }
  | { kind: 'state'; fields: StateFields }
  | { kind: 'error'; message: string }
);

export interface ReviewRun {
  id: string; title: string; goal: string; protocol: string; status: string;
  success: boolean; steps: number; stepLimit?: number; score: string; plannerCalls: number; executorCalls: number;
  tokens?: number; plannerModel?: string; executorModel?: string; messages: ChatMessage[]; raw: unknown;
}

interface LoggedField { value: string; status: string; evidence_refs: number[]; pending_claim?: string }
interface LiveEvent {
  event_id: number; stage_id: number; type: string; role?: ModelRole; error?: string;
  action?: string; observation?: string; observation_id?: number; dispatched?: boolean; valid?: boolean;
  messages?: InputMessage[]; response?: ModelResponse | null; remaining_environment_steps?: number;
  state_refs?: string[]; updates?: Record<string, LoggedField>;
  reason?: string; attempts?: { planner: number; executor: number }; real_environment_steps?: number;
  model_event_id?: number; plan_update?: PlanUpdate; report_event_id?: number;
  report_kind?: 'request_help' | 'complete_stage'; summary?: string; evidence_refs?: number[];
}
interface LiveInput {
  manifest: {
    benchmark: string; split?: string; task_id?: string;
    model_settings?: { planner?: { model: string }; executor?: { model: string } };
  };
  trial: {
    events: LiveEvent[]; workspace_id: string; goal: string; protocol_version: string;
    outcome?: { reason: string; success: boolean | null; reward: number | null };
    budgets: { executor_limit: number };
  };
}

function readFields(entries: Iterable<[string, LoggedField]>): StateFields {
  return Object.fromEntries(Array.from(entries, ([key, entry]) => [key, {
    value: entry.value, status: entry.status, refs: entry.evidence_refs, pendingClaim: entry.pending_claim,
  }]));
}

function readLive({ trial, manifest }: LiveInput): ReviewRun {
  const { events } = trial;
  const reports = new Map<number, LiveEvent>();
  const plansByCall = new Map<number, PlannerPlan>();
  for (const event of events) {
    if (event.type === 'executor_report') reports.set(event.event_id, event);
    if (event.type !== 'planner_decision' || event.model_event_id === undefined || !event.plan_update) continue;
    const report = event.report_event_id === undefined ? undefined : reports.get(event.report_event_id);
    const feedback = report?.summary ? {
      id: report.event_id, kind: report.report_kind, summary: report.summary, refs: report.evidence_refs ?? [],
    } : undefined;
    plansByCall.set(event.model_event_id, { ...event.plan_update, feedback });
  }
  const state = new Map<string, LoggedField>();
  const messages: ChatMessage[] = [];
  for (const event of events) {
    const base = { id: event.event_id, raw: event };
    switch (event.type) {
      case 'model_call':
        if (event.role) messages.push({ ...base, kind: 'model', role: event.role, messages: event.messages ?? [],
          response: event.response ?? undefined, error: event.error, plan: plansByCall.get(event.event_id) });
        break;
      case 'initial_observation':
      case 'tool_event':
        messages.push({ ...base, kind: 'environment', action: event.action ?? undefined, observation: event.observation ?? '',
          observationId: event.observation_id, dispatched: event.dispatched, valid: event.valid });
        break;
      case 'environment_state_updated': {
        const updates = Object.entries(event.updates ?? {});
        for (const [key, field] of updates) state.set(key, field);
        messages.push({ ...base, kind: 'state', fields: readFields(updates) });
        break;
      }
      case 'stage_started': {
        const fields = (event.state_refs ?? []).flatMap((key): [string, LoggedField][] => {
          const entry = state.get(key);
          return entry ? [[key, entry]] : [];
        });
        messages.push({ ...base, kind: 'stage', stageId: event.stage_id,
          remaining: event.remaining_environment_steps, observationId: event.observation_id, fields: readFields(fields) });
        break;
      }
      case 'decision_error':
      case 'runtime_error':
      case 'tool_error':
      case 'context_window_error':
        messages.push({ ...base, kind: 'error', message: event.error ?? event.type });
        break;
    }
  }

  const stop = events.find(event => event.type === 'stop');
  const calls = events.filter(event => event.type === 'model_call');
  const tokens = calls.map(event => event.response?.usage?.total_tokens);
  const benchmark = { alfworld: 'ALFWorld', sciworld: 'ScienceWorld', webshop: 'WebShop' }[manifest.benchmark] ?? manifest.benchmark;
  const task = manifest.benchmark === 'sciworld' ? manifest.task_id?.match(/\d+$/)?.[0] ?? manifest.task_id : manifest.task_id;
  const reason = trial.outcome?.reason ?? stop?.reason ?? '未结束';
  const reasons: Record<string, string> = {
    task_finish: trial.outcome?.success ? '原生成功' : '原生终局未成功',
    environment_limit: '环境错误步数达到上限', executor_budget: '环境动作预算耗尽',
    executor_call_budget: 'Executor 调用预算耗尽', planner_budget: 'Planner 调用预算耗尽',
    protocol_error: '协议错误', runtime_error: '运行错误',
  };
  return {
    id: trial.workspace_id, title: task ? `${benchmark} · ${task}` : benchmark, goal: trial.goal,
    protocol: trial.protocol_version, status: reasons[reason] ?? reason,
    success: trial.outcome?.success === true, stepLimit: trial.budgets.executor_limit,
    steps: stop?.real_environment_steps ?? events.filter(event =>
      event.dispatched && (event.type === 'tool_event' || event.type === 'tool_error')).length,
    score: trial.outcome?.reward?.toString() ?? '未评分',
    plannerCalls: stop?.attempts?.planner ?? calls.filter(event => event.role === 'planner').length,
    executorCalls: stop?.attempts?.executor ?? calls.filter(event => event.role === 'executor').length,
    tokens: tokens.every(token => token !== undefined) ? tokens.reduce<number>((sum, token) => sum + (token ?? 0), 0) : undefined,
    plannerModel: manifest.model_settings?.planner?.model, executorModel: manifest.model_settings?.executor?.model,
    messages, raw: { manifest, workspace_id: trial.workspace_id, budgets: trial.budgets, stop },
  };
}

export function readStageReview(payload: unknown): ReviewRun[] {
  const { runs } = payload as { runs: LiveInput[] };
  const reviewRuns = runs.map(readLive);
  const groups = new Map<string, ReviewRun[]>();
  for (const run of reviewRuns) {
    const group = groups.get(run.title);
    if (group) group.push(run);
    else groups.set(run.title, [run]);
  }
  for (const [title, group] of groups) {
    if (group.length > 1) group.forEach((run, index) => { run.title = `${title} · 第 ${index + 1} 次`; });
  }
  return reviewRuns;
}
