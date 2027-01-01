# T1 interfaces

The interfaces the T1 owns, as data. Each folder holds one interface: `interface.toml` (schema `opendap.interface/v1`: its identity, revision, specification, connector and the components that implement it) and the data files it names. Their JSON schemas are in [`schemas/`](schemas/) (`interface`, `interface-contacts`, `hat-mount-host`, `hat-port-power`, `faceplate-power`). The specifications keep their prose; their tables of facts are rendered from the data here and checked against it.

| Interface | Data | Specification | Implemented by |
|---|---|---|---|
| `faceplate/` | `contacts.toml`: contact, line and group of the 51 FH35C-51S contacts, the identity-core flags; `power.toml`: the supply rails (contacts, budgets, fault ceilings, body sources, capacitance) and the backlight caps (full-scale current, string forward voltage, `BL_LEDA` maximum) | [Faceplate interface](../product/docs/specs/faceplate-interface.md) §1.1, §2.2 | The main board ([`board/hardware/pinout/faceplate-host.toml`](../board/hardware/pinout/faceplate-host.toml), read by the generator, rendered in [pinout v1](../board/docs/specs/pinout.md) §8.2); the touch faceplate ([faceplate flex](../faceplates/touch/docs/specs/faceplate-flex.md) §2.3, §4) |
| `hat-mount/` | `contacts.toml`: contact, line and group of the 50 DF40C-50 contacts; `power.toml`: the T1's power on the HAT port, the parts that limit it (library part keys, libs part record datasheet ids) and the contact margin ([RFC 0025](https://github.com/opendap-project/rfcs/blob/main/text/0025-the-t1-hat-mount-as-a-t1-interface.md)); `interface.toml` `[mating]`: which row of each receptacle the cable leaves over and the map header contacts meet receptacle contacts by, checked with `df40.py` (the DF40's face-to-face mating) and against the main board's PCB; it carries hats `standard/` interface `hat-v2` | [HAT flat cable](../board/docs/specs/hat-flat-cable.md) §3 (contacts, mating), §9.1 | The main board ([`board/hardware/pinout/hat-mount-host.toml`](../board/hardware/pinout/hat-mount-host.toml), read by the generator); the HAT flat cable |

## Tool

```sh
python3 interfaces/interfaces.py render    # rewrite the generated tables
python3 interfaces/interfaces.py check     # exit 1 when the data or a document disagrees
python3 -m unittest discover -s interfaces/tests
```

Run from the t1 root with Python 3.11 or later and `jsonschema`. `check` validates the data against the schemas; for the HAT mount it checks every contact once, a board net for every line, as many `VBUS` contacts as power grounds, the contact margins against BRD-049, and every datasheet id in the libs part record of the release the board pins, under its part's maker key. For the faceplate it validates the data (every contact once, ground and reserved contacts consistent, the board map on the same contacts), reports a stale generated table, checks each rail's contacts against the contact map and each number of `power.toml` against its cell, checks the backlight caps against §2.2, §2.3, §6 and FI-E03, and compares the identity-core paragraph of the faceplate interface §1.1 and the touch faceplate flex's pair list (§2.3) and conductor map Line column (§4) with the data.

## Faceplate anchors

`faceplate/interface.toml` `[mechanical] anchors` gives the four screw centres, the screw, its side, and the faceplate's standoffs (outer diameter, z range). An optional `fastener` table says how the screw holds at every anchor: `joint` (`tapped`, `captive-nut`, `insert` or `self-tapping`), `nut` (required for a captive nut or an insert), `bore_mm`, `screw_length_mm` and `torque_n_m` (each `[min, max]`; torque in N m), with `status` and `source`. Units are in the key names; an unknown key is rejected, and `check` refuses a range out of order.

## License

Data and documentation: **CC BY-SA 4.0** (`CC-BY-SA-4.0`); the schemas: **MPL 2.0** (`MPL-2.0`); the tool and its tests: **GNU GPL v3.0 or later** (`GPL-3.0-or-later`).
