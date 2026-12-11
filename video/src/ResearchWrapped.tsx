import React from 'react';
import {TransitionSeries, linearTiming} from '@remotion/transitions';
import type {TransitionPresentation, TransitionPresentationComponentProps} from '@remotion/transitions';
import {AbsoluteFill, Html5Audio, Sequence, getStaticFiles, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {Authors} from './scenes/Authors';
import {Genres} from './scenes/Genres';
import {Globe} from './scenes/Globe';
import {Intro} from './scenes/Intro';
import {Classic, DeepCuts, Fields, Persona, TimeSpan, Total} from './scenes/Statements';
import {Summary} from './scenes/Summary';
import {TopPaper} from './scenes/TopPaper';
import {TopPapers} from './scenes/TopPapers';
import {data} from './data';
import {C} from './theme';
import {clamp} from './ui';

// Scene lengths in frames. All sit on a 120 BPM grid (15 frames per beat at 30 fps).
// HOLD gives every card an extra second (two beats) to be read.
// Cards with nothing to show (no hidden gems, a one-year span...) are left out.
const HOLD = 30;
const ALL_SCENES: {name: string; len: number; Comp: React.FC; show?: boolean}[] = [
	{name: 'Intro', len: 150 + HOLD, Comp: Intro},
	{name: 'Total', len: 150 + HOLD, Comp: Total},
	{name: 'Fields', len: 120 + HOLD, Comp: Fields},
	{name: 'Genres', len: 195 + HOLD, Comp: Genres},
	{name: 'Authors', len: 210 + HOLD, Comp: Authors, show: (data.topAuthors[0]?.papers ?? 0) >= 2},
	{name: 'Top paper', len: 180 + HOLD, Comp: TopPaper, show: Boolean(data.topPaper)},
	{name: 'Top papers', len: 195 + HOLD, Comp: TopPapers, show: data.top5.length >= 3},
	{name: 'Time span', len: 165 + HOLD, Comp: TimeSpan, show: Boolean(data.timeMachine.oldest) && data.timeMachine.span >= 2},
	{name: 'Globe', len: 210 + HOLD, Comp: Globe, show: data.countries.length > 0},
	{name: 'Classic', len: 135 + HOLD, Comp: Classic, show: (data.classic?.cited_by ?? 0) >= 10},
	{name: 'Deep cuts', len: 120 + HOLD, Comp: DeepCuts, show: data.deepCuts.count > 0},
	{name: 'Persona', len: 150 + HOLD, Comp: Persona},
	{name: 'Summary', len: 240 + HOLD, Comp: Summary},
];
export const SCENES = ALL_SCENES.filter((s) => s.show !== false);
const XF = 15; // crossfade length

/** Soft dip: the outgoing card clears before the incoming card's text arrives, so text never overlaps. */
const SoftDip: React.FC<TransitionPresentationComponentProps<Record<string, never>>> = ({
	children,
	presentationDirection,
	presentationProgress,
}) => {
	const o =
		presentationDirection === 'exiting'
			? interpolate(presentationProgress, [0, 0.55], [1, 0], clamp)
			: interpolate(presentationProgress, [0.35, 1], [0, 1], clamp);
	return <AbsoluteFill style={{opacity: o}}>{children}</AbsoluteFill>;
};
const softDip = (): TransitionPresentation<Record<string, never>> => ({component: SoftDip, props: {}});

const starts = SCENES.map((_, i) => SCENES.slice(0, i).reduce((a, s) => a + s.len - XF, 0));
export const DURATION = SCENES.reduce((a, s) => a + s.len, 0) - XF * (SCENES.length - 1);

/** Story-style segmented progress bar across the top. */
const Progress: React.FC = () => {
	const frame = useCurrentFrame();
	return (
		<div style={{position: 'absolute', left: 44, right: 44, top: 64, display: 'flex', gap: 8}}>
			{SCENES.map((s, i) => (
				<div key={s.name} style={{flex: 1, height: 6, borderRadius: 3, background: 'rgba(244,244,239,0.22)', overflow: 'hidden'}}>
					<div
						style={{
							height: '100%',
							background: C.text,
							width: `${interpolate(frame, [starts[i], starts[i] + s.len - XF], [0, 100], clamp)}%`,
						}}
					/>
				</div>
			))}
		</div>
	);
};

/**
 * The music: your own track if you saved one as public/music.mp3 (or .m4a, .wav), otherwise
 * public/default-music.m4a (made with Suno on a free plan: non-commercial use only), otherwise the
 * built-in one that scripts/make-music.mjs writes before each render. It fades out over the last
 * two seconds. A soft swish marks each card change, peaking on the beat as the new card lands.
 * LEVEL sets how loud it all is: 0.6 (about 4 dB down) puts a typical track at about -19 LUFS,
 * so the video doesn't blare when someone turns the sound on in their feed.
 */
const LEVEL = 0.6;
const Soundtrack: React.FC = () => {
	const {durationInFrames} = useVideoConfig();
	const files = getStaticFiles().map((f) => f.name);
	const music =
		files.find((n) => /^music\.(mp3|m4a|aac|wav|ogg)$/i.test(n)) ??
		['default-music.m4a', 'built-in-music.wav'].find((n) => files.includes(n));
	const volume = (f: number) => interpolate(f, [0, 3, durationInFrames - 60, durationInFrames], [0, LEVEL, LEVEL, 0], clamp);
	return (
		<>
			{music ? <Html5Audio src={staticFile(music)} volume={volume} loop /> : null}
			{files.includes('whoosh.wav')
				? starts.slice(1).map((from) => (
						<Sequence key={from} from={from} durationInFrames={24} layout="none">
							<Html5Audio src={staticFile('whoosh.wav')} volume={0.3 * LEVEL} />
						</Sequence>
					))
				: null}
		</>
	);
};

export const ResearchWrapped: React.FC = () => (
	<AbsoluteFill style={{backgroundColor: C.bg}}>
		<TransitionSeries>
			{SCENES.flatMap(({name, len, Comp}, i) => [
				...(i > 0
					? [<TransitionSeries.Transition key={`t${i}`} presentation={softDip()} timing={linearTiming({durationInFrames: XF})} />]
					: []),
				<TransitionSeries.Sequence key={name} name={name} durationInFrames={len}>
					<Comp />
				</TransitionSeries.Sequence>,
			])}
		</TransitionSeries>
		<Progress />
		<Soundtrack />
	</AbsoluteFill>
);
