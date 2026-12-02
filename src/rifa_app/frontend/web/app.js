/* Rifa App — frontend real. Todo lo que se ve viene de la API HTTP. */
'use strict';

const $ = (id) => document.getElementById(id);
const estado = {
  token: localStorage.getItem('rifa_token') || '',
  usuario: null,
  rifa: null,
  boletos: [],
  seleccion: new Set(),
  activo: null,
};

function dinero(valor) {
  return '$' + Math.round(Number(valor || 0)).toLocaleString('es-CO');
}

function mostrarError(mensaje) {
  $('errorTexto').textContent = mensaje;
  $('errorBox').classList.remove('hidden');
}

$('btnCerrarError').addEventListener('click', () => $('errorBox').classList.add('hidden'));

function toast(mensaje, tipo = 'info') {
  const nodo = document.createElement('div');
  nodo.className = 'toast ' + tipo;
  nodo.textContent = mensaje;
  $('toasts').appendChild(nodo);
  setTimeout(() => nodo.remove(), tipo === 'error' ? 7000 : 4200);
  if (tipo === 'error') mostrarError(mensaje);
}

async function api(ruta, { metodo = 'GET', cuerpo, auth = false } = {}) {
  const cabeceras = {};
  if (cuerpo !== undefined) cabeceras['Content-Type'] = 'application/json';
  if (auth && estado.token) cabeceras['Authorization'] = 'Bearer ' + estado.token;
  let respuesta;
  try {
    respuesta = await fetch(ruta, {
      method: metodo,
      headers: cabeceras,
      body: cuerpo === undefined ? undefined : JSON.stringify(cuerpo),
    });
  } catch (error) {
    throw new Error('No se pudo conectar con la API. ¿Está corriendo el servidor?');
  }
  let datos = null;
  try { datos = await respuesta.json(); } catch (_) { /* sin cuerpo */ }
  if (!respuesta.ok) {
    throw new Error((datos && datos.error) || ('HTTP ' + respuesta.status));
  }
  return datos;
}

/* ------------------------------ sesión ----------------------------------- */
function esOrganizador() {
  return !!estado.usuario && ['ADMIN', 'ORGANIZADOR'].includes(estado.usuario.rol);
}

const TABS_ADMIN = ['pagos', 'ingresos', 'reporte', 'sorteo', 'crear'];

function pintarSesion() {
  const boton = $('btnLogin');
  const chip = $('userChip');
  if (estado.usuario) {
    boton.classList.add('hidden');
    chip.classList.remove('hidden');
    $('userName').textContent = estado.usuario.nombre;
    $('userRole').textContent = estado.usuario.rol;
  } else {
    boton.classList.remove('hidden');
    chip.classList.add('hidden');
  }
  // Las pestañas de organizador solo se muestran a ORGANIZADOR/ADMIN.
  document.querySelectorAll('.admin-only').forEach((nodo) => {
    nodo.classList.toggle('hidden', !esOrganizador());
  });
  if (!esOrganizador() && TABS_ADMIN.includes(pestanaActual())) {
    cambiarPestana('tablero');
  }
}

async function restaurarSesion() {
  // Tokens de versiones anteriores no son válidos: se descartan sin llamar a la API.
  if (!estado.token || !estado.token.includes('.')) {
    estado.token = '';
    localStorage.removeItem('rifa_token');
    return;
  }
  try {
    estado.usuario = await api('/api/auth/me', { auth: true });
    pintarSesion();
  } catch (_) {
    estado.token = '';
    localStorage.removeItem('rifa_token');
  }
}

$('btnLogin').addEventListener('click', () => $('modalLogin').classList.remove('hidden'));
$('btnLogout').addEventListener('click', () => {
  estado.token = '';
  estado.usuario = null;
  localStorage.removeItem('rifa_token');
  pintarSesion();
  toast('Sesión cerrada');
});
document.querySelectorAll('[data-cuenta]').forEach((boton) => {
  boton.addEventListener('click', () => {
    $('loginCorreo').value = boton.dataset.cuenta;
    $('loginClave').value = 'rifa2026';
  });
});
$('loginForm').addEventListener('submit', async (evento) => {
  evento.preventDefault();
  try {
    const datos = await api('/api/auth/login', {
      metodo: 'POST',
      cuerpo: { correo: $('loginCorreo').value, contrasena: $('loginClave').value },
    });
    estado.token = datos.token;
    estado.usuario = datos.usuario;
    localStorage.setItem('rifa_token', datos.token);
    pintarSesion();
    cerrarModal('modalLogin');
    toast('Bienvenido, ' + datos.usuario.nombre, 'ok');
    await cargarTodo();
  } catch (error) { toast(error.message, 'error'); }
});

