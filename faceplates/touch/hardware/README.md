# Electronics

Tool: [KiCad](https://www.kicad.org) 10.

## Layout

- `<project>/`: one KiCad project per PCB, holding `<project>.kicad_pro`, `<project>.kicad_sch` and `<project>.kicad_pcb`.
- `lib/`: project-local libraries shared by every project in this folder.
  - `lib/symbols/`: symbol libraries (`*.kicad_sym`).
  - `lib/footprints/`: footprint libraries (`<name>.pretty/`).
  - `lib/3dmodels/`: 3D models (STEP) for footprints.

Reference `lib/` from each project's library tables with `${KIPRJMOD}/../lib/…`, so the projects work on any machine.

libs (the OpenDAP KiCad libraries and rule sets) is the release [`../component.toml`](../component.toml) pins (`[consumes] libs`). Reference it as `${ODAP_LIBS_DIR}/kicad/…` in library tables and rule manifests, never through a copy or a submodule: tools' electronics wrappers set `ODAP_LIBS_DIR` to the workspace's libs checkout at that tag.

- `studies/`: engineering studies as tools that write their evaluation matrix: `studies/frame-material/` (the frame's material, [ADR 0003](../docs/adr/0003-the-frame-is-glass-filled-polycarbonate.md)), `studies/flex-anchors/` (the flex's arm past the anchor standoffs: the options for the standoffs and the band the head bus needs, [flex spec](../docs/specs/faceplate-flex.md) §9), `studies/anchor-joint/` (where the anchors' M2 thread sits and which part fails first: the threaded 17-4PH sleeves, [ADR 0003](../docs/adr/0003-the-frame-is-glass-filled-polycarbonate.md)), `studies/sleeve-hold/` (what holds each sleeve in the frame against 7M3's pull-out and the screw's strip torque: a full ring and a knurled sleeve, ADR 0003 item 3), `studies/mic-duct/` (the microphone's sound path from the lens's port: its first resonance against ST AN4427's tables, [ADR 0004](../docs/adr/0004-top-port-microphone-under-the-lens-port.md)).
- `rules/`: the product rules of the faceplate's boards and their test board ([`rules/README.md`](rules/README.md)).

Generated outputs (Gerbers, drill files, BOM, renders) go to `<project>/fab/`, which is not committed. Generate them with `kicad-cli`.
