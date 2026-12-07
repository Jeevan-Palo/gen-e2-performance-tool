// One local HTTP server per canvas instance: serves the page, the dashboard JSON and a server-sent-events channel.
import http from 'node:http';
import { readFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { listProjects, loadProject, normaliseProject } from './data.mjs';

const ASSETS = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', 'assets');
const STATIC = {
	'/': ['index.html', 'text/html; charset=utf-8'],
	'/app.js': ['app.js', 'text/javascript; charset=utf-8'],
	'/app.css': ['app.css', 'text/css; charset=utf-8'],
};
const SECURITY_HEADERS = {
	'X-Content-Type-Options': 'nosniff',
	'Content-Security-Policy': "default-src 'self'; style-src 'self' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; script-src 'self'; img-src 'self' data:; connect-src 'self'",
	'Cache-Control': 'no-store',
};

export class DashboardServer {
	constructor(instance, onProjectChange) {
		this.instance = instance;
		this.onProjectChange = onProjectChange;
		this.clients = new Set();
		this.server = http.createServer((req, res) => this.handle(req, res).catch(err => this.send(res, 500, { error: err.message })));
	}

	async start() {
		await new Promise((resolve, reject) => {
			this.server.once('error', reject);
			this.server.listen(0, '127.0.0.1', resolve);
		});
		this.url = `http://127.0.0.1:${this.server.address().port}/`;
		return this.url;
	}

	stop() {
		for (const res of this.clients) res.end();
		this.clients.clear();
		this.server.close();
		this.server.closeAllConnections?.();
	}

	notify() {
		const msg = `event: reload\ndata: ${JSON.stringify({ project: this.instance.project })}\n\n`;
		for (const res of this.clients) res.write(msg);
	}

	send(res, status, body) {
		if (res.headersSent) return res.end();
		res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8', ...SECURITY_HEADERS });
		res.end(JSON.stringify(body));
	}

	async handle(req, res) {
		const url = new URL(req.url, 'http://127.0.0.1');
		if (url.pathname === '/favicon.ico') {
			res.writeHead(204);
			res.end();
			return;
		}
		if (req.method === 'GET' && STATIC[url.pathname]) {
			const [file, type] = STATIC[url.pathname];
			res.writeHead(200, { 'Content-Type': type, ...SECURITY_HEADERS });
			res.end(await readFile(path.join(ASSETS, file)));
			return;
		}
		if (req.method === 'GET' && url.pathname === '/api/projects') {
			return this.send(res, 200, { projects: await listProjects(), current: this.instance.project });
		}
		if (req.method === 'GET' && url.pathname === '/api/data') {
			if (!this.instance.project) return this.send(res, 200, { empty: true });
			try {
				return this.send(res, 200, await loadProject(this.instance.project));
			} catch (e) {
				return this.send(res, 502, { error: e.message });
			}
		}
		if (req.method === 'POST' && url.pathname === '/api/project') {
			const body = await readBody(req);
			let project;
			try {
				project = normaliseProject(body?.project);
			} catch (e) {
				return this.send(res, 400, { error: e.message });
			}
			await this.onProjectChange(project);
			return this.send(res, 200, { project });
		}
		if (req.method === 'GET' && url.pathname === '/events') {
			res.writeHead(200, { 'Content-Type': 'text/event-stream', 'Cache-Control': 'no-store', Connection: 'keep-alive' });
			res.write(': connected\n\n');
			this.clients.add(res);
			req.on('close', () => this.clients.delete(res));
			return;
		}
		this.send(res, 404, { error: 'Not found' });
	}
}

function readBody(req) {
	return new Promise((resolve, reject) => {
		let size = 0;
		const chunks = [];
		req.on('data', c => {
			size += c.length;
			if (size > 4096) {
				reject(new Error('Request body too large.'));
				req.destroy();
				return;
			}
			chunks.push(c);
		});
		req.on('end', () => {
			try {
				resolve(JSON.parse(Buffer.concat(chunks).toString('utf8') || '{}'));
			} catch {
				resolve(null);
			}
		});
		req.on('error', reject);
	});
}
