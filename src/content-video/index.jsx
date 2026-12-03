import React from 'react'
import { AbsoluteFill, Composition, registerRoot, useCurrentFrame } from 'remotion'

const defaultProps = {
  title: 'AI Career Starter Kit', language: 'id', style: 'dark', duration: 30,
  scenes: [
    { visual: 'hook', headline: 'CV udah siap?', caption: 'Cek CV sebelum mengirim lamaran.', points: ['Sesuai dengan lowongan'] },
    { visual: 'checklist', headline: 'Cek relevansi', caption: 'Pakai pengalaman nyata.', points: ['Skills', 'Project', 'Pengalaman'] },
    { visual: 'message', headline: 'Latihan interview', caption: 'Simulasikan pertanyaan dengan AI.', points: ['Ceritakan project kamu'] },
    { visual: 'product', headline: 'Satu paket', caption: 'Siapkan proses lamaran yang lebih rapi.', points: ['CV', 'Interview', 'Tracker'] },
    { visual: 'cta', headline: 'Mau update?', caption: 'Ketik KIT di komentar.', points: ['Follow untuk update'] },
  ],
}
const accents = ['#c8f66d', '#b7a4ff', '#6ce8e2', '#ffc46c', '#ff95c2']
const darkTops = ['#172642', '#282045', '#143a3b', '#34292e', '#392339']
const lightTops = ['#f0f6d9', '#ece5ff', '#dbf3ef', '#fff0d6', '#f8e0ed']
const ease = t => 1 - Math.pow(1 - Math.max(0, Math.min(1, t)), 3)

