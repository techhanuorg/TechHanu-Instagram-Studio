import fs from 'node:fs';
import {prepareReelMedia} from '../scripts/lib/prepare_reel_media.js';
const content = JSON.parse(fs.readFileSync('output/content.json','utf8'));
const media = prepareReelMedia(process.cwd());
fs.writeFileSync('output/remotion-props.json',JSON.stringify({
  ...content,audioDuration:20,audioSrc:media.voice?'voiceover.mp3':undefined,
  sfxSrc:'tick.wav',founderSrc:media.founderName || undefined
}));
