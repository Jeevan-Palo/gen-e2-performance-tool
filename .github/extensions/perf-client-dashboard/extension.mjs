import { CanvasError, createCanvas, joinSession } from '@github/copilot-sdk/extension';
import declaration from './extension.json' with { type: 'json' };
import { headline, listProjects, loadProject, normaliseProject, REPO_ROOT } from './lib/data.mjs';
import { getLastProject, setLastProject } from './lib/storage.mjs';
import { DashboardServer } from './lib/server.mjs';

const CANVAS_ID = 'perf-harness-client-dashboard';
const instances = new Map();
let session;

function log(message) {
	session?.log?.(`[client-dashboard] ${message}`);
}

function validProject(value) {
	try {
		return normaliseProject(value);
	} catch (e) {
		throw new CanvasError('invalid_project', e.message);
	}
}

async function remember(project) {
	try {
		await setLastProject(CANVAS_ID, REPO_ROOT, project);
	} catch (e) {
		throw new CanvasError('storage_failed', e.message);
	}
}

async function summary(project) {
	try {
		return headline(await loadProject(project));
	} catch (e) {
		throw new CanvasError('load_failed', e.message);
	}
}

function liveInstance(instanceId) {
	const inst = instances.get(instanceId);
	if (!inst) throw new CanvasError('not_open', `Dashboard instance "${instanceId}" is not open; open the canvas first.`);
	return inst;
}

async function switchProject(inst, project) {
	inst.project = project;
	await remember(project);
	inst.server.notify();
}

const actionHandlers = {
	show_project: async ({ instanceId, input }) => {
		const inst = liveInstance(instanceId);
		const project = validProject(input?.project);
		const result = await summary(project);
		await switchProject(inst, project);
		return result;
	},
	refresh: async ({ instanceId }) => {
		const inst = liveInstance(instanceId);
		if (!inst.project) throw new CanvasError('no_project', 'No project is shown yet; call show_project first.');
		const result = await summary(inst.project);
		inst.server.notify();
		return result;
	},
	list_projects: async () => {
		try {
			return { projects: await listProjects() };
		} catch (e) {
			throw new CanvasError('load_failed', e.message);
		}
	},
};

async function open({ instanceId, input }) {
	let project = input?.project !== undefined ? validProject(input.project) : undefined;
	let inst = instances.get(instanceId);
	if (project === undefined) {
		if (inst?.project) {
			project = inst.project;
		} else {
			let last;
			try {
				last = await getLastProject(CANVAS_ID, REPO_ROOT);
			} catch (e) {
				throw new CanvasError('storage_failed', e.message);
			}
			try {
				project = last ? normaliseProject(last) : null;
			} catch {
				project = null; // the remembered project was moved or deleted
			}
		}
	}
	if (!inst) {
		inst = { project, server: null };
		inst.server = new DashboardServer(inst, p => switchProject(inst, p));
		try {
			await inst.server.start();
		} catch (e) {
			throw new CanvasError('server_failed', `Could not start the dashboard server: ${e.message}`);
		}
		instances.set(instanceId, inst);
		log(`instance ${instanceId} serving ${inst.server.url}`);
	} else if (project !== inst.project) {
		inst.project = project;
		inst.server.notify();
	}
	if (project) await remember(project);
	return {
		url: inst.server.url,
		title: project ? `Dashboard: ${project.split('/').slice(-2).join(' / ')}` : 'Performance Client Dashboard',
		status: project ? 'Read-only; figures from tools/report.py' : 'Pick a project',
	};
}

session = await joinSession({
	canvases: declaration.canvases.map(canvas => createCanvas({
		...canvas,
		...(canvas.actions ? { actions: canvas.actions.map(action => ({ ...action, handler: actionHandlers[action.name] })) } : {}),
		open,
		onClose: async ({ instanceId }) => {
			instances.get(instanceId)?.server.stop();
			instances.delete(instanceId);
		},
	})),
});
