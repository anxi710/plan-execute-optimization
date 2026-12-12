import { getDocument, getRecordDocuments, markdownSection, type ResearchDocument } from './index';

export const experimentIndex = getDocument('experiments/README')!;
export const reviewLinks = markdownSection(experimentIndex.markdown, '对照与轨迹');
export const experiments = getRecordDocuments('experiment');
export const papers = getRecordDocuments('paper');

const topics = new Map([
  ['sciworld-stage-delegation', 'ScienceWorld'],
  ['alfworld-stage-delegation', 'ALFWorld'],
  ['planner-centered-v2', 'Planner-Centered v2'],
  ['planner-centered', 'Planner-Centered'],
  ['strategy-sampling', '战略采样'],
  ['general', '综合记录'],
]);

export function topicId(doc: ResearchDocument) {
  const [, folder, file] = doc.path.split('/');
  return file ? folder : 'general';
}

// Keep new experiment folders discoverable before they have a display name.
const folders = new Set(experiments.map(topicId));
export const experimentTopics = [...new Set([...topics.keys(), ...folders])]
  .filter(id => folders.has(id))
  .map(id => ({ id, name: topics.get(id) ?? id }));

export const kinds = { report: '报告', overview: '总览', analysis: '分析', protocol: '协议', run: '运行记录' };

export function recordKind({ path }: ResearchDocument): keyof typeof kinds {
  if (path.includes('/runs/')) return 'run';
  if (path.endsWith('/README.md')) return 'overview';
  if (/\/protocol(?:-design)?\.md$/.test(path)) return 'protocol';
  if (/(?:-report|\/results)\.md$/.test(path) || /^experiments\/[^/]+$/.test(path)) return 'report';
  return 'analysis';
}
