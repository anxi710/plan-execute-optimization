import { useEffect } from 'react';
import { createRoot } from 'react-dom/client';
import { benchmarkLabel, reviewArms, type ChannelReview, useReviewDocument } from './content/channelReview';
import ChannelAnalysis from './pages/ChannelAnalysis';
import ChannelTrajectories from './pages/ChannelTrajectories';
import './pages/channel-review.css';

function ChannelReviewApp({ viewer }: { viewer: boolean }) {
  const document = useReviewDocument<ChannelReview>('./data/index.json');
  const review = document.status === 'loaded' && document.value.schema_version === 1
    && document.value.tasks.length > 0 && reviewArms(document.value).every(arm => document.value.conditions[arm])
    ? document.value : null;
  const plannerModel = review?.review_kind === 'planner-model';
  const benchmark = review && benchmarkLabel(review);
  useEffect(() => {
    if (benchmark) window.document.title = `${viewer ? '对话轨迹' : '规划对照'} · ${benchmark}`;
  }, [benchmark, viewer]);
  return <>
    <a className="cr-skip" href="#content">跳到主要内容</a>
    <header className="cr-top"><div className="cr-top-inner">
      <a className="cr-brand" href="./analysis.html">{benchmark || '实验核查'}</a>
      <nav aria-label="实验页面">
        <a href="./analysis.html" aria-current={viewer ? undefined : 'page'}>{plannerModel ? 'Planner 分析' : '三组分析'}</a>
        <a href="./trajectories.html" aria-current={viewer ? 'page' : undefined}>对话轨迹</a>
      </nav>
    </div></header>
    {review ? (viewer ? <ChannelTrajectories review={review} /> : <ChannelAnalysis review={review} />) :
      <main id="content" className="cr-analysis"><div className="cr-page-heading"><h1>{viewer ? '对话轨迹' : '规划对照'}</h1></div>
        {document.status === 'loading' ? <p className="cr-message" role="status">正在读取实验数据…</p> :
          <p className="cr-message cr-event-error" role="alert">无法读取这批运行数据。{document.status === 'error'
            ? `请确认数据目录随页面一起提供，再刷新重试（${document.message}）。` : '请使用当前版本导出的数据。'}</p>}
      </main>}
  </>;
}

const root = document.getElementById('root')!;
createRoot(root).render(<ChannelReviewApp viewer={root.dataset.page === 'trajectories'} />);
