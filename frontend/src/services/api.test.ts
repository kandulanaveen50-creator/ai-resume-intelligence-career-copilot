import { afterEach, describe, expect, it, vi } from 'vitest'
import { getApiErrorMessage } from './resumes'

describe('API configuration and errors', () => {
  afterEach(() => {
    vi.unstubAllEnvs()
    vi.resetModules()
  })

  it('uses the configured backend URL and removes trailing slashes', async () => {
    vi.stubEnv('VITE_API_BASE_URL', 'https://api.example.test///')
    vi.resetModules()

    const { apiClient } = await import('./api')

    expect(apiClient.defaults.baseURL).toBe('https://api.example.test')
  })

  it('prefers a backend validation detail when available', () => {
    const error = Object.assign(new Error('Request failed'), {
      isAxiosError: true as const,
      response: { data: { detail: 'The uploaded PDF is invalid.' } },
    })

    expect(getApiErrorMessage(error, 'Upload failed.')).toBe('The uploaded PDF is invalid.')
  })
})
