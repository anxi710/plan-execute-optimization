import { useEffect, useLayoutEffect, useState, type MouseEvent } from 'react';
import { Button, Drawer } from 'antd';
import { ArrowLeftOutlined, MenuOutlined, SearchOutlined } from '@ant-design/icons';
import { Link, Outlet, ScrollRestoration, useLocation, useNavigate } from 'react-router-dom';
import { documentUrl, getDocument, isWorkspacePage, questions } from '../content';
import { scrollToReviewTarget } from '../content/channelReview';
import { experimentTopics, topicId } from '../content/records';
import PageLink, { pageState } from '../components/PageLink';
import SearchDialog from '../components/SearchDialog';

const sections = [
  { path: '/', label: '研究总览' },
  { path: documentUrl('PROPOSAL'), label: '当前提案' },
  { path: documentUrl('DISCUSSION'), label: '研究讨论' },
  { path: '/experiments', label: '实验记录' },
  { path: '/literature', label: '文献阅读' },
  { path: '/decisions', label: '关键决定' },
  { path: '/questions', label: '历史问题' },
  { path: '/project', label: '项目说明' },
];

const parents = { research: '/', experiment: '/experiments', paper: '/literature', project: '/project' };

const followsLink = (event: MouseEvent) => !event.defaultPrevented && event.button === 0
  && !event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey;

function pageInfo(path: string) {
  const doc = path.startsWith('/documents/') ? getDocument(path.slice('/documents/'.length)) : undefined;
  const question = path.startsWith('/questions/') ? questions.find(item => item.id === path.split('/')[2].toUpperCase()) : undefined;
  const review = path.startsWith('/reviews/');
  const primary = sections.find(item => item.path === path);
  const parent = review ? '/experiments' : path.startsWith('/questions/') || doc?.path.startsWith('archive/') ? '/questions'
    : doc ? parents[doc.category] : undefined;
  const section = primary ?? sections.find(item => item.path === parent);
  const reviewTitle = path.endsWith('/trajectories.html') ? '对话轨迹' : '对照分析';
  const label = primary?.label ?? doc?.title ?? (question ? '题卡 ' + question.id : review ? reviewTitle : '页面不存在');
  const topic = doc?.category === 'experiment' && experimentTopics.find(item => item.id === topicId(doc));
  return { section, label, doc, topic, review, question, primary };
}

function PageTrail({ page }: { page: ReturnType<typeof pageInfo> }) {
  const { pathname, state } = useLocation();
  const navigate = useNavigate();
  const parent = page.primary ? sections[0] : page.section ?? sections[0];
  const origin = state?.from;
  const target = origin ?? (state?.collection?.pathname === parent.path ? state.collection : { pathname: parent.path });
  const label = origin ? pageInfo(origin.pathname).label : parent.label;
  return <nav className="page-trail" aria-label="返回与位置">
    <Link className="return-link" to={target} title={'返回' + label} onClick={event => {
      if (!origin || !window.history.state?.idx || !followsLink(event)) return;
      event.preventDefault();
      navigate(-1);
    }}><ArrowLeftOutlined aria-hidden /><span>返回{label}</span></Link>
    {page.topic && <Link to={'/experiments?topic=' + encodeURIComponent(page.topic.id)}>{page.topic.name}</Link>}
    {page.doc && <span className="source-path" title={page.doc.path}>{page.doc.path}</span>}
    {page.review && <div className="review-jumps">
      {pathname.endsWith('/analysis.html') ? <>
        <a href="#overview-title">结果与成本</a><a href="#paired-title">同题配对</a>
        <a href="#tasks">逐题结果</a><a href="#source-title">实验设置</a>
      </> : <><a href="#content">轨迹选择</a><a href="./analysis.html">分析总览</a></>}
    </div>}
  </nav>;
}

export default function WorkspaceLayout() {
  const location = useLocation();
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const page = pageInfo(location.pathname);
  const Content = page.review ? 'div' : 'main';
  const title = page.doc?.title ?? (page.question ? page.question.id + ' ' + page.question.title : page.label);

  // The same reports also run as standalone HTML with ordinary relative links.
  function followReviewLink(event: MouseEvent) {
    if (!followsLink(event) || !(event.target instanceof Element)) return;
    const link = event.target.closest('a');
    if (!link || link.target || link.download || link.origin !== window.location.origin) return;
    const { pathname, search, hash } = link;
    if (pathname === window.location.pathname && search === window.location.search && hash) {
      let target;
      try { target = document.getElementById(decodeURIComponent(hash.slice(1))); } catch { return; }
      if (!target && !hash.includes('-event-')) return;
      event.preventDefault();
      window.history.replaceState(window.history.state, '', link.href);
      if (target) scrollToReviewTarget(target);
    } else if (isWorkspacePage(pathname)) {
      event.preventDefault();
      const state = pathname.startsWith('/reviews/') ? { collection: location.state?.collection } : pageState(location);
      navigate({ pathname, search, hash }, { state });
    }
  }

  useEffect(() => {
    function shortcut(event: KeyboardEvent) {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault();
        setMenuOpen(false);
        setSearchOpen(value => !value);
      }
    }
    window.addEventListener('keydown', shortcut);
    return () => window.removeEventListener('keydown', shortcut);
  }, []);
  useLayoutEffect(() => {
    document.title = title + ' · Planner Lab';
    setMenuOpen(false);
  }, [location.pathname, title]);

  const navigation = <nav className="site-navigation" aria-label="网站导航">
    {sections.map(({ path, label }) => {
      const collection = location.state?.collection;
      const SiteLink = path !== '/' && (page.primary || page.section?.path !== path) ? PageLink : Link;
      return <SiteLink key={path} to={collection?.pathname === path ? collection : path}
        aria-current={page.section?.path === path ? 'page' : undefined}
        onClick={() => setMenuOpen(false)}>{label}</SiteLink>;
    })}
  </nav>;

  return <div className={'workspace-layout' + (page.review ? ' review-workspace' : '')}>
    <a href="#workspace-main" className="skip-link">跳到主要内容</a>
    <header className="workspace-header">
      <div className="workspace-bar">
        <Button className="menu-button" type="text" icon={<MenuOutlined />} onClick={() => setMenuOpen(true)} aria-label="打开导航" />
        <Link to="/" className="workspace-brand" aria-label="Planner Lab 首页">
          <img src="/favicon.svg" alt="" width="34" height="34" />Planner Lab
        </Link>
        {navigation}
        <Button className="search-trigger" icon={<SearchOutlined />} onClick={() => setSearchOpen(true)} aria-label="搜索研究内容">
          <span>全站搜索</span><kbd>{/Mac/.test(navigator.platform) ? '⌘' : 'Ctrl'} K</kbd>
        </Button>
      </div>
    </header>
    <Drawer placement="left" size={272} open={menuOpen} onClose={() => setMenuOpen(false)} title="网站导航">{navigation}</Drawer>
    <Content id="workspace-main" className="page-container" tabIndex={-1} onClick={page.review ? followReviewLink : undefined}>
      {location.pathname !== '/' && <PageTrail page={page} />}
      <Outlet key={page.review ? location.pathname + location.search : undefined} />
    </Content>
    <footer className="workspace-footer">
      <span>Planner–Executor Optimization</span>
      <PageLink to="/documents/RESEARCH">完整研究工作台</PageLink>
    </footer>
    <ScrollRestoration getKey={({ key, pathname, search, hash }) =>
      key === 'default' ? pathname + search + hash : key} />
    <SearchDialog open={searchOpen} onClose={() => setSearchOpen(false)} />
  </div>;
}
