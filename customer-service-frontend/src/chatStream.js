// POST supports a JSON body. Never auto-replay a request that may change an order.
export async function readChatStream(response, onUpdate) {
  if (!response.ok) {
    const error = await response.json().catch(() => null)
    throw new Error(typeof error?.detail === 'string' ? error.detail : '请求失败，请检查客服服务。')
  }
  if (!response.body || !response.headers.get('content-type')?.includes('text/event-stream')) {
    throw new Error('客服服务未返回事件流。')
  }
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader()
  let buffer = ''
  let id
  try {
    while (true) {
      const { value, done } = await reader.read()
      if (done) throw new Error('连接已中断，请刷新历史确认处理结果。')
      buffer += value
      const frames = buffer.split(/\r?\n\r?\n/)
      buffer = frames.pop()
      for (const frame of frames) {
        const lines = frame.split(/\r?\n/)
        const type = lines.find(line => line.startsWith('event:'))?.slice(6).trim()
        if (!type) continue
        const data = JSON.parse(lines.filter(line => line.startsWith('data:'))
          .map(line => line.slice(5)).join('\n'))
        if (type === 'start' && !id && data.message_id) {
          id = data.message_id
          continue
        }
        if (!id || data.message_id !== id) throw new Error('客服回复关联号异常。')
        if (type === 'error') throw new Error(data.message)
        if (type === 'done') return data
        onUpdate(type, data)
      }
    }
  } finally {
    await reader.cancel().catch(() => {})
    reader.releaseLock()
  }
}
