import { defineHandler } from 'nitro';
import {
  authConstants,
  createSessionToken,
  getAuthSql,
  handleAuthError,
  hashPassword,
  jsonResponse,
  methodNotAllowed,
  normalizeUsername,
  parseStoredAdminRecord,
  readAuthBody,
  toPublicAdmin,
  verifyPassword,
  type StoredAdminRecord,
} from '../../../lib/auth-api';

export default defineHandler(async (event) => {
  const request = event.req;
  if (request.method !== 'POST') return methodNotAllowed('POST');

  const body = await readAuthBody(request);
  if (body instanceof Response) return body;
  const username = typeof body.username === 'string' ? normalizeUsername(body.username) : '';
  const password = typeof body.password === 'string' ? body.password : '';
  if (!username || !password) {
    return jsonResponse({ ok: false, message: 'Enter your username and password.' }, 400);
  }

  try {
    const sql = await getAuthSql();
    const admins = await sql`
      SELECT id, full_name, username, password_salt, password_hash
      FROM library_admin_accounts
      WHERE username = ${username}
      LIMIT 1
    `;
    const adminRecord = admins[0];
    if (!adminRecord) {
      await hashPassword(password, '00'.repeat(16));
      return jsonResponse({ ok: false, message: 'Invalid username or password.' }, 401);
    }
    const admin: StoredAdminRecord | undefined = parseStoredAdminRecord(adminRecord);
    if (!admin) throw new Error('Login query returned an invalid admin record.');
    if (!(await verifyPassword(password, admin.password_salt, admin.password_hash))) {
      return jsonResponse({ ok: false, message: 'Invalid username or password.' }, 401);
    }

    const { token, tokenHash } = createSessionToken();
    const expiresAt = new Date(Date.now() + authConstants.SESSION_TTL_MS);
    await sql`DELETE FROM library_auth_sessions WHERE expires_at <= CURRENT_TIMESTAMP`;
    await sql`
      INSERT INTO library_auth_sessions (token_hash, admin_id, expires_at)
      VALUES (${tokenHash}, ${admin.id}, ${expiresAt})
    `;

    return jsonResponse({ ok: true, token, admin: toPublicAdmin(admin) });
  } catch (error) {
    return handleAuthError(error);
  }
});
