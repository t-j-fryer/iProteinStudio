# Contributing to iProteinStudio

Use a short-lived branch from `main`. Keep each change focused and describe
what you verified. Open a pull request with enough context to reproduce the
issue or evaluate the behavior. See [Support](SUPPORT.md) for user questions
and [Security](SECURITY.md) for vulnerability reporting.

## Build and verify

On Apple silicon with the Swift toolchain and Python 3 installed, run:

```sh
swift build
python3 Tests/run.py
```

The [test guide](docs/TESTING.md) covers targeted and optional tests. For
packaging and headless installation, see [releases](docs/UPDATES_AND_RELEASES.md)
and [headless install](docs/HEADLESS_INSTALL.md).

## Reproducibility

Record model and checkpoint versions, input checksums, settings, hardware,
failed attempts and the limits of any result. Distinguish build and software
qualification from scientific and experimental validation. Cite the underlying
records and retain attribution for upstream components. Keep redistribution terms
and third-party notices with the files they cover. See the [evidence index](docs/EVIDENCE.md)
and [licensing terms](LICENSING.md).
