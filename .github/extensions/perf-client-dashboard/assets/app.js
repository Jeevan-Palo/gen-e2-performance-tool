// Renders tools/dashboard.py JSON. All text goes through textContent; no HTML strings are built from data.
const $ = id => document.getElementById(id);
const SVG = 'http://www.w3.org/2000/svg';
const PAL = ['#008F68', '#5157DD', '#FF9132', '#37B2EF', '#15C4CD', '#46C864'];
const VCLS = { PASS: 'ok', FAIL: 'bad', INCONCLUSIVE: 'warn' };
const PILL = { 'Met': 'met', 'Not met': 'notmet', 'Not measured at peak load': 'nm', 'Not measured': 'nm', 'Deferred': 'def' };

function h(tag, props = {}, ...children) {
	const el = document.createElement(tag);
	for (const [k, v] of Object.entries(props)) {
		if (v === undefined || v === null || v === false) continue;
		if (k === 'class') el.className = v;
		else if (k === 'style') el.style.cssText = v;
		else el.setAttribute(k, v === true ? '' : String(v));
	}
	for (const c of children.flat(Infinity)) {
		if (c === null || c === undefined || c === false) continue;
		el.append(c instanceof Node ? c : document.createTextNode(String(c)));
	}
	return el;
}
function s(tag, attrs = {}, ...children) {
	const el = document.createElementNS(SVG, tag);
	for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, String(v));
	for (const c of children) el.append(c instanceof Node ? c : document.createTextNode(String(c)));
	return el;
}
const ms = v => (typeof v === 'number' ? (v >= 10 ? `${Math.round(v).toLocaleString('en-US')} ms` : `${v.toFixed(1)} ms`) : '–');
const pct = v => (typeof v === 'number' ? `${(v * 100).toFixed(2)}%` : '–');
const dash = v => (v === null || v === undefined || v === '' ? '–' : v);
const table = (heads, rows, numeric = []) => h('div', { class: 'wrap' }, h('table', {},
	h('thead', {}, h('tr', {}, heads.map((x, i) => h('th', { scope: 'col', class: numeric.includes(i) ? 'n' : null }, x)))),
	h('tbody', {}, rows.map(r => h('tr', {}, r.map((c, i) => h('td', { class: numeric.includes(i) ? 'n' : null }, c)))))));
const section = (id, title, ...body) => h('section', { 'aria-labelledby': id }, h('h2', { id }, title), ...body);
const list = (items, cls) => h('ul', { class: cls }, items.map(x => h('li', {}, x)));

function setStatus(text, error = false) {
	const el = $('status');
	el.textContent = text;
	el.classList.toggle('err', error);
}

function verdictBlock(d) {
	const hd = d.headline;
	if (!hd) {
		return h('section', { class: 'verdict none', 'aria-label': 'Overall result' }, h('div', { class: 'big' }, 'NO RESULT YET'),
			h('div', {}, h('p', { class: 'q' }, 'No load run has been recorded for the active environment.'), h('p', { class: 'muted' }, d.next ? `Next step: ${d.next}` : '')));
	}
	return h('section', { class: `verdict ${VCLS[hd.verdict] || 'none'}`, 'aria-label': 'Overall result' },
		h('div', { class: 'big' }, hd.verdict),
		h('div', {},
			h('p', { class: 'q' }, `Is the application ready for the agreed load? ${hd.title}`),
			h('p', {}, hd.detail),
			h('p', { class: 'muted' }, `Based on run ${hd.run} (${hd.vus} users). Peak load agreed in the BRD: ${d.peak_text || 'not stated'}.`)));
}

