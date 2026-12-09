import React from 'react';
import {interpolate, useCurrentFrame} from 'remotion';
import {Contours} from '../Contours';
import {data} from '../data';
import {C, cond, wide} from '../theme';
import {Center, Rise, Story, clamp, prog} from '../ui';

const Word: React.FC<{text: string; delay: number; size: number}> = ({text, delay, size}) => {
	const frame = useCurrentFrame();
	const p = prog(frame, delay, 22);
	return (
		<div
			style={{
				...cond(size),
				color: C.bg,
				WebkitTextStroke: `3px ${C.text}`,
				textShadow: `0 0 18px rgba(232,255,249,0.55)`,
				opacity: p,
				translate: `${(1 - p) * -120}px 0`,
				paddingRight: 12,
			}}
		>
			{text}
		</div>
	);
};

export const Intro: React.FC = () => {
	const frame = useCurrentFrame();
	return (
		<Story>
			<Contours mode="full" palette="sunset" seed={2} zoom={1.3} speed={1.4} />
			<Center>
				<div style={{display: 'flex', flexDirection: 'column', alignItems: 'center', scale: interpolate(frame, [0, 150], [1, 1.06], clamp)}}>
					<Word text={String(data.year)} delay={6} size={300} />
					<Word text="RESEARCH" delay={12} size={250} />
					<Word text="WRAPPED" delay={18} size={250} />
				</div>
				<Rise delay={50} style={{marginTop: 70}}>
					<div
						style={{
							...wide(46, 800),
							color: C.bg,
							background: C.lime,
							padding: '22px 44px',
							borderRadius: 999,
						}}
					>
						Your year in papers
					</div>
				</Rise>
			</Center>
		</Story>
	);
};
