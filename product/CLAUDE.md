# T1

Product integration of the OpenDAP T1: product requirements, the complete assembly and system simulations.

## Working here

- Product requirements are in `docs/requirements/`. Update them with the `/opendap:docs-requirement` skill; write an ADR (`/opendap:docs-adr`) only for decisions taken.
- Build the assembly and simulations only from components' `export/` folders (the T1's own components at the same commit, other repositories at the tags `component.toml` pins), following the [component export contract](https://github.com/opendap-project/tools/blob/main/core/docs/specs/component-export.md). Never copy component sources here.
