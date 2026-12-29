import { Link, Route, Routes } from 'react-router-dom'
import { ApiStatus } from './components/ApiStatus'
import { KnowledgeBaseDetailPage } from './pages/KnowledgeBaseDetailPage'
import { KnowledgeBasesPage } from './pages/KnowledgeBasesPage'

function App() {
  return (
    <>
      <header>
        <Link to="/">Marginalia</Link>
        <ApiStatus />
      </header>
      <main>
        <Routes>
          <Route path="/" element={<KnowledgeBasesPage />} />
          <Route path="/knowledge-bases/:id" element={<KnowledgeBaseDetailPage />} />
        </Routes>
      </main>
    </>
  )
}

export default App
