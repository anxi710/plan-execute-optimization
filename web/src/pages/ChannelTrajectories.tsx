import { useEffect, useState, type ReactNode } from 'react';
import {
  archivedAttempts, armLabel, eventAnchor, integer, keepFollowupAttempt, keepReviewAttempt,
  outcomeLabel, reasonLabels, reviewArms, scoredTracePath, scrollToReviewTarget,
  trajectoryLink, useReviewDocument,
  type Arm, type ChannelReview, type ReviewTrace, type TaskReview, type TraceEvent, type TrajectoryFilter,
} from '../content/channelReview';

type Actor = 'planner' | 'executor' | 'environment' | 'runner';
const actorLabels: Record<Actor, string> = {
  planner: 'Planner', executor: 'Executor', environment: '环境', runner: '运行器',
};

function actorOf(event: TraceEvent): Actor {
  if (event.type === 'model_call' && event.role) return event.role;
  if (event.type === 'initial_observation' || (event.type === 'tool_event' && event.dispatched !== false)) return 'environment';
  return 'runner';
}

function eventLabel(event: TraceEvent) {
  switch (event.type) {
    case 'initial_observation': return '初始观察';
    case 'model_call': return '模型回复';
    case 'tool_event': return event.dispatched === false ? '动作未派发' : '动作反馈';
    case 'executor_report': return '求助提交';
    case 'planner_decision': return event.plan_action === 'keep' ? '保留计划'
      : event.plan_update?.kind === 'revision' ? '计划修订' : '计划下发';
    case 'stage_started': return '开始执行';
    case 'environment_state_updated': return '状态记录更新';
    case 'stop': return '轨迹终止';
    case 'protocol_error':
    case 'decision_error':
    case 'tool_error':
    case 'runtime_error':
    case 'context_window_error': return '执行异常';
    default: return event.type;
  }
}

function Disclosure({ label, children }: { label: string; children: () => ReactNode }) {
  const [open, setOpen] = useState(false);
  return <details className="cr-disclosure" onToggle={event => setOpen(event.currentTarget.open)}>
    <summary>{label}</summary>{open && children()}
  </details>;
}

function TextBlock({ text, label, lang }: { text: string; label: string; lang?: string }) {
  return <pre tabIndex={0} role="region" aria-label={label} lang={lang}><code>{text}</code></pre>;
}

function RawJson({ value, label }: { value: unknown; label: string }) {
  return <Disclosure label={label}>{() => <TextBlock text={JSON.stringify(value, null, 2)} label={label} />}</Disclosure>;
}

function ModelEvent({ event, decision, receivedRevision }: { event: TraceEvent; decision?: TraceEvent; receivedRevision: boolean }) {
  const response = event.response;
  const content = response?.text;
  const plan = decision?.instruction;
  const isKeep = decision?.plan_action === 'keep';
  const shorten = content && content.length > 450;
  const firstText = content && (shorten ? `${content.slice(0, 450).trimEnd()}…` : content);
  const action = receivedRevision && shorten ? content?.match(/^Action:[ \t]*[^\r\n]+/m)?.[0] : undefined;
  return <>
    {event.error && <p className="cr-event-error">{event.error}</p>}
    {isKeep && <p><code>KEEP</code> · 保留当前计划</p>}
    {plan && !isKeep ? <p className="cr-event-text" lang="en">{plan}</p>
      : !isKeep && firstText && <p className="cr-event-text" lang="en">{firstText}</p>}
    {action && !firstText?.includes(action) && <p className="cr-command"><code>{action}</code></p>}
    {response?.tool_calls?.map((call, index) => <div className="cr-tool-call" key={call.id || index}>
      <p>调用 <code>{call.function.name}</code></p>
      <Disclosure label="原生工具参数">{() => <TextBlock text={call.function.arguments} label={`${call.function.name} 原始参数`} />}</Disclosure>
    </div>)}
    {!event.error && !content && !plan && !response?.tool_calls?.length && <p className="cr-muted">无文本回复</p>}
    {response && (response.finish_reason || response.usage?.total_tokens !== undefined) && <p className="cr-event-note">
      {[response.finish_reason,
        response.finish_reason === 'length' && response.usage?.completion_tokens !== undefined
          ? `输出 ${integer.format(response.usage.completion_tokens)} token` : null,
        response.usage?.total_tokens === undefined ? null : `共 ${integer.format(response.usage.total_tokens)} token`,
      ].filter(Boolean).join(' · ')}
    </p>}
    <div className="cr-disclosures">
      {event.messages && <Disclosure label={`原始提示 · ${event.messages.length} 条消息`}>
        {() => <>
          {event.request_options?.tools?.length ? <TextBlock label="请求注册的工具" text={JSON.stringify(event.request_options.tools, null, 2)} /> : null}
          {event.messages?.map((message, index) => <div className="cr-prompt-message" key={index}>
            <p><code>{message.role}</code>{message.tool_call_id && ` · ${message.tool_call_id}`}</p>
            <TextBlock text={message.content === null ? 'null' : message.content} label={`${message.role} 消息 ${index + 1}`} lang="en" />
            {message.tool_calls?.length ? <TextBlock text={JSON.stringify(message.tool_calls, null, 2)} label="工具调用" /> : null}
          </div>)}
        </>}
      </Disclosure>}
      {content && <Disclosure label="原始回复正文">
        {() => <TextBlock text={content} label="原始回复正文" lang="en" />}
      </Disclosure>}
      <RawJson label="完整调用记录" value={event} />
    </div>
  </>;
}

