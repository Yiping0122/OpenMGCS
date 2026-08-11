import { Link, useLocation } from 'react-router-dom'
import { useState } from 'react'

const navItems = [
  { path: '/', label: 'Home', icon: '🏠' },
  { path: '/assessment', label: 'Assessment', icon: '🔬' },
  { path: '/dashboard', label: 'Dashboard', icon: '📊' },
  { path: '/report', label: 'Report', icon: '📄' },
  { path: '/knowledge', label: 'Knowledge Base', icon: '📚' },
  { path: '/case-studies', label: 'Case Studies', icon: '🧭' },
  { path: '/about', label: 'About', icon: 'ℹ️' },
]

export default function Layout({ children }: { children: React.ReactNode }) {
  const location = useLocation()
  const [mobileOpen, setMobileOpen] = useState(false)

  return (
    <div className="min-h-screen flex flex-col md:flex-row bg-slate-50 text-left">
      {/* Sidebar */}
      <aside className={`bg-white border-r border-slate-200 md:w-64 md:min-h-screen flex-shrink-0 ${mobileOpen ? 'block' : 'hidden md:block'}`}>
        <div className="p-5 border-b border-slate-200">
          <Link to="/" className="flex items-center gap-2 text-lg font-bold text-blue-600 no-underline">
            <span className="text-2xl">♻️</span>
            <span>OpenMGCS</span>
          </Link>
          <p className="text-xs text-slate-500 mt-1">Reuse Decision Platform</p>
        </div>
        <nav className="p-3">
          {navItems.map(item => (
            <Link
              key={item.path}
              to={item.path}
              onClick={() => setMobileOpen(false)}
              className={`flex items-center gap-3 px-4 py-2.5 rounded-lg text-sm font-medium transition-colors no-underline mb-1 ${
                location.pathname === item.path || (item.path !== '/' && location.pathname.startsWith(item.path))
                  ? 'bg-blue-50 text-blue-600'
                  : 'text-slate-500 hover:bg-slate-100 hover:text-slate-900'
              }`}
            >
              <span>{item.icon}</span>
              {item.label}
            </Link>
          ))}
        </nav>
        <div className="mt-auto p-4 border-t border-slate-200">
          <div className="text-xs text-slate-400">
            <p className="font-medium text-slate-600">v0.5 research MVP</p>
            <p>Open Source — MIT License</p>
          </div>
        </div>
      </aside>

      {/* Mobile header */}
      <div className="md:hidden bg-white border-b border-slate-200 p-3 flex items-center justify-between sticky top-0 z-50">
        <Link to="/" className="flex items-center gap-2 font-bold text-blue-600 no-underline">
          <span className="text-xl">♻️</span> OpenMGCS
        </Link>
        <button
          type="button"
          aria-label={mobileOpen ? 'Close navigation' : 'Open navigation'}
          aria-expanded={mobileOpen}
          onClick={() => setMobileOpen(!mobileOpen)}
          className="p-2 rounded-lg hover:bg-slate-100 text-slate-700"
        >
          {mobileOpen ? '✕' : '☰'}
        </button>
      </div>

      {/* Main content */}
      <main className="min-w-0 flex-1 p-4 sm:p-6 md:p-8 overflow-auto">
        {children}
      </main>
    </div>
  )
}
