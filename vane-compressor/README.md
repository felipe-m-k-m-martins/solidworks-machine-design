# Vane compressor

![Isometric view](images/hero.png)

> Modeled after Project [TODO: project number and name in the book] of *[TODO: book title]* ([TODO: author], [TODO: edition, year]).

## Overview

[TODO: 2 to 3 sentences, in your own words, on what this machine does and how it works.]

## What is in this folder

| Path | Content |
|---|---|
| `cad/native/` | SolidWorks parts and assembly (SolidWorks [TODO: version]) |
| `cad/step/` | STEP export of the assembly, for any CAD software |
| `cad/stl/` | STL export of the assembly (GitHub previews it in the browser) |
| `drawings/` | PDF technical drawings generated from the model |
| `docs/` | Bill of materials and modeling notes |
| `images/` | Renders, exploded view and section view |

## Bill of materials

| Item | Part | Qty | Material |
|---|---|---|---|
| 1 | [TODO] | [TODO] | [TODO] |

## Modeling notes

Keep only the lines that apply and are true for this model.

- Assembly mates: [TODO: how the assembly is constrained]
- Interference check: [TODO: result]
- Total mass: [TODO: value and material assumptions]

## How to open

- SolidWorks: open the `.SLDASM` file in `cad/native/` (SolidWorks [TODO: version] or newer).
- Other CAD software: import the `.step` file from `cad/step/`.
- Browser: click the `.stl` file in `cad/stl/` for the 3D preview.

## Source and credit

Design from the book cited above. Modeling, assembly and drawings by Felipe Martins. See the [main README](../README.md) for usage terms.
