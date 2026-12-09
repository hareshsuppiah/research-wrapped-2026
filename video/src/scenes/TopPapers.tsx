import React from 'react';
import {useCurrentFrame} from 'remotion';
import {Contours} from '../Contours';
import {GENRE_COLORS, data} from '../data';
import {C, body, cond, wide} from '../theme';
import {Rise, Story, prog, truncate} from '../ui';

export const TopPapers: React.FC = () => {
	const frame = useCurrentFrame();
	return (
		<Story>
			<Contours mode="bottom" palette="lime" seed={9} />
			<div style={{position: 'absolute', left: 90, right: 90, top: 230}}>
				<Rise delay={2}>
					<div style={{...wide(52, 800), color: C.lime, textAlign: 'center', marginBottom: 40}}>Your top papers</div>
				</Rise>
				{data.top5.map((p, i) => {
					const s = prog(frame, 10 + i * 7, 22);
					const col = GENRE_COLORS[p.genre] ?? C.lime;
					return (
						<div
							key={p.title}
							style={{
								display: 'flex',
								alignItems: 'center',
								gap: 30,
								padding: '24px 0',
								borderTop: '2px solid rgba(205,245,100,0.35)',
								opacity: s,
								translate: `${(1 - s) * 60}px 0`,
							}}
						>
							<div
								style={{
									width: 130,
									height: 130,
									flexShrink: 0,
									borderRadius: 10,
									background: `radial-gradient(circle at 40% 40%, ${C.text} 0%, ${col} 35%, #1A1C17 100%)`,
									display: 'grid',
									placeItems: 'center',
								}}
							>
								<div style={{...cond(92), color: C.bg}}>{i + 1}</div>
							</div>
							<div style={{flex: 1, minWidth: 0}}>
								<div style={{...body(36, 700), lineHeight: 1.15, color: C.text}}>{truncate(p.title, 78)}</div>
								<div style={{...body(25, 500), color: C.dim, marginTop: 8}}>
									{truncate(p.journal ?? '', 34)} · {p.year}
								</div>
							</div>
							<div style={{textAlign: 'right', flexShrink: 0, color: C.lime}}>
								<div style={{...wide(46, 800)}}>{p.days}</div>
								<div style={{...body(22, 600)}}>{p.days === 1 ? 'day' : 'days'}</div>
							</div>
						</div>
					);
				})}
			</div>
		</Story>
	);
};
