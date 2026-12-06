import {
  apiRequest,
  clearSession,
  getStoredUser,
  getToken,
  setSession,
} from "./api.js";
import { RealtimeClient } from "./ws.js";

const state = {
  user: null,
  currentView: "catalogo",
  laboratorios: [],
  equipos: [],
  prestamos: [],
  prestamoEstadoFiltro: "",
  realtime: null,
};

const els = {
  authView: document.getElementById("auth-view"),
  appShell: document.getElementById("app-shell"),
  authAlert: document.getElementById("auth-alert"),
  loginForm: document.getElementById("login-form"),
  registerForm: document.getElementById("register-form"),
  toastContainer: document.getElementById("toast-container"),
  modalBackdrop: document.getElementById("modal-backdrop"),
  modalTitle: document.getElementById("modal-title"),
  modalBody: document.getElementById("modal-body"),
  sidebar: document.getElementById("sidebar"),
};

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text ?? "";
  return div.innerHTML;
}

function showToast(message, type = "info") {
  const toast = document.createElement("div");
  toast.className = `toast ${type}`;
  toast.innerHTML = `<i class="bi bi-${
    type === "success" ? "check-circle" : type === "error" ? "exclamation-triangle" : "info-circle"
  }"></i><span>${escapeHtml(message)}</span>`;
  els.toastContainer.appendChild(toast);
  setTimeout(() => toast.remove(), 4200);
}

function showAuthAlert(message, type = "error") {
  els.authAlert.textContent = message;
  els.authAlert.className = `alert alert-${type}`;
}

function hideAuthAlert() {
  els.authAlert.className = "alert hidden";
}

function openModal(title, htmlContent) {
  els.modalTitle.textContent = title;
  els.modalBody.innerHTML = htmlContent;
  els.modalBackdrop.classList.remove("hidden");
}

function closeModal() {
  els.modalBackdrop.classList.add("hidden");
  els.modalBody.innerHTML = "";
}

function isStaff() {
  return state.user && ["laboratorista", "admin"].includes(state.user.rol);
}

function isAdmin() {
  return state.user && state.user.rol === "admin";
}

function formatDate(iso) {
  if (!iso) return "—";
  return new Date(iso).toLocaleDateString("es-MX", {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}

// --- AUTH ---
document.querySelectorAll("[data-auth-tab]").forEach((btn) => {
  btn.addEventListener("click", () => {
    hideAuthAlert();
    document.querySelectorAll("[data-auth-tab]").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    const tab = btn.dataset.authTab;
    els.loginForm.classList.toggle("hidden", tab !== "login");
    els.registerForm.classList.toggle("hidden", tab !== "register");
  });
});

document.querySelectorAll(".toggle-pwd").forEach((btn) => {
  btn.addEventListener("click", () => {
    const input = document.getElementById(btn.dataset.target);
    const isPwd = input.type === "password";
    input.type = isPwd ? "text" : "password";
    btn.innerHTML = `<i class="bi bi-eye${isPwd ? "-slash" : ""}"></i>`;
  });
});

els.loginForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  hideAuthAlert();
  const submitBtn = document.getElementById("btn-login-submit");
  submitBtn.disabled = true;
  try {
    const identificador = document.getElementById("login-identificador").value.trim();
    const password = document.getElementById("login-password").value;
    const data = await apiRequest("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify({ identificador, password }),
    });
    setSession(data.access_token, data.usuario);
    await enterApp(data.usuario);
  } catch (err) {
    showAuthAlert(err.message, "error");
  } finally {
    submitBtn.disabled = false;
  }
});

els.registerForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  hideAuthAlert();
  const password = document.getElementById("reg-password").value;
  const confirm = document.getElementById("reg-password-confirm").value;
  if (password !== confirm) {
    showAuthAlert("Las contraseñas no coinciden.", "error");
    return;
  }
  const submitBtn = document.getElementById("btn-register-submit");
  submitBtn.disabled = true;
  try {
    const payload = {
      matricula: document.getElementById("reg-matricula").value.trim(),
      nombre: document.getElementById("reg-nombre").value.trim(),
      correo: document.getElementById("reg-correo").value.trim(),
      password,
    };
    const data = await apiRequest("/api/v1/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    setSession(data.access_token, data.usuario);
    showToast("Cuenta creada correctamente. Bienvenido a ComparteLab.", "success");
    await enterApp(data.usuario);
  } catch (err) {
    showAuthAlert(err.message, "error");
  } finally {
    submitBtn.disabled = false;
  }
});

