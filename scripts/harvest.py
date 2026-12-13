from pathlib import Path as P
import hashlib,shutil
a=P('analysis')
p=P((a/'entry.txt').read_text())
for f in list(p.glob('*.bin'))+[p/'matlab.log']:
 if f.is_file():shutil.copy2(f,a/f.name)
(a/'SHA256SUMS').write_text(''.join(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+f.name+'\n' for f in sorted(a.iterdir()) if f.is_file()))
