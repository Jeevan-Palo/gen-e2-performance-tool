// Private state: the last project shown per repository, kept in <copilot-home>/extension-data/<canvas-id>/state.json.
import { mkdir, readFile, rename, writeFile, unlink } from 'node:fs/promises';
import { randomUUID } from 'node:crypto';
import os from 'node:os';
import path from 'node:path';

const FORMAT = 'perf-harness-client-dashboard-state';
const VERSION = 1;

function copilotHome() {
	return process.env.COPILOT_HOME ? process.env.COPILOT_HOME : path.join(os.homedir(), '.copilot');
}

export function stateFile(canvasId) {
	return path.join(copilotHome(), 'extension-data', canvasId, 'state.json');
}

async function readState(file) {
	let text;
	try {
		text = await readFile(file, 'utf8');
	} catch (e) {
		if (e.code === 'ENOENT') return { format: FORMAT, version: VERSION, repos: {} };
		throw new Error(`Cannot read ${file}: ${e.message}`);
	}
	let data;
	try {
		data = JSON.parse(text);
	} catch {
		throw new Error(`${file} is not valid JSON; fix or remove it.`);
	}
	if (data?.format !== FORMAT || data.version !== VERSION || typeof data.repos !== 'object' || data.repos === null || Array.isArray(data.repos)) {
		throw new Error(`${file} has an unrecognised format or version; it was left unchanged.`);
	}
	return data;
}

export async function getLastProject(canvasId, repoRoot) {
	const entry = (await readState(stateFile(canvasId))).repos[repoRoot];
	return typeof entry?.lastProject === 'string' ? entry.lastProject : null;
}

export async function setLastProject(canvasId, repoRoot, project) {
	const file = stateFile(canvasId);
	await mkdir(path.dirname(file), { recursive: true });
	const data = await readState(file);
	data.repos[repoRoot] = { lastProject: project, updatedUtc: new Date().toISOString() };
	const tmp = `${file}.${process.pid}.${randomUUID()}.tmp`;
	try {
		await writeFile(tmp, JSON.stringify(data, null, '\t'), 'utf8');
		await rename(tmp, file);
	} catch (e) {
		await unlink(tmp).catch(() => {});
		throw new Error(`Cannot write ${file}: ${e.message}`);
	}
}
