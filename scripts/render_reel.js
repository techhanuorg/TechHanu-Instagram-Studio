import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {spawnSync, execFileSync} from 'node:child_process';
import {prepareReelMedia} from './lib/prepare_reel_media.js';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const args = process.argv.slice(2);
const index = args.indexOf('--engine');
const engine = (index >= 0 ? args[index+1] : process.env.RENDER_ENGINE || 'playwright').toLowerCase();
const dry = args.includes('--dry-run');
function run(cmd, argv, cwd=ROOT) {
  const p = spawnSync(cmd, argv, {cwd,stdio:'inherit',shell:process.platform==='win32' && /\.cmd$/.test(cmd)});
  if (p.error || p.status !== 0) throw new Error(cmd + ' failed: ' + (p.error?.message || p.status));
}
function main() {
  const contentPath = path.join(ROOT,'output','content.json');
  if (!fs.existsSync(contentPath)) throw new Error('Run content generation first.');
  if (!['playwright','remotion','blender'].includes(engine)) throw new Error('Unknown render engine: '+engine);
  if (dry) {console.log('[dry-run] Content exists; engine: '+engine);return;}
  if (engine === 'playwright') return run(process.execPath,['renderers/playwright/render_reel.mjs']);
  if (engine === 'blender') return run('blender',['--background','--python-exit-code','1','--python','renderers/blender/render_scene.py']);
  const content = JSON.parse(fs.readFileSync(contentPath,'utf8'));
  const media = prepareReelMedia(ROOT);
  const seconds = media.voice ? Number(execFileSync('ffprobe',['-v','error','-show_entries','format=duration',
    '-of','default=noprint_wrappers=1:nokey=1',media.voice],{encoding:'utf8'}).trim()) : 20;
  if (!Number.isFinite(seconds) || seconds <= 0) throw new Error('Invalid audio duration');
  const wordPath = path.join(ROOT,'output','words.json');
  const props = {...content,audioDuration:seconds,
    words:fs.existsSync(wordPath)?JSON.parse(fs.readFileSync(wordPath,'utf8')):undefined,
    audioSrc:media.voice?'voiceover.mp3':undefined,bedSrc:media.bedName || undefined,
    sfxSrc:'tick.wav',founderSrc:media.founderName || undefined};
  const propsFile = path.join(ROOT,'output','remotion-props.json');
  fs.writeFileSync(propsFile,JSON.stringify(props,null,2));
  const dir = path.join(ROOT,'remotion');
  const npm = process.platform==='win32'?'npm.cmd':'npm';
  if (!fs.existsSync(path.join(dir,'node_modules','@remotion','cli'))) run(npm,['install','--no-audit','--no-fund'],dir);
  run(npm,['run','render','--','--props='+propsFile],dir);
}
try {main();} catch (err) {console.error('[error]',err.message);process.exitCode=1;}
