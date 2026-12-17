import type { Nodes, RootContent } from 'mdast';
import remarkGfm from 'remark-gfm';
import remarkParse from 'remark-parse';
import { unified } from 'unified';

export type DocumentCategory = 'project' | 'paper' | 'experiment' | 'research';
export const documentUrl = (id: string) => `/documents/${encodeURIComponent(id)}`;

export function isWorkspacePage(url: string) {
  const path = url.split(/[?#]/, 1)[0];
  return ['/', '/experiments', '/literature', '/decisions', '/questions', '/project'].includes(path)
    || path.startsWith('/documents/') || path.startsWith('/questions/')
    || /^\/reviews\/[\w-]+\/(analysis|trajectories)\.html$/.test(path);
}

export interface ResearchDetail {
  id: string;
  title: string;
  markdown: string;
}

export interface ResearchContent {
  date: string;
  stage: string;
  judgment: string;
  unknown: string;
  next: string;
  details: ResearchDetail[];
  sourcePath: string;
}

export interface ResearchDocument {
  id: string;
  path: string;
  title: string;
  category: DocumentCategory;
  markdown: string;
}

export interface DocumentSearchResult extends ResearchDocument {
  excerpt: string;
  bodyMatch?: string;
}

const sources = import.meta.glob<string>(
  [
    '../../../{README,AGENTS}.md',
    '../../../{RESEARCH,RESEARCH-*,DRAFT,DISCUSSION,PROPOSAL}.md',
    '../../../data/{alfworld,sciworld}/README.md',
    '../../../papers/**/*.md',
    '../../../experiments/**/*.md',
    '!../../../experiments/planner-centered/runs/{runtime,data}/**/*.md',
    '../../../src/toolkit/README.md',
    '../../../src/recipe/**/README.md',
    '../../../archive/**/*.md',
  ],
  { eager: true, query: '?raw', import: 'default' },
);

// Vite skips hidden folders in production. Only include these two public templates.
const templates = import.meta.glob<string>(
  ['../../../.github/pull_request_template.md', '../../../.github/ISSUE_TEMPLATE/research-task.yml'],
  { eager: true, query: '?raw', import: 'default', exhaustive: true },
);

const assetSources = import.meta.glob<string>(
  [
    '../../../assets/**/*.{png,svg,pdf}',
    '../../../data/alfworld/*.{json,jsonl}',
    '../../../data/alfworld/sources/mpo/*.jsonl',
    '../../../data/sciworld/{sciworld_train_tasks,sciworld_dev_tasks,sciworld_test_tasks,mpo_test_plans}.jsonl',
    '../../../data/sciworld/{train_indices,dev_indices,test_indices,taskname2id}.json',
    '../../../data/sciworld/metaplan/metaplan_test_mpo.jsonl',
    '../../../data/{alfworld,sciworld}/comparison/baseline_results.jsonl',
    '../../../data/{alfworld,sciworld}/comparison/data/index.json',
    '../../../experiments/sciworld-stage-delegation/runs/*/{provider-checks.jsonl,provider-key-switches.json}',
    '../../../experiments/sciworld-stage-delegation/{v05-initial-plans.csv,v05-paint-replay.json,replay_paint_choices.py}',
    '../../../experiments/sciworld-stage-delegation/family-rules-v1/rulebook.json',
    '../../../experiments/sciworld-stage-delegation/runs/*/deepseek-control/source.json',
    '../../../experiments/sciworld-stage-delegation/runs/*/operation-hints/{manifest,source}.json',
    '../../../experiments/**/*.html',
    '!../../../experiments/planner-centered/runs/{runtime,data}/**/*.html',
  ],
  { eager: true, query: '?url', import: 'default' },
);
const assets = new Map(Object.entries(assetSources).map(([path, url]) => [path.replace(/^\.\.\/\.\.\/\.\.\//, ''), url]));

function categoryFor(path: string): DocumentCategory {
  if (!path.includes('/') && path !== 'README.md' && path !== 'AGENTS.md') return 'research';
  if (path.startsWith('papers/')) return 'paper';
  if (path.startsWith('experiments/')) return 'experiment';
  return 'project';
}

export const documents: ResearchDocument[] = Object.entries({ ...sources, ...templates })
  .map(([sourcePath, source]) => {
    const path = sourcePath.replace(/^\.\.\/\.\.\/\.\.\//, '');
    let markdown = source;
    if (path.endsWith('.yml')) markdown = '# 研究任务模板\n\n```yaml\n' + source.trimEnd() + '\n```\n';
    if (path === '.github/pull_request_template.md') markdown = '# PR 模板\n\n' + source;
    return {
      id: path.replace(/\.(?:md|yml)$/i, ''),
      path,
      title: (path.startsWith('archive/') ? '历史 · ' : '') + (markdown.match(/^#\s+(.+)$/m)?.[1].trim() ?? path.split('/').at(-1) ?? path),
      category: categoryFor(path),
      markdown,
    };
  })
  .sort((a, b) => a.path.localeCompare(b.path));

export const researchNavigation = [
  { id: 'DRAFT', label: '提案草稿' },
  { id: 'DISCUSSION', label: '研究讨论' },
];
export const researchNotes = documents.filter(doc => doc.id.startsWith('RESEARCH-'));

const archivedDocumentIds = new Map([
  ['NEXT_PHASE_PLAN', 'archive/NEXT_PHASE_PLAN-v1.2'],
  ['SERIAL_PLANNER_DRAFT', 'archive/SERIAL_PLANNER_DRAFT'],
]);

export function getDocument(id: string | undefined): ResearchDocument | undefined {
  if (!id) return undefined;
  let decoded = id;
  try {
    decoded = decodeURIComponent(id);
  } catch {
    return undefined;
  }
  const currentId = archivedDocumentIds.get(decoded) ?? decoded;
  return documents.find((document) => document.id === currentId);
}

export function parseResearch(markdown: string, sourcePath = 'RESEARCH.md'): ResearchContent {
  const details: ResearchDetail[] = [];
  const detailPattern = /<details\b([^>]*)>\s*<summary>([\s\S]*?)<\/summary>([\s\S]*?)<\/details>/g;
  const summaryMarkdown = markdown.replace(detailPattern, (_block, attributes: string, title: string, body: string) => {
    const id = attributes.match(/\bid\s*=\s*["']([^"']+)["']/)?.[1];
    if (!id) throw new Error(`${sourcePath}: each research detail needs an id`);
    if (details.some((detail) => detail.id === id)) {
      throw new Error(`${sourcePath}: duplicate detail id "${id}"`);
    }
    details.push({ id, title: title.trim(), markdown: body.trim() });
    return '';
  });

  if (details.length !== (markdown.match(/<details\b/g) ?? []).length) {
    throw new Error(`${sourcePath}: a research detail is missing its summary or closing tag`);
  }

  const sections = new Map<string, string>();
  const headings = [...summaryMarkdown.matchAll(/^##\s+([^\n]+)\n/gm)];
  headings.forEach((heading, index) => {
    const start = heading.index + heading[0].length;
    const end = headings[index + 1]?.index ?? summaryMarkdown.length;
    sections.set(heading[1].trim(), summaryMarkdown.slice(start, end).trim());
  });

  const requiredSection = (name: string): string => {
    const value = sections.get(name);
    if (!value) throw new Error(`${sourcePath}: missing section "${name}"`);
    return value;
  };
  const date = markdown.match(/更新[：:]\s*(\d{4}-\d{2}-\d{2})/)?.[1];
  const stage = markdown.match(/(?:当前)?阶段[：:]\s*([^。·\n]+)/)?.[1].trim();
  if (!date || !stage) throw new Error(`${sourcePath}: missing update date or research stage`);

  return {
    date,
    stage,
    judgment: requiredSection('当前判断'),
    unknown: requiredSection('最大未知'),
    next: requiredSection('下一步'),
    details,
    sourcePath,
  };
}

const researchDocument = documents.find((document) => document.path === 'RESEARCH.md');
if (!researchDocument) throw new Error('The repository is missing RESEARCH.md');
export const research = parseResearch(researchDocument.markdown, researchDocument.path);

export interface ResearchQuestion {
  id: string;
  title: string;
  question: string;
  evidence?: string;
  alternative?: string;
  status: string;
  boundary: string;
  groupId: string;
  markdown: string;
  diagram?: string;
  diagramCaption?: string;
}

export interface QuestionGroup {
  id: string;
  title: string;
  description: string;
  questions: ResearchQuestion[];
}

const markdownParser = unified().use(remarkParse).use(remarkGfm);
const nodeText = (node: Nodes): string => 'value' in node ? node.value
  : 'children' in node ? node.children.map(nodeText).join('') : '';
const nodeMarkdown = (node: RootContent, markdown: string) =>
  markdown.slice(node.position!.start.offset!, node.position!.end.offset!);

export function markdownSection(markdown: string, title: string) {
  const headings = markdownParser.parse(markdown).children.filter(node => node.type === 'heading' && node.depth === 2);
  const index = headings.findIndex(node => nodeText(node) === title);
  if (index < 0) return '';
  return markdown.slice(headings[index].position!.end.offset, headings[index + 1]?.position?.start.offset).trim();
}

function directionRows(markdown: string): Map<string, string[]> {
  const table = markdownParser.parse(markdown).children.find((node) => node.type === 'table');
  return new Map(table?.children.flatMap((row) => {
    const cells = row.children.map(nodeText);
    return /^D\d+$/.test(cells[0]) ? [[cells[0], cells]] : [];
  }) ?? []);
}

export function parseQuestionGroups(details: ResearchDetail[]): QuestionGroup[] {
  const menu = directionRows(details.find((item) => item.id === 'direction-menu')?.markdown ?? '');
  return details.filter((item) => item.id.startsWith('directions-')).map((group) => {
    const tree = markdownParser.parse(group.markdown);
    const comparison = directionRows(group.markdown);
    const headings = tree.children.flatMap((node, index) => {
      const id = node.type === 'heading' && node.depth === 3 ? nodeText(node).match(/^(D\d+)\s*·/)?.[1] : undefined;
      if (!id) return [];
      const previous = tree.children[index - 1];
      const start = previous && nodeMarkdown(previous, group.markdown).trim() === `<a id="${id.toLowerCase()}"></a>`
        ? previous.position!.start.offset! : node.position!.start.offset!;
      return [{ id, start }];
    });
    return {
      id: group.id,
      title: group.title,
      description: tree.children.find((node) => node.type === 'paragraph')?.children.map(nodeText).join('') ?? '',
      questions: headings.map(({ id, start }, index) => {
        const entry = menu.get(id);
        if (!entry) throw new Error(`RESEARCH.md: missing direction menu entry for ${id}`);
        const summary = comparison.get(id);
        const markdown = group.markdown.slice(start, headings[index + 1]?.start).trim();
        const nodes = markdownParser.parse(markdown).children;
        const diagramIndex = nodes.findIndex((node) => node.type === 'code' && node.lang === 'mermaid');
        const diagram = nodes[diagramIndex];
        const caption = nodes[diagramIndex - 1];
        return {
          id,
          title: entry[2],
          question: summary?.[1] ?? entry[4],
          evidence: summary?.[2],
          alternative: summary?.[3],
          status: entry[3],
          boundary: entry[4],
          groupId: group.id,
          markdown,
          diagram: diagram ? nodeMarkdown(diagram, markdown) : undefined,
          diagramCaption: caption?.type === 'paragraph' ? nodeText(caption) : undefined,
        };
      }),
    };
  });
}

export const historicalResearch = parseResearch(getDocument('archive/pre-v04/RESEARCH')!.markdown, 'archive/pre-v04/RESEARCH.md');
export const questionGroups = parseQuestionGroups(historicalResearch.details);
export const historicalCandidates = questionGroups.find((group) => group.id === 'directions-current')?.questions ?? [];
export const questions = questionGroups.flatMap((group) => group.questions);

function normalizePath(path: string): string | undefined {
  const parts: string[] = [];
  for (const part of path.split('/')) {
    if (!part || part === '.') continue;
    if (part === '..') {
      if (!parts.length) return undefined;
      parts.pop();
    } else {
      parts.push(part);
    }
  }
  return parts.join('/');
}

export function repositoryPath(href: string, fromPath: string) {
  if (!href || href.startsWith('#') || href.startsWith('//') || /^[a-z][\w+.-]*:/i.test(href)) return;
  let decodedPath: string;
  try {
    decodedPath = decodeURIComponent(href.split(/[?#]/, 1)[0]);
  } catch {
    return;
  }
  const directory = fromPath.split('/').slice(0, -1).join('/');
  return normalizePath(decodedPath.startsWith('/') ? decodedPath : `${directory}/${decodedPath}`);
}

export function resolveDocumentLink(href: string, fromPath: string, inExcerpt = false): string {
  // The README also serves readers outside the app. Keep its local workspace links in this tab.
  const workspace = href.replace(/^http:\/\/(?:localhost|127\.0\.0\.1):5173(?=\/)/, '');
  if (workspace !== href && isWorkspacePage(workspace)) return workspace;
  const normalized = inExcerpt && href.startsWith('#') ? fromPath : repositoryPath(href, fromPath);
  if (!normalized) return href;
  const hash = href.includes('#') ? href.slice(href.indexOf('#')) : '';
  if (normalized === 'index.html') return `/${hash}`;
  const document = documents.find((entry) => entry.path === normalized);
  return document ? documentUrl(document.id) + hash : (assets.get(normalized) ?? href);
}

export function searchText(markdown: string): string {
  return markdown
    .replace(/<[^>]*>/g, ' ')
    .replace(/!?\[([^\]]+)\]\([^)]+\)/g, '$1')
    .replace(/[`#*|>~]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

const searchable = new Map(documents.map(doc => [doc, searchText(doc.markdown)]));

export function matchPosition(text: string, term: string) {
  // Avoid matching a term such as MPO in the middle of "component".
  if (/^[a-z]{2,}$/i.test(term)) return text.search(new RegExp(`(?<![a-z])${term}|${term}(?![a-z])`, 'i'));
  return text.toLocaleLowerCase().indexOf(term);
}

function searchExcerpt(text: string, index: number) {
  let start = Math.max(0, index - 24);
  let end = start + 110;
  // Keep measurements such as +23/26 and 88.5% intact at both edges.
  const numeric = /[0-9.%％+−/-]/;
  while (start > 0 && numeric.test(text[start]) && numeric.test(text[start - 1])) start--;
  while (end < text.length && numeric.test(text[end - 1]) && numeric.test(text[end])) end++;
  return `${start ? '…' : ''}${text.slice(start, end)}${end < text.length ? '…' : ''}`;
}

export function searchDocuments(query: string, collection = documents): DocumentSearchResult[] {
  const terms = [...new Set(query.toLocaleLowerCase().trim().split(/\s+/).filter(Boolean))];
  if (!terms.length) return [];
  return collection.flatMap(doc => {
    const text = searchable.get(doc) ?? searchText(doc.markdown);
    const title = doc.title.toLocaleLowerCase();
    const path = doc.path.toLocaleLowerCase();
    let score = 0;
    let bodyMatch: string | undefined;
    let first = 0;
    for (const term of terms) {
      if (matchPosition(title, term) >= 0) score += 2;
      else if (matchPosition(path, term) >= 0) score++;
      else {
        const index = matchPosition(text, term);
        if (index < 0) return [];
        if (!bodyMatch || index < first) {
          first = index;
          bodyMatch = term;
        }
      }
    }
    const excerpt = bodyMatch || score === terms.length * 2 ? searchExcerpt(text, first) : doc.path;
    return [{ ...doc, score, excerpt, bodyMatch }];
  }).sort((a, b) => b.score - a.score || a.title.localeCompare(b.title));
}

// Directory indexes describe storage rules; nested README files can be real records.
export function getRecordDocuments(category: 'paper' | 'experiment', collection = documents): ResearchDocument[] {
  return collection.filter((document) => document.category === category && !/^(papers|experiments)\/README\.md$/i.test(document.path));
}
