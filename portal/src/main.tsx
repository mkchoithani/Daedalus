import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import { TooltipProvider } from '@/components/ui/tooltip'
import { ProjectProvider } from '@/data/ProjectContext'
import App from './App'
import './index.css'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <ProjectProvider>
      <BrowserRouter basename={import.meta.env.BASE_URL.replace(/\/$/, '')}>
        <TooltipProvider delayDuration={150}>
          <App />
        </TooltipProvider>
      </BrowserRouter>
    </ProjectProvider>
  </StrictMode>,
)
