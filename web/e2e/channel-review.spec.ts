import { expect, test } from '@playwright/test';
import { arms } from '../src/content/channelReview';

test('opens original tool arguments and filters selected comparison groups', async ({ page }) => {
  const usage = { calls: 1, calls_with_token_usage: 1, total_tokens: 30 };
  const cost = { planner: usage, executor: usage, environment_steps: 1, archived_attempts: 0 };
  const replanning = { executor_trials: 1, trials_with_first_call_request: 1, requests_before_first_action: 1,
    requests: 1, literal_placeholder_requests: 1, keep_decisions: 1, revision_decisions: 0 };
  const provenance = { run: 'test-run', protocol_version: 'stage-delegation-v0.5',
    models: { executor: { model: 'DeepSeek-V4.1-Flash' } }, budgets: { executor_limit: 30, executor_call_limit: 60 } };
  const outcome = { success: true, reward: 1, reason: 'task_finish' };
  const goals = ['heat the apple', 'clean the mug', 'find the bowl', 'cool the mug', 'find the key'];
  const requestArms = new Map([['0', 'replan-tool'], ['2', 'replan-action'], ['3', 'replan-action'], ['4', 'replan-tool']]);
  const deliveredIds = new Set(['0', '2']);
  const revisedPlan = '1. Put the apple in the microwave.';
  const revisedAction = 'Action: put apple in microwave';
  await page.route('**/data/index.json', route => route.fulfill({ json: {
    schema_version: 1, task_count: goals.length, terminal_coverage: goals.length * 3, fixture: false, pairwise: [],
    conditions: Object.fromEntries(arms.map(arm => [arm, { results: { terminal: goals.length, success: goals.length, failure: 0, unscored: 0 },
      cost, replanning, provenance }])),
    tasks: goals.map((goal, index) => {
      const id = String(index);
      return { id, goal, conditions: Object.fromEntries(arms.map(arm => {
        const trace = `data/traces/${arm}/${id}.json`;
        const requested = requestArms.get(id) === arm;
        return [arm, {
          outcome, cost, attempts: [], trace,
          replanning: { ...replanning, requests: Number(requested), revision_decisions: Number(requested && id !== '3') },
          ...(requested && deliveredIds.has(id) && { delivered_revisions: {
            [trace]: [{ decision_event_id: 5, executor_event_id: 6 }],
          } }),
        }];
      })) };
    }),
  } }));
  await page.route('**/data/traces/*/*.json', route => {
    const path = new URL(route.request().url()).pathname.split('/');
    const arm = path.at(-2);
    const id = path.at(-1)!.split('.')[0];
    const requested = requestArms.get(id) === arm;
    const kept = requested && id === '3';
    const delivered = requested && deliveredIds.has(id);
    return route.fulfill({ json: { task_id: id, condition: arm, outcome, events: [
      { event_id: 1, type: 'initial_observation', observation: 'The apple is on the countertop.' },
      { event_id: 2, type: 'model_call', role: 'executor', messages: [{ role: 'user', content: 'Recorded prompt' }],
        response: requested && arm === 'replan-tool'
          ? { tool_calls: [{ id: 'call-1', function: { name: 'request_help', arguments: '{"summary":"test"}' } }] }
          : requested ? { text: 'Action: replan' }
          : { text: 'Action: goto countertop 1' } },
      ...(requested ? [
        { event_id: 3, type: 'executor_report', report_kind: 'request_help', model_event_id: 2, summary: 'test' },
        { event_id: 4, type: 'model_call', role: 'planner', response: { text: kept ? '<plan>KEEP</plan>' : revisedPlan } },
        { event_id: 5, type: 'planner_decision', model_event_id: 4, report_event_id: 3,
          ...(kept ? { plan_action: 'keep', instruction: 'Find the mug.' }
            : { instruction: revisedPlan, plan_update: { kind: 'revision', steps: [revisedPlan] } }) },
      ] : []),
      ...(delivered ? [
        { event_id: 6, type: 'model_call', role: 'executor', response: { text: revisedAction },
          messages: arm === 'replan-tool' ? [{ role: 'tool', tool_call_id: 'call-1', content: revisedPlan }]
            : [{ role: 'user', content: `<plan>\n${revisedPlan}\n</plan>` }] },
        { event_id: 7, type: 'tool_event', action: 'put apple in microwave', dispatched: true },
      ] : []),
      { event_id: delivered ? 8 : requested ? 6 : 3, type: 'stop', reason: 'task_finish', real_environment_steps: 1 },
    ] } });
  });

  await page.goto('/analysis.html');
  await expect(page.getByRole('heading', { name: 'ALFWorld 三组对照' })).toBeVisible();
  await page.getByRole('searchbox', { name: '任务搜索' }).fill('apple');
  await expect(page.getByRole('table', { name: '逐题终局结果' }).getByRole('row')).toHaveCount(2);
  await page.getByRole('link', { name: '#0 heat the apple' }).click();
  await expect(page).toHaveURL(/trajectories\.html\?task=0&q=apple$/);
  const lanes = page.locator('.cr-lane');
  const groups = page.getByRole('group', { name: '对照组' });
  const textArm = groups.getByRole('checkbox', { name: '文本动作' });
  const toolArm = groups.getByRole('checkbox', { name: '原生工具' });
  const controlArm = groups.getByRole('checkbox', { name: '无规划' });
  await expect(page.getByLabel('阅读方式')).toHaveCount(0);
  await expect(textArm).toBeChecked();
  await expect(toolArm).toBeChecked();
  await expect(controlArm).toBeChecked();
  await expect(lanes).toHaveCount(3);
  const toolReply = page.getByRole('region', { name: '原生工具 · 对话内容' })
    .getByRole('article', { name: 'Executor · 模型回复 · E2' });
  await toolReply.getByText('原生工具参数', { exact: true }).click();
  await expect(toolReply.getByRole('region', { name: 'request_help 原始参数' })).toHaveText('{"summary":"test"}');
  await toolReply.getByText('原始提示 · 1 条消息', { exact: true }).click();
  await expect(toolReply.getByRole('region', { name: 'user 消息 1' })).toHaveText('Recorded prompt');
  await textArm.uncheck();
  await toolArm.uncheck();
  await expect(lanes).toHaveCount(1);
  await expect(page.getByRole('heading', { name: '无规划', exact: true })).toBeVisible();

  await page.getByRole('link', { name: '返回逐题结果' }).click();
  await expect(page.getByRole('searchbox', { name: '任务搜索' })).toHaveValue('apple');
  await expect(page.getByRole('table', { name: '逐题终局结果' }).getByRole('row')).toHaveCount(2);

  await page.goto('/trajectories.html?task=1');
  const filter = page.getByLabel('轨迹筛选');
  const task = page.getByRole('combobox', { name: '任务', exact: true });
  await expect(task.locator('option')).toHaveCount(5);
  await filter.selectOption('replan');
  await expect(task.locator('option')).toHaveText(['#0 · heat the apple', '#2 · find the bowl', '#3 · cool the mug', '#4 · find the key']);
  await expect(task).toHaveValue('0');
  await page.getByRole('button', { name: '下一题' }).click();
  await expect(task).toHaveValue('2');
  await expect(page).toHaveURL(/filter=replan/);
  await page.reload();
  await expect(filter).toHaveValue('replan');
  await expect(task).toHaveValue('2');
  await page.getByRole('button', { name: '上一题' }).click();
  await expect(task).toHaveValue('0');
  await toolArm.uncheck();
  await controlArm.uncheck();
  await expect(task.locator('option')).toHaveText(['#2 · find the bowl', '#3 · cool the mug']);
  await expect(task).toHaveValue('2');
  await controlArm.check();
  await textArm.uncheck();
  await expect(page.getByText(/没有调用过 replan 的轨迹/)).toBeVisible();
  await expect(lanes).toHaveCount(0);
  await filter.selectOption('all');
  await expect(task.locator('option')).toHaveCount(5);
  await expect(lanes).toHaveCount(1);
  await expect(page).not.toHaveURL(/filter=replan/);

  await page.goto('/trajectories.html?task=3');
  await expect(filter.locator('option[value=revision]')).toHaveText('实际下发修订');
  await filter.selectOption('revision');
  await expect(task.locator('option')).toHaveText(['#0 · heat the apple', '#2 · find the bowl']);
  await expect(task).toHaveValue('0');
  await expect(page).toHaveURL(/filter=revision/);
  await page.reload();
  await expect(filter).toHaveValue('revision');

  const events = page.getByRole('combobox', { name: '事件' });
  await events.selectOption('planner');
  const lane = page.getByRole('region', { name: '原生工具', exact: true });
  await lane.getByRole('link', { name: '修订 E5' }).click();
  await expect(events).toHaveValue('all');
  await expect(page).toHaveURL(/#replan-tool-event-5$/);
  const plan = lane.getByRole('article', { name: '运行器 · 下发修订 · E5' });
  await expect(plan).toContainText(revisedPlan);
  await plan.getByRole('link', { name: 'Executor 接下来的回复 · E6' }).click();
  await expect(page).toHaveURL(/#replan-tool-event-6$/);
  await expect(lane.getByRole('article', { name: 'Executor · 收到修订计划 · E6' })).toContainText(revisedAction);

  await page.getByRole('button', { name: '下一题' }).click();
  await expect(task).toHaveValue('2');
  await expect(lanes).toHaveCount(3);
  await textArm.uncheck();
  await expect(lanes).toHaveCount(2);
  await expect(task.locator('option')).toHaveText(['#0 · heat the apple']);
  await expect(task).toHaveValue('0');
  const saved = new URL(page.url()).searchParams;
  expect(saved.get('view')).toBeNull();
  expect(saved.get('filter')).toBe('revision');
  expect(saved.get('arms')?.split(',').sort()).toEqual(['executor-only', 'replan-tool']);
  await page.reload();
  await expect(filter).toHaveValue('revision');
  await expect(textArm).not.toBeChecked();
  await expect(toolArm).toBeChecked();
  await expect(controlArm).toBeChecked();
  await expect(lanes).toHaveCount(2);
  const toolLaneBounds = await page.getByRole('region', { name: '原生工具', exact: true }).boundingBox();
  const controlLaneBounds = await page.getByRole('region', { name: '无规划', exact: true }).boundingBox();
  expect(toolLaneBounds!.x).toBeLessThan(controlLaneBounds!.x);

  await controlArm.uncheck();
  await expect(toolArm).toBeDisabled();
  await expect(toolArm).toBeChecked();
  await expect(lanes).toHaveCount(1);
  await textArm.check();
  await controlArm.check();
  await expect(lanes).toHaveCount(3);

  await page.goto('/trajectories.html?task=2&arms=replan-action%2Cexecutor-only&filter=revision');
  await expect(lanes).toHaveCount(2);
  await expect(textArm).toBeChecked();
  await expect(toolArm).not.toBeChecked();
  await expect(controlArm).toBeChecked();
  await expect(task.locator('option')).toHaveText(['#2 · find the bowl']);

  const collection = '/experiments?topic=alfworld-stage-delegation';
  await page.goto(collection);
  await page.locator('.review-links a[href*="alfworld-channels/analysis"]').click();
  await expect(page.locator('.site-navigation [aria-current]')).toHaveText('实验记录');
  await page.locator('.review-jumps a[href="#tasks"]').click();
  await page.getByRole('searchbox', { name: '任务搜索' }).fill('apple');
  await page.getByRole('link', { name: '#0 heat the apple' }).click();
  await expect(lanes).toHaveCount(3);
  await page.getByRole('link', { name: '修订 E5' }).click();
  await expect(page.locator('#replan-tool-event-5')).toBeFocused();
  await page.reload();
  await expect(page.locator('#replan-tool-event-5')).toBeFocused();
  const group = page.locator('#lane-replan-tool');
  const bar = await page.locator('.page-trail').boundingBox();
  expect((await group.boundingBox())!.y).toBeGreaterThanOrEqual(bar!.y + bar!.height);
  await page.getByRole('link', { name: '返回逐题结果' }).click();
  await expect(page.getByRole('searchbox', { name: '任务搜索' })).toHaveValue('apple');
  await expect(page.getByRole('heading', { name: '逐题结果' })).toBeInViewport();
  await page.getByRole('link', { name: '返回实验记录' }).click();
  await expect(page).toHaveURL(collection);
});

test('keeps the way back when local review data is missing', async ({ page }) => {
  await page.route('**/data/index.json', route => route.fulfill({ status: 404 }));
  await page.goto('/reviews/alfworld-mpo/analysis.html');
  await expect(page.getByRole('alert')).toContainText('无法读取这批运行数据');
  await expect(page.locator('.review-jumps')).toBeHidden();
  await page.getByRole('link', { name: '查看数据导出说明' }).click();
  await expect(page.getByRole('heading', { name: '离线核查与网页导出' })).toBeInViewport();
  await page.getByRole('link', { name: '返回对照分析' }).click();
  await page.getByRole('link', { name: '返回实验记录' }).click();
  await expect(page).toHaveURL('/experiments');
});

test('counts the KEEP continuation in the main results and preserves original attempts', async ({ page }) => {
  const sources = {
    'deepseek-text': 'stage-delegation',
    'qwen-text': 'replan-action',
    'current-control': 'executor-only',
  };
  const conditionOrder = Object.keys(sources);
  const usage = { calls: 1, calls_with_token_usage: 1, total_tokens: 30 };
  const cost = { planner: usage, executor: usage, environment_steps: 1, archived_attempts: 0 };
  const replanning = { executor_trials: 1, trials_with_first_call_request: 0, requests_before_first_action: 0,
    requests: 0, literal_placeholder_requests: 0, keep_decisions: 0, revision_decisions: 0 };
  const provenance = { run: 'test-run', protocol_version: 'stage-delegation-v0.5',
    models: { executor: { model: 'DeepSeek-V4.1-Flash' } }, budgets: { executor_limit: 30, executor_call_limit: 60 } };
  const success = { success: true, reward: 1, reason: 'task_finish' };
  const missing = { success: null, reward: null, reason: 'runtime_error' };
  const rejected = { ...missing, reason: 'protocol_error' };
  const exhausted = { success: false, reward: 0, reason: 'executor_call_budget' };
  const archived = 'data/attempts/current-control/16/2-api-missing.json';
  const suffix = 'data/keep-review/16.json';
  const followup = 'data/keep-followup/16.json';
  const duplicateKeep = '<plan>KEEP</plan>\n</plan>';
  const followupPlan = '1. Pick up the bowl before looking for the lamp.';
  const firstContinuation = [
    { event_id: 1, type: 'initial_observation', observation: 'The bowl is on the desk.' },
    { event_id: 2, type: 'model_call', role: 'planner', response: { text: '<plan>KEEP</plan>' } },
    { event_id: 3, type: 'model_call', role: 'planner', response: { text: duplicateKeep } },
  ];
  await page.route('**/data/index.json', route => route.fulfill({ json: {
    schema_version: 1, review_kind: 'planner-model', condition_order: conditionOrder,
    task_count: 1, terminal_coverage: 3, fixture: false, pairwise: [],
    conditions: Object.fromEntries(conditionOrder.map(arm => [arm, {
      results: { terminal: 1, success: Number(arm !== 'deepseek-text'), failure: Number(arm === 'deepseek-text'), unscored: 0 },
      cost, replanning, provenance,
    }])),
    tasks: [{ id: '16', goal: 'examine the bowl with the desklamp.', conditions: Object.fromEntries(
      Object.entries(sources).map(([arm, source]) => [arm, {
        outcome: arm === 'deepseek-text' ? exhausted : success, cost,
        source_condition: source, trace: `data/traces/${arm}/16.json`,
        attempts: arm === 'current-control' ? [{ kind: '2-api-missing', path: archived }] : [],
        ...(arm === 'current-control' && { recovery: {
          previous_attempt: 2, next_attempt: 3, error: 'APIConnectionError', role: 'executor', archived,
        } }),
        ...(arm === 'deepseek-text' && {
          original_outcome: rejected, scored_attempt: 'keep-followup',
          delivered_revisions: { [followup]: [{ decision_event_id: 8, executor_event_id: 9 }] },
          keep_review: { trace: suffix, outcome: rejected, fork_event_id: 2, environment_steps: 8 },
          keep_followup: { trace: followup, outcome: exhausted, fork_event_id: 3,
            prefix_environment_steps: 8, environment_steps: 13 },
        }),
      }]),
    ) }],
  } }));
  await page.route('**/data/traces/*/*.json', route => {
    const alias = new URL(route.request().url()).pathname.split('/').at(-2) as keyof typeof sources;
    const outcome = alias === 'deepseek-text' ? rejected : success;
    return route.fulfill({ json: { task_id: '16', condition: sources[alias], outcome, events: [
      { event_id: 1, type: 'initial_observation', observation: 'The bowl is on the desk.' },
      alias === 'deepseek-text'
        ? { event_id: 2, type: 'model_call', role: 'planner', response: { text: duplicateKeep } }
        : { event_id: 2, type: 'model_call', role: 'executor', response: { text: 'Action: go to the desk' } },
      { event_id: 3, type: 'stop', reason: outcome.reason, real_environment_steps: 1 },
    ] } });
  });
  await page.route(`**/${archived}`, route => route.fulfill({ json: {
    task_id: '16', condition: 'executor-only', outcome: missing, events: [
      { event_id: 1, type: 'initial_observation', observation: 'The bowl is on the desk.' },
      { event_id: 3, type: 'model_call', role: 'executor', error: 'APIConnectionError', response: null },
      { event_id: 4, type: 'stop', reason: 'runtime_error', real_environment_steps: 0 },
    ],
  } }));
  await page.route(`**/${suffix}`, route => route.fulfill({ json: {
    task_id: '16', condition: 'stage-delegation', outcome: rejected, events: [
      ...firstContinuation,
      { event_id: 4, type: 'stop', reason: 'protocol_error', real_environment_steps: 8 },
    ],
  } }));
  await page.route(`**/${followup}`, route => route.fulfill({ json: {
    task_id: '16', condition: 'stage-delegation', outcome: exhausted, events: [
      ...firstContinuation,
      { event_id: 4, type: 'planner_decision', model_event_id: 3, plan_action: 'keep', instruction: 'Find the bowl.' },
      { event_id: 5, type: 'model_call', role: 'executor', response: { text: 'Action: replan' } },
      { event_id: 6, type: 'executor_report', report_kind: 'request_help', model_event_id: 5, summary: 'Check the plan.' },
      { event_id: 7, type: 'model_call', role: 'planner', response: { text: followupPlan } },
      { event_id: 8, type: 'planner_decision', model_event_id: 7, report_event_id: 6, instruction: followupPlan,
        plan_update: { kind: 'revision', steps: [followupPlan] } },
      { event_id: 9, type: 'model_call', role: 'executor', response: { text: 'Action: take bowl 1 from desk 1' },
        messages: [{ role: 'user', content: `<plan>\n${followupPlan}\n</plan>` }] },
      { event_id: 10, type: 'stop', reason: 'executor_call_budget', real_environment_steps: 13 },
    ],
  } }));

  await page.goto('/analysis.html');
  await expect(page.getByRole('heading', { name: 'ALFWorld Planner 对照' })).toBeVisible();
  const metrics = page.getByRole('table', { name: '三组结果、求助与成本' });
  const missingRow = metrics.getByRole('row', { name: /失败 \/ 缺评/ });
  await expect(missingRow.getByRole('cell').first()).toHaveText('1 / 0');
  const taskResults = page.getByRole('table', { name: '逐题终局结果' });
  const taskRow = taskResults.getByRole('row', { name: /#16 examine/ });
  const deepseekScore = taskRow.getByRole('cell').first();
  await expect(deepseekScore).toContainText('失败');
  await expect(deepseekScore).toContainText('复评');
  const recovery = page.getByRole('table', { name: 'API 故障补跑结果' });
  await expect(recovery).toBeVisible();
  await expect(recovery.getByRole('link', { name: '查看前一次失败' })).toHaveAttribute('href',
    /task=16&arms=current-control&attempt=2-api-missing/);
  await taskResults.getByRole('link', { name: '#16 examine the bowl with the desklamp.' }).click();
  await expect(page.locator('.cr-lane')).toHaveCount(3);
  await expect(page.locator('.cr-conversation')).toHaveCount(3);
  const deepseekLane = page.getByRole('region', { name: 'DeepSeek Planner', exact: true });
  await expect(deepseekLane.getByLabel('尝试记录')).toHaveValue('keep-followup');
  await expect(deepseekLane.locator('.cr-lane-heading')).toContainText('失败');
  const groups = page.getByRole('group', { name: '对照组' });
  await groups.getByRole('checkbox', { name: 'DeepSeek Planner' }).uncheck();
  await groups.getByRole('checkbox', { name: '最新无规划' }).uncheck();
  await expect(page.locator('.cr-conversation')).toHaveCount(1);

  await page.goto('/trajectories.html?task=16&arms=current-control&attempt=2-api-missing#current-control-event-3');
  await expect(page.locator('.cr-lane')).toHaveCount(1);
  await expect(page.locator('#current-control-event-3')).toContainText('APIConnectionError');
  await page.getByLabel('尝试记录').selectOption('final');
  await expect(page.locator('.cr-lane-heading')).toContainText('成功');
  await expect(page.locator('.cr-conversation')).not.toContainText('APIConnectionError');

  await page.goto('/analysis.html#keep-review');
  const keep = page.getByRole('table', { name: 'KEEP 格式复评结果' });
  await expect(keep).toBeVisible();
  await expect(keep.getByText('缺评', { exact: true }).first()).toBeVisible();
  await expect(keep.getByRole('link', { name: '查看原始回复' })).toHaveAttribute('href', /attempt=original#/);
  await keep.getByRole('link', { name: '查看补充轨迹' }).click();
  await expect(page).toHaveURL(/attempt=keep-suffix#deepseek-text-event-2$/);
  await expect(page.locator('.cr-lane-heading')).toContainText('缺评');
  await expect(page.locator('#deepseek-text-event-2')).toContainText('<plan>KEEP</plan>');

  await page.goto('/analysis.html#keep-followup');
  const continuation = page.getByRole('table', { name: 'KEEP 第二次续跑结果' });
  await expect(continuation).toBeInViewport();
  const row = continuation.getByRole('row', { name: /#16/ });
  await expect(row.getByRole('cell', { name: '0', exact: true })).toBeVisible();
  await expect(row.getByRole('cell', { name: '8 → 13', exact: true })).toBeVisible();
  await expect(row).toContainText('Executor 调用耗尽');
  await row.getByRole('link', { name: '查看第二次续跑' }).click();
  await expect(page).toHaveURL(/attempt=keep-followup#deepseek-text-event-3$/);
  await expect(page.locator('.cr-lane-heading')).toContainText('失败');
  const fork = page.getByRole('article', { name: 'Planner · 模型回复 · E3' });
  await expect(fork).toContainText('保留当前计划');
  await fork.getByText('原始回复正文', { exact: true }).click();
  await expect(fork.getByRole('region', { name: '原始回复正文' })).toHaveJSProperty('textContent', duplicateKeep);
  await page.getByLabel('尝试记录').selectOption('keep-suffix');
  await expect(page.locator('.cr-lane-heading')).toContainText('缺评');
  await expect(fork).not.toContainText('保留当前计划');
  await page.getByLabel('尝试记录').selectOption('original');
  await expect(page).toHaveURL(/attempt=original$/);
  await expect(page.locator('.cr-lane-heading')).toContainText('缺评');
  await expect(fork).toHaveCount(0);

  await page.goto('/trajectories.html?task=16&arms=deepseek-text&filter=revision');
  await expect(page.getByRole('combobox', { name: '任务', exact: true }).locator('option')).toHaveCount(1);
  await expect(page.getByLabel('尝试记录')).toHaveValue('keep-followup');
  await expect(page.getByRole('link', { name: '修订 E8' })).toBeVisible();
});