function kpis(d) {
	const loads = d.runs.filter(r => r.profile === 'load');
	const top = Math.max(0, ...loads.map(r => r.vus || 0));
	const reqs = (d.headline?.requirements || []).filter(r => r.status !== 'Deferred');
	const met = reqs.filter(r => r.status === 'Met').length;
	const sel = d.runs.find(r => r.id === d.headline?.run);
	const done = d.stages.filter(x => x.done).length;
	const share = d.peak_users ? Math.min(100, (top / d.peak_users) * 100) : 0;
	const card = (big, label, meter) => h('div', { class: 'kpi' }, h('b', {}, big), h('span', {}, label),
		meter !== undefined ? h('div', { class: 'meter', role: 'img', 'aria-label': `${Math.round(meter)}%` }, h('i', { style: `width:${meter}%` })) : null);
	return h('div', { class: 'kpis' },
		card(d.peak_users ? `${top} / ${d.peak_users}` : String(top), 'users tested vs agreed peak', share),
		card(`${met} / ${reqs.length}`, 'requirements met at the reported run'),
		card(pct(sel?.error_rate), 'requests failed at the reported run'),
		card(String(d.open_items.length), 'open items for the client'),
		card(`${done} / ${d.stages.length || 9}`, 'delivery stages done', d.stages.length ? (done / d.stages.length) * 100 : 0),
		card(`v${dash(d.brd.version)}`, `BRD status: ${dash(d.brd.status)}`));
}

function requirements(d) {
	const rows = (d.headline?.requirements || []).map(r => [
		r.id, r.transaction,
		`${dash(r.metric)} ${dash(r.target)}${r.percentile && r.percentile !== 'n/a' ? ` at ${r.percentile}` : ''}`,
		dash(r.priority),
		h('span', { class: `pill ${PILL[r.status] || 'nm'}` }, r.status),
		h('span', {}, dash(r.measured), r.note ? h('br') : null, r.note ? h('span', { class: 'muted' }, r.note) : null),
	]);
	return section('req-h', 'Requirement results', rows.length ? table(['ID', 'Applies to', 'Requirement', 'Priority', 'Result', 'Measured'], rows) : h('p', { class: 'muted' }, 'No requirement results yet.'));
}

function transactionBars(d) {
	const tx = d.headline?.transactions || [];
	if (!tx.length) return null;
	const max = Math.max(...tx.map(t => Math.max(t.p95 || 0, t.target_p95 || 0))) * 1.15 || 1;
	const bars = tx.map(t => {
		const over = t.target_p95 && t.p95 > t.target_p95;
		return h('div', { class: 'bar' },
			h('span', {}, `${t.id} ${dash(t.name)}`),
			h('div', { class: 'track', role: 'img', 'aria-label': `${t.id} p95 ${ms(t.p95)}${t.target_p95 ? `, target ${ms(t.target_p95)}` : ''}${over ? ', over target' : ''}` },
				h('div', { class: `fill${over ? ' over' : ''}`, style: `width:${(t.p95 / max) * 100}%` }),
				t.target_p95 ? h('div', { class: 'tgt', style: `left:${(t.target_p95 / max) * 100}%` }) : null),
			h('span', { class: over ? 'over' : null }, ms(t.p95), over ? ' (over target)' : ''));
	});
	const rows = tx.map(t => [`${t.id} ${dash(t.name)}`, dash(t.share), ms(t.p95), ms(t.target_p95), ms(t.p99), ms(t.target_p99)]);
	return section('tx-h', 'Response time per business transaction (p95)',
		h('p', { class: 'muted' }, 'Bars show the 95th-percentile time at the reported run; the dashed line is the target. Red means over target.'),
		h('div', { class: 'bars' }, bars),
		h('details', {}, h('summary', {}, 'Table of values'), table(['Transaction', 'Traffic share', 'p95', 'p95 target', 'p99', 'p99 target'], rows, [1, 2, 3, 4, 5])));
}

