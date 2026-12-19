# GitHub Render Farm

This public repository hosts shared rendering code. Its manual self-test uses synthetic media and publishes no downloads. Never attach private material to public releases, issues or workflow runs.

## Private project jobs

Follow [client setup](CLIENT_SETUP.md). A private project calls the reusable workflow at a pinned commit. The workflow checks out a fixed public worker revision and downloads only the selected package from the private caller with a read-only token. Inputs, logs and outputs stay in the caller. Its billing and permissions apply. No repository secrets are inherited. Only the owner on main may dispatch. Ordinary pushes never render.

Fetch within seven days. Once the installed draft passes checksum and identity checks, the client deletes its input release asset and result artifact. The private run history, release entry and tag remain. Failed or unfetched jobs retain inputs. Keep receipts until cleanup is confirmed. A render is a draft until approved.

The job limits are 60 runner minutes, 600 seconds of video and under 1.5 GB of uncompressed input. Use trusted inputs only. Keep credentials out of packages. Use GitHub-hosted jobs for development and testing of the associated software in accordance with [GitHub Actions terms](https://docs.github.com/en/site-policy/github-terms/github-terms-for-additional-products-and-features).

## Local tests

Use Python 3.9+, Git, FFmpeg and ffprobe with libx264. Run `python3 test_worker.py`. For trusted canvas jobs also use Node 20+, `npm ci --ignore-scripts` and `node node_modules/playwright-core/cli.js install chromium`. A local run uses the same worker with a local ID. Check project-specific browser safety settings before starting. Canvas jobs use the authored canvas dimensions and orientation. Other jobs use 540×960 draft or 1080×1920 high, swapped for landscape.
