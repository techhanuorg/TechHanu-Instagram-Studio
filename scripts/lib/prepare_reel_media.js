import fs from 'node:fs';
import path from 'node:path';

export function prepareReelMedia(root) {
  const dir = path.join(root, 'remotion', 'public');
  fs.mkdirSync(dir, {recursive: true});
  const voice = path.join(root, 'output', 'voiceover.mp3');
  const hasVoice = fs.existsSync(voice);
  if (hasVoice) fs.copyFileSync(voice, path.join(dir, 'voiceover.mp3'));
  const bed = ['bed.ogg', 'bed.mp3'].map(n => path.join(root, 'assets', 'audio', n))
    .find(p => fs.existsSync(p));
  const bedName = bed ? path.basename(bed) : null;
  if (bed) fs.copyFileSync(bed, path.join(dir, bedName));
  const portrait = path.join(root, 'assets', 'founder.jpg');
  const founderName = fs.existsSync(portrait) ? 'founder.jpg' : null;
  if (founderName) fs.copyFileSync(portrait, path.join(dir, founderName));
  // Original, short interface tick. No external sound samples.
  const rate = 44100, count = Math.floor(rate * 0.18);
  const wav = Buffer.alloc(44 + count * 2);
  wav.write('RIFF', 0); wav.writeUInt32LE(36 + count * 2, 4);
  wav.write('WAVEfmt ', 8); wav.writeUInt32LE(16, 16);
  wav.writeUInt16LE(1, 20); wav.writeUInt16LE(1, 22);
  wav.writeUInt32LE(rate, 24); wav.writeUInt32LE(rate * 2, 28);
  wav.writeUInt16LE(2, 32); wav.writeUInt16LE(16, 34);
  wav.write('data', 36); wav.writeUInt32LE(count * 2, 40);
  for (let i = 0; i < count; i++) {
    const t = i / rate, env = Math.sin(Math.PI * i / count) ** 2;
    const phase = 2 * Math.PI * (820 * t + 700 * t * t);
    wav.writeInt16LE(Math.round(3200 * env * Math.sin(phase)), 44 + i * 2);
  }
  const sfx = path.join(dir, 'tick.wav');
  fs.writeFileSync(sfx, wav);
  return {dir, voice: hasVoice ? voice : null, bed, bedName, founderName, sfx};
}