function progressionChart(d) {
	const byVus = new Map();
	for (const r of d.runs.filter(x => x.profile === 'load' && Object.keys(x.p95 || {}).length)) byVus.set(r.vus, r);
	const xs = [...byVus.keys()].sort((a, b) => a - b);
	const tx = (d.headline?.transactions || []).map(t => t.id);
	if (xs.length < 2 || !tx.length) return null;
	const targets = Object.fromEntries((d.headline?.transactions || []).filter(t => t.target_p95).map(t => [t.id, t.target_p95]));
	const vals = xs.flatMap(u => tx.map(t => byVus.get(u).p95[t]).filter(v => typeof v === 'number')).concat(Object.values(targets));
	const W = 760, L = 70, R = 24, T = 14, B = 34, H = 240, top = Math.max(...vals) * 1.15;
	const x = i => L + (W - L - R) * (i / (xs.length - 1));
	const y = v => T + (H - T - B) * (1 - v / top);
	const svg = s('svg', { viewBox: `0 0 ${W} ${H}`, class: 'chart', role: 'img', 'aria-label': 'p95 response time per transaction as the number of users grows; the table of runs below lists the same runs' });
	for (const g of [0, 0.5, 1]) {
		svg.append(s('line', { x1: L, x2: W - R, y1: y(top * g), y2: y(top * g), stroke: '#d6e6df' }));
		svg.append(s('text', { x: L - 6, y: y(top * g) + 4, 'text-anchor': 'end', class: 'ax' }, ms(top * g)));
	}
	xs.forEach((u, i) => svg.append(s('text', { x: x(i), y: H - 12, 'text-anchor': 'middle', class: 'ax' }, `${u} user${u === 1 ? '' : 's'}`)));
	tx.forEach((t, k) => {
		const c = PAL[k % PAL.length];
		if (targets[t]) svg.append(s('line', { x1: L, x2: W - R, y1: y(targets[t]), y2: y(targets[t]), stroke: c, 'stroke-width': 1.5, 'stroke-dasharray': '5 4' }, s('title', {}, `${t} p95 target ${ms(targets[t])}`)));
		const pts = xs.map((u, i) => [i, byVus.get(u).p95[t]]).filter(p => typeof p[1] === 'number');
		svg.append(s('polyline', { fill: 'none', stroke: c, 'stroke-width': 2.5, points: pts.map(([i, v]) => `${x(i)},${y(v)}`).join(' ') }));
		for (const [i, v] of pts) svg.append(s('circle', { cx: x(i), cy: y(v), r: 4, fill: c }, s('title', {}, `${t}: ${ms(v)} at ${xs[i]} users`)));
	});
	const legend = h('p', { class: 'legend' }, tx.map((t, k) => [h('span', { class: 'sw', style: `background:${PAL[k % PAL.length]}` }), `${t} p95 `]), ' Dashed line in the same colour: that transaction\'s p95 target.');
	return [svg, legend];
}

function progression(d) {
	const rows = d.runs.map(r => [r.id, r.profile, String(r.vus), r.outcome, r.verdict ? h('span', { class: `pill ${({ PASS: 'met', FAIL: 'notmet' })[r.verdict] || 'nm'}` }, r.verdict) : '–', pct(r.error_rate), r.start_utc]);
	return section('prog-h', 'Load progression',
		progressionChart(d),
		rows.length ? table(['Run', 'Type', 'Users', 'Outcome', 'Verdict', 'Failed requests', 'Started (UTC)'], rows, [2, 5]) : h('p', { class: 'muted' }, 'No runs yet.'));
}

function insights(d) {
	const hd = d.headline;
	if (!hd) return null;
	return h('div', { class: 'grid2' },
		h('section', { 'aria-labelledby': 'bp-h' }, h('h2', { id: 'bp-h' }, 'Where the system started to struggle'), list(hd.breaking_points, 'callout')),
		h('section', { 'aria-labelledby': 'wf-h' }, h('h2', { id: 'wf-h' }, 'What failed and why'),
			hd.findings.length ? list(hd.findings, 'callout bad') : h('p', { class: 'muted' }, 'Nothing failed at the reported run.')));
}

function recommendations(d) {
	const recs = d.headline?.recommendations || [];
	return recs.length ? section('rec-h', 'Recommended next actions', list(recs, 'callout'), h('p', { class: 'muted' }, 'Fixed rules from tools/clientpack.py applied to the measured figures; no cause is assumed.')) : null;
}

function risks(d) {
	return h('div', {},
		section('oi-h', `Open items for the client (${d.open_items.length})`,
			d.open_items.length ? table(['Question', 'Owner', 'Due'], d.open_items.map(o => [o.question, dash(o.owner), dash(o.due)])) : h('p', { class: 'muted' }, 'No open items.')),
		section('risk-h', 'Risks, assumptions and constraints',
			d.risks.length ? table(['Type', 'Description', 'Impact', 'Owner'], d.risks.map(r => [dash(r.type), dash(r.description), dash(r.impact), dash(r.owner)])) : h('p', { class: 'muted' }, 'None recorded.'),
			d.scope_out.length ? [h('h3', {}, 'Out of scope in this phase'), list(d.scope_out)] : null));
}

