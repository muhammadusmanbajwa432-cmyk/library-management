import type { VercelRequest, VercelResponse } from '@vercel/node';
import {
  getAuthSql,
  getBearerToken,
  handleAuthError,
  hashSessionToken,
  parseAdminRecord,
  requireMethod,
  toPublicAdmin,
} from '../../lib/auth-api';

export default async function me(req: VercelRequest, res: VercelResponse): Promise<void> {
  if (!requireMethod(req, res, 'GET')) return;

  const token = getBearerToken(req);
  if (!token) {
    res.status(401).json({ ok: false, message: 'Not authenticated.' });
    return;
  }

  try {
    const sql = await getAuthSql();
    const admins = await sql`
      SELECT a.id, a.full_name, a.username
      FROM library_auth_sessions AS s
      INNER JOIN library_admin_accounts AS a ON a.id = s.admin_id
      WHERE s.token_hash = ${hashSessionToken(token)}
        AND s.expires_at > CURRENT_TIMESTAMP
      LIMIT 1
    `;
    if (!admins[0]) {
      res.status(401).json({ ok: false, message: 'Session expired or invalid.' });
      return;
    }
    const admin = parseAdminRecord(admins[0]);
    if (!admin) throw new Error('Session query returned an invalid admin record.');
    res.status(200).json({ ok: true, admin: toPublicAdmin(admin) });
  } catch (error) {
    handleAuthError(res, error);
  }
}
