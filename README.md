# SolidWorks Machine Design

3D CAD projects modeled in SolidWorks: an oil pump and a vane compressor.

| Oil pump | Vane compressor (exploded view) |
|---|---|
| ![Oil pump assembly](oil-pump/images/assembly.jpg) | ![Vane compressor exploded view](vane-compressor/images/exploded-view.jpg) |

| Project | Contents | Folder |
|---|---|---|
| Oil Pump | 11 parts + full assembly | [`oil-pump`](oil-pump) |
| Vane Compressor | 12 parts + full assembly + 4 drawings (3 part drawings, 1 exploded view) | [`vane-compressor`](vane-compressor) |

## How to open the files

Open the `.SLDASM` file of each project in SolidWorks with all files of that folder kept together. The assemblies and drawings look for their parts in the same folder, so do not move or rename files individually.

File names are in Portuguese (original project language) and mix the spellings "Peca" and "Peça"; they were kept as they are so that the assemblies still find their parts. Folder names and READMEs are in English.

## Repository structure

```
solidworks-machine-design/
├── README.md
├── .gitattributes
├── .gitignore
├── oil-pump/
│   ├── README.md
│   ├── images/
│   ├── Montagem Bombinha De Óleo.SLDASM
│   └── Peca/Peça N - <name>.SLDPRT
└── vane-compressor/
    ├── README.md
    ├── Montagem.SLDASM
    ├── Peca/Peça N - <name>.SLDPRT
    └── *.SLDDRW
```

## Attribution and usage

The 3D models, assemblies and drawings are my own modeling work, shared for portfolio and educational purposes. The underlying designs come from the book *Desenhista de Máquinas*. This repository does not reproduce pages, figures, tables or text from the book. No license is granted for reuse or redistribution of the files. If you want to use them, please contact me.

## Author

Felipe Martins, Mechatronics Engineering student at UTFPR, double degree at ENSTA Bretagne.
[LinkedIn](https://www.linkedin.com/in/felipe-m-k-m-martins)
