import sys, zipfile, shutil
src = sys.argv[1]
repl = dict(zip(sys.argv[2::2], sys.argv[3::2]))
zin = zipfile.ZipFile(src)
out = src + ".new"
zout = zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED)
for i in zin.infolist():
    data = open(repl[i.filename], "rb").read() if i.filename in repl else zin.read(i.filename)
    zout.writestr(i, data, compress_type=i.compress_type)
zout.close(); shutil.move(out, src)
