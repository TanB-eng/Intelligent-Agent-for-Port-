import { Component, type ErrorInfo, type ReactNode } from 'react'

interface Props {
  children: ReactNode
}

interface State {
  hasError: boolean
}

export class ErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false }

  static getDerivedStateFromError(): State {
    return { hasError: true }
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    console.error('frontend_shell_error', error, info.componentStack)
  }

  render(): ReactNode {
    if (this.state.hasError) {
      return (
        <main className="fatal-shell" role="alert">
          <p className="eyebrow">SYSTEM NOTICE</p>
          <h1>界面暂时无法显示</h1>
          <p>请刷新页面；如问题持续，请联系本地维护人员。</p>
        </main>
      )
    }
    return this.props.children
  }
}
