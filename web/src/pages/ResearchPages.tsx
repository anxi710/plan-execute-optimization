import { useLayoutEffect, useRef, useState } from 'react';
import { Button, Collapse, Drawer, Empty, Result } from 'antd';
import { BulbOutlined, CalendarOutlined, FileTextOutlined, FlagOutlined, QuestionCircleOutlined } from '@ant-design/icons';
import { Link, useParams } from 'react-router-dom';
import {
  documents, documentUrl, historicalCandidates, historicalResearch, questionGroups, questions, research, researchNotes,
} from '../content';
import Markdown from '../components/Markdown';
import PageLink from '../components/PageLink';
import { ReviewLinks } from './Collection';
import { DocumentReader } from './DocumentPage';

const detail = (id: string) => research.details.find(item => item.id === id);
const historicalGroup = questionGroups.find(item => item.id === 'directions-current');
const archiveId = historicalResearch.sourcePath.replace(/\.md$/, '');
const archives = documents.filter(doc => doc.path.startsWith('archive/'));
const questionUrl = (id: string) => '/questions/' + id;

export function Overview() {
  const [evidenceOpen, setEvidenceOpen] = useState(false);
  const evidence = detail('evidence');
  const proposal = detail('current-proposal');
  return <>
    <header className="page-heading overview-heading">
      <h1>研究总览</h1>
      <span className="stage-tag">{research.stage}</span>
      <time dateTime={research.date}><CalendarOutlined aria-hidden />更新于 {research.date}</time>
    </header>
    <div className="overview-grid">
      <div>
        <div className="research-summary" aria-label="当前判断、最大未知与下一步">
          {[
            { label: '当前判断', icon: <BulbOutlined />, content: research.judgment, anchor: 'judgment-context', link: '查看判断依据' },
            { label: '最大未知', icon: <QuestionCircleOutlined />, content: research.unknown, anchor: 'unknown-context', link: '查看未决问题' },
            { label: '下一步', icon: <FlagOutlined />, content: research.next, anchor: 'next-context', link: '查看后续安排' },
          ].map(item => {
            const [lead, ...rest] = item.content.split(/\n\n+/);
            return <section className="summary-card" key={item.label}>
              <h2>{item.icon}{item.label}</h2>
              <Markdown content={lead} sourcePath={research.sourcePath} />
              {rest.length > 0 && <details><summary>展开{item.label}</summary>
                <Markdown content={rest.join('\n\n')} sourcePath={research.sourcePath} />
              </details>}
              <PageLink className="summary-source" to={documentUrl('RESEARCH') + '#' + item.anchor}>{item.link}</PageLink>
            </section>;
          })}
        </div>
        <section className="overview-reading">
          <div className="section-heading">
            <h2>提案与调研</h2>
            {evidence && <Button type="link" onClick={() => setEvidenceOpen(true)}>查看证据状态</Button>}
          </div>
          {proposal && <Markdown content={proposal.markdown} sourcePath={research.sourcePath} />}
          {researchNotes.map(doc => <PageLink key={doc.id} className="document-item" to={documentUrl(doc.id)}>
            <FileTextOutlined aria-hidden /><span>{doc.title}</span><small>{doc.path}</small>
          </PageLink>)}
        </section>
      </div>
      <ReviewLinks />
    </div>
    <Drawer title="证据状态" size={700} open={evidenceOpen} onClose={() => setEvidenceOpen(false)}>
      {evidence && <Markdown content={evidence.markdown} sourcePath={research.sourcePath} />}
    </Drawer>
  </>;
}

function HistoricalLimits() {
  return <p className="research-limits">当时的对照固定 Executor，只优化 Planner。<PageLink to={documentUrl('DRAFT')}>查看下一阶段草稿</PageLink></p>;
}

