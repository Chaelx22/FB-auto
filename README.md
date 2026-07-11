# AI Tech-Tips Video Pipeline (Facebook edition)

Fully automated pipeline: topic → AI script → voiceover → captions →
assembled video → thumbnail → Facebook Page video upload (unpublished, for your review).

Nothing in this repo holds your credentials — you provide your own keys
locally when you run it, and they never leave your machine.

## What you need to provide

| Thing | Where to get it | Goes in |
|---|---|---|
| Anthropic API key | console.anthropic.com → API Keys | `.env` |
| ElevenLabs API key + Voice ID | elevenlabs.io → Profile → API Keys, and Voice Library for the ID | `.env` |
| Facebook Page ID + Page Access Token | Meta for Developers (steps below) | `.env` |
| A background video loop (~30-60s, 1080x1920 or larger, seamless loop) | your own footage, or a royalty-free source like Pexels/Mixkit | `assets/backgrounds/loop_01.mp4` |
| A still frame from that loop (for thumbnails) | export one frame as a .jpg | `assets/backgrounds/loop_01_still.jpg` |

You'll also need an existing **Facebook Page** (not a personal profile — the Graph API only posts videos to Pages) that you're an admin of.

## Everything below runs in your browser — no local install needed

The pipeline runs two places:
- **GitHub Codespaces** — to test it interactively and grab your Facebook token
- **GitHub Actions** — to run it automatically on a schedule afterward

### 1. Create the repo
- Create a new (private) GitHub repo, e.g. `fb-pipeline`.
- Upload/push everything in this folder to it.

### 2. Open it in Codespaces
On your repo page: green **Code** button → **Codespaces** tab → **Create codespace on main**. This gives you a full VS Code + terminal in the browser, already checked out to your repo.

In the Codespaces terminal:
```bash
pip install -r requirements.txt
sudo apt-get update && sudo apt-get install -y ffmpeg
```

### 3. Set up API keys
```bash
cp .env.example .env
```
Open `.env` in the Codespaces editor and fill in your Anthropic and ElevenLabs keys (get them from console.anthropic.com and elevenlabs.io).

### 4. Get a Facebook Page Access Token
This is the part that lets uploads happen. Facebook's flow is simpler than YouTube's — no browser-login-per-run needed, just a long-lived token you generate once.

1. Go to [developers.facebook.com](https://developers.facebook.com) → **My Apps → Create App** → choose type "Business" → give it any name.
2. Once the app is created, go to **Tools → Graph API Explorer** (left sidebar, or top-level Tools menu).
3. In the Graph API Explorer: select your app from the dropdown, then **User or Page → get a User Access Token**, and check these permissions: `pages_show_list`, `pages_manage_posts`, `pages_read_engagement`.
4. Click **Generate Access Token**, log in and approve when prompted.
5. Still in Graph API Explorer, switch the token dropdown to your **Page** (not your user profile) — this gives you a **Page Access Token**.
6. This short-lived token expires in ~1-2 hours, so exchange it for a long-lived one: go to **Tools → Access Token Debugger**, paste your token, click **Extend Access Token**. This gives you one that lasts ~60 days.
7. Copy that long-lived token, and copy your Page ID (found on your Page's **About** section, or in the Graph API Explorer response).

> Note: even the "long-lived" token expires after ~60 days. When it does, the GitHub Actions run will fail with an auth error — just repeat steps 2-7 and update the `FB_PAGE_ACCESS_TOKEN` secret (step 7 below). If you want a token that never expires, look into creating a **System User** token in Meta Business Suite (Business Settings → System Users) — more setup, but permanent.

### 5. Add these to your local `.env`
```
FB_PAGE_ID=your_page_id
FB_PAGE_ACCESS_TOKEN=your_long_lived_token
```

### 6. Add your background asset + topics
Drop a looping video into `assets/backgrounds/loop_01.mp4` and a still frame into `assets/backgrounds/loop_01_still.jpg` (upload via the Codespaces file browser). Edit `config/topics.json` with your real topics.

Test end to end before automating anything:
```bash
python main.py --limit 1
```
Check `output/<topic-id>/` and your Meta Business Suite / Page's video library — it uploads **unpublished** so you can review before it goes live.

### 7. Turn on the scheduled automation (GitHub Actions)
In your repo (regular GitHub web UI, not Codespaces): **Settings → Secrets and variables → Actions → New repository secret**. Add each of these one at a time:
- `ANTHROPIC_API_KEY`
- `ELEVENLABS_API_KEY`
- `ELEVENLABS_VOICE_ID`
- `FB_PAGE_ID`
- `FB_PAGE_ACCESS_TOKEN`

The workflow file at `.github/workflows/pipeline.yml` is already set up to run daily and use these secrets. Once the secrets are added, it just works — check the **Actions** tab on your repo to see runs, trigger one manually ("Run workflow" button), or edit the cron schedule at the top of that file to change timing.

**Important:** videos still upload as unpublished by default (set in `src/upload_facebook.py`). I'd keep it that way even with the schedule running — check the Page's video library periodically and manually publish what's good. Fully unattended public posting is how Pages end up with a bad AI take live on their feed with nobody watching. Also remember: the access token expires roughly every 60 days and needs regenerating (step 4).

## File overview
```
fb-pipeline/
├── main.py                    # orchestrates the whole pipeline
├── config/topics.json         # your list of video topics
├── src/
│   ├── script_gen.py          # Claude API → script + metadata
│   ├── tts.py                 # ElevenLabs API → voiceover + timestamps
│   ├── captions.py            # timestamps → SRT captions
│   ├── assemble.py            # ffmpeg → final video
│   ├── thumbnail.py           # Pillow → thumbnail image
│   └── upload_facebook.py     # Facebook Graph API → upload
├── .github/workflows/
│   └── pipeline.yml           # GitHub Actions: runs main.py on a schedule
├── assets/backgrounds/        # your loop video + still frame go here
├── output/                    # generated videos/audio/captions land here
├── .env.example                # copy to .env and fill in your keys (local/Codespaces only)
├── .gitignore                 # keeps secrets and generated files out of git
└── requirements.txt
```
