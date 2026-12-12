import { useEffect, useState } from 'react';
import type { InputMessage, ModelResponse } from './stageReview';

export const arms = ['replan-action', 'replan-tool', 'executor-only'] as const;
const plannerModelArms = ['deepseek-text', 'qwen-text', 'current-control'] as const;
export const ruleArms = ['rules-only', 'rules-mpo'] as const;
export type Arm = typeof arms[number] | typeof plannerModelArms[number] | typeof ruleArms[number] | 'mpo-initial' | 'family-rules';
export type TrajectoryFilter = 'all' | 'replan' | 'revision';
export const armLabels: Record<Arm, string> = {
  'replan-action': '文本动作',
  'replan-tool': '原生工具',
  'executor-only': '无规划',
  'deepseek-text': 'DeepSeek Planner',
  'current-control': '最新无规划',
  'qwen-text': 'Qwen Planner',
  'mpo-initial': 'MPO 初始规划',
  'family-rules': '操作提示＋题型规则',
  'rules-only': '仅判分规则',
  'rules-mpo': '判分规则＋MPO',
};

export function armLabel(arm: Arm, benchmark: ChannelReview['benchmark']) {
  if (benchmark === 'sciworld' && arm === 'rules-only') return '仅操作提示';
  if (benchmark === 'sciworld' && arm === 'rules-mpo') return '操作提示＋MPO';
  return armLabels[arm];
}

export type Outcome = { success: boolean | null; reward: number | null; reason: string };
export const keepReviewAttempt = 'keep-suffix';
export const keepFollowupAttempt = 'keep-followup';
type KeepContinuation = { trace: string; outcome: Outcome; fork_event_id: number; environment_steps: number };
type Usage = { calls: number; calls_with_token_usage: number; total_tokens?: number;
  prompt_tokens?: number; completion_tokens?: number };
type Cost = {
  environment_steps: number; archived_attempts: number; planner: Usage; executor: Usage;
};
type Replanning = {
  executor_trials: number; trials_with_first_call_request: number; requests_before_first_action: number;
  requests: number; literal_placeholder_requests: number; requests_without_summary: number;
  keep_decisions: number; revision_decisions: number; invalid_action_replies: number;
  protocol_errors?: Record<string, Record<string, number>>;
};
type Provenance = {
  run: string; protocol_version: string; finished_at: string;
  models: { executor: { model: string }; planner?: { model: string } };
  budgets: { executor_limit: number; executor_call_limit: number; planner_limit: number | null };
};
type ArmSummary = {
  results: { terminal: number; success: number; failure: number; unscored: number; mean_native_score?: number | null };
  cost: Cost; replanning: Replanning; provenance: Provenance;
  stop_reasons: Record<string, number>;
};
type Recovery = {
  previous_attempt: number; next_attempt: number; error: string;
  role: 'planner' | 'executor'; archived: string; final_error?: string;
  method?: 'resume_unanswered_request' | 'restart_variation'; event_id?: number; previous_event_id?: number;
  previous_cause?: MissingCause;
};
type MissingCause = {
  kind: 'api' | 'model_output' | 'runtime'; error: string; event_id: number; environment_steps: number;
  model_event_id?: number; phase?: 'initial_planner' | 'replanner' | 'executor'; response_received?: boolean;
  finish_reason?: string | null; completion_tokens?: number | null; output_limit?: number;
};
type ArmTrial = {
  outcome: Outcome; cost: Cost; trace: string; attempts: { kind: string; path: string }[];
  missing_cause?: MissingCause; transport_retries?: { count: number; path: string };
  replanning?: Pick<Replanning, 'requests'>;
  delivered_revisions?: Record<string, { decision_event_id: number; executor_event_id: number }[]>;
  source_condition?: string; recovery?: Recovery;
  original_outcome?: Outcome;
  scored_attempt?: typeof keepReviewAttempt | typeof keepFollowupAttempt;
  keep_review?: KeepContinuation;
  keep_followup?: KeepContinuation & { prefix_environment_steps: number };
};
type Pair = {
  left: Arm; right: Arm; scored_pairs: number; wins: Partial<Record<Arm, number>>; ties: number;
  success_rate_delta: number | null; task_bootstrap_95_percent_interval: [number, number] | null;
  full_split_missing_outcome_bounds: [number, number];
  matched_executor_trials?: number; first_call_requests?: Partial<Record<Arm, number>>;
};
type RuleGroup = { size: number; with_rules: Pair & { successes: Record<typeof ruleArms[number], number> };
  original: Pair & { successes: Record<'current-control' | 'mpo-initial', number> } };
export type TaskReview = { id: string; goal: string; gamefile?: string; subtask_name?: string;
  variation_idx?: number; initial_match_to_control?: Partial<Record<Arm, boolean | null>>; operation_hint_initial_match?: boolean | null; family_initial_match?: boolean | null;
  conditions: Record<Arm, ArmTrial> };
export type ChannelReview = {
  schema_version: 1; benchmark: 'alfworld' | 'sciworld'; split: 'test'; task_count: number; fixture: boolean; terminal_coverage: number;
  review_kind?: 'planner-model'; condition_order?: Arm[];
  mpo_matched_initial?: { task_count: number; pair: Pair | null };
  provider_quota_switches?: { at: string; from: string; to: string | null; reason: string;
    http_status: number; model: string; evidence: string }[];
  family_rule_comparison?: {
    common: { n: number; differences: { net: number }[] };
  };
  scoring_rule_comparison?: { rules: string; focus_task_ids?: string[]; groups: { all: RuleGroup } &
    Partial<Record<'focus' | 'clean' | 'cool' | 'other' | 'matched_initial', RuleGroup>> };
  conditions: Record<Arm, ArmSummary>; pairwise: Pair[]; tasks: TaskReview[];
};