function cerrarModal(id) { $(id).classList.add('hidden'); }
document.querySelectorAll('[data-close]').forEach((boton) => {
  boton.addEventListener('click', () => cerrarModal(boton.dataset.close));
});
document.querySelectorAll('.modal').forEach((modal) => {
  modal.addEventListener('click', (evento) => {
    if (evento.target === modal) cerrarModal(modal.id);
  });
});

/* ------------------------------ navegación -------------------------------- */
function pestanaActual() {
  const activa = document.querySelector('.tab.active');
  return activa ? activa.dataset.tab : 'tablero';
}

function cambiarPestana(nombre) {
  document.querySelectorAll('.tab').forEach((tab) => {
    tab.classList.toggle('active', tab.dataset.tab === nombre);
  });
  document.querySelectorAll('.panel').forEach((panel) => {
    panel.classList.toggle('active', panel.id === 'panel-' + nombre);
  });
  const recargas = {
    compras: cargarCompras,
    pagos: cargarPagos,
    ingresos: cargarIngresos,
    reporte: cargarReporte,
  };
  if (recargas[nombre]) recargas[nombre]().catch((e) => toast(e.message, 'error'));
}
$('tabs').addEventListener('click', (evento) => {
  const tab = evento.target.closest('.tab');
  if (tab) cambiarPestana(tab.dataset.tab);
});

/* ------------------------------ datos ------------------------------------- */
async function cargarTodo() {
  try {
    const rifas = await api('/api/rifas');
    if (rifas.length) {
      estado.rifa = rifas.find((r) => r.id === (estado.rifa && estado.rifa.id)) || rifas[0];
      pintarRifa();
      await Promise.all([cargarTablero(), cargarUsuarios()]);
      pintarRifa();
    } else {
      estado.rifa = null;
      estado.boletos = [];
      $('rifaTitulo').textContent = 'Todavía no hay rifas';
      $('rifaDescripcion').textContent = 'Inicie sesión como organizador y pulse «Crear rifa» para comenzar.';
      $('rifaEstado').textContent = 'Sin rifas';
      $('goalPorcentaje').textContent = '0%';
      $('goalFill').style.width = '0%';
      const aviso = document.createElement('div');
      aviso.className = 'empty-state';
      const titulo = document.createElement('strong');
      titulo.textContent = 'No hay rifas creadas';
      const texto = document.createElement('div');
      texto.textContent = 'Inicie sesión como organizador (organizador@rifa.test / rifa2026) y use la pestaña «Crear rifa».';
      aviso.append(titulo, texto);
      $('board').replaceChildren(aviso);
    }
    $('serverState').classList.add('ok');
    $('serverState').innerHTML = '<span class="dot"></span> API conectada';
  } catch (error) {
    $('serverState').classList.add('bad');
    $('serverState').textContent = 'API sin conexión';
    toast(error.message, 'error');
  }
}

function pintarRifa() {
  const rifa = estado.rifa;
  if (!rifa) return;
  $('rifaTitulo').textContent = rifa.titulo;
  $('rifaDescripcion').textContent = rifa.descripcion || 'Rifa benéfica. Premio en efectivo.';
  $('rifaEstado').textContent = 'Rifa ' + rifa.estado.toLowerCase() + (rifa.premio_nombre ? ' · ' + rifa.premio_nombre : '');
  $('goalPorcentaje').textContent = Number(rifa.porcentaje || 0).toFixed(1) + '%';
  $('goalFill').style.width = Math.min(100, Number(rifa.porcentaje || 0)) + '%';
  $('goalRecaudado').textContent = dinero(rifa.monto_recaudado);
  $('goalObjetivo').textContent = '/ ' + dinero(rifa.objetivo);
  $('heroStats').replaceChildren();
  [
    ['Precio boleto', estado.boletos.length ? dinero(estado.boletos[0].precio) : '—'],
    ['Estado', rifa.estado],
    ['Premio', rifa.premio_nombre || 'Efectivo'],
  ].forEach(([etiqueta, valor]) => {
    const caja = document.createElement('div');
    const fuerte = document.createElement('b');
    const texto = document.createElement('span');
    fuerte.textContent = valor;
    texto.textContent = etiqueta;
    caja.append(fuerte, texto);
    $('heroStats').appendChild(caja);
  });
}

