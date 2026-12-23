import 'dotenv/config';
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import express from 'express';
import { createServer as createViteServer } from 'vite';

interface StoredAdmin {
  id: string;
  fullName: string;
  username: string;
  passwordSalt: string;
  passwordHash: string;
  createdAt: string;
}

interface SessionEntry {
  adminId: string;
  expiresAt: number;
}

const PORT = Number(process.env.PORT || 3000);
const DATA_DIR = path.resolve(process.cwd(), process.env.PTUT_DATA_DIR || '.ptut_data');
const ADMINS_FILE = path.join(DATA_DIR, 'admins.json');
const USERNAME_PATTERN = /^[a-zA-Z0-9._-]{3,40}$/;
const MIN_PASSWORD_LENGTH = 8;
const SESSION_TTL_MS = 24 * 60 * 60 * 1000;

const sessions = new Map<string, SessionEntry>();

function ensureDataDir(): void {
  if (!fs.existsSync(DATA_DIR)) {
    fs.mkdirSync(DATA_DIR, { recursive: true, mode: 0o700 });
  }
}

function loadAdmins(): StoredAdmin[] {
  ensureDataDir();
  if (!fs.existsSync(ADMINS_FILE)) return [];
  try {
    const raw = fs.readFileSync(ADMINS_FILE, 'utf8');
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? (parsed as StoredAdmin[]) : [];
  } catch {
    return [];
  }
}

function saveAdmins(admins: StoredAdmin[]): void {
  ensureDataDir();
  const tmpFile = `${ADMINS_FILE}.${process.pid}.${Date.now()}.tmp`;
  fs.writeFileSync(tmpFile, JSON.stringify(admins, null, 2), { mode: 0o600 });
  fs.renameSync(tmpFile, ADMINS_FILE);
}

function hashPassword(password: string, saltHex: string): string {
  return crypto.scryptSync(password, Buffer.from(saltHex, 'hex'), 64).toString('hex');
}

function verifyPassword(password: string, saltHex: string, expectedHashHex: string): boolean {
  const actual = Buffer.from(hashPassword(password, saltHex), 'hex');
  const expected = Buffer.from(expectedHashHex, 'hex');
  if (actual.length !== expected.length) return false;
  return crypto.timingSafeEqual(actual, expected);
}

function hashToken(token: string): string {
  return crypto.createHash('sha256').update(token, 'utf8').digest('hex');
}

function normalizeUsername(raw: string): string {
  return raw.trim().toLowerCase();
}

function toPublicAdmin(admin: StoredAdmin) {
  return {
    id: admin.id,
    fullName: admin.fullName,
    username: admin.username,
    role: 'admin' as const,
  };
}

function extractBearerToken(req: express.Request): string {
  const header = req.headers.authorization;
  if (!header || !header.startsWith('Bearer ')) return '';
  return header.slice('Bearer '.length).trim();
}

function pruneExpiredSessions(): void {
  const now = Date.now();
  for (const [key, entry] of sessions.entries()) {
    if (entry.expiresAt <= now) {
      sessions.delete(key);
    }
  }
}

