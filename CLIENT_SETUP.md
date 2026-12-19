# Connect a project

Use Project-Standards with --cloud --origin AmanSiddiqi1/REPO. The project must have its own private GitHub origin on main. From its root run `python3 ../GitHub-Render-Farm/connect.py .` using a reviewed, clean Farm checkout. Review and commit render_farm.py, CLOUD_RENDERING.md and .github/workflows/render-farm.yml to the private project. Push before dispatch. Keep the reusable workflow pinned to a reviewed commit. When updating, compare existing files before changing pins.

The public Farm supplies code only. Run project jobs from the private project. The dispatch uses its private release, runner, logs and seven-day result artifact. No public fallback. Private Actions compute and storage can incur charges. Use Actions for the associated software project's development and testing. Only submit trusted, self-contained inputs with permission. Do not change project visibility during or after a job while private data remains.

## Prepare locally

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

For an explicit cloud request, use gh with owner access to the private project. Check the selected files and rights first. Private Actions minutes and storage may incur costs. Never use public sync as a fallback.

    python3 render_farm.py submit JOB
    python3 render_farm.py status JOB
    python3 render_farm.py fetch JOB

The client matches the ID among the last 100 dispatches. Do not resubmit after an interrupted upload. Inspect the private release and Actions run first. After a successful run, fetch verifies the installed draft and removes both the matching private inputs.zip asset and the corresponding Actions result artifact. Private release metadata, tags and run logs remain. Other people with project read access may see job files. The local processing package stays until you discard it. Failed or unfetched jobs retain their inputs. Keep the local package, receipt and draft until removal is confirmed. To retry cleanup after checking an error, run `python3 render_farm.py cleanup JOB` with the job ID. Fetch results within seven days. Verify and manually back up selected drafts. Keep mixed results together in untracked/Save/Media/Render Jobs/STORY/JOB-RUN. Only explicitly approved complete films belong in Finished Films. An ordinary push never triggers a render.
