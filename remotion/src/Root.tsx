import React from 'react';
import { Composition } from 'remotion';
import { TechReel, TechReelProps } from './TechReel';

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="TechReel"
      component={TechReel}
      durationInFrames={30 * 26}
      fps={30}
      width={1080}
      height={1920}
      defaultProps={{
        topic: 'Hidden GitHub Gem',
        repo_name: 'techhanuorg/TechHanu-Instagram-Studio',
        hook: 'Ye automation aapka 2 ghante bachayega!',
        scenes: [
          {
            label: 'HOOK',
            headline: 'Zero-Server IG Pipeline',
            subtext: 'Automated Reels with GitHub Actions',
            code: 'npm run pipeline:dry-run',
            duration_sec: 6,
          },
          {
            label: 'CTA',
            headline: 'Follow @techhanu.io',
            subtext: 'Comment REPO for source code!',
            code: 'github.com/techhanuorg',
            duration_sec: 5,
          },
        ],
      } satisfies TechReelProps}
    />
  );
};