export function createAuthApp(): express.Express {
  const app = express();
  app.use(express.json({ limit: '64kb' }));

  app.post('/api/auth/signup', (req, res) => {
    const fullName = typeof req.body?.fullName === 'string' ? req.body.fullName.trim() : '';
    const username = typeof req.body?.username === 'string' ? normalizeUsername(req.body.username) : '';
    const password = typeof req.body?.password === 'string' ? req.body.password : '';
    const confirmPassword =
      typeof req.body?.confirmPassword === 'string' ? req.body.confirmPassword : '';

    if (fullName.length < 2) {
      res.status(400).json({ ok: false, message: 'Full name must be at least 2 characters.' });
      return;
    }
    if (!USERNAME_PATTERN.test(username)) {
      res.status(400).json({
        ok: false,
        message: 'Username must be 3–40 characters using letters, numbers, dots, underscores, or hyphens.',
      });
      return;
    }
    if (password.length < MIN_PASSWORD_LENGTH) {
      res.status(400).json({
        ok: false,
        message: `Password must be at least ${MIN_PASSWORD_LENGTH} characters long.`,
      });
      return;
    }
    if (password !== confirmPassword) {
      res.status(400).json({ ok: false, message: 'Passwords do not match.' });
      return;
    }

    const admins = loadAdmins();
    if (admins.some((a) => normalizeUsername(a.username) === username)) {
      res.status(409).json({
        ok: false,
        message: `Username '${username}' is already taken. Choose another username.`,
      });
      return;
    }

    const salt = crypto.randomBytes(16).toString('hex');
    const admin: StoredAdmin = {
      id: `adm-${crypto.randomUUID()}`,
      fullName,
      username,
      passwordSalt: salt,
      passwordHash: hashPassword(password, salt),
      createdAt: new Date().toISOString(),
    };

    admins.push(admin);
    saveAdmins(admins);

    // Do not open a session on signup — user must explicitly log in.
    res.status(201).json({
      ok: true,
      message: `Admin account '${admin.username}' created. Please login to open the dashboard.`,
      admin: toPublicAdmin(admin),
    });
  });

  app.post('/api/auth/login', (req, res) => {
    const username = typeof req.body?.username === 'string' ? normalizeUsername(req.body.username) : '';
    const password = typeof req.body?.password === 'string' ? req.body.password : '';

    if (!username || !password) {
      res.status(400).json({ ok: false, message: 'Enter your username and password.' });
      return;
    }

    const admins = loadAdmins();
    const admin = admins.find((a) => normalizeUsername(a.username) === username);

    if (!admin) {
      // Perform dummy derivation to avoid timing differences on unknown usernames
      const dummySalt = '00'.repeat(16);
      hashPassword(password, dummySalt);
      res.status(401).json({ ok: false, message: 'Invalid username or password.' });
      return;
    }

    if (!verifyPassword(password, admin.passwordSalt, admin.passwordHash)) {
      res.status(401).json({ ok: false, message: 'Invalid username or password.' });
      return;
    }

    pruneExpiredSessions();
    const token = crypto.randomBytes(32).toString('hex');
    sessions.set(hashToken(token), {
      adminId: admin.id,
      expiresAt: Date.now() + SESSION_TTL_MS,
    });

    res.json({
      ok: true,
      token,
      admin: toPublicAdmin(admin),
    });
  });

  app.get('/api/auth/me', (req, res) => {
    pruneExpiredSessions();
    const token = extractBearerToken(req);
    if (!token) {
      res.status(401).json({ ok: false, message: 'Not authenticated.' });
      return;
    }
    const entry = sessions.get(hashToken(token));
    if (!entry) {
      res.status(401).json({ ok: false, message: 'Session expired or invalid.' });
      return;
    }
    const admin = loadAdmins().find((a) => a.id === entry.adminId);
    if (!admin) {
      sessions.delete(hashToken(token));
      res.status(401).json({ ok: false, message: 'Account not found.' });
      return;
    }
    res.json({ ok: true, admin: toPublicAdmin(admin) });
  });

  app.post('/api/auth/logout', (req, res) => {
    const token = extractBearerToken(req);
    if (token) {
      sessions.delete(hashToken(token));
    }
    res.json({ ok: true });
  });

  app.use('/api', (_req, res) => {
    res.status(404).json({ ok: false, message: 'API route not found.' });
  });

  return app;
}

async function startServer(): Promise<void> {
  const app = createAuthApp();
  const isProd = process.env.NODE_ENV === 'production';

  if (isProd) {
    const distDir = path.resolve(process.cwd(), 'dist');
    app.use(express.static(distDir));
    app.get('*', (_req, res) => {
      res.sendFile(path.join(distDir, 'index.html'));
    });
  } else {
    const vite = await createViteServer({
      server: { middlewareMode: true },
      appType: 'spa',
    });
    app.use(vite.middlewares);
  }

  app.listen(PORT, '0.0.0.0', () => {
    console.log(`PTUT Library server listening on http://localhost:${PORT}`);
  });
}

// Allow direct execution and clean import for verification tests
if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  startServer().catch((err) => {
    console.error('Failed to start server:', err);
    process.exit(1);
  });
}