function Bubble({ event, arm, decision, errorAnchor, deliveredTo, receivedRevision, onShowAll }: {
  event: TraceEvent; arm: Arm; decision?: TraceEvent; errorAnchor?: string;
  deliveredTo?: number; receivedRevision: boolean; onShowAll: () => void;
}) {
  const actor = actorOf(event);
  const label = deliveredTo !== undefined ? '下发修订' : receivedRevision ? '收到修订计划' : eventLabel(event);
  const observation = event.observation;
  const shortenObservation = event.type === 'initial_observation' && observation && observation.length > 200;
  return <li className={`cr-message-row cr-from-${actor}`} id={eventAnchor(arm, event.event_id)} tabIndex={-1}>
    <article id={errorAnchor} className="cr-bubble" aria-label={`${actorLabels[actor]} · ${label} · E${event.event_id}`}>
      <header><strong>{actorLabels[actor]}</strong><span>{label}</span><small>E{event.event_id}</small></header>
      {event.type === 'model_call' ? <ModelEvent event={event} decision={decision} receivedRevision={receivedRevision} /> : <>
        {deliveredTo !== undefined && <>
          <p className="cr-event-text" lang="en">{event.instruction}</p>
          <p className="cr-event-note"><a href={`#${eventAnchor(arm, deliveredTo)}`} onClick={onShowAll}>
            Executor 接下来的回复 · E{deliveredTo}
          </a></p>
        </>}
        {event.action && <p className="cr-command"><code>{event.action}</code></p>}
        {observation && <p className="cr-event-text" lang="en">{shortenObservation ? `${observation.slice(0, 200).trimEnd()}…` : observation}</p>}
        {shortenObservation && observation && <Disclosure label="完整初始观察">
          {() => <TextBlock text={observation} label="完整初始观察" lang="en" />}
        </Disclosure>}
        {event.summary && <p className="cr-event-text" lang="en">{event.summary}</p>}
        {event.environment_steps !== undefined && <p className="cr-event-note">已执行 {event.environment_steps} 个环境动作</p>}
        {event.evidence_refs?.length ? <p className="cr-event-note">引用观察 {event.evidence_refs.join('、')}</p> : null}
        {event.error && <p className="cr-event-error">{event.error}</p>}
        {event.reason && <p>{reasonLabels[event.reason] ?? event.reason}{event.real_environment_steps !== undefined
          && ` · ${event.real_environment_steps} 步`}</p>}
        {event.available_actions?.length ? <Disclosure label={`${event.available_actions.length} 个可用动作`}>
          {() => <TextBlock text={event.available_actions!.join('\n')} label="可用动作" lang="en" />}
        </Disclosure> : null}
        <RawJson label="原始事件 JSON" value={event} />
      </>}
    </article>
  </li>;
}