document.getElementById("btn-logout").addEventListener("click", () => {
  logout();
});

window.addEventListener("compartelab:unauthorized", () => {
  logout("Tu sesión expiró. Por favor inicia sesión nuevamente.");
});

function logout(reason = null) {
  if (state.realtime) {
    state.realtime.stop();
    state.realtime = null;
  }
  clearSession();
  state.user = null;
  els.appShell.classList.add("hidden");
  els.authView.classList.remove("hidden");
  if (reason) showAuthAlert(reason, "error");
}

// --- NAVIGATION ---
const VIEW_META = {
  catalogo: [
    "Catálogo de Equipos",
    "Consulta la disponibilidad por laboratorio y solicita equipamiento.",
  ],
  prestamos: [
    "Préstamos y Resguardos",
    "Seguimiento de solicitudes, entregas y bitácora de estado físico.",
  ],
  administracion: [
    "Inventario y Usuarios",
    "Gestión de catálogo de equipos, laboratorios y cuentas de acceso.",
  ],
  auditoria: [
    "Auditoría y Salud del Sistema",
    "Métricas operativas, estado de servicios y cola de eventos asíncronos.",
  ],
};

document.querySelectorAll(".nav-item").forEach((btn) => {
  btn.addEventListener("click", () => {
    switchView(btn.dataset.view);
    els.sidebar.classList.remove("open");
  });
});

document.getElementById("btn-menu-toggle").addEventListener("click", () => {
  els.sidebar.classList.toggle("open");
});

document.getElementById("btn-refresh").addEventListener("click", () => {
  loadCurrentViewData();
});

document.getElementById("modal-close").addEventListener("click", closeModal);
els.modalBackdrop.addEventListener("click", (e) => {
  if (e.target === els.modalBackdrop) closeModal();
});

function switchView(viewName) {
  state.currentView = viewName;
  document.querySelectorAll(".nav-item").forEach((b) => {
    b.classList.toggle("active", b.dataset.view === viewName);
  });
  document.querySelectorAll(".view-section").forEach((sec) => {
    sec.classList.toggle("hidden", sec.id !== `view-${viewName}`);
  });
  const [title, sub] = VIEW_META[viewName] || ["ComparteLab", ""];
  document.getElementById("page-title").textContent = title;
  document.getElementById("page-subtitle").textContent = sub;
  loadCurrentViewData();
}

async function enterApp(usuario) {
  state.user = usuario;
  els.authView.classList.add("hidden");
  els.appShell.classList.remove("hidden");

  document.getElementById("user-name").textContent = usuario.nombre;
  document.getElementById("user-role-badge").textContent = usuario.rol;
  document.getElementById("user-avatar").textContent = usuario.nombre.charAt(0).toUpperCase();
  document.getElementById("nav-prestamos-label").textContent = isStaff()
    ? "Gestión de Préstamos"
    : "Mis Préstamos";

  document.querySelectorAll(".staff-only").forEach((el) => {
    el.classList.toggle("hidden", !isStaff());
  });
  document.querySelectorAll(".admin-only").forEach((el) => {
    el.classList.toggle("hidden", !isAdmin());
  });

  await loadLaboratorios();
  switchView("catalogo");

  state.realtime = new RealtimeClient((evento) => {
    handleRealtimeEvent(evento);
  });
  state.realtime.start();
}

function handleRealtimeEvent(evento) {
  const mapMensajes = {
    "prestamo.solicitado": "Nueva solicitud de préstamo registrada.",
    "prestamo.aprobado": "Un préstamo ha sido aprobado.",
    "prestamo.rechazado": "Una solicitud de préstamo fue rechazada.",
    "prestamo.devuelto": "Equipo devuelto y actualizado en inventario.",
    "prestamo.cancelado": "Una solicitud fue cancelada y el equipo quedó disponible.",
    "equipo.creado": "Nuevo equipo agregado al catálogo.",
    "equipo.actualizado": "Estado de equipo actualizado.",
  };
  if (mapMensajes[evento.tipo]) {
    showToast(mapMensajes[evento.tipo], "info");
  }
  loadCurrentViewData();
}

