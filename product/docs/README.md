# Documentation

| Folder | Contents |
|---|---|
| [`specs/`](specs/) | T1 specifications: interfaces between components, such as the [faceplate interface](specs/faceplate-interface.md) and the [case and main board interface](specs/case-board-interface.md), and the T1's own behaviour and values, such as [controls and the status LED](specs/controls-and-status-led.md), the [experience budgets](specs/experience-budgets.md), the T1 [electronics integration and verification](specs/electronics-integration-verification.md) (its modules, interaction matrix and evaluation rows), and what the T1 needs from the Blackbird OS image ([OS support](specs/os-support.md)). Generic software specifications (audio profiles, devices and sync) are in [system](https://github.com/opendap-project/blackbird/tree/main/docs/specs), and the interface mockups in [blackbird `ui/`](https://github.com/opendap-project/blackbird/tree/main/ui/renders/web) (RFC 0008). |
| [`reference/`](reference/) | Generated references: the [product records](reference/records.md) (RFC 0024), the schemas the tables of the experience budgets and of the controls and status LED are rendered from. |
| [`adr/`](adr/) | Architecture Decision Records: decisions already taken. |
| [`requirements/`](requirements/) | Product requirements (PRD). Each requirement has an ID, a priority (**must** / **should**) and a status. |

Only information confirmed by the maintainers is recorded here. Earlier experiments are not a source.
