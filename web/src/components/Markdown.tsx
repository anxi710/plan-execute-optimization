import { Children, isValidElement, useEffect, useLayoutEffect, useRef, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import rehypeRaw from 'rehype-raw'
import rehypeSanitize, { defaultSchema } from 'rehype-sanitize'
import rehypeSlug from 'rehype-slug'
import { Alert, App, Skeleton, Typography } from 'antd'
import { FolderOpenOutlined } from '@ant-design/icons'
import { Link, useLocation } from 'react-router-dom'
import PageLink from './PageLink'
import { isWorkspacePage, matchPosition, repositoryPath, resolveDocumentLink } from '../content'

let diagramNumber = 0
// Reuse the rendered size on return so a loading skeleton cannot shift the saved position.
const diagrams = new Map<string, string>()

function MermaidDiagram({ code }: { code: string }) {
  const [svg, setSvg] = useState(() => diagrams.get(code))
  const [error, setError] = useState('')

  useEffect(() => {
    if (svg) return
    let active = true
    const id = `research-diagram-${++diagramNumber}`
    import('mermaid').then(async ({ default: mermaid }) => {
      mermaid.initialize({
        startOnLoad: false,
        securityLevel: 'strict',
        theme: 'base',
        fontFamily: 'system-ui, "Noto Sans CJK SC", sans-serif',
        themeVariables: {
          darkMode: true,
          background: '#181825',
          primaryColor: '#313244',
          primaryTextColor: '#cdd6f4',
          primaryBorderColor: '#cba6f7',
          secondaryColor: '#45475a',
          tertiaryColor: '#1e1e2e',
          lineColor: '#a6adc8',
          textColor: '#cdd6f4',
          edgeLabelBackground: '#181825',
        },
      })
      const result = await mermaid.render(id, code)
      if (active) {
        diagrams.set(code, result.svg)
        setSvg(result.svg)
      }
    }).catch(() => {
      if (active) setError('此图未能渲染，可查看下方的原始内容。')
    })
    return () => { active = false }
  }, [code, svg])

  if (error) return <><Alert type="warning" title={error} /><pre>{code}</pre></>
  if (!svg) return <Skeleton active paragraph={{ rows: 2 }} title={false} />
  return <div className="mermaid-diagram" role="img" tabIndex={0} aria-label="文档中的关系图，宽图可横向滚动" dangerouslySetInnerHTML={{ __html: svg }} />
}

const schema = {
  ...defaultSchema,
  // The repository owns the Markdown. Keep its stable detail IDs for deep links.
  clobberPrefix: '',
  attributes: {
    ...defaultSchema.attributes,
    code: [...(defaultSchema.attributes?.code ?? []), 'className'],
    details: [...(defaultSchema.attributes?.details ?? []), 'id', 'open'],
  },
}

function findText(body: HTMLElement, term: string) {
  const walker = document.createTreeWalker(body, NodeFilter.SHOW_TEXT)
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const text = node.textContent ?? ''
    const start = matchPosition(text, term)
    if (start < 0 || start + term.length > text.length) continue
    const range = document.createRange()
    range.setStart(node, start)
    range.setEnd(node, start + term.length)
    return range
  }
}

export default function Markdown({ content, sourcePath = 'RESEARCH.md' }: { content: string; sourcePath?: string }) {
  const location = useLocation()
  const { modal } = App.useApp()
  const body = useRef<HTMLDivElement>(null)

  // Reveal collapsed sections before ScrollRestoration chooses a saved position or the hash.
  useLayoutEffect(() => {
    if (!location.hash) return
    let target
    try { target = document.getElementById(decodeURIComponent(location.hash.slice(1))) } catch { return }
    if (target) reveal(target)
  }, [location.hash, location.key, content])

  useEffect(() => {
    const term = location.state?.bodyMatch
    if (location.hash || !term) return
    const match = findText(body.current!, term)
    const target = match?.startContainer.parentElement
    if (!target) return
    reveal(target)
    if (!window.scrollY) target.scrollIntoView({ block: 'center', behavior: 'instant' })
    if (CSS.highlights) {
      CSS.highlights.set('search-hit', new Highlight(match))
      return () => { CSS.highlights.delete('search-hit') }
    }
  }, [location.hash, location.key, content])

  return <div ref={body} className="markdown-body">
    <ReactMarkdown
      remarkPlugins={[remarkGfm]}
      rehypePlugins={[rehypeRaw, [rehypeSanitize, schema], rehypeSlug]}
      components={{
        img({ src, alt, title }) {
          return <img src={resolveDocumentLink(src ?? '', sourcePath)} alt={alt ?? ''} title={title} />
        },
        a({ href, children, id }) {
          const target = resolveDocumentLink(href ?? '', sourcePath, !location.pathname.startsWith('/documents/'))
          if (!target) return <span id={id}>{children}</span>
          if (target.startsWith('#') || target.startsWith(location.pathname + '#')) {
            return <Link replace id={id} to={target} state={location.state}>{children}</Link>
          }
          if (isWorkspacePage(target)) {
            return <PageLink id={id} to={target}>{children}</PageLink>
          }
          const path = !target.startsWith('/') && repositoryPath(target, sourcePath)
          if (path) return <button id={id} type="button" className="local-reference" aria-haspopup="dialog"
            title={'查看本地路径 · ' + path} onClick={() => modal.info({
              title: '本地资料', icon: <FolderOpenOutlined />, width: 520, okText: '关闭', mask: { closable: true },
              content: <>
                <p>从仓库根目录按以下路径查找。</p>
                <Typography.Text code copyable>{path}</Typography.Text>
              </>,
            })}>{children} <FolderOpenOutlined aria-hidden /></button>
          return <a id={id} href={target} target="_blank" rel="noreferrer">{children}</a>
        },
        table({ children }) {
          return <div className="markdown-table-scroll" tabIndex={0} role="region" aria-label="文档表格"><table>{children}</table></div>
        },
        code({ className, children }) {
          const code = String(children).replace(/\n$/, '')
          if (className?.includes('language-mermaid')) return <MermaidDiagram key={code} code={code} />
          return <code className={className}>{children}</code>
        },
        pre({ children }) {
          const diagram = Children.toArray(children).some(child => isValidElement<{ className?: string }>(child) && child.props.className?.includes('language-mermaid'))
          return diagram ? <>{children}</> : <pre>{children}</pre>
        },
      }}
    >{content}</ReactMarkdown>
  </div>
}

function reveal(target: Element) {
  for (let details = target.closest('details'); details; details = details.parentElement?.closest('details') ?? null) {
    details.open = true
  }
}
