import React, {useMemo} from 'react';
import {geoCentroid, geoDistance, geoGraticule10, geoOrthographic, geoPath} from 'd3-geo';
import type {Feature, FeatureCollection, Geometry} from 'geojson';
import {feature} from 'topojson-client';
import type {Topology} from 'topojson-specification';
import {Easing, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import world from 'world-atlas/countries-110m.json';
import {Contours} from '../Contours';
import {data, noun} from '../data';
import {C, body, wide} from '../theme';
import {Counter, Rise, Story, clamp, pop} from '../ui';

const R = 430;
const SIZE = 1000;
const TILT = -18;
const SHORT: Record<string, string> = {'United States': 'USA', 'United Kingdom': 'UK'};

export const Globe: React.FC = () => {
	const frame = useCurrentFrame();
	const {fps, durationInFrames} = useVideoConfig();

	const countries = useMemo(() => {
		const topo = world as unknown as Topology;
		const fc = feature(topo, topo.objects.countries) as unknown as FeatureCollection<Geometry>;
		return fc.features.filter((f) => f.id !== '010');
	}, []);
	const counts = useMemo(
		() => new Map(data.countries.filter((c) => c.numeric).map((c) => [c.numeric as string, c.n])),
		[],
	);

	// Start just west of your top country, then spin east two-thirds of the way round
	const startLon = useMemo(() => {
		const top = countries.find((f) => String(f.id) === data.countries[0]?.numeric);
		return top ? geoCentroid(top)[0] + 15 : 0;
	}, [countries]);
	const lambda = interpolate(frame, [0, durationInFrames], [-startLon, -startLon - 245], {
		...clamp,
		easing: Easing.bezier(0.45, 0, 0.35, 1),
	});
	const proj = geoOrthographic().scale(R).translate([SIZE / 2, SIZE / 2]).rotate([lambda, TILT, 0]).clipAngle(90);
	const path = geoPath(proj);
	const center: [number, number] = [-lambda, -TILT];
	const enter = pop(frame, fps, 4, 16);

	// Colour bands relative to your top country, so they work for 10 papers or 1,000
	const max = data.countries[0]?.n ?? 1;
	const fill = (f: Feature<Geometry>) => {
		const n = counts.get(String(f.id));
		if (!n) return '#22261F';
		return n >= 0.5 * max ? C.mint : n >= 0.15 * max ? C.lilac : C.coral;
	};
	const top3 = data.countries.slice(0, 3).map((c) => `${SHORT[c.name] ?? c.name} ${c.n}`);

	return (
		<Story>
			<Contours mode="bottom" palette="aurora" seed={11} />
			<div style={{position: 'absolute', left: 0, right: 0, top: 210, textAlign: 'center', color: C.lime}}>
				<Rise delay={2}>
					<div style={{...wide(50, 800)}}>Your reading travelled to</div>
				</Rise>
				<Rise delay={8}>
					<div style={{...wide(150, 900), letterSpacing: '-0.04em', marginTop: 10}}>
						<Counter to={data.totals.countries} start={8} dur={40} /> {noun(data.totals.countries, 'country', 'countries')}
					</div>
				</Rise>
			</div>
			<svg
				width={SIZE}
				height={SIZE}
				style={{
					position: 'absolute',
					left: 40,
					top: 600,
					scale: 0.8 + 0.2 * enter,
					opacity: enter,
					filter: 'drop-shadow(0 0 40px rgba(141,240,223,0.25))',
				}}
			>
				<defs>
					<radialGradient id="ocean" cx="40%" cy="35%" r="75%">
						<stop offset="0%" stopColor="#1B2119" />
						<stop offset="100%" stopColor="#0B0C0A" />
					</radialGradient>
				</defs>
				<path d={path({type: 'Sphere'}) ?? ''} fill="url(#ocean)" stroke="rgba(141,240,223,0.45)" strokeWidth={2} />
				<path d={path(geoGraticule10()) ?? ''} fill="none" stroke="rgba(244,244,239,0.07)" strokeWidth={1} />
				{countries.map((f, i) => (
					<path key={i} d={path(f) ?? ''} fill={fill(f)} stroke={C.bg} strokeWidth={0.8} />
				))}
				{data.dots.map((d, i) => {
					if (geoDistance([d.lon, d.lat], center) > Math.PI / 2 - 0.08) return null;
					const [x, y] = proj([d.lon, d.lat]) ?? [0, 0];
					return (
						<circle
							key={i}
							cx={x}
							cy={y}
							r={3 + 1.6 * Math.sqrt(d.n)}
							fill={C.text}
							stroke={C.bg}
							strokeWidth={1.2}
						/>
					);
				})}
			</svg>
			<Rise delay={40} style={{position: 'absolute', left: 110, right: 110, top: 1560}}>
				<div style={{...body(32, 700), color: C.lime, display: 'flex', justifyContent: 'space-between', textShadow: 'none'}}>
					{top3.map((t) => (
						<span key={t} style={{background: 'rgba(11,12,10,0.82)', padding: '12px 24px', borderRadius: 999}}>
							{t}
						</span>
					))}
				</div>
			</Rise>
		</Story>
	);
};