function delivery(d) {
	const approvals = d.approvals.map(a => [dash(a.role), dash(a.name), a.decision ? a.decision : h('span', { class: 'pill nm' }, 'Not signed'), dash(a.date)]);
	const pack = d.pack;
	return section('del-h', 'Delivery status and sign-off',
		h('ol', { class: 'stages' }, d.stages.map(st => h('li', { class: st.done ? 'done' : null },
			h('b', {}, `${st.n}. ${st.name}`), h('span', {}, st.done ? 'Done' : 'Not done'), h('span', { class: 'muted' }, ` · ${st.detail}`)))),
		d.next ? h('p', {}, h('b', {}, 'Next step: '), d.next) : h('p', {}, 'All stages are done.'),
		h('h3', {}, 'Sign-off'),
		approvals.length ? table(['Role', 'Name', 'Decision', 'Date'], approvals) : h('p', { class: 'muted' }, 'No approvers listed in the BRD.'),
		h('h3', {}, 'Client deliverables'),
		h('ul', {},
			h('li', {}, 'Client pack: ', pack.folder ? h('code', {}, `${d.project}/${pack.folder}`) : 'not built yet', pack.created_utc ? ` (built ${pack.created_utc}, run ${pack.selected_run})` : ''),
			pack.zip ? h('li', {}, 'Zip: ', h('code', {}, `${d.project}/${pack.zip}`)) : null,
			h('li', {}, 'BRD for client review: ', pack.word_file ? h('code', {}, `${d.project}/${pack.word_file}`) : 'not built yet')),
		h('p', { class: 'muted' }, 'Read the pack cover before sharing it. This dashboard does not send, share or approve anything.'));
}

function limitations(d) {
	const lim = d.headline?.limitations || [];
	return lim.length ? section('lim-h', 'Limitations of these results', h('details', { open: true }, h('summary', {}, `${lim.length} limitation(s)`), list(lim))) : null;
}

function render(d) {
	$('title').textContent = `${dash(d.application)} performance dashboard`;
	$('subtitle').textContent = `${dash(d.client)} · environment ${dash(d.environment.name)} (${dash(d.environment.type)}, ${dash(d.environment.engine)}) · ${dash(d.environment.base_url)}`;
	document.title = `${dash(d.application)} performance dashboard`;
	const main = $('main');
	main.replaceChildren(
		h('p', { class: 'muted' }, h('b', {}, 'Purpose: '), dash(d.purpose)),
		verdictBlock(d), kpis(d), insights(d), requirements(d), transactionBars(d), recommendations(d), progression(d), risks(d), delivery(d), limitations(d));
}

async function getJson(url, opts) {
	const res = await fetch(url, opts);
	const body = await res.json().catch(() => ({}));
	if (!res.ok) throw new Error(body.error || `HTTP ${res.status}`);
	return body;
}

async function loadProjects() {
	const { projects, current } = await getJson('/api/projects');
	const sel = $('project');
	sel.replaceChildren(...projects.map(p => h('option', { value: p, selected: p === current }, p)));
	if (current && !projects.includes(current)) sel.prepend(h('option', { value: current, selected: true }, current));
}

async function loadData() {
	setStatus('Reading project files…');
	try {
		const d = await getJson('/api/data');
		if (d.empty) {
			$('main').replaceChildren(h('p', { class: 'empty' }, 'Pick a project above to see its dashboard.'));
			setStatus('No project selected.');
			return;
		}
		render(d);
		setStatus(`Updated ${new Date().toLocaleTimeString()} from ${d.project}.`);
	} catch (e) {
		setStatus(`Could not load the dashboard: ${e.message}`, true);
	}
}

$('picker').addEventListener('submit', async ev => {
	ev.preventDefault();
	try {
		await getJson('/api/project', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ project: $('project').value }) });
	} catch (e) {
		setStatus(e.message, true);
	}
});
$('refresh').addEventListener('click', loadData);

const events = new EventSource('/events');
events.addEventListener('reload', async () => {
	await loadProjects().catch(() => {});
	await loadData();
});

await loadProjects().catch(e => setStatus(e.message, true));
await loadData();
