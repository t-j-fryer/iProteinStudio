# Contributing to iProteinStudio

Use a short-lived branch from `main`. Keep each change focused and describe
what you verified. Open a pull request with enough context to reproduce the
issue or evaluate the behaviour. See [Support](SUPPORT.md) for user questions
and [Security](SECURITY.md) for vulnerability reporting.

## Build and verify

On Apple silicon with the Swift toolchain and Python 3 installed, run:

```sh
swift build
python3 Tests/run.py
```

The [test guide](docs/developer/TESTING.md) covers targeted and optional tests. For
packaging and headless installation, see [releases](docs/developer/UPDATES_AND_RELEASES.md)
and [headless install](docs/reference/HEADLESS_INSTALL.md).

## Reproducibility

Record model and checkpoint versions, input checksums, settings, hardware,
failed attempts and the limits of any result. Distinguish build and software
qualification from scientific and experimental validation. Cite the underlying
records and retain attribution for upstream components. Keep redistribution terms
and third-party notices with the files they cover. See the [evidence index](benchmarks/README.md)
and [licensing terms](LICENSING.md).


## Maintain the public guides

Update the existing task guide and its technical reference when a feature changes. Keep design proposals, troubleshooting diaries and private qualifications in the development record. During promotion, review each new Markdown file, screenshot and bundled assistant resource for its audience, provenance, licence and disclosure scope.

Regenerate the command reference with `python3 tools/build_cli_reference.py` after parser changes. Run `python3 Tests/test_documentation_links.py` to check navigation and agreement with the shipped CLI and prediction profiles.
