# Cuts the white label out of the pictures the app draws of its own cards. usage: crop.py CARDS_DIR OUT_DIR names...
import sys,os
from PIL import Image
src,out,names=sys.argv[1],sys.argv[2],sys.argv[3:]; os.makedirs(out,exist_ok=True)
for n in names:
    im=Image.open(f'{src}/{n}.png').convert('RGB'); w,h=im.size
    im.crop((20,12,w-20,h-12)).save(f'{out}/{n}.png',optimize=True); print(n,(w-40)/2,(h-24)/2,os.path.getsize(f'{out}/{n}.png')//1000,'kB')
