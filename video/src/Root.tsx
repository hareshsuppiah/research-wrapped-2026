import {Composition, Folder} from 'remotion';
import {AllCards, CELL_H, CELL_W, COLS, GAP, ROWS} from './dev/AllCards';
import {ContourTest} from './dev/ContourTest';
import {DURATION, ResearchWrapped} from './ResearchWrapped';

export const RemotionRoot: React.FC = () => {
	return (
		<>
			<Composition
				id="ResearchWrapped"
				component={ResearchWrapped}
				durationInFrames={DURATION}
				fps={30}
				width={1080}
				height={1920}
			/>
			{/* Tuning aid: the contour shader's four masks side by side */}
			<Folder name="Dev">
				<Composition id="ContourTest" component={ContourTest} durationInFrames={90} fps={30} width={1080} height={1920} />
				{/* Every card on one image: npx remotion still AllCards ../out/cards.png */}
				<Composition
					id="AllCards"
					component={AllCards}
					durationInFrames={300} // longer than any card, so each card can be frozen mid-way
					fps={30}
					width={COLS * CELL_W + (COLS + 1) * GAP}
					height={ROWS * CELL_H + (ROWS + 1) * GAP}
				/>
			</Folder>
		</>
	);
};