async function cargarTablero() {
  if (!estado.rifa) return;
  estado.boletos = await api('/api/rifas/' + estado.rifa.id + '/boletos');
  const tablero = $('board');
  tablero.replaceChildren();
  estado.boletos.forEach((boleto) => {
    const boton = document.createElement('button');
    boton.className = 'boleto ' + boleto.estado.toLowerCase() + (estado.seleccion.has(boleto.id) ? ' seleccionado' : '');
    boton.type = 'button';
    boton.title = 'Boleto #' + boleto.numero + ' — ' + boleto.estado;
    const numero = document.createElement('span');
    numero.textContent = '#' + String(boleto.numero).padStart(2, '0');
    const detalle = document.createElement('small');
    detalle.textContent = boleto.estado.toLowerCase();
    boton.append(numero, detalle);
    boton.addEventListener('click', () => abrirBoleto(boleto));
    tablero.appendChild(boton);
  });
  pintarSeleccion();
}

async function cargarUsuarios() {
  const usuarios = await api('/api/usuarios');
  const select = $('buyUsuario');
  const anterior = select.value;
  select.replaceChildren();
  usuarios.forEach((usuario) => {
    const opcion = document.createElement('option');
    opcion.value = usuario.id;
    opcion.textContent = usuario.nombre + ' · ' + usuario.correo;
    select.appendChild(opcion);
  });
  if (estado.usuario) select.value = String(estado.usuario.id);
  else if (anterior) select.value = anterior;
}

/* ------------------------------ boleto ------------------------------------ */
function abrirBoleto(boleto) {
  estado.activo = boleto;
  $('boletoTitulo').textContent = 'Boleto #' + String(boleto.numero).padStart(2, '0');
  const detalle = $('boletoDetalle');
  detalle.replaceChildren();
  [
    ['Estado', boleto.estado],
    ['Precio', dinero(boleto.precio)],
    ['Rifa', estado.rifa ? estado.rifa.titulo : '—'],
    ['Comprador', boleto.comprador_id ? 'Usuario #' + boleto.comprador_id : 'Ninguno'],
  ].forEach(([clave, valor]) => {
    const fila = document.createElement('p');
    fila.textContent = clave + ': ' + valor;
    detalle.appendChild(fila);
  });
  const libre = boleto.estado === 'DISPONIBLE';
  $('btnApartar').disabled = !libre || !estado.usuario;
  $('btnAgregar').disabled = !(libre || (boleto.estado === 'APARTADO' && boleto.comprador_id === (estado.usuario && estado.usuario.id)));
  $('modalBoleto').classList.remove('hidden');
}

$('btnAgregar').addEventListener('click', () => {
  if (!estado.activo) return;
  estado.seleccion.add(estado.activo.id);
  cerrarModal('modalBoleto');
  pintarSeleccion();
  cambiarPestana('comprar');
});
$('btnApartar').addEventListener('click', async () => {
  if (!estado.activo || !estado.usuario) return;
  try {
    await api('/api/boletos/' + estado.activo.id + '/apartar', {
      metodo: 'POST',
      cuerpo: { comprador_id: estado.usuario.id },
      auth: true,
    });
    cerrarModal('modalBoleto');
    toast('Boleto apartado durante 30 minutos', 'ok');
    await cargarTablero();
  } catch (error) { toast(error.message, 'error'); }
});

function pintarSeleccion() {
  const elegidos = estado.boletos.filter((b) => estado.seleccion.has(b.id));
  const caja = $('selectedBox');
  caja.replaceChildren();
  if (!elegidos.length) {
    caja.textContent = 'No ha seleccionado boletos. Toque uno disponible en el tablero.';
  } else {
    caja.textContent = elegidos.map((b) => '#' + String(b.numero).padStart(2, '0')).join('  ');
  }
  $('buyTotal').textContent = dinero(elegidos.reduce((suma, b) => suma + b.precio, 0));
}

