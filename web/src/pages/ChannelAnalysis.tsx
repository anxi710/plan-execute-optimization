import { useEffect, useState, type ReactNode } from 'react';
import ReactMarkdown, { type Components } from 'react-markdown';
import rehypeSlug from 'rehype-slug';
import remarkGfm from 'remark-gfm';
import mpoGains from '../../../experiments/alfworld-stage-delegation/v05-mpo-gains.md?raw';
import {
  archivedAttempts, armLabel, benchmarkLabel, eventAnchor, integer, keepFollowupAttempt, keepReviewAttempt,
  outcomeLabel, percentagePoints, rate, reasonLabels,
  reviewArms, ruleArms, totalTokens, trajectoryLink, unreportedCalls, type Arm, type ChannelReview, type TaskReview,
} from '../content/channelReview';

function CompareTable({ label, compact, children }: { label: string; compact?: boolean; children: ReactNode }) {
  return <div className={`cr-table-region${compact ? ' cr-compact-table' : ''}`} tabIndex={0} role="region" aria-label={label}>
    <table className="cr-table" aria-label={label}>{children}</table>
  </div>;
}

function ArmHeader({ first, review }: { first: string; review: ChannelReview }) {
  return <thead><tr><th scope="col">{first}</th>{reviewArms(review).map(arm =>
    <th key={arm} scope="col"><span className={`cr-arm cr-${arm}`}>{armLabel(arm, review.benchmark)}</span></th>,
  )}</tr></thead>;
}

const withoutHelp = new Set<Arm>(['executor-only', 'current-control', 'mpo-initial', 'family-rules', ...ruleArms]);
const groupCounts: Record<number, string> = { 3: '三', 4: '四', 6: '六', 7: '七' };

function Metrics({ review }: { review: ChannelReview }) {
  const conditions = reviewArms(review);
  const qwenErrors = review.conditions['qwen-text']?.replanning.protocol_errors;
  const rescored = review.tasks.filter(task => task.conditions['deepseek-text']?.scored_attempt).length;
  const rows: { label: string; render: (arm: Arm) => ReactNode }[] = [
    { label: '成功 / 终局轨迹', render: arm => {
      const { success, terminal } = review.conditions[arm].results;
      return <>{integer.format(success)} / {integer.format(terminal)}<small>{rate(success, terminal)}</small></>;
    } },
    { label: '失败 / 缺评', render: arm => {
      const { failure, unscored } = review.conditions[arm].results;
      return `${integer.format(failure)} / ${integer.format(unscored)}`;
    } },
    ...(review.benchmark === 'sciworld' ? [{
      label: '平均原生分（已获评）',
      render: (arm: Arm) => review.conditions[arm].results.mean_native_score?.toFixed(2) ?? '—',
    }] : []),
    ...(review.review_kind === 'planner-model' ? [{
      label: '缺评来源 · 协议 / 运行',
      render: (arm: Arm) => {
        const stops = review.conditions[arm].stop_reasons;
        return `${integer.format(stops?.protocol_error ?? 0)} / ${integer.format(stops?.runtime_error ?? 0)}`;
      },
    }] : []),
    { label: '首轮求助 / 进入 Executor', render: arm => {
      if (withoutHelp.has(arm)) return '无求助入口';
      const { trials_with_first_call_request: first, executor_trials: total } = review.conditions[arm].replanning;
      return `${integer.format(first)} / ${integer.format(total)}`;
    } },
    { label: '首步前求助 / 全部求助', render: arm => {
      if (withoutHelp.has(arm)) return '—';
      const { requests_before_first_action: early, requests } = review.conditions[arm].replanning;
      return `${integer.format(early)} / ${integer.format(requests)}`;
    } },
    { label: '占位求助', render: arm => withoutHelp.has(arm) ? '—'
      : integer.format(review.conditions[arm].replanning.literal_placeholder_requests) },
    { label: '有效 KEEP / 修订', render: arm => {
      if (withoutHelp.has(arm)) return '—';
      const { keep_decisions: keep, revision_decisions: revision } = review.conditions[arm].replanning;
      return `${integer.format(keep)} / ${integer.format(revision)}`;
    } },
    { label: '环境步', render: arm => integer.format(review.conditions[arm].cost.environment_steps) },
    { label: 'Planner / Executor 调用', render: arm => {
      const { planner, executor } = review.conditions[arm].cost;
      return `${integer.format(planner.calls)} / ${integer.format(executor.calls)}`;
    } },
    { label: '已报告 token', render: arm => {
      const { cost } = review.conditions[arm];
      const unreported = unreportedCalls(cost);
      return <>{integer.format(totalTokens(cost))}{unreported > 0 && <small>{integer.format(unreported)} 次调用缺用量</small>}</>;
    } },
  ];
  return <section className="cr-section" aria-labelledby="overview-title">
    <div className="cr-section-head"><h2 id="overview-title">结果、求助与成本</h2></div>
    <CompareTable label={`${groupCounts[conditions.length] ?? conditions.length}组结果、求助与成本`} compact>
      <ArmHeader first="指标" review={review} />
      <tbody>{rows.map(row => <tr key={row.label}>
        <th scope="row">{row.label}</th>{conditions.map(arm => <td key={arm}>{row.render(arm)}</td>)}
      </tr>)}</tbody>
    </CompareTable>
    <p className="cr-note">成功比例以终局轨迹为分母，缺评单列。用量与动作数含恢复尝试，求助统计取最终轨迹。</p>
    {review.benchmark === 'sciworld' && <p className="cr-note">ScienceWorld 满分 100 分计成功。均分保留部分分和负分，缺评题从均分分母中剔除。
      MPO 用量统计本轮在线执行，发布方生成规划的开销未知。</p>}
    {rescored > 0 && <p className="cr-note">DeepSeek 的 {rescored} 道 KEEP 格式缺评题已按复评终局计分。
      动作与用量计入实际续跑，重放前缀只计一次。<a href="#keep-review">查看复评记录</a></p>}
    {qwenErrors && review.benchmark === 'alfworld' && <p className="cr-note">Qwen Planner 缺评中，初始规划有 {qwenErrors.initial_planner?.truncated_response ?? 0} 条回复截断、
      {qwenErrors.initial_planner?.missing_plan ?? 0} 条回复无法解析成计划，重规划有 {qwenErrors.replanner?.truncated_response ?? 0} 条回复截断。</p>}
  </section>;
}

