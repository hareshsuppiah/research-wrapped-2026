import React from 'react';
import {Img, getStaticFiles, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {Contours} from '../Contours';
import {data, plural} from '../data';
import {C, body, cond, wide} from '../theme';
import {Rise, Story, pop} from '../ui';

/** Cover-art style tile standing in for a paper. */
export const Cover: React.FC<{journal: string; year: number; size: number; tag?: string}> = ({journal, year, size, tag}) => (
	<div
		style={{
			width: size,
			height: size,
			borderRadius: size * 0.04,
			background:
				'radial-gradient(circle at 50% 42%, #F7C65A 0%, #F58A7E 26%, #A797FF 52%, #6FA8FF 78%, #24307A 100%)',
			position: 'relative',
			overflow: 'hidden',
			boxShadow: '0 40px 90px rgba(0,0,0,0.55)',
		}}
	>
		{tag ? (
			<div style={{position: 'absolute', top: size * 0.06, right: size * 0.07, ...cond(size * 0.12), color: C.bg}}>{tag}</div>
		) : null}
		<div
			style={{
				position: 'absolute',
				left: size * 0.07,
				right: size * 0.07,
				bottom: size * 0.07,
				...wide(size * 0.085, 800),
				color: C.text,
				textShadow: '0 2px 18px rgba(0,0,0,0.25)',
			}}
		>
			{journal}
			<div style={{...body(size * 0.05, 600), marginTop: size * 0.015, opacity: 0.9}}>{year}</div>
		</div>
	</div>
);

/** The picture of the paper's web page that scripts/page-picture.mjs took, framed like a browser window. */
const PagePicture: React.FC<{src: string; size: number; tag: string}> = ({src, size, tag}) => (
	<div style={{position: 'relative', width: size, height: size}}>
		<div
			style={{
				width: size,
				height: size,
				borderRadius: size * 0.04,
				background: '#fff',
				overflow: 'hidden',
				boxShadow: '0 40px 90px rgba(0,0,0,0.55)',
			}}
		>
			<div style={{height: size * 0.06, background: '#E9E9EE', display: 'flex', alignItems: 'center', gap: size * 0.014, paddingLeft: size * 0.035}}>
				{['#FF5F57', '#FEBC2E', '#28C840'].map((c) => (
					<div key={c} style={{width: size * 0.02, height: size * 0.02, borderRadius: '50%', background: c}} />
				))}
			</div>
			<Img src={src} style={{width: size, height: size * 0.94, objectFit: 'cover', objectPosition: 'top', display: 'block'}} />
		</div>
		<div
			style={{
				position: 'absolute',
				top: -size * 0.05,
				right: -size * 0.06,
				rotate: '8deg',
				...cond(size * 0.12),
				color: C.bg,
				background: C.lime,
				padding: `${size * 0.01}px ${size * 0.035}px`,
				borderRadius: size * 0.025,
				boxShadow: '0 10px 30px rgba(0,0,0,0.45)',
			}}
		>
			{tag}
		</div>
	</div>
);

export const TopPaper: React.FC = () => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const p = data.topPaper;
	if (!p) return null;
	const s = pop(frame, fps, 6, 13);
	const picture = p.id ? `top-paper-${p.id}.png` : null;
	const hasPicture = picture !== null && getStaticFiles().some((f) => f.name === picture);
	return (
		<Story>
			<Contours mode="top" palette="aurora" seed={8} zoom={0.9} />
			<div style={{position: 'absolute', left: 0, right: 0, top: 250, display: 'flex', justifyContent: 'center'}}>
				<div style={{scale: s, rotate: `${(1 - s) * -10}deg`}}>
					{hasPicture ? (
						<PagePicture src={staticFile(picture)} size={600} tag="Nº1" />
					) : (
						<Cover journal={p.journal ?? ''} year={p.year} size={600} tag="Nº1" />
					)}
				</div>
			</div>
			<div style={{position: 'absolute', left: 100, right: 100, top: 950, textAlign: 'center'}}>
				<Rise delay={16}>
					<div style={{...wide(44, 800), color: C.mint, marginBottom: 26}}>Your top paper</div>
				</Rise>
				<Rise delay={22}>
					<div style={{...wide(46, 800), lineHeight: 1.12, color: C.text}}>{p.title}</div>
				</Rise>
				<Rise delay={28}>
					<div style={{...body(30, 500), color: C.dim, marginTop: 18}}>
						<bdi>{p.authors}</bdi> · {p.journal} · {p.year}
					</div>
				</Rise>
				<Rise delay={42} style={{marginTop: 48}}>
					<div style={{...wide(40, 800), color: C.mint}}>
						{p.days > 1
							? `You came back to it on ${p.days} different days.`
							: `You opened it ${p.visits === 1 ? 'once' : plural(p.visits, 'time')}.`}
					</div>
				</Rise>
			</div>
		</Story>
	);
};