$('buyForm').addEventListener('submit', async (evento) => {
  evento.preventDefault();
  if (!estado.seleccion.size) { toast('Seleccione al menos un boleto', 'error'); return; }
  try {
    const resultado = await api('/api/compras', {
      metodo: 'POST',
      cuerpo: {
        usuario_id: Number($('buyUsuario').value),
        boleto_ids: [...estado.seleccion],
        metodo: $('buyMetodo').value,
        auto_aprobar: $('buyAuto').checked,
      },
    });
    estado.seleccion.clear();
    toast('Compra #' + resultado.compra.id + ' registrada. ' + resultado.pago.estado, 'ok');
    await cargarTodo();
    cambiarPestana('compras');
  } catch (error) { toast(error.message, 'error'); }
});

/* ------------------------------ compras ----------------------------------- */
async function cargarCompras() {
  const [compras, comprobantes] = await Promise.all([
    api('/api/compras'),
    api('/api/comprobantes').catch(() => []),
  ]);
  const porCompra = new Map(comprobantes.map((c) => [c.compra_id, c]));
  const cuerpo = $('comprasTable').querySelector('tbody');
  cuerpo.replaceChildren();
  if (!compras.length) {
    const fila = document.createElement('tr');
    const celda = document.createElement('td');
    celda.colSpan = 6;
    celda.textContent = 'Aún no hay compras registradas.';
    fila.appendChild(celda);
    cuerpo.appendChild(fila);
    return;
  }
  compras.forEach((compra) => {
    const fila = document.createElement('tr');
    const celdas = [
      '#' + compra.id,
      'Usuario #' + compra.usuario_id,
      compra.boletos.map((b) => '#' + String(b.numero).padStart(2, '0')).join(', '),
      dinero(compra.total_pagado || compra.total),
      compra.estado,
    ];
    celdas.forEach((texto) => {
      const celda = document.createElement('td');
      celda.textContent = texto;
      fila.appendChild(celda);
    });
    const ultima = document.createElement('td');
    const acciones = document.createElement('div');
    acciones.style.display = 'flex';
    acciones.style.gap = '6px';
    const recibo = porCompra.get(compra.id);
    if (recibo) {
      const verRecibo = document.createElement('button');
      verRecibo.className = 'btn btn-ghost btn-mini';
      verRecibo.textContent = recibo.anulado ? '🧾 Recibo (anulado)' : '🧾 Recibo';
      verRecibo.addEventListener('click', () => window.open('/api/comprobantes/' + recibo.id + '/recibo.html', '_blank'));
      acciones.appendChild(verRecibo);
    }
    const boton = document.createElement('button');
    boton.className = 'btn btn-ghost btn-mini';
    boton.textContent = 'Cancelar';
    boton.disabled = compra.estado === 'ANULADA';
    boton.addEventListener('click', async () => {
      try {
        await api('/api/compras/' + compra.id + '/cancelar', { metodo: 'POST', auth: true });
        toast('Compra #' + compra.id + ' anulada y reembolsada', 'ok');
        await cargarTodo();
        await cargarCompras();
      } catch (error) { toast(error.message, 'error'); }
    });
    acciones.appendChild(boton);
    ultima.appendChild(acciones);
    fila.appendChild(ultima);
    cuerpo.appendChild(fila);
  });
}

