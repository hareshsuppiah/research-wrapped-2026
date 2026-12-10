import React, {useEffect, useLayoutEffect, useRef} from 'react';
import {useCurrentFrame, useVideoConfig} from 'remotion';
import {BEAT} from './theme';

/**
 * Grainy, iridescent topographic contour field drawn with a WebGL fragment shader.
 * Fully deterministic per frame, so it renders identically in preview and export.
 */

export type ContourMode = 'full' | 'edges' | 'top' | 'bottom' | 'ring';
export type PaletteName = 'aurora' | 'lilac' | 'lime' | 'sunset' | 'coral';

const hex = (h: string) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);

// Each palette runs from the dark ground out to the bright core of a contour.
const PALETTES: Record<PaletteName, string[]> = {
	aurora: ['#0B0C0A', '#3F5C1B', '#F07B6E', '#9B8CFF', '#6FE8D8', '#E8FFF9'],
	lilac: ['#0C0A14', '#2E2470', '#7A6CFF', '#F08AA8', '#8FE6F2', '#F2F0FF'],
	lime: ['#0B0C0A', '#33501A', '#E0607A', '#8F86FF', '#C2F25A', '#F6FFDC'],
	sunset: ['#0A0A0C', '#3A1F8A', '#6FA8FF', '#A8F0D8', '#8FC24A', '#F7C65A'],
	coral: ['#0B0A0A', '#5A1F2A', '#F07B6E', '#F7C65A', '#9B8CFF', '#FFF1E8'],
};

const MODES: Record<ContourMode, number> = {full: 0, edges: 1, top: 2, bottom: 3, ring: 4};

const VERT = `attribute vec2 a; void main(){ gl_Position = vec4(a, 0.0, 1.0); }`;

const FRAG = `
precision highp float;
uniform vec2 uRes;
uniform float uTime, uSeed, uPulse, uMode, uZoom, uStretch, uGrain, uIntensity;
uniform vec3 c0, c1, c2, c3, c4, c5;

vec3 mod289(vec3 x){ return x - floor(x * (1.0/289.0)) * 289.0; }
vec2 mod289(vec2 x){ return x - floor(x * (1.0/289.0)) * 289.0; }
vec3 permute(vec3 x){ return mod289(((x*34.0)+1.0)*x); }
float snoise(vec2 v){
  const vec4 C = vec4(0.211324865405187, 0.366025403784439, -0.577350269189626, 0.024390243902439);
  vec2 i = floor(v + dot(v, C.yy));
  vec2 x0 = v - i + dot(i, C.xx);
  vec2 i1 = (x0.x > x0.y) ? vec2(1.0, 0.0) : vec2(0.0, 1.0);
  vec4 x12 = x0.xyxy + C.xxzz;
  x12.xy -= i1;
  i = mod289(i);
  vec3 p = permute(permute(i.y + vec3(0.0, i1.y, 1.0)) + i.x + vec3(0.0, i1.x, 1.0));
  vec3 m = max(0.5 - vec3(dot(x0,x0), dot(x12.xy,x12.xy), dot(x12.zw,x12.zw)), 0.0);
  m = m*m; m = m*m;
  vec3 x = 2.0 * fract(p * C.www) - 1.0;
  vec3 h = abs(x) - 0.5;
  vec3 ox = floor(x + 0.5);
  vec3 a0 = x - ox;
  m *= 1.79284291400159 - 0.85373472095314 * (a0*a0 + h*h);
  vec3 g;
  g.x = a0.x * x0.x + h.x * x0.y;
  g.yz = a0.yz * x12.xz + h.yz * x12.yw;
  return 130.0 * dot(m, g);
}
float fbm(vec2 p){
  return 0.78 * snoise(p) + 0.22 * snoise(p * 1.9 + 11.7);
}
vec3 ramp(float h){
  vec3 col = c0;
  col = mix(col, c1, smoothstep(0.12, 0.36, h));
  col = mix(col, c2, smoothstep(0.32, 0.50, h));
  col = mix(col, c3, smoothstep(0.46, 0.64, h));
  col = mix(col, c4, smoothstep(0.60, 0.80, h));
  col = mix(col, c5, smoothstep(0.86, 1.08, h));
  return col;
}
void main(){
  vec2 uv = gl_FragCoord.xy / uRes;
  vec2 p = (gl_FragCoord.xy - 0.5 * uRes) / uRes.x * uZoom;
  p = mat2(0.94, -0.34, 0.34, 0.94) * p;
  p.y *= uStretch;
  float t = uTime;
  vec2 q = vec2(snoise(p * 0.55 + vec2(uSeed, 0.0) + t * 0.09), snoise(p * 0.55 + vec2(0.0, uSeed * 1.7) - t * 0.07));
  float v = 0.5 + 0.5 * fbm(p * 0.85 + 0.75 * q + vec2(0.0, t * 0.05));

  float m = 1.0;
  float dy = abs(uv.y - 0.5) * 2.0;
  if (uMode > 0.5 && uMode < 1.5) m = smoothstep(0.46, 1.0, dy);
  else if (uMode > 1.5 && uMode < 2.5) m = smoothstep(0.58, 1.0, uv.y);
  else if (uMode > 2.5 && uMode < 3.5) m = smoothstep(0.42, 0.0, uv.y);
  else if (uMode > 3.5) {
    float d = length((uv - 0.5) * vec2(1.0, uRes.y / uRes.x));
    m = smoothstep(0.36, 0.90, d);
  }
  float h = (v - 0.5) * 1.5 + 0.47 - (1.0 - m) * 0.8 + m * 0.16 + uPulse * 0.07;
  h = h * uIntensity;

  // Slight channel offset gives the iridescent fringe
  vec3 col = vec3(ramp(h + 0.018).r, ramp(h).g, ramp(h - 0.018).b);
  float g = fract(sin(dot(gl_FragCoord.xy + uGrain, vec2(12.9898, 78.233))) * 43758.5453);
  col += (g - 0.5) * 0.10;
  gl_FragColor = vec4(col, 1.0);
}`;