async function loadCurrentViewData() {
  if (state.currentView === "catalogo") await loadEquipos();
  else if (state.currentView === "prestamos") await loadPrestamos();
  else if (state.currentView === "administracion" && isStaff()) await loadAdminData();
  else if (state.currentView === "auditoria" && isStaff()) await loadAuditoria();
}

// --- LABORATORIOS & CATÁLOGO ---
async function loadLaboratorios() {
  try {
    state.laboratorios = await apiRequest("/api/v1/laboratorios");
    const filtroLab = document.getElementById("filtro-lab");
    const eqLab = document.getElementById("eq-lab");
    filtroLab.innerHTML = '<option value="">Todos los laboratorios</option>';
    eqLab.innerHTML = "";
    state.laboratorios.forEach((lab) => {
      filtroLab.insertAdjacentHTML(
        "beforeend",
        `<option value="${lab.id}">${escapeHtml(lab.nombre)}</option>`
      );
      eqLab.insertAdjacentHTML(
        "beforeend",
        `<option value="${lab.id}">${escapeHtml(lab.codigo)} — ${escapeHtml(lab.nombre)}</option>`
      );
    });
  } catch (err) {
    showToast(err.message, "error");
  }
}

["filtro-buscar", "filtro-lab", "filtro-tipo", "filtro-estado"].forEach((id) => {
  document.getElementById(id).addEventListener("input", () => loadEquipos());
  document.getElementById(id).addEventListener("change", () => loadEquipos());
});

async function loadEquipos() {
  const container = document.getElementById("catalogo-container");
  container.innerHTML = '<div class="skeleton"></div><div class="skeleton"></div><div class="skeleton"></div>';

  const params = new URLSearchParams({ limit: "100" });
  const buscar = document.getElementById("filtro-buscar").value.trim();
  const lab = document.getElementById("filtro-lab").value;
  const tipo = document.getElementById("filtro-tipo").value;
  const estado = document.getElementById("filtro-estado").value;
  if (buscar) params.set("buscar", buscar);
  if (lab) params.set("laboratorio_id", lab);
  if (tipo) params.set("tipo", tipo);
  if (estado) params.set("estado", estado);

  try {
    const res = await apiRequest(`/api/v1/equipos?${params.toString()}`);
    state.equipos = res.items;
    renderKPIs(res.items);
    renderEquipos(res.items);
  } catch (err) {
    container.innerHTML = `<div class="empty-state"><i class="bi bi-wifi-off"></i><p>${escapeHtml(err.message)}</p></div>`;
  }
}

function renderKPIs(equipos) {
  const counts = { disponible: 0, pendiente: 0, prestado: 0, mantenimiento: 0 };
  equipos.forEach((eq) => {
    if (counts[eq.estado] !== undefined) counts[eq.estado] += 1;
  });
  document.getElementById("kpi-disponibles").textContent = counts.disponible;
  document.getElementById("kpi-pendientes").textContent = counts.pendiente;
  document.getElementById("kpi-prestados").textContent = counts.prestado;
  document.getElementById("kpi-mantenimiento").textContent = counts.mantenimiento;
}

function renderEquipos(equipos) {
  const container = document.getElementById("catalogo-container");
  if (!equipos.length) {
    container.innerHTML = `
      <div class="empty-state">
        <i class="bi bi-inbox"></i>
        <p>No se encontraron equipos con los filtros seleccionados.</p>
      </div>`;
    return;
  }

  container.innerHTML = equipos
    .map((eq) => {
      const disponible = eq.estado === "disponible";
      return `
        <article class="equipo-card">
          <div class="equipo-top">
            <span class="mono">${escapeHtml(eq.numero_inventario)}</span>
            <span class="badge badge-${eq.estado}">${escapeHtml(eq.estado)}</span>
          </div>
          <div>
            <h3 class="equipo-title">${escapeHtml(eq.marca)} ${escapeHtml(eq.modelo)}</h3>
            <div class="equipo-meta">
              ${escapeHtml(eq.tipo.toUpperCase())} · ${escapeHtml(eq.laboratorio?.codigo || "LAB")}
            </div>
          </div>
          <p class="equipo-desc">${escapeHtml(eq.descripcion || "Sin especificaciones adicionales.")}</p>
          <div class="equipo-actions">
            <button
              class="btn btn-primary btn-sm btn-full btn-solicitar"
              data-id="${eq.id}"
              ${disponible ? "" : "disabled"}
            >
              <i class="bi bi-calendar-plus"></i>
              <span>${disponible ? "Solicitar préstamo" : "No disponible"}</span>
            </button>
          </div>
        </article>
      `;
    })
    .join("");

  container.querySelectorAll(".btn-solicitar").forEach((btn) => {
    btn.addEventListener("click", () => openSolicitarModal(Number(btn.dataset.id)));
  });
}

