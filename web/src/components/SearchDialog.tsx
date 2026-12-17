import { useMemo, useRef, useState } from 'react';
import { Empty, Input, Modal, type InputRef } from 'antd';
import { ArrowRightOutlined, FileTextOutlined, SearchOutlined } from '@ant-design/icons';
import PageLink from './PageLink';
import {
  documents, documentUrl, researchNavigation, researchNotes, searchDocuments, type DocumentCategory, type DocumentSearchResult,
} from '../content';

const categories = { research: '研究', experiment: '实验记录', paper: '文献阅读', project: '项目资料' };
const startingPoints = [
  'RESEARCH', ...researchNavigation.map(item => item.id), 'PROPOSAL', ...researchNotes.map(doc => doc.id),
  'experiments/README', 'papers/README', 'README',
];
const priority = (id: string) => startingPoints.includes(id) ? startingPoints.indexOf(id) : startingPoints.length;
const directory = [...documents].sort((a, b) => priority(a.id) - priority(b.id));

export default function SearchDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const [query, setQuery] = useState('');
  const [scope, setScope] = useState<DocumentCategory | ''>('');
  const input = useRef<InputRef>(null);
  const results = useRef<HTMLDivElement>(null);
  const matches = useMemo<DocumentSearchResult[]>(() => {
    const collection = directory.filter(item => !scope || item.category === scope);
    return query.trim() ? searchDocuments(query, collection) : collection.map(item => ({ ...item, excerpt: item.path }));
  }, [query, scope]);

  return <Modal open={open} onCancel={onClose} footer={null} closable={false} className="search-dialog" width={720}
    title="全站搜索" afterOpenChange={visible => { if (visible) input.current?.focus({ cursor: 'all' }); }}>
    <Input ref={input} variant="borderless" size="large" prefix={<SearchOutlined />} placeholder="搜索标题、路径或正文"
      value={query} onChange={event => setQuery(event.target.value)} suffix={<kbd>Esc</kbd>} aria-label="搜索研究内容"
      onKeyDown={event => {
        if (event.key === 'ArrowDown' && !event.nativeEvent.isComposing) {
          event.preventDefault();
          results.current?.querySelector('a')?.focus();
        }
      }}
      onPressEnter={event => {
        if (!event.nativeEvent.isComposing) results.current?.querySelector('a')?.click();
      }} />
    <div className="topic-filter" role="group" aria-label="搜索范围">
      {(['', 'research', 'experiment', 'paper', 'project'] as const).map(key =>
        <button key={key} type="button" aria-pressed={scope === key}
          onClick={() => { setScope(key); input.current?.focus(); }}>{key ? categories[key] : '全部'}</button>)}
    </div>
    <div className="search-results" ref={results} key={scope + ':' + query} onKeyDown={event => {
      if (!(event.target instanceof HTMLAnchorElement) || !['ArrowUp', 'ArrowDown'].includes(event.key)) return;
      event.preventDefault();
      const next = event.key === 'ArrowUp' ? event.target.previousElementSibling : event.target.nextElementSibling;
      if (next instanceof HTMLAnchorElement) next.focus();
      else if (event.key === 'ArrowUp') input.current?.focus();
    }}>
      <div className="search-caption" role="status">找到 {matches.length} 份文档</div>
      {matches.length ? matches.map(item => <PageLink className="search-result" key={item.id} to={documentUrl(item.id)}
        state={{ bodyMatch: item.bodyMatch }} onClick={onClose}>
        <span className="search-result-icon"><FileTextOutlined aria-hidden /></span>
        <span className="search-result-copy">
          <strong>{item.title}<span>{categories[item.category]}</span></strong>
          <small>{item.bodyMatch ? item.excerpt : item.path}</small>
        </span>
        <ArrowRightOutlined aria-hidden />
      </PageLink>) : <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="未找到匹配内容，试试其他关键词或范围" />}
    </div>
    <div className="search-footer"><kbd>↑ ↓</kbd> 选择　<kbd>Enter</kbd> 打开　<kbd>Esc</kbd> 关闭</div>
  </Modal>;
}
