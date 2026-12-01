# Filbert AI Office — Original Content & Marketing

This upgrade stays within **Content Studio**. The existing YouTube clipping, Trading Research and Digital Products flows remain available.

## What runs locally

- Ollama (existing default model `qwen3:4b`) generates structured hook options, a five-scene storyboard, copy and marketing drafts. The upstream MIT YouTube Agent Skill's `yt-script` hook scoring code is vendored in `worker/vendor/youtube-agent-skill`: English hooks have heuristic scores; Indonesian hooks use model ranking because the upstream scorer is English-specific. The website is an adapted local workflow, not a remote Claude Code/Codex session and not all eleven upstream commands.
- Remotion renders a deterministic, original animated avatar and UI-style visual cards. If the browser fails, the worker falls back to a Pillow/FFmpeg motion-graphics template. Set OFFICE_CONTENT_RENDERER=ffmpeg to choose the browser-free renderer directly. The model generates only JSON data, never executable code or arbitrary shell commands.
- FFmpeg mixes a locally generated instrumental and, when a matching Windows offline System.Speech voice is installed, synthesizes narration. If not available or too long for the selected timing, output retains captions and music (no paid API).
- The owner reviews the drafts and downloads MP4 or a ZIP containing the script and marketing copy. Nothing in this new workflow uploads automatically.
- No new paid service or API key is required. Remotion's free license applies to eligible individual use. Internet may be required for installation, the first Remotion browser download, and accessing the existing website.

## Windows setup (one time, then just use the website)

Open PowerShell in the updated project.

```powershell
npm.cmd ci
worker\.venv\Scripts\python.exe -m pip install -r worker\requirements.txt
ollama list
ollama pull qwen3:4b
ffmpeg -version
ffprobe -version
```

Skip the model pull if it already exists; if another model is configured in `OFFICE_OLLAMA_MODEL`, use that model. Keep Ollama running locally. Ensure Google Chrome is installed or allow Remotion to obtain its own browser on the first render. To explicitly point to a working browser executable, set `OFFICE_CHROME_PATH` in the worker environment, e.g. a valid local Chrome path.

### Local development

Run `start-office.bat` to start the local worker and Vite dashboard, then open `http://localhost:5173/ai-office`. The script now starts `office_app:app` and Vite proxies `/office-api` to port 8765.

### Access from the existing public website

The existing `vercel.json` forwards `/office-api` to the configured Cloudflare worker hostname. To use the new frontend through the website, update the frontend deployment to this version **and** update/restart the worker on the laptop running that tunnel. It is not enough to deploy only the React frontend.

```powershell
npm.cmd ci
npm.cmd run build
```

Start the updated `office_app:app` with the existing secure web-mode configuration (`OFFICE_SERVE_WEB=1` and the existing owner password set privately in the environment), and keep Ollama, the worker and the tunnel online. Do not expose the unauthenticated local-development worker over the tunnel. Do not commit credentials, generated assets or models. The public web path uses the existing protected router dependencies.

## Daily use

1. Open the AI Office and select **Content Studio → Original Video**.
2. Fill in topic, audience, product facts and campaign status; or use **Isi contoh AI Career Starter Kit**. The example is explicitly prelaunch, not a claim of availability.
3. Choose Indonesian or English, duration (15/30/45s) and visual style; click **Generate video + marketing**.
4. Wait for the status to complete. Check the preview, storyboard, Threads posts and captions. Download MP4 or the campaign ZIP.
5. To generate only sales/marketing drafts without rendering, select **Marketing & Sales** and click **Generate marketing**.
6. For a live campaign, confirm the product exists and include its real HTTPS checkout link. Review copy before publishing. Manual uploads are free and prevent accidental posting.

Generated job data is retained in `worker/data/content` and excluded from git. One shared worker lock prevents parallel video/model tasks. Interrupted jobs are marked failed after restart. The service runs one local worker process, not multiple Uvicorn workers.

## Tests

```powershell
npm.cmd run build
worker\.venv\Scripts\python.exe -m pip install httpx
$env:PYTHONPATH = 'worker'
worker\.venv\Scripts\python.exe -m unittest discover -s worker/tests -v
```

The tests mock Ollama and rendering for repeatable API/queue validation; the default Remotion render requires Node and a working Chrome/Chromium. The tested browser-free fallback requires Pillow, FFmpeg and FFprobe. On a machine without a matching Windows installed voice, narration is not generated; the ZIP includes the script.
