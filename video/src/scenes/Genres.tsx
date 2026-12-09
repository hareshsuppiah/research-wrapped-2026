import React from 'react';
import {useCurrentFrame} from 'remotion';
import {Contours} from '../Contours';
import {data} from '../data';
import {C, body, wide} from '../theme';
import {Bars, Rise, Story, prog} from '../ui';

const ACTIVE_START = 40;
const ACTIVE_EVERY = 50;

export const Genres: React.FC = () => {
	const frame = useCurrentFrame();
	const rows = data.genres.filter((g) => g.name !== 'Side Quests').slice(0, 5);
	const active = Math.min(rows.length - 1, Math.max(0, Math.floor((frame - ACTIVE_START) / ACTIVE_EVERY)));
	const accent = C.coral;

	return (
		<Story>
			<Contours mode="top" palette="aurora" seed={5} />
			<div style={{position: 'absolute', left: 110, right: 110, top: 600, color: accent}}>
				<Rise delay={2}>
					<div style={{...wide(52, 800), textAlign: 'center', marginBottom: 34}}>Your top genres</div>
				</Rise>
				{rows.map((g, i) => {
					const p = prog(frame, 10 + i * 6, 22);
					const on = i === active && frame >= ACTIVE_START;
					return (
						<div
							key={g.name}
							style={{
								display: 'flex',
								alignItems: 'center',
								gap: 26,
								padding: '30px 0',
								borderTop: `2px solid rgba(245,138,126,0.55)`,
								opacity: p,
								translate: `0 ${(1 - p) * 30}px`,
							}}
						>
							<div style={{...body(40, 500), width: 36, color: on ? C.text : accent}}>{i + 1}</div>
							<div style={{flex: 1, minWidth: 0}}>
								<div style={{...wide(56, 800), lineHeight: 1.0, color: on ? C.text : accent}}>{g.name}</div>
								{on ? (
									<div style={{...body(26, 500), color: C.dim, marginTop: 10}}>
										{Math.round(g.share * 100)}% of your reading · {g.count} papers
									</div>
								) : null}
							</div>
							{on ? <Bars color={C.text} size={36} /> : <div style={{...body(30, 600)}}>{Math.round(g.share * 100)}%</div>}
						</div>
					);
				})}
			</div>
		</Story>
	);
};
