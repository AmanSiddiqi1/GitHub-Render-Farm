# GitHub Render Farm

For Blender packages, see the [3D client and synthetic tests](scene3d/README.md). The separate 3D client runs from the Farm checkout.

Owner-operated public renderer. [Connect a project](CLIENT_SETUP.md) to submit selected, publicly shareable inputs directly to this repository. Source repositories can stay private. No project checkout, project token or per-project workflow is needed. The owner dispatches on main with read-only workflow permissions. Normal pushes do not render.

The client waits for the job, verifies the download and deletes the matching release asset and result artifact. Public copies can be made before cleanup. Logs, release entries and tags remain. Failed and interrupted jobs may leave public inputs. Inspect releases and resume or remove abandoned uploads promptly. Unfetched artifacts expire after one day.

The separate synthetic self-test publishes no files. Jobs are limited to 60 runner minutes, 600 seconds of video and under 1.5 GB of uncompressed input. Trust and review inputs before running them. Use hosted runners for development and testing associated with this software under [GitHub Actions terms](https://docs.github.com/en/site-policy/github-terms/github-terms-for-additional-products-and-features).

## Local tests

Use Python 3.9+, Git, FFmpeg and ffprobe with libx264. Run `python3 test_worker.py`. For trusted canvas jobs also use Node 20+, `npm ci --ignore-scripts` and `node node_modules/playwright-core/cli.js install chromium`. A local run uses the same worker with a local ID. Check project-specific browser safety settings before starting. Canvas jobs use the authored canvas dimensions and orientation. Other jobs use 540×960 draft or 1080×1920 high, swapped for landscape.
