import React from 'react';
import {useCurrentFrame} from 'remotion';
import {Contours} from '../Contours';
import {data, fmtDate} from '../data';
import {C, body, cond, wide} from '../theme';
import {Rise, Story} from '../ui';

const surname = (n: string) => n.split(' ').slice(-1)[0];

const Column: React.FC<{title: string; items: string[]; delay: number}> = ({title, items, delay}) => (
	<Rise delay={delay} style={{flex: 1, minWidth: 0}}>
		<div style={{...body(30, 600), color: C.dim, marginBottom: 16}}>{title}</div>
		{items.map((t, i) => (
			<div key={t} style={{display: 'flex', gap: 16, ...wide(38, 800), lineHeight: 1.5, color: C.text}}>
				<span style={{...body(34, 500), color: C.dim, width: 26}}>{i + 1}</span>
				<span style={{whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis'}}>{t}</span>
			</div>
		))}
	</Rise>
);

/** The shareable end card: everything on one screen. */
export const Summary: React.FC = () => {
	const frame = useCurrentFrame();
	const genres = data.genres.filter((g) => g.name !== 'Side Quests').slice(0, 5).map((g) => g.name.split(' & ')[0]);
	return (
		<Story>
			<div
				style={{
					position: 'absolute',
					left: 80,
					right: 80,
					top: 140,
					height: 760,
					borderRadius: 40,
					overflow: 'hidden',
				}}
			>
				<Contours mode="full" palette="sunset" seed={15} w={920} h={760} zoom={0.9} />
				<div style={{position: 'absolute', inset: 0, display: 'grid', placeItems: 'center'}}>
					<div style={{textAlign: 'center', scale: 1 + frame * 0.0004}}>
						<div style={{...cond(170), color: C.bg, WebkitTextStroke: `2px ${C.text}`}}>{data.year}</div>
						<div style={{...cond(150), color: C.bg, WebkitTextStroke: `2px ${C.text}`}}>RESEARCH</div>
						<div style={{...cond(150), color: C.bg, WebkitTextStroke: `2px ${C.text}`}}>WRAPPED</div>
					</div>
				</div>
			</div>
			<div style={{position: 'absolute', left: 100, right: 100, top: 960}}>
				<div style={{display: 'flex', gap: 40}}>
					<Column title="Top authors" items={data.topAuthors.map((a) => surname(a.name))} delay={10} />
					<Column title="Top genres" items={genres} delay={16} />
				</div>
				<div style={{display: 'flex', gap: 40, marginTop: 60}}>
					<Rise delay={24} style={{flex: 1}}>
						<div style={{...body(30, 600), color: C.dim}}>Papers read</div>
						<div style={{...wide(120, 900), color: C.lime, letterSpacing: '-0.03em'}}>{data.totals.papers}</div>
					</Rise>
					<Rise delay={28} style={{flex: 1}}>
						<div style={{...body(30, 600), color: C.dim}}>Countries</div>
						<div style={{...wide(120, 900), color: C.lime, letterSpacing: '-0.03em'}}>{data.totals.countries}</div>
					</Rise>
				</div>
				<Rise delay={34} style={{marginTop: 40}}>
					<div style={{...body(30, 600), color: C.dim}}>Reading personality</div>
					<div style={{...wide(56, 800), color: C.lime}}>{data.persona.name}</div>
				</Rise>
			</div>
			<Rise delay={44} style={{position: 'absolute', left: 0, right: 0, bottom: 110, textAlign: 'center'}}>
				<div style={{...body(22, 500), color: C.dim}}>
					{fmtDate(data.window.from)} – {fmtDate(data.window.to)} {data.year} · {data.source} + OpenAlex
				</div>
			</Rise>
		</Story>
	);
};