function openSolicitarModal(equipoId) {
  const eq = state.equipos.find((item) => item.id === equipoId);
  if (!eq) return;
  const minDate = new Date().toISOString().split("T")[0];
  const defaultDate = new Date(Date.now() + 2 * 86400000).toISOString().split("T")[0];

  openModal(
    `Solicitar ${eq.marca} ${eq.modelo}`,
    `
    <form id="form-solicitar-prestamo" class="form-stack">
      <div class="equipo-meta">Inventario: <strong class="mono">${escapeHtml(eq.numero_inventario)}</strong></div>
      <div class="form-group">
        <label for="sol-fecha">Fecha esperada de devolución</label>
        <input id="sol-fecha" type="date" min="${minDate}" value="${defaultDate}" required>
      </div>
      <div class="form-group">
        <label for="sol-motivo">Motivo o práctica académica</label>
        <textarea id="sol-motivo" rows="3" minlength="5" maxlength="300" placeholder="Describe brevemente el uso del equipo..." required></textarea>
      </div>
      <button type="submit" class="btn btn-primary">Enviar solicitud</button>
    </form>
    `
  );

  document.getElementById("form-solicitar-prestamo").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await apiRequest("/api/v1/prestamos", {
        method: "POST",
        body: JSON.stringify({
          equipo_id: equipoId,
          fecha_esperada_devolucion: document.getElementById("sol-fecha").value,
          motivo: document.getElementById("sol-motivo").value.trim(),
        }),
      });
      closeModal();
      showToast("Solicitud registrada correctamente.", "success");
      loadEquipos();
    } catch (err) {
      showToast(`${err.message} (ID: ${err.correlationId})`, "error");
    }
  });
}

// --- PRÉSTAMOS ---
document.querySelectorAll("#prestamos-filtros .pill").forEach((pill) => {
  pill.addEventListener("click", () => {
    document.querySelectorAll("#prestamos-filtros .pill").forEach((p) => p.classList.remove("active"));
    pill.classList.add("active");
    state.prestamoEstadoFiltro = pill.dataset.estado;
    loadPrestamos();
  });
});

async function loadPrestamos() {
  const container = document.getElementById("prestamos-container");
  container.innerHTML = '<div class="card-body"><div class="skeleton"></div></div>';

  const q = state.prestamoEstadoFiltro ? `?estado=${state.prestamoEstadoFiltro}` : "";
  try {
    state.prestamos = await apiRequest(`/api/v1/prestamos${q}`);
    renderPrestamos(state.prestamos);
  } catch (err) {
    container.innerHTML = `<div class="empty-state"><p>${escapeHtml(err.message)}</p></div>`;
  }
}

