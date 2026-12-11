import sys, zipfile, shutil
# usage: patch_omni.py omni.ja jar-path newfile
src, inner, new = sys.argv[1:4]
zin = zipfile.ZipFile(src)
out = src + ".new"
zout = zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED)
for i in zin.infolist():
    data = open(new, "rb").read() if i.filename == inner else zin.read(i.filename)
    zout.writestr(i, data, compress_type=i.compress_type)
zout.close(); shutil.move(out, src)
