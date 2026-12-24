import { defineHandler } from 'nitro';
import {
  getAuthSql,
  getBearerToken,
  handleAuthError,
  hashSessionToken,
  jsonResponse,
  methodNotAllowed,
} from '../../../lib/auth-api';

export default defineHandler(async (event) => {
  const request = event.req;
  if (request.method !== 'POST') return methodNotAllowed('POST');

  const token = getBearerToken(request);
  if (!token) return jsonResponse({ ok: true });

  try {
    const sql = await getAuthSql();
    await sql`DELETE FROM library_auth_sessions WHERE token_hash = ${hashSessionToken(token)}`;
    return jsonResponse({ ok: true });
  } catch (error) {
    return handleAuthError(error);
  }
});
