# Real-app targets

Third-party apps we did not write, used to test whether the authority learners generalize. Code in these folders is never edited.

## vampi/

- Source: https://github.com/erev0s/VAmPI (MIT, license kept in `vampi/LICENSE`), about 73 KB of source.
- Pinned commit: `f16052dce83f05847133ec98f01c5193a41de7d8` (master HEAD on 2026-11-04). The `.git` folder was removed; the files are unmodified.
- Why Docker: its pinned dependencies (SQLAlchemy 2.0.2) do not import on Python 3.13, so we build the project's own Dockerfile (Python 3.11).
- Run (localhost only, vulnerable mode, 1-hour tokens, Flask debugger off; the debugger is the only change and is done with a different entry point, not by editing code):

```
docker build -t vampi-local targets/vampi
docker run -d --name vampi -p 127.0.0.1:5000:5000 -e vulnerable=1 -e tokentimetolive=3600 --entrypoint python vampi-local \
  -c "from config import vuln_app; vuln_app.run(host='0.0.0.0', port=5000, debug=False)"
```

- Network: the port is published on 127.0.0.1 only. VAmPI itself makes no outbound calls (checked by reading the source). The one-time image build downloaded the base image and Python packages.
