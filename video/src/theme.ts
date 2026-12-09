import type {CSSProperties} from 'react';
import {loadFont} from '@remotion/fonts';
import {staticFile} from 'remotion';

// Archivo (SIL OFL) is a variable font with width 62–125%: wide for headlines, condensed italic for the wordmark.
const FAMILY = 'Archivo';
loadFont({family: FAMILY, url: staticFile('fonts/Archivo.ttf'), weight: '100 900', stretch: '62% 125%', style: 'normal'});
loadFont({family: FAMILY, url: staticFile('fonts/Archivo-Italic.ttf'), weight: '100 900', stretch: '62% 125%', style: 'italic'});

export const C = {
	bg: '#0B0C0A',
	card: '#141513',
	text: '#F4F4EF',
	dim: 'rgba(244,244,239,0.62)',
	lime: '#CDF564',
	coral: '#F58A7E',
	lilac: '#A797FF',
	mint: '#8DF0DF',
	gold: '#F7C65A',
};

/** Wide, heavy headline type. */
export const wide = (size: number, weight = 800): CSSProperties => ({
	fontFamily: FAMILY,
	fontWeight: weight,
	fontStretch: '125%',
	fontSize: size,
	lineHeight: 1.04,
	letterSpacing: '-0.015em',
});

/** Condensed, slanted wordmark type. */
export const cond = (size: number, weight = 900): CSSProperties => ({
	fontFamily: FAMILY,
	fontStyle: 'italic',
	fontWeight: weight,
	fontStretch: '62%',
	fontSize: size,
	lineHeight: 0.86,
	letterSpacing: '-0.02em',
});

/** Supporting text. */
export const body = (size: number, weight = 500): CSSProperties => ({
	fontFamily: FAMILY,
	fontWeight: weight,
	fontStretch: '100%',
	fontSize: size,
	lineHeight: 1.3,
});

// Music grid: 120 BPM at 30 fps = 15 frames per beat. Every scene length is a multiple of 15.
export const BEAT = 15;