function PairedResults({ review }: { review: ChannelReview }) {
  return <section className="cr-section" aria-labelledby="paired-title">
    <div className="cr-section-head"><h2 id="paired-title">同题配对</h2></div>
    <CompareTable label={review.review_kind === 'planner-model' ? '实验条件逐对比较' : '三种条件逐对比较'}>
      <thead><tr><th scope="col">比较</th><th scope="col">均获评分</th><th scope="col">仅左成 / 仅右成</th>
        <th scope="col">成功率差</th><th scope="col">95% 配对区间</th><th scope="col">缺评上下界</th></tr></thead>
      <tbody>{review.pairwise.map(pair => <tr key={`${pair.left}-${pair.right}`}>
        <th scope="row">{armLabel(pair.left, review.benchmark)} <span className="cr-muted">对</span> {armLabel(pair.right, review.benchmark)}</th>
        <td>{pair.scored_pairs}</td><td>{pair.wins[pair.left] ?? 0} / {pair.wins[pair.right] ?? 0}</td>
        <td className="cr-delta">{percentagePoints(pair.success_rate_delta)}</td>
        <td>{pair.task_bootstrap_95_percent_interval?.map(percentagePoints).join(' 至 ') ?? '—'}</td>
        <td>{pair.full_split_missing_outcome_bounds.map(percentagePoints).join(' 至 ')}</td>
      </tr>)}</tbody>
    </CompareTable>
    <p className="cr-note">各差值为左组减右组，单位为百分点。配对区间从双方均获评分的题目重采样。缺评上下界按全部题目计算。</p>
  </section>;
}

const pageSize = 20;
type Filter = 'all' | 'different' | 'unscored' | 'focus';

