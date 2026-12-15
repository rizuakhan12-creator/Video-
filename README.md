# Fantasy Nature AI Studio

Generate vertical Hindi fantasy shorts with GitHub Actions. Start with the [Bengali guide](SETUP_BENGALI.md). No credentials are needed for the offline demo. Live generation and public posting require separate owner setup. Scheduling, Pages, public covers and automatic publication are off initially.

## First run

1. Enable Actions and permit workflow writes to the dedicated `studio-state` branch. Keep `main` and workflow edits restricted to trusted maintainers. Never run untrusted code with production secrets.
2. Open [Generate Reels](https://github.com/rizuakhan12-creator/Video-/actions/workflows/generate-reels.yml), select **Run workflow**, branch **main**, mode **test**, duration **60**, then run. Download **reel-RUN_ID** under Artifacts. Unzip and play `reel.mp4`. Inspect `hi.srt`, `hi.ass`, `cover.jpg` and `plan.json`. Test videos cannot be posted by this workflow.
3. For local use on Ubuntu with Python 3.11+, Node and Git installed, run from a clean checkout.

```sh
sudo apt-get update
sudo apt-get install -y espeak-ng fonts-noto-core ffmpeg
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt pytest pyyaml
python -m pytest -q
node --test tests/dashboard.test.cjs
MODE=test SECONDS_VIDEO=60 python -m app.main
```

Use a fresh output directory by moving the previous `output/` before a new run. Local jobs update data/history.json. Do not commit local state. Environment variables are read from the process. No automatic dotenv loading. CPU rendering uses simulated camera motion, dissolves, animated mist, particles and selective highlights on stills. The demo draws original mountain landscapes and synthesizes a pad. Speech is eSpeak NG Hindi with female f3 and male m3 variants. Its synthetic delivery is audible. No Microsoft Edge voices are used because commercial automation rights were not established. Subtitles use measured phrase durations and FFmpeg libass with Noto Devanagari. The renderer allows up to 10% tempo correction and requests a revised script when timing misses bounds.

## Configure production

Use **Settings → Secrets and variables → Actions**. Nothing in the dashboard handles credentials. This repository is public. Treat all topics, captions, titles, prompts, run metadata, generated media and Actions artifacts as public. Never include personal details. Public output is unsuitable for confidential previews.

| Repository secret | Purpose |
|---|---|
| GEMINI_API_KEY | Google AI Studio project without billing |
| IMAGE_PROVIDER_API_KEY | Cloudflare API token scoped to Workers AI on a Free account |
| FACEBOOK_PAGE_ID | Numeric target Page ID |
| FACEBOOK_PAGE_ACCESS_TOKEN | Page token issued for that Page |

Set repository **variables** separately.

* `CF_ACCOUNT_ID` is the 32-character Cloudflare account identifier. Check that the project has no paid billing, Workers Paid plan, auto-recharge or paid overages. Check GitHub Actions usage and set billing budgets to stop usage where available. Only then set `FREE_ONLY_CONFIRMED=true`. These are owner attestations. The code cannot inspect your contracts or prevent charges on an already billable account.
* Run **generate-only** with an optional topic and style. Use **preview-only** to permanently exclude a live generation from posting. Both consume production quota. **dry-run** checks tools without producing media or calling providers. **automatic** uses the publishing gates below. Request a new dispatch to retry failed generation. Re-running the same generation ID is deliberately blocked.
* For Meta, create a [developer app](https://developers.facebook.com/apps/) with Facebook Login and Page management access. In [Graph API Explorer](https://developers.facebook.com/tools/explorer/) select your app. Grant `pages_show_list`, `pages_read_engagement` and `pages_manage_posts`. With a user token query `/me/accounts?fields=id,name,tasks,access_token`. Select your Page and verify CREATE_CONTENT. Store its Page token and ID as secrets. Verify token scopes and expiry in [Access Token Debugger](https://developers.facebook.com/tools/debug/accesstoken/). Use the official long-lived token flow for unattended operation and rotate or revoke as needed. Access for users outside app roles may require Advanced Access, App Review, business verification and live mode. Follow your app dashboard. The software checks Page identity and relies on Meta to enforce scopes, it cannot independently verify App Review.
* Page reels are **public**. Review sharing and reuse settings, media rights, AI labels, content and Page policies. After authorization set `META_CONFIRMED=true`. In **Review Reels**, supply the original numeric generation run ID and choose **publish-approved-video** to publicly post, or **reject** to close without posting. Test first with your own authorized test Page. Approval verifies MP4 and plan checksums, then revalidates the file. Upload uses Graph v27.0 start, binary transfer to Meta's returned host, finish and status polling. Only a completed publishing phase with published status counts. The reel link is constructed from the confirmed ID and may depend on visibility.
* Set `SCHEDULE_ENABLED=true` for one automatic job at each of 07:30 and 13:30 UTC (1 and 7 PM IST). GitHub may delay or skip jobs. To allow unattended posting after a successful public test, also set `AUTO_PUBLISH=true` and change `approval` to false in config/settings.json. Manual generate-only still requires approval. Change the two cron entries and corresponding display times in dashboard/app.js for a different schedule. Daily limits apply to all production attempts including previews and failures. Set daily to 1 to cap production at one reservation.
* Set `EMERGENCY_STOP=true` and cancel running workflows in Actions. Changes affect new runs. Revoke the Page token immediately if compromised. This cannot recall a submitted post.

## Dashboard and state

In **Settings → Pages**, choose **GitHub Actions** as source. Set `PAGES_ENABLED=true` and run **Dashboard** manually. Open the URL from the deployment summary, normally [the project Pages site](https://rizuakhan12-creator.github.io/Video-/). Subsequent generation and review completions trigger snapshots. Refresh manually after settings changes. Set `PUBLIC_COVERS=true` only to opt into permanently public thumbnails in Git history. The snapshot retains up to 12 covers and 100 recent jobs. Health is based on previous outcomes, not a continuous probe. For full logs, artifact downloads and retries use GitHub. The dashboard does not collect tokens.

* app/main.py orchestrates jobs. app/providers.py handles Gemini JSON, Cloudflare FLUX.1 schnell and an optional pinned public Hugging Face CC0 dataset. app/media.py handles speech, music, subtitles, animation, encoding and full decode checks. app/facebook.py handles publishing. app/state.py maintains counters, public snapshots and an append-only Git commit trail. app/demo.py supplies offline fixtures.
* config/settings.json contains content, speech, approval, music, quota and retention options. See assets/music/README.md for local music. data/history.json seeds state. Only the state branch tracks changes in Actions. Preserve it across upgrades. It contains hashes, job metadata, API counters and Meta video IDs. Never delete it to reset quotas. Git pushes must succeed before external side effects. Runs share one concurrency group. GitHub can replace a pending run when multiple dispatches queue.
* On an ambiguous upload, check the Page first. Run Review again with the original ID to query an existing Meta video without sending another upload. An interrupted start with no recorded video ID or incomplete transfer requires manual reconciliation. No blind retry. Expired artifacts cannot be approved. A canceled runner or artifact-storage failure can leave a stale state. Check Actions before intervening.
* Provider rate limits halt generation and hold subsequent automatic runs until a successful manual generate-only trial after quota recovery. HTTP errors expose only sanitized classifications. No paid fallback. Missing or unusable images stop rendering. The first real request checks availability. Images are cached during the job only. Prompt hashes and perceptual image hashes reduce repetition. They cannot guarantee semantic uniqueness, factual safety, pronunciation or watermark-free imagery. Keep review on for editorial control.
* To use a pre-curated CC0 pack, set provider to hf-library and HF_DATASET to owner/dataset@40-character-commit-sha with scene-01.jpg through scene-08.jpg (or configured count) at its root. Select a topic matching the pack and update the revision for subsequent runs. This adapter retrieves licensed stills, not hosted inference. No free hosted Hugging Face inference allocation was listed at implementation. Cloudflare returns a base64 image with model-defined framing. The renderer center crops to 9:16.

## Budget and verification

Two successful 60-second production jobs normally need 2 Gemini requests and 16 image requests per day before revisions. Generation caps default to 2/day, 62/month and 26/800 daily/monthly AI requests including retries, in IST. At four 512px tiles and four steps the documented Cloudflare rate implies about 57.6 neurons per image or 922 daily at 16 images. Actual usage depends on provider output, shared usage and current terms. Check the account meters. The published Workers Free allowance was 10,000 neurons/day at review. Free quotas can change or disappear.

Expect roughly 39 MB per minute of rendered video, about 156 MB at two per day with two-day retention, plus previews, Pages and metadata. Set retention to 1–5 days. Budget CPU minutes from measured Actions durations, with a 45-minute generation timeout. At 10 minutes per run, 60 generations would use about 600 runner minutes plus tests, reviews and Pages. Public standard GitHub-hosted runners are normally free. Check actual storage and minute limits in Billing. Dashboard counters measure application stage time and output bytes, not provider balances or total account billing.

Automated tests use local media and mocked Meta responses. No credentials are required. Live Google, Cloudflare, Page authorization, Facebook publication, artifact cross-run permissions and Pages deployment require owner testing. No API success is implied.

## Official references and licensing

* [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing), [generateContent](https://ai.google.dev/api/generate-content), [API keys](https://ai.google.dev/gemini-api/docs/api-key)
* [Workers AI REST](https://developers.cloudflare.com/workers-ai/get-started/rest-api/), [model](https://developers.cloudflare.com/workers-ai/models/flux-1-schnell/), [quotas](https://developers.cloudflare.com/workers-ai/platform/pricing/), [FLUX.1 schnell model license](https://huggingface.co/black-forest-labs/FLUX.1-schnell), [HF pricing](https://huggingface.co/docs/inference-providers/pricing)
* [Meta Reels](https://developers.facebook.com/docs/video-api/guides/reels-publishing/), [versions](https://developers.facebook.com/docs/graph-api/changelog/), [Page tokens](https://developers.facebook.com/docs/pages-api/getting-started/), [permissions](https://developers.facebook.com/docs/permissions/), [App Review](https://developers.facebook.com/docs/app-review/)
* [eSpeak NG GPLv3](https://github.com/espeak-ng/espeak-ng/blob/master/COPYING), [Hindi support](https://github.com/espeak-ng/espeak-ng/blob/master/docs/languages.md), [Noto Devanagari OFL](https://github.com/notofonts/devanagari/blob/main/OFL.txt), [FFmpeg licensing](https://ffmpeg.org/legal.html). External packages are installed separately. Model licensing does not clear every generated output or override service terms.
* [GitHub billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions), [Pages workflows](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages), [Actions secrets](https://docs.github.com/en/actions/security-for-github-actions/security-guides/using-secrets-in-github-actions)
