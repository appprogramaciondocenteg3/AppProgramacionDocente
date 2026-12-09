// Escritor mínimo de XLSX, sin dependencias: un libro con una hoja por tabla.
//
// Solo sirve para generar fixtures: las celdas de texto van como «inlineStr», los números como
// números y los booleanos como booleanos, para que el lector de la app pruebe esas tres formas.
// El ZIP se comprime con «deflate» (zlib de Node) y lleva una fecha fija, para que sea reproducible.

import zlib from "node:zlib";

const TABLA_CRC = (() => {
  const t = new Uint32Array(256);
  for (let n = 0; n < 256; n++) {
    let c = n;
    for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    t[n] = c >>> 0;
  }
  return t;
})();

function crc32(bytes) {
  let c = 0xffffffff;
  for (const b of bytes) c = TABLA_CRC[(c ^ b) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}

/** ZIP con «deflate» y fecha fija (1980-01-01), para que el archivo sea reproducible. */
function zip(archivos) {
  const partes = [], central = [];
  let desplazamiento = 0;
  for (const [nombre, texto] of archivos) {
    const datos = Buffer.from(texto, "utf8"), nombreB = Buffer.from(nombre, "utf8"), crc = crc32(datos);
    const comprimidos = zlib.deflateRawSync(datos, { level: 9 });
    const local = Buffer.alloc(30);
    local.writeUInt32LE(0x04034b50, 0); local.writeUInt16LE(20, 4); local.writeUInt16LE(0x0800, 6);
    local.writeUInt16LE(8, 8); local.writeUInt16LE(0, 10); local.writeUInt16LE(0x21, 12);
    local.writeUInt32LE(crc, 14); local.writeUInt32LE(comprimidos.length, 18); local.writeUInt32LE(datos.length, 22);
    local.writeUInt16LE(nombreB.length, 26); local.writeUInt16LE(0, 28);
    const cab = Buffer.alloc(46);
    cab.writeUInt32LE(0x02014b50, 0); cab.writeUInt16LE(20, 4); cab.writeUInt16LE(20, 6); cab.writeUInt16LE(0x0800, 8);
    cab.writeUInt16LE(8, 10); cab.writeUInt16LE(0, 12); cab.writeUInt16LE(0x21, 14);
    cab.writeUInt32LE(crc, 16); cab.writeUInt32LE(comprimidos.length, 20); cab.writeUInt32LE(datos.length, 24);
    cab.writeUInt16LE(nombreB.length, 28); cab.writeUInt32LE(desplazamiento, 42);
    partes.push(local, nombreB, comprimidos);
    central.push(cab, nombreB);
    desplazamiento += 30 + nombreB.length + comprimidos.length;
  }
  const tamCentral = central.reduce((s, b) => s + b.length, 0);
  const fin = Buffer.alloc(22);
  fin.writeUInt32LE(0x06054b50, 0); fin.writeUInt16LE(archivos.length, 8); fin.writeUInt16LE(archivos.length, 10);
  fin.writeUInt32LE(tamCentral, 12); fin.writeUInt32LE(desplazamiento, 16);
  return Buffer.concat([...partes, ...central, fin]);
}

const escapar = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

function letra(c) {
  let s = "";
  for (c++; c > 0; c = Math.floor((c - 1) / 26)) s = String.fromCharCode(65 + ((c - 1) % 26)) + s;
  return s;
}

function celda(valor, ref) {
  if (valor === null || valor === undefined || valor === "") return "";
  if (typeof valor === "number") return `<c r="${ref}"><v>${valor}</v></c>`;
  if (typeof valor === "boolean") return `<c r="${ref}" t="b"><v>${valor ? 1 : 0}</v></c>`;
  return `<c r="${ref}" t="inlineStr"><is><t xml:space="preserve">${escapar(valor)}</t></is></c>`;
}

function hoja(filas) {
  const xml = filas.map((f, i) => `<row r="${i + 1}">${f.map((v, j) => celda(v, letra(j) + (i + 1))).join("")}</row>`);
  return `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>${xml.join("")}</sheetData></worksheet>`;
}

/** hojas: [[nombre, filas]] con la fila 1 como encabezado. Devuelve los bytes del .xlsx. */
export function escribirXlsx(hojas) {
  const ns = 'xmlns="http://schemas.openxmlformats.org/package/2006/relationships"';
  const archivos = [
    ["[Content_Types].xml", `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>${hojas.map((_, i) => `<Override PartName="/xl/worksheets/sheet${i + 1}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>`).join("")}</Types>`],
    ["_rels/.rels", `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships ${ns}><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>`],
    ["xl/workbook.xml", `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>${hojas.map(([n], i) => `<sheet name="${escapar(n)}" sheetId="${i + 1}" r:id="rId${i + 1}"/>`).join("")}</sheets></workbook>`],
    ["xl/_rels/workbook.xml.rels", `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships ${ns}>${hojas.map((_, i) => `<Relationship Id="rId${i + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet${i + 1}.xml"/>`).join("")}</Relationships>`],
    ...hojas.map(([, filas], i) => [`xl/worksheets/sheet${i + 1}.xml`, hoja(filas)]),
  ];
  return zip(archivos);
}
