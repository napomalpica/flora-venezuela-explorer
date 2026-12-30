# =============================================================================
# libro_excel_version.py
# -----------------------------------------------------------------------------
# Libro de Excel para consultar las especies sin abrir los CSV: se arma solo con las tablas
# de scripts/exportar_version.mjs, sin añadir ni cambiar ningún dato, y después se relee y
# se compara con ellas. Los CSV siguen siendo la versión completa y citable.
#
# Uso:  python scripts/libro_excel_version.py 1.0
# =============================================================================
import csv
import sys
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

VERSION = sys.argv[1] if len(sys.argv) > 1 else "1.0"
P = Path(__file__).resolve().parent.parent / "publicacion"
D = P / f"version_{VERSION}"
SALIDA = P / f"flora-venezuela-{VERSION}.xlsx"
csv.field_size_limit(10**9)
MAX_CELDA = 32767   # límite de Excel
NUMERICAS = {"altitud_min_m", "altitud_max_m", "n_estados_presencia", "nivel_respaldo"}
CURSIVA = {"nombre_aceptado", "genero"}
ROTULOS = {"nombre_aceptado": "Especie", "autor": "Autor", "familia": "Familia", "genero": "Género", "grupo": "Grupo", "estatus": "Estatus",
           "tambien_cultivada": "También cultivada", "invasora": "Invasora", "forma_de_vida": "Forma de vida", "altitud_min_m": "Altitud mín. (m)",
           "altitud_max_m": "Altitud máx. (m)", "libro_rojo_2020": "Libro Rojo 2020", "uicn": "UICN", "nivel_respaldo": "Nivel de respaldo",
           "cuenta_en_el_total": "Cuenta en el total", "estados_presencia": "Estados con presencia", "n_estados_presencia": "N.º de estados",
           "estados_posibles": "Estados posibles", "estados_solo_cultivada": "Estados, solo cultivada", "powo_id": "Identificador POWO",
           "nombre_comun": "Nombre común", "lengua_indigena": "Lengua indígena", "obra": "Obra", "pagina": "Página", "tipo": "Tipo",
           "cita_completa": "Referencia", "enlace": "Enlace", "estado_sigla": "Sigla", "estado": "Estado", "archivo": "Tabla", "columna": "Columna",
           "explicacion": "Explicación"}
HOJAS = [("Especies", "01_especies.csv", ["nombre_aceptado", "autor", "familia", "genero", "grupo", "estatus", "tambien_cultivada", "invasora", "forma_de_vida",
                                         "altitud_min_m", "altitud_max_m", "libro_rojo_2020", "uicn", "estados_presencia", "n_estados_presencia", "estados_posibles",
                                         "estados_solo_cultivada", "nivel_respaldo", "cuenta_en_el_total", "powo_id"]),
         ("Nombres comunes", "07_nombres_comunes.csv", ["nombre_aceptado", "nombre_comun", "lengua_indigena", "obra", "pagina", "powo_id"]),
         ("Bibliografía", "11_bibliografia.csv", ["tipo", "cita_completa", "enlace"]),
         ("Siglas de estados", "12_estados.csv", ["estado_sigla", "estado"]),
         ("Columnas", "00_diccionario.csv", ["archivo", "columna", "explicacion"])]
ANCHOS = {"nombre_aceptado": 32, "autor": 26, "estatus": 32, "estados_presencia": 40, "cita_completa": 110, "enlace": 48, "explicacion": 90, "obra": 38,
          "nombre_comun": 30, "estado": 40, "archivo": 32, "columna": 24, "familia": 18, "grupo": 19}


def leer(archivo, columnas):
    with open(D / archivo, encoding="utf-8-sig", newline="") as f:
        return [[r[c] for c in columnas] for r in csv.DictReader(f)]


def valor(c, v):
    return None if v == "" else int(v) if c in NUMERICAS else v


def main():
    datos = {h: leer(a, cols) for h, a, cols in HOJAS}
    libro = Workbook(write_only=True)
    libro.properties.title = f"Flora vascular de Venezuela, versión {VERSION}"
    libro.properties.creator = "Napoleon Malpica"
    leeme = (D / "LEEME.md").read_text(encoding="utf-8").splitlines()
    cita = next(x[2:] for x in leeme if x.startswith("> Malpica"))
    hoja = libro.create_sheet("Léeme")
    hoja.column_dimensions["A"].width = 120
    cuenta = sum(r[HOJAS[0][2].index("cuenta_en_el_total")] == "si" for r in datos["Especies"])
    miles = lambda n: f"{n:,}".replace(",", ".")
    for i, t in enumerate([
            f"Flora vascular de Venezuela, versión {VERSION}",
            f"{miles(cuenta)} especies aceptadas de plantas vasculares, con su estatus, su conservación y los estados donde se han registrado. Las otras "
            f"{miles(len(datos['Especies']) - cuenta)} llevan «no» en «Cuenta en el total», porque la bibliografía cuestiona su presencia.",
            "«Estados con presencia»: al menos una fuente documenta allí la planta silvestre. «Estados posibles»: una obra que abarca varios estados la cita, sin decir en cuál está.",
            "Que un estado no figure no significa que la planta falte allí.",
            "Este libro es un resumen para consultar. Qué fuente dice cada dato está en las tablas CSV que lo acompañan (03_distribucion.csv y siguientes).",
            "Cómo citar: " + cita,
            "Recopilación y curación: CC BY 4.0. Los datos de otras fuentes conservan su licencia (LICENCIA.txt)."]):
        c = WriteOnlyCell(hoja, value=t)
        c.font = Font(bold=i == 0, size=16 if i == 0 else 11)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        hoja.append([c])
    for h, _, cols in HOJAS:
        hoja = libro.create_sheet(h)
        hoja.freeze_panes = "B2"
        for i, c in enumerate(cols, 1):
            hoja.column_dimensions[get_column_letter(i)].width = ANCHOS.get(c, 16)
        hoja.auto_filter.ref = f"A1:{get_column_letter(len(cols))}{len(datos[h]) + 1}"
        cab = []
        for c in cols:
            x = WriteOnlyCell(hoja, value=ROTULOS[c])
            x.font, x.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="2F5D3A")
            x.alignment = Alignment(wrap_text=True, vertical="center")
            cab.append(x)
        hoja.append(cab)
        cursiva = Font(italic=True)
        for r in datos[h]:
            fila = []
            for c, v in zip(cols, r):
                if len(v) > MAX_CELDA:
                    raise SystemExit(f"{h}: celda de {len(v)} caracteres en «{c}»")
                x = WriteOnlyCell(hoja, value=valor(c, v))
                if isinstance(x.value, str):
                    x.data_type = "s"   # nunca fórmula
                if c in CURSIVA:
                    x.font = cursiva
                fila.append(x)
            hoja.append(fila)
    libro.save(SALIDA)
    copia = load_workbook(SALIDA, read_only=True)
    for h, _, cols in HOJAS:
        leido = [list(f) for f in copia[h].iter_rows(min_row=2, max_col=len(cols), values_only=True)]
        if leido != [[valor(c, v) for c, v in zip(cols, r)] for r in datos[h]]:
            raise SystemExit(f"FALLA: la hoja «{h}» no coincide con su tabla")
        print(f"  OK    {h}: {len(leido)} filas, iguales a su tabla")
    print(f"  {SALIDA.name}: {SALIDA.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
