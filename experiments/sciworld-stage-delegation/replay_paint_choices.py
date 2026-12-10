"""Replay two recorded paint tasks offline and print the simulator evidence as JSON."""

import json
from pathlib import Path

from scienceworld import ScienceWorldEnv


TRACES = Path(__file__).resolve().parents[2] / 'data/sciworld/comparison/data/traces'
CASES = [
    ('18_27', 'deepseek-text', 14, 'replace', 'focus on paint in cup containing violet paint'),
    ('19_32', 'qwen-text', 12, 'insert', 'focus on paint in bowl'),
]


def replay(env, trial, events, split, operation, focus, changed):
    env.load(trial['subtask_name'], trial['variation_idx'], simplificationStr='easy', generateGoldPath=False)
    initial, info = env.reset()
    commands = [event['action'] for event in events]
    if changed:
        if operation == 'insert':
            commands.insert(split, focus)
        else:
            commands[split] = focus
    steps = []
    for index, action in enumerate(commands):
        if index == split:
            checkpoint = {
                'initial': initial,
                'feedback_and_scores': [(s['observation'], s['score']) for s in steps],
                'world': env.getObjectTree(),
                'menu': sorted(info['valid']),
            }
        observation, _, done, info = env.step(action)
        steps.append({'action': action, 'observation': observation.strip(), 'score': info['score']})
        if done:
            break
    if not done or len(steps) != len(commands):
        raise ValueError('The trace did not reach its recorded terminal step')
    for index, event in enumerate(events):
        if changed and index == split and operation == 'replace':
            continue
        pos = index + int(changed and operation == 'insert' and index >= split)
        if steps[pos]['observation'] != event['observation'].removeprefix('Observation: ').strip():
            raise ValueError(f"Feedback differs from recorded event {event['event_id']}")
    if not changed and info['score'] != round(100 * trial['outcome']['reward']):
        raise ValueError('Original score differs from the recorded score')
    return checkpoint, steps


def main():
    env = ScienceWorldEnv(envStepLimit=200)
    results = []
    try:
        for task, arm, event_id, operation, focus in CASES:
            path = TRACES / arm / f'{task}.json'
            trial = json.loads(path.read_text())
            events = [e for e in trial['events'] if e['type'] == 'tool_event' and e.get('dispatched')]
            split = next(i for i, e in enumerate(events) if e['event_id'] == event_id)
            pairs = []
            for order in [(False, True), (True, False), (False, True)]:
                versions = {changed: replay(env, trial, events, split, operation, focus, changed) for changed in order}
                before, original = versions[False]
                after, edited = versions[True]
                same = {key: before[key] == after[key] for key in before}
                if not same['feedback_and_scores']:
                    raise ValueError('The observed prefix differs between the two replays')
                pairs.append({'changed_first': order[0], 'matched_before_change': same,
                              'original': original, 'edited': edited})
            results.append({'task': task, 'condition': arm, 'edit_before_event': event_id,
                            'operation': operation, 'focus_action': focus, 'prefix_steps': split, 'pairs': pairs})
    finally:
        env.close()
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
