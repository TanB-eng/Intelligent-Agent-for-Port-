import { NavLink, Navigate, Route, Routes } from 'react-router-dom'

import {
  PLATFORM_MOUNTS,
  type RouteDescriptor,
} from './route-registry'
import './styles.css'

interface AppShellProps {
  routeDescriptors: RouteDescriptor[]
}

export function AppShell({ routeDescriptors }: AppShellProps) {
  const providers = new Map(
    routeDescriptors.map((descriptor) => [descriptor.mountId, descriptor.Component]),
  )

  return (
    <div className="app-frame">
      <header className="masthead">
        <div className="brand-mark" aria-hidden="true">
          <span />
          <span />
          <span />
        </div>
        <div>
          <p className="eyebrow">PORT COORDINATION SYSTEM</p>
          <p className="brand-name">港链灵枢</p>
        </div>
        <div className="system-state">
          <span className="status-light" />
          平台骨架就绪
        </div>
      </header>

      <nav className="primary-nav" aria-label="平台主导航">
        {PLATFORM_MOUNTS.map((mount, index) => (
          <NavLink key={mount.mountId} to={mount.path}>
            <span className="nav-index">0{index + 1}</span>
            {mount.label}
          </NavLink>
        ))}
      </nav>

      <main className="workspace">
        <Routes>
          <Route path="/" element={<Navigate replace to="/scenarios" />} />
          {PLATFORM_MOUNTS.map((mount) => {
            const Feature = providers.get(mount.mountId)
            return (
              <Route
                key={mount.mountId}
                path={mount.path}
                element={Feature ? <Feature /> : <EmptyMount label={mount.label} />}
              />
            )
          })}
          <Route path="*" element={<Navigate replace to="/scenarios" />} />
        </Routes>
      </main>

      <footer className="frame-footer">
        <span>MODULE 00</span>
        <span>LOCAL PLATFORM</span>
      </footer>
    </div>
  )
}

function EmptyMount({ label }: { label: string }) {
  return (
    <section className="empty-mount">
      <div className="coordinate-tag">PUBLIC MOUNT · READY</div>
      <div className="empty-content">
        <p className="eyebrow">EXTENSION BAY</p>
        <h1>{label}</h1>
        <p className="empty-state">模块尚未挂载</p>
        <p className="empty-note">后续功能将通过平台描述符接入此处。</p>
      </div>
      <div className="dock-lines" aria-hidden="true">
        <span />
        <span />
        <span />
        <span />
      </div>
    </section>
  )
}
