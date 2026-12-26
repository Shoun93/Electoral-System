/* ==========================================================================
   KND Mobile <-> Desktop Link Utilities
   - NetworkBase: tự động chọn địa chỉ LAN / HTTPS cho QR (tránh localhost)
   - RealtimeClient: WebSocket hai chiều tự động kết nối lại + ping heartbeat
   - ReceiptWallet: Ví biên nhận cục bộ (localStorage) cho cử tri trên điện thoại
   - CameraHelper: Live Camera (HTTPS) + chuẩn hóa ảnh 1600px JPEG q=0.90
   - DeepLink: phân tích tham số ?join=, ?pair=, ?qrlogin=, ?handoff=
   ========================================================================== */
(function (global) {
  'use strict';

  const WALLET_KEY = 'knd_receipt_wallet_v1';
  const ORIGIN_OVERRIDE_KEY = 'knd_qr_origin_override';
  const REMOTE_SESSION_KEY = 'knd_remote_scan_session_v1';

  // ---------- Network Base URL for QR Codes ----------
  const NetworkBase = {
    info: null,
    override: '',
    init() {
      try { this.override = (localStorage.getItem(ORIGIN_OVERRIDE_KEY) || '').trim().replace(/\/+$/, ''); } catch (_) {}
    },
    async load() {
      if (this.info) return this.info;
      try {
        const res = await fetch('/api/system/network');
        if (res.ok) this.info = await res.json();
      } catch (_) {}
      return this.info || { public_url: '', lan_ips: [], suggested_origins: [] };
    },
    setOverride(url) {
      const clean = String(url || '').trim().replace(/\/+$/, '');
      this.override = clean;
      try {
        if (clean) localStorage.setItem(ORIGIN_OVERRIDE_KEY, clean);
        else localStorage.removeItem(ORIGIN_OVERRIDE_KEY);
      } catch (_) {}
    },
    getOrigin() {
      if (this.override) return this.override;
      if (this.info && this.info.public_url) return this.info.public_url;
      const loc = global.location;
      const isLocal = /^(localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1\])$/i.test(loc.hostname);
      if (!isLocal) return loc.origin;
      if (this.info && Array.isArray(this.info.suggested_origins) && this.info.suggested_origins.length) {
        return this.info.suggested_origins[0];
      }
      return loc.origin;
    },
    isLocalhostOnly() {
      return /^https?:\/\/(localhost|127\.0\.0\.1|0\.0\.0\.0)/i.test(this.getOrigin());
    },
    buildUrl(params) {
      const u = new URL(this.getOrigin() + '/');
      Object.entries(params || {}).forEach(([k, v]) => {
        if (v !== undefined && v !== null && v !== '') u.searchParams.set(k, String(v));
      });
      return u.toString();
    }
  };
  NetworkBase.init();

  // ---------- WebSocket Realtime Client with Backoff & Heartbeat ----------
  class RealtimeClient {
    constructor(urlBuilder, onMessage, onStatus) {
      this.urlBuilder = urlBuilder;
      this.onMessage = onMessage;
      this.onStatus = onStatus || (() => {});
      this.ws = null;
      this.closed = false;
      this.attempt = 0;
      this.pingTimer = null;
      this.retryTimer = null;
      this.connect();
    }

    connect() {
      if (this.closed) return;
      const proto = global.location.protocol === 'https:' ? 'wss:' : 'ws:';
      const path = this.urlBuilder();
      if (!path) return;
      const fullUrl = `${proto}//${global.location.host}${path}`;
      this.onStatus('connecting');
      let ws;
      try {
        ws = new WebSocket(fullUrl);
      } catch (_) {
        this.scheduleReconnect();
        return;
      }
      this.ws = ws;
      ws.onopen = () => {
        this.attempt = 0;
        this.onStatus('open');
        clearInterval(this.pingTimer);
        this.pingTimer = setInterval(() => {
          if (ws.readyState === WebSocket.OPEN) {
            try { ws.send('ping'); } catch (_) {}
          }
        }, 25000);
      };
      ws.onmessage = (ev) => {
        try {
          const data = JSON.parse(ev.data);
          if (data && data.event !== 'pong') this.onMessage(data);
        } catch (_) {}
      };
      ws.onclose = (ev) => {
        clearInterval(this.pingTimer);
        if (this.closed) return;
        // 4401 / 4409: bị thu hồi hoặc đã đóng -> không tự reconnect vô hạn
        if (ev.code === 4401 || ev.code === 4409) {
          this.onStatus('rejected', ev.code);
          return;
        }
        this.onStatus('disconnected');
        this.scheduleReconnect();
      };
      ws.onerror = () => {
        try { ws.close(); } catch (_) {}
      };
    }

    scheduleReconnect() {
      if (this.closed) return;
      const delay = Math.min(10000, 1000 * Math.pow(2, Math.min(this.attempt, 3)));
      this.attempt++;
      clearTimeout(this.retryTimer);
      this.retryTimer = setTimeout(() => this.connect(), delay);
    }

    close() {
      this.closed = true;
      clearInterval(this.pingTimer);
      clearTimeout(this.retryTimer);
      if (this.ws) {
        try { this.ws.close(); } catch (_) {}
        this.ws = null;
      }
    }
  }

  // ---------- Receipt Wallet (Local on Voter's Device) ----------
  const ReceiptWallet = {
    list() {
      try {
        const raw = localStorage.getItem(WALLET_KEY);
        const arr = raw ? JSON.parse(raw) : [];
        return Array.isArray(arr) ? arr : [];
      } catch (_) {
        return [];
      }
    },
    save(entry) {
      const items = this.list().filter(
        (x) => !(x.electionId === entry.electionId && x.receipt === entry.receipt)
      );
      items.unshift({
        electionId: entry.electionId,
        electionName: entry.electionName || 'Cuộc bầu cử',
        receipt: String(entry.receipt || '').toUpperCase(),
        savedAt: Date.now()
      });
      try { localStorage.setItem(WALLET_KEY, JSON.stringify(items.slice(0, 100))); } catch (_) {}
      return items;
    },
    forElection(electionId) {
      return this.list().find((x) => x.electionId === electionId) || null;
    },
    remove(electionId, receipt) {
      const items = this.list().filter(
        (x) => !(x.electionId === electionId && x.receipt === receipt)
      );
      try { localStorage.setItem(WALLET_KEY, JSON.stringify(items)); } catch (_) {}
      return items;
    }
  };

  // ---------- Remote Scan Device Session Storage ----------
  const RemoteScanStore = {
    get() {
      try {
        const raw = localStorage.getItem(REMOTE_SESSION_KEY);
        return raw ? JSON.parse(raw) : null;
      } catch (_) {
        return null;
      }
    },
    set(obj) {
      try {
        if (obj) localStorage.setItem(REMOTE_SESSION_KEY, JSON.stringify(obj));
        else localStorage.removeItem(REMOTE_SESSION_KEY);
      } catch (_) {}
    },
    clear() {
      this.set(null);
    }
  };

  // ---------- Camera & Image Preparation Helper ----------
  const CameraHelper = {
    canLiveCamera() {
      return Boolean(
        global.isSecureContext &&
        navigator.mediaDevices &&
        typeof navigator.mediaDevices.getUserMedia === 'function'
      );
    },
    async captureFromVideo(videoEl, maxWidth = 1600, quality = 0.9) {
      const vw = videoEl.videoWidth || 1280;
      const vh = videoEl.videoHeight || 720;
      const scale = vw > maxWidth ? maxWidth / vw : 1;
      const w = Math.max(1, Math.round(vw * scale));
      const h = Math.max(1, Math.round(vh * scale));
      const canvas = document.createElement('canvas');
      canvas.width = w;
      canvas.height = h;
      const ctx = canvas.getContext('2d');
      ctx.drawImage(videoEl, 0, 0, w, h);
      return new Promise((resolve, reject) => {
        canvas.toBlob(
          (blob) => (blob ? resolve(blob) : reject(new Error('Không chụp được khung hình.'))),
          'image/jpeg',
          quality
        );
      });
    }
  };

  // ---------- Deep-Link Parser ----------
  function parseDeepLink(rawUrlOrSearch) {
    let params;
    try {
      if (rawUrlOrSearch && /^https?:\/\//i.test(rawUrlOrSearch)) {
        params = new URL(rawUrlOrSearch).searchParams;
      } else {
        params = new URLSearchParams(rawUrlOrSearch || global.location.search);
      }
    } catch (_) {
      return null;
    }
    if (params.get('pair')) return { kind: 'pair', token: params.get('pair').trim() };
    if (params.get('qrlogin')) return { kind: 'qrlogin', id: params.get('qrlogin').trim() };
    if (params.get('handoff')) {
      return { kind: 'handoff', id: params.get('handoff').trim(), secret: (params.get('s') || '').trim() };
    }
    if (params.get('join')) return { kind: 'join', code: params.get('join').trim().toUpperCase() };
    return null;
  }

  function clearUrlQuery() {
    if (global.history && global.history.replaceState && global.location.search) {
      global.history.replaceState({}, document.title, global.location.pathname + global.location.hash);
    }
  }

  // Register Service Worker quietly for PWA support
  if ('serviceWorker' in navigator && global.isSecureContext) {
    global.addEventListener('load', () => {
      navigator.serviceWorker.register('/sw.js').catch(() => {});
    });
  }

  global.KND_LINK = {
    NetworkBase,
    RealtimeClient,
    ReceiptWallet,
    RemoteScanStore,
    CameraHelper,
    parseDeepLink,
    clearUrlQuery
  };
})(window);
