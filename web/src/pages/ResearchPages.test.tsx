import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { expect, it } from 'vitest';
import { documents, documentUrl, questions, historicalResearch } from '../content';
import { experiments, papers } from '../content/records';
import Collection from './Collection';
import Project from './Project';
import { Questions } from './ResearchPages';

it('indexes every report and nested run exactly once in its collection', () => {
  for (const category of ['paper', 'experiment'] as const) {
    const markup = renderToStaticMarkup(<MemoryRouter><Collection category={category} /></MemoryRouter>);
    const listed = [...markup.matchAll(/class="record-link"[^>]*href="([^"]+)"/g)].map(match => match[1]);
    const records = category === 'experiment' ? experiments : papers;
    expect(listed.sort()).toEqual(records.map(item => documentUrl(item.id)).sort());
  }
});

it('labels the preserved topic groups as historical', () => {
  const markup = renderToStaticMarkup(<MemoryRouter><Questions /></MemoryRouter>);

  for (const question of questions) expect(markup).toContain(`/questions/${question.id}`);
  for (const section of historicalResearch.details.filter((item) => item.id.startsWith('directions-') && !['directions-current', 'directions-foundation'].includes(item.id))) {
    expect(markup).toContain(section.title);
  }
  expect(markup).not.toContain('P1 题卡');
  expect(markup).toContain('历史问题');
  expect(markup).toContain('历史题卡目录');
  expect(markup).toContain('/documents/archive%2Fpre-v04%2FRESEARCH#direction-menu');
  expect(markup).toContain('必须取得的判别证据');
  expect(markup).toContain('归档文档');
});

it('makes project materials and archived documents accessible from their own indexes', () => {
  const project = renderToStaticMarkup(<MemoryRouter><Project /></MemoryRouter>);
  const archive = renderToStaticMarkup(<MemoryRouter><Questions /></MemoryRouter>);
  for (const doc of documents.filter(item => item.category === 'project')) {
    expect(doc.path.startsWith('archive/') ? archive : project).toContain(documentUrl(doc.id));
  }
});
