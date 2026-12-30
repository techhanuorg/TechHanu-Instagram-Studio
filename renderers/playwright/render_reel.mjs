import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {spawnSync, execFileSync} from 'node:child_process';
import {chromium} from 'playwright';
import {makeTimeline, getWords, wordGroups} from '../../scripts/lib/reel_timing.js';
import {prepareReelMedia} from '../../scripts/lib/prepare_reel_media.js';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const OUT = path.join(ROOT, 'output');
const FRAMES = path.join(OUT, 'frames');
const FPS = 30;
const scale = Number(process.env.REEL_PREVIEW_SCALE || 1);
if (!(scale > 0 && scale <= 1)) throw new Error('Invalid preview scale');
const videoSize = Math.round(1080*scale/2)*2 + 'x' + Math.round(1920*scale/2)*2;
function run(args, cwd = ROOT) {
  const p = spawnSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', ...args], {cwd, stdio: 'inherit'});
  if (p.error || p.status !== 0) throw new Error('FFmpeg failed: ' + (p.error?.message || p.status));
}
function duration(file) {
  if (!file) return 20;
  const s = Number(execFileSync('ffprobe', ['-v','error','-show_entries','format=duration',
    '-of','default=noprint_wrappers=1:nokey=1', file], {encoding:'utf8'}).trim());
  if (!Number.isFinite(s) || s <= 0) throw new Error('Invalid voiceover duration');
  return s;
}
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({
  '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'
}[c]));
function html(content, scene, index, count, cover = false) {
  const visual = ['whatsapp','pos','checklist','text'].includes(scene.visual_type) ? scene.visual_type : 'checklist';
  const steps = Array.isArray(scene.steps) ? scene.steps.slice(0, 3) : [];
  const cards = steps.map((s,i) => '<div class="row"><span>' +
    (visual === 'whatsapp' ? '●' : String(i+1).padStart(2,'0')) + '</span><b>' + esc(s) + '</b></div>').join('');
  const panel = cards ? '<div class="panel"><div class="panelhead">' +
    ({whatsapp:'WhatsApp workflow',pos:'POS workflow',checklist:'Quick checklist',text:'Workflow preview'}[visual]) +
    '</div>' + cards + '</div>' : '';
  return '<!doctype html><html><head><meta charset="utf-8"><style>' +
    '*{box-sizing:border-box}body{margin:0;background:#081722;color:#f4f8fa;font-family:Arial,sans-serif}' +
    'main{width:1080px;height:' + (cover ? 1350 : 1920) + 'px;position:relative;overflow:hidden;' +
    'background:radial-gradient(ellipse at 90% 15%,#18564f,#081722 65%);padding:76px}' +
    'main:before{content:"";position:absolute;inset:0;opacity:.12;background-image:linear-gradient(#6c9b9b 1px,transparent 1px),linear-gradient(90deg,#6c9b9b 1px,transparent 1px);background-size:78px 78px}' +
    'header,footer,.body{position:absolute;left:76px;right:76px}header{top:78px;display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #39615e;padding-bottom:28px}' +
    '.brand{font-size:42px;font-weight:900;letter-spacing:-2px}.brand b,.tag,.panelhead{color:#64efb5}.tag{font-size:23px;letter-spacing:3px;font-weight:700}' +
    '.body{top:' + (cover ? 205 : 280) + 'px}.kicker{font-size:25px;color:#64efb5;letter-spacing:4px;font-weight:700}' +
    'h1{font-size:' + (index === 0 ? 86 : 72) + 'px;line-height:1.04;letter-spacing:-4px;margin:28px 0;overflow-wrap:anywhere}' +
    'p{font-size:37px;color:#bfd4d9;line-height:1.25;margin:0 0 36px}' +
    '.panel{border:1px solid #42666a;background:#102c38;border-radius:30px;padding:28px 34px;box-shadow:0 24px 55px #0005}' +
    '.panelhead{font-size:24px;font-weight:700;letter-spacing:2px;border-bottom:1px solid #385764;padding-bottom:18px}' +
    '.row{display:flex;gap:22px;align-items:center;padding:20px 0;border-bottom:1px solid #31505a;font-size:30px}.row:last-child{border:0}.row span{font-size:21px;color:#64efb5}' +
    'footer{bottom:' + (cover ? 65 : 120) + 'px;color:#9ab8c0;font-size:24px;letter-spacing:2px}.progress{display:flex;gap:12px;margin-top:20px}.progress i{height:5px;flex:1;background:#35505a;border-radius:5px}.progress .on{background:#64efb5}' +
    '</style></head><body><main><header><div class="brand">Tech<b>Hanu</b></div><div class="tag">@techhanu.io</div></header>' +
    '<section class="body"><div class="kicker">' + esc(scene.label || 'FIELD NOTES') + '</div><h1>' +
    esc(scene.headline || content.topic) + '</h1><p>' + esc(scene.subtext || '') + '</p>' + panel + '</section>' +
    '<footer>LOCAL BUSINESS / TECHHANU<div class="progress">' +
    Array.from({length:count},(_,i) => '<i class="' + (i <= index ? 'on' : '') + '"></i>').join('') +
    '</div></footer></main></body></html>';
}
function assTime(t) {
  const cs = Math.max(0, Math.round(t * 100));
  return Math.floor(cs / 360000) + ':' + String(Math.floor(cs / 6000) % 60).padStart(2,'0') +
    ':' + String(Math.floor(cs / 100) % 60).padStart(2,'0') + '.' + String(cs % 100).padStart(2,'0');
}
function captions(words) {
  const clean = s => String(s).replace(/[{}\\\r\n]/g, '').trim();
  const header = '[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 0\n' +
    '[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n' +
    'Style: Caption,Arial,62,&H00FFFFFF,&H00FFFFFF,&H00101A20,&H80101A20,-1,0,0,0,100,100,0,0,1,4,2,5,100,180,0,1\n' +
    '[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n';
  const lines = [];
  for (const group of wordGroups(words)) {
    group.forEach((word, active) => {
      const end = active + 1 < group.length ? group[active+1].start : word.end;
      if (end <= word.start) return;
      const text = group.map((w,i) => i === active
        ? '{\\c&H B5EF64&\\fscx106\\fscy106}'.replace('H ', 'H') + clean(w.word) + '{\\rCaption}'
        : clean(w.word)).join(' ');
      lines.push('Dialogue: 0,' + assTime(word.start) + ',' + assTime(end) +
        ',Caption,,0,0,0,,{\\an5\\pos(480,1370)}' + text);
    });
  }
  return header + lines.join('\n') + '\n';
}
async function fitBody(page, limit) {
  await page.evaluate(max => {
    const body = document.querySelector('.body'), title = document.querySelector('h1');
    const p = document.querySelector('p');
    let size = Number.parseFloat(getComputedStyle(title).fontSize);
    while (body.getBoundingClientRect().bottom > max && size > 42) {
      size -= 2; title.style.fontSize = size+'px';
      p.style.fontSize = Math.max(25, 37-(80-size)*0.35)+'px';
    }
  }, limit);
}
async function main() {
  const content = JSON.parse(fs.readFileSync(path.join(OUT,'content.json'),'utf8'));
  fs.mkdirSync(FRAMES, {recursive:true});
  const media = prepareReelMedia(ROOT);
  const voiceSeconds = duration(media.voice);
  const total = voiceSeconds + 0.6;
  const timeline = makeTimeline(content.scenes, total);
  const wordFile = path.join(OUT,'words.json');
  const raw = fs.existsSync(wordFile) ? JSON.parse(fs.readFileSync(wordFile,'utf8')) : null;
  const words = getWords(raw, content.script || content.hook, voiceSeconds);
  fs.writeFileSync(path.join(FRAMES,'captions.ass'), captions(words));
  const browser = await chromium.launch({headless:true,channel:process.env.PLAYWRIGHT_CHANNEL || undefined});
  try {
    const page = await browser.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1.5});
    for (let i=0; i<timeline.length; i++) {
      await page.setContent(html(content,timeline[i].scene,i,timeline.length), {waitUntil:'load'});
      await fitBody(page, 1170);
      await page.screenshot({path:path.join(FRAMES,'scene_'+i+'.png')});
    }
    await page.setViewportSize({width:1080,height:1350});
    const cover = {label:'FIELD NOTES',headline:content.topic,subtext:content.hook,
      steps:timeline[0].scene.steps,visual_type:timeline[0].scene.visual_type};
    await page.setContent(html(content,cover,0,1,true), {waitUntil:'load'});
    await fitBody(page, 1130);
    await page.screenshot({path:path.join(OUT,'post.png'), scale:'css'});
  } finally { await browser.close(); }

  // Round cumulative boundaries to frames, keeping the total duration stable.
  const manifest = [];
  timeline.forEach((part,i) => {
    const frames = Math.max(1, Math.round(part.end*FPS)-Math.round(part.start*FPS));
    const zoom = "zoompan=z='1.01+0.055*on/" + Math.max(1,frames-1) +
      "':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=" + videoSize + ":fps=30";
    const fade = ',fade=t=in:st=0:d=0.10:color=0x081722,fade=t=out:st=' +
      Math.max(0.1,(frames/FPS-0.10)).toFixed(3) + ':d=0.10:color=0x081722,format=yuv420p';
    run(['-loop','1','-framerate','30','-i',path.join(FRAMES,'scene_'+i+'.png'),
      '-filter_threads','1','-vf',zoom+fade,'-frames:v',String(frames),'-an',
      '-c:v','libx264','-threads','2','-preset','ultrafast','-crf','18','part_'+i+'.mp4'], FRAMES);
    manifest.push("file 'part_"+i+".mp4'");
  });
  fs.writeFileSync(path.join(FRAMES,'concat.txt'), manifest.join('\n')+'\n');
  const inputs = ['-f','concat','-safe','0','-i','concat.txt'];
  let next = 1;
  const filters = ['[0:v]subtitles=captions.ass[v]'];
  const audios = [];
  if (media.voice) {
    inputs.push('-i',media.voice);
    filters.push('['+next+':a]volume=0.95,apad[voice]');
    audios.push('[voice]'); next++;
  }
  inputs.push('-i',media.sfx);
  const tickIndex = next++;
  filters.push('['+tickIndex+':a]asplit='+timeline.length+timeline.map((_,i)=>'[t'+i+']').join(''));
  timeline.forEach((part,i) => {
    filters.push('[t'+i+']adelay='+Math.round(part.start*1000)+'|'+Math.round(part.start*1000)+',volume=0.22[s'+i+']');
    audios.push('[s'+i+']');
  });
  if (media.bed) {
    inputs.push('-stream_loop','-1','-i',media.bed);
    filters.push('['+next+':a]volume=0.07,afade=t=in:d=0.5,afade=t=out:st='+Math.max(0,total-0.6).toFixed(3)+':d=0.6[bed]');
    audios.push('[bed]');
  }
  filters.push(audios.join('')+'amix=inputs='+audios.length+':normalize=0,alimiter=limit=0.95[a]');
  run([...inputs,'-filter_complex_threads','1','-filter_complex',filters.join(';'),
    '-map','[v]','-map','[a]','-t',total.toFixed(3),'-c:v','libx264','-threads','2',
    '-preset','fast','-crf','22','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k',
    '-movflags','+faststart',path.join(OUT,'reel.mp4')], FRAMES);
  console.log('[ok] Rendered Reel and cover in output/');
}
main().catch(err => {console.error('[error]',err.message);process.exitCode=1;});
