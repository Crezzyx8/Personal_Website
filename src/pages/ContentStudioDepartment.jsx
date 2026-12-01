import { useCallback, useEffect, useState } from 'react'
import { Clapperboard, Megaphone, Sparkles, Download, Copy } from 'lucide-react'

const initial = {
  topic: '', audience: '', product: '', details: '', price: '', checkout_url: '',
  campaign: 'prelaunch', language: 'id', duration: 30, style: 'light',
}
const activeStatuses = ['queued', 'script', 'marketing', 'render']
const statusLabels = { queued: 'Antrean', script: 'Scriptwriter', marketing: 'Marketing & Sales', render: 'Video Producer', completed: 'Siap ditinjau', failed: 'Gagal' }
const formatDate = new Intl.DateTimeFormat('id-ID', { dateStyle: 'medium', timeStyle: 'short', timeZone: 'Asia/Jakarta' })
const endpoint = '/office-api/content/jobs'

function CopyText({ title, text }) {
  const [feedback, setFeedback] = useState('')
  async function copy() {
    try { await navigator.clipboard.writeText(text); setFeedback('Disalin') }
    catch { setFeedback('Pilih teks untuk menyalin manual.') }
  }
  return <div className="od-content-copy">
    <div className="od-content-copy-head"><strong>{title}</strong><button type="button" onClick={copy}><Copy size={14}/>{feedback || 'Salin'}</button></div>
    <pre>{text}</pre>
  </div>
}

function JobResult({ job }) {
  const marketing = job.marketing
  return <article className="od-results od-content-result" aria-live="polite">
    <div className="od-content-copy-head"><h3>{job.script?.title || job.brief.topic}</h3><span className="od-content-chip">{statusLabels[job.status] || job.status}</span></div>
    <p>{job.message}</p>
    {activeStatuses.includes(job.status) && <div className="od-content-progress" aria-label="Tahap produksi">
      {['queued', ...(job.brief.deliverable === 'video' ? ['script'] : []), 'marketing', ...(job.brief.deliverable === 'video' ? ['render'] : [])].map(stage =>
        <span key={stage} className={stage === job.status ? 'current' : ''}>{statusLabels[stage]}</span>)}
    </div>}
    {job.video_ready && <div className="od-content-video">
      <video controls playsInline preload="metadata" src={`${endpoint}/${job.id}/video`} aria-label="Preview video hasil produksi" />
      <div><a href={`${endpoint}/${job.id}/video`} download="filbert-content.mp4"><Download size={16}/> Download MP4</a>
      <p>{job.brief.duration} detik · 720 × 1280 · {job.renderer === 'remotion' ? 'Remotion' : 'FFmpeg'} · {job.audio_mode === 'local_voice' ? 'Narasi suara lokal + musik' : 'Caption + musik (voice lokal tidak tersedia)'}</p></div>
    </div>}
    {job.hooks?.length > 0 && <details className="od-content-detail"><summary>Hook yang dipilih</summary>
      {job.hooks.map((hook, i) => <p key={i}><strong>{i+1}.</strong> {hook.hook} {hook.score != null ? ` · skor heuristik ${hook.score}/100 (${hook.formula})` : ' · ranking model'}</p>)}
      <p>Skor hook bahasa Inggris dari YouTube Agent Skill bukan prediksi jumlah view.</p>
    </details>}
    {job.script?.scenes && <details className="od-content-detail"><summary>Storyboard & narasi</summary>
      {job.script.scenes.map((scene, i) => <CopyText key={i} title={`Scene ${i+1} · ${scene.headline}`} text={`${scene.caption}\nVisual: ${scene.points.join(' · ')}`}/>)}
    </details>}
    {marketing && <section className="od-content-marketing">
      <h3><Megaphone size={18}/> Marketing & Sales</h3>
      <p>Semua materi adalah draft. Periksa isi dan ketersediaan produk sebelum posting.</p>
      {marketing.threads.map((post,i) => <CopyText key={i} title={`Threads ${i+1} · ${['Edukasi','Value','CTA'][i]}`} text={post}/>)}
      <CopyText title="Caption TikTok" text={marketing.tiktok_caption}/>
      <CopyText title="Judul YouTube" text={marketing.youtube_title}/>
      <CopyText title="Deskripsi YouTube" text={marketing.youtube_description}/>
      <CopyText title="Balasan calon pembeli" text={marketing.sales_reply}/>
      {job.brief.campaign === 'live' && <CopyText title="Link checkout yang dimasukkan" text={job.brief.checkout_url}/>}
    </section>}
    {job.bundle_ready && <a className="od-content-download" href={`${endpoint}/${job.id}/bundle`} download><Download size={16}/> Download campaign ZIP</a>}
  </article>
}

