import { Link, Route, Routes } from 'react-router-dom'
import { ApiStatus } from './components/ApiStatus'
import { ThemeToggle } from './components/ThemeToggle'
import { Brand } from './components/ui/Brand'
import { KnowledgeBaseDetailPage } from './pages/KnowledgeBaseDetailPage'
import { KnowledgeBasesPage } from './pages/KnowledgeBasesPage'

function App() {
  return (
    <div className="min-h-screen bg-canvas">
      <header className="border-b border-line bg-surface">
        <div className="mx-auto flex max-w-3xl items-center justify-between gap-4 px-4 py-4">
          <Link to="/" className="no-underline">
            <Brand />
          </Link>
          <div className="flex items-center gap-3">
            <ApiStatus />
            <ThemeToggle />
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-3xl px-4 py-8">
        <Routes>
          <Route path="/" element={<KnowledgeBasesPage />} />
          <Route path="/knowledge-bases/:id" element={<KnowledgeBaseDetailPage />} />
        </Routes>
      </main>
    </div>
  )
}

export default App
