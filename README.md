# Beyond Ordinary Studio

A local Windows dashboard for producing narrated vertical videos and uploading approved MP4s to multiple independently authorized YouTube channels. Uses Python, Flask, SQLite, a background worker and the Google YouTube Data API. No Zapier or paid generation API required.

## Start on Windows

Install Python with pip, Node.js 22+ and Chrome. Place your trusted copy of the [Nafay3D template pack](https://nafay3d.com/#library) beside this repository as `../faceless-shorts` (containing scripts and styles), or set SHORTS_PACK to its absolute path. The renderer executes code from that directory. The pack is separately distributed. Check its licensing before publishing.

Double-click **Setup.cmd** once. This downloads uv, Python 3.11 if needed, packages, FFmpeg, Kokoro and Whisper. Allow several GB free for tools, models and rendered projects. Double-click **Start.cmd** to open http://127.0.0.1:8787. Keep the console running during work. Stop with Ctrl+C after jobs finish. For upload-only use without templates, install requirements.txt into a Python 3.11 virtual environment and run studio.py directly.

## Channels and scheduling

The first launch migrates the old local sign-in to a per-channel directory under .studio/channels. Existing uploads follow their recorded channel ID. Unassigned drafts go to the first connected channel. Save edits before switching. Choose Channels → Connect another channel, sign in and select the destination in Google. Repeat for each channel. Check the name and ID in the confirmation dialog. Account changes wait for active YouTube jobs. Disconnect removes that local credential while retaining its projects for reconnection.

Use the header selector to switch the library and release calendar. Settings stores a starting description, local narrator preference, engineering brand and upload category per channel. The calendar shows local records of future releases in the computer's time zone. Check YouTube Studio for remote changes.

## Audio Studio and engineering

Choose Engineering → Concrete joints with the Tall Tale pack. The scene sequence illustrates restrained shrinkage and controlled cracking. The [FHWA technical advisory](https://www.fhwa.dot.gov/pavement/ta504030.pdf) covers the mechanism. The workers and dialogue are fictional. Other topics need custom scenes and source review.

For recorded narration, attach three PCM WAV files in Audio Studio. Use a dry voice reading the script, a music track at least as long as the voice, and an effects reel. Each cue row gives video time, clip start, clip end (seconds) and gain adjustment (dB), separated by commas. Save before rendering. The renderer aligns the recording with local Whisper, ducks the music and mixes cues. Replacing a script requires updated narration. Generated recordings and private projects are excluded from Git. The dashboard does not call a cloud audio generator.

## Make a video

**Chess mystery** templates use the separately installed Tall Tale engine. Part 1 establishes a contradiction, builds visual clues and ends with a clue. Part 2 restates the mystery, shows a flashback and gives the characters a second motive. Both are fictional. Create one project per part. Open Shot order to follow the narration, keep the line count and select a narrator before rendering. For a different story use Copy production prompt and customize the sets and actions alongside the script. The editor alone keeps the existing chess scenes.

The two projects use the reusable cast, chess room, workbench, animated chessboard, clocks, tea and monitor in story.js. Scripts and camera beats are paired in stories.py. Full renders automatically check for 1080×1920 output, audio and video agreement, missing caption lines, silent narration and excessive clipping. Review the storyboard and listen before authorizing release. Automated checks cannot judge the story or spot every visual error.

- **Orbit** uses the local Inside Out rendering engine with original abstract space, network and signal graphics. Paste English narration, one scene per line (1–30 lines, up to 180 characters each). Edit narration in the dashboard and choose Render MP4. Review sound, captions, storyboard and video. The preview shows the last successful render.
- **Six template styles** start with example scripts and scenes. Use Copy production prompt and paste it into Codex in the parent workspace. Have it research the subject and customize script.json and src/shots.js in the displayed project folder. Render after authoring. A title alone does not rewrite example scenes.
- **Import MP4** brings in a finished video, including long-form. Use browser-compatible H.264/AAC and keep the request below 2 GiB. Imported files bypass rendering.
- Save metadata before switching projects. Click Render to queue jobs serially. Render logs are in .studio/<project-id>/render.log. A stopped job is flagged on restart. Check YouTube Studio before retrying any interrupted upload.

## Connect YouTube once

1. Create or select a project in [Google Cloud](https://console.cloud.google.com/) and enable [YouTube Data API v3](https://console.cloud.google.com/apis/library/youtube.googleapis.com).
2. In Google Auth Platform configure branding and audience. For a personal testing app select External and add your own Google account as a test user. Configure YouTube read-only and upload access.
3. Under [Clients](https://console.cloud.google.com/auth/clients), create a **Desktop app** OAuth client. Download the client JSON. Start Studio once to create its data folder. Save the JSON as `.studio/client_secret.json` inside the repository. Keep this file private.
4. Click Connect YouTube, sign in through Google and check the selected channel. A local callback handles authorization. If the token expires, disconnect and sign in again.
5. Choose a reviewed video, set audience and realistic synthetic-media disclosure, and select Private or Schedule public release. Review the confirmation before uploading. Uploads default to Education. Change the category in Settings. Scheduling sends a private upload with a future UTC publishAt timestamp. Choose a local time at least ten minutes ahead with enough time for upload and processing. Verify the result in YouTube Studio. Actual publication depends on Google permissions and processing.

## Publishing controls

For a finished video choose Private, Public now or Schedule public release and confirm the destination. Always verify the result in YouTube Studio. YouTube may restrict publishing or reject a release date.

For an authored project, leave visibility on Private and choose **Render & upload privately**. This runs the local production and verification steps before sending the finished file to your connected channel. It bypasses manual preview. Check that you customized any example scenes first. Keep Studio and the computer running. It does not generate new scripts on a timer.

To edit an existing upload, click your channel name → Enable editing and authorize the same channel. The optional youtube.force-ssl permission grants broader access including deletion, although this app only edits titles, descriptions and visibility. Choose Keep current visibility for text changes alone. Check the confirmation before applying changes. The displayed status reflects the last app operation and may be stale after external changes.

Do not share .studio (contains an unencrypted local OAuth refresh token, project files and database). Disconnect deletes the local token. To revoke the grant use [Google account connections](https://myaccount.google.com/connections). Keep the app on loopback only.

## Verification

Run these from the repository with the local environment active.

- `python -m unittest -v` runs application tests with simulated YouTube calls.
- `python check_engine.py` renders four-second sample clips for each installed template with voice, captions, audio and FFmpeg verification.
- `python check_orbit.py` checks the custom narration project through the worker and media route.
- Optional browser test with Playwright installed and Chrome available — `python check_ui.py path/to/sample.mp4`.

Tests write media only to .checks. Project data, OAuth files, models and examples are excluded from Git. An authenticated upload requires your own OAuth setup.
