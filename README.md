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
python -m unittest discover -s tools      # tests of all scripts
```

The tests also run on GitHub Actions at every push. The script and its tests were added in December 2026, after the original project. They only read the files and do not change them. The format was worked out from the files in this repository (saved with a 2015 or later SolidWorks version), so files from other versions may not be read correctly.

## Preview image script

`tools/sw_preview.py` extracts the preview images that SolidWorks stores inside each file: the 640x480 thumbnail of every part, assembly and drawing, and the image of each drawing sheet. It writes them as PNG files to `previews/<folder>/`, together with `previews/index.md`, a gallery that shows them side by side. This makes it possible to look at every part and drawing without SolidWorks. The `previews/` folder is not committed.

```
python tools/sw_preview.py                  # both folders -> previews/
python tools/sw_preview.py oil-pump         # one folder
python tools/sw_preview.py --out /tmp/prev  # another output folder
```

It uses the same section reader as `sw_report.py` and needs no extra packages. It exits with status 1 if a file has no preview stored. The images are the ones SolidWorks saved with the files, so they show each model as it was last saved. This script and its tests were added in December 2026, after the original project, and only read the files.

## Drawing script

`tools/sw_drawings.py` reads the drawing files (`.SLDDRW`) without SolidWorks and prints, for each drawing, its sheets with paper size and scale, its views with the sheet they are on, and the model file each view shows. It also says whether that model file name is in the same folder as the drawing, and when it is not, which file of the folder has the same part number. Only file names are printed, not the full paths stored in the drawings.

```
python tools/sw_drawings.py                  # both folders, plain text
python tools/sw_drawings.py --markdown       # Markdown table
python tools/sw_drawings.py --strict         # exit status 1 if a model file name is not in the folder
```

On the current files it reports the exploded view on an A3 sheet at 1:10 showing `Montagem.SLDASM`, and the three part drawings on A4 (1:1 and 2:1) and A3 (1:2) sheets. The three part drawings store model file names that differ from the part files of the folder (for example `Peça 1_Tampo.SLDPRT` instead of `Peca 1 - Tampa.SLDPRT`); the script lists the part file with the same number next to each one. This script and its tests were added in December 2026, after the original project, and only read the files.

## Repository structure

```
solidworks-machine-design/
├── README.md
├── .gitattributes
├── .gitignore
├── .github/workflows/tests.yml
├── tools/
│   ├── sw_report.py
│   ├── sw_preview.py
│   ├── sw_drawings.py
│   ├── test_sw_report.py
│   ├── test_sw_preview.py
│   └── test_sw_drawings.py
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
