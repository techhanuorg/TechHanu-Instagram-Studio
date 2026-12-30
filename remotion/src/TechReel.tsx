import React from 'react';
import {AbsoluteFill, Audio, Img, Sequence, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {makeTimeline, getWords, wordGroups, Word} from '../../scripts/lib/reel_timing.js';

export interface ReelScene {
  label: string;
  headline: string;
  subtext: string;
  code?: string;
  duration_sec: number;
  visual_type?: string;
  steps?: string[];
}
export interface TechReelProps {
  topic: string;
  repo_name: string;
  hook: string;
  script?: string;
  scenes: ReelScene[];
  audioSrc?: string;
  bedSrc?: string;
  sfxSrc?: string;
  founderSrc?: string;
  audioDuration?: number;
  words?: Word[];
}

const mint = '#64efb5';
const clamp = {extrapolateLeft:'clamp', extrapolateRight:'clamp'} as const;

const SceneSlide: React.FC<{scene: ReelScene; index: number; count: number; founderSrc?: string}> =
  ({scene, index, count, founderSrc}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const entrance = spring({frame, fps, config:{damping:19, stiffness:180}});
  const steps = (scene.steps || []).slice(0, 3);
  const kind: Record<string,string> = {whatsapp:'WhatsApp workflow',pos:'POS workflow',checklist:'Quick checklist',text:'Workflow preview'};
  return <AbsoluteFill style={{
    background:'radial-gradient(ellipse at 90% 15%, #18564f, #081722 65%)',
    color:'#f4f8fa', fontFamily:'Arial, sans-serif', padding:'78px 76px 120px',
    opacity:index===0?1:interpolate(frame,[0,5],[0,1],clamp)
  }}>
    <AbsoluteFill style={{opacity:0.12,backgroundImage:'linear-gradient(#6c9b9b 1px,transparent 1px),linear-gradient(90deg,#6c9b9b 1px,transparent 1px)',backgroundSize:'78px 78px'}}/>
    <div style={{display:'flex',justifyContent:'space-between',alignItems:'center',borderBottom:'1px solid #39615e',paddingBottom:28}}>
      <div style={{fontSize:42,fontWeight:900,letterSpacing:-2}}>Tech<span style={{color:mint}}>Hanu</span></div>
      <div style={{color:mint,fontSize:23,fontWeight:700}}>@techhanu.io</div>
    </div>
    <div style={{position:'absolute',top:280,left:76,right:76,opacity:interpolate(frame,[0,5],[0.2,1],clamp),
      transform:'translateY('+((1-entrance)*22)+'px) scale('+(0.98+0.02*entrance+Math.min(frame,100)*0.0002)+')'}}>
      <div style={{fontSize:25,color:mint,letterSpacing:4,fontWeight:700}}>{scene.label}</div>
      <div style={{fontSize:index===0?86:72,fontWeight:900,lineHeight:1.04,letterSpacing:-4,margin:'28px 0'}}>{scene.headline}</div>
      <div style={{fontSize:36,lineHeight:1.25,color:'#bfd4d9'}}>{scene.subtext}</div>
      {index===0 && founderSrc ? <Img src={staticFile(founderSrc)} style={{width:270,height:360,objectFit:'cover',borderRadius:30,marginTop:34,border:'2px solid '+mint}}/> :
        steps.length>0 ? <div style={{marginTop:34,border:'1px solid #42666a',background:'#102c38',borderRadius:30,padding:'28px 34px'}}>
          <div style={{fontSize:24,color:mint,fontWeight:700,letterSpacing:2,borderBottom:'1px solid #385764',paddingBottom:18}}>
            {kind[scene.visual_type || ''] || 'Quick checklist'}
          </div>
          {steps.map((step,i)=><div key={i} style={{display:'flex',gap:22,alignItems:'center',padding:'20px 0',
            fontSize:30,borderBottom:i<steps.length-1?'1px solid #31505a':undefined,
            opacity:interpolate(frame,[i*3,i*3+5],[0.2,1],clamp)}}>
            <span style={{fontSize:21,color:mint}}>{scene.visual_type==='whatsapp'?'●':String(i+1).padStart(2,'0')}</span>
            <b>{step}</b>
          </div>)}
        </div> : null}
    </div>
    <div style={{position:'absolute',bottom:120,left:76,right:76,display:'flex',gap:12}}>
      {Array.from({length:count},(_,i)=><div key={i} style={{height:5,flex:1,borderRadius:5,background:i<=index?mint:'#35505a'}}/>)}
    </div>
  </AbsoluteFill>;
};

export const TechReel: React.FC<TechReelProps> = ({scenes, script, hook, audioSrc, bedSrc, sfxSrc, founderSrc, audioDuration, words}) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const seconds = audioDuration || scenes.reduce((n,s)=>n+(s.duration_sec || 5),0);
  const timeline = makeTimeline(scenes, seconds + 0.6);
  const groups = wordGroups(getWords(words, script || hook, seconds));
  const group = groups.find(g => frame/fps >= g[0].start && frame/fps < g[g.length-1].end);
  return <AbsoluteFill style={{background:'#081722'}}>
    {timeline.map((part,i)=>{
      const from = Math.round(part.start*fps);
      const end = Math.min(durationInFrames,Math.round(part.end*fps)+5);
      return <Sequence key={i} from={from} durationInFrames={Math.max(1,end-from)}>
        <SceneSlide scene={part.scene} index={i} count={timeline.length} founderSrc={founderSrc}/>
      </Sequence>;
    })}
    {group && <div style={{position:'absolute',top:1290,left:90,right:180,minHeight:130,display:'flex',
      flexWrap:'wrap',justifyContent:'center',alignContent:'center',gap:'8px 12px',pointerEvents:'none'}}>
      {group.map((w,i)=>{
        const active = frame/fps >= w.start && frame/fps < (group[i+1]?.start ?? w.end);
        const pop = active ? interpolate(frame-w.start*fps,[0,3],[1.06,1],clamp) : 1;
        return <span key={i} style={{fontFamily:'Arial,sans-serif',fontWeight:900,fontSize:62,lineHeight:1.13,
          color:active?'#081722':'white',background:active?mint:'#081722dd',padding:'4px 10px',
          borderRadius:12,transform:'scale('+pop+')',textShadow:active?undefined:'0 2px 4px #0008'}}>{w.word}</span>;
      })}
    </div>}
    {audioSrc && <Audio src={staticFile(audioSrc)}/>}
    {bedSrc && <Audio src={staticFile(bedSrc)} loop volume={f=>0.07*Math.min(1,f/15,Math.max(0,(durationInFrames-f)/18))}/>}
    {sfxSrc && timeline.map((p,i)=><Sequence key={i} from={Math.round(p.start*fps)} durationInFrames={6}>
      <Audio src={staticFile(sfxSrc)} volume={0.22}/>
    </Sequence>)}
  </AbsoluteFill>;
};
