import { lazy, Suspense, type ReactNode } from 'react';
import { App as AntApp, ConfigProvider, Result, theme as antTheme, type ThemeConfig } from 'antd';
import zhCN from 'antd/locale/zh_CN';
import { createBrowserRouter, createRoutesFromElements, Link, Route, RouterProvider } from 'react-router-dom';
import WorkspaceLayout from './layouts/WorkspaceLayout';
import PageLink from './components/PageLink';
import { resolveDocumentLink } from './content';
import Collection from './pages/Collection';
import DocumentPage from './pages/DocumentPage';
import Project from './pages/Project';
import { Decisions, Overview, QuestionPage, Questions } from './pages/ResearchPages';

const ChannelReviewPage = lazy(() => import('./pages/ChannelReviewPage'));

function ReportLink({ href = '', children }: { href?: string; children?: ReactNode }) {
  const target = resolveDocumentLink(href, 'experiments/alfworld-stage-delegation/v05-mpo-gains.md');
  return target.startsWith('/documents/') ? <PageLink to={target}>{children}</PageLink> : <a href={target}>{children}</a>;
}

const theme: ThemeConfig = {
  algorithm: antTheme.darkAlgorithm,
  token: {
    colorPrimary: '#cba6f7',
    colorPrimaryHover: '#b4befe',
    colorPrimaryActive: '#b4befe',
    colorInfo: '#89b4fa',
    colorSuccess: '#a6e3a1',
    colorWarning: '#f9e2af',
    colorError: '#f38ba8',
    colorText: '#cdd6f4',
    colorTextSecondary: '#bac2de',
    colorTextTertiary: '#a6adc8',
    colorTextPlaceholder: '#9399b2',
    colorTextLightSolid: '#1e1e2e',
    colorLink: '#89b4fa',
    colorLinkHover: '#b4befe',
    colorBgBase: '#1e1e2e',
    colorBgLayout: '#1e1e2e',
    colorBgContainer: '#181825',
    colorBgElevated: '#1e1e2e',
    colorBorder: '#45475a',
    colorBorderSecondary: '#313244',
    borderRadius: 10,
    fontSize: 16,
    fontFamily: 'Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans CJK SC", "Microsoft YaHei", sans-serif',
  },
  components: {
    Button: { controlHeight: 38, primaryColor: '#1e1e2e', primaryShadow: 'none' },
  },
};

const router = createBrowserRouter(createRoutesFromElements(
  <Route element={<WorkspaceLayout />}>
    <Route index element={<Overview />} />
    <Route path="questions" element={<Questions />} />
    <Route path="questions/:id" element={<QuestionPage />} />
    <Route path="literature" element={<Collection category="paper" />} />
    <Route path="experiments" element={<Collection category="experiment" />} />
    <Route path="reviews/:site/analysis.html" element={<Suspense fallback="正在加载分析…"><ChannelReviewPage viewer={false} reportLink={ReportLink} /></Suspense>} />
    <Route path="reviews/:site/trajectories.html" element={<Suspense fallback="正在加载轨迹…"><ChannelReviewPage viewer /></Suspense>} />
    <Route path="decisions" element={<Decisions />} />
    <Route path="project" element={<Project />} />
    <Route path="documents/:id" element={<DocumentPage />} />
    <Route path="*" element={<Result status="404" title="页面不存在" extra={<Link to="/">返回研究总览</Link>} />} />
  </Route>
));

export default function App() {
  return <ConfigProvider locale={zhCN} theme={theme}>
    <AntApp>
      {/* Search fields update the URL on each keystroke and need synchronous input updates. */}
      <RouterProvider router={router} useTransitions={false} />
    </AntApp>
  </ConfigProvider>;
}
