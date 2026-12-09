import {Composition, Folder} from 'remotion';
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
			</Folder>
		</>
	);
};
