import React from 'react';
import {interpolate, useCurrentFrame} from 'remotion';
import {ContourMode, Contours, PaletteName} from '../Contours';
import {data, fmtDate, noun, plural} from '../data';
import {C, body, wide} from '../theme';
import {Center, Counter, Rise, Story, clamp, truncate} from '../ui';

/** Shrink a big number's font so long values (e.g. 165,584) stay inside the card. */
const fit = (n: number, max: number) => Math.min(max, Math.floor(930 / (n.toLocaleString('en-US').length * 0.74)));

/** Wrapped-style statement card: one lead line, one big number, one witty follow-up. */
const Statement: React.FC<{
	palette: PaletteName;
	mode: ContourMode;
	seed: number;
	accent: string;
	lead: React.ReactNode;
	big: React.ReactNode;
	after?: React.ReactNode;
	sub?: React.ReactNode;
	footnote?: string;
	bigSize?: number;
	behind?: React.ReactNode;
}> = ({palette, mode, seed, accent, lead, big, after, sub, footnote, bigSize = 280, behind}) => (
	<Story>
		<Contours mode={mode} palette={palette} seed={seed} />
		{behind}
		<Center style={{color: accent}}>
			<Rise delay={4}>
				<div style={{...wide(58, 800)}}>{lead}</div>
			</Rise>
			<Rise delay={10}>
				<div style={{...wide(bigSize, 900), lineHeight: 0.95, marginTop: 18, letterSpacing: '-0.04em'}}>{big}</div>
			</Rise>
			{after ? (
				<Rise delay={16}>
					<div style={{...wide(78, 800)}}>{after}</div>
				</Rise>
			) : null}
			{sub ? (
				<Rise delay={34} style={{marginTop: 46, maxWidth: 820}}>
					<div style={{...body(38, 500), opacity: 0.92}}>{sub}</div>
				</Rise>
			) : null}
		</Center>
		{footnote ? (
			<Rise delay={50} style={{position: 'absolute', left: 0, right: 0, bottom: 150, textAlign: 'center'}}>
				<div style={{...body(24, 500), color: C.dim}}>{footnote}</div>
			</Rise>
		) : null}
	</Story>
);

export const Total: React.FC = () => {
	const t = data.totals;
	return (
		<Statement
			palette="aurora"
			mode="edges"
			seed={3}
			accent={C.lime}
			lead="This year you opened"
			big={<Counter to={t.papers} start={10} dur={50} />}
			bigSize={fit(t.papers, 280)}
			after={noun(t.papers, 'paper')}
			sub={
				<>
					That’s <b>{plural(t.visits, 'visit')}</b> across <b>{plural(t.days, 'day')}</b>.
					{t.visits >= 3 * t.days ? ' Your browser tabs need a holiday.' : ''}
				</>
			}
			footnote={`Tracked ${fmtDate(data.window.from)} – ${fmtDate(data.window.to)} ${data.year}`}
		/>
	);
};

export const Fields: React.FC = () => (
	<Statement
		palette="lilac"
		mode="ring"
		seed={4}
		accent={C.lilac}
		lead="You jumped between"
		big={<Counter to={data.totals.fields} start={8} dur={36} />}
		after={noun(data.totals.fields, 'research field')}
		sub={
			data.totals.fields >= 8
				? 'Interdisciplinary doesn’t quite cover it.'
				: data.totals.fields >= 4
					? 'Never one lane for long.'
					: 'You knew exactly where you were going.'
		}
	/>
);

const Rings: React.FC = () => {
	const frame = useCurrentFrame();
	const colors = [C.mint, C.lilac, C.coral, C.gold];
	return (
		<svg width={1080} height={1920} style={{position: 'absolute', inset: 0, filter: 'blur(5px)'}}>
			{Array.from({length: 7}).map((_, i) => {
				const r = 230 + ((frame * 2.2 + i * 70) % 490);
				return (
					<circle
						key={i}
						cx={540}
						cy={960}
						r={r}
						fill="none"
						stroke={colors[i % colors.length]}
						strokeWidth={7}
						opacity={interpolate(r, [230, 300, 620, 720], [0, 0.75, 0.4, 0], clamp)}
					/>
				);
			})}
		</svg>
	);
};

const cameOut = (days: number) =>
	days === 0 ? 'the day it came out' : days === 1 ? 'the day after it came out' : `${days} days after it came out`;

export const TimeSpan: React.FC = () => {
	const tm = data.timeMachine;
	const fresh = tm.freshest;
	if (!tm.oldest) return null;
	return (
		<Statement
			palette="coral"
			mode="ring"
			seed={10}
			accent={C.coral}
			behind={<Rings />}
			lead="Your reading spanned"
			big={<Counter to={tm.span} start={8} dur={40} />}
			after={noun(tm.span, 'year')}
			sub={
				<>
					Your oldest read: <b>“{truncate(tm.oldest.title, 64)}”</b> ({tm.oldest.year}).
					{fresh ? (
						<div style={{marginTop: 22}}>
							Your freshest: <b>“{truncate(fresh.title, 64)}”</b>, opened {cameOut(fresh.lagDays)}.
						</div>
					) : null}
				</>
			}
		/>
	);
};

export const Classic: React.FC = () => {
	const c = data.classic;
	if (!c) return null;
	return (
		<Statement
			palette="aurora"
			mode="top"
			seed={12}
			accent={C.mint}
			lead="Your most-cited read has"
			big={<Counter to={c.cited_by} start={8} dur={45} />}
			bigSize={fit(c.cited_by, 230)}
			after={noun(c.cited_by, 'citation')}
			sub={
				<>
					<b>“{c.title}”</b>
					<br />
					<bdi>{c.authors}</bdi>, {c.year}.{c.cited_by >= 1000 ? ' A classic for a reason.' : ''}
				</>
			}
		/>
	);
};

export const DeepCuts: React.FC = () => (
	<Statement
		palette="coral"
		mode="bottom"
		seed={13}
		accent={C.coral}
		lead="You also dug up"
		big={<Counter to={data.deepCuts.count} start={8} dur={30} />}
		after={noun(data.deepCuts.count, 'hidden gem')}
		sub="Journal papers at least two years old with fewer than 10 citations. You got there early."
	/>
);

export const Persona: React.FC = () => {
	const name = data.persona.name;
	return (
		<Story>
			<Contours mode="edges" palette="lime" seed={14} />
			<Center style={{color: C.lime}}>
				<Rise delay={4}>
					<div style={{...wide(44, 800)}}>Your year as a researcher:</div>
				</Rise>
				<Rise delay={12} style={{marginTop: 30}}>
					<div style={{...wide(118, 900), lineHeight: 1.0, letterSpacing: '-0.03em'}}>
						{name.replace('-', '-​')}
					</div>
				</Rise>
				<Rise delay={30} style={{marginTop: 46, maxWidth: 820}}>
					<div style={{...body(38, 500)}}>{data.persona.line}</div>
				</Rise>
			</Center>
		</Story>
	);
};