export const benchmarkLabel = (review: ChannelReview) => review.benchmark === 'sciworld' ? 'ScienceWorld' : 'ALFWorld';

export function scrollToReviewTarget(target: HTMLElement) {
  target.scrollIntoView({ behavior: 'instant' });
  const event = target.closest<HTMLElement>('.cr-message-row');
  if (!event) return;
  event.focus({ preventScroll: true });
  // Comparisons scroll inside each column. Keep the group label above the selected event.
  event.closest(':is(.cr-lanes-compare, .cr-lanes-pair) .cr-lane')?.scrollIntoView({ behavior: 'instant' });
}

export function reviewArms(review: ChannelReview): readonly Arm[] {
  return review.condition_order ?? (review.review_kind === 'planner-model' ? plannerModelArms : arms);
}

export function archivedAttempts(trial: ArmTrial) {
  const recovery = trial.recovery;
  if (!recovery || trial.attempts.some(attempt => attempt.path === recovery.archived)) return trial.attempts;
  return [...trial.attempts, { kind: `${recovery.previous_attempt}-api-missing`, path: recovery.archived }];
}

export function scoredTracePath(trial: ArmTrial) {
  if (trial.scored_attempt === keepFollowupAttempt) return trial.keep_followup?.trace ?? trial.trace;
  if (trial.scored_attempt === keepReviewAttempt) return trial.keep_review?.trace ?? trial.trace;
  return trial.trace;
}

export type TraceEvent = {
  event_id: number; type: string; role?: 'planner' | 'executor'; messages?: InputMessage[];
  request_options?: { tools?: unknown[] }; response?: ModelResponse | null; error?: string | null;
  action?: string | null; observation?: string; observation_id?: number; dispatched?: boolean; valid?: boolean;
  available_actions?: string[]; plan_action?: string; decision?: string; instruction?: string;
  plan_update?: { kind: string; steps: string[] }; report_kind?: string; summary?: string; evidence_refs?: number[];
  environment_steps?: number; reason?: string; real_environment_steps?: number;
  model_event_id?: number; attempts?: { planner?: number; executor?: number };
};
export type ReviewTrace = { task_id: string; condition: string; outcome: Outcome | null; events: TraceEvent[] };

type Document<T> = { status: 'loading' } | { status: 'loaded'; value: T } | { status: 'error'; message: string };

export function useReviewDocument<T>(url: string) {
  const [result, setResult] = useState<{ url: string; document: Document<T> }>({ url, document: { status: 'loading' } });
  useEffect(() => {
    const controller = new AbortController();
    fetch(url, { signal: controller.signal }).then(async response => {
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const value = await response.json() as T;
      setResult({ url, document: { status: 'loaded', value } });
    }).catch((error: unknown) => {
      if (controller.signal.aborted) return;
      setResult({ url, document: { status: 'error', message: error instanceof Error ? error.message : String(error) } });
    });
    return () => controller.abort();
  }, [url]);
  return result.url === url ? result.document : { status: 'loading' } as const;
}

export const integer = new Intl.NumberFormat('zh-CN');
const percent = new Intl.NumberFormat('zh-CN', { style: 'percent', maximumFractionDigits: 1 });
const signed = new Intl.NumberFormat('zh-CN', { signDisplay: 'exceptZero', maximumFractionDigits: 2 });
export const rate = (successes: number, total: number) => total ? percent.format(successes / total) : '—';
export const percentagePoints = (value: number | null) => value === null ? '—' : signed.format(value * 100);
export const totalTokens = (cost: Cost) => (cost.executor.total_tokens ?? 0) + (cost.planner.total_tokens ?? 0);
export const unreportedCalls = (cost: Cost) => cost.planner.calls + cost.executor.calls
  - cost.planner.calls_with_token_usage - cost.executor.calls_with_token_usage;
export const outcomeLabel = (outcome: Outcome | null) => outcome === null ? '未结束'
  : outcome.success === null ? '缺评' : outcome.success ? '成功' : '失败';
export const eventAnchor = (arm: Arm, eventId: number) => `${arm}-event-${eventId}`;

export const reasonLabels: Record<string, string> = {
  task_finish: '环境终局', executor_budget: '环境动作耗尽', executor_call_budget: 'Executor 调用耗尽',
  planner_budget: 'Planner 调用耗尽', environment_limit: '环境错误步数达到上限',
  protocol_error: '协议错误', runtime_error: '运行错误',
};

export function trajectoryLink(task?: string, selectedArms: readonly Arm[] = [], attempt?: string,
  filter: TrajectoryFilter = 'all', results?: URLSearchParams) {
  const params = new URLSearchParams();
  if (task !== undefined) params.set('task', task);
  if (selectedArms.length) params.set('arms', selectedArms.join(','));
  if (attempt && attempt !== 'final') params.set('attempt', attempt);
  if (filter !== 'all') params.set('filter', filter);
  results?.forEach((value, key) => params.set(key, value));
  return params.size ? `./trajectories.html?${params}` : './trajectories.html';
}
