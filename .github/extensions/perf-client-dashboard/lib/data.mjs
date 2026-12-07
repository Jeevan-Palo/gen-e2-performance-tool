// Reads dashboard data through tools/dashboard.py (read-only), so every figure matches tools/report.py and tools/clientpack.py.
import { execFile } from 'node:child_process';
import { existsSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..', '..', '..');
const PROJECTS_DIR = path.join(REPO_ROOT, 'projects');

function pythonBin() {
	const venv = process.platform === 'win32'
		? path.join(REPO_ROOT, '.venv', 'Scripts', 'python.exe')
		: path.join(REPO_ROOT, '.venv', 'bin', 'python');
	return existsSync(venv) ? venv : (process.platform === 'win32' ? 'python' : 'python3');
}

/** Returns the repo-relative project path, or throws when it is not a project folder under projects/. */
export function normaliseProject(value) {
	if (typeof value !== 'string' || !value.trim() || value.length > 300) {
		throw new Error('Project must be a folder such as projects/<client>/<app>.');
	}
	const abs = path.resolve(REPO_ROOT, value.trim());
	const rel = path.relative(PROJECTS_DIR, abs);
	if (!rel || rel.startsWith('..') || path.isAbsolute(rel)) {
		throw new Error(`"${value}" is not inside the projects/ folder.`);
	}
	if (!existsSync(path.join(abs, 'brd.yaml'))) {
		throw new Error(`"${value}" has no brd.yaml.`);
	}
	return path.relative(REPO_ROOT, abs).split(path.sep).join('/');
}

function runTool(args) {
	return new Promise((resolve, reject) => {
		execFile(pythonBin(), [path.join(REPO_ROOT, 'tools', 'dashboard.py'), ...args],
			{ cwd: REPO_ROOT, timeout: 120_000, maxBuffer: 16 * 1024 * 1024 },
			(err, stdout, stderr) => {
				if (err) {
					reject(new Error((stderr || err.message).trim().split('\n').slice(-3).join(' ')));
					return;
				}
				try {
					resolve(JSON.parse(stdout));
				} catch {
					reject(new Error('tools/dashboard.py did not return JSON.'));
				}
			});
	});
}

export async function loadProject(project) {
	const data = await runTool([normaliseProject(project)]);
	if (data?.format !== 'perf-harness-dashboard' || data.version !== 1) {
		throw new Error('tools/dashboard.py returned an unrecognised format.');
	}
	return data;
}

export async function listProjects() {
	const data = await runTool(['--list']);
	return Array.isArray(data?.projects) ? data.projects.filter(p => typeof p === 'string') : [];
}

/** Short summary returned to the agent from actions. */
export function headline(data) {
	const h = data.headline;
	return {
		project: data.project,
		client: data.client,
		application: data.application,
		brd: data.brd,
		verdict: h?.verdict ?? 'NO LOAD RUN YET',
		title: h?.title ?? null,
		detail: h?.detail ?? null,
		run: h?.run ?? null,
		requirements: (h?.requirements ?? []).map(r => ({ id: r.id, status: r.status, measured: r.measured })),
		stagesDone: data.stages.filter(s => s.done).length,
		stagesTotal: data.stages.length,
		next: data.next,
		openItems: data.open_items.length,
		pack: data.pack.folder,
	};
}
