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
	topPaper: Paper | null;
	topJournals: {name: string; papers: number}[];
	top5: Paper[];
	timeMachine: {
		oldest: Paper | null;
		span: number;
		newestYear: number | null;
		freshest: (Paper & {lagDays: number}) | null;
		thisYear: number;
		years: {year: number; n: number}[];
	};
	classic: Paper | null;
	deepCuts: {count: number; example: Paper | null; list: Paper[]};
	countries: {code: string; numeric: string | null; name: string; n: number}[];
	dots: {lat: number; lon: number; n: number; genre: number}[];
	persona: {name: string; line: string};
	source: string;
	locale?: string;
};

export const data = raw as unknown as Wrapped;

// A locale typed by hand can be invalid ("en_AU", "English"): fall back rather than fail the render
const locale = (() => {
	try {
		return Intl.DateTimeFormat.supportedLocalesOf(data.locale ?? 'en-US')[0] ?? 'en-US';
	} catch {
		return 'en-US';
	}
})();

export const fmtDate = (iso: string) =>
	new Date(iso + 'T00:00:00').toLocaleDateString(locale, {day: 'numeric', month: 'short'});

/** "1 paper", "2 papers" */
export const plural = (n: number, word: string, many = word + 's') => `${n.toLocaleString('en-US')} ${n === 1 ? word : many}`;
/** Just the noun, for cards that animate the number separately. */
export const noun = (n: number, word: string, many = word + 's') => (n === 1 ? word : many);

/** Colour for each reading genre, by its index in genreNames. */
export const GENRE_COLORS = [C.lilac, C.lime, C.coral, C.gold, C.mint, C.text];
export const genreColor = (name: string) => GENRE_COLORS[Math.max(0, data.genreNames.indexOf(name))];
