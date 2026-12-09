import React from 'react';
import {AbsoluteFill} from 'remotion';
import {Contours, ContourMode, PaletteName} from '../Contours';

const CELLS: [ContourMode, PaletteName][] = [['full', 'aurora'], ['edges', 'aurora'], ['top', 'lilac'], ['ring', 'coral']];

export const ContourTest: React.FC = () => (
	<AbsoluteFill style={{display: 'grid', gridTemplateColumns: '1fr 1fr', gridTemplateRows: '1fr 1fr', background: '#000'}}>
		{CELLS.map(([m, p], i) => (
			<div key={i} style={{position: 'relative', overflow: 'hidden'}}>
				<div style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920, scale: 0.5, transformOrigin: '0 0'}}>
					<Contours mode={m} palette={p} seed={i + 1} />
				</div>
			</div>
		))}
	</AbsoluteFill>
);
