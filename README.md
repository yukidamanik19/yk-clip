# YK Clip

A local video clipping studio maintained by [Yuki Resky Damanik](https://github.com/yukidamanik19). Select a source, review scored moments in chronological or score order, then frame, caption and export vertical clips. Comedy Director combines a selection into a single MP4.

![YK Clip workspace](docs/workspace.png)

## Running on Apple Silicon

The Mac workflow uses Python 3.11, Node 22.12 or newer, FFmpeg with libass, and an OpenAI key supplied to the launching shell. Never commit keys or browser cookies. Use media you have permission to process.

```sh
git clone https://github.com/yukidamanik19/yk-clip.git
cd yk-clip
python3.11 -m venv venv
venv/bin/python -m pip install -r backend/requirements.txt
npm ci
npm run build
venv/bin/python scripts/setup_studio_speech.py
./Buka\ YK\ Clip.command
```

Open http://127.0.0.1:27888. The launcher binds to loopback. See [the Mac guide](PANDUAN-MAC.md) for the face landmarker, transcription, subtitles, keyboard shortcuts and exports. Model downloads need additional disk space. The local Mac features depend on Apple frameworks and are not a hosted service.

## Data and assets

Analysis, optional frame review, AI caption editing and speech synthesis may send the corresponding inputs to the configured provider and incur charges. Local media, personal recordings, environment files, cookies, generated clips and model caches are excluded from this repository. The optional original intro recording is local only. Other titles use synthetic narration. A synthesized buzz is included for transitions.

## Checks

```sh
npm run build
venv/bin/python -m unittest discover -s tests
node --test tests/test_auto_correction.mjs
```

## License

YK Clip is a modified distribution of MIT-licensed software. See [LICENSE](LICENSE) for the original and additional copyright notices. Bundled fonts use the [SIL Open Font License](backend/fonts/OFL.txt). The [YuNet model](backend/cascades/LICENSE-YuNet) and OpenCV cascades retain their respective notices.
