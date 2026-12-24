import { defineHandler } from 'nitro';
import { randomUUID } from 'node:crypto';
import {
  authConstants,
  getAuthSql,
  handleAuthError,
  isValidUsername,
  jsonResponse,
  makePasswordSalt,
  normalizeUsername,
  hashPassword,
  parseAdminRecord,
  readAuthBody,
  toPublicAdmin,
} from '../../../lib/auth-api';

export default defineHandler(async (event) => {
  const request = event.req;
  if (request.method !== 'POST') return jsonResponse({ ok: false, message: 'Method not allowed.' }, 405, { Allow: 'POST' });

  const body = await readAuthBody(request);
  if (body instanceof Response) return body;
  const fullName = typeof body.fullName === 'string' ? body.fullName.trim() : '';
  const username = typeof body.username === 'string' ? normalizeUsername(body.username) : '';
  const password = typeof body.password === 'string' ? body.password : '';
  const confirmPassword = typeof body.confirmPassword === 'string' ? body.confirmPassword : '';

  if (fullName.length < 2) {
    return jsonResponse({ ok: false, message: 'Full name must be at least 2 characters.' }, 400);
  }
  if (!isValidUsername(username)) {
    return jsonResponse({
      ok: false,
      message: 'Username must be 3–40 characters using letters, numbers, dots, underscores, or hyphens.',
    }, 400);
  }
  if (password.length < authConstants.MIN_PASSWORD_LENGTH) {
    return jsonResponse({
      ok: false,
      message: `Password must be at least ${authConstants.MIN_PASSWORD_LENGTH} characters long.`,
    }, 400);
  }
  if (password !== confirmPassword) {
    return jsonResponse({ ok: false, message: 'Passwords do not match.' }, 400);
  }

  try {
    const sql = await getAuthSql();
    const salt = makePasswordSalt();
    const passwordHash = await hashPassword(password, salt);
    const admins = await sql`
      INSERT INTO library_admin_accounts (id, full_name, username, password_salt, password_hash)
      VALUES (${`adm-${randomUUID()}`}, ${fullName}, ${username}, ${salt}, ${passwordHash})
      ON CONFLICT (username) DO NOTHING
      RETURNING id, full_name, username
    `;
    if (admins.length === 0) {
      return jsonResponse({
        ok: false,
        message: `Username '${username}' is already taken. Choose another username.`,
      }, 409);
    }
    const admin = parseAdminRecord(admins[0]);
    if (!admin) throw new Error('Signup insert returned an invalid admin record.');

    return jsonResponse({
      ok: true,
      message: `Admin account '${admin.username}' created. Please login to open the dashboard.`,
      admin: toPublicAdmin(admin),
    }, 201);
  } catch (error) {
    return handleAuthError(error);
  }
});
