import { neon, type NeonQueryFunction } from '@neondatabase/serverless';
import { createHash, randomBytes, randomUUID, scrypt, timingSafeEqual } from 'node:crypto';

const USERNAME_PATTERN = /^[a-zA-Z0-9._-]{3,40}$/;
const MIN_PASSWORD_LENGTH = 8;
const SESSION_TTL_MS = 24 * 60 * 60 * 1000;

type AuthSql = NeonQueryFunction<false, false>;

export interface AdminRecord {
  id: string;
  username: string;
  full_name: string;
}

export interface StoredAdminRecord extends AdminRecord {
  password_salt: string;
  password_hash: string;
}

export class AuthDatabaseConfigurationError extends Error {}

let schemaReady: Promise<void> | undefined;

async function initializeSchema(sql: AuthSql): Promise<void> {
  await sql`
    CREATE TABLE IF NOT EXISTS library_admin_accounts (
      id TEXT PRIMARY KEY,
      full_name TEXT NOT NULL,
      username TEXT NOT NULL UNIQUE,
      password_salt TEXT NOT NULL,
      password_hash TEXT NOT NULL,
      created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
  `;
  await sql`
    CREATE TABLE IF NOT EXISTS library_auth_sessions (
      token_hash TEXT PRIMARY KEY,
      admin_id TEXT NOT NULL REFERENCES library_admin_accounts(id) ON DELETE CASCADE,
      expires_at TIMESTAMPTZ NOT NULL
    )
  `;
  await sql`
    CREATE INDEX IF NOT EXISTS library_auth_sessions_expiry_idx
    ON library_auth_sessions (expires_at)
  `;
}

export async function getAuthSql(): Promise<AuthSql> {
  const connectionString = [process.env.DATABASE_URL, process.env.POSTGRES_URL]
    .map((value) => value?.trim())
    .find((value) => value && /^postgres(?:ql)?:\/\//i.test(value));
  if (!connectionString) {
    throw new AuthDatabaseConfigurationError(
      'Connect Neon Postgres from the Vercel Marketplace and provide its DATABASE_URL environment variable.',
    );
  }

  const sql = neon<false, false>(connectionString);
  if (!schemaReady) {
    schemaReady = initializeSchema(sql).catch((error: unknown) => {
      schemaReady = undefined;
      throw error;
    });
  }
  await schemaReady;
  return sql;
}

export function jsonResponse(
  body: unknown,
  status = 200,
  headers?: HeadersInit,
): Response {
  const responseHeaders = new Headers(headers);
  responseHeaders.set('Cache-Control', 'no-store');
  responseHeaders.set('Content-Type', 'application/json; charset=utf-8');
  return new Response(JSON.stringify(body), { status, headers: responseHeaders });
}

export function methodNotAllowed(allowed: string): Response {
  return jsonResponse(
    { ok: false, message: 'Method not allowed.' },
    405,
    { Allow: allowed },
  );
}

export function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

export async function readAuthBody(request: Request): Promise<Record<string, unknown> | Response> {
  try {
    const body: unknown = await request.json();
    if (isRecord(body)) return body;
  } catch {
    return jsonResponse({ ok: false, message: 'A valid JSON request body is required.' }, 400);
  }
  return jsonResponse({ ok: false, message: 'A valid JSON request body is required.' }, 400);
}

export function parseAdminRecord(value: unknown): AdminRecord | undefined {
  if (
    !isRecord(value) ||
    typeof value.id !== 'string' ||
    typeof value.username !== 'string' ||
    typeof value.full_name !== 'string'
  ) {
    return undefined;
  }
  return { id: value.id, username: value.username, full_name: value.full_name };
}

export function parseStoredAdminRecord(value: unknown): StoredAdminRecord | undefined {
  const admin = parseAdminRecord(value);
  if (
    !admin ||
    !isRecord(value) ||
    typeof value.password_salt !== 'string' ||
    typeof value.password_hash !== 'string'
  ) {
    return undefined;
  }
  return { ...admin, password_salt: value.password_salt, password_hash: value.password_hash };
}

export function normalizeUsername(value: string): string {
  return value.trim().toLowerCase();
}

export function isValidUsername(value: string): boolean {
  return USERNAME_PATTERN.test(value);
}

export function toPublicAdmin(admin: AdminRecord) {
  return {
    id: admin.id,
    fullName: admin.full_name,
    username: admin.username,
    role: 'admin' as const,
  };
}

export function makePasswordSalt(): string {
  return randomBytes(16).toString('hex');
}

function derivePasswordHash(password: string, saltHex: string): Promise<Buffer> {
  return new Promise((resolve, reject) => {
    scrypt(password, Buffer.from(saltHex, 'hex'), 64, (error, key) => {
      if (error) {
        reject(error);
        return;
      }
      resolve(key);
    });
  });
}

export async function hashPassword(password: string, saltHex: string): Promise<string> {
  return (await derivePasswordHash(password, saltHex)).toString('hex');
}

export async function verifyPassword(
  password: string,
  saltHex: string,
  expectedHashHex: string,
): Promise<boolean> {
  const actual = await derivePasswordHash(password, saltHex);
  const expected = Buffer.from(expectedHashHex, 'hex');
  return actual.length === expected.length && timingSafeEqual(actual, expected);
}

export function createSessionToken(): { token: string; tokenHash: string } {
  const token = randomBytes(32).toString('hex');
  return { token, tokenHash: hashSessionToken(token) };
}

export function hashSessionToken(token: string): string {
  return createHash('sha256').update(token, 'utf8').digest('hex');
}

export function getBearerToken(request: Request): string {
  const header = request.headers.get('authorization');
  if (!header || !header.startsWith('Bearer ')) return '';
  return header.slice('Bearer '.length).trim();
}

export function handleAuthError(error: unknown): Response {
  if (error instanceof AuthDatabaseConfigurationError) {
    return jsonResponse({ ok: false, message: error.message }, 503);
  }
  console.error('Vercel auth API request failed:', error);
  return jsonResponse(
    { ok: false, message: 'Authentication service is temporarily unavailable.' },
    503,
  );
}

export const authConstants = {
  MIN_PASSWORD_LENGTH,
  SESSION_TTL_MS,
};