function renderPrestamos(prestamos) {
  const container = document.getElementById("prestamos-container");
  if (!prestamos.length) {
    container.innerHTML = `
      <div class="empty-state">
        <i class="bi bi-clipboard-x"></i>
        <p>No hay préstamos registrados en esta categoría.</p>
      </div>`;
    return;
  }

  container.innerHTML = `
    <table>
      <thead>
        <tr>
          <th>ID</th>
          <th>Equipo</th>
          <th>Solicitante</th>
          <th>Devolución Esperada</th>
          <th>Estado</th>
          <th>Acciones</th>
        </tr>
      </thead>
      <tbody>
        ${prestamos
          .map((p) => {
            const eqLabel = p.equipo
              ? `${escapeHtml(p.equipo.marca)} ${escapeHtml(p.equipo.modelo)} <br><span class="mono">${escapeHtml(p.equipo.numero_inventario)}</span>`
              : `#${p.equipo_id}`;
            const usrLabel = p.usuario
              ? `${escapeHtml(p.usuario.nombre)}<br><span class="mono">${escapeHtml(p.usuario.matricula)}</span>`
              : `Usuario #${p.usuario_id}`;

            const acciones = [];
            acciones.push(
              `<button class="btn btn-secondary btn-sm btn-detalle" data-id="${p.id}">Detalle</button>`
            );
            if (p.estado === "pendiente" && !isStaff()) {
              acciones.push(
                `<button class="btn btn-danger btn-sm btn-cancelar" data-id="${p.id}">Cancelar</button>`
              );
            }
            if (p.estado === "pendiente" && isStaff()) {
              acciones.push(
                `<button class="btn btn-success btn-sm btn-aprobar" data-id="${p.id}">Aprobar</button>`,
                `<button class="btn btn-danger btn-sm btn-rechazar" data-id="${p.id}">Rechazar</button>`
              );
            }
            if (p.estado === "aprobado" && isStaff()) {
              acciones.push(
                `<button class="btn btn-primary btn-sm btn-devolver" data-id="${p.id}">Registrar devolución</button>`
              );
            }

            return `
              <tr>
                <td class="mono">#${p.id}</td>
                <td>${eqLabel}</td>
                <td>${usrLabel}</td>
                <td>${formatDate(p.fecha_esperada_devolucion)}</td>
                <td><span class="badge badge-${p.estado}">${escapeHtml(p.estado)}</span></td>
                <td><div style="display:flex;gap:6px;flex-wrap:wrap;">${acciones.join("")}</div></td>
              </tr>
            `;
          })
          .join("")}
      </tbody>
    </table>
  `;

  container.querySelectorAll(".btn-detalle").forEach((b) =>
    b.addEventListener("click", () => openDetallePrestamo(Number(b.dataset.id)))
  );
  container.querySelectorAll(".btn-cancelar").forEach((b) =>
    b.addEventListener("click", () => accionSimplePrestamo(Number(b.dataset.id), "cancelar"))
  );
  container.querySelectorAll(".btn-aprobar").forEach((b) =>
    b.addEventListener("click", () => openResolucionModal(Number(b.dataset.id), "aprobar"))
  );
  container.querySelectorAll(".btn-rechazar").forEach((b) =>
    b.addEventListener("click", () => openResolucionModal(Number(b.dataset.id), "rechazar"))
  );
  container.querySelectorAll(".btn-devolver").forEach((b) =>
    b.addEventListener("click", () => openDevolucionModal(Number(b.dataset.id)))
  );
}

async function accionSimplePrestamo(id, accion) {
  try {
    await apiRequest(`/api/v1/prestamos/${id}/${accion}`, { method: "POST" });
    showToast("Préstamo actualizado.", "success");
    loadPrestamos();
  } catch (err) {
    showToast(err.message, "error");
  }
}

function openResolucionModal(id, accion) {
  const esAprobar = accion === "aprobar";
  openModal(
    esAprobar ? `Aprobar Préstamo #${id}` : `Rechazar Préstamo #${id}`,
    `
    <form id="form-res-prestamo" class="form-stack">
      <div class="form-group">
        <label for="res-estado-fisico">Estado físico del equipo</label>
        <select id="res-estado-fisico">
          <option value="optimo">Óptimo</option>
          <option value="desgaste">Desgaste menor</option>
        </select>
      </div>
      <div class="form-group">
        <label for="res-comentario">Observación de resguardo</label>
        <textarea id="res-comentario" rows="3" placeholder="Ej. Entregado con cables y accesorios completos" required></textarea>
      </div>
      <button type="submit" class="btn ${esAprobar ? "btn-success" : "btn-danger"}">
        ${esAprobar ? "Confirmar entrega y aprobar" : "Confirmar rechazo"}
      </button>
    </form>
    `
  );
  document.getElementById("form-res-prestamo").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await apiRequest(`/api/v1/prestamos/${id}/${accion}`, {
        method: "POST",
        body: JSON.stringify({
          estado_fisico: document.getElementById("res-estado-fisico").value,
          comentario: document.getElementById("res-comentario").value.trim(),
        }),
      });
      closeModal();
      showToast(`Préstamo #${id} ${esAprobar ? "aprobado" : "rechazado"}.`, "success");
      loadPrestamos();
    } catch (err) {
      showToast(err.message, "error");
    }
  });
}

