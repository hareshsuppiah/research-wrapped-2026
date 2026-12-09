import raw from './data/wrapped.json';
import {C} from './theme';

export type Paper = {
	title: string;
	authors: string;
	journal: string | null;
	year: number;
	days: number;
	visits: number;
	genre: number;
	cited_by: number;
	type: string;
};

export type Wrapped = {
	year: number;
	window: {from: string; to: string};
	totals: {
		papers: number;
		visits: number;
		days: number;
		journals: number;
		authors: number;
		countries: number;
		institutions: number;
		fields: number;
		open_access: number;
	};
	genres: {name: string; color: string; count: number; share: number}[];
	genreColors: string[];
	genreNames: string[];
	tiles: {g: number; y: number}[];
	topAuthors: {name: string; initials: string; papers: number; institution: string | null; country: string | null; genre: number}[];
	topPaper: Paper;
	top5: Paper[];
	timeMachine: {
		oldest: Paper;
		span: number;
		freshest: (Paper & {lagDays: number}) | null;
		thisYear: number;
		years: {year: number; n: number}[];
	};
	classic: Paper;
	deepCuts: {count: number; example: Paper | null; list: Paper[]};
	countries: {code: string; numeric: string | null; name: string; n: number}[];
	dots: {lat: number; lon: number; n: number; genre: number}[];
	persona: {name: string; line: string};
	source: string;
};

export const data = raw as unknown as Wrapped;

export const fmtDate = (iso: string) =>
	new Date(iso + 'T00:00:00').toLocaleDateString('en-AU', {day: 'numeric', month: 'short'});

/** Colour for each reading genre, by its index in genreNames. */
export const GENRE_COLORS = [C.lilac, C.lime, C.coral, C.gold, C.mint, C.text];
export const genreColor = (name: string) => GENRE_COLORS[Math.max(0, data.genreNames.indexOf(name))];
