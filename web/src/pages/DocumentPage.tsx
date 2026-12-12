import { useEffect, useRef, useState, type ReactNode, type RefObject } from 'react';
import { ArrowUpOutlined, UnorderedListOutlined } from '@ant-design/icons';
import { Input, Result } from 'antd';
import { Link, useLocation, useParams } from 'react-router-dom';
import Markdown from '../components/Markdown';
import { getDocument } from '../content';

function DocumentOutline({ article }: { article: RefObject<HTMLElement | null> }) {
  const { state, hash } = useLocation();
  const [headings, setHeadings] = useState<HTMLElement[]>([]);
  const [active, setActive] = useState('');
  const [query, setQuery] = useState('');
  const list = useRef<HTMLDivElement>(null);

  useEffect(() => {
    // Read the rendered IDs so duplicate headings and explicit detail anchors match Markdown links.
    const sections = [...article.current!.querySelectorAll<HTMLElement>('h2[id], h3[id], h4[id], details[id]')];
    setHeadings(sections);
    function track() {
      const visible = sections.filter(node => node.getClientRects().length);
      // The final headings cannot always reach the top of the viewport.
      const atEnd = window.scrollY + window.innerHeight >= document.documentElement.scrollHeight - 1;
      const current = atEnd && (window.scrollY || hash)
        ? visible.find(node => '#' + encodeURIComponent(node.id) === hash && node.getBoundingClientRect().top >= 116) ?? visible.at(-1)
        : visible.filter(node => node.getBoundingClientRect().top <= 154).at(-1);
      setActive(current?.id ?? '');
    }
    track();
    window.addEventListener('scroll', track, { passive: true });
    return () => window.removeEventListener('scroll', track);
  }, [article, hash]);

  useEffect(() => {
    const container = list.current;
    const link = container?.querySelector<HTMLElement>('[aria-current]');
    if (!container) return;
    if (!link) { container.scrollTop = 0; return; }
    if (link.offsetTop < container.scrollTop || link.offsetTop + link.offsetHeight > container.scrollTop + container.clientHeight) {
      container.scrollTop = link.offsetTop - container.clientHeight / 2;
    }
  }, [active, query]);

  if (!headings.length) return null;
  const entries = headings.map(node => ({ node, title: (node.querySelector('summary') ?? node).textContent ?? '' }))
    .filter(entry => entry.title.toLowerCase().includes(query.trim().toLowerCase()));
  return <nav className="document-outline" aria-label="本文目录">
    <h2><UnorderedListOutlined aria-hidden />本文目录</h2>
    {headings.length > 14 && <Input value={query} allowClear onChange={event => setQuery(event.target.value)}
      aria-label="筛选章节" placeholder="筛选章节" />}
    <div ref={list}>
      {entries.length === 0 && <p role="status">没有匹配的章节</p>}
      {entries.map(({ node, title }) => <Link replace key={node.id} state={state} to={{ hash: '#' + node.id }}
        className={node.matches('h4') ? 'minor-heading' : node.matches('h3') ? 'subheading' : undefined}
        aria-current={node.id === active ? 'location' : undefined}>
        {title}
      </Link>)}
    </div>
    <Link replace state={state} to="#document-start"><ArrowUpOutlined aria-hidden /> 回到顶部</Link>
  </nav>;
}

export function DocumentReader({ children }: { children: ReactNode }) {
  const article = useRef<HTMLElement>(null);
  return <div className="document-layout">
    <article id="document-start" className="document-reading" ref={article}>{children}</article>
    <DocumentOutline article={article} />
  </div>;
}

export default function DocumentPage() {
  const { id } = useParams();
  const doc = getDocument(id);
  if (!doc) return <Result status="404" title="没有找到这份文档" subTitle="文件可能已移动，请从研究工作台重新选择。" extra={<Link to="/">返回总览</Link>} />;
  return <DocumentReader key={doc.id}>
    <Markdown content={doc.markdown} sourcePath={doc.path} />
  </DocumentReader>;
}
