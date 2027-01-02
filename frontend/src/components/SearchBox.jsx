import { useEffect, useState } from 'react'
import api from '../api'

// A search bar that shows suggestions while you type (like Google)
export default function SearchBox({ initial = '', onSearch }) {
  const [text, setText] = useState(initial)
  const [items, setItems] = useState([])
  const [open, setOpen] = useState(false)

  useEffect(() => {
    const q = text.trim()
    if (q.length < 2 || !open) {
      setItems([])
      return
    }
    const timer = setTimeout(() => {
      api.get('/search/suggest/', { params: { q } })
        .then((res) => setItems(res.data))
        .catch(() => setItems([]))
    }, 250)
    return () => clearTimeout(timer)
  }, [text, open])

  function choose(value) {
    setText(value)
    setOpen(false)
    onSearch(value)
  }

  function submit(e) {
    e.preventDefault()
    setOpen(false)
    onSearch(text.trim())
  }

  return (
    <form className="searchbox" onSubmit={submit} autoComplete="off">
      <input
        value={text}
        placeholder="Search by title, area, technology, programme or supervisor..."
        onChange={(e) => { setText(e.target.value); setOpen(true) }}
        onFocus={() => setOpen(true)}
        onBlur={() => setTimeout(() => setOpen(false), 150)}
        onKeyDown={(e) => { if (e.key === 'Escape') setOpen(false) }}
      />
      <button type="submit">Search</button>
      {open && items.length > 0 && (
        <ul className="suggest">
          {items.map((s) => (
            <li key={s.text + s.type} onMouseDown={() => choose(s.text)}>
              <span>{s.text}</span>
              <small>{s.type}</small>
            </li>
          ))}
        </ul>
      )}
    </form>
  )
}