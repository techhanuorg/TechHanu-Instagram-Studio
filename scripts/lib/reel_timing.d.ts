export interface Word {word: string; start: number; end: number}
export interface TimedScene<T> {scene: T; start: number; end: number}
export function makeTimeline<T>(scenes: T[], seconds: number): TimedScene<T>[];
export function getWords(raw: unknown, script: string, seconds: number): Word[];
export function wordGroups(words: Word[]): Word[][];
