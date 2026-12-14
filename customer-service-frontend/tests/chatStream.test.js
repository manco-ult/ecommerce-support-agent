import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readChatStream } from '../src/chatStream.js'

function response(text) {
  const bytes = new TextEncoder().encode(text)
  return new Response(new ReadableStream({
    start(controller) {
      for (const byte of bytes) controller.enqueue(Uint8Array.of(byte))
      controller.close()
    },
  }), { headers: { 'Content-Type': 'text/event-stream' } })
}

const start = 'event: start\r\ndata: {"message_id":"a"}\r\n\r\n'

test('handles byte boundaries, Chinese text, keep-alives and multiple messages', async () => {
  const stream = response(start + ': keep-alive\n\n' +
    'event: delta\ndata: {"message_id":"a","text":"你好"}\n\n' +
    'event: done\ndata: {"message_id":"a","messages":[{"text":"你好"},{"text":"世界"}]}\n\n')
  const chunks = []
  const result = await readChatStream(stream, (event, data) => chunks.push(data.text))
  assert.deepEqual(chunks, ['你好'])
  assert.equal(result.messages.length, 2)
})

test('rejects truncated streams, errors and wrong message IDs', async () => {
  await assert.rejects(readChatStream(response(start), () => {}), /中断/)
  await assert.rejects(readChatStream(response(start + 'event: error\ndata: {"message_id":"a","message":"失败"}\n\n'), () => {}), /失败/)
  await assert.rejects(readChatStream(response(start + 'event: done\ndata: {"message_id":"b"}\n\n'), () => {}), /关联号/)
})
