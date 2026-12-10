import React from 'react';
import {interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import {Contours} from '../Contours';
import {data, plural} from '../data';
import {C, body, cond, wide} from '../theme';
import {Rise, Story, clamp, pop, prog} from '../ui';

const IRIDESCENT =
	'radial-gradient(circle at 38% 34%, #F4FFFB 0%, #8DF0DF 20%, #A797FF 42%, #F58A7E 62%, #3F5C1B 82%, #0B0C0A 100%)';

/** The #1 author as a tilted trading card. */
const TradingCard: React.FC = () => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const a = data.topAuthors[0];
	const enter = pop(frame, fps, 6, 15);
	const tilt = Math.sin(frame / 28) * 9;

	return (
		<div
			style={{
				width: 700,
				height: 840,
				borderRadius: 44,
				background: C.card,
				display: 'flex',
				overflow: 'hidden',
				boxShadow: '0 50px 120px rgba(0,0,0,0.6), 0 0 0 2px rgba(255,255,255,0.06)',
				transform: `perspective(1600px) translateY(${(1 - enter) * 700}px) rotateY(${tilt}deg) rotateZ(${-5 + (1 - enter) * -12}deg)`,
			}}
		>
			<div style={{flex: 1, padding: '56px 46px', display: 'flex', flexDirection: 'column', minWidth: 0}}>
				<div
					style={{
						width: 330,
						height: 330,
						borderRadius: 999,
						background: IRIDESCENT,
						display: 'grid',
						placeItems: 'center',
						alignSelf: 'center',
						rotate: `${frame * 0.4}deg`,
					}}
				>
					<div style={{...cond(170), color: C.bg, WebkitTextStroke: `2px ${C.text}`, rotate: `${-frame * 0.4}deg`}}>
						{a.initials}
					</div>
				</div>
				<div style={{...cond(84, 800), fontStyle: 'normal', color: C.text, marginTop: 44, lineHeight: 0.95}}><bdi>{a.name}</bdi></div>
				<div style={{height: 2, background: 'rgba(255,255,255,0.18)', margin: '30px 0 22px'}} />
				<div style={{display: 'flex', gap: 50}}>
					<div>
						<div style={{...body(20, 700), letterSpacing: '0.08em', color: C.dim}}>PAPERS READ</div>
						<div style={{...wide(56, 800), color: C.text}}>{a.papers}</div>
					</div>
					<div style={{minWidth: 0}}>
						<div style={{...body(20, 700), letterSpacing: '0.08em', color: C.dim}}>COUNTRY</div>
						<div style={{...wide(40, 800), color: C.text, marginTop: 8}}>{a.country}</div>
					</div>
				</div>
				<div style={{...body(24, 500), color: C.dim, marginTop: 'auto'}}>{a.institution}</div>
			</div>
			<div
				style={{
					width: 112,
					background: 'linear-gradient(180deg, #A797FF 0%, #8DF0DF 45%, #CDF564 75%, #F7C65A 100%)',
					display: 'flex',
					flexDirection: 'column',
					alignItems: 'center',
					justifyContent: 'space-between',
					padding: '40px 0',
				}}
			>
				<div style={{...cond(58), color: C.bg, writingMode: 'vertical-rl'}}>{data.year} RESEARCH WRAPPED</div>
				<div style={{...body(22, 700), color: C.bg, writingMode: 'vertical-rl', letterSpacing: '0.12em'}}>TOP AUTHOR</div>
			</div>
		</div>
	);
};

export const Authors: React.FC = () => {
	const frame = useCurrentFrame();
	const rest = data.topAuthors.slice(1, 5);
	return (
		<Story>
			<Contours mode="edges" palette="lilac" seed={6} />
			<div style={{position: 'absolute', left: 0, right: 0, top: 200, textAlign: 'center', color: C.lilac}}>
				<Rise delay={2}>
					<div style={{...wide(52, 800)}}>Your top authors</div>
				</Rise>
			</div>
			<div style={{position: 'absolute', left: 0, right: 0, top: 300, display: 'flex', justifyContent: 'center'}}>
				<TradingCard />
			</div>
			<div style={{position: 'absolute', left: 140, right: 140, top: 1215}}>
				{rest.map((a, i) => {
					const p = prog(frame, 50 + i * 7, 20);
					return (
						<div
							key={a.name}
							style={{
								display: 'flex',
								alignItems: 'baseline',
								gap: 24,
								padding: '18px 0',
								borderTop: '2px solid rgba(167,151,255,0.45)',
								opacity: p,
								color: C.lilac,
							}}
						>
							<div style={{...body(34, 500), width: 30}}>{i + 2}</div>
							<div style={{...wide(40, 800), flex: 1}}><bdi>{a.name}</bdi></div>
							<div style={{...body(28, 600), opacity: interpolate(frame, [70, 90], [0, 1], clamp)}}>{plural(a.papers, 'paper')}</div>
						</div>
					);
				})}
			</div>
		</Story>
	);
};
