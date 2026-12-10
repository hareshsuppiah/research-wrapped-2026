// Takes a picture of your top paper's web page (the page its DOI link opens) for the top-paper
// card, and saves it as public/top-paper-<OpenAlex ID>.png. If the publisher's page doesn't work,
// it tries the open copies OpenAlex lists, such as arXiv or a university repository. It uses the copy of Chrome that
// Remotion already downloads to draw the video, with a new empty profile each time, so none of
// your own browser's cookies or sign-ins are used.
//
// If the page doesn't open, isn't the paper's page, or the publisher asks to check you're human,
// there's no picture and the card shows its plain cover. The video never waits on this.
// Set page_picture = false under [privacy] in config.toml to skip it.
//
// To try one page:  node scripts/page-picture.mjs <DOI or web address> <picture.png> "paper title"
// (this exits with an error if there's no picture, so the tests can use it)

import {spawn} from 'node:child_process';
import {existsSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {ensureBrowser} from '@remotion/renderer';

const SIZE = 900; // the page is drawn in a 900 × 900 window, at twice the pixels for a sharp picture
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

/** Talks to Chrome over a pipe with the DevTools protocol, so no extra packages are needed. */
function launch(exe) {
	const profile = mkdtempSync(join(tmpdir(), 'research-wrapped-page-'));
	const proc = spawn(
		exe,
		[
			'--headless',
			'--remote-debugging-pipe',
			`--user-data-dir=${profile}`,
			'--no-first-run',
			'--no-default-browser-check',
			'--disable-extensions',
			'--disable-sync',
			'--disable-background-networking',
			'--disable-component-update',
			'--hide-scrollbars',
			'--mute-audio',
			'--lang=en-US',
			// Linux machines often can't start Chrome's sandbox (Remotion turns it off everywhere).
			// Mac and Windows keep it, since these are publishers' pages.
			...(process.platform === 'linux' ? ['--no-sandbox', '--disable-dev-shm-usage'] : []),
			'about:blank',
		],
		{stdio: ['ignore', 'ignore', 'ignore', 'pipe', 'pipe']},
	);
	const pending = new Map();
	const handlers = new Set();
	let next = 0;
	let chunks = [];
	proc.stdio[4].on('data', (chunk) => {
		let start = 0;
		for (let i = chunk.indexOf(0); i !== -1; i = chunk.indexOf(0, start)) {
			chunks.push(chunk.subarray(start, i));
			const msg = JSON.parse(Buffer.concat(chunks).toString('utf8'));
			chunks = [];
			start = i + 1;
			if (msg.id && pending.has(msg.id)) {
				const {resolve, reject} = pending.get(msg.id);
				pending.delete(msg.id);
				if (msg.error) reject(new Error(msg.error.message));
				else resolve(msg.result);
			} else if (msg.method) {
				for (const h of handlers) h(msg);
			}
		}
		if (start < chunk.length) chunks.push(chunk.subarray(start));
	});
	proc.on('error', () => {}); // e.g. the browser file is missing: the calls below then fail
	proc.stdio[3].on('error', () => {});
	proc.stdio[4].on('error', () => {});
	const send = (method, params = {}, sessionId) =>
		new Promise((resolve, reject) => {
			const id = ++next;
			pending.set(id, {resolve, reject});
			proc.stdio[3].write(JSON.stringify({id, method, params, ...(sessionId ? {sessionId} : {})}) + '\0');
		});
	const close = async () => {
		await Promise.race([send('Browser.close').catch(() => {}), sleep(3000)]);
		proc.kill();
		await sleep(300);
		try {
			rmSync(profile, {recursive: true, force: true, maxRetries: 3});
		} catch {
			// Windows can hold a file for a moment; it's only a temporary folder
		}
	};
	proc.on('close', () => {
		for (const {reject} of pending.values()) reject(new Error('Chrome closed'));
		pending.clear();
	});
	return {send, handlers, close};
}

const words = (s) =>
	(s || '')
		.normalize('NFKD')
		.toLowerCase()
		.replace(/<[^>]+>/g, ' ')
		.match(/[\p{L}\p{N}]+/gu) ?? [];

/** Runs in the page: hides cookie banners, ads and any "access provided by <your library>" line. */
function tidyPage(titleWords) {
	const hide = (el) => el?.style.setProperty('display', 'none', 'important');
	const say = (el) => (el.textContent || '').replace(/\s+/g, ' ').trim();
	// Every element, including those inside components (cookie banners often live there)
	const all = [];
	const walk = (root) => {
		for (const el of root.querySelectorAll('*')) {
			all.push(el);
			if (el.shadowRoot) walk(el.shadowRoot);
		}
	};
	walk(document.body ?? document);
	const pick = (selector) => all.filter((el) => el.matches(selector));
	// Click a cookie button if there is one ("Reject" first, so nothing more is stored)
	const BUTTON = /^(reject( all| optional| non-essential)?( cookies)?|decline( all)?|only (necessary|essential)( cookies)?|accept( all)?( cookies)?|allow all( cookies)?|i accept|i agree|agree|got it|ok)$/i;
	const buttons = pick('button, [role=button], input[type=button]').filter(
		(b) => BUTTON.test(say(b) || b.value || '') && b.getBoundingClientRect().width > 0,
	);
	(buttons.find((b) => /reject|decline|only/i.test(say(b))) ?? buttons[0])?.click();
	// Ads
	pick(
		'iframe, ins.adsbygoogle, [id^="google_ads"], [id^="div-gpt-ad"], .c-ad, [class*="advert" i], [id*="advert" i], [class*="adsbox" i], [aria-label*="advertisement" i]',
	).forEach(hide);
	for (const el of all) {
		if (el.children.length === 0 && /^advertisement$/i.test(say(el))) {
			let box = el;
			while (box.parentElement && box.parentElement !== document.body && /^advertisement$/i.test(say(box.parentElement))) box = box.parentElement;
			hide(box);
		}
	}
	// Anything fixed that covers the page, sits low down (cookie bars) or mentions cookies
	for (const el of all) {
		const {position} = getComputedStyle(el);
		if (position !== 'fixed' && position !== 'sticky') continue;
		const r = el.getBoundingClientRect();
		if (r.width * r.height > 0.25 * innerWidth * innerHeight || r.top > innerHeight * 0.4 || /cookie|consent|gdpr/i.test(say(el))) hide(el);
	}
	// Some banners hide inside closed components, so also look at what sits on top of the lower page
	for (let y = innerHeight * 0.45; y < innerHeight; y += innerHeight * 0.1) {
		for (let x = innerWidth * 0.05; x < innerWidth; x += innerWidth * 0.15) {
			for (let el = document.elementFromPoint(x, y); el && el !== document.body && el !== document.documentElement; el = el.parentElement) {
				if (getComputedStyle(el).position === 'fixed') {
					hide(el);
					break;
				}
			}
		}
	}
	document.documentElement.style.setProperty('overflow', 'auto', 'important');
	document.body.style.setProperty('overflow', 'auto', 'important');
	// Your library or institution's name stays private
	const ACCESS =
		/(access|subscription) (is )?(provided|brought to you|paid for) by|brought to you by|provided by .{0,80}(librar|universit|institut|college|hospital)|access (via|through) (your )?(institution|library)|institutional (access|login|sign ?in)|(logged|signed) in (as|via|through)/i;
	const matches = all.filter((el) => !/^(SCRIPT|STYLE|NOSCRIPT)$/.test(el.tagName) && ACCESS.test(say(el)));
	for (const el of matches) {
		if (![...el.children].some((c) => ACCESS.test(say(c)))) el.style.setProperty('visibility', 'hidden', 'important');
	}
	// Is this the paper's page? Its title should be on it.
	const norm = (s) => (s || '').normalize('NFKD').toLowerCase().match(/[\p{L}\p{N}]+/gu) ?? [];
	const text = new Set(norm(document.body?.innerText));
	const found = titleWords.filter((w) => text.has(w)).length;
	const joined = norm(document.body?.innerText).join('');
	const isPaper = titleWords.length >= 3 ? found / titleWords.length >= 0.7 : joined.includes(titleWords.join(''));
	// Bring the title into view if a big header pushes it down
	let heading = null;
	for (const h of document.querySelectorAll('h1, h2, [class*="title" i]')) {
		const hw = new Set(norm(h.innerText));
		if (hw.size && titleWords.filter((w) => hw.has(w)).length / titleWords.length >= 0.6) {
			heading = h;
			break;
		}
	}
	const top = heading ? heading.getBoundingClientRect().top + scrollY : 0;
	scrollTo(0, top > innerHeight * 0.5 ? top - 160 : 0);
	return {isPaper, url: location.href, title: document.title, type: document.contentType, start: (document.body?.innerText || '').slice(0, 3000)};
}

const BLOCKED = /just a moment|attention required|verify (that )?you are (a )?human|are you a robot|captcha|access denied|unusual traffic|security verification|request blocked|enable javascript and cookies/i;

/** Opens `url` in Chrome and saves a picture. Returns {ok: true, url} or {ok: false, reason}. */
async function takePicture(exe, url, title, out, ms = 60000) {
	const chrome = launch(exe);
	try {
		const work = shoot(chrome, url, title, out);
		work.catch(() => {}); // if time runs out first, its later error doesn't matter
		return await Promise.race([work, sleep(ms).then(() => ({ok: false, reason: `the page took more than ${ms / 1000} seconds`}))]);
	} finally {
		await chrome.close();
	}
}

async function shoot(chrome, url, title, out) {
	const {targetId} = await chrome.send('Target.createTarget', {url: 'about:blank'});
	const {sessionId} = await chrome.send('Target.attachToTarget', {targetId, flatten: true});
	const page = (method, params) => chrome.send(method, params, sessionId);
	let loaded = false;
	const status = new Map();
	chrome.handlers.add((m) => {
		if (m.sessionId !== sessionId) return;
		if (m.method === 'Page.loadEventFired') loaded = true;
		if (m.method === 'Network.responseReceived' && m.params.type === 'Document') status.set(m.params.frameId, m.params.response.status);
	});
	await page('Page.enable');
	await page('Network.enable');
	await page('Emulation.setDeviceMetricsOverride', {width: SIZE, height: SIZE, deviceScaleFactor: 2, mobile: false});
	const nav = await page('Page.navigate', {url});
	if (nav.errorText) return {ok: false, reason: `the page didn't open (${nav.errorText})`};
	for (let t = 0; t < 25000 && !loaded; t += 250) await sleep(250);
	await sleep(3000); // let fonts, images and cookie banners arrive
	const code = status.get(nav.frameId);
	const run = async () => {
		const {result, exceptionDetails} = await page('Runtime.evaluate', {
			expression: `(${tidyPage})(${JSON.stringify(words(title).filter((w) => w.length > 2))})`,
			returnByValue: true,
		});
		if (exceptionDetails) throw new Error(exceptionDetails.exception?.description || 'page script failed');
		return result.value;
	};
	let info = await run();
	await sleep(1500); // a clicked cookie button can take a moment to close its banner
	info = await run();
	if (BLOCKED.test(`${info.title} ${info.start}`) && !info.isPaper) return {ok: false, reason: 'the publisher asked to check for a human'};
	if (code >= 400) return {ok: false, reason: `the publisher's site answered ${code}`};
	if (!/html/.test(info.type)) return {ok: false, reason: `the link opens a ${info.type} file, not a web page`};
	if (!info.isPaper) return {ok: false, reason: "the page that opened doesn't show the paper's title"};
	await sleep(500);
	const shot = await page('Page.captureScreenshot', {format: 'png'});
	writeFileSync(out, Buffer.from(shot.data, 'base64'));
	return {ok: true, url: info.url};
}

/** The installed Remotion's Chrome (downloaded once, the same one that draws the video). */
async function browser() {
	const status = await ensureBrowser({logLevel: 'warn'});
	if (!('path' in status)) throw new Error(`no browser (${status.type})`);
	return status.path;
}

const doiLink = (doi) => 'https://doi.org/' + doi.split('/').map(encodeURIComponent).join('/');

/** Open copies of the paper that OpenAlex knows about, such as arXiv or a university repository. */
async function openCopies(id) {
	try {
		const r = await fetch(`https://api.openalex.org/works/${id}?select=locations`, {
			headers: {'User-Agent': 'research-wrapped/0.1'},
			signal: AbortSignal.timeout(15000),
		});
		const pages = ((await r.json()).locations ?? [])
			.filter((l) => l.is_oa && l.landing_page_url)
			.map((l) => l.landing_page_url.replace(/^http:/, 'https:'))
			// PubMed Central's old addresses ask for a human check; its new ones open
			.map((u) => u.replace(/^https:\/\/www\.ncbi\.nlm\.nih\.gov\/pmc\/articles\/(?:PMC)?(\d+).*$/i, 'https://pmc.ncbi.nlm.nih.gov/articles/PMC$1/'))
			.filter((u) => !/doi\.org\//i.test(u) && !/\.pdf($|\?)|\/pdf\b|\/download\b|bitstreams/i.test(u));
		// Europe PMC asks for a human check, so try it last
		const late = (u) => /europepmc\.org/.test(u);
		return [...new Set([...pages.filter((u) => !late(u)), ...pages.filter(late)])];
	} catch {
		return [];
	}
}

async function main() {
	const [target, out, title] = process.argv.slice(2);
	if (target) {
		const url = /^(https?|data|file):/.test(target) ? target : doiLink(target);
		let result;
		try {
			result = await takePicture(await browser(), url, title || '', out || 'page.png');
		} catch (e) {
			result = {ok: false, reason: e.message};
		}
		console.log(JSON.stringify(result));
		process.exit(result.ok ? 0 : 1);
	}
	const publicDir = new URL('../public/', import.meta.url);
	const data = JSON.parse(readFileSync(new URL('../src/data/wrapped.json', import.meta.url), 'utf8'));
	const p = data.topPaper;
	const name = p?.id && data.pagePicture !== false ? `top-paper-${p.id}.png` : null;
	// Pictures of earlier top papers aren't needed any more
	for (const f of readdirSync(publicDir)) {
		if (/^top-paper-.*\.png$/.test(f) && f !== name) rmSync(new URL(f, publicDir));
	}
	if (!name || existsSync(new URL(name, publicDir))) process.exit(0);
	console.log("Taking a picture of your top paper's web page...");
	let result = {ok: false, reason: 'it has no DOI or open copy to open'};
	try {
		const exe = await browser();
		const out = fileURLToPath(new URL(name, publicDir));
		if (p.doi) result = await takePicture(exe, doiLink(p.doi), p.title, out);
		if (!result.ok) {
			for (const url of (await openCopies(p.id)).slice(0, 3)) {
				result = await takePicture(exe, url, p.title, out);
				if (result.ok) break;
			}
		}
	} catch (e) {
		result = {ok: false, reason: e.message};
	}
	console.log(result.ok ? `Saved it (${new URL(result.url).host}).` : `No picture, so the card shows a plain cover: ${result.reason}.`);
	process.exit(0);
}

main();
