// Recorre la mesa de trabajo de interfaz/inicio.html en jsdom con una API simulada.
// node tests/interfaz/flujo.cjs   (necesita jsdom: NODE_PATH apuntando a su node_modules)
const fs = require('fs');
const path = require('path');
const { JSDOM } = require('jsdom');

const html = fs.readFileSync(path.join(__dirname, '..', '..', 'interfaz', 'inicio.html'), 'utf8');
const llamadas = [];
const mo = (rol, dias) => ({ tipo: 'mano de obra', nombre: rol === 'maestro' ? 'Maestro' : 'Ayudante', rol, buscar: null, cantidad: dias, unidad: 'día', precio: rol === 'maestro' ? 60000 : 30000, nota: '' });
const respuestas = {
  '/api/salud': { estado: 'ok', modelo_activo: 'simulado', precios: 'simulado' },
  '/api/empresa': { razon_social: 'FIX MASTER LIMITADA', firmante: 'Firmante de ejemplo', cargo: 'Ingeniero de proyectos', maestro: 'Maestro de ejemplo',
    ayudantes: 'A definir', garantia_meses: 12, vigencia_dias: 10, datos_reales: false },
  '/api/armado': {
    titulo: 'Pintura interior en living y comedor',
    trabajos: [{ trabajo: 'pintura', nombre: 'Pintura', sistema: 'interior', opciones: [
      { clave: 'interior', nombre: 'Pintura interior esmalte al agua' }, { clave: 'exterior', nombre: 'Pintura exterior elastomérica' }] }],
    partidas: [
      { nombre: 'Preparación de muros', tipo: 'confirmado', descripcion: 'Protección y lijado.', pasos: ['Protección de pisos y muebles.', 'Lijado de muros.'], trabajo: 'pintura', sistema: 'interior', items: [
        { tipo: 'material', nombre: 'Pasta muro', buscar: 'pasta muro', cantidad: 2, unidad: 'tineta', precio: null, nota: '' }] },
      { nombre: 'Pintura de muros', tipo: 'confirmado', descripcion: 'Sellador y dos manos de látex.', items: [
        { tipo: 'material', nombre: 'Pintura látex', buscar: 'pintura latex', cantidad: 18, unidad: 'litro', precio: null, nota: '2 manos a 10 m² por litro' },
        mo('maestro', 3), mo('ayudante', 3)] },
      { nombre: 'Reparación de fisuras', tipo: 'opcional', descripcion: 'Se confirma en visita.', items: [] }],
    extras: [
      { tipo: 'gasto', nombre: 'Gasto menor', cantidad: 1, unidad: 'global', precio: 15000, nota: '', incluir: true },
      { tipo: 'retiro', nombre: 'Retiro de escombros', cantidad: 1, unidad: 'viaje', precio: null, nota: '', incluir: false }],
    preguntas: ['¿Hay humedad o salitre?'], supuestos: ['10 m² por litro y por mano.'], superficie: 90, modo: 'simulado', version: 'armado_v1', fuentes: ['pintura.txt'] },
  '/api/precios': { termino: 'pintura latex', modo: 'simulado', consultado: '2026-12-13T12:00:00+00:00', tiendas: [
    { tienda: 'Sodimac', estado: 'ok', enlace_busqueda: 'https://www.sodimac.cl/x', mensaje: '', resultados: [
      { nombre: 'Pintura látex 1 gl (ejemplo ficticio)', precio: 15990, enlace: 'https://www.sodimac.cl/p', sku: 'EJ-1', contenido: 3.785, unidad: 'litro', por_unidad: 4225, coincidencia: 1 }] },
    { tienda: 'Easy', estado: 'ok', enlace_busqueda: 'https://www.easy.cl/x', mensaje: '', resultados: [
      { nombre: 'Pintura látex 4 L (ejemplo ficticio)', precio: 18990, enlace: 'https://www.easy.cl/p', sku: 'EJ-2', contenido: 4, unidad: 'litro', por_unidad: 4748, coincidencia: 1 }] },
    { tienda: 'Construmart', estado: 'manual', enlace_busqueda: 'https://www.construmart.cl/x', mensaje: 'Abre su buscador, confirma el producto y registra el precio a mano.', resultados: [] }] },
  '/api/calculo': { titulo: 'Pintura de fachada', superficie: 60, dias_maestro: 2, modo: 'simulado', version: 'armado_v2',
    trabajos: [{ trabajo: 'pintura', nombre: 'Pintura', sistema: 'exterior', opciones: [{ clave: 'interior', nombre: 'Interior' }, { clave: 'exterior', nombre: 'Exterior' }] }],
    materiales: [{ nombre: 'Pintura elastomérica exterior', buscar: 'pintura elastomerica', cantidad: 12, unidad: 'litro', nota: '2 manos a 10 m² por litro', partida: 'Aplicación' },
      { nombre: 'Sellador para muro', buscar: 'sellador muro', cantidad: 6, unidad: 'litro', nota: '', partida: 'Aplicación' }],
    supuestos: ['Pintura: 2 manos a 10 m² por litro.'], preguntas: [] },
  '/api/consultas': { respuesta: 'Abono de 50 % al aceptar. [condiciones.txt]', fuentes: [{ archivo: 'condiciones.txt', titulo: 'Condiciones comerciales' }], modo: 'simulado', version: 'guia_v1' },
  '/api/redaccion': { informe: null, alcance: [
    { partida: 'Preparación de muros', pasos: ['Protección de pisos y muebles.', 'Lijado de muros.'] }, { partida: 'Pintura de muros', pasos: ['Aplicación de dos manos.'] }],
    condiciones: ['El presupuesto contempla materiales y mano de obra.'], plazo: 'Se establece un plazo estimado de 3 días hábiles.',
    garantia: '12 meses por defectos atribuibles a la ejecución de los trabajos.', exclusiones_garantia: ['Daños por humedad.'],
    pago: [{ etapa: 'Primer pago', porcentaje: 50, momento: 'al aceptar el presupuesto' }, { etapa: 'Segundo pago', porcentaje: 50, momento: 'contra entrega' }],
    vigencia: '10 días corridos desde su emisión.', modo: 'simulado', version: 'redaccion_v2' },
};
function presupuesto(obra) {
  const importes = obra.partidas.map(p => Math.round(+p.cantidad * p.precio));
  const costo = importes.reduce((a, b) => a + b, 0), recargo = Math.round(costo * obra.recargo / 100);
  const neto = costo + recargo, impuesto = Math.round(neto * obra.iva / 100);
  return { importes, costo, recargo, neto, impuesto, total: neto + impuesto, margen: Math.round(10000 * recargo / neto) / 100, abono: Math.round((neto + impuesto) / 2) };
}
const dom = new JSDOM(html, { runScripts: 'dangerously', url: 'http://localhost:8080/', pretendToBeVisual: true, beforeParse(w) {
  w.fetch = async (url, op = {}) => {
    const ruta = url.split('?')[0], cuerpo = op.body ? JSON.parse(op.body) : null;
    llamadas.push({ ruta, url, cuerpo });
    const datos = ruta === '/api/presupuestos' ? presupuesto(cuerpo) : ruta === '/api/presupuestos/pdf' ? {} : respuestas[ruta];
    return { ok: !!datos, status: datos ? 200 : 404, json: async () => datos || { mensaje: 'No existe ese recurso.' }, blob: async () => new w.Blob(['%PDF']) };
  };
  w.URL.createObjectURL = () => 'blob:x';
  w.URL.revokeObjectURL = () => {};
  w.confirm = () => true;
  w.scrollTo = () => {};
  w.Element.prototype.scrollIntoView = () => {};
}});
const w = dom.window, d = w.document, $ = id => d.getElementById(id);
const espera = (ms = 30) => new Promise(r => setTimeout(r, ms));
let fallas = 0, total = 0;
function revisa(nombre, condicion) { total++; if (!condicion) { fallas++; console.log('FALLA ' + nombre); } else console.log('ok    ' + nombre); }
function escribe(el, valor) { el.value = valor; el.dispatchEvent(new w.Event('input', { bubbles: true })); }
const ultima = ruta => llamadas.filter(l => l.ruta === ruta).at(-1);
const filas = () => [...d.querySelectorAll('#partidas .fila:not(.cab)')];
const fila = nombre => filas().find(f => f.querySelector('.f-nombre').value === nombre);
const pesos = t => +t.replace(/\D/g, '');

