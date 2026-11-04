export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000/api/v1';

export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

type Query = Record<string, string | number | undefined | null>;

function buildUrl(path: string, query?: Query) {
  // API_BASE_URL may be relative ("/api/v1", proxied by next.config rewrites)
  const url = new URL(`${API_BASE_URL}${path}`, window.location.origin);
  for (const [key, value] of Object.entries(query ?? {})) {
    if (value !== undefined && value !== null && value !== '') url.searchParams.set(key, String(value));
  }
  return url.toString();
}

// Pydantic's 422 messages are English; the fields users can get wrong get an Indonesian message instead
const FIELD_MESSAGES: Record<string, string> = {
  email: 'Alamat email tidak valid.',
  password: 'Password tidak memenuhi syarat (minimal 8 karakter).',
  new_password: 'Password baru tidak memenuhi syarat (minimal 8 karakter).',
  name: 'Nama minimal 2 karakter.',
};

function validationMessage(d: { loc?: (string | number)[]; msg?: string }): string {
  const field = d.loc?.[d.loc.length - 1];
  return (typeof field === 'string' && FIELD_MESSAGES[field]) || d.msg || 'Data tidak valid.';
}

async function parseError(res: Response): Promise<ApiError> {
  const text = await res.text();
  let message = `Terjadi kesalahan (HTTP ${res.status})`;
  try {
    const json = JSON.parse(text);
    if (typeof json.detail === 'string') message = json.detail;
    else if (Array.isArray(json.detail)) message = json.detail.map(validationMessage).join(', ');
  } catch {
    if (text) message = text;
  }
  return new ApiError(message, res.status);
}

export async function request<T>(
  path: string,
  init: Omit<RequestInit, 'body'> & { query?: Query; json?: unknown; body?: BodyInit } = {},
): Promise<T> {
  const { query, json, headers, ...rest } = init;
  let res: Response;
  try {
    res = await fetch(buildUrl(path, query), {
      // Sesi login & tamu disimpan backend sebagai cookie httpOnly.
      credentials: 'include',
      ...rest,
      headers: json !== undefined ? { 'Content-Type': 'application/json', ...headers } : headers,
      body: json !== undefined ? JSON.stringify(json) : init.body,
    });
  } catch {
    throw new ApiError('Tidak dapat terhubung ke server. Pastikan backend berjalan.', 0);
  }
  if (!res.ok) throw await parseError(res);
  return res.json() as Promise<T>;
}
