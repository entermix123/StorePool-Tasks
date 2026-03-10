# saves the full binaries to a text file

import re
import os

base = os.path.dirname(os.path.abspath(__file__))

for binary in ["a", "b"]:
    filepath = os.path.join(base, "binaries", binary)
    outpath = os.path.join(base, f"strings_{binary}.txt")
    
    with open(filepath, "rb") as f:
        data = f.read()

    found = re.findall(b'[ -~]{4,}', data)
    
    with open(outpath, "w", encoding="utf-8") as out:
        for s in found:
            out.write(s.decode('ascii') + "\n")
    
    print(f"Binary '{binary}' -> saved to {outpath}")
    