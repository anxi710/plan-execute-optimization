import { useState, type ReactNode } from 'react';
import { readStageReview, type ChatMessage, type InputMessage, type PlannerPlan, type ReviewRun, type StateFields, type ToolCall } from '../content/stageReview';
import './stage-review.css';

const roleLabels = { planner: 'Planner', executor: 'Executor' };
const planLabels = { initial: '初始整题规划', revision: '修订后的剩余规划' };
const feedbackLabels = { request_help: '求助', complete_stage: '阶段交付' };
const stateLabels: Record<string, string> = { evidence_linked: '引用了观察', pending: '待确认' };
const number = new Intl.NumberFormat('zh-CN');

function prettyText(value: string) {
  try {
    const decoded: unknown = JSON.parse(value);
    return decoded && typeof decoded === 'object' ? JSON.stringify(decoded, null, 2) : value;
  } catch {
    return value;
  }
}

function TextBlock({ text, label }: { text: string; label: string }) {
  return <pre tabIndex={0} role="region" aria-label={label}><code>{text}</code></pre>;
}

function Disclosure({ label, children, className = '' }: { label: string; children: () => ReactNode; className?: string }) {
  const [open, setOpen] = useState(false);
  return <details className={className} onToggle={event => setOpen(event.currentTarget.open)}>
    <summary>{label}</summary>
    {open && children()}
  </details>;
}

function RawData({ value, label = '原始事件 JSON' }: { value: unknown; label?: string }) {
  return <Disclosure label={label} className="sr-raw">
    {() => <TextBlock text={JSON.stringify(value, null, 2)} label={label} />}
  </Disclosure>;
}

function ObservationLink({ id }: { id: number }) {
  const anchor = `observation-${id}`;
  return <a href={`#${anchor}`} onClick={() => {
    requestAnimationFrame(() => document.getElementById(anchor)?.focus());
  }}>观察 #{id}</a>;
}

function Fields({ fields }: { fields: StateFields }) {
  return <dl className="sr-fields">
    {Object.entries(fields).map(([key, field]) => <div key={key}>
      <dt><code>{key}</code><span>{stateLabels[field.status] ?? field.status}</span></dt>
      <dd>{field.value}
        {field.refs.length > 0 && <div className="sr-refs">{field.refs.map(id => <ObservationLink key={id} id={id} />)}</div>}
        {field.pendingClaim && <p className="sr-muted">待确认的更新 · {field.pendingClaim}</p>}
      </dd>
    </div>)}
  </dl>;
}

function Prompt({ messages }: { messages: InputMessage[] }) {
  const preview = [...messages].reverse().find(message => message.role === 'tool') ??
    messages.find(message => message.role === 'user') ?? messages[0];
  return <div className="sr-prompt">
    <Disclosure label={`提示词 · ${messages.length} 条原始消息`} className="sr-prompt-disclosure">
      {() => <>
        {messages.map((message, index) => <div className="sr-prompt-message" key={index}>
          <h4>{index + 1} · {message.role}{message.tool_call_id && ` · ${message.tool_call_id}`}</h4>
          {message.content !== null && <TextBlock text={prettyText(message.content)} label={`提示词消息 ${index + 1}`} />}
          {message.content === null && <span className="sr-muted">content: null</span>}
          {message.tool_calls && <TextBlock text={JSON.stringify(message.tool_calls, null, 2)} label="提示词中的工具调用" />}
        </div>)}
      </>}
    </Disclosure>
    {preview?.content && <p className="sr-prompt-preview"><span>{preview.role}</span>{preview.content.slice(0, 320)}{preview.content.length > 320 && '…'}</p>}
  </div>;
}

function ToolReply({ call }: { call: ToolCall }) {
  let preview: string | undefined;
  try {
    const args: { action?: string; summary?: string } | null = JSON.parse(call.function.arguments);
    preview = args?.action ?? args?.summary;
  } catch {
    preview = undefined;
  }
  return <div className="sr-tool">
    <p><code>{call.function.name}</code>{preview && <span>{preview}</span>}</p>
    <Disclosure label="完整工具参数" className="sr-raw">
      {() => <TextBlock text={prettyText(call.function.arguments)} label={`${call.function.name} 参数`} />}
    </Disclosure>
  </div>;
}

