import React from 'react';
import {Composition} from 'remotion';
import {TechReel, TechReelProps} from './TechReel';

export const RemotionRoot: React.FC = () => <Composition
  id="TechReel" component={TechReel} durationInFrames={780} fps={30} width={1080} height={1920}
  defaultProps={{
    topic:'Missed cafe enquiries', repo_name:'TechHanu', hook:'Busy hour mein enquiry miss?',
    script:'Busy hour mein enquiry miss? WhatsApp pe pehla reply automate karo.',
    audioDuration:25,
    scenes:[
      {label:'HOOK',headline:'Busy hour mein enquiry miss?',subtext:'Cafe owners, ye dekho.',duration_sec:2},
      {label:'FLOW',headline:'Reply aur route karo',subtext:'Team ko next step milta hai.',duration_sec:20,
        visual_type:'whatsapp',steps:['Customer enquiry','Welcome reply','Staff handoff']},
      {label:'CTA',headline:"Comment or DM 'DEMO'",subtext:'See the workflow.',duration_sec:3}
    ]
  } satisfies TechReelProps}
  calculateMetadata={({props})=>({durationInFrames:Math.max(1,Math.round(((props.audioDuration || 25)+0.6)*30))})}
/>;
