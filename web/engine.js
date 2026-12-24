// The export returns a UTF-8 byte count. Wasm may grow memory while exploring.
export async function loadChecker() {
  const response = await fetch(new URL('./checker.wasm', import.meta.url))
  if (!response.ok) throw new Error('checker.wasm HTTP ' + response.status)
  const { instance } = await WebAssembly.instantiate(await response.arrayBuffer())
  const wasm = instance.exports
  wasm.__wasm_call_ctors?.()
  const decoder = new TextDecoder('utf-8', { fatal: true })

  return function check(skipSync) {
    let capacity = 8192
    while (capacity <= 1024 * 1024) {
      const ptr = wasm.blood_alloc(capacity, 16) >>> 0
      if (!ptr) throw new Error('Wasm memory allocation failed')
      const size = capacity
      try {
        const written = wasm.verify_wal(Number(skipSync), ptr, size) >>> 0
        if (!written) throw new Error('Blood could not construct the verification report')
        if (written > size) {
          capacity = written
          continue
        }
        const bytes = new Uint8Array(wasm.memory.buffer, ptr, written)
        return JSON.parse(decoder.decode(bytes))
      } finally {
        wasm.blood_free(ptr, size)
      }
    }
    throw new Error('Verification report exceeds 1 MiB')
  }
}
