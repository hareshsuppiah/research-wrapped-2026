// The video reads src/data/wrapped.json, which the Python pipeline writes and git ignores.
// On a fresh clone it doesn't exist yet, so start from the demo data instead.
import {copyFileSync, existsSync} from 'node:fs';

const data = new URL('../src/data/wrapped.json', import.meta.url);
if (!existsSync(data)) {
	copyFileSync(new URL('../src/data/sample.json', import.meta.url), data);
	console.log('No src/data/wrapped.json yet: using the demo data (src/data/sample.json).');
}
