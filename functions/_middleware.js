// Acceso con contraseña única para la versión de prueba publicada en Cloudflare Pages.
//
// Cloudflare Pages ejecuta este archivo antes de servir cualquier página o dato de docs/
// (carpeta functions/ en la raíz del repositorio, porque el proyecto no fija «Root directory»).
// El navegador muestra su ventana estándar de usuario y contraseña (autenticación HTTP Basic);
// el usuario se ignora y solo se comprueba la contraseña.
//
// La contraseña NO está en el código: es la variable secreta CLAVE_SITIO del proyecto de Pages
// (Settings → Variables and secrets, entorno Production). Si falta, el sitio no se sirve
// (respuesta 503): sin contraseña configurada, nunca queda abierto por error.
// En local (python -m http.server) este archivo no se ejecuta.

// Solo ASCII: es una cabecera HTTP y algunos navegadores muestran mal los acentos en ella.
const REINO = "Flora Vascular de Venezuela - version de prueba";

export async function onRequest({ request, env, next }) {
  const clave = env.CLAVE_SITIO;
  if (!clave) {
    return texto("Acceso no configurado: falta la variable CLAVE_SITIO en Cloudflare Pages.", 503);
  }
  const recibida = claveDeCabecera(request.headers.get("Authorization"));
  if (recibida !== null && (await iguales(recibida, clave))) {
    return next();
  }
  return texto("Se necesita la contraseña de acceso.", 401, {
    "WWW-Authenticate": `Basic realm="${REINO}", charset="UTF-8"`,
  });
}

// «Basic base64(usuario:contraseña)» → contraseña (UTF-8), o null si la cabecera no es válida.
function claveDeCabecera(cabecera) {
  if (!cabecera) return null;
  const [esquema, codificado] = cabecera.split(" ");
  if (!esquema || esquema.toLowerCase() !== "basic" || !codificado) return null;
  let texto;
  try {
    const bytes = Uint8Array.from(atob(codificado), (c) => c.charCodeAt(0));
    texto = new TextDecoder().decode(bytes);
  } catch {
    return null;
  }
  const i = texto.indexOf(":");
  return i < 0 ? null : texto.slice(i + 1);
}

// Comparación en tiempo constante (sobre los SHA-256), para no filtrar la clave por el tiempo de respuesta.
async function iguales(a, b) {
  const enc = new TextEncoder();
  const [ha, hb] = await Promise.all([
    crypto.subtle.digest("SHA-256", enc.encode(a)),
    crypto.subtle.digest("SHA-256", enc.encode(b)),
  ]);
  const x = new Uint8Array(ha);
  const y = new Uint8Array(hb);
  let dif = 0;
  for (let i = 0; i < x.length; i++) dif |= x[i] ^ y[i];
  return dif === 0;
}

function texto(cuerpo, estado, extra = {}) {
  return new Response(cuerpo, {
    status: estado,
    headers: { "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store", ...extra },
  });
}