(async () => {
  await espera();
  revisa('arranca con un código FM correlativo', /^FM-\d{4}-\d{4}$/.test($('codigo').textContent));

  // 1. Obra y armado con IA
  escribe($('cliente'), 'Cliente de prueba'); escribe($('comuna'), 'Ñuñoa');
  d.querySelector('[data-ejemplo]').click();
  revisa('un ejemplo llena la descripción', /Pintar living/.test($('descripcion').value));
  $('armar').click(); await espera();
  revisa('el armado envía la descripción sin sistemas elegidos', JSON.stringify(ultima('/api/armado').cuerpo) === JSON.stringify({ descripcion: $('descripcion').value, sistemas: {} }));
  revisa('crea las partidas y una de extras', d.querySelectorAll('.partida').length === 4 && /Gastos generales/.test(d.querySelectorAll('.partida')[3].querySelector('.nombre').value));
  revisa('marca la partida que se confirma en la visita', /Se confirma en visita/.test(d.querySelectorAll('.partida')[2].textContent));
  revisa('muestra preguntas y supuestos de la visita', !$('visita').classList.contains('oculto') && /humedad/.test($('preguntas').textContent));
  revisa('la mano de obra trae la tarifa de referencia', fila('Maestro').querySelector('.f-precio').value === '60000');
  revisa('un material sin precio lo dice', /Sin precio/.test(fila('Pintura látex').textContent));
  revisa('el título es el nombre profesional que propone la IA', $('titulo').value === 'Pintura interior en living y comedor');
  revisa('el maestro se prellena con los datos de la empresa', $('maestro').value === 'Maestro de ejemplo');
  revisa('los pasos de la partida van uno por línea', d.querySelector('.partida .desc textarea').value === 'Protección de pisos y muebles.\nLijado de muros.');
  const selSistema = $('sistema-pintura');
  revisa('ofrece el sistema de cada trabajo', !!selSistema && !$('sistemas').classList.contains('oculto') && selSistema.options.length === 2);
  selSistema.value = 'exterior'; selSistema.dispatchEvent(new w.Event('change')); await espera();
  revisa('cambiar el sistema vuelve a armar con ese sistema', ultima('/api/armado').cuerpo.sistemas.pintura === 'exterior' && llamadas.filter(l => l.ruta === '/api/armado').length === 2);

  // 2. Precios en tiendas
  fila('Pintura látex').querySelector('.i-buscar').click(); await espera();
  revisa('buscar usa el término del material', ultima('/api/precios').cuerpo.material === 'pintura latex');
  revisa('la fila queda marcada como destino', fila('Pintura látex').classList.contains('destino') && !$('destino').classList.contains('oculto'));
  revisa('muestra cada tienda por separado', d.querySelectorAll('#resultados .tienda').length === 3);
  revisa('avisa que son datos de ejemplo', /no son precios reales/.test($('aviso-precios').textContent));
  revisa('Construmart queda como búsqueda manual', /registra el precio a mano/.test(d.querySelector('[data-tienda="Construmart"]').textContent));
  revisa('marca el más conveniente por litro', d.querySelector('.producto.mejor').closest('.tienda').dataset.tienda === 'Sodimac');
  d.querySelector('[data-tienda="Sodimac"] .usar').click(); await espera();
  const pintura = fila('Pintura látex 1 gl (ejemplo ficticio)');
  revisa('convierte la necesidad en envases completos', pintura && pintura.querySelector('.f-cant').value === '5' && pintura.querySelector('.f-precio').value === '15990');
  revisa('la fila guarda la tienda como fuente', /Precio: Sodimac/.test(pintura.textContent) && /18 litro: 5 envase/.test(pintura.textContent));
  revisa('pasa solo al siguiente material sin precio', fila('Pasta muro').classList.contains('destino'));
  $('soltar').click();

  // 3. Totales con margen e IVA
  await espera(400);
  const costo = 5 * 15990 + 3 * 60000 + 3 * 30000 + 15000;
  revisa('el costo suma lo que tiene precio', pesos($('t-costo').textContent) === costo);
  revisa('el total aplica 25 % de margen sin IVA', pesos($('t-total').textContent) === Math.round(costo * 1.25));
  revisa('el total lo confirma el servidor', !!ultima('/api/presupuestos') && $('t-total').title === 'Calculado por el servidor');
  $('iva').value = '19'; $('iva').dispatchEvent(new w.Event('change')); await espera(400);
  const neto = Math.round(costo * 1.25);
  revisa('el IVA de 19 % se suma al neto', pesos($('t-total').textContent) === neto + Math.round(neto * 0.19));
  revisa('el abono es la mitad del total', pesos($('t-abono').textContent) === Math.round(pesos($('t-total').textContent) / 2));
  const gasto = fila('Gasto menor').querySelector('input[type=checkbox]');
  gasto.click(); await espera(400);
  revisa('un extra desmarcado sale del costo', pesos($('t-costo').textContent) === costo - 15000);
  gasto.click(); await espera(400);
  revisa('avisa los ítems sin precio', /sin precio/.test($('t-alerta').textContent));

  // 4. Propuesta redactada por partidas
  d.querySelector('[data-vista="propuesta"]').click();
  $('redactar').click(); await espera();
  const pedido = ultima('/api/redaccion').cuerpo;
  revisa('la redacción recibe las partidas sin los extras', pedido.partidas.length === 3 && !pedido.partidas.some(p => /Gastos generales/.test(p.nombre)));
  revisa('la redacción no recibe precios ni al cliente', !/15990|60000|Cliente de prueba/.test(JSON.stringify(pedido)));
  revisa('la redacción recibe los pasos, el sistema y el neto', pedido.partidas[0].pasos.length === 2 && pedido.partidas[0].sistema === 'interior' && pedido.neto > 0 && pedido.informe === false);
  revisa('muestra el alcance por partida con sus pasos', d.querySelectorAll('#p-alcance textarea').length === 2 && d.querySelector('#p-alcance textarea').value.split('\n').length === 2);
  revisa('trae condiciones, garantía y vigencia', $('p-condiciones').value.length > 0 && /12 meses/.test($('p-garantia').value) && /10 días/.test($('p-vigencia').value));
  revisa('la modalidad de pago suma 100 %', d.querySelectorAll('#p-pago .etapa').length === 2 && /Suma: 100 %/.test($('suma-pago').textContent));
  revisa('muestra quién firma', /Firmante de ejemplo/.test($('fijas').textContent));
  const pct = d.querySelector('#p-pago .etapa input[type=number]');
  escribe(pct, '40');
  revisa('avisa si las etapas no suman 100 %', $('suma-pago').classList.contains('mal'));
  escribe(pct, '50');
  escribe($('p-condiciones'), 'El presupuesto contempla materiales y mano de obra.\nSe trabaja de lunes a viernes.');
  $('con-informe').click();
  revisa('el informe técnico pide las notas de la visita', !$('notas-caja').classList.contains('oculto'));
  $('con-informe').click();

  // 5. Revisar y descargar
  d.querySelector('[data-vista="documento"]').click();
  const vista = $('vista-cliente').textContent;
  revisa('la vista del cliente muestra nombre y comuna', /Cliente de prueba · Ñuñoa/.test(vista));
  revisa('la vista del cliente muestra los pasos como texto', !/object HTML/.test(vista) && /✓ Preparación de muros/.test(vista) && /Lijado de muros/.test(vista));
  revisa('la vista del cliente no muestra precios unitarios ni tiendas', !/15\.990|80\.000|Sodimac|Costo/.test(vista));
  revisa('la revisión avisa lo pendiente', /sin precio o cantidad/.test($('chequeo').textContent));
  $('pdf-comercial').click(); await espera();
  revisa('no descarga sin marcar la revisión', !ultima('/api/presupuestos/pdf') && /Revisé/.test($('pdf-msg').textContent));
  $('revisado').click(); $('pdf-comercial').click(); await espera();
  const pdf = ultima('/api/presupuestos/pdf');
  revisa('el PDF comercial lleva la propuesta revisada', !!pdf && /tipo=comercial/.test(pdf.url) && pdf.cuerpo.revisado === true && pdf.cuerpo.propuesta.condiciones.length === 2);
  revisa('el PDF lleva maestro, pago y alcance con pasos', pdf.cuerpo.maestro === 'Maestro de ejemplo' && pdf.cuerpo.propuesta.pago.length === 2 && pdf.cuerpo.propuesta.alcance[0].pasos.length === 2);
  revisa('el PDF agrupa los ítems por partida y solo con precio', pdf.cuerpo.partidas.every(p => p.grupo && p.precio > 0));

  // Guardado local sin nombre de cliente
  $('guardar').click();
  const guardada = JSON.parse(w.localStorage.getItem('fm-cotizador-guardados'))[0];
  revisa('lo guardado no incluye el nombre del cliente', !JSON.stringify(guardada).includes('Cliente de prueba') && guardada.comuna === 'Ñuñoa');
  $('abrir-borradores').click();
  revisa('la lista de guardados muestra el código', $('lista-borradores').textContent.includes($('codigo').textContent));

  // Manual
  d.querySelector('[data-vista="mesa"]').click();
  $('tab-manual').click();
  escribe($('pregunta'), '¿Cómo se paga?');
  $('form-preguntar').dispatchEvent(new w.Event('submit', { cancelable: true })); await espera();
  revisa('el manual muestra la fuente sin el nombre del archivo', /Fuente: Condiciones comerciales/.test($('chat').textContent) && !/\[condiciones\.txt\]/.test($('chat').textContent));
  const consultas = llamadas.filter(l => l.ruta === '/api/consultas').length;
  escribe($('pregunta'), '¿cómo se paga');
  $('form-preguntar').dispatchEvent(new w.Event('submit', { cancelable: true })); await espera();
  revisa('una pregunta repetida no se duplica en el chat', d.querySelectorAll('#chat .chat-item').length === 1 && llamadas.filter(l => l.ruta === '/api/consultas').length === consultas);
  escribe($('pregunta'), '¿Qué merma se considera en cerámica?');
  $('form-preguntar').dispatchEvent(new w.Event('submit', { cancelable: true })); await espera();
  const items = [...d.querySelectorAll('#chat .chat-item')];
  revisa('al preguntar otra cosa la anterior se pliega', items.length === 2 && items[0].open && !items[1].open);
  escribe($('pregunta'), '¿cómo se paga');
  $('form-preguntar').dispatchEvent(new w.Event('submit', { cancelable: true })); await espera();
  revisa('reabrir una pregunta pliega las demás', d.querySelectorAll('#chat .chat-item[open]').length === 1 && /paga/i.test(d.querySelector('#chat .chat-item[open] summary').textContent));

  // Calcular material
  $('tab-calculo').click();
  revisa('la pestaña de cálculo se muestra sola', !$('lado-calculo').classList.contains('oculto') && $('lado-manual').classList.contains('oculto'));
  escribe($('calc-labor'), 'Pintar fachada'); $('calc-m2').value = '60';
  $('form-calculo').dispatchEvent(new w.Event('submit', { cancelable: true })); await espera();
  revisa('el cálculo envía labor y superficie', ultima('/api/calculo').cuerpo.descripcion === 'Pintar fachada' && ultima('/api/calculo').cuerpo.superficie === 60);
  revisa('muestra cada material con su cantidad y supuesto', d.querySelectorAll('#calc-res .calc-fila').length === 2 && /12 litro/.test($('calc-res').textContent) && /10 m² por litro/.test($('calc-res').textContent));
  const antes = d.querySelectorAll('.partida').length;
  $('calc-agregar').click(); await espera();
  revisa('agrega los materiales como partida antes de los extras', d.querySelectorAll('.partida').length === antes + 1 && /Materiales: Pintura de fachada/.test([...d.querySelectorAll('.partida .nombre')].at(-2).value));

  console.log(`${total - fallas} de ${total} comprobaciones cumplidas`);
  process.exit(fallas ? 1 : 0);
})().catch(e => { console.error(e); process.exit(2); });