function QuestionIndex({ current }: { current?: string }) {
  const index = useRef<HTMLElement>(null);
  useLayoutEffect(() => {
    const link = index.current?.querySelector<HTMLElement>('[aria-current]');
    if (link) link.scrollIntoView({ block: 'nearest', behavior: 'instant' });
  }, [current]);
  return <nav className="question-index index-rail" aria-label="历史题卡目录" ref={index}>
    <h2>历史题卡</h2>
    {questionGroups.map(group => <section key={group.id}>
      <h3>{group.title}</h3>
      {group.questions.map(question => <Link key={question.id} to={questionUrl(question.id)}
        aria-current={current === question.id ? 'page' : undefined}>
        <span>{question.id}</span>{question.title}
      </Link>)}
    </section>)}
    <PageLink className="archive-key" to={documentUrl(archiveId) + '#direction-menu'}>编号对照与审核经过</PageLink>
  </nav>;
}

export function Questions() {
  return <div className="question-layout">
    <QuestionIndex />
    <div>
      <header className="page-heading">
        <h1>历史问题</h1>
        <p>这里保留切换前的题卡与当时的优先级。当前安排见<Link to="/">研究总览</Link>。</p>
      </header>
      <section>
        <div className="section-heading"><h2>切换前的投稿候选</h2></div>
        {historicalGroup?.description && <p className="section-note">{historicalGroup.description}</p>}
        {historicalCandidates.length ? <div className="question-comparison" tabIndex={0} role="region" aria-label="候选问题对比表">
          <table>
            <thead><tr><th scope="col">候选问题</th><th scope="col">核心疑问</th><th scope="col">必须取得的判别证据</th></tr></thead>
            <tbody>{historicalCandidates.map(item => <tr key={item.id}>
              <th scope="row"><span className="question-id">{item.id}</span><Link to={questionUrl(item.id)}>{item.title}</Link></th>
              <td>{item.question}</td><td>{item.evidence}</td>
            </tr>)}</tbody>
          </table>
        </div> : <Empty description="没有已归档的投稿候选" />}
        <HistoricalLimits />
      </section>
      <section className="archive-documents">
        <div className="section-heading"><h2>归档文档</h2></div>
        {archives.map(doc => <PageLink key={doc.id} className="document-item" to={documentUrl(doc.id)}>
          <FileTextOutlined aria-hidden /><span>{doc.title.replace(/^历史 · /, '')}</span><small>{doc.path.split('/').at(-1)}</small>
        </PageLink>)}
      </section>
    </div>
  </div>;
}

export function QuestionPage() {
  const { id } = useParams();
  const item = questions.find(question => question.id === id?.toUpperCase());
  if (!item) return <Result status="404" title="没有找到这项问题" extra={<Link to="/questions">返回历史问题</Link>} />;
  return <div className="question-layout">
    <QuestionIndex current={item.id} />
    <article key={item.id} className="question-detail">
      <header className="page-heading"><h1><span className="question-id">{item.id}</span>{item.title}</h1>
        <p>历史题卡 · {item.status}</p>
      </header>
      <p className="question-lead">{item.question}</p>
      {item.boundary !== item.question && <p>{item.boundary}</p>}
      {item.diagram && <figure className="question-diagram">
        <figcaption>{item.diagramCaption}</figcaption>
        <Markdown content={item.diagram} sourcePath={historicalResearch.sourcePath} />
      </figure>}
      {(item.evidence || item.alternative) && <div className="question-evidence">
        {item.evidence && <section><h2>必须取得的判别证据</h2><p>{item.evidence}</p></section>}
        {item.alternative && <section><h2>替代解释</h2><p>{item.alternative}</p></section>}
      </div>}
      <HistoricalLimits />
      <Collapse className="full-question" items={[{
        key: item.id, label: '完整题卡：来源、假设、基线与停止条件',
        children: <Markdown content={item.markdown} sourcePath={historicalResearch.sourcePath} />,
      }]} />
      <PageLink className="original-link" to={documentUrl(archiveId) + '#' + item.id.toLowerCase()}>在历史存档中查看原文</PageLink>
    </article>
  </div>;
}

export function Decisions() {
  const decisions = detail('decisions');
  return <DocumentReader>
    <header className="page-heading">
      <h1>关键决定</h1>
      <p>当前研究方向、授权与待决事项。<PageLink to={documentUrl('RESEARCH') + '#decisions'}>查看工作台原文</PageLink></p>
    </header>
    {decisions && <Markdown content={decisions.markdown} sourcePath={research.sourcePath} />}
  </DocumentReader>;
}
