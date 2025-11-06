## Vita The Pet Girl of Sakurasou Process Tool

* A script tool for processing the game Vita Sakurasou, capable of unpacking key assets from the game.



### Format Desc

| Format        | Des                                                                                                                                                                                                                                                                    |
|---------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| *.gxt, *.loc  | Image File format, can use [ScarletConvert](tools/ScarletConvert) to extract => png (actually, *.loc is a *.gxt file) <br/><br/> *.png can use [ImageMagick](tools/ImageMagick) convert *.png => *.tga first, then use [psp2gxt](tools/psp2gxt) convert *.tga => *.gxt |
| *.csu, *.cbg  | Image group pack file, can use [ScarletConvert](tools/ScarletConvert) to extract => png                                                                                                                                                                                |
| *.cpk         | Total compression pack file, can use [YACpkTool](tools/YACpkTool) to extract & repack                                                                                                                                                                                  |
| *.ssb         | Script File (not find edit function)                                                                                                                                                                                                                                   |
| *.tipd        | TIPS text file (not find edit function)                                                                                                                                                                                                                                |
| *.tmd         | Team desc text file (not find edit function)                                                                                                                                                                                                                           |
| *.tskd        | Task desc text file (not find edit function)                                                                                                                                                                                                                           |