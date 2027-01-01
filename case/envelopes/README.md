# Envelopes

Envelope models of the bought parts the assembly instructions draw and that no STEP exports yet: the four faceplate and board screws, the four side-key strip lock screws, the speaker box screw and the battery pack. They are placed in the CASE-012 frame from the seats the case core draws, one STEP per BOM part in `case/export/`, so the product's assembly figures can show where each goes.

They are envelopes, not the parts. A screw is its head and its shank as two cylinders, with no recess and no thread, at the ISO 7045 sizes `envelopes.toml` cites. The pack is the volume it may take: the pocket's outline (CB-04) through the battery layer, with square corners, since the pack's own outline is not chosen. Nothing is made or checked from them.

| File | What it is |
|---|---|
| `envelopes.toml` | The models: sizes with their sources, and where each seat comes from |
| `cad/plan.py` | Each model's features, from the data and the case core's plan: the anchor screws on the counterbores' floors, the lock screws on the lock bosses' back faces at their slots, the speaker screw on the box ear's back face at the insert, the pack through the battery layer |
| `cad/build.py` | Writes the STEP files through the case core's FreeCAD writer (one OpenCASCADE thread) and `cad/checks.md`, each model's solids and plan hash; `--check` in pre-commit |
| `cad/tests/` | Each screw reaches what it threads into (the faceplate's sleeves, the strip nuts under the board, the speaker insert), the pack fills its layer, the record is current |
