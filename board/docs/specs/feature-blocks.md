# Main board feature blocks

- **Status:** Draft. Desk design: nothing here is drawn, built or measured. Applies [RFC 0011](https://github.com/opendap-project/rfcs/blob/main/text/0011-feature-blocks-and-variants.md) (feature blocks and variants: promises are fixed, parts are not) and [RFC 0010](https://github.com/opendap-project/rfcs/blob/main/text/0010-quality-levels.md) (quality levels). No decision, priority or requirement status changes here.
- **Version:** 0
- **Purpose:** the T1 main board's block catalog: one record per function of [BOM v1](bom-v1.md), with what it is bound by, its interface, power domain and switch, measurement point, absent state, swap classes, alternates and software. Then the variant file format and the T1 variant files, what KiCad 10 offers for variants, the absent-state check, and the gaps still open.
- **Inputs:** [BOM v1](bom-v1.md), [power tree v0](power-tree-v0.md), [PCB design constraints](pcb-design-constraints.md), [pinout v1](pinout-v1.md), [board requirements](../requirements/README.md), [ADR 0013](../adr/0013-production-variant.md) (production variant), [ADR 0016](../adr/0016-front-side-height-under-the-display.md) (front-side height), [ADR 0019](../adr/0019-master-clock-divided-from-twice-the-frequency.md) (master clock), [ADR 0020](../adr/0020-battery-connected-through-contacts.md) (battery contacts), [ADR 0026](../adr/0026-vdd-cpu-buck-ti-tps62870z4.md) (vdd_cpu), the system [hardware support spec](https://github.com/opendap-project/blackbird/blob/main/device/docs/specs/hardware-support.md) (layers H0–H5, device description), the t1 [faceplate interface](../../../product/docs/specs/faceplate-interface.md) and the hats `standard/` [HAT interface v2](https://github.com/opendap-project/hats/blob/main/standard/docs/specs/interface-v2.md) ([RFC 0014](https://github.com/opendap-project/rfcs/blob/main/text/0014-hat-interface-v2-usb-only.md)).
- **Conventions:** "line N" is a line of the BOM v1 §2 tables; "link #N" is a block measurement link (line 137, power tree §4.12). **UNVERIFIED** marks what no primary source in this repository confirms yet; each one names what closes it. "Gap Gn" refers to the table in §7.

## 0. Summary

1. **52 block numbers, 49 in use** (§2, the [block catalog](../reference/blocks.md)): #17 `blk.hat-3v3` and #20 `blk.hat-audio` are not in use (RFC 0014), nor #42 `blk.nfc-reader` (maintainer decision, board area); their numbers are not reused. Blocks nest where a swap needs a wider boundary than a fit: the audio converter boundary (`blk.audio`) holds the DACs, clocks, supplies and amplifiers, so another DAC family or output stage in another variant replaces what sits behind I2S/TDM/DSD, clocks, the control bus, supplies and the jack nets, never the rest of the board. The two headphone output modules (#51 `blk.hp-out-se`, #52 `blk.hp-out-bal`) are parents of one amplifier stage and its jack.
2. **Bound by, not fixed.** Following RFC 0011 rule 5, no block is structurally fixed. Each record names the requirements and promise any replacement must meet (for example T1-040 at 100 %, BRD-049 margins). Must requirements of a variant's declared promise keep their block fitted (or replaced by an alternate that meets them) in every product variant.
3. **Power and measurement.** Every block supply has a measurement link or shares its parent's (35 links, line 137, power tree §4.12; the DAC VP pair and the always-on logic have none), and five INA236 channels measure VSYS, the audio block on its VSYS_LV and VSYS sides, the display and the HAT 5.1 V source (lines 54, 136). Three should blocks have no switch: the IMU, the TPM and the NFC tag sit on the always-on vcca1v8_pmu, so none is unpowered on the live I2C2 and the IMU can wake the T1 from suspend.
4. **Absent states held by hardware:** I2C2 reaches the two CS43198 only through a switch closed by their own digital supply (line 133); the master clock path runs only while DAC_DIG_1V8 is up (line 135, ADR 0019); the RP2354A I2S taps land on its fail-safe (FT) pins only. Open: whether the CS43198 control pins are fail-safe (G2), injection into an unpowered RP2350 FT pad (G4), and the I2S parking sequence at bring-up (G21).
5. **Variant files** (`hardware/variants/*.toml`, §4) list every block with `fit`, `dnp` or `alternate`, parameters and open decisions. `full` fits everything; `production` follows ADR 0013 with instrumentation links as 0 Ω.
6. **KiCad 10.0.7 has design variants** (tested, §5): per-variant DNP, BOM and position-file exclusion, field overrides and sheet-level DNP, honoured by the BOM, schematic plots, position files, Gerbers and 3D exports. It does not cover devicetree, the device description, the verification plan or an absent-state check: ERC and DRC take no variant, and the S-expression netlist is identical across variants. The TOML files therefore stay the source: KiCad's variant overrides are written from them, and the absent-state check (§6) runs on the XML netlist, which carries every variant's overrides.

## 1. Block discipline on this board

- **One sheet per block.** Each block is one hierarchical sheet (`sheet` field) and one layout block of the same name. Every symbol carries a `Block` field with the block ID, so tools resolve blocks without parsing sheet names.
- **Absent-state parts live outside the block.** The pulls, straps and isolation that define a block's absent state sit on the host side of the boundary (the bus owner or the connector sheet), so a block marked DNP never removes its own safe state.
- **Interface names are connector-style** (hardware support spec, connector rule): buses, enables, interrupts, clocks and supplies by function, never by SoC ball. Ball assignments stay in the pin plan.
- **Boundaries are drawn for the largest plausible swap** (RFC 0011 rule 6). Each record lists the swap classes its interface holds and those that would need a block revision.
- **Levels.** No block has reached a level: nothing is drawn. Every block targets **Q1** for prototype 1 (RFC 0010; PCB design constraints). Q0 items (protection, fab and electrical rules, battery safety) are the floor for any powered board. The `Level` row says "— / Q1" (reached / target).

## 2. Catalog

The catalog is data: one record per block in [`blocks/`](../../blocks/) (`opendap.block/v1`, one file per block, removed blocks and `blk.shields` included), the catalog the variant files name (`catalog = "blocks"`) and `odw variant` reads. The summary table and the records are rendered from it into the [block catalog](../reference/blocks.md) (`python3 blocks/render.py`; `--check` fails when the page is stale, when a summary cell disagrees with a variant file's state, or when a record's `sheet` is not the schematic sheet that names the block). The fields `odw variant` reads are the schema's (`function`, `status`, `requirements`, `alternates`, `params`, `sub_blocks`, `absent_state`, `software`); the record's other RFC 0011 §1 fields are `interface`, `power_domain`, `measure`, `sheet` and `level`; what only the catalog page shows (the number, the summary row, the record's title, group and its Bound by, Holds / revision, Alternates and Sub-blocks rows as written) sits in the record's `[note]`.

In the summary, priority is the requirement's own (must / should) as recorded in its requirements file; "none recorded" means no requirement names the function, and the BOM status applies. Switch: the element that removes power from the block. Measure: the current-sense point: an INA236 channel (record 18) or a block measurement link #N.

`blk.shields` is listed for completeness: it is a mechanical footprint set, not a function, and is not counted among the blocks. Item tracking (BRD-030, line 103) has no hardware block of its own: it is `blk.radio` kept powered in suspend while the listener enables it; tracking with the T1 off stays open.

## 3. Block records

Field order follows RFC 0011 §1. "Holds" lists the swap classes the interface takes without touching the rest of the board; "Revision" lists those that need a new block revision. Devicetree compatibles are those named in the BOM; the H2 component record is a component entry of `opendap.device-description/v1` carrying the block ID (RFC 0011 §5, system row).

Every record whose block has a devicetree node names it in its Software row (`` `<label>` node ``): the mainline RK3566 labels (`sdhci`, `sdmmc0`, `sdmmc1`, `uart0`, `i2c3`, `dsi0`, `pdm`, `usb_host1_xhci`) and the board devicetree's labels; `odapkit variant apply` disables these nodes for an unfitted block. The absent-state pulls of `blk.rp2354` and `blk.hpa-rails` sit on the host side (`blk.soc-vccio-b`), so they stay when the block is not fitted; `blk.cover-detect` relies on the SoC ball's own reset pull-down.

Two groups share a boundary rule:

- **Faceplate interface** (records 21–26). The faceplate interface is the t1 [faceplate interface v1](../../../product/docs/specs/faceplate-interface.md) (Draft; FH35C-51S, 46 used, 5 reserved). Its supply classes (t1 ADR 0005) put a fault ceiling on every rail, which the board enforces: FP_3V3 ≤ 0.4 A, FP_1V8, MIC_1V8, FP_VCI and the backlight ≤ 0.2 A, BL_LEDA ≤ 30 V in every state. The board blocks are the host side; the faceplate (H3) owns the panel, touch, ALS, HID controller and LEDs.
- **Audio** (records 27–38, 51–52). `blk.audio` is the boundary for a chipset swap; its children are the units that are fitted, enabled and measured. Another variant (RFC 0011 §3) may replace any child, or all of them, behind the parent's interface.

## 4. Variant files

### 4.1 Format: `opendap.board-variant/v1`

A variant is a TOML file in `hardware/variants/`, one per variant (RFC 0011 rule 7). It is the only place where a variant is defined; KiCad's variant data, the BOM, pick-and-place, devicetree overlays and the device description are generated from it (§6).

| Key | Type | Meaning |
|---|---|---|
| `schema` | string | `"opendap.board-variant/v1"` |
| `board` | string | Board identity (`"t1-main-board"`) |
| `name` | string | Variant name; also the KiCad variant name and the value written to the board EEPROM |
| `kind` | string | RFC 0011 §3 kind: `full`, `production`, or an application name |
| `status` | string | `proposed` or `accepted` (accepted only by the maintainers' decision) |
| `target_level` | string | RFC 0010 level this variant is built and verified to |
| `promise` | array | Requirement IDs the variant is declared against; every block bound by a must requirement in this list is `fit` or `alternate` (checked) |
| `catalog` | string | Path of the catalog, relative to the board folder: `blocks` (the block records, §2); every catalog block appears exactly once under `[blocks]` |
| `[instrumentation]` | table | `links`: `"shunt"` (measurement links fitted with their shunt value) or `"zero-ohm"`; `test_points`: `"fit"` |
| `[blocks]` | table | One entry per block ID: `{ state = "fit" \| "dnp" \| "alternate", alternate = "<name>", params = { … }, open = "<pending decision>", note = "<reason>" }` |

Rules:

1. `state = "alternate"` names an alternate listed in the block's record; an alternate on another land is a DNP footprint pair in the block's sheet, never a new land outside it.
2. `params` keys are declared in the block's record (for example `capacity_gb` for `blk.emmc`, `shunt_mohm` for `blk.current-monitors`).
3. `open` marks a value the maintainers have not decided; the generator emits it as given and reports the open item. A variant with an `open` entry cannot be `accepted`.
4. A `dnp` block's absent state must pass the check (§6) before the variant is generated.
5. Comments carry the reason; the reason for a `dnp` in a product variant names the cost or availability evidence.

### 4.2 The T1 variants

The files list every block in use plus `blk.shields`, so the shield footprints' DNP state is data too (49 blocks in use and `blk.shields`: 50 entries).

- [`full.toml`](../../hardware/variants/full.toml): prototype 1 (RFC 0011 rule 1, BRD-053). Every block, every *should* part and every instrumentation link with its shunt value; shields DNP (fitted only if measurement requires, line 90).
- [`production.toml`](../../hardware/variants/production.toml): Commercial and DIY editions (T1-004, ADR 0013). Same blocks as `full`, measurement links as 0 Ω, the INA236 kept (ADR 0013). Open: eMMC 16 or 32 GB (BRD-037).

## 5. KiCad 10 and variants

Tested on the developer machine with KiCad 10.0.7 (`kicad-cli version`), a two-resistor test schematic written for the purpose (not committed), and the KiCad 10.0 Schematic Editor manual, section "Design variants" (docs.kicad.org/10.0, read 2026-10-24), plus the 10.0 sources of the schematic reader and writer (`eeschema/sch_io/kicad_sexpr/`, read 2026-10-24).

| Capability | KiCad 10.0.7 | Evidence |
|---|---|---|
| Named variants on one design | Yes. Variant data is stored per symbol instance in the schematic (`(variant (name …) …)` inside each instance path); names and descriptions also in the project file (`schematic.variants`) | Manual; 10.0 writer source; test |
| DNP per variant | Yes | Test: `sch export bom --variant production` marks the symbol DNP; `--exclude-dnp` drops it |
| Exclude from BOM, position files, simulation, board per variant | Yes (`in_bom`, `in_pos_files`, `exclude_from_sim`, `on_board`) | Writer source; test (BOM exclusion honoured with file version ≥ 20260306: the reader inverts `in_bom` for older files) |
| Field overrides per variant (Value, MPN, Footprint, any field) | Yes; the Reference cannot be overridden | Manual; test: Value and MPN overrides appear in the variant BOM |
| Sheet-level DNP and exclusions | Yes: marking a hierarchical sheet DNP marks every symbol in it and its sub-sheets | Manual |
| Variant-aware outputs | `--variant` on `sch export bom, pdf, svg, dxf, ps, hpgl, netlist`; `pcb export pos, gerbers, pdf, svg, dxf, ps, ipc2581, odb, step, stpz, glb, brep, xao, ply, stl, u3d, vrml, 3dpdf` (not `drill`) | `kicad-cli … --help` |
| Netlist per variant | S-expression netlist: identical with and without `--variant` (overrides not applied). XML netlist (`--format kicadxml`): carries every variant's overrides in a `<variants>` element per component | Test (`diff`) |
| ERC and DRC per variant | No `--variant` on `sch erc` or `pcb drc` | `kicad-cli … --help` |
| Different copper or outline per variant | No: "All variants share the same copper, the same netlist, and the same board outline" | Manual |
| Footprint override on the PCB | Field overridable; effect on the board **UNVERIFIED** | The manual lists footprint substitution as a use, yet states that copper is shared; not tested on a PCB. This catalog uses alternate footprints as DNP pairs instead |

**Finding.** KiCad 10 covers the assembly half of RFC 0011 rule 7 (variants are data): per-variant BOM, position files and fab and 3D outputs, generated by `kicad-cli` from variant data inside the schematic, with sheet-level DNP matching the one-sheet-per-block structure. It does not cover the rest of the rule: devicetree overlays, the device description and the verification plan are outside KiCad; there is no per-variant ERC, DRC or absent-state check; and the variant data lives inside the schematic, edited in the GUI, so a hand edit could diverge from the variant file. A generator is needed, but a thin one: it writes KiCad's own variant data from the TOML files, lets `kicad-cli` produce the fab outputs, and adds the checks and the software outputs.

## 6. Absent-state check

Every variant is checked on the schematic netlist (the XML netlist, which carries every variant's overrides), per scenario: **unfitted** (the variant's DNP set) and **unpowered** (for each switched block, its switch off with everything else on, plus the suspend state of power tree §6.5).

1. **Load.** Parse the XML netlist: components with their `Block`, fields and per-variant overrides; nets with their nodes and pin types; mark each component fitted or not for the variant.
2. **Rails.** Classify supply nets (power symbols and `NetRole = supply`). A rail is live if one fitted source drives it and, in the unpowered scenario, its switch is on. Propagate through switches and regulators.
3. **Per signal net**, with the fitted nodes only:
   - *floating input:* at least one input or bidirectional pin, and no driver (output, open-drain with a pull-up to a live rail, or a pull resistor to a live rail or ground) → error;
   - *back-powering:* a pin whose IO supply rail is dead, and a pull-up, driver or bus on the net whose rail is live, with no isolator between them (an isolator is a part whose enable is tied to the dead rail's domain) → error;
   - *bus held:* an open-drain bus (I2C, wired-OR interrupt) with a fitted device on a dead rail → error unless isolated;
   - *strap change:* a net with `NetRole = strap` whose resolved level (from fitted pulls) differs from the strap's declared level in the full variant → error;
   - *enable default:* an enable net whose resolved power-up level is not the off state (PCB-A-13 [Q1], BRD-019) → error.
4. **Promise.** Every block bound by a must requirement in the variant's `promise` is `fit` or `alternate` → error otherwise.
5. **Boundary.** A net that connects two blocks and is not in either block's interface list → warning (rule 4).
6. **Report** by level: findings 3–4 are Q0 for supply and battery nets and Q1 otherwise; 5 is Q1 as a warning (RFC 0010 rule 1: untagged is Q1).

Known limit: the check sees the schematic, not firmware ordering. Rules such as "park I2S low before removing DAC_DIG_1V8" stay review items until the driver sequence is tested on the bench.

## 7. Gaps the schematic must close

The gaps still open, for the schematic or for bring-up. Closed gaps are folded into the block records; their numbers are not reused.

| # | Block(s) | Open gap | What closes it |
|---|---|---|---|
| G2 | `blk.dac-l`, `blk.dac-r` | The CS43198 control pins tolerate only VL + 0.3 V (BOM §4.2), so I2C2 reaches both DACs through an SN74LVC2G66 closed by DAC_DIG_1V8, with a DNP bypass (line 133; the TCA9406 does not fit: VCCB ≥ 2.3 V), and series-resistor footprints sit on the I2S lines at the DAC end (line 134). Whether the CS43198 control pins are fail-safe unpowered is **UNVERIFIED**; it decides whether `production` fits the switch or its bypass (BOM §7 item 34) | CS43198 fail-safe behaviour, from the datasheet or the bench |
| G4 | `blk.rp2354` | The passive I2S taps (BRD-041), UART0 and `RP_IRQ` reach the RP2354A while RP_3V3 and RP_IOVDD_1V8 can be off. They land on FT pins only (GPIO0–25 accept 3.63 V at IOVDD = 0 V, absolute maximum; pinout v1), behind 0 Ω tap footprints (line 134, stub ≤ 1 mm, PCB-A-12); injection current into an unpowered FT pad is **UNVERIFIED** | A series value sized to the RP2350's injection limit, or a rule that the RP rails are on whenever I2S1 runs |
| G6 | `blk.nfc-tag` | Tag supply range and current on vcca1v8_pmu **UNVERIFIED** (NXP data sheet not retrieved; line 125) | The NXP data sheet |
| G9 | `blk.fp-controls` | Touch INT is the GT911 address strap; with no faceplate or a different controller its level at reset is undefined | A board pull footprint on touch INT (`FP_TP_INT`, pinout v1), value and selected address from the GT911 sheet (**UNVERIFIED**, pinout v1 O7); a `strap` net role for the check (§6) |
| G13 | `blk.radio`, `blk.microsd` | RK809 SWOUT2 discharge on vcc3v3_sd **UNVERIFIED** (power tree §5); 1 kΩ discharge footprints, DNP, on vcc3v3_sd and on vcc3v3_wl, which the TPS22916C's quick output discharge already empties (lines 50, 131). Radio module sequencing **UNVERIFIED** | Bring-up: fit the 1 kΩ only if the rail holds after switch-off (line 131); the Murata module datasheet |
| G17 | `blk.emmc` | The 16 GB production option, Samsung KLMAG1JETD-B041 (line 138): land and height **UNVERIFIED** (NDA datasheet) | The datasheet, before the production variant is accepted |
| G18 | `blk.lpddr4x` | The 2 GB fallback (ADR 0013) has no part, land or rkbin blob check (BOM §7 item 38) | Land and rkbin support checked before it is listed as an accepted alternate |
| G21 | `blk.audio` | No hardware guarantee that the I2S lines are parked before DAC_DIG_1V8 is removed (power tree §5 states it as a software step); series footprints at the DAC end (line 134) | A driver sequence test at bring-up |

## 8. Sources

- RFC 0011 and RFC 0010, rfcs repository.
- BOM v1 §2 tables, §4.2, §4.3, §7; power tree v0 §2, §3, §4.12, §5, §6; PCB design constraints; pinout v1; board requirements; ADR 0013, ADR 0016, ADR 0019, ADR 0020, ADR 0026.
- System hardware support spec (Draft, 2026-10-23); t1 faceplate interface v1 and t1 ADRs 0004, 0005; hats `standard/` HAT interface v2 and ADR 0006 (RFC 0014), RFC 0015.
- KiCad 10.0 Schematic Editor manual, "Design variants", docs.kicad.org/10.0/en/eeschema (read 2026-10-24); KiCad 10.0 sources `eeschema/sch_io/kicad_sexpr/sch_io_kicad_sexpr.cpp` and `sch_io_kicad_sexpr_parser.cpp`, `eeschema/schematic_settings.cpp` (gitlab.com/kicad/code/kicad, branch 10.0, read 2026-10-24); `kicad-cli` 10.0.7 help and test exports on the developer machine (2026-10-24).
