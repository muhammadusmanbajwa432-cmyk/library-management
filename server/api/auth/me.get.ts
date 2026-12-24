import { defineHandler } from 'nitro';
import {
  getAuthSql,
  getBearerToken,
  handleAuthError,
  hashSessionToken,
  jsonResponse,
  methodNotAllowed,
  parseAdminRecord,
  toPublicAdmin,
} from '../../../lib/auth-api';

export default defineHandler(async (event) => {
  const request = event.req;
  if (request.method !== 'GET') return methodNotAllowed('GET');

  const token = getBearerToken(request);
  if (!token) {
    return jsonResponse({ ok: false, message: 'Not authenticated.' }, 401);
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
      return jsonResponse({ ok: false, message: 'Session expired or invalid.' }, 401);
    }
    const admin = parseAdminRecord(admins[0]);
    if (!admin) throw new Error('Session query returned an invalid admin record.');
    return jsonResponse({ ok: true, admin: toPublicAdmin(admin) });
  } catch (error) {
    return handleAuthError(error);
  }
});
