# Subtitle Clock Shifter

Shift all timestamps in a UTF-8 SRT or WebVTT file by a signed number of milliseconds. Cue numbers, text, line endings, spacing around the timing arrow, and separators are preserved. SRT input must contain numbered cues with valid SRT timing lines and at least one text line. Timestamps cannot shift below zero, and a cue's end cannot precede its start. WebVTT is detected by its WEBVTT header. The output keeps the input format. Both MM:SS.mmm and HH:MM:SS.mmm are accepted. Cue IDs, settings and NOTE, STYLE and REGION blocks are preserved. Only cue boundaries shift. Embedded karaoke timestamps and MPEG timestamp maps are outside the scope of this tool.

Example: `python3 main.py captions.vtt +250 adjusted.vtt`.

Run with Python 3.9 or later, from this directory:

```sh
python3 main.py input.srt +500 output.srt
python3 main.py input.srt -1000 output.srt --force
```

The output path is required. Existing output files are refused unless `--force` is given; the input file cannot be used as output, even with `--force`. Validation happens before opening the output. Use `python3 main.py --help` for CLI help.

Run tests from this directory:

```sh
python3 -m unittest discover -s tests
```

## Development

Built with AI assistance in DevGuild. The test suite runs in an isolated container.
