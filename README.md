## Vita The Pet Girl of Sakurasou Process Tool

* A script tool for processing the game Vita Sakurasou, capable of unpacking key assets from the game.

### Showcase

![2025-12-11-181732-864420.png](screenshots/2025-12-11-181732-864420.png)
![2025-12-11-182611-415568.png](screenshots/2025-12-11-182611-415568.png)

### Format Desc

| Format       | Desc                                                                                                                                                                                                                                                                   |
|--------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| *.gxt, *.loc | Image file format, can use [ScarletConvert](tools/ScarletConvert) to extract => png (actually, *.loc is a *.gxt file) <br/><br/> Use [repack_png_resources.py](repack_png_resources.py) to rebuild PNG resources: Pillow writes TGA directly, then [psp2gxt](tools/psp2gxt) converts TGA => GXT. |
| *.gxttl      | Image tile file group format ([Format desc](format_desc/XTTL_desc.md)), can use [ScarletConvert](tools/ScarletConvert) to extract => png <br/><br/> *.png can use [gxttl_tool.py](gxttl_tool.py) repack *.png => *.gxttl                                               |
| *.csu, *.cbg | Image group pack file, can use [ScarletConvert](tools/ScarletConvert) to extract => png                                                                                                                                                                                |
| *.cpk        | Total compression pack file, can use [YACpkTool](tools/YACpkTool) to extract & repack                                                                                                                                                                                  |
| *.ssb        | Script File, can use [ssb_extractor.py](ssb_extractor.py) to extract => csv,  [apply_translate_to_ssb.py](apply_translate_to_ssb.py) to repack *.ssb                                                                                                                   |
| *.tipd       | TIPS text file, can use [tipd_extractor.py](tipd_extractor.py) to extract => csv, [apply_translate_to_tipd.py](apply_translate_to_tipd.py) to repack *.tipd                                                                                                            |
| *.tskd       | Task desc text file, can use [tskd_extractor.py](tskd_extractor.py) to extract => csv, [apply_translate_to_tskd.py](apply_translate_to_tskd.py) to repack *.tskd                                                                                                       |
| *.tmd        | Team desc text file, can use [tmd_extractor.py](tmd_extractor.py) to extract => csv, [apply_translate_to_tmd.py](apply_translate_to_tmd.py) to repack *.tmd                                                                                                            |
| *.cmed       | Ranking comment text file, can use [cmed_extractor.py](cmed_extractor.py) to extract => csv, [apply_translate_to_cmed.py](apply_translate_to_cmed.py) to repack *.cmed                                                                                                 |

---------------------

### CI Tool Usage Guide

#### First-time Setup

1. Place the original game `DATA.cpk` file into the `project_dir/CI/Original` folder before first use.

2. Place the original dlc `DATA.cpk` file into the `project_dir/CI/Original/addcont` folder before first use.

file tree like this:

```
CI/Original/
│
├── addcont
│ └── DR01000000000000
│   └── DATA.cpk
│ └── DR02000000000000
│   └── DATA.cpk
│ └── DR03000000000000
│   └── DATA.cpk
│ └── DR04000000000000
│   └── DATA.cpk
│
└── DATA.cpk
```

3. Execute the extraction command:

```shell
python auto_ci.py extract
```

#### Subsequent Usage

After successful extraction, as long as you don't delete the CI folder, you can directly execute the repack command:

```shell
python auto_ci.py repack
```

#### Output Location

After the process completes, the rePatch patch will be placed in the `project_dir/CI/Product` folder.


> Note: The extract command only needs to be run once initially. For all subsequent repacking operations, you can
> directly use the repack command.


---------------------

## Thanks

[Pillow](https://github.com/python-pillow/Pillow)

[Scarlet](https://github.com/xdanieldzd/Scarlet)

[YACpkTool](https://github.com/Brolijah/YACpkTool)

[VitaSDK](https://github.com/vitasdk/)

[SakurasouTranslateTool](https://github.com/IchinichiQ/SakurasouTranslateTool)
