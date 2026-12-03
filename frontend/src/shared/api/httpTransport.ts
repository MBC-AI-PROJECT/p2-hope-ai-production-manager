export type HttpMethod =
  | 'GET'
  | 'HEAD'
  | 'POST'
  | 'PUT'
  | 'PATCH'
  | 'DELETE'
  | 'OPTIONS'

export type ApiRequest = {
  path: string
  method: HttpMethod
  body?: unknown
  signal?: AbortSignal
}

export interface ApiTransport {
  request(request: ApiRequest): Promise<unknown>
}

export type HttpTransportConfig = {
  baseUrl: string
  timeoutMs: number
}

export type HttpTransportErrorKind =
  | 'aborted'
  | 'http'
  | 'invalid_response'
  | 'network'
  | 'timeout'

export class HttpTransportError extends Error {
  readonly kind: HttpTransportErrorKind
  readonly status?: number
  readonly responseBody?: unknown

  constructor(
    kind: HttpTransportErrorKind,
    message: string,
    status?: number,
    responseBody?: unknown,
    options?: ErrorOptions,
  ) {
    super(message, options)
    this.name = 'HttpTransportError'
    this.kind = kind
    this.status = status
    this.responseBody = responseBody
  }
}

export function createHttpTransport(
  config: HttpTransportConfig,
): ApiTransport {
  const baseUrl = new URL(config.baseUrl)

  if (baseUrl.protocol !== 'http:' && baseUrl.protocol !== 'https:') {
    throw new TypeError('HTTP transport requires an HTTP or HTTPS base URL.')
  }
  if (baseUrl.username || baseUrl.password) {
    throw new TypeError('Credentials must not be embedded in the base URL.')
  }
  if (!Number.isFinite(config.timeoutMs) || config.timeoutMs <= 0) {
    throw new RangeError('timeoutMs must be a positive finite number.')
  }

  return {
    async request({ path, method, body, signal }) {
      if (signal?.aborted) {
        throw new HttpTransportError('aborted', 'The request was aborted.')
      }
      if (body !== undefined && (method === 'GET' || method === 'HEAD')) {
        throw new TypeError(`${method} requests cannot include a body.`)
      }

      const requestUrl = new URL(path, baseUrl)
      if (requestUrl.origin !== baseUrl.origin) {
        throw new TypeError('Request paths must stay on the configured origin.')
      }
      const headers = new Headers({ Accept: 'application/json' })
      let serializedBody: string | undefined

      if (body !== undefined) {
        serializedBody = JSON.stringify(body)
        if (serializedBody === undefined) {
          throw new TypeError('The request body must be JSON serializable.')
        }
        headers.set('Content-Type', 'application/json')
      }

      const controller = new AbortController()
      const abortFromCaller = () => controller.abort(signal?.reason)
      let timedOut = false

      signal?.addEventListener('abort', abortFromCaller, { once: true })
      const timeoutId = setTimeout(() => {
        timedOut = true
        controller.abort()
      }, config.timeoutMs)

      try {
        const response = await fetch(requestUrl, {
          method,
          headers,
          body: serializedBody,
          signal: controller.signal,
          redirect: 'error',
        })

        if (response.status === 204 || method === 'HEAD') {
          if (!response.ok) {
            throw new HttpTransportError(
              'http',
              `The request failed with HTTP status ${response.status}.`,
              response.status,
            )
          }
          return undefined
        }

        const responseText = await response.text()
        let responseBody: unknown

        if (responseText.length > 0) {
          try {
            responseBody = JSON.parse(responseText)
          } catch (error) {
            if (response.ok) {
              throw new HttpTransportError(
                'invalid_response',
                'The server returned a non-JSON success response.',
                response.status,
                responseText,
                { cause: error },
              )
            }
            responseBody = responseText
          }
        }

        if (!response.ok) {
          throw new HttpTransportError(
            'http',
            `The request failed with HTTP status ${response.status}.`,
            response.status,
            responseBody,
          )
        }
        if (responseText.length === 0) {
          throw new HttpTransportError(
            'invalid_response',
            'The server returned an empty response where JSON was expected.',
            response.status,
          )
        }

        return responseBody
      } catch (error) {
        if (error instanceof HttpTransportError) {
          throw error
        }
        if (timedOut) {
          throw new HttpTransportError(
            'timeout',
            'The request exceeded its configured timeout.',
            undefined,
            undefined,
            { cause: error },
          )
        }
        if (signal?.aborted) {
          throw new HttpTransportError(
            'aborted',
            'The request was aborted.',
            undefined,
            undefined,
            { cause: error },
          )
        }
        throw new HttpTransportError(
          'network',
          'The request could not reach the server.',
          undefined,
          undefined,
          { cause: error },
        )
      } finally {
        clearTimeout(timeoutId)
        signal?.removeEventListener('abort', abortFromCaller)
      }
    },
  }
}
