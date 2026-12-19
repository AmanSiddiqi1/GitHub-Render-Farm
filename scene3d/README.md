# Blender 4.3.2 frame jobs

Use this client directly from the Farm checkout. No private caller workflow, Blender installation on the sending Mac or replacement renderer is required. Commands below use an example sibling checkout. Adjust FARM for grouped projects.

## Test the integration

Run from a scratch folder. Preparation is offline. Only submit uploads. The synthetic package contains a single generated job.json. The worker draws twelve 320×180 images of 200 objects at 12 fps.

    FARM="../GitHub-Render-Farm"
    python3 "$FARM/scene3d/client.py" prepare --synthetic --batch 6
    python3 "$FARM/scene3d/client.py" submit JOB --public

Use the printed scene ID in place of JOB. The second command requests two disjoint batches, waits, downloads, checks all frames, then deletes the matching inputs.zip and each result artifact. Keep the command running.

## Existing Blender package support

Use only reviewed and publicly shareable assets for development or testing of this renderer. Get explicit approval before any real package upload. Project files, embedded geometry, scripts, metadata and downloads would be publicly accessible. Check redistribution rights and attribution first. This workflow does not clear those rights or authorize bulk production.

From the connected project, run its own packer first. The following checks a prebuilt ZIP locally, with no upload.

    python3 "$FARM/scene3d/client.py" prepare --zip path/to/shot.zip --size 1920x1080 --batch 30

The package must have a job.json with film, fps, sorted unique frame numbers in frames, blender set to 4.3.2 and SHA-256 hashes in files. Include the three project Blender scripts, the cooling stub, parts/index.json and colours.json, indexed part binaries, out/film/SHOT/cast.json, one NNNN.bin per requested frame and any required sky. Keep the remote cooling stub unchanged. Never replace the Mac cooling code with it.

### Editing Blender scripts

Edit `blender/render_film.py`, `blender/render_still.py` and `blender/develop.py` in the trusted project. No Codex approval, commit or Farm update is needed for edits to those files. Repack and run the Farm client from the project root. Both prepare and submit compare the packaged scripts byte for byte with regular, unlinked project files. If they change before submission, repack and prepare a new job. Additional executable paths remain blocked.

The owner dispatch supplies the ZIP checksum separately from the upload. The runner checks it before extraction. Fetch uses the saved receipt so later project edits do not block recovery. These checks establish file identity only. Use trusted code and never dispatch a checksum supplied by an untrusted package. Public upload rules still apply.

Each runner gets the same ZIP and renders only its own frame numbers with --only. The runner uses CPU rendering and four threads. The Blender download is kept in the repository's Actions cache, so runners ask blender.org only when no saved copy exists (GitHub drops a cache unused for 7 days). Every runner verifies the upstream SHA-256, saved copy or not. There is a 50-minute Blender timeout inside a 60-minute job. Choose a batch size leaving setup and upload headroom. The maximum is 120 frames per batch, 64 batches and up to 20 simultaneous workers per dispatch. Actual concurrency depends on the number of batches and available account capacity. For example, 120 frames with --batch 6 creates 20 jobs. Other workflows share the same account limit. Each worker downloads the full package. Input ZIP and extracted files must each be under 1.5 GB. Split heavy shots before packing.

## Results and interrupted runs

Frames and checksummed draft manifest are in `untracked/Don't Backup/Working files/Blender/JOB/`. Assemble locally using the project's fps, audio and editing tools. Keep selected exports in Save before discarding temporary data. Part downloads in `untracked/Don't Backup/Processing/Farm3D/JOB/` share their frame data with local outputs via hard links. Do not edit the PNGs in place.

    python3 "$FARM/scene3d/client.py" fetch JOB

Use fetch after disconnection or a cleanup interruption. Successful ranges can be retrieved even when another range fails. Rerun failed jobs only in Actions, then fetch again. Keep the receipt and ZIP until cleanup is confirmed. Do not blindly resubmit. Results expire after one day. Abandoned public release inputs do not expire automatically. Remove them manually if recovery is abandoned. Run logs, release records and tags remain public.

## Benchmark and checks

The separate benchmark3d.yml manual workflow uses only synthetic geometry. Two small jobs overlap on frame 6 to allow a boundary check. Two larger jobs each generate 84,000 linked objects with either 1,400 or 14,700 moving. Each draws three frames at 640×360 followed by three at 1920×1080. Metrics include scene setup, per-frame work including PNG output, and peak process RSS. The first low-resolution frame pays initial Cycles synchronization. Four samples and two bounces are benchmark settings, not film quality. Download and verify SHA256SUMS for each benchmark artifact, then remove those artifacts or let them expire after one day.

For a local comparison, run Blender 4.3.2 from the Farm with an empty destination for each case. Replace medium with heavy for the second scene. Use small 0 11 for the small sequence. Respect local thermal constraints.

    blender --factory-startup -b -t 4 --disable-autoexec --python-exit-code 1 --python scene3d/synthetic.py -- medium 0 2 /tmp/medium-test

Run offline checks with `python3 scene3d/test_scene.py`. Also run the existing worker, client cleanup and installer tests.