function TraceLane({ arm, title, task, filter, initialAttempt, onAttemptChange, onShowAll }: {
  arm: Arm; title: string; task: TaskReview; filter: Actor | 'all'; initialAttempt?: string | null; onAttemptChange?: (kind?: string) => void;
  onShowAll: () => void;
}) {
  const source = task.conditions[arm];
  const attempts = archivedAttempts(source).map((item, index) => ({
    ...item, label: `恢复前尝试 ${index + 1} · ${item.kind}`,
  }));
  if (source.keep_review) {
    attempts.push({ kind: keepReviewAttempt, path: source.keep_review.trace, label: '第一次续跑 · 删除多余闭标签' });
  }
  if (source.keep_followup) {
    attempts.push({ kind: keepFollowupAttempt, path: source.keep_followup.trace, label: '第二次续跑 · 原样识别 KEEP' });
  }
  const originalAttempt = source.scored_attempt ? 'original' : 'final';
  const [attempt, setAttempt] = useState(() => initialAttempt === originalAttempt ? originalAttempt
    : attempts.find(item => item.kind === initialAttempt)?.kind ?? source.scored_attempt ?? 'final');
  const path = attempts.find(item => item.kind === attempt)?.path ?? source.trace;
  const keepReview = attempt === keepReviewAttempt ? source.keep_review : undefined;
  const keepFollowup = attempt === keepFollowupAttempt ? source.keep_followup : undefined;
  const continuation = keepReview ?? keepFollowup;
  const document = useReviewDocument<ReviewTrace>(`./${path}`);
  const trace = document.status === 'loaded' && document.value.condition === (source.source_condition ?? arm)
    && String(document.value.task_id) === task.id && Array.isArray(document.value.events) ? document.value : null;
  const events = trace?.events.filter(event => filter === 'all' || actorOf(event) === filter) ?? [];
  const firstUser = trace?.events.find(event => event.type === 'model_call' && event.role === 'executor')
    ?.messages?.find(message => message.role === 'user');
  const initialPlan = (arm === 'mpo-initial' || arm === 'rules-mpo' || arm === 'family-rules') && firstUser?.content?.match(/<plan>\n([\s\S]*?)\n<\/plan>/)?.[1];
  const planLabel = arm === 'family-rules' ? '题型规则' : 'MPO 规划';
  const rules = (arm === 'rules-only' || arm === 'rules-mpo' || arm === 'family-rules') && firstUser?.content?.match(/<scoring_rules>\n([\s\S]*?)\n<\/scoring_rules>/)?.[1];
  const guidance = task.subtask_name ? '操作提示' : '判分规则';
  const compareHints = 'operation_hint_initial_match' in task && (arm === 'rules-only' || arm === 'rules-mpo');
  const compareFamily = arm === 'family-rules';
  const initialMatch = compareFamily ? task.family_initial_match : compareHints ? task.operation_hint_initial_match : task.initial_match_to_control?.[arm];
  const decisions = new Map(trace?.events.filter(event => event.type === 'planner_decision' && 'model_event_id' in event)
    .map(event => [event.model_event_id, event]));
  const revisions = trace ? source.delivered_revisions?.[path] ?? [] : [];
  const deliveries = new Map(revisions.map(revision => [revision.decision_event_id, revision.executor_event_id]));
  const receipts = new Set(revisions.map(revision => revision.executor_event_id));
  const firstHelp = events.find(event => event.type === 'executor_report');
  const stop = trace?.events.find(event => event.type === 'stop');
  const environmentSteps = stop?.real_environment_steps ?? trace?.events.filter(event =>
    (event.type === 'tool_event' || event.type === 'tool_error') && event.dispatched).length;
  const visibleStop = stop && events.includes(stop);
  const laneId = `lane-${arm}`;
  const errorAnchor = `${arm}-api-error`;
  const apiError = attempt === originalAttempt || continuation ? undefined
    : events.filter(event => event.type === 'model_call' && event.error).at(-1);

  useEffect(() => {
    if (!trace) return;
    const id = window.location.hash.slice(1);
    if (!id.startsWith(`${arm}-event-`) && id !== errorAnchor) return;
    const target = window.document.getElementById(id);
    if (target) scrollToReviewTarget(target);
  }, [arm, errorAnchor, filter, trace]);

  return <section className={`cr-lane cr-${arm}`} aria-labelledby={laneId}>
    <header className="cr-lane-heading">
      <div><h2 id={laneId}>{title}</h2>
        <span className={`cr-result cr-result-${trace?.outcome?.success ?? 'null'}`}>
          {trace ? (!trace.outcome && attempt.endsWith('-interrupted') ? '已中断' : outcomeLabel(trace.outcome)) : '—'}
        </span></div>
      {trace && <p className="cr-event-note">
        {continuation ? `共 ${continuation.environment_steps} 个环境步` :
          `${environmentSteps} 步 · ${trace.events.filter(event => event.type === 'model_call').length} 次模型调用`}
        {keepFollowup && ` · 原生奖励 ${keepFollowup.outcome.reward ?? '缺评'}`}
        {task.subtask_name && trace?.outcome?.reward != null && ` · 原生分 ${Math.round(100 * trace.outcome.reward)}`}
      </p>}
      {rules && <Disclosure label={`首条 User 消息中的${guidance}`}>
        {() => <TextBlock text={rules} label={`${guidance}原文`} lang="en" />}
      </Disclosure>}
      {initialPlan && <Disclosure label={`首条 User 消息中的${planLabel}`}>
        {() => <TextBlock text={initialPlan} label={`${planLabel}原文`} lang="en" />}
      </Disclosure>}
      {task.initial_match_to_control && arm !== 'current-control' && <p className="cr-event-note">
        {compareFamily ? '三个操作提示组计分轨迹的首轮观察和环境菜单' : compareHints ? '两个操作提示组计分轨迹的首轮观察和环境菜单' : '计分轨迹与无规划组的首轮观察和环境菜单'}
        {initialMatch == null ? '缺少可比输入' : initialMatch ? '逐字一致' : '有差异'}。
      </p>}
      {attempts.length > 0 && <label className="cr-attempt">尝试记录 <select value={attempt} onChange={event => {
        setAttempt(event.target.value);
        onAttemptChange?.(event.target.value);
      }}>
        <option value={originalAttempt}>{source.scored_attempt ? '原始尝试' : '最终轨迹'}</option>{attempts.map(item =>
          <option key={item.path} value={item.kind}>{item.label}</option>,
        )}
      </select></label>}
      {keepReview && <p className="cr-event-note">
        重放原轨迹前缀，去掉分叉处多余的 <code>&lt;/plan&gt;</code> 后续跑。
      </p>}
      {keepFollowup && <p className="cr-event-note">
        {`从第 ${keepFollowup.prefix_environment_steps} 个环境步后的卡点续跑，原样接收重复闭标签的 KEEP。`}
      </p>}
      <div className="cr-lane-links">
        {firstHelp && <a href={`#${eventAnchor(arm, firstHelp.event_id)}`}>首个求助</a>}
        {revisions.map(({ decision_event_id: id }) => <a key={id} href={`#${eventAnchor(arm, id)}`} onClick={onShowAll}>
          修订 E{id}
        </a>)}
        {keepFollowup && <a href={`#${eventAnchor(arm, keepFollowup.fork_event_id)}`}>本次续跑起点</a>}
        {visibleStop && <a href={`#${eventAnchor(arm, stop.event_id)}`}>终局</a>}
        <a href={`./${path}`}>原始 JSON</a>
      </div>
    </header>
    {document.status === 'loading' && <p className="cr-message" role="status">正在加载轨迹…</p>}
    {document.status === 'error' && <p role="alert" className="cr-message cr-event-error">轨迹读取失败 · {document.message}。可刷新重试。</p>}
    {document.status === 'loaded' && !trace && <p role="alert" className="cr-message cr-event-error">轨迹与当前任务不匹配。</p>}
    {trace && (events.length ? <div className="cr-lane-scroll" tabIndex={0} role="region" aria-label={`${title} · 对话内容`}>
      <ol className="cr-conversation">{events.map(event =>
        <Bubble key={event.event_id} event={event} arm={arm} decision={decisions.get(event.event_id)}
          deliveredTo={deliveries.get(event.event_id)} receivedRevision={receipts.has(event.event_id)} onShowAll={onShowAll}
          errorAnchor={event === apiError ? errorAnchor : undefined} />,
      )}</ol>
    </div> : <p className="cr-message">当前轨迹没有这个角色的事件。</p>)}
  </section>;
}

