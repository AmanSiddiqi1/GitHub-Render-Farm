# Connect a project

For Blender packages, see the [3D client and synthetic tests](https://github.com/AmanSiddiqi1/GitHub-Render-Farm/blob/main/scene3d/README.md). The separate 3D client runs from the Farm checkout.

Use Project-Standards with --cloud --origin AmanSiddiqi1/REPO. Keep the project repository private. Run `python3 ../GitHub-Render-Farm/connect.py .` from the project root, review and commit render_farm.py and CLOUD_RENDERING.md. No caller workflow is required. Ordinary pushes never render.

## Public visibility

The client dispatches directly to AmanSiddiqi1/GitHub-Render-Farm. Anyone may copy the selected inputs (including any HTML, scripts and narration), job metadata (project name, story ID and revision), drafts and logs. Deletion cannot revoke copies. Only use trusted material approved for public sharing. Never upload credentials, personal data or a whole project. Keep confidential work local. Use hosted Actions for development and testing associated with the Farm software under GitHub's terms.

## Prepare locally

Video jobs accept 12, 24 (default), 30 or 60 fps. Use `--fps 60` with an updated client and worker. Existing projects can keep their current clients and rates. Higher frame rates increase rendering time.

Run these from the project root. Use only trusted assets and authorized production inputs. Select one example. Use project IDs from the current manifests.

    python3 render_farm.py prepare Demo --pattern --seconds 1 --outputs video still audio
    python3 render_farm.py prepare KD-019 --shorts --seconds 5 --fps 30
    python3 render_farm.py prepare JH-0001 --juha --seconds 5
    python3 render_farm.py prepare JH-0001 --juha --image path/to/approved.png --seconds 10
    python3 render_farm.py prepare scene01 --video path/to/clip.mp4 --start 3 --seconds 6 --outputs video still
    python3 render_farm.py prepare scene02 --image path/to/approved.jpg --audio path/to/voice.wav --seconds 8

Shorts uses an existing trusted self-contained learner player and the corrected mix. Rebuild that player first if scenes changed. Juha reads the synchronized narration manifest. Without a visual, it generates a waveform review clip. Add an approved image or video for a narrated preview. These recipes do not generate episode scenes or automatically compose the synchronized bilingual captions. Use precomposed visuals for that workflow. Set --orientation landscape for horizontal video and --quality high when needed. Audio output requires audio in the inputs. A still is the first frame of the selected interval.

## Choose how to render

Preparation prints the selected inputs, a job ID and a local job.json path. Replace JOB below with that ID. Keep the processing directory until retrieval. Cloud submission and local rendering are separate choices.

    python3 render_farm.py local JOB

For an explicit public Farm request, inspect the prepared ZIP and use gh signed in as the Farm owner. Keep the Mac online while the command runs.

    python3 render_farm.py submit JOB --public

This uploads inputs.zip as a public prerelease asset, dispatches the Farm, waits, downloads and verifies the draft, then removes the matching upload and result artifact. Confirm both removals. Tags, release metadata, run history and logs remain public. If interrupted, inspect the run and release before retrying. Never submit twice.

    python3 render_farm.py status JOB
    python3 render_farm.py fetch JOB
    python3 render_farm.py cleanup JOB

Fetch resumes a successful job. Cleanup retries removal after checking the installed draft. The client looks among the last 100 Farm dispatches. Unfetched results expire after one day. Failed or interrupted uploads can stay public indefinitely. Remove abandoned assets from the matching Farm release. Preserve the local package, receipt and draft until cleanup succeeds. Keep mixed results under untracked/Save/Media/Render Jobs/STORY/JOB-RUN. Only owner-approved complete films belong in Finished Films.
