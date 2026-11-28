# Glue a file that was saved from a browser page in base64 chunks (part_0.json, part_1.json, ...) back into one binary.
#   py join_parts.py <dir with part_*.json> <out file, e.g. model.glb>
# Each part is a JSON string (or text that contains one) with a base64 piece of the file.
import json, base64, sys, os, glob
if len(sys.argv) < 3: sys.exit('usage: py join_parts.py <dir with part_*.json> <out file>')
d = sys.argv[1]; out = sys.argv[2]
parts = sorted(glob.glob(os.path.join(d, 'part_*.json')), key=lambda p: int(p.split('_')[-1].split('.')[0]))
with open(out, 'wb') as f:
    for p in parts:
        s = open(p, encoding='utf-8').read().strip()
        try: s = json.loads(s)
        except Exception:
            i = s.find('"'); s = json.loads(s[i:s.rfind('"') + 1])
        f.write(base64.b64decode(s))
print(len(parts), 'parts ->', os.path.getsize(out), 'bytes')
