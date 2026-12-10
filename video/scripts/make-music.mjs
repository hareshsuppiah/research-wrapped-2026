// Writes the video's soundtrack: an original 120 BPM synth track made from scratch by this
// script, so there's no one to license it from and no attribution to give. It runs before
// every render and takes a second or two. Output (both git-ignored):
//   public/built-in-music.wav  the track, 88 s; the video fades it out at its own length
//   public/whoosh.wav          a soft swish played as each card changes
// To use your own track instead, save it as public/music.mp3 (or .m4a, .wav).
//
// 120 BPM at 30 fps is 15 frames a beat. Every card and crossfade in the video is a
// multiple of 15 frames, so cards change on a beat. Chords: Am F C G, one bar each.

import {mkdirSync, writeFileSync} from 'node:fs';

const SR = 44100;
const BEAT = 0.5; // seconds
const BAR = 4 * BEAT;
const BARS = 44;
const N = Math.ceil(BARS * BAR * SR);

let seed = 7;
const rand = () => ((seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 2 ** 32) * 2 - 1;
const hz = (midi) => 440 * 2 ** ((midi - 69) / 12);
const at = (sec) => Math.round(sec * SR);
/** 1, falling to 0 over the last few ms of a sound, so cut-off tails don't click. */
const end = (i, len) => Math.min(1, (len - i) / 400);

// ---------- building blocks ----------

/** RBJ biquad; set() can be called while running to sweep the cutoff. */
class Biquad {
	constructor(type, f, q = 0.707) {
		this.type = type;
		this.x1 = this.x2 = this.y1 = this.y2 = 0;
		this.set(f, q);
	}
	set(f, q = this.q) {
		this.q = q;
		const w = (2 * Math.PI * Math.min(f, SR * 0.45)) / SR;
		const cos = Math.cos(w);
		const alpha = Math.sin(w) / (2 * q);
		const a0 = 1 + alpha;
		let b0, b1, b2;
		if (this.type === 'lp') [b0, b1, b2] = [(1 - cos) / 2, 1 - cos, (1 - cos) / 2];
		else if (this.type === 'hp') [b0, b1, b2] = [(1 + cos) / 2, -(1 + cos), (1 + cos) / 2];
		else [b0, b1, b2] = [alpha, 0, -alpha]; // band-pass, 0 dB peak
		this.b0 = b0 / a0;
		this.b1 = b1 / a0;
		this.b2 = b2 / a0;
		this.a1 = (-2 * cos) / a0;
		this.a2 = (1 - alpha) / a0;
	}
	run(x) {
		const y = this.b0 * x + this.b1 * this.x1 + this.b2 * this.x2 - this.a1 * this.y1 - this.a2 * this.y2;
		this.x2 = this.x1;
		this.x1 = x;
		this.y2 = this.y1;
		this.y1 = y;
		return y;
	}
}

/** Band-limited sawtooth (PolyBLEP), so high notes don't fizz. */
class Saw {
	constructor(f) {
		this.phase = (rand() + 1) / 2;
		this.dt = f / SR;
	}
	next() {
		const {dt} = this;
		let t = this.phase;
		let v = 2 * t - 1;
		if (t < dt) {
			t /= dt;
			v -= t + t - t * t - 1;
		} else if (t > 1 - dt) {
			t = (t - 1) / dt;
			v -= t * t + t + t + 1;
		}
		this.phase += dt;
		if (this.phase >= 1) this.phase -= 1;
		return v;
	}
}

const stereo = () => [new Float32Array(N), new Float32Array(N)];

/** Run a buffer through a filter whose cutoff follows cutoff(seconds). */
function sweep(buf, type, cutoff, q) {
	const f = new Biquad(type, cutoff(0), q);
	for (let i = 0; i < N; i++) {
		if (i % 64 === 0) f.set(cutoff(i / SR));
		buf[i] = f.run(buf[i]);
	}
}

/** Exponential glide from a to b between seconds t0 and t1, flat outside. */
const glide = (t, t0, t1, a, b) => (t <= t0 ? a : t >= t1 ? b : a * (b / a) ** ((t - t0) / (t1 - t0)));

// ---------- the arrangement ----------

// Am, F, C, G. Pad voicings move by step; the arp and lead use the same chord tones.
const CHORDS = [
	{bass: 45, pad: [57, 60, 64, 69], arp: [69, 72, 76, 81, 84]},
	{bass: 41, pad: [57, 60, 65, 69], arp: [69, 72, 77, 81, 84]},
	{bass: 48, pad: [55, 60, 64, 67], arp: [67, 72, 76, 79, 84]},
	{bass: 43, pad: [55, 59, 62, 67], arp: [67, 71, 74, 79, 83]},
];
const chord = (bar) => CHORDS[bar % 4];

// Which parts play in each bar. Drops at bars 16 and 36 (32 s and 72 s).
function parts(bar) {
	if (bar < 2) return {pad: 1, arp: 0.8, hat: 1};
	if (bar < 8) return {pad: 1, arp: 1, hat: 1, kick: 1, bass: 1};
	if (bar < 16) return {pad: 1, arp: 1, hat: 1, hat16: 1, kick: 1, bass: 1, clap: 1, riser: bar === 15};
	if (bar < 32) return {pad: 1, arp: 1, hat: 1, hat16: 1, kick: 1, bass: 1, clap: 1, lead: 1, impact: bar === 16};
	if (bar < 36) return {pad: 1, arp: 1, lead: 0.7, hat: bar >= 34 ? 1 : 0, riser: bar === 35};
	return {pad: 1, arp: 1, hat: 1, hat16: 1, kick: 1, bass: 1, clap: 1, lead: 1, impact: bar === 36};
}

// Lead hook over four bars: [eighth-note step, midi note, length in eighths]
const HOOK = [
	[[0, 76, 2], [2, 76, 1], [3, 74, 1], [4, 72, 2], [6, 69, 2]],
	[[0, 72, 2], [2, 72, 1], [3, 74, 1], [4, 77, 3], [7, 76, 1]],
	[[0, 79, 2], [2, 76, 2], [4, 74, 1], [5, 72, 3]],
	[[0, 74, 3], [3, 71, 1], [4, 74, 4]],
];

const [padL, padR] = stereo();
const [arpL, arpR] = stereo();
const bass = new Float32Array(N);
const [drumL, drumR] = stereo();
const [leadL, leadR] = stereo();
const [fxL, fxR] = stereo();
const duck = new Float32Array(N).fill(1); // sidechain: the kick pushes the pad, bass and arp down

function add(bufL, bufR, start, i, v, pan = 0) {
	const j = start + i;
	if (j < 0 || j >= N) return;
	bufL[j] += v * Math.min(1, 1 - pan);
	bufR[j] += v * Math.min(1, 1 + pan);
}

function padChord(bar, level) {
	const start = at(bar * BAR);
	const len = at(BAR + 0.6);
	for (const note of chord(bar).pad) {
		const oscs = [-9, 0, 9].map((cents) => new Saw(hz(note + cents / 100)));
		for (let i = 0; i < len; i++) {
			const t = i / SR;
			const env = Math.min(1, t / 0.12) * (t > BAR ? Math.exp(-(t - BAR) / 0.18) : 1);
			const [a, b, c] = oscs.map((o) => o.next());
			const v = env * end(i, len) * level * 0.06;
			add(padL, padR, start, i, v * (a + 0.7 * b), -0.3);
			add(padL, padR, start, i, v * c, 0.6);
		}
	}
}

function arpBar(bar, level) {
	const tones = chord(bar).arp;
	const order = [0, 1, 2, 3, 4, 3, 2, 1, 0, 2, 1, 3, 2, 4, 3, 1];
	for (let s = 0; s < 16; s++) {
		const start = at(bar * BAR + s * BEAT / 4);
		const f = hz(tones[order[s]]);
		const a = new Saw(f);
		const b = new Saw(f * 1.004);
		const accent = s % 4 === 0 ? 1 : 0.75;
		const len = at(0.3);
		for (let i = 0; i < len; i++) {
			const env = Math.exp(-(i / SR) / 0.07) * Math.min(1, i / 40) * end(i, len);
			add(arpL, arpR, start, i, env * level * accent * 0.12 * (a.next() + b.next()), s % 2 ? 0.35 : -0.35);
		}
	}
}

function bassBar(bar) {
	const f = hz(chord(bar).bass);
	for (let e = 0; e < 8; e++) {
		if (e % 2 === 0) continue; // house-style: bass on the off-beats, between kicks
		const start = at(bar * BAR + (e * BEAT) / 2);
		const note = e === 7 ? f * 2 : f;
		const saw = new Saw(note);
		let ph = 0;
		const len = at(0.22);
		for (let i = 0; i < len; i++) {
			const env = Math.min(1, i / 200) * Math.min(1, (len - i) / 600);
			ph += (2 * Math.PI * note) / SR;
			bass[start + i] += env * (0.3 * saw.next() + 0.3 * Math.sin(ph));
		}
	}
}

function kick(sec) {
	const start = at(sec);
	let ph = 0;
	const len = at(0.42);
	for (let i = 0; i < len; i++) {
		const t = i / SR;
		ph += (2 * Math.PI * (55 + 150 * Math.exp(-t / 0.025))) / SR;
		const click = i < 180 ? rand() * 0.3 * (1 - i / 180) : 0;
		add(drumL, drumR, start, i, (Math.sin(ph) * Math.exp(-t / 0.11) * end(i, len) + click) * 0.5);
		const pump = 0.45 * (t < 0.006 ? t / 0.006 : Math.exp(-(t - 0.006) / 0.11));
		if (start + i < N) duck[start + i] = Math.min(duck[start + i], 1 - pump);
	}
}

function clap(sec) {
	const start = at(sec);
	const bp = new Biquad('bp', 1300, 1.1);
	const len = at(0.3);
	for (let i = 0; i < len; i++) {
		const t = i / SR;
		const burst = [0, 0.011, 0.022].reduce((a, o) => a + (t >= o ? Math.exp(-(t - o) / 0.005) : 0), 0);
		const env = Math.min(1, burst) * 0.7 + Math.exp(-t / 0.08) * 0.5;
		const v = bp.run(rand()) * env * end(i, len) * 0.9;
		add(drumL, drumR, start, i, v, 0.1);
		add(fxL, fxR, start, i, v * 0.35); // a little room
	}
}

function hat(sec, level, open = false, pan = 0.25) {
	const start = at(sec);
	const hp = new Biquad('hp', 7500, 0.8);
	const decay = open ? 0.12 : 0.03;
	const len = at(decay * 5);
	for (let i = 0; i < len; i++) {
		add(drumL, drumR, start, i, hp.run(rand()) * Math.exp(-(i / SR) / decay) * end(i, len) * level, pan);
	}
}

function lead(bar, level) {
	for (const [step, note, eighths] of HOOK[bar % 4]) {
		const start = at(bar * BAR + (step * BEAT) / 2);
		const f = hz(note);
		const a = new Saw(f);
		const b = new Saw(f * 1.006);
		const lp = new Biquad('lp', 2600, 0.9);
		const dur = (eighths * BEAT) / 2;
		const len = at(dur + 0.3);
		for (let i = 0; i < len; i++) {
			const t = i / SR;
			const vib = t > 0.15 ? 1 + 0.004 * Math.sin(2 * Math.PI * 5.2 * t) : 1;
			a.dt = (f * vib) / SR;
			b.dt = (f * 1.006 * vib) / SR;
			const env = Math.min(1, t / 0.012) * (t > dur ? Math.exp(-(t - dur) / 0.05) : 1);
			const v = lp.run(a.next() + b.next()) * env * end(i, len) * level * 0.09;
			add(leadL, leadR, start, i, v, 0.05);
		}
	}
}

function riser(bar) {
	const start = at(bar * BAR);
	const len = at(BAR);
	const bp = new Biquad('bp', 400, 1.5);
	for (let i = 0; i < len; i++) {
		const p = i / len;
		if (i % 64 === 0) bp.set(400 * 15 ** p);
		add(fxL, fxR, start, i, bp.run(rand()) * p * p * end(i, len) * 0.35, Math.sin(p * 9) * 0.5);
	}
}

function impact(bar) {
	const start = at(bar * BAR);
	const hp = new Biquad('hp', 3500, 0.7);
	let ph = 0;
	const len = at(2.4);
	for (let i = 0; i < len; i++) {
		const t = i / SR;
		ph += (2 * Math.PI * (38 + 40 * Math.exp(-t / 0.08))) / SR;
		const boom = Math.sin(ph) * Math.exp(-t / 0.35) * 0.3;
		const crash = hp.run(rand()) * Math.exp(-t / 0.6) * 0.16;
		add(drumL, drumR, start, i, boom * end(i, len));
		add(fxL, fxR, start, i, crash * end(i, len));
	}
}

for (let bar = 0; bar < BARS; bar++) {
	const p = parts(bar);
	if (p.pad) padChord(bar, p.pad);
	if (p.arp) arpBar(bar, p.arp);
	if (p.bass) bassBar(bar);
	if (p.lead) lead(bar, p.lead);
	if (p.riser) riser(bar);
	if (p.impact) impact(bar);
	for (let beat = 0; beat < 4; beat++) {
		const sec = bar * BAR + beat * BEAT;
		if (p.kick) kick(sec);
		if (p.clap && beat % 2 === 1) clap(sec);
		if (p.hat) hat(sec + BEAT / 2, 0.16, beat === 3 && bar % 2 === 1);
		if (p.hat16) {
			hat(sec + BEAT / 4, 0.05, false, -0.3);
			hat(sec + (3 * BEAT) / 4, 0.06, false, -0.3);
		}
	}
}

// ---------- tone and space ----------

// The pad and arp open up through the intro, close for the breakdown and open into each drop.
const padCut = (t) => (t < 32 ? glide(t, 0, 16, 500, 2400) : t < 64 ? 2400 : t < 72 ? glide(t, 64, 72, 900, 2600) : 2600);
const arpCut = (t) => (t < 64 ? glide(t, 0, 16, 700, 4200) : t < 72 ? glide(t, 64, 72, 1200, 4500) : 4500);
for (const buf of [padL, padR]) sweep(buf, 'lp', padCut, 0.9);
for (const buf of [arpL, arpR]) sweep(buf, 'lp', arpCut, 1.4);
sweep(bass, 'lp', () => 900, 1.1);

// Ping-pong echo on the arp and lead, a dotted eighth apart
function echo(inL, inR, outL, outR, mix, feedback) {
	const d = at(0.375);
	const eL = new Float32Array(N);
	const eR = new Float32Array(N);
	for (let i = 0; i < N; i++) {
		const fromL = i >= d ? eL[i - d] : 0;
		const fromR = i >= d ? eR[i - d] : 0;
		eL[i] = (inR[i] + inL[i]) * 0.5 + fromR * feedback;
		eR[i] = fromL * feedback;
		outL[i] += eL[i] * mix;
		outR[i] += eR[i] * mix;
	}
}
echo(arpL, arpR, fxL, fxR, 0.22, 0.38);
echo(leadL, leadR, fxL, fxR, 0.25, 0.35);

// Freeverb-style hall for the pad, lead, echoes and claps
function reverb(inL, inR, size = 0.86, damp = 0.35) {
	const combs = [1116, 1188, 1277, 1356, 1422, 1491, 1557, 1617];
	const alls = [556, 441, 341, 225];
	const out = [];
	for (const spread of [0, 23]) {
		const cs = combs.map((n) => ({buf: new Float32Array(n + spread), i: 0, store: 0}));
		const as = alls.map((n) => ({buf: new Float32Array(n + spread), i: 0}));
		const y = new Float32Array(N);
		const fb = size * 0.28 + 0.7;
		for (let s = 0; s < N; s++) {
			const x = (inL[s] + inR[s]) * 0.015;
			let acc = 0;
			for (const c of cs) {
				const o = c.buf[c.i];
				c.store = o * (1 - damp) + c.store * damp;
				c.buf[c.i] = x + c.store * fb;
				if (++c.i >= c.buf.length) c.i = 0;
				acc += o;
			}
			for (const a of as) {
				const o = a.buf[a.i];
				a.buf[a.i] = acc + o * 0.5;
				if (++a.i >= a.buf.length) a.i = 0;
				acc = o - acc;
			}
			y[s] = acc;
		}
		out.push(y);
	}
	return out;
}
const [sendL, sendR] = stereo();
for (let i = 0; i < N; i++) {
	sendL[i] = padL[i] * 0.9 + leadL[i] * 0.6 + fxL[i] * 0.5 + arpL[i] * 0.3;
	sendR[i] = padR[i] * 0.9 + leadR[i] * 0.6 + fxR[i] * 0.5 + arpR[i] * 0.3;
}
const [revL, revR] = reverb(sendL, sendR);

// ---------- mix and master ----------

const outL = new Float32Array(N);
const outR = new Float32Array(N);
const hpL = new Biquad('hp', 28);
const hpR = new Biquad('hp', 28);
for (let i = 0; i < N; i++) {
	const g = duck[i];
	outL[i] = hpL.run(drumL[i] + g * (padL[i] + arpL[i] + bass[i]) + leadL[i] + fxL[i] + revL[i] * 0.55);
	outR[i] = hpR.run(drumR[i] + g * (padR[i] + arpR[i] + bass[i]) + leadR[i] + fxR[i] + revR[i] * 0.55);
}
// Gentle limiting, then peaks at -1 dBFS
let peak = 0;
for (const buf of [outL, outR]) {
	for (let i = 0; i < N; i++) {
		buf[i] = Math.tanh(buf[i]);
		peak = Math.max(peak, Math.abs(buf[i]));
	}
}
// About -14 LUFS, the level Instagram, TikTok and YouTube play at (peaks near -3.5 dBFS)
if (!(peak > 0) || !Number.isFinite(peak)) throw new Error('make-music: the mix came out silent or broken');
const gain = (0.89 / peak) * 0.74;

function wav(chans) {
	const frames = chans[0].length;
	const bytes = Buffer.alloc(44 + frames * chans.length * 2);
	bytes.write('RIFF', 0);
	bytes.writeUInt32LE(36 + frames * chans.length * 2, 4);
	bytes.write('WAVEfmt ', 8);
	bytes.writeUInt32LE(16, 16);
	bytes.writeUInt16LE(1, 20);
	bytes.writeUInt16LE(chans.length, 22);
	bytes.writeUInt32LE(SR, 24);
	bytes.writeUInt32LE(SR * chans.length * 2, 28);
	bytes.writeUInt16LE(chans.length * 2, 32);
	bytes.writeUInt16LE(16, 34);
	bytes.write('data', 36);
	bytes.writeUInt32LE(frames * chans.length * 2, 40);
	let o = 44;
	for (let i = 0; i < frames; i++) {
		for (const c of chans) {
			bytes.writeInt16LE(Math.round(Math.max(-1, Math.min(1, c[i])) * 32767), o);
			o += 2;
		}
	}
	return bytes;
}

// The swish for card changes: filtered noise that swells and peaks at 0.5 s (one beat),
// so placed at a card's first frame it peaks as the next card's text arrives.
function whoosh() {
	const len = at(0.8);
	const l = new Float32Array(len);
	const r = new Float32Array(len);
	const bp = new Biquad('bp', 300, 1.2);
	for (let i = 0; i < len; i++) {
		const t = i / SR;
		if (i % 32 === 0) bp.set(t < 0.5 ? glide(t, 0, 0.5, 300, 3200) : glide(t, 0.5, 0.8, 3200, 1500));
		const env = t < 0.5 ? (t / 0.5) ** 2.5 : Math.exp(-(t - 0.5) / 0.06);
		const v = bp.run(rand()) * env * 0.9;
		const pan = Math.min(1, t / 0.5) * 1.2 - 0.6;
		l[i] = v * Math.min(1, 1 - pan);
		r[i] = v * Math.min(1, 1 + pan);
	}
	return [l, r];
}

const dir = new URL('../public/', import.meta.url);
mkdirSync(dir, {recursive: true});
writeFileSync(new URL('built-in-music.wav', dir), wav([outL, outR].map((c) => c.map((v) => v * gain))));
writeFileSync(new URL('whoosh.wav', dir), wav(whoosh()));