function Hero({ kind, frame, duration, accent, dark }) {
  const s = (.58 + .42 * ease(frame/14)) * (1 + .055*Math.sin(frame/7))
  const ink = '#10202a'
  const pos = frame/duration
  const rings = dark ? '#314552' : '#9aa6a7'
  return <svg width="620" height="400" viewBox="-310 -200 620 400" style={{overflow:'visible'}}>
    <g transform={`translate(0 ${7*Math.sin(frame/9)}) scale(${s})`}>
      {[0,1,2].map(j=><circle key={j} r={151+26*j+7*Math.sin(frame/13+j)} stroke={rings} strokeWidth="2" fill="none"/>)}
      {Array.from({length:5},(_,j)=>{const a=frame/31+j*2*Math.PI/5;return <circle key={j} cx={202*Math.cos(a)} cy={179*Math.sin(a)} r="5" fill={accent}/>})}
      {kind==='hook' && <><circle r="125" fill={accent}/><path d="M-22 -104L-89 15H-12L-33 103L93 -36H14L40 -104Z" fill={ink}/>{[0,1,2,3].map(j=>{const a=j*Math.PI/2+frame/50;return <g key={j} transform={`translate(${147*Math.cos(a)} ${147*Math.sin(a)})`}><path d="M-10 0H10M0 -10V10" stroke={accent} strokeWidth="4" strokeLinecap="round"/></g>})}</>}
      {kind==='checklist' && <><rect x="-125" y="-154" width="250" height="308" rx="25" fill={accent}/><rect x="-106" y="-132" width="212" height="264" rx="18" fill="white"/><rect x="-66" y="-163" width="132" height="41" rx="14" fill={ink}/>{[0,1,2].map(j=><g key={j} transform={`translate(0 ${-79+j*70})`}><rect x="-81" width="39" height="39" rx="10" fill={frame>=7+j*9?accent:'#e1e7e8'}/>{frame>=7+j*9&&<path d="M-71 20l10 10 13 -21" stroke={ink} strokeWidth="6" fill="none" strokeLinecap="round" strokeLinejoin="round"/>}<rect x="-26" y="8" width={91-j*10} height="12" rx="6" fill={ink}/><rect x="-26" y="26" width="63" height="7" rx="3" fill="#a5b3b4"/></g>)}</>}
      {kind==='message' && <><rect x="-174" y="-118" width="255" height="131" rx="27" fill={accent}/><path d="M-139 0v37l39 -34" fill={accent}/>{[0,1,2].map(j=><circle key={j} cx={-122+50*j} cy={-53+Math.sin(frame/5+j)*4} r="14" fill={ink}/>)}<g transform={`translate(${20*(1-ease((frame-5)/12))} 0)`}><rect x="-60" y="23" width="234" height="125" rx="26" fill="white"/><path d="M140 140v40l-36 -40" fill="white"/>{[0,1,2].map(j=><rect key={j} x="-34" y={51+j*27} width={158*Math.max(.12,ease((frame-11-6*j)/14))} height="9" rx="4" fill={ink}/>)}</g></>}
      {kind==='product' && <>{[2,1,0].map(j=>{const a=ease((frame-(2-j)*4)/13),x=-126+j*32*a,y=-122-j*26*a;return <g key={j} transform={`translate(${x} ${y})`}><rect width="253" height="258" rx="24" fill={j===0?accent:'white'} stroke={ink} strokeWidth="3"/>{j===0&&<><rect x="28" y="31" width="57" height="57" rx="15" fill={ink}/><path d="M43 58l12 12 17 -23" stroke={accent} strokeWidth="6" fill="none" strokeLinecap="round"/>{[0,1,2].map(k=><rect key={k} x="29" y={114+k*35} width={192-k*23} height="13" rx="6" fill={ink}/>)}</>}</g>})}</>}
      {kind==='cta' && <><circle r={145+16*Math.sin(frame/6)} fill="none" stroke={accent} strokeWidth="5"/><circle r="117" fill={accent}/><path d="M-58 0H53M13 -47L65 0L13 47" stroke={ink} strokeWidth="21" strokeLinecap="round" strokeLinejoin="round" fill="none"/>{Array.from({length:9},(_,j)=>{const a=j*2*Math.PI/9,r=154+34*((pos+j/9)%1);return <circle key={j} cx={r*Math.cos(a)} cy={r*Math.sin(a)} r="5" fill={accent}/>})}</>}
    </g>
  </svg>
}
function ContentVideo({ duration, style, scenes, scene_frames }) {
  const frame = useCurrentFrame()
  const total = duration * 24
  const lengths = scene_frames || scenes.map((_,i)=>Math.floor((i+1)*total/scenes.length)-Math.floor(i*total/scenes.length))
  let i=0, start=0
  while(i<scenes.length-1 && frame>=start+lengths[i]){start+=lengths[i];i++}
  const local=frame-start, scene=scenes[i], dark=style==='dark', accent=accents[i%5]
  const ink=dark?'#f9fbff':'#182331', plate=dark?'#172231':'#ffffff'
  const titleSize=scene.headline.length>52?43:scene.headline.length>34?52:scene.headline.length>21?62:75
  return <AbsoluteFill style={{background:`linear-gradient(180deg, ${(dark?darkTops:lightTops)[i]} 0%, ${dark?'#0b111b':'#f6f5f0'} 100%)`,fontFamily:'Arial, sans-serif',color:ink,overflow:'hidden'}}>
    <div style={{position:'absolute',left:54,top:68,width:612,display:'flex',gap:13}}>
      {scenes.map((_,j)=><div key={j} style={{flex:1,height:8,background:dark?'#68737a':'#c8cdd0',borderRadius:8,overflow:'hidden'}}><div style={{width:`${j<i?100:j===i?Math.max(1,100*local/lengths[i]):0}%`,height:8,background:dark?accent:'#243747'}}/></div>)}
    </div>
    <div style={{position:'absolute',left:54,top:122+28*(1-ease(local/12)),width:612,maxHeight:166,textAlign:'center',fontSize:titleSize,fontWeight:900,lineHeight:1.06,letterSpacing:-2,overflowWrap:'anywhere',overflow:'hidden'}}>{scene.headline}</div>
    <div style={{position:'absolute',left:50,top:308}}><Hero kind={scene.visual} frame={local} duration={lengths[i]} accent={accent} dark={dark}/></div>
    {scene.points.map((point,j)=>{
      const a=ease((local-4-j*5)/11)
      return <div key={j} style={{position:'absolute',left:53,top:749+j*73,width:614,height:62,boxSizing:'border-box',padding:'10px 13px',background:plate,borderRadius:16,opacity:local<4+j*5?0:1,transform:`translateX(${(1-a)*110*(j%2===0?-1:1)}px)`,display:'flex',alignItems:'center',gap:15,fontWeight:800,fontSize:point.length>42?22:28,overflow:'hidden'}}><span style={{width:42,height:42,flexShrink:0,display:'grid',placeItems:'center',background:accent,color:'#182331',borderRadius:12,fontSize:25}}>{j+1}</span><span style={{lineHeight:1.1,overflowWrap:'anywhere'}}>{point}</span></div>
    })}
    <div style={{position:'absolute',left:54,top:989,width:612,height:155,boxSizing:'border-box',background:'#101923',borderRadius:25,padding:20,color:'white'}}>
      <div style={{height:7,width:`${Math.max(.5,100*local/lengths[i])}%`,background:accent,borderRadius:5}}/>
      <div style={{textAlign:'center',marginTop:15,fontSize:scene.caption.length>95?27:scene.caption.length>60?32:38,fontWeight:800,lineHeight:1.14,overflowWrap:'anywhere',maxHeight:100,overflow:'hidden'}}>{scene.caption}</div>
    </div>
    {local<7 && <div style={{position:'absolute',top:80,bottom:115,left:0,width:104*(1-ease(local/7)),background:accent,clipPath:'polygon(0 0,100% 0,65% 100%,0 100%)'}}/>}
  </AbsoluteFill>
}
function Root(){
  return <Composition id="ContentVideo" component={ContentVideo} durationInFrames={720} fps={24} width={720} height={1280}
    defaultProps={defaultProps} calculateMetadata={({props})=>({durationInFrames:props.duration*24})}/>
}
registerRoot(()=> <React.Fragment><Root/></React.Fragment>)
