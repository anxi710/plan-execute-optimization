import { expect, it } from 'vitest';
import { readStageReview } from './stageReview';

it('numbers repeated run titles without changing singleton titles or run IDs', () => {
  const run = (benchmark: string, task: string, id: string) => ({
    manifest: { benchmark, task_id: task },
    trial: { workspace_id: id, events: [], budgets: { executor_limit: 4 } },
  });
  const runs = readStageReview({ runs: [
    run('sciworld', 'conductivity-300', 'sciworld-300'),
    run('alfworld', '98', 'alfworld-98'),
    run('sciworld', 'conductivity-300', 'sciworld-300-retry-01'),
  ] });

  expect(runs.map(({ id, title }) => [id, title])).toEqual([
    ['sciworld-300', 'ScienceWorld · 300 · 第 1 次'],
    ['alfworld-98', 'ALFWorld · 98'],
    ['sciworld-300-retry-01', 'ScienceWorld · 300 · 第 2 次'],
  ]);
});

it('links recorded plan updates and the exact Executor feedback to the Planner calls', () => {
  const [run] = readStageReview({ runs: [{
    manifest: { benchmark: 'sciworld' },
    trial: { workspace_id: 'measurement', budgets: { executor_limit: 5 }, events: [
      { event_id: 2, type: 'model_call', role: 'planner' },
      { event_id: 3, type: 'planner_decision', model_event_id: 2,
        plan_update: { kind: 'initial', steps: ['Prepare the circuit.', 'Test the sample.'] } },
      { event_id: 8, type: 'executor_report', report_kind: 'request_help', summary: 'No reading yet.', evidence_refs: [3, 4] },
      { event_id: 9, type: 'model_call', role: 'planner' },
      { event_id: 10, type: 'planner_decision', model_event_id: 9, report_event_id: 8,
        plan_update: { kind: 'revision', reason: 'The circuit has no reading.', steps: ['Inspect the circuit.'] } },
      { event_id: 16, type: 'model_call', role: 'planner' },
      { event_id: 17, type: 'planner_decision', model_event_id: 16, report_event_id: 8 },
    ] },
  }] });

  expect(run.messages.flatMap(entry => entry.kind === 'model' ? [entry.plan] : [])).toEqual([
    { kind: 'initial', steps: ['Prepare the circuit.', 'Test the sample.'], feedback: undefined },
    { kind: 'revision', reason: 'The circuit has no reading.', steps: ['Inspect the circuit.'],
      feedback: { id: 8, kind: 'request_help', summary: 'No reading yet.', refs: [3, 4] } },
    undefined,
  ]);
});

it('keeps request, observation, and selected stage state in recorded order', () => {
  const prompt = [{ role: 'user', content: 'Find the newspaper.' }];
  const response = { text: '', tool_calls: [{ id: 'tool-1', function: { name: 'act', arguments: '{"action":"take newspaper 2"}' } }] };
  const written = {
    held: { value: 'newspaper 2', status: 'evidence_linked', evidence_refs: [2] },
    searched: { value: 'dresser', status: 'evidence_linked', evidence_refs: [2] },
  };
  const [run] = readStageReview({ runs: [{
    manifest: { benchmark: 'alfworld' },
    trial: { workspace_id: 'newspapers', budgets: { executor_limit: 4 }, events: [
      { event_id: 1, stage_id: 0, type: 'initial_observation', observation: 'Start.', observation_id: 1 },
      { event_id: 2, stage_id: 1, type: 'model_call', role: 'executor', messages: prompt, response },
      { event_id: 3, stage_id: 1, type: 'tool_event', action: 'take newspaper 2', observation: 'Taken.',
        dispatched: true, valid: true, observation_id: 2 },
      { event_id: 4, stage_id: 1, type: 'environment_state_updated', updates: written },
      { event_id: 5, stage_id: 1, type: 'executor_report', report_kind: 'complete_stage', evidence_refs: [2] },
      { event_id: 6, stage_id: 1, type: 'planner_decision', decision: 'dispatch', next_stage_id: 2 },
      { event_id: 7, stage_id: 2, type: 'stage_started', state_refs: ['held'], observation_id: 2 },
    ] },
  }] });

  expect(run.messages.map(message => [message.id, message.kind])).toEqual([
    [1, 'environment'], [2, 'model'], [3, 'environment'], [4, 'state'], [7, 'stage'],
  ]);
  expect(run.messages[1]).toMatchObject({ role: 'executor', messages: prompt, response });
  expect(run.messages[2]).toMatchObject({ observationId: 2, observation: 'Taken.', dispatched: true });
  expect(run.messages[3]).toMatchObject({ fields: { held: { refs: [2] }, searched: { refs: [2] } } });
  const stage = run.messages[4];
  expect(stage.kind === 'stage' && Object.keys(stage.fields)).toEqual(['held']);
});
