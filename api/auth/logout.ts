import type { VercelRequest, VercelResponse } from '@vercel/node';
import {
  getAuthSql,
  getBearerToken,
  handleAuthError,
  hashSessionToken,
  requireMethod,
} from '../../lib/auth-api';

export default async function logout(req: VercelRequest, res: VercelResponse): Promise<void> {
  if (!requireMethod(req, res, 'POST')) return;

  const token = getBearerToken(req);
  if (!token) {
    res.status(200).json({ ok: true });
    return;
  }

  try {
    const sql = await getAuthSql();
    await sql`DELETE FROM library_auth_sessions WHERE token_hash = ${hashSessionToken(token)}`;
    res.status(200).json({ ok: true });
  } catch (error) {
    handleAuthError(res, error);
  }
}
