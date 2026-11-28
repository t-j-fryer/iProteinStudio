# Licensing

## iProteinStudio source

[Studio source terms](LICENSE) apply to the original source code. The
third-party notices identify separately licensed components.

[ProteinHunter](https://github.com/yehlincho/Protein-Hunter) carries separate MIT
notices for its `boltz_ph` and `LigandMPNN` components. Their terms and copyright
holders are recorded in the corresponding upstream files.

## Embedded third-party components

The application embeds Sparkle, py2Dmol, RDKit MinimalLib, 3Dmol.js and an
ipSAE-derived implementation. Their notices and exact available licence texts
are enumerated in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and copied
into every built application at `Contents/Resources/ThirdPartyLicenses`.

## Downloaded scientific engines

Engine runtimes and checkpoints are not included in the app DMG. The user
selects them in Engines. Studio downloads portable Python/engine packages from
versioned GitHub Releases and model assets separately from approved upstream
providers into `~/.iproteinstudio`. Each remains subject
to its upstream licence and any checkpoint or service-specific terms. A licence
for iProteinStudio cannot override those terms.

AlphaFold 3 parameters are neither downloaded nor redistributed by this project.
