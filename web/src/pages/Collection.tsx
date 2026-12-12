import { Button, Empty, Input, Select } from 'antd';
import {
  ArrowRightOutlined, BookOutlined, DownOutlined, FileTextOutlined,
  FundOutlined, SearchOutlined,
} from '@ant-design/icons';
import { useLocation, useSearchParams } from 'react-router-dom';
import PageLink from '../components/PageLink';
import Markdown from '../components/Markdown';
import { documentUrl, searchDocuments, searchText, type DocumentSearchResult } from '../content';
import {
  experimentIndex, experiments, experimentTopics, kinds, papers, recordKind, reviewLinks, topicId,
} from '../content/records';

export function ReviewLinks() {
  if (!reviewLinks) return null;
  return <aside className="review-links" aria-label="对照与轨迹">
    <h2><FundOutlined aria-hidden />对照与轨迹</h2>
    <Markdown content={reviewLinks} sourcePath={experimentIndex.path} />
  </aside>;
}

function RecordLink({ item }: { item: DocumentSearchResult }) {
  const kind = recordKind(item);
  const excerpt = item.excerpt.startsWith(item.title + ' ') ? item.excerpt.slice(item.title.length + 1) : item.excerpt;
  return <PageLink className="record-link" to={documentUrl(item.id)} title={item.path}
    state={{ bodyMatch: item.bodyMatch }}>
    {item.category === 'paper' ? <BookOutlined aria-hidden /> :
      <span className={`record-kind kind-${kind}`}>{kinds[kind]}</span>}
    <span className="record-copy">
      <strong>{item.title}</strong>
      {excerpt && <small>{excerpt}</small>}
    </span>
    <ArrowRightOutlined aria-hidden />
  </PageLink>;
}

function RecordGroup({ id, name, records, browsing }: {
  id: string; name: string; records: DocumentSearchResult[]; browsing: boolean;
}) {
  const [params, setParams] = useSearchParams();
  const { state } = useLocation();
  const expanded = params.getAll('runs').includes(id);
  function toggleRuns(open: boolean) {
    if (expanded === open) return;
    const next = new URLSearchParams(params);
    if (open) next.append('runs', id);
    else next.delete('runs', id);
    setParams(next, { replace: true, state, preventScrollReset: true });
  }
  const rows = records.filter(item => recordKind(item) !== 'run');
  const runs = records.filter(item => recordKind(item) === 'run');
  const order = Object.keys(kinds);
  if (!params.get('q')?.trim()) rows.sort((a, b) => order.indexOf(recordKind(a)) - order.indexOf(recordKind(b)));
  const runLinks = runs.map(item => <RecordLink key={item.id} item={item} />);
  return <section className="record-group" aria-label={name}>
    <h2>{name} <span>{records.length}</span></h2>
    {rows.map(item => <RecordLink key={item.id} item={item} />)}
    {browsing && runs.length > 0 && rows.length > 0 ?
      <details className="run-list" open={expanded} onToggle={event => toggleRuns(event.currentTarget.open)}>
        <summary><DownOutlined aria-hidden />运行记录（{runs.length}）</summary>
        {runLinks}
      </details> : runLinks}
  </section>;
}

export default function Collection({ category }: { category: 'paper' | 'experiment' }) {
  const [params, setParams] = useSearchParams();
  const { state } = useLocation();
  const reset = () => setParams({}, { replace: true, state });
  const isExperiment = category === 'experiment';
  const records = isExperiment ? experiments : papers;
  const query = params.get('q') ?? '';
  const topic = isExperiment ? experimentTopics.find(item => item.id === params.get('topic')) : undefined;
  const kind = isExperiment ? Object.keys(kinds).find(key => key === params.get('type')) : undefined;
  const filtered = records.filter(item => !kind || recordKind(item) === kind);
  const matches = query.trim() ? searchDocuments(query, filtered)
    : filtered.map(item => ({ ...item, excerpt: isExperiment ? '' : searchText(item.markdown.split('\n\n')[1] ?? '') }));
  const groups = isExperiment ? experimentTopics.map(item => ({
    ...item, records: matches.filter(doc => topicId(doc) === item.id),
  })) : [{ id: 'papers', name: '专题调研', records: matches }];
  const visible = groups.filter(group => group.records.length && (!topic || topic.id === group.id));
  const count = visible.reduce((total, group) => total + group.records.length, 0);
  const active = Boolean(query.trim() || kind || topic);
  const indexUrl = documentUrl(isExperiment ? experimentIndex.id : 'papers/README');

  function update(key: string, value: string) {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    setParams(next, { replace: true, state, preventScrollReset: key === 'q' });
  }

  return <>
    <header className="page-heading collection-heading">
      <h1>{isExperiment ? '实验记录' : '文献阅读'}</h1>
      <span role="status">{active ? `找到 ${count} / ${records.length} 份` : `共 ${records.length} 份`}</span>
    </header>
    <div className={isExperiment ? 'collection-grid' : 'literature-grid'}>
      <aside className="collection-rail index-rail">
        {isExperiment && <div className="topic-filter" role="group" aria-label="实验主题">
          <h2>实验主题</h2>
          {[{ id: '', name: '全部主题', records: matches }, ...groups].map(group =>
            <button key={group.id} type="button" aria-pressed={group.id === (topic?.id ?? '')}
              onClick={() => update('topic', group.id)}>{group.name} <span>{group.records.length}</span></button>)}
        </div>}
        <nav aria-label="记录说明">
          <h2><FileTextOutlined aria-hidden />{isExperiment ? '实验指南' : '阅读指南'}</h2>
          {isExperiment && <PageLink to={indexUrl + '#判断与索引'}>判断与索引</PageLink>}
          {isExperiment && <PageLink to={indexUrl + '#如何解释结果'}>如何解释结果</PageLink>}
          {!isExperiment && <PageLink to={indexUrl + '#专题调研'}>专题调研说明</PageLink>}
          <PageLink to={indexUrl + '#保存方式'}>保存方式</PageLink>
          {!isExperiment && <PageLink to={indexUrl + '#索引规则'}>索引规则</PageLink>}
        </nav>
      </aside>
      <div className="record-list">
        <div className="record-filters" role="search" aria-label={isExperiment ? '实验目录' : '文献目录'}>
          <Input allowClear prefix={<SearchOutlined aria-hidden />} value={query}
            aria-label={isExperiment ? '搜索实验记录' : '搜索文献'}
            placeholder={isExperiment ? '搜索实验标题、路径或正文' : '搜索文献标题、路径或正文'}
            onChange={event => update('q', event.target.value)} />
          {isExperiment && <Select aria-label="记录类型" value={kind || ''} onChange={value => update('type', value)}
            options={[{ value: '', label: '全部类型' }, ...Object.entries(kinds).map(([value, label]) => ({ value, label }))]} />}
          {active && <Button type="text" onClick={reset}>重置</Button>}
        </div>
        {visible.map(group => <RecordGroup key={group.id} {...group} browsing={!active} />)}
        {!visible.length && <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description={records.length ? '没有符合条件的记录' : '还没有独立记录'}>
          {records.length ? <Button onClick={reset}>清除筛选</Button> :
            <PageLink to={documentUrl('RESEARCH')}>查看研究工作台</PageLink>}
        </Empty>}
      </div>
      {isExperiment && <ReviewLinks />}
    </div>
  </>;
}
