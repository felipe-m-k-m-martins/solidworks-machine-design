# Vane Compressor

Complete 3D model of a vane compressor in SolidWorks: 12 parts, 1 assembly and 4 technical drawings, modeled from scratch following the machine design project in the book *Desenhista de Máquinas*.

![Vane compressor, exploded view of the assembly in SolidWorks](images/exploded-view.jpg)

## Files

- `Montagem.SLDASM`: full assembly, with an exploded view. The socket head cap screws come from the SolidWorks Toolbox and are not in this folder: without Toolbox, SolidWorks recreates them on opening and some of their mates may report errors.
- 12 part files: `Peca 1`, `Peca 3`, `Peca 5` to `Peca 14`
- `Peça 1 - Tampa.SLDDRW`: cover drawing with section view
- `Peça 14 - Corpo.SLDDRW`: body drawing with section and partial section views
- `Peça 9 - Bico.SLDDRW`: nozzle drawing with section and partial section views
- `Vista Explodida.SLDDRW`: exploded view drawing of the assembly

## Parts and materials

Materials are the ones assigned in each part file from the SolidWorks material library. The assembly uses three vanes (part 11), two nozzles (part 9), two gaskets of part 8 and socket head cap screws. The spring (part 12) is modeled as a part but is not placed in the assembly.

| Part | Name | English | Material |
|---|---|---|---|
| 1 | Tampa | Cover | Gray cast iron |
| 3 | Guarnição | Gasket | not assigned |
| 5 | Guarnição | Gasket | Neoprene |
| 6 | Prensa Estopa | Gland | Gray cast iron |
| 7 | Eixo | Shaft | AISI 1020 |
| 8 | Guarnição | Gasket | Neoprene |
| 9 | Bico | Nozzle | AISI 1020 |
| 10 | Excêntrico | Eccentric | Commercial bronze with lead |
| 11 | Palheta | Vane | Thornel Mat VMA (library material) |
| 12 | Mola | Spring | Galvanized steel |
| 13 | Guarnição | Gasket | Neoprene |
| 14 | Corpo | Body | Gray cast iron |

## Modeling features

Helical spring, hexagonal nozzles with machined threads (M12 and M15 sketches), M42 thread on the gland, threaded holes (#10-24 and 5/16-18), lubricant hole in the body, vane slots in the shaft, fillets, chamfers and circular hole patterns.

## Tools

SolidWorks (files saved with an Education license)
