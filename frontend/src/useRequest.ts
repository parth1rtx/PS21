import { useState } from 'react'
import { ApiError } from './api'

export function useRequest<T>() {
  const [loading, setLoading] = useState(false)
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [requestId, setRequestId] = useState<string | null>(null)

  async function run(fn: () => Promise<T>) {
    setLoading(true)
    setError(null)
    setData(null)
    setRequestId(null)
    try {
      setData(await fn())
    } catch (e) {
      if (e instanceof ApiError) {
        setError(e.message)
        setRequestId(e.requestId)
      } else {
        setError('Something went wrong.')
      }
    } finally {
      setLoading(false)
    }
  }

  return { loading, data, error, requestId, run }
}