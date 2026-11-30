import { Route, Routes } from 'react-router'
import { GuideProvider } from './components/Guide'
import { Layout } from './components/Layout'
import { About } from './pages/About'
import { Catalog } from './pages/Catalog'
import { DevChat } from './pages/DevChat'
import { Errors } from './pages/Errors'
import { Home } from './pages/Home'
import { Specialist } from './pages/Specialist'

export default function App() {
  return (
    <GuideProvider>
    <Layout>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/specialist" element={<Specialist />} />
        <Route path="/errors" element={<Errors />} />
        <Route path="/about" element={<About />} />
        <Route path="/chat" element={<DevChat />} />
        <Route path="/catalog" element={<Catalog />} />
        <Route path="*" element={<Home />} />
      </Routes>
    </Layout>
    </GuideProvider>
  )
}
