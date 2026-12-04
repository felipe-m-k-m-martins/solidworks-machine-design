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

## File report script

`tools/sw_report.py` reads the SolidWorks files directly, without SolidWorks, and prints for each folder:

- the components of each assembly with their instance count, marking the screws that come from the SolidWorks Toolbox and their size configuration;
- the material assigned in each part file;
- any part referenced by an assembly that is missing from the folder (the script then exits with status 1);
- part files of the folder that no assembly uses.

It needs only Python 3.10 or later, with no extra packages:

```
python tools/sw_report.py                 # both folders, plain text
python tools/sw_report.py vane-compressor # one folder
python tools/sw_report.py --markdown      # Markdown tables
python -m unittest discover -s tools      # tests
```

The tests also run on GitHub Actions at every push. The script and its tests were added in December 2026, after the original project. They only read the files and do not change them. The format was worked out from the files in this repository (saved with a 2015 or later SolidWorks version), so files from other versions may not be read correctly.

## Repository structure

```
solidworks-machine-design/
├── README.md
├── .gitattributes
├── .gitignore
├── .github/workflows/tests.yml
├── tools/
│   ├── sw_report.py
│   └── test_sw_report.py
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

Felipe Martins, Mechatronics Engineering student at UTFPR, double degree at ENSTA.
[LinkedIn](https://www.linkedin.com/in/felipe-m-k-m-martins)
