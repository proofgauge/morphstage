"""Rebuild the four pre-existing long garment examples through v5 itself."""
import subprocess
import sys
from pathlib import Path
from . import ROOT,actors


def main(folder):
    folder.mkdir(parents=True,exist_ok=False)
    for motion,script,args,look,extra in [
        ('stand','poses',['stand'],1,[]), ('walk','actions',['walk'],1,['--loop']),
        ('stoop','stress',['stoop'],31,['--loop']), ('clasp','cast',['1','clasp'],14,[])]:
        body=folder/(motion+'-body.npz')
        v5=ROOT/'v5'
        gnm=['--gnm',str(actors.GNM_DIR.resolve())]
        subprocess.run([sys.executable,'-I',str(v5/(script+'.py')),*args,body,*gnm],check=True)
        subprocess.run(['blender','-b','--factory-startup','--disable-autoexec','-t','2',
                        '--python-exit-code','1','-P',str(v5/'wardrobe.py'),'--',body,
                        v5/'wardrobe.csv',folder/(motion+'.npz'),'--look',str(look),
                        '--report',folder/(motion+'.csv'),*extra,*gnm],check=True)

if __name__=='__main__':
    main(Path(sys.argv[1]))