function TaskTable({ review }: { review: ChannelReview }) {
  const conditions = reviewArms(review);
  const params = new URLSearchParams(window.location.search);
  const [query, setQuery] = useState(params.get('q') ?? '');
  const focus = review.scoring_rule_comparison?.focus_task_ids;
  const subset = params.get('subset');
  const [filter, setFilter] = useState<Filter>(subset === 'different' || subset === 'unscored' || (focus && subset === 'focus') ? subset : 'all');
  const [requestedPage, setPage] = useState(Math.max(0, Math.floor(Number(params.get('page')) || 1) - 1));
  const text = query.trim().toLowerCase();
  const matched = review.tasks.filter(task => {
    const outcomes = conditions.map(arm => task.conditions[arm].outcome.reward);
    const matchesSearch = text.length === 0 || task.id === text.replace(/^#/, '')
      || task.goal.toLowerCase().includes(text) || task.subtask_name?.toLowerCase().includes(text);
    if (filter === 'focus') return matchesSearch && focus?.includes(task.id);
    return matchesSearch && (filter === 'all' || (filter === 'different' ? new Set(outcomes).size > 1 : outcomes.includes(null)));
  });
  const pages = Math.ceil(matched.length / pageSize);
  const page = Math.min(requestedPage, Math.max(0, pages - 1));
  const results = new URLSearchParams();
  if (query) results.set('q', query);
  if (filter !== 'all') results.set('subset', filter);
  if (page) results.set('page', String(page + 1));
  const search = results.size ? '?' + results : '';
  useEffect(() => {
    if (window.location.search !== search) {
      window.history.replaceState(window.history.state, '', window.location.pathname + search + '#tasks');
    }
  }, [search]);
  return <section className="cr-section" aria-labelledby="tasks-title" id="tasks">
    <div className="cr-section-head"><h2 id="tasks-title">逐题结果</h2></div>
    <search className="cr-controls" aria-label="筛选任务">
      <label>任务搜索 <input type="search" placeholder={review.benchmark === 'sciworld' ? '题号、类型或英文目标' : '题号或英文目标'} value={query}
        onChange={event => { setQuery(event.target.value); setPage(0); }} /></label>
      <label>结果 <select value={filter} onChange={event => { setFilter(event.target.value as Filter); setPage(0); }}>
        <option value="all">全部任务</option><option value="different">组间结果不同</option><option value="unscored">包含缺评</option>
        {focus && <option value="focus">判分规则对照的 {focus.length} 题</option>}
      </select></label>
      <span role="status" className="cr-count">{matched.length} 道题</span>
    </search>
    {matched.length === 0 ? <p className="cr-message">没有符合条件的任务。试试其他题号或放宽筛选。</p> : <>
      <CompareTable label="逐题终局结果">
        <ArmHeader first="任务" review={review} />
        <tbody>{matched.slice(page * pageSize, (page + 1) * pageSize).map(task => <tr key={task.id}>
          <th scope="row"><a className="cr-task-link" href={trajectoryLink(task.id, filter === 'focus' ? ruleArms : [], undefined, 'all', results)}>
            <code>#{task.id}</code><span lang="en">{task.goal}</span>
          </a></th>
          {conditions.map(arm => {
            const { outcome, scored_attempt } = task.conditions[arm];
            return <td key={arm}>
              <a className={`cr-result cr-result-${outcome.success}`} href={trajectoryLink(task.id, [arm], undefined, 'all', results)}
                aria-label={`任务 ${task.id} ${armLabel(arm, review.benchmark)} · ${outcomeLabel(outcome)} · 查看轨迹`}>{outcomeLabel(outcome)}</a>
              {scored_attempt && <small>复评</small>}
              {review.benchmark === 'sciworld' && outcome.reward !== null && <small>{Math.round(100 * outcome.reward)} 分</small>}
              {outcome.success === null && <small>{reasonLabels[outcome.reason] ?? outcome.reason}</small>}
            </td>;
          })}
        </tr>)}</tbody>
      </CompareTable>
      {pages > 1 && <nav className="cr-pagination" aria-label="结果分页">
        <button type="button" disabled={page === 0} onClick={() => setPage(page - 1)}>上一页</button>
        <span>第 {page + 1} / {pages} 页</span>
        <button type="button" disabled={page + 1 === pages} onClick={() => setPage(page + 1)}>下一页</button>
      </nav>}
    </>}
  </section>;
}

function ChannelFinding({ review }: { review: ChannelReview }) {
  const action = review.conditions['replan-action'].replanning;
  const tool = review.conditions['replan-tool'].replanning;
  const matched = review.pairwise.find(pair => pair.left === 'replan-action' && pair.right === 'replan-tool');
  return <section className="cr-finding" aria-labelledby="help-finding">
      <h2 id="help-finding">首步前求助差异</h2>
      {matched?.first_call_requests && <p>两组均进入 Executor 的 {matched.matched_executor_trials} 道同题中，
        首轮求助为原生工具组 <strong>{matched.first_call_requests['replan-tool']} 题</strong>、
        文本动作组 <strong>{matched.first_call_requests['replan-action']} 题</strong>。</p>}
      <p>原生工具组在首次环境动作前求助 <strong>{integer.format(tool.requests_before_first_action)}</strong> 次，
        文本动作组为 <strong>{integer.format(action.requests_before_first_action)}</strong> 次。</p>
      {review.tasks.some(task => task.id === '0') && <a href={`${trajectoryLink('0')}#replan-tool-event-5`}>查看任务 #0 的首轮交互</a>}
  </section>;
}

function PlannerFinding({ review }: { review: ChannelReview }) {
  const pairs = review.pairwise.filter(pair => pair.right === 'current-control');
  if (!pairs.length) return null;
  return <section className="cr-finding" aria-labelledby="planner-finding">
    <h2 id="planner-finding">相对最新无规划</h2>
    {pairs.map(pair => <p key={pair.left}>
      {armLabel(pair.left, review.benchmark)} <strong>{percentagePoints(pair.success_rate_delta)}</strong> 个百分点，
      {integer.format(pair.scored_pairs)} 题均获评分
      {pair.task_bootstrap_95_percent_interval
        && <>（95% 配对区间 {pair.task_bootstrap_95_percent_interval.map(percentagePoints).join(' 至 ')}）</>}。
    </p>)}
  </section>;
}

function ScienceWorldWins({ tasks, withHints = false }: { tasks: TaskReview[]; withHints?: boolean }) {
  const groups = new Map<string, TaskReview[]>();
  for (const task of tasks) {
    if (!task.subtask_name) continue;
    const group = groups.get(task.subtask_name);
    if (group) group.push(task);
    else groups.set(task.subtask_name, [task]);
  }
  const left: Arm = withHints ? 'rules-mpo' : 'mpo-initial';
  const right: Arm = withHints ? 'rules-only' : 'current-control';
  const pairedArms = [left, right];
  const links = (rows: TaskReview[]) => rows.length ? rows.map((task, index) => <span key={task.id}>
    {index > 0 && '、'}<a href={trajectoryLink(task.id, pairedArms)}>#{task.id}</a>
  </span>) : '0';
  return <details className="cr-provenance"><summary>按 {groups.size} 类任务核查{withHints ? '两个操作提示组' : ' MPO 与无规划'}</summary>
      <CompareTable label={withHints ? '各类任务的操作提示组独胜题' : '各类任务的 MPO 与无规划独胜题'}>
        <thead><tr><th scope="col">ScienceWorld 任务类型</th><th scope="col">双方获评 / 全部</th>
          <th scope="col">{withHints ? '仅提示＋MPO 组成功' : '仅 MPO 成功'}</th><th scope="col">{withHints ? '仅提示组成功' : '仅无规划成功'}</th></tr></thead>
        <tbody>{[...groups].map(([name, rows]) => {
          const scored = rows.filter(task => pairedArms.every(arm => task.conditions[arm].outcome.success !== null));
          const wins = (arm: Arm, other: Arm) => scored.filter(task =>
            task.conditions[arm].outcome.success && !task.conditions[other].outcome.success);
          return <tr key={name}><th scope="row" lang="en">{name}</th><td>{scored.length} / {rows.length}</td>
            <td>{links(wins(left, right))}</td><td>{links(wins(right, left))}</td></tr>;
        })}</tbody>
      </CompareTable>
    </details>;
}

function ScienceWorldPairs({ review }: { review: ChannelReview }) {
  const matched = review.mpo_matched_initial;
  return <section className="cr-section" aria-labelledby="science-pair-title" id="mpo-gains">
    <div className="cr-section-head"><h2 id="science-pair-title">哪些任务改变了胜负</h2></div>
    {matched && <p className="cr-note">独立重置同一 variation 后，物品的描述顺序或动作名称有时会变化。
      MPO 和无规划有 {matched.task_count} 题的首轮观察与环境动作菜单逐字一致。
      {matched.pair && <>其中 {matched.pair.scored_pairs} 题双方获评，MPO 的成功率差为 {percentagePoints(matched.pair.success_rate_delta)} 个百分点
        {matched.pair.task_bootstrap_95_percent_interval &&
          `（95% 配对区间 ${matched.pair.task_bootstrap_95_percent_interval.map(percentagePoints).join(' 至 ')}）`}。</>}</p>}
    <ScienceWorldWins tasks={review.tasks} />
  </section>;
}

type AnalysisProps = { review: ChannelReview; reportLink?: Components['a'] };

function MpoGains({ review, reportLink }: AnalysisProps) {
  const runs = review.conditions;
  if (review.benchmark === 'sciworld' && runs['mpo-initial']) return <ScienceWorldPairs review={review} />;
  if (review.benchmark !== 'alfworld' || runs['mpo-initial']?.provenance.run !== 'mpo-initial-v05-20261209'
    || runs['current-control']?.provenance.run !== 'deepseek-planner-v05-20261209'
    || runs['qwen-text']?.provenance.run !== 'qwen-planner-v05-rerun-20261209') return null;

  const ReportLink = reportLink;
  return <section id="mpo-gains" className="cr-section cr-report" aria-labelledby="mpo-gains-title">
    {ReportLink && <nav aria-label="判分规则相关材料" className="cr-report-links">
      <a href="#原四组的得分差异">原四组的得分差异</a>
      <ReportLink href="README.md#本轮协议">完整协议</ReportLink>
      <ReportLink href="phase-report.md#阶段结论">阶段结论</ReportLink>
      <ReportLink href="../../data/alfworld/README.md#怎样复算成本">成本复算</ReportLink>
    </nav>}
    <ReactMarkdown remarkPlugins={[remarkGfm]} rehypePlugins={[rehypeSlug]} components={{
      h1: ({ children }) => <h2 id="mpo-gains-title">{children}</h2>,
      h2: ({ children, id }) => <h3 id={id}>{children}</h3>,
      table: ({ children }) => <CompareTable label="按题面措辞比较成功数" compact>{children}</CompareTable>,
      a: reportLink ?? (({ href, children }) => href?.split('#')[0].endsWith('.md')
        ? <span title={href}>{children}</span>
        : <a href={href?.replace('/reviews/alfworld-mpo/', './')}>{children}</a>),
    }}>{mpoGains}</ReactMarkdown>
  </section>;
}

function ScoringRuleResults({ review }: { review: ChannelReview }) {
  const comparison = review.scoring_rule_comparison;
  if (!comparison) return null;
  const { groups } = comparison;
  const science = review.benchmark === 'sciworld';
  const guidance = science ? '操作提示' : '判分规则';
  const primary = science ? groups.all : groups.focus ?? groups.all;
  const { original: old, with_rules: current } = primary;
  const net = current.successes['rules-mpo'] - current.successes['rules-only'];
  const bothSucceeded = current.successes['rules-mpo'] - (current.wins['rules-mpo'] ?? 0);
  const labels: readonly (readonly [keyof typeof groups, string])[] = science ? [
    ['all', '全部任务'], ['matched_initial', '两组首轮观察和环境菜单逐字一致'],
  ] : [
    ['focus', '只描述干净或冷却'], ['clean', '其中的清洁题'], ['cool', '其中的冷却题'],
    ['other', '其余任务'], ['all', '全部任务'],
  ] as const;
  return <section id="scoring-rules" className="cr-section cr-report" aria-labelledby="rules-title">
    <div className="cr-section-head"><h2 id="rules-title">给两组相同的{guidance}后，MPO 还能多做对几题？</h2></div>
    <p>预先指定的 {primary.size} 题中有 {current.scored_pairs} 题共同获评。仅给{guidance}成功 {current.successes['rules-only']} 题，
      再给 MPO 规划成功 {current.successes['rules-mpo']} 题，净差 {net > 0 ? '+' : ''}{net} 题。
      原实验中，无规划组成功 {old.successes['current-control']}/{old.scored_pairs}，MPO 组成功 {old.successes['mpo-initial']}/{old.scored_pairs}。</p>
    <CompareTable label={`同一${guidance}下的 MPO 配对结果`}>
      <thead><tr><th scope="col">任务范围</th><th scope="col">共同获评 / 题数</th><th scope="col">仅{guidance}成功</th>
        <th scope="col">{guidance}＋MPO 成功</th><th scope="col">仅加 MPO 组胜 / 仅对照组胜</th>
        <th scope="col">差值（百分点）</th><th scope="col">95% 配对区间</th></tr></thead>
      <tbody>{labels.map(([key, label]) => {
        const group = groups[key];
        if (!group) return null;
        const { size, with_rules: pair } = group;
        return <tr key={key}><th scope="row">{label}</th><td>{pair.scored_pairs} / {size}</td>
          <td>{pair.successes['rules-only']}</td><td>{pair.successes['rules-mpo']}</td>
          <td>{pair.wins['rules-mpo']} / {pair.wins['rules-only']}</td><td>{percentagePoints(pair.success_rate_delta)}</td>
          <td>{pair.task_bootstrap_95_percent_interval?.map(percentagePoints).join(' 至 ') ?? '—'}</td></tr>;
      })}</tbody>
    </CompareTable>
    <p className="cr-note">主要比较中，两组同时成功 {bothSucceeded} 题，同时失败 {current.ties - bothSucceeded} 题。
      表中成功数只计双方均获评分的同题，差值为{guidance}＋MPO 减去仅{guidance}。
      {current.scored_pairs < primary.size && <>计入全部缺评可能取值后，差值范围为
        {current.full_split_missing_outcome_bounds.map(percentagePoints).join(' 至 ')} 个百分点。</>}
      {science ? <a href={trajectoryLink(review.tasks[0].id, ruleArms)}>并排查看两个操作提示组</a>
        : <a href="./analysis.html?subset=focus#tasks">查看这 {primary.size} 题并对读两组轨迹</a>}</p>
    {science && <>
      {window.location.pathname.startsWith('/reviews/') &&
        <p><a href="/documents/experiments%2Fsciworld-stage-delegation%2Fv05-mpo-plan-utility">对读三种规划原文与两道调色题的动作重放</a></p>}
      <details className="cr-provenance"><summary>两组共用的英文操作提示</summary><p lang="en">{comparison.rules}</p></details>
      <ScienceWorldWins tasks={review.tasks} withHints />
    </>}
  </section>;
}

function apiErrorLabel(role: 'planner' | 'executor', error: string) {
  const actor = role === 'planner' ? 'Planner' : 'Executor';
  if (/timeout|timed out/i.test(error)) return `${actor} 请求超时`;
  if (/connection/i.test(error)) return `${actor} 连接错误`;
  if (/ratelimit/i.test(error)) return `${actor} 请求收到 HTTP 429`;
  return `${actor} 请求错误`;
}

const phaseLabels = { initial_planner: '初始规划', replanner: '重规划', executor: 'Executor' };

function MissingScores({ review }: { review: ChannelReview }) {
  const rows = review.tasks.flatMap(task => reviewArms(review).flatMap(arm => {
    const cause = task.conditions[arm].missing_cause;
    return cause ? [{ task, arm, cause }] : [];
  }));
  const kinds = { api: '接口或网络', model_output: '模型回复', runtime: '运行异常' };
  const count = (kind: keyof typeof kinds) => rows.filter(row => row.cause.kind === kind).length;
  return <section className="cr-section" aria-labelledby="missing-title" id="missing-scores">
    <div className="cr-section-head"><h2 id="missing-title">最终缺评原因</h2></div>
    <p className="cr-note">逐条核对最后一次请求、返回内容和停止事件。共 {rows.length} 条缺评，
      其中接口或网络 {count('api')} 条，模型回复无法按协议执行 {count('model_output')} 条，其他运行异常 {count('runtime')} 条。</p>
    {rows.length > 0 && <details className="cr-provenance"><summary>查看每条缺评的请求与回复</summary>
      <CompareTable label="逐条缺评证据">
        <thead><tr><th scope="col">任务 / 条件</th><th scope="col">停止位置</th><th scope="col">错误</th>
          <th scope="col">模型回复</th><th scope="col">轨迹证据</th></tr></thead>
        <tbody>{rows.map(({ task, arm, cause }) => {
          const event = cause.model_event_id ?? cause.event_id;
          const reason = cause.error === 'truncated_response' ? '回复达到输出上限'
            : cause.error === 'missing_plan' ? (cause.phase === 'replanner' ? '未解析出编号步骤或 KEEP' : '未解析出编号步骤')
            : kinds[cause.kind];
          return <tr key={task.id + arm}><th scope="row">#{task.id}<small>{armLabel(arm, review.benchmark)}</small></th>
            <td>{cause.phase ? phaseLabels[cause.phase] : kinds[cause.kind]}<small>已执行 {cause.environment_steps} 步</small></td>
            <td>{reason}<small><code>{cause.error}</code></small></td>
            <td>{cause.response_received == null ? '见停止事件' : cause.response_received ? cause.finish_reason ?? '已收到' : '未收到'}
              {cause.completion_tokens != null && <small>输出 {cause.completion_tokens} / {cause.output_limit} token</small>}</td>
            <td><a href={trajectoryLink(task.id, [arm]) + '#' + eventAnchor(arm, event)}>查看 E{event}</a></td></tr>;
        })}</tbody>
      </CompareTable>
    </details>}
  </section>;
}

function Recoveries({ review }: { review: ChannelReview }) {
  const rows = review.tasks.flatMap(task => reviewArms(review).flatMap(arm => {
    const trial = task.conditions[arm];
    return trial.recovery ? [{ task, arm, trial, recovery: trial.recovery }] : [];
  }));
  if (rows.length === 0) return null;
  const results = <CompareTable label="API 故障补跑结果">
      <thead><tr><th scope="col">任务</th><th scope="col">条件</th><th scope="col">前一次失败</th>
        <th scope="col">补跑结果</th><th scope="col">对话轨迹</th></tr></thead>
      <tbody>{rows.map(({ task, arm, trial, recovery }) => {
        const previous = archivedAttempts(trial).find(attempt => attempt.path === recovery.archived);
        return <tr key={`${task.id}-${arm}`}>
          <th scope="row"><code>#{task.id}</code></th>
          <td><span className={`cr-arm cr-${arm}`}>{armLabel(arm, review.benchmark)}</span></td>
          <td>{apiErrorLabel(recovery.role, recovery.error)}<small><code>{recovery.error}</code></small>
            {recovery.previous_cause?.phase && <small>{phaseLabels[recovery.previous_cause.phase]}未收到回复，
              已执行 {recovery.previous_cause.environment_steps} 步</small>}</td>
          <td><span className={`cr-result cr-result-${trial.outcome.success}`}>{outcomeLabel(trial.outcome)}</span>
            {trial.outcome.reward !== null && (review.benchmark === 'sciworld'
              ? ` · 原生分 ${Math.round(100 * trial.outcome.reward)}` : ` · 奖励 ${trial.outcome.reward}`)}
            {recovery.final_error ? <small><code>{recovery.final_error}</code></small>
              : trial.outcome.success === null && <small>{reasonLabels[trial.outcome.reason] ?? trial.outcome.reason}</small>}</td>
          <td><div className="cr-recovery-links">
            <a href={trajectoryLink(task.id, [arm]) + (recovery.event_id ? `#${eventAnchor(arm, recovery.event_id)}` : '')}>
              {recovery.method === 'resume_unanswered_request' ? `从原请求 E${recovery.event_id} 续跑` : '查看最终轨迹'}</a>
            {previous && <a href={`${trajectoryLink(task.id, [arm], previous.kind)}#${arm}-api-error`}>查看前一次失败
              {recovery.previous_event_id && ` E${recovery.previous_event_id}`}</a>}
            {trial.transport_retries && <a href={'./' + trial.transport_retries.path}>同一请求重试 {trial.transport_retries.count} 次</a>}
          </div></td>
        </tr>;
      })}</tbody>
    </CompareTable>;
  return <section className="cr-section" aria-labelledby="recovery-title" id="recoveries">
    <div className="cr-section-head"><h2 id="recovery-title">API 故障补跑</h2></div>
    {review.benchmark === 'sciworld' ? <>
      <p className="cr-note">首轮有 {rows.length} 条轨迹因请求未收到回复而补跑。
        其中 {rows.filter(row => row.trial.outcome.success !== null).length} 条在补跑后获得环境评分。
        补跑在相同 variation 上重新取样，沿用原模型、提示和逐条预算。原始尝试和请求成本均保留。</p>
      {review.provider_quota_switches?.map(change => <p className="cr-note" key={change.at}>
        {new Date(change.at).toLocaleString('zh-CN', { timeZone: 'Asia/Shanghai', hour12: false })}（北京时间）切换凭据。
        {change.model} 的接口返回 HTTP {change.http_status}，原因是“{change.reason}”。
        <code>{change.from}</code>{change.to && <> → <code>{change.to}</code></>}。
        {change.evidence === 'provider-checks.jsonl' && <><a href="./data/provider-checks.jsonl">脱敏诊断记录</a>。
          早期逐条日志只记录了 SDK 的 429 错误，无法从错误类型判断每次拒绝是否都因额度耗尽。</>}
      </p>)}
      <details className="cr-provenance"><summary>查看逐条补跑记录</summary>{results}</details>
    </> : results}
  </section>;
}

function KeepReview({ review }: { review: ChannelReview }) {
  const arm = 'deepseek-text';
  const rows = review.tasks.flatMap(task => {
    const trial = task.conditions[arm];
    return trial.keep_review ? [{ task, outcome: trial.original_outcome ?? trial.outcome,
      scored: Boolean(trial.scored_attempt), supplemental: trial.keep_review }] : [];
  });
  const followups = review.tasks.flatMap(task => {
    const result = task.conditions[arm].keep_followup;
    return result ? [{ task, result }] : [];
  });
  if (rows.length === 0) return null;
  return <section className="cr-section cr-keep-review" aria-labelledby="keep-review-title" id="keep-review">
    <div className="cr-section-head"><h2 id="keep-review-title">KEEP 格式复评</h2></div>
    {followups.length > 0 && <>
      <h3 id="keep-followup">第二次续跑</h3>
      <p className="cr-note">从再次卡住的位置继续。运行器将带一个多余 <code>&lt;/plan&gt;</code> 的原始回复识别为 KEEP。</p>
      <CompareTable label="KEEP 第二次续跑结果">
        <thead><tr><th scope="col">任务</th><th scope="col">原生评分</th><th scope="col">环境步（续跑前 → 终局）</th>
          <th scope="col">停止原因</th><th scope="col">对话轨迹</th></tr></thead>
        <tbody>{followups.map(({ task, result }) => <tr key={task.id}>
          <th scope="row"><code>#{task.id}</code></th>
          <td><span className={`cr-result cr-result-${result.outcome.success}`}>
            {result.outcome.reward ?? outcomeLabel(result.outcome)}
          </span></td>
          <td>{integer.format(result.prefix_environment_steps)} → {integer.format(result.environment_steps)}</td>
          <td>{reasonLabels[result.outcome.reason] ?? result.outcome.reason}</td>
          <td><a href={`${trajectoryLink(task.id, [arm], keepFollowupAttempt)}#${eventAnchor(arm, result.fork_event_id)}`}>
            查看第二次续跑
          </a></td>
        </tr>)}</tbody>
      </CompareTable>
      <h3>第一次续跑</h3>
    </>}
    <CompareTable label="KEEP 格式复评结果">
      <thead><tr><th scope="col">任务</th><th scope="col">原结果</th><th scope="col">续跑原生结果</th>
        <th scope="col">环境总步数</th><th scope="col">对话轨迹</th></tr></thead>
      <tbody>{rows.map(({ task, outcome, scored, supplemental }) => {
        const anchor = eventAnchor(arm, supplemental.fork_event_id);
        return <tr key={task.id}>
          <th scope="row"><code>#{task.id}</code></th>
          <td><span className={`cr-result cr-result-${outcome.success}`}>{outcomeLabel(outcome)}</span></td>
          <td><span className={`cr-result cr-result-${supplemental.outcome.success}`}>{outcomeLabel(supplemental.outcome)}</span>
            {supplemental.outcome.reward !== null && <> · 奖励 {supplemental.outcome.reward}</>}</td>
          <td>{integer.format(supplemental.environment_steps)}</td>
          <td><div className="cr-recovery-links">
            <a href={`${trajectoryLink(task.id, [arm], scored ? 'original' : undefined)}#${anchor}`}>查看原始回复</a>
            <a href={`${trajectoryLink(task.id, [arm], keepReviewAttempt)}#${anchor}`}>查看补充轨迹</a>
          </div></td>
        </tr>;
      })}</tbody>
    </CompareTable>
    <p className="cr-note">第一次续跑只在分叉处去掉一个重复的 <code>&lt;/plan&gt;</code>，然后继续执行。</p>
  </section>;
}

export default function ChannelAnalysis({ review, reportLink }: AnalysisProps) {
  useEffect(() => {
    let anchor;
    try { anchor = decodeURIComponent(window.location.hash.slice(1)); } catch { return; }
    if (anchor) document.getElementById(anchor)?.scrollIntoView({ behavior: 'instant' });
  }, []);
  const plannerModel = review.review_kind === 'planner-model';
  const conditions = reviewArms(review);
  const executor = review.conditions[plannerModel ? 'current-control' : 'executor-only'].provenance.models.executor.model;
  const planner = review.conditions['replan-action']?.provenance.models.planner?.model;
  return <main id="content" className={`cr-analysis${plannerModel ? ' cr-planner-model' : ''}`}>
    <header className="cr-page-heading">
      <div><h1>{benchmarkLabel(review)} {plannerModel ? 'Planner 对照' : '三组对照'}</h1>
        <p>{review.benchmark === 'sciworld' ? 'MPO 测试清单' : '官方未见测试集'} · {review.task_count} 道题 · {review.terminal_coverage} 条终局轨迹</p></div>
      <a className="cr-button cr-primary" href={trajectoryLink()}>打开对话轨迹</a>
    </header>
    {review.fixture && <p role="status" className="cr-fixture">
      预览数据 · {plannerModel ? 'Qwen 列采用历史文本轨迹' : '无规划列采用历史轨迹'}
    </p>}
    {review.family_rule_comparison && <section id="family-rules" className="cr-section cr-report" aria-labelledby="family-title">
      <div className="cr-section-head"><h2 id="family-title">按题型给固定规则能补回多少题？</h2></div>
      <p>在三组共同获评的 {review.family_rule_comparison.common.n} 道题中，加入 MPO 相对仅提示净增
        {' '}{review.family_rule_comparison.common.differences[0].net} 题。题型规则相对仅提示的净增为
        {' '}{review.family_rule_comparison.common.differences[1].net} 题，MPO 相对题型规则的净差为
        {' '}{review.family_rule_comparison.common.differences[2].net} 题。</p>
      <p><a href="./data/family-rulebook.json">冻结的英文规则</a>{' · '}
        <a href={trajectoryLink(review.tasks[0].id, ['rules-only', 'family-rules', 'rules-mpo'])}>三组逐题轨迹</a>
        {window.location.pathname.startsWith('/reviews/') && <> · <a href="/documents/experiments%2Fsciworld-stage-delegation%2Ffamily-rules-v1%2Fresults">
          配对区间、旧独胜题去向与剩余差异逐题报告</a></>}</p>
    </section>}
    <ScoringRuleResults review={review} />
    {plannerModel ? <PlannerFinding review={review} /> : <ChannelFinding review={review} />}
    {plannerModel && <MpoGains review={review} reportLink={reportLink} />}
    <Metrics review={review} />
    <PairedResults review={review} />
    {review.benchmark === 'sciworld' && <MissingScores review={review} />}
    {plannerModel && <><Recoveries review={review} /><KeepReview review={review} /></>}
    <TaskTable review={review} />
    <section className="cr-section" aria-labelledby="source-title">
      <div className="cr-section-head"><h2 id="source-title">实验设置</h2></div>
      {plannerModel ? <p className="cr-note">各组使用同一批任务，沿用 {executor} Executor、采样设置和执行预算。
        最新无规划与 DeepSeek Planner 同批运行，Qwen Planner 在随后批次独立复跑。
        {conditions.includes('mpo-initial') && 'MPO 组在首条 User 消息中收到发布的规划，随后由 Executor 独立执行。'}
        {review.scoring_rule_comparison && '新增的两组在首条 User 消息中收到相同提示，仅一组额外收到同题 MPO 规划。'}</p> :
        <p className="cr-note">三组固定 Executor {executor}。有规划组使用 {planner ?? '同一 Planner'}。
          每题各跑一次，无规划组{review.fixture ? '采用历史轨迹预览' : '独立复跑'}。同题配对固定游戏与公开初态，保留单次采样和运行批次的限制。</p>}
      <details className="cr-provenance"><summary>查看各组运行来源</summary>
        <dl>{conditions.map(arm => {
          const source = review.conditions[arm].provenance;
          return <div key={arm}><dt>{armLabel(arm, review.benchmark)}</dt><dd><code>{source.run}</code> · {source.protocol_version}
            {plannerModel && source.models.planner?.model && <small>Planner {source.models.planner.model}</small>}
            <small>{source.budgets.executor_limit} 环境步 / {source.budgets.executor_call_limit} 次 Executor 调用</small></dd></div>;
        })}</dl>
        <a href="./data/index.json">查看比较数据 JSON</a>
        {conditions.includes('mpo-initial') && <> · <a href="./baseline_results.jsonl">逐题逐组结果 JSONL</a>
          {' · '}<a href="./data/mpo-plans.json">MPO 规划和来源行</a></>}
      </details>
    </section>
  </main>;
}
