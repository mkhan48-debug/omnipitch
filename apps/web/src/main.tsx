import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import App from './App';
import { WorkspaceProvider } from './stores/workspace';

createRoot(document.getElementById('root')!).render(<StrictMode><WorkspaceProvider><App/></WorkspaceProvider></StrictMode>);
