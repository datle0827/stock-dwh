import glob
import re

for f in glob.glob('serving/powerbi/**/*.json', recursive=True):
    with open(f, 'r', encoding='utf-8', errors='ignore') as fp:
        t = fp.read()
        m = re.findall(r'"Top"\s*:\s*\{[^}]+\}', t)
        if m:
            print(f, m[:2])
