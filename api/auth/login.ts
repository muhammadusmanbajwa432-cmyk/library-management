import type { VercelRequest, VercelResponse } from '@vercel/node';
import {
  authConstants,
  createSessionToken,
  getAuthSql,
  handleAuthError,
  hashPassword,
  isRecord,
  normalizeUsername,
  parseStoredAdminRecord,
  requireMethod,
  toPublicAdmin,
  verifyPassword,
  type StoredAdminRecord,
} from '../../lib/auth-api';

export default async function login(req: VercelRequest, res: VercelResponse): Promise<void> {
  if (!requireMethod(req, res, 'POST')) return;

  const body = isRecord(req.body) ? req.body : {};
  const username = typeof body.username === 'string' ? normalizeUsername(body.username) : '';
  const password = typeof body.password === 'string' ? body.password : '';
  if (!username || !password) {
    res.status(400).json({ ok: false, message: 'Enter your username and password.' });
    return;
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
      res.status(401).json({ ok: false, message: 'Invalid username or password.' });
      return;
    }
    const admin: StoredAdminRecord | undefined = parseStoredAdminRecord(adminRecord);
    if (!admin) throw new Error('Login query returned an invalid admin record.');
    if (!(await verifyPassword(password, admin.password_salt, admin.password_hash))) {
      res.status(401).json({ ok: false, message: 'Invalid username or password.' });
      return;
    }

    const { token, tokenHash } = createSessionToken();
    const expiresAt = new Date(Date.now() + authConstants.SESSION_TTL_MS);
    await sql`DELETE FROM library_auth_sessions WHERE expires_at <= CURRENT_TIMESTAMP`;
    await sql`
      INSERT INTO library_auth_sessions (token_hash, admin_id, expires_at)
      VALUES (${tokenHash}, ${admin.id}, ${expiresAt})
    `;

    res.status(200).json({ ok: true, token, admin: toPublicAdmin(admin) });
  } catch (error) {
    handleAuthError(res, error);
  }
}
