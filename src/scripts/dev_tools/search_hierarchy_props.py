import glob
import re

for f in glob.glob('serving/powerbi/**/*.json', recursive=True):
    with open(f, 'r', encoding='utf-8', errors='ignore') as fp:
        t = fp.read()
        m = re.findall(r'(\b[a-zA-Z]*(?:expand|collapse|hierarchy|drill|tree)[a-zA-Z]*\b)', t, re.IGNORECASE)
        if m:
            print(f, set(m))
