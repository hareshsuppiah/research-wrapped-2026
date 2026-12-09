import React, {CSSProperties} from 'react';
import {AbsoluteFill, Easing, interpolate, spring, useCurrentFrame} from 'remotion';
import {C, body} from './theme';

export const HALO = '0 0 28px rgba(11,12,10,0.85), 0 0 6px rgba(11,12,10,0.6)';

export const easeOut = Easing.bezier(0.16, 1, 0.3, 1);
export const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

/** 0 -> 1 between `start` and `start + dur` frames. */
export const prog = (frame: number, start: number, dur: number, easing = easeOut) =>
	interpolate(frame, [start, start + dur], [0, 1], {...clamp, easing});

export const pop = (frame: number, fps: number, delay: number, damping = 14) =>
	spring({frame: frame - delay, fps, config: {damping, stiffness: 150, mass: 0.8}});

/** Dark story card with a centred column. */
export const Story: React.FC<{children: React.ReactNode; style?: CSSProperties}> = ({children, style}) => (
	<AbsoluteFill style={{backgroundColor: C.bg, color: C.text, ...body(36), textShadow: HALO, ...style}}>{children}</AbsoluteFill>
);

export const Center: React.FC<{children: React.ReactNode; style?: CSSProperties}> = ({children, style}) => (
	<AbsoluteFill
		style={{
			alignItems: 'center',
			justifyContent: 'center',
			textAlign: 'center',
			padding: '0 90px',
			...style,
		}}
	>
		{children}
	</AbsoluteFill>
);

/** Fades and lifts a block into place. */
export const Rise: React.FC<{delay?: number; dur?: number; children: React.ReactNode; style?: CSSProperties}> = ({
	delay = 0,
	dur = 20,
	children,
	style,
}) => {
	const frame = useCurrentFrame();
	const p = prog(frame, delay, dur);
	return <div style={{opacity: p, translate: `0 ${(1 - p) * 36}px`, ...style}}>{children}</div>;
};

/** Number that counts from `from` to `to`. */
export const Counter: React.FC<{from?: number; to: number; start?: number; dur?: number; suffix?: string}> = ({
	from = 0,
	to,
	start = 0,
	dur = 40,
	suffix = '',
}) => {
	const frame = useCurrentFrame();
	const v = interpolate(frame, [start, start + dur], [from, to], {...clamp, easing: easeOut});
	return (
		<span style={{fontVariantNumeric: 'tabular-nums'}}>
			{Math.round(v).toLocaleString('en-US')}
			{suffix}
		</span>
	);
};

/** Small animated equaliser bars, pulsing on the beat. */
export const Bars: React.FC<{color: string; size?: number}> = ({color, size = 34}) => {
	const frame = useCurrentFrame();
	return (
		<div style={{display: 'flex', alignItems: 'flex-end', gap: size * 0.12, height: size}}>
			{[0, 1, 2].map((i) => (
				<div
					key={i}
					style={{
						width: size * 0.18,
						background: color,
						height: `${35 + 65 * Math.abs(Math.sin((frame + i * 5) / (4 + i)))}%`,
					}}
				/>
			))}
		</div>
	);
};

export const truncate = (s: string, n: number) => (s.length > n ? s.slice(0, n - 1).trimEnd() + '…' : s);
