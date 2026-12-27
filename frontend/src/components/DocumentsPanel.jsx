import { useCallback, useEffect, useState } from 'react'
import api, { errorLines } from '../api'
import { openFile, saveFile } from '../files'

export default function DocumentsPanel({ projectId, canManage }) {
  const [docs, setDocs] = useState([])
  const [loading, setLoading] = useState(true)
  const [msg, setMsg] = useState({ type: '', text: '' })
  const [title, setTitle] = useState('')
  const [file, setFile] = useState(null)
  const [busy, setBusy] = useState(false)

  const load = useCallback(() => {
    return api.get(`/projects/${projectId}/documents/`)
      .then((res) => setDocs(res.data))
      .catch((err) => setMsg({ type: 'error', text: errorLines(err).join(' ') }))
      .finally(() => setLoading(false))
  }, [projectId])

  useEffect(() => { load() }, [load])

  async function act(fn) {
    setMsg({ type: '', text: '' })
    try {
      await fn()
      await load()          // counters change after a view or download
    } catch (e) {
      setMsg({ type: 'error', text: e.message })
    }
  }

  async function upload(e) {
    e.preventDefault()
    if (!file) return
    setBusy(true)
    setMsg({ type: '', text: '' })
    try {
      const fd = new FormData()
      fd.append('title', title)
      fd.append('file', file)
      await api.post(`/projects/${projectId}/documents/`, fd)
      setTitle('')
      setFile(null)
      e.target.reset()
      setMsg({ type: 'ok', text: 'Document uploaded.' })
      await load()
    } catch (err) {
      setMsg({ type: 'error', text: errorLines(err).join(' ') })
    } finally {
      setBusy(false)
    }
  }

  async function remove(d) {
    if (!window.confirm(`Delete "${d.title}"?`)) return
    act(async () => { await api.delete(`/documents/${d.document_id}/`) })
  }

  return (
    <div>
      {msg.text && <p className={msg.type === 'ok' ? 'ok' : 'error'}>{msg.text}</p>}
      {loading && <p className="muted">Loading...</p>}
      {!loading && docs.length === 0 && <p className="muted">No documents yet.</p>}

      <ul className="doc-list">
        {docs.map((d) => (
          <li key={d.document_id}>
            <div className="doc-info">
              <b>{d.title}</b>
              <span className="muted">{d.filename}</span>
              <span className="muted">{d.views} views &middot; {d.downloads} downloads</span>
            </div>
            <div className="doc-actions">
              <button type="button" className="small"
                      onClick={() => act(() => openFile(`/documents/${d.document_id}/view/`))}>View</button>
              <button type="button" className="small alt"
                      onClick={() => act(() => saveFile(`/documents/${d.document_id}/download/`, d.filename))}>
                Download
              </button>
              {canManage && (
                <button type="button" className="small danger" onClick={() => remove(d)}>Delete</button>
              )}
            </div>
          </li>
        ))}
      </ul>

      {canManage && (
        <form onSubmit={upload} className="upload">
          <h4>Upload a document</h4>
          <input value={title} onChange={(e) => setTitle(e.target.value)}
                 placeholder="Document title (e.g. Final report)" required />
          <input type="file" onChange={(e) => setFile(e.target.files[0])} required />
          <p className="muted">PDF, Word, PowerPoint, Excel, text, zip or images. Maximum 20 MB.</p>
          <button disabled={busy}>{busy ? 'Uploading...' : 'Upload'}</button>
        </form>
      )}
    </div>
  )
}