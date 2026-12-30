// Shared timing for the Playwright and Remotion renderers.
export function makeTimeline(input, seconds) {
  const scenes = (Array.isArray(input) ? input : []).slice(0, 6);
  if (!scenes.length) throw new Error('At least one scene is required');
  const total = Math.max(1, Number(seconds) || 20);
  if (scenes.length === 1) return [{scene: scenes[0], start: 0, end: total}];
  const first = Math.min(2.2, total * 0.22);
  const last = Math.min(2.4, total * 0.22);
  const middle = scenes.slice(1, -1);
  const weights = middle.map(s => Math.max(1, Number(s.duration_sec) || 4));
  const sum = weights.reduce((a, b) => a + b, 0);
  if (!middle.length) return [
    {scene: scenes[0], start: 0, end: total * 0.55},
    {scene: scenes[1], start: total * 0.55, end: total}
  ];
  let cursor = first;
  const result = [{scene: scenes[0], start: 0, end: first}];
  middle.forEach((scene, i) => {
    const end = cursor + (total - first - last) * weights[i] / sum;
    result.push({scene, start: cursor, end});
    cursor = end;
  });
  result.push({scene: scenes.at(-1), start: cursor, end: total});
  return result;
}

export function getWords(raw, script, seconds) {
  if (Array.isArray(raw) && raw.length && raw.every(w =>
    typeof w.word === 'string' && Number.isFinite(w.start) &&
    Number.isFinite(w.end) && w.end > w.start && w.start >= 0)) {
    return raw.filter(w => w.start < seconds).map(w => ({...w, end: Math.min(w.end, seconds)}));
  }
  const tokens = String(script || '').trim().split(/\s+/).filter(Boolean);
  const weight = tokens.map(w => Math.max(2, w.length));
  const sum = weight.reduce((a, b) => a + b, 0);
  let cursor = 0;
  return tokens.map((word, i) => {
    const start = cursor;
    cursor += seconds * weight[i] / sum;
    return {word, start, end: cursor};
  });
}

export function wordGroups(words) {
  const groups = [];
  for (let i = 0; i < words.length; i += 4) groups.push(words.slice(i, i + 4));
  return groups;
}
