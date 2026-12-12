import { FileTextOutlined } from '@ant-design/icons';
import { Navigate, useLocation } from 'react-router-dom';
import { documents, documentUrl } from '../content';
import PageLink from '../components/PageLink';

const guide = documentUrl('README');
const resources = documents.filter(doc => doc.category === 'project' && !doc.path.startsWith('archive/') && doc.id !== 'README');
const groups = [
  { title: '实验代码', entries: resources.filter(doc => doc.path.startsWith('src/')) },
  { title: '数据说明', entries: resources.filter(doc => doc.path.startsWith('data/')) },
  { title: '协作规范与模板', entries: resources.filter(doc => !/^(src|data)\//.test(doc.path)) },
];

export default function Project() {
  const { hash } = useLocation();
  if (hash) return <Navigate replace to={guide + hash} />;
  return <>
    <header className="page-heading"><h1>项目说明</h1></header>
    <section className="project-guide">
      <h2><PageLink to={guide}>Planner–Executor Optimization</PageLink></h2>
      <nav aria-label="项目说明章节">
        <PageLink to={guide + '#研究设置'}>研究设置</PageLink>
        <PageLink to={guide + '#怎么用'}>使用方法</PageLink>
        <PageLink to={guide + '#核对实验与复用数据'}>核对实验与复用数据</PageLink>
        <PageLink to={guide + '#让-astra-接续研究'}>接续研究</PageLink>
        <PageLink to={guide + '#github-与版本记录'}>GitHub 与版本记录</PageLink>
      </nav>
    </section>
    <div className="project-groups">
      {groups.map(group => <section key={group.title}>
        <h2>{group.title}</h2>
        {group.entries.map(doc => <PageLink className="document-item" key={doc.id} to={documentUrl(doc.id)}>
          <FileTextOutlined aria-hidden /><span>{doc.title}</span><small>{doc.path}</small>
        </PageLink>)}
      </section>)}
    </div>
  </>;
}
