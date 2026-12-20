import json
import struct
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")

def read_dbf(path):
    with open(path, "rb") as f:
        header = f.read(32)
        num_rec, hdr_len, rec_len = struct.unpack("<IHH", header[4:12])
        fields = []
        while True:
            fd = f.read(32)
            if not fd or fd[0] == 0x0D:
                break
            name = fd[:11].split(b"\x00")[0].decode("latin1")
            ftype = chr(fd[11])
            flen = fd[16]
            fields.append((name, ftype, flen))
        f.seek(hdr_len)
        rows = []
        for _ in range(num_rec):
            rec = f.read(rec_len)
            if not rec or rec[0] == 0x2A:
                continue
            pos = 1
            d = {}
            for name, ftype, flen in fields:
                val = rec[pos:pos+flen].decode("latin1", errors="replace").strip()
                d[name] = val
                pos += flen
            rows.append(d)
    return fields, rows

# Check Municipios DBF
for dbf in (ROOT / "data-fuentes" / "gis").rglob("*.dbf"):
    fields, rows = read_dbf(dbf)
    print(f"\n=== {dbf.relative_to(ROOT)} ({len(rows)} rows) ===")
    print("  Fields:", [f[0] for f in fields])
    if rows:
        print("  Sample:", rows[0])
    # Search key municipalities / parks
    kws = ["Mochima", "Caracas", "Bruzual", "Atures", "Atabapo", "Cedeño", "Independencia", "Casacoima",
           "Antonio Diaz", "Antonio Díaz", "Sucre", "Zamora", "Rivas", "Guaramacal", "Dinira",
           "Aguaro", "Quebrada del Toro", "Henri Pittier", "Uribante", "Moran", "Morán", "Pedraza", "Bolivar", "Bolívar", "Miranda", "Caroni", "Caroní", "Tovar"]
    for kw in ["Mochima", "Bruzual", "Casacoima", "Antonio", "Independencia", "Zamora", "Guaramacal", "Dinira", "Aguaro", "Toro", "Pittier", "Uribante", "Rivas", "Pedraza", "Humboldt", "Guacharo", "Guácharo", "Sierra Nevada", "San Luis", "Maria Lionza", "María Lionza"]:
        hits = []
        for r in rows:
            txt = " | ".join(r.values())
            if kw.lower() in txt.lower():
                hits.append({k: v for k, v in r.items() if v and not k.lower().startswith(("area", "perim", "shape", "id", "cod", "object"))})
        if hits:
            print(f"  [{kw}]: {hits[:4]}")