function openDevolucionModal(id) {
  openModal(
    `Registrar Devolución #${id}`,
    `
    <form id="form-dev-prestamo" class="form-stack">
      <div class="form-group">
        <label for="dev-estado-fisico">Estado físico al recibir</label>
        <select id="dev-estado-fisico">
          <option value="optimo">Óptimo (vuelve a disponible)</option>
          <option value="desgaste">Desgaste normal (vuelve a disponible)</option>
          <option value="danado">Dañado / Falla (enviar a mantenimiento)</option>
        </select>
      </div>
      <div class="form-group">
        <label for="dev-comentario">Observación de recepción</label>
        <textarea id="dev-comentario" rows="3" required>Equipo devuelto completo y verificado.</textarea>
      </div>
      <button type="submit" class="btn btn-primary">Confirmar devolución</button>
    </form>
    `
  );
  document.getElementById("form-dev-prestamo").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await apiRequest(`/api/v1/prestamos/${id}/devolver`, {
        method: "POST",
        body: JSON.stringify({
          estado_fisico: document.getElementById("dev-estado-fisico").value,
          comentario: document.getElementById("dev-comentario").value.trim(),
        }),
      });
      closeModal();
      showToast(`Devolución #${id} registrada.`, "success");
      loadPrestamos();
    } catch (err) {
      showToast(err.message, "error");
    }
  });
}

function openDetallePrestamo(id) {
  const p = state.prestamos.find((item) => item.id === id);
  if (!p) return;
  const obsHtml = (p.observaciones || []).length
    ? p.observaciones
        .map(
          (o) => `
          <div style="border-left:3px solid var(--primary);padding-left:0.75rem;margin-bottom:0.6rem;">
            <strong>${escapeHtml(o.tipo.toUpperCase())}</strong> · <span class="badge badge-disponible">${escapeHtml(o.estado_fisico)}</span>
            <p style="font-size:0.85rem;margin-top:2px;">${escapeHtml(o.comentario)}</p>
            <small class="text-muted">${formatDate(o.creado_en)}</small>
          </div>`
        )
        .join("")
    : '<p class="equipo-meta">Sin observaciones de resguardo registradas.</p>';

  openModal(
    `Resguardo del Préstamo #${p.id}`,
    `
    <div class="form-stack">
      <p><strong>Motivo:</strong> ${escapeHtml(p.motivo)}</p>
      <p><strong>Solicitado:</strong> ${formatDate(p.fecha_solicitud)}</p>
      <p><strong>Devolución real:</strong> ${formatDate(p.fecha_devolucion)}</p>
      <hr style="border:none;border-top:1px solid var(--border);">
      <strong>Bitácora Física</strong>
      ${obsHtml}
    </div>
    `
  );
}

// --- ADMINISTRACIÓN ---
document.getElementById("form-nuevo-equipo").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    await apiRequest("/api/v1/equipos", {
      method: "POST",
      body: JSON.stringify({
        laboratorio_id: Number(document.getElementById("eq-lab").value),
        tipo: document.getElementById("eq-tipo").value,
        marca: document.getElementById("eq-marca").value.trim(),
        modelo: document.getElementById("eq-modelo").value.trim(),
        numero_inventario: document.getElementById("eq-inv").value.trim(),
        descripcion: document.getElementById("eq-desc").value.trim() || null,
      }),
    });
    e.target.reset();
    showToast("Equipo registrado en el catálogo.", "success");
  } catch (err) {
    showToast(err.message, "error");
  }
});

document.getElementById("form-nuevo-usuario").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    await apiRequest("/api/v1/usuarios", {
      method: "POST",
      body: JSON.stringify({
        matricula: document.getElementById("usr-matricula").value.trim(),
        nombre: document.getElementById("usr-nombre").value.trim(),
        correo: document.getElementById("usr-correo").value.trim(),
        password: document.getElementById("usr-pass").value,
        rol: document.getElementById("usr-rol").value,
      }),
    });
    e.target.reset();
    showToast("Usuario creado correctamente.", "success");
    loadAdminData();
  } catch (err) {
    showToast(err.message, "error");
  }
});

