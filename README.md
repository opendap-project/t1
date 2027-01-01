# t1

| Folder | Content |
| --- | --- |
| [`board/`](board/README.md) | Main board of the OpenDAP T1: the SoC-based single board computer, its auxiliary MCUs and simulations |
| [`case/`](case/README.md) | The physical case of the OpenDAP T1: the core with its basic back cover, the device-side HAT case mechanics, and the mount that faceplates attach to |
| [`faceplates/cassette/`](faceplates/cassette/README.md) | Cassette faceplate, inspired by cassette Walkmans |
| [`faceplates/classic/`](faceplates/classic/README.md) | Classic faceplate, inspired by classic portable music players |
| [`faceplates/touch/`](faceplates/touch/README.md) | Touch faceplate, the default faceplate: touch display, status LED, microphone |
| [`side-keys/`](side-keys/README.md) | The side-key strips: the two flex strips that carry the side buttons' switches and mate the board's back |
| [`interfaces/`](interfaces/README.md) | The interfaces the T1 owns, as data: the faceplate interface's contact map and the HAT mount (contact map, power on the HAT port), rendered into the specifications that use them and read by the main board generator |
| [`product/`](product/README.md) | Product integration of the OpenDAP T1: product requirements, the complete assembly and system simulations, built from the exports of every component |

Each folder keeps its own `README.md` and `CLAUDE.md`; the licence texts are in `LICENSES/`. The folders came from the former `board`, `case`, `faceplate-cassette`, `faceplate-classic`, `faceplate-touch` and `t1` repositories with their history ([RFC 0017](https://github.com/opendap-project/rfcs/blob/main/text/0017-naming-and-topology.md)).

## License

This repository follows the [REUSE](https://reuse.software) layout: licence texts in `LICENSES/`, and the root `REUSE.toml` maps every path. Copyright © 2026 The OpenDAP Project.
