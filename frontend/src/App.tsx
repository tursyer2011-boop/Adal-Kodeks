import { Route, Routes } from 'react-router'
import { Layout } from './components/Layout'
import { About } from './pages/About'
import { Errors } from './pages/Errors'
import { Home } from './pages/Home'
import { Specialist } from './pages/Specialist'

export default function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/specialist" element={<Specialist />} />
        <Route path="/errors" element={<Errors />} />
        <Route path="/about" element={<About />} />
        <Route path="*" element={<Home />} />
      </Routes>
    </Layout>
  )
}