/* ------------------------------ pagos ------------------------------------- */
async function cargarPagos() {
  if (!esOrganizador()) return;
  const pagos = await api('/api/pagos/pendientes', { auth: true });
  const lista = $('pagosList');
  lista.replaceChildren();
  if (!pagos.length) {
    const aviso = document.createElement('p');
    aviso.className = 'muted';
    aviso.textContent = 'No hay pagos pendientes.';
    lista.appendChild(aviso);
    return;
  }
  pagos.forEach((pago) => {
    const item = document.createElement('div');
    item.className = 'list-item';
    const texto = document.createElement('div');
    const titulo = document.createElement('strong');
    titulo.textContent = 'Pago #' + pago.id + ' · ' + dinero(pago.monto);
    const detalle = document.createElement('div');
    detalle.className = 'muted';
    detalle.textContent = 'Compra #' + pago.compra_id + ' · ' + pago.referencia;
    texto.append(titulo, detalle);
    const acciones = document.createElement('div');
    const aprobar = document.createElement('button');
    aprobar.className = 'btn btn-primary btn-mini';
    aprobar.textContent = 'Aprobar';
    aprobar.addEventListener('click', async () => {
      try {
        await api('/api/pagos/' + pago.id + '/aprobar', { metodo: 'POST', auth: true });
        toast('Pago #' + pago.id + ' aprobado', 'ok');
        await cargarTodo();
        await cargarPagos();
      } catch (error) { toast(error.message, 'error'); }
    });
    const rechazar = document.createElement('button');
    rechazar.className = 'btn btn-ghost btn-mini';
    rechazar.textContent = 'Rechazar';
    rechazar.addEventListener('click', async () => {
      try {
        await api('/api/pagos/' + pago.id + '/rechazar', { metodo: 'POST', auth: true });
        toast('Pago #' + pago.id + ' rechazado', 'ok');
        await cargarTodo();
        await cargarPagos();
      } catch (error) { toast(error.message, 'error'); }
    });
    acciones.append(aprobar, rechazar);
    item.append(texto, acciones);
    lista.appendChild(item);
  });
}

/* ------------------------------ ingresos ---------------------------------- */
async function cargarIngresos() {
  if (!esOrganizador()) return;
  const rifaQuery = estado.rifa ? '?rifa=' + estado.rifa.id : '';
  const datos = await api('/api/ingresos' + rifaQuery, { auth: true });
  const recibos = await api('/api/comprobantes', { auth: true }).catch(() => []);
  const resumen = datos.resumen;
  const caja = $('ingresosStats');
  caja.replaceChildren();
  [
    ['Recaudado', resumen.recaudado_formateado || dinero(resumen.recaudado)],
    ['Objetivo', dinero(resumen.objetivo)],
    ['Progreso', Number(resumen.porcentaje || 0) + '%'],
    ['Pagos aprobados', resumen.pagos_aprobados],
    ['Pendientes', resumen.pagos_pendientes],
    ['Reembolsado', dinero(resumen.reembolsado)],
    ['Boletos vendidos', resumen.boletos_vendidos],
    ['Recibos', resumen.recibos_emitidos],
  ].forEach(([etiqueta, valor]) => {
    const stat = document.createElement('div');
    stat.className = 'stat';
    const fuerte = document.createElement('b');
    const texto = document.createElement('span');
    fuerte.textContent = valor;
    texto.textContent = etiqueta;
    stat.append(fuerte, texto);
    caja.appendChild(stat);
  });

  const tbody = $('ingresosTable').querySelector('tbody');
  tbody.replaceChildren();
  (datos.pagos || []).forEach((pago) => {
    const fila = document.createElement('tr');
    ['#' + pago.pago_id, 'Compra #' + pago.compra_id, pago.metodo_pago, dinero(pago.monto), pago.referencia, pago.estado,
     pago.fecha ? pago.fecha.replace('T', ' ').slice(0, 16) : '']
      .forEach((texto) => { const celda = document.createElement('td'); celda.textContent = texto; fila.appendChild(celda); });
    tbody.appendChild(fila);
  });

  const lista = $('recibosList');
  lista.replaceChildren();
  if (!recibos.length) { const p = document.createElement('p'); p.className = 'muted'; p.textContent = 'Sin recibos emitidos.'; lista.appendChild(p); }
  recibos.forEach((recibo) => {
    const item = document.createElement('div');
    item.className = 'list-item';
    const txt = document.createElement('div');
    const titulo = document.createElement('strong');
    titulo.textContent = (recibo.numero || ('R-' + String(recibo.id).padStart(6, '0'))) + ' · ' + dinero(recibo.total) + ' ' + (recibo.moneda || 'COP');
    const detalle = document.createElement('div');
    detalle.className = 'muted';
    detalle.textContent = (recibo.emitido_a || '') + ' · ' + (recibo.metodo_pago || '') + (recibo.anulado ? ' · ANULADO' : '');
    txt.append(titulo, detalle);
    const boton = document.createElement('button');
    boton.className = 'btn btn-ghost btn-mini';
    boton.textContent = '🧾 Ver recibo';
    boton.addEventListener('click', () => window.open('/api/comprobantes/' + recibo.id + '/recibo.html', '_blank'));
    item.append(txt, boton);
    lista.appendChild(item);
  });
}
$('btnCsvIngresos').addEventListener('click', async () => {
  try {
    const token = localStorage.getItem('rifa_token') || '';
    const query = estado.rifa ? '?rifa=' + estado.rifa.id : '';
    const respuesta = await fetch('/api/ingresos.csv' + query, { headers: { 'Authorization': 'Bearer ' + token } });
    if (!respuesta.ok) throw new Error('No se pudo descargar el CSV');
    const blob = await respuesta.blob();
    const url = URL.createObjectURL(blob);
    const enlace = document.createElement('a');
    enlace.href = url; enlace.download = 'ingresos-rifa.csv'; enlace.click();
    URL.revokeObjectURL(url);
  } catch (error) { toast(error.message, 'error'); }
});

