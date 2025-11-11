import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'
// import App from './App.test.tsx'
// import App from './App.minimal.tsx'
// import App from './App.step1.tsx'
// import App from './App.step2.tsx'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
