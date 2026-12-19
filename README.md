# GitHub Render Farm

Shared private on-demand rendering for trusted projects. Read [client setup](CLIENT_SETUP.md) to connect a repository. The default GitHub Actions input, smoke, creates one second of synthetic video and audio. Only the owner on main can dispatch. No push trigger, public export, paid API, cross-repository token or automatic publication is required.

## Operation

1. Prepare an explicit selection from a project. The client verifies configured audio hashes for the two Arabic recipes. Review the local job.json, filenames and package before upload.
2. Submit only on request. The CLI checks ownership and privacy, uploads inputs.zip as a private prerelease asset and requests one workflow run. The runner receives a read-only repository token for the download step. It verifies the package and member hashes before rendering. Use trusted inputs only. Keep credentials out of packages and self-contained players.
3. Fetch after success. The client checks job identity, run ID, result names and checksums. A successful render is a draft. Check the image, audio, language, layout and timing before any promotion.

A run can consume Actions minutes and artifact storage. Each job is limited to 60 minutes of runner time, 600 seconds of requested video and under 1.5 GB of inputs. Split longer jobs. A very complex canvas may time out sooner. Download results within seven days. After a successful run, fetch verifies the installed draft and removes only the matching private inputs.zip asset. Release metadata and the tag remain. Failed or unfetched jobs retain their inputs. Keep the local package, receipt and draft until removal is confirmed. To retry cleanup after checking an error, run `python3 render_farm.py cleanup JOB` with the job ID. Do not treat artifact storage as a backup.

## Local tests

Use Python 3.9+, Git, FFmpeg and ffprobe with libx264. Run `python3 test_worker.py`. For trusted canvas jobs also use Node 20+, `npm ci --ignore-scripts` and `node node_modules/playwright-core/cli.js install chromium`. A local run uses the same worker with a local ID. Check project-specific browser safety settings before starting. Canvas jobs use the authored canvas dimensions and orientation. Other jobs use 540×960 draft or 1080×1920 high, swapped for landscape.
