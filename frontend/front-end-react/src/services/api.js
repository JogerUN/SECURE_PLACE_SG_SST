const tokenKey = 'secure-place.session';
export const session = {
  get: () => sessionStorage.getItem(tokenKey),
  set: (token) => sessionStorage.setItem(tokenKey, token),
  clear: () => sessionStorage.removeItem(tokenKey),
};

export async function api(
  path,
  { method = 'GET', body, signal, token = session.get(), blob = false } = {},
) {
  const headers = { Accept: blob ? '*/*' : 'application/json' };
  if (token) headers.Authorization = 'Bearer ' + token;
  if (body !== undefined && !(body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
    body = JSON.stringify(body);
  }
  let response;
  try {
    response = await fetch('/api/v1' + path, {
      method,
      headers,
      body,
      signal,
      cache: 'no-store',
      redirect: 'error',
    });
  } catch (error) {
    if (signal?.aborted) throw error;
    throw new Error('No se pudo conectar con la API.');
  }
  if (!response.ok) {
    const detail = (await response.json().catch(() => ({}))).detail;
    if (response.status === 401 && token && session.get() === token) {
      session.clear();
      window.dispatchEvent(new Event('session-expired'));
    }
    const messages = {
      401: 'Credenciales incorrectas o sesión vencida.',
      403: 'Su cuenta no tiene permiso.',
      404: 'Recurso no disponible.',
      413: 'El archivo supera el límite.',
      415: 'Formato de archivo no admitido.',
      422: 'Revise los datos del formulario.',
      429: 'Demasiados intentos. Espere antes de volver a intentar.',
    };
    const message = Array.isArray(detail)
      ? detail
          .map((x) => x.loc?.slice(1).join('.'))
          .filter(Boolean)
          .join(', ')
      : '';
    const error = new Error(
      message
        ? 'Revise: ' + message
        : messages[response.status] ||
          (typeof detail === 'string' ? detail : 'La API no pudo completar la operación.'),
    );
    error.status = response.status;
    throw error;
  }
  if (response.status === 204) return null;
  if (blob) return response.blob();
  if (!response.headers.get('content-type')?.includes('application/json'))
    throw new Error('Verifique la conexión del sitio con la API.');
  return response.json();
}

export function attachment(file) {
  const body = new FormData();
  body.append('file', file);
  return body;
}