function Plan({ plan }: { plan: PlannerPlan }) {
  const { feedback } = plan;
  return <section className="sr-plan" aria-label={planLabels[plan.kind]}>
    {feedback && <div className="sr-plan-feedback">
      <h4>触发修订的反馈</h4>
      <p className="sr-muted">Executor {feedback.kind ? feedbackLabels[feedback.kind] : '回执'} · 事件 #{feedback.id}</p>
      <p>{feedback.summary}</p>
      {feedback.refs.length > 0 && <div className="sr-refs">
        {feedback.refs.map(id => <ObservationLink key={id} id={id} />)}
      </div>}
    </div>}
    <h4>{planLabels[plan.kind]}</h4>
    {plan.reason && <p className="sr-plan-reason">修订原因 · {plan.reason}</p>}
    <ol>{plan.steps.map((step, index) => <li key={index}>{step}</li>)}</ol>
  </section>;
}

function ModelBubble({ entry }: { entry: Extract<ChatMessage, { kind: 'model' }> }) {
  const { response } = entry;
  return <article className={`sr-bubble sr-model sr-${entry.role}`} id={`event-${entry.id}`} aria-label={`${roleLabels[entry.role]} 调用 #${entry.id}`}>
    <header><h3>{roleLabels[entry.role]}</h3><span>事件 #{entry.id}</span></header>
    <Prompt messages={entry.messages} />
    {entry.plan && <Plan plan={entry.plan} />}
    <section className="sr-reply" aria-label="模型回复">
      <h4>回复</h4>
      {entry.error && <p className="sr-error-text">调用错误 · {entry.error}</p>}
      {response?.text?.trim() && (entry.role === 'planner' ?
        <TextBlock text={prettyText(response.text)} label="Planner 回复" /> :
        <p className="sr-reply-text">{response.text}</p>)}
      {response?.tool_calls?.map(call => <ToolReply key={call.id} call={call} />)}
      {!entry.error && !response?.text?.trim() && !response?.tool_calls?.length && <p className="sr-muted">响应未返回正文或工具调用。</p>}
      {(response?.reasoning || response?.reasoning_content) && <Disclosure label="返回的推理字段" className="sr-raw">
        {() => <TextBlock text={response.reasoning || response.reasoning_content || ''} label="返回的推理字段" />}
      </Disclosure>}
      <RawData value={entry.raw} label="完整模型调用 JSON" />
    </section>
  </article>;
}

function EnvironmentBubble({ entry }: { entry: Extract<ChatMessage, { kind: 'environment' }> }) {
  const actor = entry.dispatched === false ? '运行器' : 'Environment';
  return <article className="sr-bubble sr-environment" id={entry.observationId === undefined ? `event-${entry.id}` : `observation-${entry.observationId}`} tabIndex={-1}
    aria-label={entry.observationId === undefined ? `${actor} 事件 #${entry.id}` : `${actor} 观察 #${entry.observationId}`}>
    <header>
      <h3>{actor}</h3>
      <span>{entry.observationId === undefined ? `事件 #${entry.id}` : `观察 #${entry.observationId}`}</span>
    </header>
    {entry.action && <code className="sr-action">{entry.action}</code>}
    {!entry.action && entry.dispatched === undefined && <p className="sr-muted">初始观察</p>}
    {entry.valid === false && <p className="sr-error-text">{entry.dispatched ? '动作无效' : '动作未派发'}</p>}
    <p className="sr-observation">{entry.observation}</p>
    <RawData value={entry.raw} label="原始环境事件" />
  </article>;
}

function RuntimeEvent({ entry }: { entry: Exclude<ChatMessage, { kind: 'model' } | { kind: 'environment' }> }) {
  if (entry.kind === 'error') return <div className="sr-runtime sr-error-text"><p>运行异常 · {entry.message}</p><RawData value={entry.raw} /></div>;
  const count = Object.keys(entry.fields).length;
  if (entry.kind === 'state') {
    return <div className="sr-runtime" id={`event-${entry.id}`}>
      <Disclosure label={`运行器写入 ${count} 条环境状态`}>{() => <Fields fields={entry.fields} />}</Disclosure>
    </div>;
  }
  return <section className="sr-runtime sr-stage" id={`stage-${entry.stageId}`}>
    <h3>阶段 {entry.stageId} · 新 Executor 会话</h3>
    <div className="sr-stage-meta">
      {entry.remaining !== undefined && <span>剩余 {entry.remaining} 步</span>}
      {entry.observationId !== undefined && <ObservationLink id={entry.observationId} />}
    </div>
    {count > 0 && <Disclosure label={`Executor 收到 ${count} 条环境状态`}>{() => <Fields fields={entry.fields} />}</Disclosure>}
  </section>;
}

