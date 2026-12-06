import { API_BASE, getToken } from "./api.js";

export class RealtimeClient {
  constructor(onEvent) {
    this.onEvent = onEvent;
    this.ws = null;
    this.retryMs = 1500;
    this.maxRetryMs = 15000;
    this.stopped = false;
    this.heartbeatTimer = null;
    this.reconnectTimer = null;
  }

  start() {
    this.stopped = false;
    this._connect();
  }

  stop() {
    this.stopped = true;
    clearInterval(this.heartbeatTimer);
    clearTimeout(this.reconnectTimer);
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
  }

  _buildUrl() {
    const token = getToken();
    if (API_BASE) {
      const wsBase = API_BASE.replace(/^http/, "ws");
      return `${wsBase}/ws/inventario?token=${encodeURIComponent(token)}`;
    }
    const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
    return `${proto}//${window.location.host}/ws/inventario?token=${encodeURIComponent(token)}`;
  }

  _connect() {
    const token = getToken();
    if (this.stopped || !token) return;

    try {
      this.ws = new WebSocket(this._buildUrl());
    } catch {
      this._scheduleReconnect();
      return;
    }

    this.ws.onopen = () => {
      this.retryMs = 1500;
      clearInterval(this.heartbeatTimer);
      this.heartbeatTimer = setInterval(() => {
        if (this.ws && this.ws.readyState === WebSocket.OPEN) {
          this.ws.send("ping");
        }
      }, 25000);
    };

    this.ws.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data);
        if (msg.tipo === "pong" || msg.tipo === "conexion.establecida") return;
        this.onEvent(msg);
      } catch {
        // Ignorar tramas no JSON
      }
    };

    this.ws.onclose = () => {
      clearInterval(this.heartbeatTimer);
      if (!this.stopped) {
        this._scheduleReconnect();
      }
    };

    this.ws.onerror = () => {
      if (this.ws) {
        this.ws.close();
      }
    };
  }

  _scheduleReconnect() {
    clearTimeout(this.reconnectTimer);
    const delay = this.retryMs;
    this.retryMs = Math.min(this.retryMs * 2, this.maxRetryMs);
    this.reconnectTimer = setTimeout(() => this._connect(), delay);
  }
}
