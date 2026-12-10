import React from 'react';
import {useCurrentFrame} from 'remotion';
import {Contours} from '../Contours';
import {data, plural} from '../data';
import {C, body, wide} from '../theme';
import {Rise, Story, prog} from '../ui';

// The highlight steps down the list so every genre gets its moment before the card ends
const ACTIVE_START = 30;
const ACTIVE_EVERY = 36;

/** How much of your reading this genre took, as a bar that fills when the row lights up. */
const ShareMeter: React.FC<{share: number; top: number; t: number}> = ({share, top, t}) => (
	<div style={{display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: 10}}>
		<div style={{...body(30, 700), color: C.text}}>{Math.round(share * 100)}%</div>
		<div style={{width: 110, height: 8, borderRadius: 4, background: 'rgba(255,255,255,0.18)', overflow: 'hidden'}}>
			<div style={{width: `${(share / top) * 100 * t}%`, height: '100%', borderRadius: 4, background: C.text}} />
		</div>
	</div>
);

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
										{Math.round(g.share * 100)}% of your reading · {plural(g.count, 'paper')}
									</div>
								) : null}
							</div>
							{on ? (
								<ShareMeter share={g.share} top={rows[0].share} t={prog(frame, ACTIVE_START + i * ACTIVE_EVERY, 18)} />
							) : (
								<div style={{...body(30, 600)}}>{Math.round(g.share * 100)}%</div>
							)}
						</div>
					);
				})}
			</div>
		</Story>
	);
};
