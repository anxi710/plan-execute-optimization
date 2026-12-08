import { createRoot } from 'react-dom/client';
import { ConfigProvider, theme } from 'antd';
import zhCN from 'antd/locale/zh_CN';
import { BrowserRouter, HashRouter } from 'react-router-dom';
import AlfworldResults from './pages/AlfworldResults';
import StageReview from './pages/StageReview';
import './styles.css';

const Router = document.getElementById('alfworld-data') ? HashRouter : BrowserRouter;
const stageData = document.getElementById('stage-delegation-data');

createRoot(document.getElementById('root')!).render(
  <ConfigProvider locale={zhCN} theme={{
    algorithm: theme.darkAlgorithm,
    token: {
      colorPrimary: '#cba6f7', colorLink: '#89b4fa', colorText: '#cdd6f4',
      colorTextSecondary: '#bac2de', colorBgBase: '#1e1e2e',
      colorBgContainer: '#181825', colorBorder: '#45475a', borderRadius: 10, fontSize: 16,
      fontFamily: 'Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans CJK SC", "Microsoft YaHei", sans-serif',
    },
  }}>
    {stageData ? <StageReview payload={JSON.parse(stageData.textContent ?? 'null')} /> :
      <Router><div className="alfworld-standalone"><AlfworldResults /></div></Router>}
  </ConfigProvider>,
);
