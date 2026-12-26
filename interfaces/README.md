# T1 interfaces

The interfaces the T1 owns, as data. Each folder holds one interface: `interface.toml` (schema `opendap.interface/v1`: its identity, revision, specification, connector and the components that implement it) and the data files it names. The specifications keep their prose; their tables of facts are rendered from the data here and checked against it.

| Interface | Data | Specification | Implemented by |
|---|---|---|---|
| `faceplate/` | `contacts.toml`: contact, line and group of the 51 FH35C-51S contacts, the identity-core flags | [Faceplate interface](../product/docs/specs/faceplate-interface.md) | The main board ([`board/hardware/pinout/faceplate-host.toml`](../board/hardware/pinout/faceplate-host.toml), read by the generator, rendered in [pinout v1](../board/docs/specs/pinout-v1.md) §8.2); the touch faceplate ([faceplate flex](../faceplates/touch/docs/specs/faceplate-flex.md) §2.3, §4) |

## Tool

```sh
python3 interfaces/interfaces.py render    # rewrite the generated tables
python3 interfaces/interfaces.py check     # exit 1 when the data or a document disagrees
python3 -m unittest discover -s interfaces/tests
```

Run from the t1 root with Python 3.11 or later. `check` validates the data (every contact once, ground and reserved contacts consistent, the board map on the same contacts), reports a stale generated table, and compares the identity-core paragraph of the faceplate interface §1.1 and the touch faceplate flex's pair list (§2.3) and conductor map Line column (§4) with the data.

## License

Data and documentation: **CC BY-SA 4.0** (`CC-BY-SA-4.0`); the tool and its tests: **GNU GPL v3.0 or later** (`GPL-3.0-or-later`).
