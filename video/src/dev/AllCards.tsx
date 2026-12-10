import React from 'react';
import {AbsoluteFill, Freeze, Sequence} from 'remotion';
import {SCENES} from '../ResearchWrapped';

export const CELL_W = 270;
export const CELL_H = 480;
export const GAP = 8;
export const COLS = 5;
export const ROWS = Math.ceil(SCENES.length / COLS);

/** Every card in the video on one image, each frozen 70% of the way through. For checking layouts. */
export const AllCards: React.FC = () => (
	<AbsoluteFill
		style={{
			background: '#000',
			display: 'grid',
			gridTemplateColumns: `repeat(${COLS}, ${CELL_W}px)`,
			gridAutoRows: `${CELL_H}px`,
			gap: GAP,
			padding: GAP,
		}}
	>
		{SCENES.map(({name, len, Comp}) => (
			<div key={name} style={{position: 'relative', overflow: 'hidden'}}>
				<div style={{position: 'absolute', width: 1080, height: 1920, scale: CELL_W / 1080, transformOrigin: '0 0'}}>
					<Sequence name={name} width={1080} height={1920} durationInFrames={len}>
						<Freeze frame={Math.round(len * 0.7)}>
							<Comp />
						</Freeze>
					</Sequence>
				</div>
			</div>
		))}
	</AbsoluteFill>
);
