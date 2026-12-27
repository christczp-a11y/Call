# How wide Inter's letters are, for the stand-in SwiftUI: "weight character width", the width in parts of the letter size. Usage: python3 widths.py FOLDER_WITH_INTER > widths.txt
# Apple's own font may not be copied to Linux. Inter is free (SIL Open Font License) and close; SwiftUI.swift corrects what is left with ratios measured on real pictures.
import sys
from fontTools.ttLib import TTFont
print('# weight character width, Inter')
for weight,name in ((400,'Regular'),(500,'Medium'),(600,'SemiBold'),(700,'Bold'),(800,'ExtraBold'),(900,'Black')):
    f=TTFont(f'{sys.argv[1]}/Inter-{name}.otf'); u=f['head'].unitsPerEm; cmap=f.getBestCmap(); h=f['hmtx']
    for c in [*range(0x20,0x7F),*range(0xA0,0x180),0x2013,0x2014,0x2018,0x2019,0x201C,0x201D,0x2022,0x2026,0xD7]:
        if c in cmap: print(weight,c,round(h[cmap[c]][0]/u,4))