function Summary({ run }: { run: ReviewRun }) {
  const metrics = [
    { name: '环境步', value: run.stepLimit === undefined ? run.steps : `${run.steps} / ${run.stepLimit}` },
    { name: 'Planner 调用', value: run.plannerCalls },
    { name: 'Executor 调用', value: run.executorCalls },
    ...(run.tokens === undefined ? [] : [{ name: '实际 token', value: number.format(run.tokens) }]),
  ];
  return <section className="sr-summary" aria-label="运行摘要">
    <div>
      <p className="sr-muted">实机轨迹 · {run.protocol}</p>
      <h2>{run.title}</h2>
      <p className="sr-goal" lang="en">{run.goal}</p>
      {(run.plannerModel || run.executorModel) && <p className="sr-muted">{run.plannerModel} → {run.executorModel}</p>}
    </div>
    <div className="sr-outcome">
      <div className="sr-verdict">
        <span className={run.success ? 'sr-success' : 'sr-error-text'}>{run.status}</span>
        <span>{run.score === '未评分' ? run.score : `原生奖励 ${run.score}`}</span>
      </div>
      <dl className="sr-metrics">{metrics.map(metric => <div key={metric.name}><dt>{metric.name}</dt><dd>{metric.value}</dd></div>)}</dl>
      <RawData value={run.raw} label="运行配置与终止记录" />
    </div>
  </section>;
}

function ChatNav({ run }: { run: ReviewRun }) {
  return <nav className="sr-nav" aria-label="对话定位">
    <h2>对话定位</h2>
    <ul>
      {run.messages.map(entry => {
        if (entry.kind === 'environment' && entry.dispatched === undefined && entry.observationId !== undefined) {
          return <li key={entry.id}><a href={`#observation-${entry.observationId}`}>初始观察</a></li>;
        }
        if (entry.kind === 'stage') return <li key={entry.id}><a href={`#stage-${entry.stageId}`}>阶段 {entry.stageId}</a></li>;
        if (entry.kind === 'state') return <li className="sr-nav-state" key={entry.id}><a href={`#event-${entry.id}`}>状态写入</a></li>;
        if (entry.kind === 'model' && entry.plan) return <li key={entry.id}><a href={`#event-${entry.id}`}>{planLabels[entry.plan.kind]}</a></li>;
        return null;
      })}
    </ul>
  </nav>;
}

export default function StageReview({ payload }: { payload: unknown }) {
  const [runs] = useState(() => readStageReview(payload));
  const [selected, setSelected] = useState(() => {
    const id = new URLSearchParams(location.search).get('run');
    return Math.max(0, runs.findIndex(run => run.id === id));
  });
  const run = runs[selected];
  return <div className="sr-page">
    <header className="sr-top">
      <h1>阶段委派验收</h1>
      {runs.length > 1 && <div className="sr-switch" role="group" aria-label="运行记录">
        {runs.map((item, index) => <button type="button" key={item.id} aria-pressed={selected === index}
          onClick={() => {
            if (index === selected) return;
            const url = new URL(location.href);
            url.hash = '';
            url.searchParams.set('run', item.id);
            window.history.replaceState(null, '', url);
            setSelected(index);
          }}>
          {item.title}
        </button>)}
      </div>}
    </header>
    <main key={run.id} className="sr-main">
      <Summary run={run} />
      <div className="sr-layout">
        <ChatNav run={run} />
        <section className="sr-chat" aria-labelledby="chat-title">
          <h2 className="sr-chat-title" id="chat-title">对话记录</h2>
          {run.messages.map(entry => {
            switch (entry.kind) {
              case 'model': return <ModelBubble key={entry.id} entry={entry} />;
              case 'environment': return <EnvironmentBubble key={entry.id} entry={entry} />;
              default: return <RuntimeEvent key={entry.id} entry={entry} />;
            }
          })}
          <footer className="sr-runtime"><p className={run.success ? 'sr-success' : 'sr-error-text'}>{run.status} · {run.steps} 个环境步</p></footer>
        </section>
      </div>
    </main>
  </div>;
}