function visibleTasks(review: ChannelReview, arms: readonly Arm[], filter: TrajectoryFilter) {
  if (filter === 'all') return review.tasks;
  return review.tasks.filter(task => arms.some(arm => {
    const trial = task.conditions[arm];
    return filter === 'replan' ? (trial.replanning?.requests ?? 0) > 0
      : Boolean(trial.delivered_revisions?.[scoredTracePath(trial)]?.length);
  }));
}

export default function ChannelTrajectories({ review }: { review: ChannelReview }) {
  const params = new URLSearchParams(window.location.search);
  const results = new URLSearchParams([...params].filter(([key]) => ['q', 'subset', 'page'].includes(key)));
  const conditions = reviewArms(review);
  const [taskId, setTaskId] = useState(params.get('task') ?? review.tasks[0].id);
  const [selectedArms, setSelectedArms] = useState(() => {
    const requested = params.get('arms')?.split(',');
    const selected = conditions.filter(arm => requested?.includes(arm));
    return selected.length ? selected : conditions;
  });
  const [filter, setFilter] = useState<TrajectoryFilter>(() => {
    const value = params.get('filter');
    return value === 'revision' || value === 'replan' ? value : 'all';
  });
  const [actor, setActor] = useState<Actor | 'all'>('all');
  const tasks = visibleTasks(review, selectedArms, filter);
  const offset = Math.max(0, tasks.findIndex(task => task.id === taskId));
  const task = tasks.at(offset);
  const previous = offset > 0 ? tasks.at(offset - 1) : undefined;
  const next = tasks.at(offset + 1);
  const laneLayout = selectedArms.length === 1 ? 'cr-lanes-single'
    : selectedArms.length === 2 ? 'cr-lanes-pair' : 'cr-lanes-compare';

  function choose(id: string, nextFilter = filter, nextArms = selectedArms) {
    const matching = visibleTasks(review, nextArms, nextFilter);
    const selected = matching.find(option => option.id === id) ?? matching[0];
    const sameLane = selectedArms.length === 1 && nextArms.length === 1 && selectedArms[0] === nextArms[0];
    const attempt = selected?.id === task?.id && sameLane
      ? new URLSearchParams(window.location.search).get('attempt') ?? undefined : undefined;
    setTaskId(selected?.id ?? id);
    setFilter(nextFilter);
    setSelectedArms(nextArms);
    window.history.replaceState(window.history.state, '', trajectoryLink(selected?.id ?? id, nextArms, attempt, nextFilter, results));
  }

  return <main id="content" className="cr-reader">
    <header className="cr-page-heading cr-reader-heading"><div><h1>对话轨迹</h1>
      {task && <p><code>#{task.id}</code> <span lang="en">{task.goal}</span></p>}
      {task?.subtask_name && <p><code>{task.subtask_name}</code> · variation {task.variation_idx}</p>}</div>
      <a className="cr-button" href={'./analysis.html' + (results.size ? '?' + results : '') + '#tasks'}>返回逐题结果</a>
    </header>
    {review.fixture && <p role="status" className="cr-fixture">
      预览数据 · {review.review_kind === 'planner-model' ? 'Qwen 列采用历史文本轨迹' : '无规划列采用历史轨迹'}
    </p>}
    <div className="cr-controls cr-trace-controls" aria-label="轨迹选择">
      <label className="cr-task-picker">任务 <select value={task?.id ?? ''} disabled={!task} onChange={event => choose(event.target.value)}>
        {!task && <option value="">无匹配任务</option>}
        {tasks.map(option => <option key={option.id} value={option.id}>#{option.id} · {option.goal}</option>)}
      </select></label>
      <div className="cr-stepper">
        <button type="button" disabled={!previous} onClick={() => previous && choose(previous.id)}>上一题</button>
        <button type="button" disabled={!next} onClick={() => next && choose(next.id)}>下一题</button>
      </div>
      <label>轨迹筛选 <select value={filter} onChange={event => choose(task?.id ?? taskId, event.target.value as TrajectoryFilter)}>
        <option value="all">全部轨迹</option>
        <option value="replan">调用过 replan</option>
        <option value="revision">实际下发修订</option>
      </select></label>
      <label>事件 <select value={actor} onChange={event => setActor(event.target.value as Actor | 'all')}>
        <option value="all">全部角色</option>{Object.entries(actorLabels).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
      </select></label>
      {filter !== 'all' && <span role="status" className="cr-count">{tasks.length} 道题</span>}
    </div>
    <fieldset className="cr-compare-groups">
      <legend>对照组</legend>
      <div>{conditions.map(arm => {
        const checked = selectedArms.includes(arm);
        return <label key={arm}>
          <input type="checkbox" checked={checked} disabled={checked && selectedArms.length === 1} onChange={event => {
            const selection = conditions.filter(option => option === arm ? event.target.checked : selectedArms.includes(option));
            choose(task?.id ?? taskId, filter, selection);
          }} />
          <span>{armLabel(arm, review.benchmark)}</span>
        </label>;
      })}</div>
    </fieldset>
    {task ? <div className={`cr-lanes ${laneLayout}`}>
      {selectedArms.map(arm => <TraceLane key={`${task.id}-${arm}`} arm={arm} title={armLabel(arm, review.benchmark)} task={task} filter={actor}
        onShowAll={() => setActor('all')}
        initialAttempt={selectedArms.length === 1 ? params.get('attempt') : null}
        onAttemptChange={selectedArms.length === 1 ? kind =>
          window.history.replaceState(window.history.state, '', trajectoryLink(task.id, selectedArms, kind, filter, results)) : undefined} />)}
    </div> : <p className="cr-message">{filter === 'revision' ? '选中的组没有实际下发修订的轨迹。'
      : '选中的组没有调用过 replan 的轨迹。'} 可勾选其他组或查看全部轨迹。</p>}
  </main>;
}
