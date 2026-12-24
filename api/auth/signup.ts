import { randomUUID } from 'node:crypto';
import type { VercelRequest, VercelResponse } from '@vercel/node';
import {
  authConstants,
  getAuthSql,
  handleAuthError,
  isRecord,
  isValidUsername,
  makePasswordSalt,
  normalizeUsername,
  hashPassword,
  parseAdminRecord,
  requireMethod,
  toPublicAdmin,
} from '../../lib/auth-api';

export default async function signup(req: VercelRequest, res: VercelResponse): Promise<void> {
  if (!requireMethod(req, res, 'POST')) return;

  const body = isRecord(req.body) ? req.body : {};
  const fullName = typeof body.fullName === 'string' ? body.fullName.trim() : '';
  const username = typeof body.username === 'string' ? normalizeUsername(body.username) : '';
  const password = typeof body.password === 'string' ? body.password : '';
  const confirmPassword = typeof body.confirmPassword === 'string' ? body.confirmPassword : '';

  if (fullName.length < 2) {
    res.status(400).json({ ok: false, message: 'Full name must be at least 2 characters.' });
    return;
  }
  if (!isValidUsername(username)) {
    res.status(400).json({
      ok: false,
      message: 'Username must be 3–40 characters using letters, numbers, dots, underscores, or hyphens.',
    });
    return;
  }
  if (password.length < authConstants.MIN_PASSWORD_LENGTH) {
    res.status(400).json({
      ok: false,
      message: `Password must be at least ${authConstants.MIN_PASSWORD_LENGTH} characters long.`,
    });
    return;
  }
  if (password !== confirmPassword) {
    res.status(400).json({ ok: false, message: 'Passwords do not match.' });
    return;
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
      res.status(409).json({
        ok: false,
        message: `Username '${username}' is already taken. Choose another username.`,
      });
      return;
    }
    const admin = parseAdminRecord(admins[0]);
    if (!admin) throw new Error('Signup insert returned an invalid admin record.');

    res.status(201).json({
      ok: true,
      message: `Admin account '${admin.username}' created. Please login to open the dashboard.`,
      admin: toPublicAdmin(admin),
    });
  } catch (error) {
    handleAuthError(res, error);
  }
}
