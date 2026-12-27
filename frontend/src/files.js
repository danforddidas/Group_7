import api from './api'

// Files need the login token, so they are fetched with axios and shown/saved from memory.
async function readError(err) {
  try {
    if (err.response?.data instanceof Blob) {
      const text = await err.response.data.text()
      return JSON.parse(text).detail || 'The file is not available.'
    }
  } catch { /* fall through */ }
  return err.response?.data?.detail || 'The file is not available.'
}

export async function openFile(url) {
  const win = window.open('', '_blank')          // open the tab first so the browser allows it
  try {
    const res = await api.get(url, { responseType: 'blob' })
    const blobUrl = URL.createObjectURL(res.data)
    if (win) win.location.href = blobUrl
  } catch (err) {
    if (win) win.close()
    throw new Error(await readError(err))
  }
}

export async function saveFile(url, filename) {
  try {
    const res = await api.get(url, { responseType: 'blob' })
    const blobUrl = URL.createObjectURL(res.data)
    const a = document.createElement('a')
    a.href = blobUrl
    a.download = filename || 'file'
    document.body.appendChild(a)
    a.click()
    a.remove()
    setTimeout(() => URL.revokeObjectURL(blobUrl), 10000)
  } catch (err) {
    throw new Error(await readError(err))
  }
}