type GLState = {gl: WebGLRenderingContext; loc: Record<string, WebGLUniformLocation | null>};

/** null when the browser has no WebGL (e.g. Linux without a graphics card and no software renderer). */
const init = (canvas: HTMLCanvasElement): GLState | null => {
	const gl = canvas.getContext('webgl', {preserveDrawingBuffer: true, antialias: false});
	if (!gl) return null;
	const compile = (type: number, src: string) => {
		const s = gl.createShader(type)!;
		gl.shaderSource(s, src);
		gl.compileShader(s);
		if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s) ?? 'shader error');
		return s;
	};
	const prog = gl.createProgram()!;
	gl.attachShader(prog, compile(gl.VERTEX_SHADER, VERT));
	gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, FRAG));
	gl.linkProgram(prog);
	gl.useProgram(prog);
	const buf = gl.createBuffer();
	gl.bindBuffer(gl.ARRAY_BUFFER, buf);
	gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
	const a = gl.getAttribLocation(prog, 'a');
	gl.enableVertexAttribArray(a);
	gl.vertexAttribPointer(a, 2, gl.FLOAT, false, 0, 0);
	const names = ['uRes', 'uTime', 'uSeed', 'uPulse', 'uMode', 'uZoom', 'uStretch', 'uGrain', 'uIntensity', 'c0', 'c1', 'c2', 'c3', 'c4', 'c5'];
	return {gl, loc: Object.fromEntries(names.map((n) => [n, gl.getUniformLocation(prog, n)]))};
};

export const Contours: React.FC<{
	mode?: ContourMode;
	palette?: PaletteName;
	seed?: number;
	speed?: number;
	zoom?: number;
	stretch?: number;
	intensity?: number;
	/** Canvas size in composition pixels; defaults to the full frame. */
	w?: number;
	h?: number;
	style?: React.CSSProperties;
}> = ({mode = 'edges', palette = 'aurora', seed = 1, speed = 1, zoom = 1.0, stretch = 1.6, intensity = 1, w, h, style}) => {
	const frame = useCurrentFrame();
	const {width, height, fps} = useVideoConfig();
	const ref = useRef<HTMLCanvasElement>(null);
	const state = useRef<GLState | null>(null);
	const noGL = useRef(false);
	// Half resolution: the field is soft anyway, and the grain reads as film grain
	const W = Math.round((w ?? width) * 0.5);
	const H = Math.round((h ?? height) * 0.5);

	useLayoutEffect(() => {
		if (!ref.current || noGL.current) return;
		if (!state.current) state.current = init(ref.current);
		if (!state.current) {
			// No WebGL: a still gradient in the same colours, so the video renders anyway
			noGL.current = true;
			const c = PALETTES[palette];
			ref.current.style.background = `linear-gradient(160deg, ${c.join(', ')})`;
			ref.current.style.opacity = '0.55';
			return;
		}
		const {gl, loc} = state.current;
		gl.viewport(0, 0, W, H);
		gl.uniform2f(loc.uRes, W, H);
		gl.uniform1f(loc.uTime, (frame / fps) * speed);
		gl.uniform1f(loc.uSeed, seed * 3.17);
		gl.uniform1f(loc.uPulse, Math.exp(-((frame % BEAT) / BEAT) * 5));
		gl.uniform1f(loc.uMode, MODES[mode]);
		gl.uniform1f(loc.uZoom, zoom);
		gl.uniform1f(loc.uStretch, stretch);
		gl.uniform1f(loc.uGrain, frame % 97);
		gl.uniform1f(loc.uIntensity, intensity);
		PALETTES[palette].forEach((c, i) => gl.uniform3fv(loc[`c${i}`], hex(c)));
		gl.drawArrays(gl.TRIANGLES, 0, 3);
	}, [frame, fps, W, H, mode, palette, seed, speed, zoom, stretch, intensity]);

	useEffect(
		() => () => {
			state.current?.gl.getExtension('WEBGL_lose_context')?.loseContext();
			state.current = null;
		},
		[],
	);

	return (
		<canvas
			ref={ref}
			width={W}
			height={H}
			style={{position: 'absolute', inset: 0, width: '100%', height: '100%', ...style}}
		/>
	);
};

export const paletteColors = (p: PaletteName) => PALETTES[p];
