import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT_DIR = path.resolve(__dirname, '..');
const CONTENT_PATH = path.join(ROOT_DIR, 'output', 'content.json');

function parseArgs(argv) {
  const opts = {
    engine: (process.env.RENDER_ENGINE || 'playwright').toLowerCase(),
    dryRun: false,
  };
  for (let i = 0; i < argv.length; i += 1) {
    if (argv[i] === '--engine' && argv[i + 1]) {
      opts.engine = argv[i + 1].toLowerCase();
      i += 1;
    } else if (argv[i] === '--dry-run') {
      opts.dryRun = true;
    }
  }
  return opts;
}

function runOrThrow(cmd, args, cwd = ROOT_DIR) {
  const res = spawnSync(cmd, args, { cwd, stdio: 'inherit' });
  if (res.status !== 0) {
    throw new Error(`${cmd} ${args.join(' ')} exited with code ${res.status ?? 'unknown'}`);
  }
}

function main() {
  const { engine, dryRun } = parseArgs(process.argv.slice(2));
  if (!fs.existsSync(CONTENT_PATH)) {
    throw new Error(`Missing ${CONTENT_PATH}. Run 'npm run generate' first.`);
  }

  console.log(`[render] Selected 9:16 engine: ${engine}`);
  if (dryRun) {
    console.log(`[dry-run] Verified content.json exists; skipping video rendering for engine '${engine}'.`);
    return;
  }

  if (engine === 'playwright') {
    runOrThrow('node', ['renderers/playwright/render_reel.mjs']);
    return;
  }

  if (engine === 'remotion') {
    const content = JSON.parse(fs.readFileSync(CONTENT_PATH, 'utf8'));
    const propsFile = path.join(ROOT_DIR, 'output', 'remotion-props.json');
    fs.writeFileSync(propsFile, JSON.stringify(content, null, 2), 'utf8');
    runOrThrow('npx', ['remotion', 'render', 'src/index.ts', 'TechReel', '../output/reel.mp4', `--props=${propsFile}`], path.join(ROOT_DIR, 'remotion'));
    return;
  }

  if (engine === 'blender') {
    runOrThrow('blender', ['--background', '--python', 'renderers/blender/render_scene.py']);
    return;
  }

  throw new Error(`Unknown RENDER_ENGINE '${engine}'. Use 'playwright', 'remotion', or 'blender'.`);
}

try {
  main();
} catch (err) {
  console.error(`[error] ${err.message}`);
  process.exit(1);
}