/* ------------------------------ reporte ----------------------------------- */
async function cargarReporte() {
  if (!esOrganizador() || !estado.rifa) return;
  const datos = await api('/api/reportes?rifa=' + estado.rifa.id, { auth: true });
  const resumen = datos.resumen;
  const caja = $('reporteStats');
  caja.replaceChildren();
  [
    ['Recaudado', dinero(resumen.recaudado)],
    ['Meta', dinero(resumen.objetivo)],
    ['Progreso', Number(resumen.porcentaje_meta || 0) + '%'],
    ['Vendidos', resumen.vendidos],
    ['Disponibles', resumen.disponibles],
    ['Compras', resumen.compras],
  ].forEach(([etiqueta, valor]) => {
    const stat = document.createElement('div');
    stat.className = 'stat';
    const fuerte = document.createElement('b');
    const texto = document.createElement('span');
    fuerte.textContent = valor;
    texto.textContent = etiqueta;
    stat.append(fuerte, texto);
    caja.appendChild(stat);
  });
  $('reporteJson').textContent = JSON.stringify(resumen, null, 2);
}
$('btnReporte').addEventListener('click', () => cargarReporte().catch((e) => toast(e.message, 'error')));

/* ------------------------------ sorteo ------------------------------------ */
$('btnSorteo').addEventListener('click', async () => {
  if (!estado.rifa) { toast('Primero cree una rifa', 'error'); return; }
  try {
    const sorteo = await api('/api/sorteos', {
      metodo: 'POST',
      cuerpo: { rifa_id: estado.rifa.id },
      auth: true,
    });
    const caja = $('sorteoResultado');
    caja.replaceChildren();
    const etiqueta = document.createElement('span');
    etiqueta.textContent = '🎉 Boleto ganador';
    const ganador = estado.boletos.find((b) => b.id === sorteo.ganador_boleto_id);
    const numero = document.createElement('strong');
    numero.textContent = ganador ? '#' + String(ganador.numero).padStart(2, '0') : '—';
    const nota = document.createElement('div');
    nota.textContent = 'Sorteo #' + sorteo.id + ' · semilla: ' + (sorteo.semilla === null ? 'aleatoria' : sorteo.semilla);
    caja.append(etiqueta, numero, nota);
    caja.classList.remove('hidden');
    toast('Sorteo realizado', 'ok');
    await cargarTodo();
  } catch (error) { toast(error.message, 'error'); }
});

/* ------------------------------ crear rifa -------------------------------- */
$('crearForm').addEventListener('submit', async (evento) => {
  evento.preventDefault();
  try {
    await api('/api/rifas', {
      metodo: 'POST',
      cuerpo: {
        titulo: $('crearTitulo').value,
        premio_nombre: $('crearPremio').value,
        descripcion: $('crearDescripcion').value,
        precio_boleto: Number($('crearPrecio').value),
        cantidad_boletos: Number($('crearCantidad').value),
        objetivo: Number($('crearObjetivo').value),
      },
      auth: true,
    });
    estado.seleccion.clear();
    estado.rifa = null;
    toast('Rifa creada con sus boletos y su meta', 'ok');
    await cargarTodo();
    cambiarPestana('tablero');
  } catch (error) { toast(error.message, 'error'); }
});

/* ------------------------------ arranque ---------------------------------- */
(async function iniciar() {
  await restaurarSesion();
  await cargarTodo();
})();