export default function ContentStudioDepartment({ request, mode }) {
  const [form, setForm] = useState(initial)
  const [state, setState] = useState(null)
  const [connection, setConnection] = useState('Mengecek worker…')
  const [selected, setSelected] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const refresh = useCallback(async signal => {
    try {
      const data = await request('/content/jobs', null, signal)
      if (!Array.isArray(data.jobs)) throw new Error('Invalid jobs')
      if (!signal?.aborted) { setState(data); setConnection('') }
    } catch {
      if (!signal?.aborted) setConnection('Content worker belum terhubung. Pastikan backend terbaru berjalan.')
    }
  }, [request])
  useEffect(() => {
    const controller = new AbortController()
    let timer
    async function poll() {
      await refresh(controller.signal)
      if (!controller.signal.aborted) timer = setTimeout(poll, 4000)
    }
    poll()
    return () => { controller.abort(); clearTimeout(timer) }
  }, [refresh])
  const jobs = state?.jobs || []
  const current = jobs.find(job => job.id === selected) || jobs[0]
  const busy = Boolean(state?.busy || jobs.some(job => activeStatuses.includes(job.status)))
  const needVideo = mode === 'video'
  const canGenerate = Boolean(state?.ollama_ready && (!needVideo || state?.renderer_ready) && !connection && !busy)
  function update(key, value) { setForm(prev => ({ ...prev, [key]: value })) }
  function sample() {
    setForm({ ...initial, topic: '3 langkah sebelum apply kerja', audience: 'Mahasiswa dan fresh graduate Indonesia', product: 'AI Career Starter Kit',
      details: 'Rencana isi: template CV ATS, 50 prompt karier, panduan interview, cover letter, application tracker. Produk belum dirilis.', price: 'Rp49.000' })
  }
  async function submit(event) {
    event.preventDefault()
    setError(''); setSubmitting(true)
    try {
      const payload = { ...form, deliverable: mode }
      const job = await request('/content/jobs', payload)
      setSelected(job.id)
      await refresh()
    } catch (problem) { setError(problem.message) }
    finally { setSubmitting(false) }
  }
  return <>
    <div className="od-content-intro">
      <div><h2>{needVideo ? 'Original Content Studio' : 'Marketing & Sales Agent'}</h2>
      <p>{needVideo ? 'Brief → hook → storyboard → marketing → render MP4. Semua dijalankan oleh worker lokal.' : 'Buat tiga konten Threads, caption TikTok, judul/deskripsi YouTube, dan balasan sales dari satu brief.'}</p></div>
      <span className="od-content-chip"><Sparkles size={14}/> Local AI</span>
    </div>
    <p role="status">{connection || `Ollama ${state.ollama_model}: ${state.ollama_ready ? 'siap' : 'belum siap'} · Video renderer: ${state.renderer_ready ? 'terdeteksi' : 'belum siap'}`}</p>
    {!connection && !state?.ollama_ready && <p>Jalankan Ollama dengan model yang dikonfigurasi di worker.</p>}
    {!connection && needVideo && !state?.renderer_ready && <p>Siapkan FFmpeg dan FFprobe, lalu npm ci untuk Remotion atau instal Pillow dari requirements worker.</p>}
    <button type="button" onClick={sample}>Isi contoh AI Career Starter Kit</button>
    <form className="od-content-form" onSubmit={submit}>
      <label>Topik konten<input required minLength={3} maxLength={180} value={form.topic} onChange={e => update('topic', e.target.value)} placeholder="3 cara menyiapkan CV yang relevan" /></label>
      <label>Target audiens<input required minLength={3} maxLength={160} value={form.audience} onChange={e => update('audience', e.target.value)} placeholder="Fresh graduate Indonesia" /></label>
      <label>Produk (opsional jika edukasi)<input maxLength={120} required={form.campaign === 'live'} value={form.product} onChange={e => update('product', e.target.value)} placeholder="AI Career Starter Kit" /></label>
      <label>Detail / fakta penawaran<textarea rows={4} maxLength={1200} value={form.details} onChange={e => update('details', e.target.value)} placeholder="Manfaat, isi produk, fakta dan batasan yang boleh dipakai" /></label>
      <div className="od-content-form-grid">
        <label>Harga / rencana harga<input maxLength={60} value={form.price} onChange={e => update('price', e.target.value)} placeholder="Rp49.000" /></label>
        <label>Status campaign<select value={form.campaign} onChange={e => update('campaign', e.target.value)}><option value="prelaunch">Teaser / belum dijual</option><option value="live">Produk tersedia / siap jual</option></select></label>
      </div>
      {form.campaign === 'live' && <label>Link checkout HTTPS<input type="url" required maxLength={500} value={form.checkout_url} onChange={e => update('checkout_url', e.target.value)} placeholder="https://..." /></label>}
      <div className="od-content-form-grid">
        <label>Bahasa<select value={form.language} onChange={e => update('language', e.target.value)}><option value="id">Indonesia</option><option value="en">English</option></select></label>
        {needVideo && <><label>Durasi<select value={form.duration} onChange={e => update('duration', Number(e.target.value))}><option value={15}>15 detik</option><option value={30}>30 detik</option><option value={45}>45 detik</option></select></label>
        <label>Visual<select value={form.style} onChange={e => update('style', e.target.value)}><option value="light">Light / sage</option><option value="dark">Dark / emerald</option></select></label></>}
      </div>
      <button disabled={!canGenerate || submitting}>{needVideo ? <Clapperboard size={18}/> : <Megaphone size={18}/>} {busy ? 'Worker sedang bekerja' : submitting ? 'Menyiapkan job…' : needVideo ? 'Generate video + marketing' : 'Generate marketing'}</button>
      <p>Hasil tidak dipublikasikan otomatis. Lu tetap mengontrol kapan posting.</p>
    </form>
    {error && <p role="alert">{error}</p>}
    {jobs.length > 0 && <section className="od-content-history">
      <h3>Riwayat campaign</h3>
      <label>Pilih job<select value={current?.id || ''} onChange={e => setSelected(e.target.value)}>
        {jobs.map(job => <option key={job.id} value={job.id}>{formatDate.format(new Date(job.created))} · {job.brief.topic} · {statusLabels[job.status] || job.status}</option>)}
      </select></label>
      {current && <JobResult job={current}/>}
    </section>}
  </>
}
