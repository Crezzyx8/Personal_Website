import React from 'react'
import { AbsoluteFill, Composition, interpolate, registerRoot, useCurrentFrame, useVideoConfig } from 'remotion'

const defaultProps = {
  title: 'AI Career Starter Kit',
  language: 'id',
  style: 'light',
  duration: 30,
  scenes: [
    { visual: 'hook', headline: 'CV udah siap?', caption: 'Cek CV sebelum mengirim lamaran.', points: ['Sesuai dengan lowongan'] },
    { visual: 'checklist', headline: 'Cek relevansi', caption: 'Pakai pengalaman nyata.', points: ['Skills', 'Project', 'Pengalaman'] },
    { visual: 'message', headline: 'Latihan interview', caption: 'Simulasikan pertanyaan dengan AI.', points: ['Ceritakan project kamu'] },
    { visual: 'product', headline: 'Satu paket', caption: 'Siapkan proses lamaran yang lebih rapi.', points: ['CV', 'Interview', 'Tracker'] },
    { visual: 'cta', headline: 'Mau update?', caption: 'Ketik KIT di komentar.', points: ['Follow untuk update'] },
  ],
}
const palette = {
  light: { bg: '#f3f6ed', card: '#fff', text: '#152f2a', accent: '#19795f', sub: '#57746d', border: '#d4e0d4', soft: '#dcebdd', warm: '#eacc91' },
  dark: { bg: '#101c1a', card: '#192e29', text: '#f4f9f3', accent: '#8df6c3', sub: '#a3c1b5', border: '#35504a', soft: '#254b3e', warm: '#d69b59' },
}
const lift = (f, at) => interpolate(f, [at, at + 13], [26, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })
const fade = (f, at) => interpolate(f, [at, at + 13], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })
function Avatar({ frame, pointing }) {
  const blink = frame % 112 < 4
  const bob = Math.sin(frame / 14) * 3
  const hand = pointing ? Math.sin(frame / 11) * 7 : 0
  return <svg viewBox="0 0 280 328" width="100%" height="100%" aria-hidden="true">
    <g transform={`translate(0 ${bob})`}>
      <ellipse cx="140" cy="309" rx="114" ry="15" fill="#a0bfb0" opacity=".28" />
      <path d="M54 235 Q75 211 106 202 L175 202 Q213 209 234 241 L241 307 H39 Z" fill="#247859" stroke="#153a30" strokeWidth="3"/>
      <path d="M101 202 L113 187 H169 L184 203 L163 239 L140 227 L117 240 Z" fill="#369e77" stroke="#153a30" strokeWidth="3"/>
      <rect x="117" y="177" width="45" height="39" rx="14" fill="#deaa82" stroke="#b97956" strokeWidth="2"/>
      <path d="M53 243 Q44 251 40 280 L69 298 L104 280 L88 260 Z" fill="#369e77" stroke="#153a30" strokeWidth="3"/>
      <rect x="88" y="269" width="41" height="25" rx="12" fill="#edb88f" stroke="#b97956" strokeWidth="2"/>
      <g transform={pointing ? `rotate(${hand} 213 248)` : undefined}>
        <path d={pointing ? 'M217 241 L249 214 L266 238 L242 278 L209 285 Z' : 'M214 237 L239 248 L245 285 L218 305 L195 281 Z'} fill="#369e77" stroke="#153a30" strokeWidth="3" />
        {pointing && <><rect x="241" y="185" width="25" height="44" rx="12" fill="#edb88f" stroke="#b97956" strokeWidth="2"/><rect x="247" y="161" width="12" height="44" rx="6" fill="#edb88f" stroke="#b97956" strokeWidth="2"/></>}
      </g>
      <rect x="160" y="255" width="34" height="32" rx="8" fill="#dcf6e5"/>
      <path d="M168 272 L175 279 L188 263" fill="none" stroke="#237e5b" strokeWidth="4" strokeLinecap="round"/>
      <path d="M119 236 L115 268 M162 236 L168 268" stroke="#dff5e9" strokeWidth="3" strokeLinecap="round"/>
      <ellipse cx="75" cy="124" rx="15" ry="24" fill="#dea37d" stroke="#aa6c50" strokeWidth="2"/>
      <ellipse cx="205" cy="124" rx="15" ry="24" fill="#dea37d" stroke="#aa6c50" strokeWidth="2"/>
      <rect x="79" y="48" width="122" height="146" rx="53" fill="#efbb91" stroke="#563d33" strokeWidth="2"/>
      <path d="M78 107 L75 67 Q72 39 101 34 Q105 13 135 28 Q160 12 178 35 Q209 34 209 70 L202 112 L192 78 Q177 62 154 69 Q132 58 107 74 L90 110 Z" fill="#26343b" stroke="#192a2e" strokeWidth="3"/>
      <path d="M98 51 Q124 32 147 48 M163 42 Q180 46 191 60" stroke="#4b6265" strokeWidth="3" strokeLinecap="round" fill="none"/>
      <path d="M94 107 Q109 98 125 107 M155 107 Q172 98 187 107" stroke="#26343b" strokeWidth="4" fill="none"/>
      <rect x="88" y="113" width="46" height="35" rx="11" fill="#f8ceaa" stroke="#254449" strokeWidth="3"/>
      <rect x="146" y="113" width="46" height="35" rx="11" fill="#f8ceaa" stroke="#254449" strokeWidth="3"/>
      <path d="M134 127 H146" stroke="#254449" strokeWidth="3"/>
      {blink ? <path d="M99 131 H124 M157 131 H182" stroke="#26343b" strokeWidth="3" /> : <><ellipse cx="113" cy="130" rx="7" ry="10" fill="#26343b"/><ellipse cx="169" cy="130" rx="7" ry="10" fill="#26343b"/><circle cx="115" cy="126" r="2.4" fill="white"/><circle cx="171" cy="126" r="2.4" fill="white"/></>}
      <path d="M141 135 L137 153 L145 156" fill="none" stroke="#b97956" strokeWidth="2"/>
      <ellipse cx="103" cy="157" rx="13" ry="5" fill="#e09a7f"/><ellipse cx="180" cy="157" rx="13" ry="5" fill="#e09a7f"/>
      <path d="M128 169 Q140 180 154 169" fill="none" stroke="#804536" strokeWidth="3" strokeLinecap="round"/>
    </g>
  </svg>
}
function Visual({ scene, c, frame }) {
  const card = { background: c.card, border: `2px solid ${c.border}`, borderRadius: 24, padding: 24 }
  const entries = scene.points || []
  return <div style={{ ...card, display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 14, minHeight: 300 }}>
    <div style={{ fontSize: 16, fontWeight: 800, color: c.accent, letterSpacing: 2, textTransform: 'uppercase' }}>{scene.visual === 'cta' ? 'NEXT STEP' : scene.visual === 'message' ? 'EXAMPLE' : scene.visual === 'product' ? 'PRODUCT' : 'KEY POINT'}</div>
    {entries.map((point, i) => <div key={`${i}-${point}`} style={{ opacity: fade(frame, 7 + i * 6), transform: `translateY(${lift(frame, 7+i*6)}px)`, background: c.soft, padding: 18, borderRadius: 17, color: c.text, fontWeight: 700, fontSize: point.length > 42 ? 27 : 32, wordBreak: 'break-word', display: 'flex', alignItems: 'center', gap: 14 }}>
      <span style={{ borderRadius: 11, background: c.accent, color: c.bg, fontSize: 22, width: 36, height: 36, flex: '0 0 36px', display: 'grid', placeItems: 'center' }}>{scene.visual === 'checklist' ? '✓' : String(i+1).padStart(2,'0')}</span>
      <span>{point}</span>
    </div>)}
  </div>
}
function ContentVideo({ title, duration, style, language, scenes }) {
  const frame = useCurrentFrame()
  const { fps, durationInFrames } = useVideoConfig()
  const c = palette[style] || palette.light
  const per = (duration * fps) / scenes.length
  const i = Math.min(scenes.length-1, Math.floor(frame/per))
  const local = frame - i*per
  const scene = scenes[i]
  const headlineSize = scene.headline.length > 46 ? 47 : scene.headline.length > 27 ? 54 : 65
  return <AbsoluteFill style={{ padding: '55px 38px 50px', background: c.bg, color: c.text, fontFamily: 'Arial, sans-serif', display: 'flex', flexDirection: 'column', gap: 22 }}>
    <div style={{ display: 'flex', alignItems: 'center', gap: 12, fontSize: 20, fontWeight: 800 }}>
      <span style={{ background: c.accent, color: c.bg, borderRadius: 12, padding: '10px 13px' }}>F.</span><span>FILBERT CONTENT STUDIO</span><span style={{ marginLeft: 'auto', fontSize: 15, color: c.sub }}>{String(i+1).padStart(2,'0')} / {scenes.length}</span>
    </div>
    <div style={{ height: 6, background: c.border, borderRadius: 30 }}><div style={{ height: 6, background: c.accent, borderRadius: 30, width: `${100 * frame / durationInFrames}%` }} /></div>
    <div style={{ minHeight: 190, transform: `translateY(${lift(local,0)}px)`, opacity: fade(local,0), fontSize: headlineSize, fontWeight: 900, lineHeight: 1.06, letterSpacing: '-2px', overflowWrap: 'anywhere' }}>{scene.headline}</div>
    <Visual scene={scene} c={c} frame={local}/>
    <div style={{ display: 'flex', background: c.soft, borderRadius: 26, minHeight: 345, alignItems: 'center', padding: '10px 18px', gap: 15, marginTop: 'auto', marginBottom: 16 }}>
      <div style={{ width: 260, flex: '0 0 260px' }}><Avatar frame={frame} pointing={i % 2 === 0}/></div>
      <div style={{ flex: 1, minWidth: 0, opacity: fade(local, 4), transform: `translateY(${lift(local,4)}px)` }}>
        <div style={{ color: c.sub, fontSize: 15, fontWeight: 800, marginBottom: 14 }}>{language === 'id' ? 'TIPS & UPDATE' : 'TIPS & UPDATES'}</div>
        <div style={{ fontSize: scene.caption.length > 95 ? 24 : scene.caption.length > 65 ? 28 : 34, fontWeight: 800, lineHeight: 1.24, overflowWrap: 'anywhere' }}>{scene.caption}</div>
      </div>
    </div>
    <div style={{ color: c.sub, fontSize: 15, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{title}</div>
  </AbsoluteFill>
}
function Root() {
  return <Composition id="ContentVideo" component={ContentVideo} durationInFrames={720} fps={24} width={720} height={1280}
    defaultProps={defaultProps} calculateMetadata={({ props }) => ({ durationInFrames: props.duration * 24 })} />
}
registerRoot(() => <React.Fragment><Root/></React.Fragment>)
