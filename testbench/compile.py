"""Build on a local filesystem, including when the checkout path has spaces."""
import tempfile,subprocess,shutil,sys
from pathlib import Path
name,mode=sys.argv[1:]
with tempfile.TemporaryDirectory() as tmp:
    for f in ('rtl/engine.sv','rtl/mesh.sv','testbench/driver.cpp'):
        shutil.copy(f,tmp)
    subprocess.run(['verilator','--cc','--exe','--build','-j','3','--trace',
                    '--top-module','engine','-GKIND='+mode,'-CFLAGS','-DMODE='+mode,
                    'engine.sv','mesh.sv','driver.cpp'],cwd=tmp,check=True)
    shutil.copy(Path(tmp)/'obj_dir/Vengine',name)