async function loadAdminData() {
  if (!isAdmin()) return;
  const container = document.getElementById("usuarios-container");
  try {
    const usuarios = await apiRequest("/api/v1/usuarios");
    container.innerHTML = `
      <table>
        <thead>
          <tr><th>Matrícula</th><th>Nombre</th><th>Correo</th><th>Rol</th><th>Estado</th><th>Acción</th></tr>
        </thead>
        <tbody>
          ${usuarios
            .map(
              (u) => `
              <tr>
                <td class="mono">${escapeHtml(u.matricula)}</td>
                <td>${escapeHtml(u.nombre)}</td>
                <td>${escapeHtml(u.correo)}</td>
                <td><span class="role-pill">${escapeHtml(u.rol)}</span></td>
                <td><span class="badge ${u.activo ? "badge-disponible" : "badge-rechazado"}">${u.activo ? "Activo" : "Inactivo"}</span></td>
                <td>
                  <button class="btn btn-secondary btn-sm btn-toggle-user" data-id="${u.id}" data-activo="${u.activo}">
                    ${u.activo ? "Desactivar" : "Activar"}
                  </button>
                </td>
              </tr>`
            )
            .join("")}
        </tbody>
      </table>
    `;
    container.querySelectorAll(".btn-toggle-user").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const activo = btn.dataset.activo !== "true";
        await apiRequest(`/api/v1/usuarios/${btn.dataset.id}`, {
          method: "PATCH",
          body: JSON.stringify({ activo }),
        });
        loadAdminData();
      });
    });
  } catch (err) {
    container.innerHTML = `<div class="empty-state"><p>${escapeHtml(err.message)}</p></div>`;
  }
}

// --- AUDITORÍA Y SALUD ---
document.getElementById("btn-procesar-outbox").addEventListener("click", async () => {
  try {
    const res = await apiRequest("/api/v1/eventos/outbox/procesar", { method: "POST" });
    showToast(`Eventos procesados: ${res.procesados}`, "success");
    loadAuditoria();
  } catch (err) {
    showToast(err.message, "error");
  }
});

async function loadAuditoria() {
  try {
    const [health, metrics, outbox] = await Promise.all([
      apiRequest("/health"),
      apiRequest("/metrics"),
      apiRequest("/api/v1/eventos/outbox"),
    ]);

    document.getElementById("salud-cards").innerHTML = `
      <div class="kpi-card"><div class="kpi-icon teal"><i class="bi bi-heart-pulse"></i></div><div><span class="kpi-label">Estado API</span><strong class="kpi-value">${escapeHtml(health.status.toUpperCase())}</strong></div></div>
      <div class="kpi-card"><div class="kpi-icon blue"><i class="bi bi-database-check"></i></div><div><span class="kpi-label">Base de Datos</span><strong class="kpi-value" style="font-size:1rem;">${escapeHtml(health.database)}</strong></div></div>
      <div class="kpi-card"><div class="kpi-icon amber"><i class="bi bi-broadcast"></i></div><div><span class="kpi-label">Sesiones WS</span><strong class="kpi-value">${metrics.websocket_connections_active}</strong></div></div>
      <div class="kpi-card"><div class="kpi-icon red"><i class="bi bi-graph-up"></i></div><div><span class="kpi-label">Peticiones HTTP</span><strong class="kpi-value">${metrics.http_requests_total}</strong></div></div>
    `;

    document.getElementById("outbox-container").innerHTML = outbox.length
      ? `<table>
          <thead><tr><th>Event ID</th><th>Tipo</th><th>Estado</th><th>Intentos</th><th>Fecha</th></tr></thead>
          <tbody>
            ${outbox
              .map(
                (ev) => `
                <tr>
                  <td class="mono">${escapeHtml(ev.event_id.slice(0, 12))}...</td>
                  <td>${escapeHtml(ev.tipo_evento)}</td>
                  <td><span class="badge badge-${ev.estado}">${escapeHtml(ev.estado)}</span></td>
                  <td>${ev.intentos}</td>
                  <td>${formatDate(ev.creado_en)}</td>
                </tr>`
              )
              .join("")}
          </tbody>
        </table>`
      : '<div class="empty-state"><p>No hay eventos registrados aún.</p></div>';
  } catch (err) {
    showToast(err.message, "error");
  }
}

// --- INICIALIZACIÓN ---
async function init() {
  const token = getToken();
  if (!token) return;
  try {
    const me = await apiRequest("/api/v1/auth/me");
    setSession(token, me);
    await enterApp(me);
  } catch {
    const cached = getStoredUser();
    if (!cached) clearSession();
  }
}

init();
