import { createRoot } from 'react-dom/client';
import ChannelReviewPage from './pages/ChannelReviewPage';

const root = document.getElementById('root')!;
createRoot(root).render(<ChannelReviewPage standalone viewer={root.dataset.page === 'trajectories'} />);
