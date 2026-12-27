/* ==========================================================================
   KND – Hệ thống Bầu cử Điện tử & Kiểm phiếu Minh bạch
   Frontend Application (Vanilla JS, Zero Dependencies)
   Preserves 100% of existing KND Election Server API functionality.
   ========================================================================== */

'use strict';
window.__KND_APP_VER = 'v13';

// ---------- Original KND SVG Logo (Preserved Exactly) ----------
function kndLogoSVG(w = 40) {
  const h = Math.round(w * 0.72);
  return `<svg width="${w}" height="${h}" viewBox="0 0 100 72" aria-label="KND" role="img">
    <path d="M30 2l24-2 6 18-8 3-6-1z" fill="#fff"/>
    <rect x="36" y="6" width="14" height="3" rx="1.5" fill="#c4161c" opacity=".7"/>
    <path d="M58 14l8 4-18 20-6-4z" fill="#fff"/>
    <text x="2" y="68" font-family="'Be Vietnam Pro',Inter,Arial,sans-serif" font-weight="900" font-style="italic" font-size="52" fill="#fff" textLength="96" lengthAdjust="spacingAndGlyphs">KND</text>
  </svg>`;
}

function brandLockup(sub = 'Hệ thống Bầu cử', size = 'sm') {
  const w = size === 'lg' ? 52 : 36;
  return `<span class="brand-lockup">
    <span class="brand-badge ${size === 'lg' ? 'lg' : ''}">${kndLogoSVG(w)}</span>
    <span class="brand-text">
      <span class="brand-title">KND Bầu cử</span>
      <span class="brand-sub">${esc(sub)}</span>
    </span>
  </span>`;
}

// ---------- Uniform Icons (16px, stroke 1.5, currentColor) ----------
const ICON = {
  back: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M15 18l-6-6 6-6"/></svg>',
  check: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M5 13l4 4L19 7"/></svg>',
  checkLg: '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M5 13l4 4L19 7"/></svg>',
  home: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M3 10.5L12 3l9 7.5V20a1 1 0 0 1-1 1h-5.5v-6.5h-5V21H4a1 1 0 0 1-1-1z"/></svg>',
  list: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="4" width="16" height="16" rx="2"/><path d="M8 9h8M8 13h8M8 17h5"/></svg>',
  plus: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>',
  key: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="8" cy="15" r="4"/><path d="M11 12l9-9M16 7l3 3"/></svg>',
  bell: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M6 17V11a6 6 0 0 1 12 0v6l2 2H4z"/><path d="M10 21a2 2 0 0 0 4 0"/></svg>',
  user: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 3.6-6 8-6s8 2 8 6"/></svg>',
  shield: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l7 3v5c0 5-3.2 8.7-7 10-3.8-1.3-7-5-7-10V6l7-3z"/><path d="M9 12l2 2 4-4"/></svg>',
  upload: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12 16V4m0 0l-4 4m4-4l4 4"/><path d="M4 17v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2"/></svg>',
  copy: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>',
  logout: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><path d="M16 17l5-5-5-5M21 12H9"/></svg>',
  arrow: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M13 6l6 6-6 6"/></svg>',
  globe: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/></svg>',
  trash: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18M8 6V4h8v2M6 6l1 14h10l1-14"/></svg>',
  sun: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"/></svg>',
  moon: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>',
  qr: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><path d="M14 14h3v3h-3zM17 17h4v4h-4zM14 20h1M20 14h1"/></svg>',
  camera: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M4 7h3l2-2h6l2 2h3a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V8a1 1 0 0 1 1-1z"/><circle cx="12" cy="13" r="3.5"/></svg>',
  phone: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><rect x="6" y="2" width="12" height="20" rx="2"/><path d="M11 18h2"/></svg>',
  wallet: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="6" width="18" height="13" rx="2"/><path d="M3 10h18M15 14h2"/></svg>',
  projector: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="4" width="20" height="13" rx="2"/><path d="M8 21h8M12 17v4"/></svg>',
  refresh: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-2.64-6.36L21 8"/><path d="M21 3v5h-5"/></svg>'
};

// ---------- Theme (Light / Dark Preview Toggle) ----------
let THEME = 'light';
try {
  const saved = localStorage.getItem('knd_theme');
  if (saved === 'dark' || saved === 'light') THEME = saved;
} catch (_) {}

function applyTheme(next) {
  THEME = next === 'dark' ? 'dark' : 'light';
  document.documentElement.dataset.theme = THEME;
  try { localStorage.setItem('knd_theme', THEME); } catch (_) {}
  document.querySelectorAll('[data-act="toggle_theme"]').forEach((btn) => {
    const showLabel = btn.dataset.label === '1';
    btn.innerHTML = themeToggleInner(showLabel);
    btn.setAttribute('aria-label', THEME === 'dark' ? 'Chuyển sang giao diện sáng' : 'Chuyển sang giao diện tối');
    btn.title = THEME === 'dark' ? 'Chuyển sang chế độ sáng' : 'Chuyển sang chế độ tối';
  });
}

function themeToggleInner(withLabel = false) {
  const isDark = THEME === 'dark';
  const ic = isDark ? ICON.sun : ICON.moon;
  if (!withLabel) return ic;
  return `${ic}<span>${isDark ? 'Chế độ sáng' : 'Chế độ tối'}</span>`;
}

function themeToggleBtn(withLabel = false) {
  const isDark = THEME === 'dark';
  return `<button class="theme-toggle" data-act="toggle_theme" data-label="${withLabel ? '1' : '0'}" type="button" aria-label="${isDark ? 'Chuyển sang giao diện sáng' : 'Chuyển sang giao diện tối'}" title="${isDark ? 'Chuyển sang chế độ sáng' : 'Chuyển sang chế độ tối'}">${themeToggleInner(withLabel)}</button>`;
}

document.documentElement.dataset.theme = THEME;

// ---------- Helpers ----------
const $ = (sel) => document.querySelector(sel);

function esc(str) {
  return String(str ?? '').replace(/[&<>"]/g, (c) => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]
  ));
}

function dayStr(offsetDays = 0) {
  const d = new Date(Date.now() + offsetDays * 864e5);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}

function addDays(isoDate, n) {
  const [y, m, d] = isoDate.split('-').map(Number);
  const dt = new Date(y, m - 1, d + n);
  return `${dt.getFullYear()}-${String(dt.getMonth() + 1).padStart(2, '0')}-${String(dt.getDate()).padStart(2, '0')}`;
}

function initialOf(name) {
  const parts = String(name || '').trim().split(/\s+/).filter(Boolean);
  return (parts.length ? parts[parts.length - 1][0] : 'U').toUpperCase();
}

function rankCounts(arr) {
  const sorted = [...arr].sort((a, b) => b.votes - a.votes);
  let r = 0;
  let prev = null;
  return sorted.map((c, idx) => {
    if (c.votes !== prev) {
      r = idx + 1;
      prev = c.votes;
    }
    return { ...c, rank: r };
  });
}

const LABELS = {
  valid: 'Hợp lệ',
  blank: 'Phiếu trắng',
  erased: 'Gạch xóa',
  wrong_mark: 'Sai vị trí',
  multi_mark: 'Chọn quá nhiều',
  unverified: 'Chưa xác minh'
};

function statusBadge(e) {
  if (e.status === 'closed') return '<span class="badge badge-neutral">Đã kết thúc</span>';
  if (e.status === 'soon') return '<span class="badge badge-warn">Sắp mở</span>';
  return '<span class="badge badge-ok">Đang mở</span>';
}

function typeBadge(e) {
  return e.type === 'e'
    ? '<span class="badge badge-brand">Bầu cử điện tử</span>'
    : '<span class="badge badge-neutral">Quét giấy / ảnh</span>';
}

function toast(msg) {
  const root = $('#toast-root');
  if (!root) return;
  const el = document.createElement('div');
  el.className = 'toast';
  el.setAttribute('role', 'status');
  el.textContent = msg;
  root.appendChild(el);
  setTimeout(() => el.remove(), 3000);
}

// ---------- API Client ----------
const API = '/api';
let TOKEN = '';
try { TOKEN = localStorage.getItem('knd_token') || ''; } catch (_) {}

function setToken(t) {
  TOKEN = t || '';
  try {
    if (TOKEN) localStorage.setItem('knd_token', TOKEN);
    else localStorage.removeItem('knd_token');
  } catch (_) {}
}

async function api(path, opts = {}) {
  let res;
  try {
    res = await fetch(API + path, {
      method: opts.method || 'GET',
      headers: {
        'Content-Type': 'application/json',
        ...(TOKEN ? { Authorization: 'Bearer ' + TOKEN } : {})
      },
      body: opts.body ? JSON.stringify(opts.body) : undefined
    });
  } catch (_) {
    throw new Error('Không kết nối được máy chủ. Vui lòng kiểm tra kết nối và thử lại.');
  }
  let data = null;
  try { data = await res.json(); } catch (_) {}
  if (!res.ok) {
    throw new Error(data && typeof data.detail === 'string'
      ? data.detail
      : `Yêu cầu không thành công (${res.status})`);
  }
  return data;
}

const readDataURL = (file) => new Promise((resolve, reject) => {
  const r = new FileReader();
  r.onload = () => resolve(r.result);
  r.onerror = () => reject(new Error('Không đọc được tệp ảnh.'));
  r.readAsDataURL(file);
});

// ---------- Application State ----------
const S = {
  screen: 'landing',
  authed: false,
  user: { id: '', name: '', email: '' },
  elections: [],
  filter: 'all',
  search: '',
  joinQuery: '',
  pendingCode: '',
  pendingIntent: '',

  // Landing interactive demo state
  lpTab: 'e',
  lpPick: 0,
  lpVoted: false,

  // Active election / voting / results
  cur: null,
  pick: null,
  receipt: '',
  res: null,
  verifyMsg: '',
  verifyOk: null,

  // Create draft
  draft: freshDraft(),
  newCode: '',
  newElectionId: '',

  // Paper scan management
  scid: '',
  sc: null,
  rv: null,
  closeAsk: false,
  tplFileName: '',
  tplPreview: '',
  upStatus: '',
  scanDraft: { names: '', max: '1' },
  invalidOpen: false,
  invalidFilter: 'all',

  // Blockchain state
  chain: null,

  // Mobile <-> Desktop Linking state
  loginMode: 'password', // 'password' | 'qr'
  qrAuth: null,          // { id, secret, direction, expiresTs, status, error, deviceLabel }
  qrConfirm: null,       // { id, direction, secret, info, userName, status, error }
  sessions: [],
  scanPairing: null,     // { electionId, token, expiresTs, devices: [] }
  remote: null,          // { deviceId, deviceToken, label, electionId, electionName, max, candidates, templateRatio, uploadedCount, electionTotal, wsStatus, revokedReason, cameraActive, queue: [], uploading: false }
  qrScanner: {
    active: false,
    busy: false,
    error: '',
    returnTo: 'join',
    zoom: 1,
    hwZoomMax: 1,
    hwZoomApplied: 1,
    digitalScale: 1,
    torchSupported: false,
    torchOn: false
  },
  wsStatus: 'idle',
  pendingDeepLink: null,
  netPanelOpen: false,

  // UI overlays
  modal: null, // { type: 'confirm_vote' | 'confirm_close_e' | 'confirm_close_s' | 'confirm_delete' | 'qr_handoff', payload }
  nfcBusy: false,
  err: ''
};

// ---------- Active Realtime & Camera Handles ----------
let _electionWS = null;
let _electionPollTimer = null;
let _qrAuthWS = null;
let _qrAuthPollTimer = null;
let _remoteWS = null;
let _cameraStream = null;
let _qrScanStream = null;
let _qrScanRaf = 0;

function stopElectionWS() {
  if (_electionWS) { _electionWS.close(); _electionWS = null; }
  clearInterval(_electionPollTimer);
  _electionPollTimer = null;
  S.wsStatus = 'idle';
}

function stopQrAuthWS() {
  if (_qrAuthWS) { _qrAuthWS.close(); _qrAuthWS = null; }
  clearInterval(_qrAuthPollTimer);
  _qrAuthPollTimer = null;
}

function stopRemoteWS() {
  if (_remoteWS) { _remoteWS.close(); _remoteWS = null; }
}

function stopCameraStream() {
  if (_cameraStream) {
    _cameraStream.getTracks().forEach((t) => { try { t.stop(); } catch (_) {} });
    _cameraStream = null;
  }
  if (S.remote) S.remote.cameraActive = false;
}

function stopQrScannerStream() {
  if (_qrScanRaf) {
    cancelAnimationFrame(_qrScanRaf);
    clearTimeout(_qrScanRaf);
    _qrScanRaf = 0;
  }
  if (_qrScanStream) {
    _qrScanStream.getTracks().forEach((t) => { try { t.stop(); } catch (_) {} });
    _qrScanStream = null;
  }
  S.qrScanner.active = false;
}

function qrSvgHTML(url, size = 210) {
  if (!window.KND_QR) return '<div class="field-hint">Không tải được bộ tạo mã QR.</div>';
  try {
    return `<div class="qr-box">${window.KND_QR.toSVG(url, { size })}</div>`;
  } catch (err) {
    return `<div class="alert warn">${esc(err.message)}</div>`;
  }
}

function formatTimeShort(ts) {
  if (!ts) return '—';
  const d = new Date(ts * 1000);
  return d.toLocaleString('vi-VN', { hour: '2-digit', minute: '2-digit', day: '2-digit', month: '2-digit' });
}

function networkPickerHTML() {
  const nb = window.KND_LINK && window.KND_LINK.NetworkBase;
  if (!nb) return '';
  const cur = nb.getOrigin();
  const isLocal = nb.isLocalhostOnly();
  const chips = (nb.info && nb.info.suggested_origins) || [];
  if (!S.netPanelOpen && !isLocal) {
    return `<div class="row-start" style="justify-content:space-between;font-size:12.5px;color:var(--ink-muted);">
      <span>Địa chỉ QR: <code style="font-family:var(--font-mono);">${esc(cur)}</code></span>
      <button class="link-btn" style="font-size:12.5px;" data-act="toggle_net_panel" type="button">Đổi địa chỉ</button>
    </div>`;
  }
  return `<div class="net-picker">
    <div class="row">
      <strong style="font-size:13px;">Địa chỉ máy chủ nhúng trong mã QR</strong>
      <button class="link-btn" style="font-size:12px;" data-act="toggle_net_panel" type="button">${S.netPanelOpen ? 'Ẩn' : 'Tùy chỉnh'}</button>
    </div>
    ${isLocal ? '<p style="color:var(--warn);">Đang dùng localhost — điện thoại sẽ không mở được. Hãy chọn địa chỉ IP LAN hoặc dán URL HTTPS (tunnel/domain) của máy chủ.</p>' : ''}
    ${chips.length ? `<div class="net-chips">${chips.map((u) => `<button class="net-chip ${cur === u ? 'active' : ''}" data-set-origin="${esc(u)}" type="button">${esc(u)}</button>`).join('')}</div>` : ''}
    <div class="row-start" style="width:100%;">
      <input class="input" id="custom-origin-in" placeholder="http://192.168.1.15:8000 hoặc https://..." value="${esc(cur)}" style="flex:1;height:36px;font-size:13px;font-family:var(--font-mono);">
      <button class="btn btn-secondary btn-sm" data-act="apply_origin" type="button">Áp dụng</button>
    </div>
  </div>`;
}

function freshDraft() {
  return {
    name: '',
    type: 'e',
    from: dayStr(0),
    to: dayStr(10),
    toEdited: false,
    desc: '',
    cands: [{ n: '', d: '' }, { n: '', d: '' }]
  };
}

async function loadWorkspace() {
  const [me, list] = await Promise.all([api('/me'), api('/elections')]);
  S.user = me;
  S.elections = list;
  S.authed = true;
}

// ---------- Views ----------
const NAV_ITEMS = [
  ['home', 'Tổng quan', 'Tổng quan', ICON.home],
  ['list', 'Cuộc bầu cử', 'Bầu cử', ICON.list],
  ['join', 'Quét QR / Nhập mã', 'Quét QR', ICON.qr],
  ['wallet', 'Ví biên nhận', 'Biên nhận', ICON.wallet],
  ['me', 'Tài khoản', 'Tài khoản', ICON.user]
];

function workspaceShell(title, content, opts = {}) {
  const activeTab = opts.tab || '';
  const backTarget = opts.back || '';
  const narrow = opts.narrow ? 'narrow' : '';

  const sideLinks = NAV_ITEMS.map(([id, label, _shortLabel, ic]) =>
    `<button class="ws-nav-item ${activeTab === id ? 'active' : ''}" data-go="${id}">${ic}<span>${label}</span></button>`
  ).join('');

  const mobileLinks = NAV_ITEMS.map(([id, _label, shortLabel, ic]) => {
    if (id === 'join') {
      return `<button class="nav-qr-btn ${activeTab === id ? 'active' : ''}" data-go="${id}"><span class="nav-qr-pill">${ic}</span><span>${shortLabel}</span></button>`;
    }
    return `<button class="${activeTab === id ? 'active' : ''}" data-go="${id}">${ic}<span>${shortLabel}</span></button>`;
  }).join('');

  return `<div class="ws">
    <aside class="ws-side" aria-label="Menu chính">
      <button data-go="landing" title="Về trang giới thiệu">${brandLockup('Bầu cử minh bạch')}</button>
      <div class="ws-side-nav">
        <button class="btn btn-primary btn-block" data-go="create" style="margin-bottom:8px;">${ICON.plus}<span>Tạo cuộc bầu cử</span></button>
        ${sideLinks}
      </div>
      <div class="ws-side-foot">
        <div class="ws-user-chip">
          <div class="avatar">${esc(initialOf(S.user.name))}</div>
          <div style="min-width:0;">
            <div style="font-size:14px;font-weight:500;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${esc(S.user.name || 'Người dùng')}</div>
            <div style="font-size:12px;color:var(--ink-muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${esc(S.user.email || '')}</div>
          </div>
        </div>
        <button class="ws-nav-item" data-go="landing">${ICON.globe}<span>Trang giới thiệu</span></button>
        <button class="ws-nav-item" data-act="logout">${ICON.logout}<span>Đăng xuất</span></button>
      </div>
    </aside>

    <div class="ws-main">
      <header class="ws-topbar">
        <div class="ws-topbar-left">
          ${backTarget ? `<button class="icon-btn" data-go="${backTarget}" aria-label="Quay lại">${ICON.back}</button>` : ''}
          <h1 class="ws-page-title">${title}</h1>
        </div>
        <div class="row-start">
          ${themeToggleBtn(false)}
          ${opts.topAction || `<button class="btn btn-primary btn-sm ws-topbar-mobile-cta" data-go="create">${ICON.plus}<span>Tạo bầu cử</span></button>`}
        </div>
      </header>
      <main class="ws-content ${narrow}">
        ${content}
      </main>
    </div>

    <nav class="ws-mobile-nav" aria-label="Điều hướng di động">
      ${mobileLinks}
    </nav>
  </div>`;
}

function electionCardHTML(e) {
  let actions = '';
  if (e.status === 'closed') {
    const resBtn = `<button class="btn btn-secondary btn-sm" data-res="${e.id}">Xem kết quả</button>`;
    const delBtn = e.mine
      ? `<button class="btn btn-danger-outline btn-sm" data-del-ask="${e.id}" title="Xóa cuộc bầu cử">${ICON.trash}<span>Xóa</span></button>`
      : '';
    actions = `<div class="row-start">${delBtn}${resBtn}</div>`;
  } else if (e.mine) {
    const emptyDelBtn = e.empty
      ? `<button class="btn btn-danger-outline btn-sm" data-del-ask="${e.id}" title="Xóa cuộc bầu cử chưa cấu hình">${ICON.trash}<span>Xóa</span></button>`
      : '';
    actions = e.type === 's'
      ? `<div class="row-start">${emptyDelBtn}<button class="btn btn-primary btn-sm" data-scan-open="${e.id}">Quản lý &amp; kiểm phiếu</button></div>`
      : `<div class="row-start">
          ${!e.voted && e.status === 'open' ? `<button class="btn btn-secondary btn-sm" data-join="${e.id}">Bỏ phiếu</button>` : ''}
          <button class="btn btn-primary btn-sm" data-manage-e="${e.id}">Quản lý</button>
        </div>`;
  } else if (e.type === 's') {
    actions = `<button class="btn btn-secondary btn-sm" data-join="${e.id}">Chi tiết</button>`;
  } else if (e.voted) {
    actions = `<span class="badge badge-ok">${ICON.check}Đã bỏ phiếu</span>`;
  } else if (e.status === 'soon') {
    actions = `<span class="badge badge-warn">Chưa tới thời gian mở</span>`;
  } else {
    actions = `<button class="btn btn-primary btn-sm" data-join="${e.id}">Tham gia bỏ phiếu</button>`;
  }

  const extraMeta = e.mine && e.code
    ? `<span class="code-pill" title="Mã tham gia">${esc(e.code)}</span>` + (e.type === 'e' ? `<span>${e.count || 0} lượt bỏ phiếu</span>` : '')
    : '';

  return `<article class="election-card">
    <div class="row">
      <div class="row-start">
        ${typeBadge(e)}
        ${statusBadge(e)}
        ${e.mine && e.empty ? '<span class="badge badge-warn">Chưa cấu hình</span>' : ''}
        ${e.mine ? '<span class="badge badge-neutral">Bạn tổ chức</span>' : ''}
      </div>
      <span style="font-size:13px;color:var(--ink-muted);font-variant-numeric:tabular-nums;">${esc(e.date)}</span>
    </div>
    <div>
      <div class="election-name">${esc(e.name)}</div>
      ${e.desc ? `<p style="font-size:14px;color:var(--ink-muted);margin-top:4px;">${esc(e.desc)}</p>` : ''}
    </div>
    <div class="row" style="padding-top:4px;border-top:1px solid var(--line);">
      <div class="election-meta">${extraMeta || '<span>Hệ thống KND</span>'}</div>
      ${actions}
    </div>
  </article>`;
}

function blockchainCardHTML(eid) {
  const k = S.chain && S.chain.id === eid ? S.chain : null;
  const isResults = S.screen === 'results';

  const statusBlock = k
    ? `<div class="stack-sm">
        <div class="row-start">
          <span class="badge badge-neutral">${k.blocks} block</span>
          <span class="badge badge-neutral">${k.anchors} block neo mô hình</span>
          ${k.deep ? '<span class="badge badge-ok">Đã kiểm tra sâu ảnh gốc</span>' : ''}
        </div>
        <div class="chain-checks">
          <div class="${k.valid ? 'chain-check-ok' : 'chain-check-bad'}">${k.valid ? '✓ Chuỗi khối hợp lệ (SHA-256 & liên kết khớp)' : '✗ Chuỗi bị chỉnh sửa tại block ' + k.bad_index}</div>
          <div class="${k.consistent ? 'chain-check-ok' : 'chain-check-bad'}">${k.consistent ? '✓ Dữ liệu phiếu khớp hoàn toàn với chuỗi' : '✗ Phát hiện ' + k.mismatch_count + ' phiếu lệch so với chuỗi'}</div>
          ${k.root_ok === null ? '' : `<div class="${k.root_ok ? 'chain-check-ok' : 'chain-check-bad'}">${k.root_ok ? '✓ Gốc Merkle khớp với block chốt kết quả' : '✗ Gốc Merkle không khớp'}</div>`}
        </div>
        ${k.mismatches.length ? `<div class="alert danger">${k.mismatches.map((m) => `<div><b>${esc(m.fname)}</b>: ${esc(m.why)}</div>`).join('')}</div>` : ''}
        ${k.head ? `<div><div class="field-hint" style="margin-bottom:4px;">Mã băm đầu chuỗi (Head Hash)</div><div class="mono-hash">${esc(k.head)}</div></div>` : ''}
      </div>`
    : `<p class="card-desc">Mỗi lá phiếu và lần xác minh được ghi nối tiếp thành một block (SHA-256) không thể sửa lặng lẽ, kèm block neo mô hình và block chốt gốc Merkle v2 khi đóng bầu cử.</p>`;

  return `<section class="card stack">
    <div class="card-header" style="margin-bottom:0;">
      <div>
        <h3 class="card-title">Bảo mật &amp; đối soát Blockchain</h3>
        <p class="card-desc">Kiểm chứng tính toàn vẹn của dữ liệu phiếu và chuỗi khối cục bộ</p>
      </div>
      <span style="color:var(--brand);">${ICON.shield}</span>
    </div>
    ${statusBlock}
    <div class="row-start">
      <button class="btn btn-secondary btn-sm" data-act="chain">Kiểm tra chuỗi</button>
      <button class="btn btn-secondary btn-sm" data-act="chaindeep">Kiểm tra sâu (băm lại ảnh)</button>
      <button class="btn btn-secondary btn-sm" data-act="chaintest">Mô phỏng sửa dữ liệu</button>
      <button class="btn btn-secondary btn-sm" data-act="chaindl">Tải chuỗi (JSON)</button>
      ${isResults ? '<button class="btn btn-secondary btn-sm" data-act="batchdl">Tải lô Merkle (Fabric)</button>' : ''}
    </div>
  </section>`;
}

// ---------- Landing Page View ----------
function renderLandingPreviewBody() {
  const demoCands = [
    ['Nguyễn Minh Tuấn', 'Đoàn Thanh niên · Khoa CNTT'],
    ['Trần Thu Hà', 'Hội Sinh viên · Ban Chấp hành'],
    ['Lê Hoàng Nam', 'Câu lạc bộ Nghiên cứu Khoa học']
  ];

  if (S.lpTab === 'e' && S.lpVoted) {
    const picked = demoCands[S.lpPick] || demoCands[0];
    return `<div class="preview-meta">
        <div>
          <div class="preview-title">Đã ghi nhận phiếu mẫu</div>
          <div class="preview-sub">Lựa chọn: ${esc(picked[0])} · Tách ẩn danh khỏi danh sách cử tri</div>
        </div>
        <span class="badge badge-ok">Hợp lệ</span>
      </div>
      <div class="code-showcase" style="margin-bottom:16px;padding:16px;">
        <span class="code-showcase-label">Mã biên nhận kiểm chứng</span>
        <span class="code-showcase-val" style="font-size:24px;">9F4A2C81E0</span>
      </div>
      <div class="row">
        <span style="font-size:13px;color:var(--ink-muted);">Dùng mã này để tự đối chiếu sau khi đóng bầu cử</span>
        <button class="btn btn-secondary btn-sm" data-act="lp_reset_vote" type="button">Chọn lại</button>
      </div>`;
  }

  return S.lpTab === 'e'
    ? `<div class="preview-meta">
        <div>
          <div class="preview-title">Bầu cử Ban Chấp hành Đoàn trường</div>
          <div class="preview-sub">Chọn 1 ứng cử viên · Lá phiếu được tách ẩn danh</div>
        </div>
        <span class="badge badge-ok">Đang mở</span>
      </div>
      <div class="preview-list">
        ${demoCands.map((c, idx) => `
          <button class="preview-cand ${S.lpPick === idx ? 'selected' : ''}" data-lp-pick="${idx}" type="button">
            <span class="preview-cand-left">
              <span class="preview-avatar">${esc(initialOf(c[0]))}</span>
              <span>
                <strong style="display:block;font-size:14px;font-weight:500;">${esc(c[0])}</strong>
                <small style="font-size:12px;color:var(--ink-muted);">${esc(c[1])}</small>
              </span>
            </span>
            <span class="preview-radio"></span>
          </button>
        `).join('')}
      </div>
      <div class="row">
        <span style="font-size:13px;color:var(--ink-muted);">Cấp mã biên nhận sau khi gửi</span>
        <button class="btn btn-secondary btn-sm" data-act="lp_cast_demo" type="button">Bỏ phiếu mẫu</button>
      </div>`
    : `<div class="preview-meta">
        <div>
          <div class="preview-title">Kiểm phiếu giấy Đại hội Công đoàn</div>
          <div class="preview-sub">Tải ảnh / tệp ZIP · Tự động phân loại 5 trạng thái</div>
        </div>
        <span class="badge badge-neutral">Kiểm phiếu giấy</span>
      </div>
      <div class="scan-stat-grid">
        <div class="scan-stat"><strong data-count="482">482</strong><span>Phiếu đã quét</span></div>
        <div class="scan-stat"><strong style="color:var(--ok);" data-count="468">468</strong><span>Hợp lệ tự động</span></div>
        <div class="scan-stat"><strong style="color:var(--warn);" data-count="4">4</strong><span>Chờ xác minh</span></div>
      </div>
      <div class="stack-sm" style="margin-bottom:16px;">
        <div class="row" style="font-size:13px;">
          <span>1. Phạm Quốc Dũng</span><span style="font-variant-numeric:tabular-nums;font-weight:500;">312 phiếu · 67%</span>
        </div>
        <div class="bar-track" style="margin-top:0;"><div class="bar-fill" data-bar-w="67%" style="width:67%;"></div></div>
        <div class="row" style="font-size:13px;margin-top:8px;">
          <span>2. Vũ Thị Lan Anh</span><span style="font-variant-numeric:tabular-nums;font-weight:500;">156 phiếu · 33%</span>
        </div>
        <div class="bar-track" style="margin-top:0;"><div class="bar-fill" data-bar-w="33%" style="width:33%;"></div></div>
      </div>
      <div class="row">
        <span style="font-size:13px;color:var(--ink-muted);">Ca nghi ngờ chuyển sang hàng đợi duyệt ảnh gốc</span>
        <button class="btn btn-secondary btn-sm" data-act="start_create" type="button">Tạo đợt quét</button>
      </div>`;
}

function updateLandingPreview(animate = false) {
  document.querySelectorAll('.preview-tab').forEach((tab) => {
    tab.classList.toggle('active', tab.dataset.lpTab === S.lpTab);
  });
  const body = document.querySelector('.preview-body');
  if (body) {
    body.innerHTML = renderLandingPreviewBody();
    if (animate) animatePreviewSwitch();
  }
}

function renderLanding() {
  const previewBody = renderLandingPreviewBody();

  return `<div class="lp">
    <header class="lp-nav">
      <div class="container lp-nav-inner">
        <a href="#top" aria-label="KND Trang chủ">${brandLockup('Cơ quan & Nhà trường')}</a>
        <nav class="lp-nav-links" aria-label="Điều hướng chính">
          <a href="#tinh-nang">Tính năng</a>
          <a href="#doi-tuong">Đối tượng</a>
          <a href="#quy-trinh">Quy trình</a>
          <a href="#bao-mat">Bảo mật</a>
        </nav>
        <div class="lp-nav-actions">
          ${themeToggleBtn(false)}
          ${S.authed
            ? `<button class="text-link" data-go="home" type="button">Bảng điều khiển</button>
               <button class="btn btn-ink btn-sm" data-go="create" type="button">${ICON.plus}<span>Tạo bầu cử</span></button>`
            : `<button class="text-link" data-go="login" type="button">Đăng nhập</button>
               <button class="btn btn-ink btn-sm" data-act="start_create" type="button">Tạo bầu cử</button>`}
        </div>
      </div>
    </header>

    <main id="top">
      <!-- HERO -->
      <section class="lp-hero">
        <div class="container lp-hero-grid">
          <div>
            <h1>Tổ chức và tham gia bầu cử <br>tối giản, minh bạch</h1>
            <p class="lp-hero-lead">
              Hệ thống phục vụ bỏ phiếu điện tử ẩn danh và quét kiểm phiếu giấy tự động cho cơ quan nhà nước, đoàn thể và nhà trường — kiểm chứng độc lập bằng mã biên nhận và gốc Merkle.
            </p>
            <div class="lp-hero-cta">
              <button class="btn btn-primary btn-lg" data-act="start_create" type="button">${ICON.plus}<span>Tạo cuộc bầu cử</span></button>
              <button class="btn btn-secondary btn-lg" data-act="start_join" type="button">${ICON.key}<span>Tham gia bằng mã</span></button>
            </div>

            <div class="lp-quick-join">
              <div class="lp-quick-join-label">Đã có mã cuộc bầu cử? Nhập mã để vào phòng phiếu</div>
              <form class="lp-quick-join-form" id="lp-join-form">
                <input class="input" id="lp-code" placeholder="KND-7H2Q9X" autocomplete="off" aria-label="Mã cuộc bầu cử" value="${esc(S.pendingCode)}">
                <button class="btn btn-ink" type="submit">Vào phòng phiếu</button>
              </form>
              <div class="lp-meta-strip">
                <span>Ẩn danh lá phiếu</span>
                <span>·</span>
                <span>Niêm phong kết quả đến khi đóng</span>
                <span>·</span>
                <span>Đối soát Merkle v2</span>
              </div>
            </div>
          </div>

          <div class="preview-card" aria-label="Xem trước giao diện hệ thống KND">
            <div class="preview-head">
              <div class="preview-tabs" role="tablist">
                <button class="preview-tab ${S.lpTab === 'e' ? 'active' : ''}" data-lp-tab="e" type="button" role="tab">Bầu cử điện tử</button>
                <button class="preview-tab ${S.lpTab === 's' ? 'active' : ''}" data-lp-tab="s" type="button" role="tab">Quét phiếu giấy</button>
              </div>
              <span class="preview-code">KND-7H2Q9X</span>
            </div>
            <div class="preview-body">
              ${previewBody}
            </div>
            <div class="preview-foot">
              <span class="row-start" style="gap:8px;"><span class="seal-dot"></span><span>Kiểm chứng sổ cái cục bộ</span></span>
              <span class="preview-hash">Merkle v2 · SHA-256</span>
            </div>
          </div>
        </div>
      </section>

      <!-- 01. CAPABILITIES -->
      <section class="lp-section" id="tinh-nang">
        <div class="container">
          <div class="section-head">
            <div class="section-kicker">01 · Chức năng</div>
            <h2>Hai hình thức bầu cử trên cùng một hệ thống</h2>
            <p>Thiết kế lược bỏ thao tác thừa để người tổ chức, ban kiểm phiếu và cử tri sử dụng ngay trên trình duyệt mà không cần tập huấn dài.</p>
          </div>
          <div class="spec-grid">
            <article class="spec-col">
              <span class="spec-idx">01</span>
              <h3>Bầu cử điện tử ẩn danh</h3>
              <p>Tạo cuộc bầu cử kèm mã mời riêng. Cử tri bỏ phiếu trực tuyến trên máy tính hoặc điện thoại với kết quả được niêm phong cho đến khi đóng.</p>
              <ul class="spec-points">
                <li>Mỗi tài khoản chỉ bỏ được 1 lá phiếu</li>
                <li>Tách rời bảng cử tri và bảng lá phiếu</li>
                <li>Cấp mã biên nhận để tự tra cứu sau khi chốt</li>
              </ul>
            </article>

            <article class="spec-col">
              <span class="spec-idx">02</span>
              <h3>Quét và kiểm phiếu giấy tự động</h3>
              <p>Tải ảnh mẫu phiếu trống để tự dò vị trí ô chọn, sau đó nạp nhiều ảnh scan hoặc tệp ZIP để hệ thống tự căn chỉnh và phân loại.</p>
              <ul class="spec-points">
                <li>Phân loại 5 trạng thái: hợp lệ, trắng, gạch xóa, sai vị trí, chọn thừa</li>
                <li>Chuyển ca nghi ngờ sang hàng đợi duyệt ảnh gốc thủ công</li>
                <li>Liệt kê đầy đủ phiếu không hợp lệ kèm lý do cụ thể</li>
              </ul>
            </article>

            <article class="spec-col">
              <span class="spec-idx">03</span>
              <h3>Chuỗi khối và đối soát Merkle</h3>
              <p>Mỗi cuộc bầu cử có một chuỗi khối riêng ghi nối tiếp từng lá phiếu và quyết định xác minh, giúp phát hiện mọi chỉnh sửa trái phép.</p>
              <ul class="spec-points">
                <li>Kiểm tra chuỗi và kiểm tra sâu băm lại từng ảnh phiếu gốc</li>
                <li>Mô phỏng sửa dữ liệu trên bản sao để kiểm chứng trực tiếp</li>
                <li>Xuất chuỗi JSON và lô Merkle chuẩn Hyperledger Fabric</li>
              </ul>
            </article>
          </div>
        </div>
      </section>

      <!-- 02. SECTORS -->
      <section class="lp-section tinted" id="doi-tuong">
        <div class="container editorial-split">
          <div class="section-head" style="margin-bottom:0;">
            <div class="section-kicker">02 · Đơn vị áp dụng</div>
            <h2>Phù hợp quy trình của Cơ quan Nhà nước và Nhà trường</h2>
            <p>Dùng được cho cả bỏ phiếu kín trực tuyến lẫn số hóa kiểm phiếu giấy truyền thống trong hội nghị và đại hội.</p>
          </div>

          <div class="ledger-list">
            <article class="ledger-row">
              <div>
                <div class="ledger-label">Cơ quan Nhà nước &amp; Đoàn thể</div>
                <div class="ledger-sub">Đơn vị hành chính, sự nghiệp</div>
              </div>
              <div>
                <p class="ledger-desc">Giữ nguyên quy trình bỏ phiếu kín, hỗ trợ kiểm phiếu giấy hàng loạt theo tệp ZIP, lưu vết người xác minh và xuất hồ sơ đối soát Merkle sau đại hội.</p>
                <p class="ledger-cases"><strong>Áp dụng:</strong> Đại hội Công đoàn · Hội nghị cán bộ công chức · Bầu Ban Chấp hành · Lấy phiếu tín nhiệm nội bộ</p>
              </div>
            </article>

            <article class="ledger-row">
              <div>
                <div class="ledger-label">Nhà trường &amp; Đại học</div>
                <div class="ledger-sub">Trường học, khoa, chi đoàn, lớp</div>
              </div>
              <div>
                <p class="ledger-desc">Khởi tạo nhanh trong một phút và gửi mã mời cho sinh viên, giảng viên hoặc học sinh tham gia bỏ phiếu. Kết quả tổng hợp tự động ngay khi đóng.</p>
                <p class="ledger-cases"><strong>Áp dụng:</strong> Bầu cử Đoàn Thanh niên · Hội Sinh viên · Ban cán sự lớp · Hội đồng khoa và nhà trường</p>
              </div>
            </article>
          </div>
        </div>
      </section>

      <!-- 03. WORKFLOW -->
      <section class="lp-section" id="quy-trinh">
        <div class="container">
          <div class="section-head">
            <div class="section-kicker">03 · Quy trình</div>
            <h2>Ba bước từ khởi tạo đến công bố kết quả</h2>
          </div>
          <div class="process-row">
            <div class="process-step">
              <div class="process-bar"><span class="process-num">01</span><span class="process-line"></span></div>
              <h3>Khởi tạo cuộc bầu cử</h3>
              <p>Chọn hình thức điện tử hoặc quét giấy, đặt ngày diễn ra và nhập danh sách ứng cử viên hoặc ảnh mẫu phiếu trống.</p>
            </div>
            <div class="process-step">
              <div class="process-bar"><span class="process-num">02</span><span class="process-line"></span></div>
              <h3>Bỏ phiếu hoặc kiểm phiếu</h3>
              <p>Cử tri nhập mã mời để bỏ phiếu ẩn danh và nhận mã biên nhận. Với phiếu giấy, ban kiểm phiếu nạp ảnh hoặc tệp ZIP và duyệt các phiếu chờ xác minh.</p>
            </div>
            <div class="process-step">
              <div class="process-bar"><span class="process-num">03</span><span class="process-line"></span></div>
              <h3>Chốt kết quả và kiểm chứng</h3>
              <p>Đóng bầu cử để tính gốc Merkle, neo lên chuỗi khối và công bố kết quả. Cử tri nhập mã biên nhận để tự xác nhận phiếu của mình.</p>
            </div>
          </div>
        </div>
      </section>

      <!-- 04. TECHNICAL ASSURANCE -->
      <section class="lp-section tinted" id="bao-mat">
        <div class="container editorial-split">
          <div class="section-head" style="margin-bottom:0;">
            <div class="section-kicker">04 · Kiểm chứng kỹ thuật</div>
            <h2>Minh bạch dựa trên cấu trúc dữ liệu</h2>
            <p>Mọi cơ chế đối soát đều có thể tự kiểm tra ngay trên màn hình quản lý và màn hình kết quả sau khi đóng bầu cử.</p>
          </div>

          <div class="assurance-list">
            <div class="assurance-row">
              <span class="assurance-key">Ẩn danh lá phiếu</span>
              <div class="assurance-val">
                <strong>Tách biệt danh tính cử tri và nội dung lựa chọn</strong>
                <p>Bảng ghi nhận người đã bỏ phiếu tách rời khỏi bảng lưu lá phiếu với cấu trúc không dùng mã thứ tự hàng.</p>
              </div>
            </div>
            <div class="assurance-row">
              <span class="assurance-key">Niêm phong kết quả</span>
              <div class="assurance-val">
                <strong>Khóa số liệu trong suốt thời gian bỏ phiếu</strong>
                <p>Kết quả bầu cử điện tử không hiển thị cho bất kỳ ai cho đến khi người tổ chức chính thức đóng cuộc bầu cử.</p>
              </div>
            </div>
            <div class="assurance-row">
              <span class="assurance-key">Biên nhận Merkle v2</span>
              <div class="assurance-val">
                <strong>Tự tra cứu lá phiếu sau khi chốt</strong>
                <p>Cử tri nhập mã biên nhận để xác nhận lá phiếu thuộc lô đã chốt; cây băm tách miền tương thích chuẩn Fabric.</p>
              </div>
            </div>
            <div class="assurance-row">
              <span class="assurance-key">Chuỗi khối cục bộ</span>
              <div class="assurance-val">
                <strong>Kiểm tra sâu và xuất dữ liệu kiểm toán</strong>
                <p>Hỗ trợ băm lại ảnh phiếu gốc để đối chiếu, tải chuỗi JSON và xuất lô Merkle để kiểm chứng độc lập.</p>
              </div>
            </div>
          </div>
        </div>
      </section>

      <!-- CLOSING BAND -->
      <section class="lp-closing">
        <div class="container lp-closing-inner">
          <div>
            <h2>Bắt đầu tạo hoặc tham gia cuộc bầu cử</h2>
            <p>Đăng nhập để mở bảng điều khiển quản lý, khởi tạo cuộc bầu cử mới hoặc nhập mã mời từ đơn vị tổ chức.</p>
          </div>
          <div class="lp-closing-actions">
            <button class="btn btn-primary btn-lg" data-act="start_create" type="button">${ICON.plus}<span>Tạo cuộc bầu cử</span></button>
            <button class="btn btn-secondary btn-lg" data-go="${S.authed ? 'home' : 'login'}" type="button">${S.authed ? 'Vào bảng điều khiển' : 'Đăng nhập'}</button>
          </div>
        </div>
      </section>
    </main>

    <footer class="lp-footer">
      <div class="container lp-footer-inner">
        ${brandLockup('Hệ thống Bầu cử Điện tử & Kiểm phiếu AI')}
        <div class="lp-footer-meta">Minh bạch – Công bằng – Dễ sử dụng · Dành cho Cơ quan Nhà nước &amp; Nhà trường</div>
      </div>
    </footer>
  </div>`;
}

// ---------- Auth Views ----------
function renderAuthShell(title, subtitle, bodyHtml) {
  return `<div class="auth-page">
    <div class="auth-topbar">
      <button data-go="landing">${brandLockup('Quay về trang chủ')}</button>
      <div class="row-start">
        ${themeToggleBtn(false)}
        <button class="btn btn-ghost btn-sm" data-go="landing">${ICON.back}<span>Trang giới thiệu</span></button>
      </div>
    </div>
    <div class="auth-wrap">
      <div class="auth-card">
        <div>
          <h1>${title}</h1>
          <p class="auth-sub">${subtitle}</p>
        </div>
        ${S.pendingCode ? `<div class="alert">Đăng nhập để tiếp tục tham gia cuộc bầu cử mã <b>${esc(S.pendingCode)}</b>.</div>` : ''}
        ${bodyHtml}
      </div>
    </div>
  </div>`;
}

function qrScanWidgetHTML(opts = {}) {
  const canLive = Boolean(window.KND_QR && window.KND_QR.canScanInBrowser());
  const btnText = opts.buttonText || 'Mở màn hình quét mã QR';
  const busy = S.qrScanner.busy;
  return `<div class="stack-sm" style="width:100%;">
    ${canLive
      ? `<button class="btn btn-primary btn-block btn-lg" data-act="qr_scan_open" ${busy ? 'disabled' : ''} type="button">${ICON.camera}<span>${busy ? 'Đang nhận diện mã QR…' : esc(btnText)}</span></button>`
      : `<label class="btn btn-primary btn-block btn-lg" for="qr-cam-file" style="cursor:pointer;">${ICON.camera}<span>${busy ? 'Đang nhận diện mã QR…' : esc(btnText)}</span><input id="qr-cam-file" type="file" accept="image/*" capture="environment" style="display:none;"></label>
         <p class="field-hint" style="text-align:center;">Đang mở qua HTTP thường nên trình duyệt khóa camera trực tiếp. Hãy chạy <code>start_https.bat</code> rồi mở link <b>https://…:8443</b> để mở màn hình quét live có thu phóng 2× / 5×.</p>`}
    <div style="text-align:center;">
      <label class="link-btn" for="qr-gal-file" style="font-size:13px;cursor:pointer;">Hoặc chọn ảnh mã QR từ thư viện<input id="qr-gal-file" type="file" accept="image/*" style="display:none;"></label>
    </div>
    ${S.qrScanner.error ? `<p class="error-msg" style="text-align:center;">${esc(S.qrScanner.error)}</p>` : ''}
  </div>`;
}

// ---------- Dedicated Fullscreen QR Scanner Screen (with 1x / 2x / 5x Zoom) ----------
function renderQrScannerScreen() {
  const qs = S.qrScanner;
  const levels = [1, 2, 5];
  return `<div class="qr-fs-screen">
    <video id="qr-video" class="qr-fs-video" autoplay playsinline muted style="transform:scale(${qs.digitalScale || 1});"></video>

    <div class="qr-fs-overlay">
      <header class="qr-fs-topbar">
        <button class="qr-fs-pill-btn" data-act="qr_scan_close" type="button" aria-label="Quay lại">${ICON.back}<span>Quay lại</span></button>
        <div class="qr-fs-title">Quét mã QR</div>
        <button class="qr-fs-icon-btn ${qs.torchOn ? 'active' : ''}" id="qr-torch-btn" data-act="qr_torch_toggle" type="button" style="visibility:${qs.torchSupported ? 'visible' : 'hidden'};" aria-label="Bật hoặc tắt đèn flash" title="Đèn flash">⚡</button>
      </header>

      <div class="qr-fs-center">
        <div class="qr-fs-reticle">
          <span class="qr-corner tl"></span>
          <span class="qr-corner tr"></span>
          <span class="qr-corner bl"></span>
          <span class="qr-corner br"></span>
          <span class="qr-scan-line"></span>
        </div>
        <p class="qr-fs-hint" id="qr-fs-hint">
          ${qs.error
            ? `<span style="color:#fca5a5;">${esc(qs.error)}</span>`
            : (qs.busy ? 'Đang nhận diện mã QR…' : 'Đưa mã QR trên máy tính vào khung — tự động nhận và đăng nhập ngay')}
        </p>

        <div class="qr-zoom-bar" role="group" aria-label="Mức thu phóng camera">
          ${levels.map((lv) => `
            <button class="qr-zoom-btn ${qs.zoom === lv ? 'active' : ''}" data-qr-zoom="${lv}" type="button">${lv}×</button>
          `).join('')}
        </div>
      </div>

      <footer class="qr-fs-bottom">
        <label class="qr-fs-pill-btn" for="qr-gal-file" style="cursor:pointer;">
          ${ICON.upload}<span>Chọn ảnh QR từ thư viện</span>
          <input id="qr-gal-file" type="file" accept="image/*" style="display:none;">
        </label>
        ${qs.error ? `<button class="qr-fs-pill-btn" data-act="qr_scan_retry" type="button">${ICON.refresh}<span>Thử lại camera</span></button>` : ''}
      </footer>
    </div>
  </div>`;
}

function renderLogin() {
  const isQr = S.loginMode === 'qr';
  const q = S.qrAuth && S.qrAuth.direction === 'to_desktop' ? S.qrAuth : null;
  const qrUrl = q && window.KND_LINK ? window.KND_LINK.NetworkBase.buildUrl({ qrlogin: q.id }) : '';

  const scanFromLaptopBlock = `<div class="qr-login-scan-block stack-sm">
    <div>
      <strong style="font-size:15px;display:block;">Quét mã QR từ máy tính để đăng nhập</strong>
      <p class="field-hint" style="margin-top:4px;">Trên máy tính đã đăng nhập, vào <b>Tài khoản → Tạo QR mở trên điện thoại</b>, rồi bấm nút dưới đây (không cần ứng dụng ngoài).</p>
    </div>
    ${qrScanWidgetHTML({ buttonText: 'Quét mã QR trên máy tính' })}
    <form id="short-code-form" class="short-code-row">
      <input class="input" id="short-code-in" placeholder="Hoặc nhập mã 6 ký tự…" maxlength="8" autocapitalize="characters" style="flex:1;min-width:0;font-family:var(--font-mono);text-transform:uppercase;letter-spacing:0.08em;">
      <button class="btn btn-secondary" type="submit">Vào ngay</button>
    </form>
  </div>`;

  const showMyQrBlock = q
    ? `<div class="qr-login-show-block stack" style="align-items:center;text-align:center;">
        <div style="width:100%;text-align:left;">
          <strong style="font-size:14.5px;display:block;">Hoặc dùng điện thoại đã đăng nhập quét mã này</strong>
          <p class="field-hint" style="margin-top:2px;">Dùng khi bạn muốn đăng nhập vào thiết bị hiện tại bằng điện thoại đã đăng nhập sẵn.</p>
        </div>
        ${q.status === 'expired'
          ? `<div class="alert warn" style="width:100%;">Mã QR đăng nhập đã hết hạn. Hãy bấm làm mới để tạo mã mới.</div>`
          : `${qrSvgHTML(qrUrl, 200)}
             <div class="live-pill ${S.wsStatus === 'open' ? '' : 'offline'}"><span class="live-dot"></span><span>Đang chờ điện thoại xác nhận…</span></div>`}
        <div style="width:100%;text-align:left;">${networkPickerHTML()}</div>
        <button class="btn btn-secondary btn-block" data-act="qr_login_refresh" type="button">${ICON.refresh}<span>Tạo mã QR mới</span></button>
      </div>`
    : `<div class="qr-login-show-block empty-state" style="padding:20px 12px;">
        <strong>Đang khởi tạo mã QR đăng nhập…</strong>
        <p class="field-hint">Mã chỉ có hiệu lực 2 phút và dùng một lần.</p>
      </div>`;

  const qrBody = `<div class="qr-login-layout">
    ${showMyQrBlock}
    <div class="divider qr-login-sep">hoặc</div>
    ${scanFromLaptopBlock}
  </div>`;

  const passBody = `<form id="login-form" class="stack">
      <div class="field">
        <label class="field-label" for="u">Email hoặc số điện thoại</label>
        <input class="input" id="u" placeholder="ten@donvi.edu.vn hoặc 09xxxxxxxx" autocomplete="username" required>
      </div>
      <div class="field">
        <label class="field-label" for="p">Mật khẩu</label>
        <input class="input" id="p" type="password" placeholder="Nhập mật khẩu" autocomplete="current-password" required>
      </div>
      <p class="error-msg" id="err">${esc(S.err)}</p>
      <button class="btn btn-primary btn-block btn-lg" type="submit">Đăng nhập</button>
    </form>
    <div class="divider">hoặc</div>
    <button class="btn btn-secondary btn-block" data-go="nfc" type="button">Đăng nhập bằng CCCD gắn chip (NFC)</button>`;

  return renderAuthShell(
    'Đăng nhập',
    'Truy cập bảng điều khiển để tạo hoặc tham gia cuộc bầu cử.',
    `<div class="auth-mode-tabs" role="tablist">
      <button class="auth-mode-tab ${!isQr ? 'active' : ''}" data-act="login_mode_pw" type="button" role="tab">Mật khẩu</button>
      <button class="auth-mode-tab ${isQr ? 'active' : ''}" data-act="login_mode_qr" type="button" role="tab">${ICON.qr} Quét QR</button>
    </div>
    ${isQr ? qrBody : passBody}
    <p style="text-align:center;font-size:14px;color:var(--ink-muted);">
      Chưa có tài khoản? <button class="link-btn" data-go="register" type="button">Đăng ký tài khoản</button>
    </p>`
  );
}

function renderRegister() {
  return renderAuthShell(
    'Tạo tài khoản',
    'Đăng ký một lần để tham gia bỏ phiếu và tổ chức bầu cử trên KND.',
    `<form id="register-form" class="stack">
      <div class="field">
        <label class="field-label" for="rn">Họ và tên</label>
        <input class="input" id="rn" placeholder="Nguyễn Văn A" autocomplete="name" required>
      </div>
      <div class="field">
        <label class="field-label" for="rp">Số điện thoại</label>
        <input class="input" id="rp" type="tel" placeholder="0901234567" autocomplete="tel" required>
      </div>
      <div class="field">
        <label class="field-label" for="re">Email</label>
        <input class="input" id="re" type="email" placeholder="nguyenvana@donvi.vn" autocomplete="email" required>
      </div>
      <div class="field">
        <label class="field-label" for="r1">Mật khẩu</label>
        <input class="input" id="r1" type="password" placeholder="Tối thiểu 6 ký tự" autocomplete="new-password" required>
      </div>
      <div class="field">
        <label class="field-label" for="r2">Xác nhận mật khẩu</label>
        <input class="input" id="r2" type="password" placeholder="Nhập lại mật khẩu" autocomplete="new-password" required>
      </div>
      <p class="error-msg" id="err">${esc(S.err)}</p>
      <button class="btn btn-primary btn-block btn-lg" type="submit">Đăng ký</button>
    </form>
    <p style="text-align:center;font-size:14px;color:var(--ink-muted);">
      Đã có tài khoản? <button class="link-btn" data-go="login" type="button">Đăng nhập</button>
    </p>`
  );
}

function renderNfc() {
  return renderAuthShell(
    'Xác thực CCCD (NFC)',
    'Bước mô phỏng xác minh danh tính bằng thẻ căn cước gắn chip.',
    `<div class="stack" style="text-align:center;">
      <div class="nfc-card ${S.nfcBusy ? 'scanning' : ''}">
        <div class="nfc-chip"></div>
        <div class="nfc-line" style="top:48%;width:48%;"></div>
        <div class="nfc-line" style="top:64%;width:32%;"></div>
        <div class="nfc-ring r2"></div>
        <div class="nfc-ring r1"></div>
      </div>
      <div>
        <h3 style="font-size:17px;">${S.nfcBusy ? 'Đang đọc chip CCCD…' : 'Sẵn sàng quét NFC'}</h3>
        <p class="field-hint" style="margin-top:4px;">Đặt CCCD gắn chip sát mặt lưng thiết bị và giữ yên trong vài giây.</p>
      </div>
      <button class="btn btn-primary btn-block" data-act="scan_nfc" ${S.nfcBusy ? 'disabled' : ''}>
        ${S.nfcBusy ? 'Đang xác thực…' : 'Bắt đầu quét'}
      </button>
      <button class="btn btn-secondary btn-block" data-go="${S.authed ? 'home' : 'login'}">
        ${S.authed ? 'Bỏ qua, vào bảng điều khiển' : 'Quay lại đăng nhập'}
      </button>
    </div>`
  );
}

// ---------- Workspace Views ----------
function renderHome() {
  const openCount = S.elections.filter((e) => e.status === 'open').length;
  const mineCount = S.elections.filter((e) => e.mine).length;
  const votedCount = S.elections.filter((e) => e.voted).length;
  const featured = S.elections.slice(0, 3);

  const body = `
    <section class="card row home-profile-card" style="padding:20px 24px;">
      <div class="row-start" style="gap:12px;min-width:0;flex:1;">
        <div class="avatar lg">${esc(initialOf(S.user.name))}</div>
        <div style="min-width:0;flex:1;">
          <h2 style="font-size:18px;font-weight:500;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${esc(S.user.name)}</h2>
          <div class="row-start" style="margin-top:4px;gap:8px;">
            <span class="seal-dot"></span>
            <span style="font-size:13px;color:var(--ink-muted);overflow-wrap:anywhere;">${esc(S.user.email || 'Tài khoản đã xác thực')} · Sẵn sàng bầu cử</span>
          </div>
        </div>
      </div>
      <div class="row-start">
        <button class="btn btn-secondary" data-go="join" type="button">${ICON.qr}<span>Quét QR / Nhập mã</span></button>
      </div>
    </section>

    <section class="stat-grid">
      <div class="stat-card">
        <div class="stat-label">Cuộc bầu cử đang mở</div>
        <div class="stat-value">${openCount}</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Do bạn tổ chức</div>
        <div class="stat-value">${mineCount}</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Đã tham gia bỏ phiếu</div>
        <div class="stat-value">${votedCount}</div>
      </div>
    </section>

    <section class="stack">
      <div class="row">
        <h2 style="font-size:16px;font-weight:500;">Cuộc bầu cử gần đây</h2>
        <button class="link-btn" style="font-size:14px;" data-go="list">Xem tất cả (${S.elections.length})</button>
      </div>
      ${featured.length
        ? featured.map(electionCardHTML).join('')
        : `<div class="card empty-state">
            <strong>Chưa có cuộc bầu cử nào</strong>
            <p>Tạo cuộc bầu cử mới hoặc nhập mã mời từ đơn vị tổ chức để bắt đầu.</p>
            <div class="row-start" style="margin-top:8px;">
              <button class="btn btn-secondary btn-sm" data-go="create">${ICON.plus}<span>Tạo cuộc bầu cử</span></button>
              <button class="btn btn-ghost btn-sm" data-go="join">Nhập mã tham gia</button>
            </div>
          </div>`}
    </section>
  `;

  return workspaceShell('Tổng quan', body, { tab: 'home' });
}

function renderList() {
  const q = S.search.trim().toLowerCase();
  const filtered = S.elections.filter((e) => {
    if (S.filter === 'open' && e.status !== 'open') return false;
    if (S.filter === 'mine' && !e.mine) return false;
    if (S.filter === 'closed' && e.status !== 'closed') return false;
    if (q && !e.name.toLowerCase().includes(q) && !(e.code || '').toLowerCase().includes(q)) return false;
    return true;
  });

  const tabs = [
    ['all', 'Tất cả'],
    ['open', 'Đang mở'],
    ['mine', 'Của tôi'],
    ['closed', 'Đã kết thúc']
  ];

  const body = `
    <div class="filter-bar">
      <div class="filter-tabs" role="tablist">
        ${tabs.map(([id, label]) => `<button class="filter-tab ${S.filter === id ? 'active' : ''}" data-filter="${id}" type="button">${label}</button>`).join('')}
      </div>
      <div style="width:min(100%,280px);">
        <input class="input" id="list-search" placeholder="Tìm theo tên hoặc mã..." value="${esc(S.search)}" style="padding:8px 12px;">
      </div>
    </div>

    <div id="list-results" class="stack">
      ${filtered.length
        ? filtered.map(electionCardHTML).join('')
        : `<div class="card empty-state">
            <strong>Không có cuộc bầu cử phù hợp</strong>
            <p>Thử đổi bộ lọc hoặc nhập mã mời để tham gia cuộc bầu cử khác.</p>
          </div>`}
    </div>
  `;

  return workspaceShell('Cuộc bầu cử', body, { tab: 'list' });
}

function renderJoin() {
  const q = S.joinQuery.trim().toLowerCase();
  const matches = S.elections.filter((e) => !q || e.name.toLowerCase().includes(q));

  const qrScanCard = `<section class="card stack">
    <div class="row">
      <div>
        <h2 class="card-title">Quét mã QR trực tiếp trong web</h2>
        <p class="card-desc">Quét QR mời bỏ phiếu, QR ghép nối chụp phiếu giấy hoặc QR đăng nhập máy tính mà không cần ứng dụng ngoài.</p>
      </div>
      <span style="color:var(--brand);">${ICON.qr}</span>
    </div>
    ${qrScanWidgetHTML({ buttonText: 'Quét mã QR trên máy tính' })}
  </section>`;

  const body = `
    ${qrScanCard}

    <section class="card stack">
      <div>
        <h2 class="card-title">Hoặc nhập mã mời / dán liên kết QR</h2>
        <p class="card-desc">Nhập mã do đơn vị tổ chức cung cấp (ví dụ: KND-7H2Q9X) hoặc dán trực tiếp đường link từ mã QR.</p>
      </div>
      <form id="join-code-form" class="stack-sm">
        <div class="row" style="align-items:stretch;">
          <input class="input" id="code" placeholder="KND-XXXXXX hoặc dán link QR…" style="flex:1;min-width:0;font-family:var(--font-mono);font-weight:500;" value="${esc(S.pendingCode)}">
          <button class="btn btn-primary" type="submit">Tiếp tục</button>
        </div>
        <p class="error-msg" id="err">${esc(S.err)}</p>
      </form>
    </section>

    <section class="card stack">
      <div>
        <h2 class="card-title">Tìm theo tên cuộc bầu cử</h2>
        <p class="card-desc">Chọn nhanh từ các cuộc bầu cử đang có trên hệ thống.</p>
      </div>
      <input class="input" id="join-q" placeholder="Nhập tên cuộc bầu cử..." value="${esc(S.joinQuery)}">
      <div id="join-res" class="stack-sm">
        ${renderJoinMatchesHTML(matches)}
      </div>
    </section>
  `;

  return workspaceShell('Quét QR & Tham gia', body, { tab: 'join', narrow: true });
}

function renderJoinMatchesHTML(matches) {
  if (!matches.length) {
    return '<p class="field-hint" style="text-align:center;padding:12px 0;">Không tìm thấy cuộc bầu cử phù hợp.</p>';
  }
  return matches.map((e) => `
    <button class="opt-card" data-join="${e.id}" type="button">
      <div>
        <strong>${esc(e.name)}</strong>
        <span>${esc(e.date)}</span>
      </div>
      <div class="row-start">${typeBadge(e)}${statusBadge(e)}</div>
    </button>
  `).join('');
}

function renderNotif() {
  const items = [];
  S.elections.forEach((e) => {
    if (e.status === 'open' && !e.voted && e.type === 'e') {
      items.push({
        badge: '<span class="badge badge-brand">Đang mở</span>',
        title: e.name,
        desc: `Cuộc bầu cử đang diễn ra (${e.date}). Bạn chưa bỏ phiếu.`,
        act: `<button class="btn btn-secondary btn-sm" data-join="${e.id}">Tham gia</button>`
      });
    } else if (e.mine && e.type === 's' && e.status !== 'closed') {
      items.push({
        badge: '<span class="badge badge-warn">Quét giấy</span>',
        title: e.name,
        desc: 'Cuộc bầu cử quét giấy đang mở. Bạn có thể tải thêm ảnh phiếu hoặc đóng bầu cử.',
        act: `<button class="btn btn-secondary btn-sm" data-scan-open="${e.id}">Quản lý</button>`
      });
    }
  });

  const body = `
    <div class="stack">
      ${items.map((it) => `
        <div class="card row">
          <div class="stack-sm" style="gap:4px;">
            <div>${it.badge}</div>
            <strong>${esc(it.title)}</strong>
            <p class="card-desc">${esc(it.desc)}</p>
          </div>
          ${it.act}
        </div>
      `).join('')}
      <div class="card row">
        <div class="stack-sm" style="gap:4px;">
          <div><span class="badge badge-ok">Tài khoản</span></div>
          <strong>Đăng nhập thành công</strong>
          <p class="card-desc">Tài khoản ${esc(S.user.name)} đã sẵn sàng tạo và tham gia các cuộc bầu cử.</p>
        </div>
      </div>
    </div>
  `;

  return workspaceShell('Thông báo', body, { tab: 'notif', narrow: true });
}

function renderWallet() {
  const items = window.KND_LINK ? window.KND_LINK.ReceiptWallet.list() : [];
  const body = `
    <section class="card stack-sm">
      <div class="row">
        <div>
          <h2 class="card-title">Ví biên nhận cục bộ</h2>
          <p class="card-desc">Mã biên nhận chỉ lưu trên trình duyệt thiết bị này (không gửi lên máy chủ để bảo toàn ẩn danh lá phiếu). Khi cuộc bầu cử đóng, bấm <b>Kiểm tra phiếu</b> để tự động đối chiếu gốc Merkle v2.</p>
        </div>
        <span style="color:var(--brand);">${ICON.wallet}</span>
      </div>
    </section>

    ${items.length
      ? `<div class="stack">${items.map((w) => {
          const el = S.elections.find((x) => x.id === w.electionId);
          const closed = el && el.status === 'closed';
          return `<article class="wallet-card">
            <div class="stack-sm" style="gap:4px;">
              <div class="row-start">
                <strong>${esc(el ? el.name : w.electionName)}</strong>
                ${el ? statusBadge(el) : '<span class="badge badge-neutral">Đã lưu</span>'}
              </div>
              <div class="wallet-receipt">${esc(w.receipt)}</div>
              <span class="field-hint">Lưu lúc ${esc(formatTimeShort(w.savedAt / 1000))}</span>
            </div>
            <div class="row-start">
              <button class="btn btn-secondary btn-sm" data-copy-rc="${esc(w.receipt)}" type="button">${ICON.copy}<span>Chép</span></button>
              ${closed
                ? `<button class="btn btn-primary btn-sm" data-wallet-verify="${esc(w.electionId)}" data-wallet-rc="${esc(w.receipt)}" type="button">${ICON.shield}<span>Kiểm tra phiếu</span></button>`
                : '<span class="badge badge-neutral">Chờ đóng bầu cử</span>'}
              <button class="icon-btn" data-wallet-rm="${esc(w.electionId)}" data-wallet-rc="${esc(w.receipt)}" type="button" title="Xóa khỏi thiết bị" aria-label="Xóa biên nhận">${ICON.trash}</button>
            </div>
          </article>`;
        }).join('')}</div>`
      : `<div class="card empty-state">
          <strong>Chưa có mã biên nhận nào trên thiết bị này</strong>
          <p>Sau khi bỏ phiếu điện tử, mã biên nhận 10 ký tự sẽ tự động được lưu tại đây để bạn không bị thất lạc.</p>
          <button class="btn btn-secondary btn-sm" data-go="join" type="button" style="margin-top:8px;">${ICON.qr}<span>Quét QR / Tham gia bầu cử</span></button>
        </div>`}
  `;
  return workspaceShell('Ví biên nhận', body, { tab: 'wallet', narrow: true });
}

function renderProfile() {
  const otherSessions = S.sessions.filter((s) => !s.current);
  const body = `
    <section class="card stack">
      <div class="row-start" style="gap:16px;">
        <div class="avatar lg">${esc(initialOf(S.user.name))}</div>
        <div>
          <h2 style="font-size:20px;font-weight:500;">${esc(S.user.name)}</h2>
          <p class="card-desc">${esc(S.user.email || 'Chưa có email')}</p>
          <div style="margin-top:8px;"><span class="badge badge-ok">${ICON.check}Đã xác thực tài khoản</span></div>
        </div>
      </div>
    </section>

    <section class="card stack">
      <div class="row">
        <div>
          <h3 class="card-title">Liên kết nhanh giữa Máy tính &amp; Điện thoại</h3>
          <p class="card-desc">Đăng nhập sang điện thoại bằng mã QR dùng 1 lần (hết hạn sau 90 giây) mà không cần nhập lại mật khẩu.</p>
        </div>
        <span style="color:var(--brand);">${ICON.phone}</span>
      </div>
      <div class="row-start">
        <button class="btn btn-primary btn-sm" data-act="open_handoff_qr" type="button">${ICON.qr}<span>Tạo QR mở trên điện thoại</span></button>
        <button class="btn btn-secondary btn-sm" data-go="join" type="button">${ICON.camera}<span>Quét QR đăng nhập máy tính</span></button>
      </div>
    </section>

    <section class="card stack">
      <div class="row">
        <div>
          <h3 class="card-title">Thiết bị đang đăng nhập (${S.sessions.length || 1})</h3>
          <p class="card-desc">Theo dõi và đăng xuất từ xa các phiên trên máy tính hoặc điện thoại khác.</p>
        </div>
        <div class="row-start">
          <button class="btn btn-ghost btn-sm" data-act="refresh_sessions" type="button">${ICON.refresh}<span>Làm mới</span></button>
          ${otherSessions.length ? '<button class="btn btn-danger-outline btn-sm" data-revoke-sess="others" type="button">Đăng xuất thiết bị khác</button>' : ''}
        </div>
      </div>
      <div class="stack-sm">
        ${S.sessions.length
          ? S.sessions.map((s) => `
              <div class="device-item">
                <div class="device-meta">
                  <strong>
                    <span class="status-dot ${s.current ? 'online' : ''}"></span>
                    <span>${esc(s.device_label)}</span>
                    ${s.current ? '<span class="badge badge-ok">Thiết bị này</span>' : ''}
                  </strong>
                  <small>Hoạt động gần nhất: ${esc(formatTimeShort(s.last_seen_ts || s.created_ts))}</small>
                </div>
                ${s.current ? '' : `<button class="btn btn-danger-outline btn-sm" data-revoke-sess="${esc(s.id)}" type="button">Đăng xuất</button>`}
              </div>
            `).join('')
          : '<p class="field-hint">Đang tải danh sách thiết bị…</p>'}
      </div>
    </section>

    <section class="card stack">
      <h3 class="card-title">Tùy chọn khác</h3>
      <div class="row">
        <div>
          <strong style="font-size:14px;font-weight:500;">Thông báo hệ thống</strong>
          <p class="card-desc">Xem các cuộc bầu cử đang mở và nhắc việc quản lý.</p>
        </div>
        <button class="btn btn-secondary btn-sm" data-go="notif" type="button">${ICON.bell}<span>Xem thông báo</span></button>
      </div>
      <div class="row" style="padding-top:16px;border-top:1px solid var(--line);">
        <div>
          <strong style="font-size:14px;font-weight:500;">Xác thực CCCD gắn chip (NFC)</strong>
          <p class="card-desc">Mô phỏng quy trình quét thẻ CCCD cho bản thử nghiệm.</p>
        </div>
        <button class="btn btn-secondary btn-sm" data-go="nfc" type="button">Mở mô phỏng NFC</button>
      </div>
      <div class="row" style="padding-top:16px;border-top:1px solid var(--line);">
        <div>
          <strong style="font-size:14px;font-weight:500;">Đăng xuất khỏi phiên hiện tại</strong>
          <p class="card-desc">Xóa mã phiên trên trình duyệt này và quay về trang giới thiệu.</p>
        </div>
        <button class="btn btn-danger-outline btn-sm" data-act="logout" type="button">${ICON.logout}<span>Đăng xuất</span></button>
      </div>
    </section>
  `;

  return workspaceShell('Tài khoản cá nhân', body, { tab: 'me', narrow: true });
}

// ---------- Create Election Flow ----------
function renderCreate() {
  const D = S.draft;
  const body = `
    <section class="card stack">
      <div>
        <h2 class="card-title">Thông tin cơ bản</h2>
        <p class="card-desc">Bước 1/2 · Chọn hình thức bầu cử và thời gian tổ chức.</p>
      </div>

      <div class="field">
        <label class="field-label" for="cn">Tên cuộc bầu cử</label>
        <input class="input" id="cn" placeholder="Ví dụ: Bầu cử Ban Chấp hành Đoàn Trường 2026" value="${esc(D.name)}">
      </div>

      <div class="field">
        <span class="field-label">Hình thức tổ chức</span>
        <div class="stack-sm">
          <button class="opt-card ${D.type === 'e' ? 'active' : ''}" data-type="e" type="button">
            <div>
              <strong>Bầu cử điện tử trực tuyến</strong>
              <span>Cử tri dùng mã mời để bỏ phiếu ẩn danh trực tiếp trên web. Kết quả khóa đến khi đóng.</span>
            </div>
            <span class="badge ${D.type === 'e' ? 'badge-brand' : 'badge-neutral'}">${D.type === 'e' ? 'Đang chọn' : 'Chọn'}</span>
          </button>

          <button class="opt-card ${D.type === 's' ? 'active' : ''}" data-type="s" type="button">
            <div>
              <strong>Quét phiếu giấy / tải ảnh (AI)</strong>
              <span>Tải ảnh mẫu phiếu trống và tệp ảnh hoặc ZIP phiếu đã bỏ để hệ thống tự động phân loại &amp; kiểm phiếu.</span>
            </div>
            <span class="badge ${D.type === 's' ? 'badge-brand' : 'badge-neutral'}">${D.type === 's' ? 'Đang chọn' : 'Chọn'}</span>
          </button>
        </div>
      </div>

      <div class="grid-2" style="gap:12px;">
        <div class="field">
          <label class="field-label" for="d1">Ngày bắt đầu</label>
          <input class="input" type="date" id="d1" value="${esc(D.from)}">
        </div>
        <div class="field">
          <label class="field-label" for="d2">Ngày kết thúc</label>
          <input class="input" type="date" id="d2" value="${esc(D.to)}">
        </div>
      </div>
      <p class="field-hint">Ngày kết thúc tự tính 10 ngày sau ngày bắt đầu (bạn có thể đổi). Cuộc bầu cử quét giấy chỉ đóng khi người tổ chức bấm đóng.</p>

      <p class="error-msg" id="err">${esc(S.err)}</p>
      <div class="row" style="padding-top:8px;">
        <button class="btn btn-secondary" data-go="home" type="button">Hủy bỏ</button>
        <button class="btn btn-primary" data-act="create_next" type="button">
          ${D.type === 'e' ? 'Tiếp tục thêm ứng cử viên' : 'Tạo & mở màn hình cấu hình phiếu'} ${ICON.arrow}
        </button>
      </div>
    </section>
  `;

  return workspaceShell('Tạo cuộc bầu cử mới', body, { back: 'home', narrow: true });
}

function renderCreateElectronic() {
  const D = S.draft;
  const body = `
    <section class="card stack">
      <div>
        <h2 class="card-title">${esc(D.name || 'Bầu cử điện tử')}</h2>
        <p class="card-desc">Bước 2/2 · Nhập mô tả và danh sách ứng cử viên (tối thiểu 2 người).</p>
      </div>

      <div class="field">
        <label class="field-label" for="desc">Mô tả cuộc bầu cử (tùy chọn)</label>
        <textarea class="textarea" id="desc" placeholder="Ghi chú về quy định bầu cử, số lượng đại biểu cần bầu...">${esc(D.desc)}</textarea>
      </div>

      <div class="field">
        <div class="row">
          <span class="field-label">Danh sách ứng cử viên (${D.cands.length})</span>
          <button class="btn btn-secondary btn-sm" data-act="add_cand" type="button">${ICON.plus}<span>Thêm ứng cử viên</span></button>
        </div>
        <div class="stack-sm">
          ${D.cands.map((c, idx) => `
            <div class="cand-input-row">
              <div class="cand-num">${idx + 1}</div>
              <div class="cand-fields">
                <input class="input cn" data-i="${idx}" placeholder="Họ và tên ứng cử viên ${idx + 1}" value="${esc(c.n)}">
                <input class="input cd" data-i="${idx}" placeholder="Chức vụ / Đơn vị (tùy chọn)" value="${esc(c.d)}">
              </div>
              <button class="icon-btn" data-rm-cand="${idx}" type="button" aria-label="Xóa ứng cử viên ${idx + 1}" title="Xóa">✕</button>
            </div>
          `).join('')}
        </div>
      </div>

      <p class="error-msg" id="err">${esc(S.err)}</p>
      <div class="row" style="padding-top:8px;">
        <button class="btn btn-secondary" data-go="create" type="button">${ICON.back}<span>Quay lại</span></button>
        <button class="btn btn-primary" data-act="create_finish" type="button">Hoàn tất &amp; tạo mã bầu cử</button>
      </div>
    </section>
  `;

  return workspaceShell('Danh sách ứng cử viên', body, { back: 'create', narrow: true });
}

function renderCreated() {
  const joinUrl = window.KND_LINK ? window.KND_LINK.NetworkBase.buildUrl({ join: S.newCode }) : '';
  const body = `
    <section class="card stack" style="text-align:center;padding:30px 24px;">
      <div class="success-icon">${ICON.checkLg}</div>
      <div>
        <h2 style="font-size:22px;font-weight:500;">Tạo cuộc bầu cử thành công</h2>
        <p class="card-desc" style="margin-top:8px;">Cử tri có thể quét mã QR trên điện thoại hoặc nhập mã mời bên dưới để vào phòng phiếu ngay.</p>
      </div>
      <div style="display:flex;justify-content:center;">${qrSvgHTML(joinUrl, 200)}</div>
      <div class="code-showcase">
        <span class="code-showcase-label">Mã cuộc bầu cử</span>
        <span class="code-showcase-val">${esc(S.newCode)}</span>
      </div>
      <div style="text-align:left;">${networkPickerHTML()}</div>
      <div class="row" style="justify-content:center;">
        <button class="btn btn-primary" data-act="copy_code" type="button">${ICON.copy}<span>Sao chép mã</span></button>
        <button class="btn btn-secondary" data-act="share_code" type="button">Chia sẻ liên kết mời</button>
      </div>
      <div class="row" style="justify-content:center;padding-top:10px;border-top:1px solid var(--line);">
        ${S.newElectionId ? `<button class="btn btn-secondary btn-sm" data-projector="${S.newElectionId}" type="button">${ICON.projector}<span>Trình chiếu QR</span></button>` : ''}
        ${S.newElectionId ? `<button class="btn btn-ghost btn-sm" data-manage-e="${S.newElectionId}">Quản lý cuộc bầu cử này</button>` : ''}
        <button class="btn btn-ghost btn-sm" data-go="home">Về bảng điều khiển</button>
      </div>
    </section>
  `;

  return workspaceShell('Đã tạo cuộc bầu cử', body, { back: 'home', narrow: true });
}

// ---------- Manage Electronic Election (Owner Panel) ----------
function renderManageElectronic() {
  const e = S.cur;
  if (!e) return renderHome();
  const joinUrl = e.code && window.KND_LINK ? window.KND_LINK.NetworkBase.buildUrl({ join: e.code }) : '';

  const body = `
    <section class="card stack">
      <div class="row">
        <div class="row-start">${typeBadge(e)}${statusBadge(e)}</div>
        <span class="live-pill ${S.wsStatus === 'open' ? '' : 'offline'}"><span class="live-dot"></span><span>${S.wsStatus === 'open' ? 'Đang cập nhật trực tiếp' : 'Đang đồng bộ…'}</span></span>
      </div>
      <div>
        <h2 style="font-size:20px;font-weight:500;">${esc(e.name)}</h2>
        <p class="card-desc" style="margin-top:4px;">${esc(e.date)}${e.desc ? ' · ' + esc(e.desc) : ''}</p>
      </div>
      <div class="qr-panel">
        ${qrSvgHTML(joinUrl, 190)}
        <div class="stack-sm">
          <div>
            <span class="code-showcase-label">Mã mời cử tri (quét QR trên điện thoại để vào thẳng phòng phiếu)</span>
            <div class="code-showcase-val" style="font-size:28px;margin-top:4px;">${esc(e.code || '')}</div>
          </div>
          <div style="font-size:15px;color:var(--ink-secondary);">
            Số lượt đã bỏ phiếu: <strong id="live-vote-count" style="font-size:20px;color:var(--ink);font-variant-numeric:tabular-nums;">${e.count || 0}</strong> phiếu
            <span class="field-hint">(kết quả niêm phong đến khi đóng)</span>
          </div>
          <div class="row-start" style="margin-top:4px;">
            <button class="btn btn-primary btn-sm" data-projector="${e.id}" type="button">${ICON.projector}<span>Trình chiếu QR</span></button>
            <button class="btn btn-secondary btn-sm" data-act="copy_cur_code" type="button">${ICON.copy}<span>Chép mã</span></button>
            <button class="btn btn-secondary btn-sm" data-copy-url="${esc(joinUrl)}" type="button">Chép link mời</button>
          </div>
        </div>
      </div>
      ${networkPickerHTML()}
    </section>

    <section class="card stack">
      <h3 class="card-title">Danh sách ứng cử viên (${e.cands.length})</h3>
      <div class="stack-sm">
        ${e.cands.map((c, idx) => `
          <div class="row" style="padding:12px 16px;border:1px solid var(--line);border-radius:8px;">
            <div class="row-start">
              <div class="avatar">${esc(initialOf(c[0]))}</div>
              <div>
                <strong style="display:block;font-size:14px;font-weight:500;">${esc(c[0])}</strong>
                <span style="font-size:13px;color:var(--ink-muted);">Ứng cử viên số ${idx + 1}${c[1] ? ' · ' + esc(c[1]) : ''}</span>
              </div>
            </div>
          </div>
        `).join('')}
      </div>
    </section>

    <section class="card stack">
      <div>
        <h3 class="card-title">Đóng cuộc bầu cử &amp; công bố kết quả</h3>
        <p class="card-desc">Sau khi đóng, cử tri sẽ không thể bỏ thêm phiếu. Hệ thống sẽ tính gốc Merkle v2, neo lên chuỗi khối và công bố bảng kết quả.</p>
      </div>
      <div class="row-start">
        ${!e.voted && e.status === 'open' ? `<button class="btn btn-secondary" data-join="${e.id}">Tôi muốn bỏ phiếu trước</button>` : ''}
        <button class="btn btn-primary" data-act="close_e_ask">Đóng cuộc bầu cử &amp; chốt kết quả</button>
      </div>
    </section>
  `;

  return workspaceShell('Quản lý cuộc bầu cử', body, { back: 'list', narrow: true });
}

// ---------- Desktop Projector / Kiosk QR Mode ----------
function renderProjector() {
  const e = S.cur;
  if (!e) return renderHome();
  const joinUrl = e.code && window.KND_LINK ? window.KND_LINK.NetworkBase.buildUrl({ join: e.code }) : '';
  return `<div class="projector-screen">
    <header class="projector-bar">
      ${brandLockup('Trình chiếu phòng phiếu')}
      <div class="row-start">
        <span class="live-pill ${S.wsStatus === 'open' ? '' : 'offline'}"><span class="live-dot"></span><span>${S.wsStatus === 'open' ? 'Đồng bộ thời gian thực' : 'Đang kết nối lại…'}</span></span>
        ${themeToggleBtn(false)}
        <button class="btn btn-secondary btn-sm" data-manage-e="${e.id}" type="button">${ICON.back}<span>Thoát trình chiếu</span></button>
      </div>
    </header>
    <main class="projector-body">
      <div>
        <div class="row-start">${typeBadge(e)}${statusBadge(e)}</div>
        <h1 class="projector-title">${esc(e.name)}</h1>
        <p class="lp-hero-lead" style="margin-bottom:16px;">Mở <b>Camera điện thoại</b> quét mã QR bên cạnh để vào phòng bỏ phiếu điện tử ẩn danh, hoặc nhập mã:</p>
        <div class="projector-code">${esc(e.code || '')}</div>
        <div class="projector-counter">
          <strong id="live-vote-count">${e.count || 0}</strong>
          <div>
            <div style="font-size:15px;font-weight:600;">lượt đã bỏ phiếu</div>
            <div style="font-size:13px;color:var(--ink-muted);">Kết quả đang được niêm phong · Cập nhật tự động</div>
          </div>
        </div>
        <div style="margin-top:20px;max-width:460px;">${networkPickerHTML()}</div>
      </div>
      <div class="projector-qr">
        ${qrSvgHTML(joinUrl, 320)}
      </div>
    </main>
  </div>`;
}

// ---------- Vote View ----------
function renderVote() {
  const e = S.cur;
  if (!e) return renderHome();

  if (e.type === 's') {
    const body = `
      <section class="card stack">
        <div class="row-start">${typeBadge(e)}${statusBadge(e)}</div>
        <h2 style="font-size:20px;">${esc(e.name)}</h2>
        <p class="card-desc">${esc(e.date)}</p>
        <div class="alert">
          Cuộc bầu cử này áp dụng hình thức <strong>quét kiểm phiếu giấy</strong> do ban tổ chức thực hiện từ ảnh phiếu bầu. Cử tri bỏ phiếu giấy trực tiếp tại điểm bầu cử và xem kết quả sau khi cuộc bầu cử đóng.
        </div>
        ${e.mine ? `<div><button class="btn btn-primary" data-scan-open="${e.id}">Mở màn hình quản lý kiểm phiếu</button></div>` : ''}
      </section>
    `;
    return workspaceShell('Chi tiết cuộc bầu cử', body, { back: 'list', narrow: true });
  }

  const body = `
    <section class="card stack">
      <div class="row">
        <div class="row-start">${typeBadge(e)}${statusBadge(e)}</div>
        <span style="font-size:13px;color:var(--ink-muted);">${esc(e.date)}</span>
      </div>
      <div>
        <h2 style="font-size:20px;font-weight:500;">${esc(e.name)}</h2>
        ${e.desc ? `<p class="card-desc" style="margin-top:8px;">${esc(e.desc)}</p>` : ''}
      </div>
      <div class="alert">
        Vui lòng chọn <strong>1 ứng cử viên</strong> bên dưới. Lá phiếu của bạn được lưu ẩn danh và không thể sửa sau khi xác nhận gửi.
      </div>
    </section>

    <section class="stack" role="radiogroup" aria-label="Danh sách ứng cử viên">
      ${e.cands.map((c, idx) => `
        <button class="cand-vote-card ${S.pick === idx ? 'selected' : ''}" data-pick="${idx}" type="button" role="radio" aria-checked="${S.pick === idx}">
          <div class="avatar">${esc(initialOf(c[0]))}</div>
          <div class="cand-vote-info">
            <strong>${esc(c[0])}</strong>
            <small>Ứng cử viên số ${idx + 1}${c[1] ? ' · ' + esc(c[1]) : ''}</small>
          </div>
          <div class="radio-dot"></div>
        </button>
      `).join('')}
    </section>

    <div class="sticky-cta">
      <button class="btn btn-secondary" data-go="list" type="button">Quay lại</button>
      <button class="btn btn-primary btn-lg" data-act="vote_review" ${S.pick === null ? 'disabled' : ''} type="button">Xác nhận bỏ phiếu</button>
    </div>
  `;

  return workspaceShell('Phòng bỏ phiếu', body, { back: 'list', narrow: true });
}

function renderVoteDone() {
  const body = `
    <section class="card stack" style="text-align:center;padding:34px 26px;">
      <div class="success-icon">${ICON.checkLg}</div>
      <div>
        <h2 style="font-size:22px;font-weight:500;">Bỏ phiếu thành công</h2>
        <p class="card-desc" style="margin-top:8px;">Cảm ơn bạn đã tham gia. Mã biên nhận đã được <strong>tự động lưu vào Ví biên nhận</strong> trên thiết bị này để bạn kiểm tra lá phiếu sau khi cuộc bầu cử đóng.</p>
      </div>
      <div class="code-showcase">
        <span class="code-showcase-label">Mã biên nhận lá phiếu</span>
        <span class="code-showcase-val">${esc(S.receipt || '—')}</span>
      </div>
      <div class="row" style="justify-content:center;">
        <button class="btn btn-primary" data-act="copy_receipt" type="button">${ICON.copy}<span>Sao chép mã biên nhận</span></button>
        <button class="btn btn-secondary" data-go="wallet" type="button">${ICON.wallet}<span>Mở Ví biên nhận</span></button>
        <button class="btn btn-ghost" data-go="home" type="button">Về bảng điều khiển</button>
      </div>
    </section>
  `;

  return workspaceShell('Hoàn tất bỏ phiếu', body, { back: 'home', narrow: true });
}

function getInvalidSourceList() {
  if (S.screen === 'scanm' && S.sc) return S.sc.invalid_list || [];
  if (S.screen === 'results' && S.res) return S.res.invalid_list || [];
  return [];
}

function getFilteredInvalidList(list) {
  const items = list || getInvalidSourceList();
  if (!S.invalidFilter || S.invalidFilter === 'all') return items;
  return items.filter((p) => p.label === S.invalidFilter);
}

function renderInvalidListSection(list, opts = {}) {
  const items = list || [];
  if (!items.length) return '';
  const canView = Boolean(opts.canView);
  const readOnly = Boolean(opts.readOnly);

  const counts = {};
  let reviewedCount = 0;
  items.forEach((p) => {
    counts[p.label] = (counts[p.label] || 0) + 1;
    if (p.by) reviewedCount++;
  });

  const activeFilter = (S.invalidFilter !== 'all' && !counts[S.invalidFilter]) ? 'all' : S.invalidFilter;
  const filtered = activeFilter === 'all' ? items : items.filter((p) => p.label === activeFilter);
  const order = ['wrong_mark', 'blank', 'erased', 'multi_mark', 'unverified'];
  const filterTypes = order.filter((k) => counts[k] > 0);
  Object.keys(counts).forEach((k) => { if (!filterTypes.includes(k)) filterTypes.push(k); });

  const filterBar = filterTypes.length > 1
    ? `<div class="invalid-toolbar" role="tablist" aria-label="Lọc phiếu không hợp lệ theo loại lỗi">
         <button class="invalid-filter-chip ${activeFilter === 'all' ? 'active' : ''}" data-inv-filter="all" type="button">Tất cả (${items.length})</button>
         ${filterTypes.map((k) => `<button class="invalid-filter-chip ${activeFilter === k ? 'active' : ''}" data-inv-filter="${esc(k)}" type="button">${esc(LABELS[k] || k)} (${counts[k]})</button>`).join('')}
       </div>`
    : '';

  return `
    <details id="invalid-details" style="padding-top:10px;border-top:1px solid var(--line);" ${S.invalidOpen ? 'open' : ''}>
      <summary>
        <span>Xem danh sách phiếu không hợp lệ (${items.length})${reviewedCount ? ` · <span style="color:var(--ok);font-weight:500;">${reviewedCount} đã duyệt</span>` : ''}</span>
        <span>▾</span>
      </summary>
      ${filterBar}
      <div>
        ${filtered.map((p) => `
          <div class="invalid-item">
            <div class="invalid-item-info">
              <div class="invalid-item-head">
                <strong>${esc(p.fname)}</strong>
                <span class="badge badge-neutral">${esc(LABELS[p.label] || p.label)}</span>
                ${p.by ? `<span class="badge badge-ok" title="Đã rà soát bởi ${esc(p.by)}">${ICON.check}Đã duyệt · ${esc(p.by)}</span>` : ''}
              </div>
              <div class="invalid-item-why">${esc(p.why)}</div>
            </div>
            ${canView ? `<button class="btn btn-secondary btn-sm" data-inv-view="${p.id}" type="button">${readOnly ? 'Xem hình' : 'Xem chi tiết'}</button>` : ''}
          </div>
        `).join('')}
      </div>
    </details>
  `;
}

// ---------- Paper Scan Management ----------
function renderScanManage() {
  const c = S.sc;
  const e = S.elections.find((x) => x.id === S.scid) || { name: 'Quét phiếu giấy' };
  if (!c) return renderHome();

  const engineLabel = c.engine === 'models'
    ? 'Mô hình của dự án (CNN theo ô + C4.5)'
    : 'Bộ luật dự phòng (OpenCV)';

  const configSection = c.configured
    ? `<section class="card stack-sm">
        <div class="row">
          <h3 class="card-title">1. Cấu hình mẫu phiếu</h3>
          <span class="badge badge-ok">${ICON.check}Đã cấu hình</span>
        </div>
        <p class="card-desc"><strong>${c.names.length} ứng viên</strong> · Chọn tối đa <strong>${c.max}</strong>: ${c.names.map(esc).join(', ')}</p>
        <p class="field-hint">Bộ phân loại đang dùng: <strong>${engineLabel}</strong></p>
        ${c.engine_error ? `<div class="alert danger">Mô hình của dự án chưa chạy được (${esc(c.engine_error)}). Hệ thống đang dùng bộ luật dự phòng.</div>` : ''}
        ${!c.engine_error && c.engine === 'models' && c.engine_note ? `<div class="alert">${esc(c.engine_note)}</div>` : ''}
        ${!c.engine_error && c.engine !== 'models' && !c.engine_possible ? `<p class="field-hint">Lưu ý: Mô hình của dự án chỉ áp dụng cho phiếu 5 ô, chọn tối đa 3 và sau khi đã chạy huấn luyện <code>train_models.bat</code>.</p>` : ''}
        ${c.compat && c.compat.level !== 'ok' ? `<div class="alert ${c.compat.level === 'bad' ? 'danger' : 'warn'}">⚠ ${c.compat.level === 'bad' ? 'Ảnh mẫu khác nhiều so với mẫu mô hình đã học, hệ thống tự chuyển sang bộ luật dự phòng.' : 'Ảnh mẫu có điểm khác nhẹ so với mẫu mô hình đã học.'} ${esc((c.compat.issues || []).join('; '))}. Khuyến nghị thử 30–50 phiếu và rà soát trước khi tải cả lô.</div>` : ''}
        ${c.engine_warning ? `<div class="alert danger">⚠ ${esc(c.engine_warning)}</div>` : ''}
      </section>`
    : `<section class="card stack">
        <div>
          <h3 class="card-title">1. Cấu hình mẫu phiếu trống</h3>
          <p class="card-desc">Nhập danh sách ứng viên theo đúng thứ tự từ trên xuống trên tờ phiếu và tải ảnh scan mẫu phiếu trống.</p>
        </div>
        <div class="field">
          <label class="field-label" for="sn">Tên các ứng cử viên (mỗi dòng một tên)</label>
          <textarea class="textarea" id="sn" rows="5" placeholder="Nguyễn Văn A&#10;Trần Thị B&#10;Lê Văn C">${esc(S.scanDraft.names)}</textarea>
        </div>
        <div class="field" style="max-width:220px;">
          <label class="field-label" for="sm">Số lựa chọn tối đa trên 1 phiếu</label>
          <input class="input" id="sm" type="number" min="1" value="${esc(S.scanDraft.max)}">
        </div>
        <div class="field">
          <span class="field-label">Ảnh mẫu phiếu trống (JPG, PNG)</span>
          <label class="dropzone" for="tf">
            <span style="color:var(--brand);">${ICON.upload}</span>
            <strong>${S.tplFileName ? esc(S.tplFileName) : 'Chọn ảnh mẫu phiếu trống'}</strong>
            <span class="field-hint">Chỉ chọn 1 ảnh JPG hoặc PNG của phiếu trống (chưa đánh dấu).</span>
            <input id="tf" type="file" accept="image/jpeg,image/png">
          </label>
        </div>
        <p class="error-msg" id="err">${esc(S.err)}</p>
        <div class="row" style="flex-wrap:wrap;gap:10px;">
          <button class="btn btn-primary" data-act="scfg" type="button">Lưu cấu hình mẫu phiếu</button>
          <button class="btn btn-danger-outline" data-del-ask="${esc(S.scid)}" type="button">${ICON.trash}<span>Xóa cuộc bầu cử</span></button>
        </div>
      </section>`;

  const pair = S.scanPairing && S.scanPairing.electionId === S.scid ? S.scanPairing : null;
  const pairUrl = pair && pair.token && window.KND_LINK ? window.KND_LINK.NetworkBase.buildUrl({ pair: pair.token }) : '';
  const devices = (pair && pair.devices) || [];

  const phoneLinkSection = c.configured
    ? `<section class="card stack">
        <div class="row">
          <div>
            <h3 class="card-title">Liên kết điện thoại chụp phiếu giấy (Realtime)</h3>
            <p class="card-desc">Cho phép nhiều điện thoại trong tổ kiểm phiếu quét QR để chụp phiếu trực tiếp (không cần đăng nhập, chỉ có quyền gửi ảnh).</p>
          </div>
          <span class="live-pill ${S.wsStatus === 'open' ? '' : 'offline'}"><span class="live-dot"></span><span>${S.wsStatus === 'open' ? 'Đang nhận trực tiếp' : 'Đang đồng bộ…'}</span></span>
        </div>

        ${pair && pair.token
          ? `<div class="qr-panel">
               ${qrSvgHTML(pairUrl, 190)}
               <div class="stack-sm">
                 <strong style="font-size:15px;">Quét mã QR bằng điện thoại để chụp phiếu</strong>
                 <p class="field-hint">Điện thoại sau khi quét sẽ vào thẳng trạm chụp phiếu và gửi realtime về màn hình này. Mã có hiệu lực đến ${esc(formatTimeShort(pair.expiresTs))}.</p>
                 <div class="qr-url-row">
                   <span class="qr-url-code">${esc(pairUrl)}</span>
                   <button class="btn btn-secondary btn-sm" data-copy-url="${esc(pairUrl)}" type="button">${ICON.copy}<span>Chép link</span></button>
                 </div>
                 <div class="row-start" style="margin-top:4px;">
                   <button class="btn btn-secondary btn-sm" data-act="scan_pair_regen" type="button">${ICON.refresh}<span>Tạo mã QR mới</span></button>
                   <button class="btn btn-danger-outline btn-sm" data-act="scan_pair_revoke" type="button">Thu hồi &amp; ngắt tất cả</button>
                 </div>
               </div>
             </div>
             ${networkPickerHTML()}`
          : `<div class="row-start">
               <button class="btn btn-primary" data-act="scan_pair_open" type="button">${ICON.qr}<span>Tạo mã QR liên kết điện thoại</span></button>
               <span class="field-hint">Hỗ trợ nhiều điện thoại chụp song song cùng lúc.</span>
             </div>`}

        <div class="stack-sm">
          <div class="row">
            <span class="field-label">Thiết bị chụp đang ghép nối (${devices.length})</span>
            ${pair ? `<button class="btn btn-ghost btn-sm" data-act="scan_pair_refresh" type="button">${ICON.refresh}<span>Cập nhật</span></button>` : ''}
          </div>
          ${devices.length
            ? devices.map((dev) => `
                <div class="device-item">
                  <div class="device-meta">
                    <strong>
                      <span class="status-dot ${dev.online ? 'online' : ''}"></span>
                      <span>${esc(dev.label)}</span>
                      <span class="badge ${dev.online ? 'badge-ok' : 'badge-neutral'}">${dev.online ? 'Đang trực tuyến' : 'Ngoại tuyến'}</span>
                    </strong>
                    <small>Đã gửi ${dev.uploaded_count || 0} ảnh phiếu · Hoạt động lúc ${esc(formatTimeShort(dev.last_seen_ts))}</small>
                  </div>
                  <button class="btn btn-danger-outline btn-sm" data-scan-kick="${esc(dev.id)}" type="button">Ngắt kết nối</button>
                </div>
              `).join('')
            : '<p class="field-hint">Chưa có điện thoại nào ghép nối. Bấm tạo mã QR ở trên rồi dùng điện thoại quét để bắt đầu chụp phiếu.</p>'}
        </div>
      </section>`
    : '';

  const uploadSection = c.configured
    ? `<section class="card stack">
        <div>
          <h3 class="card-title">2. Tải ảnh phiếu bầu từ máy tính</h3>
          <p class="card-desc">Chọn nhiều ảnh JPG/PNG cùng lúc hoặc một tệp ZIP chứa các ảnh phiếu. Ảnh trùng lặp sẽ tự động bỏ qua.</p>
        </div>
        <label class="dropzone" id="scan-dropzone" for="uf">
          <span style="color:var(--brand);">${ICON.upload}</span>
          <strong>Nhấn để chọn ảnh phiếu hoặc tệp ZIP</strong>
          <span class="field-hint">Kéo thả tệp vào đây · Hỗ trợ .jpg, .png, .zip</span>
          <input id="uf" type="file" accept="image/jpeg,image/png,.zip,application/zip" multiple>
        </label>
        <p class="field-hint" id="upst" style="font-weight:600;color:var(--brand);">${esc(S.upStatus)}</p>
      </section>
      ${phoneLinkSection}`
    : '';

  const invalidSummary = Object.entries(c.invalid).map(([k, v]) => `${LABELS[k] || k}: ${v}`).join(' · ') || '0';
  const ranked = rankCounts(c.names.map((n, i) => ({ name: n, votes: c.tally[i] || 0 })));
  const maxVotes = Math.max(1, ...ranked.map((r) => r.votes));

  const tallySection = c.configured
    ? `<section class="card stack">
        <div class="row">
          <div>
            <h3 class="card-title">3. Xếp hạng tạm tính</h3>
            <p class="card-desc">${c.total} phiếu đã nhận · ${c.auto} tự động · ${c.pending.length} chờ xác minh</p>
          </div>
          <span class="badge badge-neutral">Không hợp lệ: ${esc(invalidSummary)}</span>
        </div>
        <div class="stack-sm">
          ${ranked.map((x) => {
            const pct = Math.round((x.votes * 100) / maxVotes);
            return `<div>
              <div class="row" style="font-size:14px;">
                <span><strong>${x.rank}.</strong> ${esc(x.name)}</span>
                <strong>${x.votes} phiếu</strong>
              </div>
              <div class="bar-track"><div class="bar-fill" style="width:${x.votes ? pct : 0}%;"></div></div>
            </div>`;
          }).join('')}
        </div>
        ${c.pending.length ? `<div class="alert warn">Chưa tính <strong>${c.pending.length} phiếu đang chờ xác minh</strong> vào tổng tạm tính.</div>` : ''}
        ${renderInvalidListSection(c.invalid_list, { canView: true, readOnly: false })}
      </section>`
    : '';

  const pendingSection = c.configured && c.pending.length
    ? `<section class="card stack">
        <div class="row">
          <div>
            <h3 class="card-title">4. Phiếu chờ xác minh (${c.pending.length})</h3>
            <p class="card-desc">Bấm vào từng phiếu để xem ảnh gốc và xác nhận nhãn cuối cùng.</p>
          </div>
          <span class="badge badge-warn">Cần duyệt</span>
        </div>
        <div class="stack-sm">
          ${c.pending.map((p) => `
            <button class="opt-card" data-rv="${p.id}" type="button">
              <div>
                <strong>${esc(p.fname)}</strong>
                <span>${p.engine === 'models' ? 'Mô hình AI gợi ý' : 'Luật dự phòng gợi ý'}: <b>${LABELS[p.label] || p.label}</b> · ${esc((p.reasons || []).join('; '))}</span>
              </div>
              <span class="badge badge-warn">Xem &amp; duyệt</span>
            </button>
          `).join('')}
        </div>
      </section>`
    : '';

  const closeSection = c.configured
    ? `<section class="card stack">
        <div>
          <h3 class="card-title">Đóng cuộc bầu cử &amp; chốt kết quả</h3>
          <p class="card-desc">Sau khi đóng, không thể tải thêm hay sửa nhãn phiếu nữa. Gốc Merkle sẽ được neo lên chuỗi khối.</p>
        </div>
        ${S.closeAsk && c.pending.length ? `
          <div class="alert danger stack-sm">
            <strong>Còn ${c.pending.length} phiếu chưa xác minh</strong>
            <p>Nếu đóng ngay, <strong>tất cả ${c.pending.length} phiếu này sẽ bị tính là không hợp lệ</strong> và không thể hoàn tác.${c.pending.filter((p) => p.label === 'valid').length ? ` Trong đó có ${c.pending.filter((p) => p.label === 'valid').length} phiếu hệ thống đang gợi ý là hợp lệ.` : ''}</p>
            <div class="row-start" style="margin-top:8px;">
              <button class="btn btn-primary btn-sm" data-act="sclose_force" type="button">Tính không hợp lệ &amp; đóng ngay</button>
              <button class="btn btn-secondary btn-sm" data-act="sclose_cancel" type="button">Quay lại xác minh</button>
            </div>
          </div>
        ` : ''}
        <p class="error-msg" id="err">${esc(S.err)}</p>
        <div><button class="btn btn-primary" data-act="sclose" type="button">Đóng cuộc bầu cử và chốt kết quả</button></div>
      </section>`
    : '';

  const body = `
    <div class="stack">
      ${configSection}
      ${uploadSection}
      ${tallySection}
      ${pendingSection}
      ${c.configured ? blockchainCardHTML(S.scid) : ''}
      ${closeSection}
    </div>
  `;

  return workspaceShell(esc(e.name), body, { back: 'list' });
}

function renderReview() {
  const r = S.rv;
  const c = S.sc;
  if (!r || !c) return renderScanManage();

  const labelKeys = ['valid', 'blank', 'erased', 'wrong_mark', 'multi_mark'];

  const body = `
    <section class="card stack">
      <div class="row">
        <div>
          <h2 class="card-title">${esc(r.n)}</h2>
          <p class="card-desc">Đối chiếu ảnh phiếu gốc và chọn nhãn chính xác.</p>
        </div>
        <span class="badge badge-warn">Chờ xác minh</span>
      </div>
      <div class="ballot-frame">
        ${r.img ? `<img src="${r.img}" alt="Ảnh phiếu ${esc(r.n)}">` : '<div class="empty-state">Không tải được ảnh phiếu gốc.</div>'}
      </div>
    </section>

    <section class="card stack">
      <div class="field">
        <span class="field-label">Phân loại của người kiểm phiếu</span>
        <div class="stack-sm">
          ${labelKeys.map((k) => `
            <button class="opt-card ${r.label === k ? 'active' : ''}" data-rl="${k}" type="button">
              <strong>${LABELS[k]}</strong>
              <span class="badge ${r.label === k ? 'badge-brand' : 'badge-neutral'}">${r.label === k ? 'Đã chọn' : 'Chọn'}</span>
            </button>
          `).join('')}
        </div>
      </div>

      ${r.label === 'valid' ? `
        <div class="field">
          <span class="field-label">Ứng cử viên được đánh dấu (tối đa ${c.max})</span>
          <div class="stack-sm">
            ${c.names.map((n, i) => {
              const checked = r.marked.includes(i);
              return `<button class="opt-card ${checked ? 'active' : ''}" data-rk="${i}" type="button">
                <strong>${checked ? '☑' : '☐'} ${esc(n)}</strong>
              </button>`;
            }).join('')}
          </div>
        </div>
      ` : ''}

      <p class="error-msg" id="err">${esc(S.err)}</p>
      <div class="sticky-cta">
        <button class="btn btn-secondary" data-go="scanm" type="button">Quay lại</button>
        <button class="btn btn-primary" data-act="rsave" type="button">Lưu quyết định</button>
      </div>
    </section>
  `;

  return workspaceShell('Xác minh phiếu bầu', body, { back: 'scanm', narrow: true });
}

// ---------- Mobile Remote Paper Scanner Screen (Phone-as-Scanner) ----------
function renderRemoteScan() {
  const rm = S.remote;
  if (!rm) {
    return renderAuthShell(
      'Đang ghép nối trạm chụp phiếu…',
      'Vui lòng chờ trong giây lát để xác thực mã QR với máy tính.',
      `<p class="error-msg" id="err">${esc(S.err)}</p>
       <button class="btn btn-secondary btn-block" data-go="landing" type="button">Về trang chủ</button>`
    );
  }

  const canLive = Boolean(window.KND_LINK && window.KND_LINK.CameraHelper.canLiveCamera());
  const ratio = rm.templateRatio || 1.41;

  if (rm.revokedReason) {
    return `<div class="remote-scan-app">
      <header class="remote-header">
        ${brandLockup('Trạm chụp phiếu')}
        <span class="badge badge-neutral">Đã ngắt</span>
      </header>
      <main class="remote-body">
        <section class="card stack" style="text-align:center;padding:28px 20px;">
          <h2 style="font-size:20px;">Phiên chụp phiếu đã kết thúc</h2>
          <p class="card-desc">${esc(rm.revokedReason)}</p>
          <p class="field-hint">Tổng số ảnh đã gửi từ điện thoại này: <strong>${rm.uploadedCount || 0} phiếu</strong>.</p>
          <button class="btn btn-primary btn-block" data-act="remote_exit" type="button">Đóng trạm chụp</button>
        </section>
      </main>
    </div>`;
  }

  const queueHtml = rm.queue.length
    ? rm.queue.slice(0, 12).map((it) => {
        const cls = it.state === 'ok' ? 'ok' : (it.state === 'warn' ? 'warn' : (it.state === 'err' ? 'err' : ''));
        return `<div class="queue-item ${cls}">
          <div style="min-width:0;">
            <strong style="display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${esc(it.name)}</strong>
            <span style="font-size:12.5px;color:var(--ink-secondary);">${esc(it.msg)}</span>
          </div>
          ${it.state === 'sending' ? '<span class="badge badge-neutral">Đang gửi…</span>' : `<span class="badge ${it.state === 'ok' ? 'badge-ok' : (it.state === 'warn' ? 'badge-warn' : 'badge-brand')}">${esc(it.tag)}</span>`}
        </div>`;
      }).join('')
    : '<p class="field-hint" style="text-align:center;padding:12px 0;">Chưa có phiếu nào được chụp. Đặt tờ phiếu phẳng, đủ sáng rồi bấm chụp — ảnh sẽ tự động gửi về máy tính.</p>';

  return `<div class="remote-scan-app">
    <header class="remote-header">
      <div style="min-width:0;">
        <div style="font-size:15px;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${esc(rm.electionName)}</div>
        <div style="font-size:12px;color:var(--ink-muted);">${esc(rm.label)} · Đã gửi <strong>${rm.uploadedCount || 0}</strong> phiếu</div>
      </div>
      <div class="row-start">
        <span class="live-pill ${rm.wsStatus === 'open' ? '' : 'offline'}"><span class="live-dot"></span><span>${rm.wsStatus === 'open' ? 'Đã liên kết' : 'Đang nối…'}</span></span>
        <button class="icon-btn" data-act="remote_exit" type="button" title="Rời trạm chụp" aria-label="Rời trạm chụp">${ICON.logout}</button>
      </div>
    </header>

    <main class="remote-body">
      <section class="card stack-sm" style="padding:14px 16px;">
        <div class="row" style="font-size:13.5px;">
          <span>${rm.candidates.length} ứng viên · chọn tối đa <strong>${rm.max}</strong></span>
          <span>Tổng trên máy tính: <strong>${rm.electionTotal ?? '—'}</strong></span>
        </div>
      </section>

      ${canLive
        ? `<section class="card stack-sm" style="padding:14px;">
             <div class="camera-stage" style="aspect-ratio:${ratio > 1 ? '4 / 3' : '3 / 4'};">
               <video id="remote-video" autoplay playsinline muted></video>
               <div class="camera-guide">
                 <div class="camera-guide-frame" style="aspect-ratio:${ratio};"></div>
               </div>
             </div>
             <p class="field-hint" style="text-align:center;">Căn tờ phiếu thẳng góc nằm gọn trong khung nét đứt rồi bấm nút đỏ để chụp liên tiếp.</p>
             <div class="camera-shutter-bar">
               <label class="btn btn-secondary btn-sm" for="remote-gallery-in">${ICON.upload}<span>Thư viện</span><input id="remote-gallery-in" type="file" accept="image/jpeg,image/png" multiple style="display:none;"></label>
               <button class="shutter-btn" data-act="remote_snap" type="button" aria-label="Chụp phiếu bầu"></button>
               <button class="btn btn-secondary btn-sm" data-act="remote_cam_restart" type="button">${ICON.refresh}<span>Camera</span></button>
             </div>
           </section>`
        : `<section class="card stack" style="padding:16px;">
             <div class="alert">
               Đang kết nối qua <b>HTTP mạng LAN</b> — sử dụng <b>Camera gốc của điện thoại</b> để chụp ảnh sắc nét và gửi thẳng lên máy tính.
             </div>
             <label class="native-capture-btn" for="remote-native-cam">
               ${ICON.camera}
               <span>Chụp ảnh phiếu bầu</span>
               <small>Mở Camera điện thoại · Chụp xong tự gửi về máy tính</small>
               <input id="remote-native-cam" type="file" accept="image/*" capture="environment">
             </label>
             <label class="btn btn-secondary btn-block" for="remote-gallery-in" style="cursor:pointer;">
               ${ICON.upload}<span>Hoặc chọn nhiều ảnh từ thư viện điện thoại</span>
               <input id="remote-gallery-in" type="file" accept="image/jpeg,image/png" multiple style="display:none;">
             </label>
           </section>`}

      <section class="card stack-sm" style="padding:16px;">
        <div class="row">
          <h3 class="card-title" style="font-size:15px;">Lịch sử gửi gần đây (${rm.queue.length})</h3>
          ${rm.uploading ? '<span class="badge badge-warn">Đang xử lý AI…</span>' : '<span class="badge badge-ok">Sẵn sàng</span>'}
        </div>
        <div class="queue-list">${queueHtml}</div>
      </section>
    </main>
  </div>`;
}

// ---------- QR Auth Confirmation Screen (Both Directions) ----------
function renderQrConfirm() {
  const qc = S.qrConfirm;
  if (!qc) return renderLanding();

  if (qc.direction === 'to_desktop') {
    return renderAuthShell(
      'Xác nhận đăng nhập máy tính',
      'Một máy tính đang yêu cầu đăng nhập vào tài khoản KND của bạn qua mã QR.',
      `<div class="stack">
        ${qc.error ? `<div class="alert danger">${esc(qc.error)}</div>` : ''}
        <div class="alert">
          <div><strong>Thiết bị yêu cầu:</strong> ${esc(qc.info || 'Máy tính')}</div>
          <div style="margin-top:4px;"><strong>Tài khoản cấp quyền:</strong> ${esc(S.user.name)} (${esc(S.user.email)})</div>
        </div>
        ${qc.status === 'done'
          ? `<div class="alert ok">Đã xác nhận! Máy tính sẽ tự động đăng nhập ngay lập tức.</div>
             <button class="btn btn-primary btn-block" data-go="home" type="button">Về bảng điều khiển</button>`
          : `<button class="btn btn-primary btn-block btn-lg" data-act="qr_approve_desktop" ${qc.status !== 'pending' ? 'disabled' : ''} type="button">Cho phép máy tính đăng nhập</button>
             <button class="btn btn-secondary btn-block" data-go="home" type="button">Từ chối &amp; quay lại</button>`}
      </div>`
    );
  }

  return renderAuthShell(
    'Nhận phiên đăng nhập từ máy tính',
    'Chuyển nhanh tài khoản từ máy tính sang điện thoại này bằng mã QR dùng 1 lần.',
    `<div class="stack">
      ${qc.error ? `<div class="alert danger">${esc(qc.error)}</div>` : ''}
      <div class="alert">
        <div><strong>Tài khoản:</strong> ${esc(qc.userName || 'Tài khoản KND')}</div>
        <div style="margin-top:4px;"><strong>Nguồn tạo mã:</strong> ${esc(qc.info || 'Máy tính')}</div>
      </div>
      <button class="btn btn-primary btn-block btn-lg" data-act="qr_claim_mobile" ${qc.status !== 'pending' ? 'disabled' : ''} type="button">Đăng nhập ngay trên điện thoại này</button>
      <button class="btn btn-secondary btn-block" data-go="landing" type="button">Hủy bỏ</button>
    </div>`
  );
}

// ---------- Results & Verification ----------
function renderResults() {
  const R = S.res;
  const e = S.cur;
  if (!R || !e) return renderHome();

  const denom = R.valid ?? R.total;
  const ranked = rankCounts(R.counts);
  const invalidSummary = R.scan
    ? (Object.entries(R.invalid || {}).map(([k, v]) => `${LABELS[k] || k}: ${v}`).join(' · ') || '0')
    : '';

  const body = `
    <section class="card stack">
      <div class="row">
        <div>
          <div class="row-start" style="margin-bottom:6px;">
            ${typeBadge(e)}
            <span class="badge badge-neutral">Đã chốt kết quả</span>
          </div>
          <h2 style="font-size:20px;font-weight:500;">${esc(R.name)}</h2>
        </div>
        ${e.mine ? `<button class="btn btn-danger-outline btn-sm" data-del-ask="${e.id}">${ICON.trash}<span>Xóa cuộc bầu cử</span></button>` : ''}
      </div>

      <div class="stack" style="margin-top:8px;">
        ${ranked.map((c) => {
          const pct = denom ? Math.round((c.votes * 100) / denom) : 0;
          return `<div>
            <div class="row" style="font-size:15px;">
              <span><strong>${c.rank}.</strong> ${esc(c.name)}</span>
              <strong>${c.votes} phiếu · ${pct}%</strong>
            </div>
            <div class="bar-track"><div class="bar-fill" style="width:${pct}%;"></div></div>
          </div>`;
        }).join('')}
      </div>

      <div class="row" style="padding-top:14px;border-top:1px solid var(--line);font-size:14px;">
        <span style="color:var(--ink-muted);">Tổng số phiếu ghi nhận</span>
        <strong>${R.total} phiếu</strong>
      </div>

      ${R.scan ? `
        <p class="field-hint">Hợp lệ: <strong>${R.valid}</strong> · Không hợp lệ: ${esc(invalidSummary)}. Tỷ lệ phần trăm tính trên số phiếu hợp lệ.</p>
        ${renderInvalidListSection(R.invalid_list, { canView: Boolean(e.mine), readOnly: true })}
      ` : ''}
    </section>

    ${blockchainCardHTML(e.id)}

    <section class="card stack">
      <div>
        <h3 class="card-title">Kiểm chứng gốc Merkle${R.scan ? '' : ' & tra cứu biên nhận'}</h3>
        <p class="card-desc">Gốc Merkle v2 đại diện cho toàn bộ tập lá phiếu đã chốt.</p>
      </div>
      <div class="mono-hash">${esc(R.root)}</div>
      ${R.scan ? '' : (() => {
        const savedWallet = window.KND_LINK ? window.KND_LINK.ReceiptWallet.forElection(e.id) : null;
        const defaultRc = S.receipt || (savedWallet ? savedWallet.receipt : '');
        return `
        <form id="verify-form" class="stack-sm">
          <div class="row">
            <label class="field-label" for="rc">Tra cứu phiếu của bạn bằng mã biên nhận</label>
            ${savedWallet ? '<span class="badge badge-ok">Đã tự điền từ Ví biên nhận</span>' : ''}
          </div>
          <div class="row" style="align-items:stretch;">
            <input class="input" id="rc" placeholder="Nhập mã biên nhận 10 ký tự..." autocapitalize="characters" value="${esc(defaultRc)}" style="flex:1;font-family:var(--font-mono);text-transform:uppercase;">
            <button class="btn btn-primary" type="submit">Kiểm tra phiếu</button>
          </div>
          ${S.verifyMsg ? `<div class="alert ${S.verifyOk ? 'ok' : 'danger'}">${esc(S.verifyMsg)}</div>` : ''}
        </form>
      `;
      })()}
    </section>
  `;

  return workspaceShell('Kết quả bầu cử', body, { back: 'list', narrow: true });
}

// ---------- Modals ----------
function renderModal() {
  if (!S.modal) return '';
  const { type, payload } = S.modal;

  if (type === 'confirm_vote') {
    const e = S.cur;
    const cand = e.cands[S.pick];
    return `<div class="modal-backdrop" data-modal-bg="1">
      <div class="modal-panel" role="dialog" aria-modal="true" aria-labelledby="m-title">
        <h3 id="m-title">Xác nhận lựa chọn của bạn</h3>
        <div class="cand-vote-card selected" style="cursor:default;">
          <div class="avatar">${esc(initialOf(cand[0]))}</div>
          <div class="cand-vote-info">
            <strong>${esc(cand[0])}</strong>
            <small>Ứng cử viên số ${S.pick + 1}${cand[1] ? ' · ' + esc(cand[1]) : ''}</small>
          </div>
        </div>
        <p class="card-desc">Phiếu bầu được tách ẩn danh và <strong>không thể thay đổi</strong> sau khi gửi.</p>
        <div class="row">
          <button class="btn btn-secondary" data-act="modal_close" type="button">Chọn lại</button>
          <button class="btn btn-primary" data-act="cast_vote" type="button">Xác nhận gửi phiếu</button>
        </div>
      </div>
    </div>`;
  }

  if (type === 'confirm_close_e') {
    const e = payload;
    return `<div class="modal-backdrop" data-modal-bg="1">
      <div class="modal-panel" role="dialog" aria-modal="true" aria-labelledby="m-title">
        <h3 id="m-title">Đóng cuộc bầu cử ngay?</h3>
        <p class="card-desc">Cuộc bầu cử <strong>${esc(e.name)}</strong> hiện có <strong>${e.count || 0} phiếu</strong>. Sau khi đóng, cử tri sẽ không thể bỏ phiếu nữa và kết quả sẽ được chốt lên chuỗi khối.</p>
        <div class="row">
          <button class="btn btn-secondary" data-act="modal_close" type="button">Hủy</button>
          <button class="btn btn-primary" data-act="close_e_confirm" type="button">Đóng &amp; xem kết quả</button>
        </div>
      </div>
    </div>`;
  }

  if (type === 'confirm_close_s') {
    return `<div class="modal-backdrop" data-modal-bg="1">
      <div class="modal-panel" role="dialog" aria-modal="true" aria-labelledby="m-title">
        <h3 id="m-title">Đóng cuộc bầu cử và chốt kết quả?</h3>
        <p class="card-desc">Sau khi đóng, bạn không thể tải thêm ảnh phiếu hoặc sửa kết quả xác minh nữa.</p>
        <div class="row">
          <button class="btn btn-secondary" data-act="modal_close" type="button">Hủy</button>
          <button class="btn btn-primary" data-act="sclose_confirm" type="button">Đóng &amp; chốt kết quả</button>
        </div>
      </div>
    </div>`;
  }

  if (type === 'confirm_delete') {
    const e = payload;
    return `<div class="modal-backdrop" data-modal-bg="1">
      <div class="modal-panel" role="dialog" aria-modal="true" aria-labelledby="m-title">
        <h3 id="m-title">${e.empty ? 'Xóa cuộc bầu cử chưa cấu hình?' : 'Xóa vĩnh viễn cuộc bầu cử?'}</h3>
        <p class="card-desc">${e.empty
          ? `Cuộc bầu cử <strong>"${esc(e.name)}"</strong> chưa có dữ liệu mẫu phiếu hay phiếu bầu nào. Bạn có chắc muốn xóa cuộc bầu cử này không?`
          : `Toàn bộ phiếu, ảnh và chuỗi blockchain của <strong>"${esc(e.name)}"</strong> sẽ bị xóa vĩnh viễn và không thể khôi phục.`}</p>
        ${e.empty ? '' : '<div class="alert warn">Nếu cần lưu bằng chứng kiểm toán, hãy bấm Hủy, mở Kết quả để tải chuỗi (JSON) và lô Merkle trước.</div>'}
        <div class="row">
          <button class="btn btn-secondary" data-act="modal_close" type="button">Hủy</button>
          <button class="btn btn-primary" data-act="delete_confirm" type="button">${e.empty ? 'Xóa cuộc bầu cử' : 'Xóa vĩnh viễn'}</button>
        </div>
      </div>
    </div>`;
  }

  if (type === 'leave_empty_scan') {
    const p = payload;
    return `<div class="modal-backdrop" data-modal-bg="1">
      <div class="modal-panel" role="dialog" aria-modal="true" aria-labelledby="m-title">
        <h3 id="m-title">Xóa cuộc bầu cử chưa có dữ liệu?</h3>
        <p class="card-desc">Cuộc bầu cử <strong>"${esc(p.name)}"</strong> chưa được cấu hình mẫu phiếu trống và chưa có dữ liệu gì. Bạn có muốn xóa cuộc bầu cử này trước khi thoát ra không?</p>
        <div class="row" style="flex-wrap:wrap;gap:8px;justify-content:flex-end;">
          <button class="btn btn-ghost" data-act="modal_close" type="button">Ở lại</button>
          <button class="btn btn-secondary" data-act="leave_empty_keep" type="button">Giữ lại &amp; thoát</button>
          <button class="btn btn-primary" data-act="leave_empty_delete" type="button">${ICON.trash}<span>Xóa &amp; thoát</span></button>
        </div>
      </div>
    </div>`;
  }

  if (type === 'qr_handoff') {
    const q = S.qrAuth && S.qrAuth.direction === 'to_mobile' ? S.qrAuth : null;
    const url = q && window.KND_LINK ? window.KND_LINK.NetworkBase.buildUrl({ handoff: q.id, s: q.secret }) : '';
    return `<div class="modal-backdrop" data-modal-bg="1">
      <div class="modal-panel" role="dialog" aria-modal="true" aria-labelledby="m-title">
        <h3 id="m-title">Mở tài khoản trên điện thoại</h3>
        ${q && q.status === 'claimed'
          ? `<div class="alert ok">Điện thoại <strong>${esc(q.deviceLabel || '')}</strong> đã nhận phiên đăng nhập thành công!</div>`
          : q
            ? `<div class="stack" style="align-items:center;text-align:center;">
                 ${qrSvgHTML(url, 200)}
                 ${q.shortCode ? `<div class="code-showcase" style="width:100%;padding:12px 16px;">
                   <span class="code-showcase-label">Hoặc nhập mã nhanh 6 ký tự trên điện thoại</span>
                   <span class="code-showcase-val" style="font-size:26px;margin-top:4px;">${esc(q.shortCode)}</span>
                 </div>` : ''}
                 <p class="card-desc">Trên điện thoại, mở <b>Đăng nhập → tab Quét QR</b> và bấm <b>Quét mã QR trên máy tính</b> (hoặc nhập mã 6 ký tự ở trên) để vào ngay tài khoản <strong>${esc(S.user.name)}</strong>. Hiệu lực 90 giây, dùng 1 lần.</p>
                 <div style="width:100%;text-align:left;">${networkPickerHTML()}</div>
               </div>`
            : '<p class="card-desc">Đang tạo mã QR chuyển phiên…</p>'}
        <div class="row">
          <button class="btn btn-secondary" data-act="handoff_close" type="button">Đóng</button>
          <button class="btn btn-primary" data-act="open_handoff_qr" type="button">${ICON.refresh}<span>Tạo mã mới</span></button>
        </div>
      </div>
    </div>`;
  }

  if (type === 'invalid_detail') {
    const m = payload;
    const filtered = getFilteredInvalidList();
    const curIdx = filtered.findIndex((x) => x.id === m.id);
    const total = filtered.length;
    const hasPrev = curIdx > 0;
    const hasNext = curIdx >= 0 && curIdx < total - 1;
    const names = m.readOnly
      ? ((S.res && S.res.counts) ? S.res.counts.map((x) => x.name) : [])
      : ((S.sc && S.sc.names) || []);
    const maxSel = (S.sc && S.sc.max) || 1;
    const labelKeys = ['valid', 'blank', 'erased', 'wrong_mark', 'multi_mark'];
    const overMax = !m.readOnly && m.label === 'valid' && m.marked.length > maxSel;
    const saveLabel = m.saving
      ? 'Đang lưu…'
      : (hasNext || (m.label === 'valid' && total > 1) ? 'Lưu & phiếu tiếp theo' : 'Lưu quyết định');

    return `<div class="modal-backdrop" data-modal-bg="1">
      <div class="modal-panel modal-wide" role="dialog" aria-modal="true" aria-labelledby="m-title">
        <div class="inv-modal-header">
          <div class="inv-modal-title-group">
            <h3 id="m-title" style="word-break:break-word;">${esc(m.fname)}</h3>
            ${total ? `<span class="badge badge-neutral">${curIdx >= 0 ? curIdx + 1 : 1} / ${total}</span>` : ''}
            ${m.by
              ? `<span class="badge badge-ok">${ICON.check}Đã duyệt · ${esc(m.by)}</span>`
              : '<span class="badge badge-neutral">Phân loại tự động</span>'}
          </div>
          <div class="inv-modal-nav">
            <button class="btn btn-secondary btn-sm" data-act="inv_prev" ${hasPrev ? '' : 'disabled'} type="button">← Trước</button>
            <button class="btn btn-secondary btn-sm" data-act="inv_next" ${hasNext ? '' : 'disabled'} type="button">Tiếp →</button>
            <button class="icon-btn" data-act="modal_close" type="button" aria-label="Đóng" title="Đóng (Esc)">✕</button>
          </div>
        </div>

        <div class="inv-modal-grid">
          <div class="inv-img-col">
            <div class="inv-img-toolbar">
              <span>${m.zoomed ? 'Đang phóng to — kéo để soi chi tiết, bấm ảnh để thu nhỏ' : 'Bấm vào ảnh để phóng to soi dấu đánh dấu'}</span>
              <button class="btn btn-ghost btn-sm" data-act="inv_zoom" type="button">${m.zoomed ? 'Thu nhỏ' : 'Phóng to'}</button>
            </div>
            <div class="inv-img-stage ${m.zoomed ? 'zoomed' : ''}" data-act="inv_zoom" title="${m.zoomed ? 'Bấm để thu nhỏ' : 'Bấm để phóng to'}">
              ${m.loading
                ? '<div class="empty-state" style="padding:48px 16px;">Đang tải ảnh phiếu gốc…</div>'
                : (m.img
                    ? `<img src="${m.img}" alt="Ảnh phiếu ${esc(m.fname)}">`
                    : '<div class="empty-state" style="padding:48px 16px;">Không tải được ảnh phiếu gốc.</div>')}
            </div>
          </div>

          <div class="inv-form-col">
            <div class="inv-reason-box">
              <div class="row" style="gap:8px;">
                <strong>Phân loại hiện tại: ${esc(LABELS[m.origLabel] || m.origLabel)}</strong>
                <span class="badge badge-neutral">${m.engine === 'models' ? 'Mô hình AI' : 'Bộ luật OpenCV'}</span>
              </div>
              <div>${esc(m.why)}</div>
              ${m.reasons && m.reasons.length ? `<div style="font-size:12px;color:var(--ink-muted);">Chi tiết hệ thống: ${esc(m.reasons.join('; '))}</div>` : ''}
            </div>

            ${m.readOnly
              ? `<div class="alert">
                   Cuộc bầu cử đã đóng và chốt kết quả lên chuỗi khối. Bạn đang xem ảnh ở <strong>chế độ chỉ xem</strong> để đối chiếu, không thể chỉnh sửa nhãn.
                 </div>
                 ${m.aiMarked && m.aiMarked.length && names.length ? `
                   <div class="field">
                     <span class="field-label">Các ô hệ thống từng ghi nhận dấu</span>
                     <div class="field-hint">${m.aiMarked.map((i) => esc(names[i] || `Ô ${i + 1}`)).join(', ')}</div>
                   </div>
                 ` : ''}`
              : `<div class="field">
                   <span class="field-label">Đánh dấu lại phân loại phiếu</span>
                   <div class="inv-label-grid">
                     ${labelKeys.map((k) => `
                       <button class="inv-label-btn ${k === 'valid' ? 'span-full' : ''} ${m.label === k ? 'active' : ''}" data-inv-lbl="${k}" type="button">
                         <span>${esc(LABELS[k])}</span>
                         <span class="badge ${m.label === k ? 'badge-brand' : 'badge-neutral'}">${m.label === k ? 'Đang chọn' : 'Chọn'}</span>
                       </button>
                     `).join('')}
                   </div>
                 </div>

                 ${m.label === 'valid' ? `
                   <div class="field">
                     <div class="row" style="gap:8px;">
                       <span class="field-label">Chọn ứng cử viên trên phiếu (tối đa ${maxSel})</span>
                       <span class="badge ${overMax ? 'badge-warn' : (m.marked.length ? 'badge-ok' : 'badge-neutral')}">Đã chọn ${m.marked.length}/${maxSel}</span>
                     </div>
                     ${m.aiMarked && m.aiMarked.length ? '<p class="field-hint">Các ô hệ thống phát hiện được đã được tích sẵn — hãy kiểm tra lại theo ảnh bên trái.</p>' : ''}
                     <div class="inv-cand-list">
                       ${names.map((n, i) => {
                         const checked = m.marked.includes(i);
                         return `<button class="inv-cand-btn ${checked ? 'active' : ''}" data-inv-cand="${i}" type="button">
                           <span>${checked ? '☑' : '☐'}</span>
                           <span>${i + 1}. ${esc(n)}</span>
                         </button>`;
                       }).join('')}
                     </div>
                   </div>
                 ` : ''}

                 ${m.err ? `<p class="error-msg" id="inv-err">${esc(m.err)}</p>` : ''}`}

            <div class="inv-modal-footer">
              <button class="btn btn-secondary" data-act="modal_close" type="button">Đóng</button>
              ${!m.readOnly ? `<button class="btn btn-primary" data-act="inv_save" ${m.saving ? 'disabled' : ''} type="button">${saveLabel}</button>` : ''}
            </div>
          </div>
        </div>
      </div>
    </div>`;
  }

  return '';
}

// ---------- Router & Renderer ----------
const SCREENS = {
  landing: renderLanding,
  login: renderLogin,
  register: renderRegister,
  nfc: renderNfc,
  home: renderHome,
  list: renderList,
  join: renderJoin,
  wallet: renderWallet,
  notif: renderNotif,
  me: renderProfile,
  create: renderCreate,
  cevote: renderCreateElectronic,
  created: renderCreated,
  manage_e: renderManageElectronic,
  projector: renderProjector,
  vote: renderVote,
  done: renderVoteDone,
  scanm: renderScanManage,
  review: renderReview,
  remote_scan: renderRemoteScan,
  qr_confirm: renderQrConfirm,
  qr_scanner: renderQrScannerScreen,
  results: renderResults
};

function isLeavingEmptyScan(nextScreen) {
  return Boolean(
    S.screen === 'scanm'
    && S.scid
    && S.sc
    && !S.sc.configured
    && nextScreen
    && nextScreen !== 'scanm'
  );
}

function closeModal() {
  if (S.modal && S.modal.type === 'qr_handoff') stopQrAuthWS();
  if (S.modal && S.modal.type === 'invalid_detail' && S.modal.payload && S.modal.payload.img) {
    try { URL.revokeObjectURL(S.modal.payload.img); } catch (_) {}
  }
  S.modal = null;
}

function go(screen) {
  const authedScreens = new Set(['home', 'list', 'join', 'wallet', 'notif', 'me', 'create', 'cevote', 'created', 'manage_e', 'projector', 'vote', 'done', 'scanm', 'review', 'results']);
  if (authedScreens.has(screen) && !S.authed) {
    S.pendingIntent = screen;
    S.screen = 'login';
  } else {
    S.screen = screen;
  }
  // Dọn các kết nối WebSocket / Camera không còn thuộc màn hình mới
  if (!['manage_e', 'projector', 'scanm'].includes(S.screen)) stopElectionWS();
  if (S.screen !== 'login') stopQrAuthWS();
  if (S.screen !== 'remote_scan') { stopRemoteWS(); stopCameraStream(); }
  if (S.screen !== 'qr_scanner') stopQrScannerStream();

  S.err = '';
  closeModal();
  render({ animateScreen: true });
  window.scrollTo(0, 0);

  if (S.screen === 'me' && S.authed) loadSessions();
  if (S.screen === 'login' && S.loginMode === 'qr') startDesktopQrLogin();
  if ((S.screen === 'manage_e' || S.screen === 'projector') && S.cur) startElectionRealtime(S.cur.id, 'e');
  if (S.screen === 'scanm' && S.scid && S.sc && S.sc.configured) {
    startElectionRealtime(S.scid, 's');
    loadScanPairingState(S.scid);
  } else if (S.screen === 'scanm') {
    stopElectionWS();
  }
  if (S.screen === 'remote_scan' && S.remote && !S.remote.revokedReason) {
    startRemoteRealtime();
    if (window.KND_LINK && window.KND_LINK.CameraHelper.canLiveCamera()) startRemoteCamera();
  }
  if (S.screen === 'qr_scanner') {
    startQrCameraScanner();
  }
}

// ---------- GSAP 3 Engine (matchMedia + ScrollTrigger + ScrollToPlugin + GPU Transforms Only) ----------
let _gsapMM = null;
let _gsapBooted = false;

function initGSAPOnce() {
  if (_gsapBooted || typeof window.gsap === 'undefined') return;
  const { gsap, ScrollTrigger, ScrollToPlugin } = window;
  const plugins = [];
  if (ScrollTrigger) plugins.push(ScrollTrigger);
  if (ScrollToPlugin) plugins.push(ScrollToPlugin);
  if (plugins.length) gsap.registerPlugin(...plugins);
  gsap.defaults({ duration: 0.42, ease: 'power3.out' });
  if (document.fonts && document.fonts.ready && ScrollTrigger) {
    document.fonts.ready.then(() => ScrollTrigger.refresh());
  }
  _gsapBooted = true;
}

function cleanupMotion() {
  if (_gsapMM) {
    try { _gsapMM.revert(); } catch (_) {}
    _gsapMM = null;
  }
}

function animateModalOnly() {
  if (typeof window.gsap === 'undefined') return;
  initGSAPOnce();
  const { gsap } = window;
  const mm = gsap.matchMedia();
  mm.add('(prefers-reduced-motion: no-preference)', () => {
    const backdrop = document.querySelector('.modal-backdrop');
    const panel = document.querySelector('.modal-panel');
    if (!backdrop || !panel) return;
    const tl = gsap.timeline({ defaults: { ease: 'power3.out' } });
    tl.from(backdrop, { autoAlpha: 0, duration: 0.16, clearProps: 'opacity,visibility' })
      .from(panel, { autoAlpha: 0, y: 10, scale: 0.98, duration: 0.2, clearProps: 'transform,opacity,visibility' }, 0);
  });
}

function animatePreviewSwitch() {
  if (typeof window.gsap === 'undefined') return;
  initGSAPOnce();
  const { gsap } = window;
  const body = document.querySelector('.preview-body');
  if (!body) return;
  const mm = gsap.matchMedia();
  mm.add('(prefers-reduced-motion: no-preference)', () => {
    gsap.from(body.children, {
      autoAlpha: 0,
      y: 8,
      duration: 0.32,
      stagger: 0.04,
      ease: 'power3.out',
      clearProps: 'transform,opacity,visibility'
    });
    gsap.utils.toArray('[data-count]', body).forEach((el) => {
      const target = Number(el.dataset.count) || 0;
      const counter = { val: 0 };
      gsap.to(counter, {
        val: target,
        duration: 0.6,
        ease: 'power3.out',
        onUpdate: () => { el.textContent = Math.round(counter.val); }
      });
    });
    // Compositor-only bar fill via scaleX (never animate layout width)
    gsap.utils.toArray('.bar-fill', body).forEach((bar) => {
      gsap.from(bar, { scaleX: 0, duration: 0.52, ease: 'power3.out', clearProps: 'transform' });
    });
  }, body);
}

function runScreenMotion(screen) {
  if (typeof window.gsap === 'undefined') return;
  initGSAPOnce();
  cleanupMotion();

  const { gsap, ScrollTrigger } = window;
  const root = document.getElementById('app');
  if (!root) return;

  _gsapMM = gsap.matchMedia();
  _gsapMM.add(
    {
      isDesktop: '(min-width: 961px)',
      reduceMotion: '(prefers-reduced-motion: reduce)'
    },
    (context) => {
      const { reduceMotion } = context.conditions;
      if (reduceMotion) return;

      if (screen === 'landing') {
        if (ScrollTrigger) {
          const nav = document.querySelector('.lp-nav');
          if (nav) {
            ScrollTrigger.create({
              start: 'top -24',
              onEnter: () => nav.classList.add('scrolled'),
              onLeaveBack: () => nav.classList.remove('scrolled')
            });
          }
        }

        // Restrained single entrance timeline (8–12px rise, one ease curve)
        const heroTl = gsap.timeline({ defaults: { ease: 'power3.out' } });
        heroTl
          .addLabel('copy', 0)
          .from('.lp-hero h1', { autoAlpha: 0, y: 12, duration: 0.44, clearProps: 'transform,opacity,visibility' }, 'copy')
          .from('.lp-hero-lead', { autoAlpha: 0, y: 10, duration: 0.4, clearProps: 'transform,opacity,visibility' }, 'copy+=0.08')
          .from('.lp-hero-cta .btn', { autoAlpha: 0, y: 8, duration: 0.36, stagger: 0.05, clearProps: 'transform,opacity,visibility' }, 'copy+=0.14')
          .from('.lp-quick-join', { autoAlpha: 0, y: 8, duration: 0.36, clearProps: 'transform,opacity,visibility' }, 'copy+=0.2')
          .addLabel('preview', 0.1)
          .from('.preview-card', { autoAlpha: 0, y: 12, duration: 0.48, clearProps: 'transform,opacity,visibility' }, 'preview');

        // ScrollTriggers created in strict top-to-bottom DOM order
        if (ScrollTrigger) {
          const sections = [
            ['#tinh-nang', '.section-head, .spec-col'],
            ['#doi-tuong', '.section-head, .ledger-row'],
            ['#quy-trinh', '.section-head, .process-step'],
            ['#bao-mat', '.section-head, .assurance-row'],
            ['.lp-closing', '.lp-closing-inner > *']
          ];
          sections.forEach(([secSel, itemSel]) => {
            const sec = document.querySelector(secSel);
            if (!sec) return;
            const targets = gsap.utils.toArray(itemSel, sec);
            if (!targets.length) return;
            gsap.from(targets, {
              autoAlpha: 0,
              y: 12,
              duration: 0.42,
              stagger: 0.05,
              ease: 'power3.out',
              clearProps: 'transform,opacity,visibility',
              scrollTrigger: { trigger: sec, start: 'top 86%', once: true }
            });
          });
        }
        return;
      }

      if (screen === 'login' || screen === 'register' || screen === 'nfc') {
        gsap.from('.auth-card', {
          autoAlpha: 0,
          y: 10,
          duration: 0.34,
          ease: 'power3.out',
          clearProps: 'transform,opacity,visibility'
        });
        return;
      }

      // Workspace screens: subtle staggered fade/rise + GPU scaleX bars
      const panels = gsap.utils.toArray('.ws-content > *', root);
      if (panels.length) {
        gsap.from(panels, {
          autoAlpha: 0,
          y: 10,
          duration: 0.34,
          stagger: 0.045,
          ease: 'power3.out',
          clearProps: 'transform,opacity,visibility'
        });
      }

      const okIcon = root.querySelector('.success-icon');
      if (okIcon) {
        gsap.from(okIcon, {
          autoAlpha: 0,
          scale: 0.92,
          duration: 0.34,
          ease: 'power3.out',
          clearProps: 'transform,opacity,visibility'
        });
      }

      gsap.utils.toArray('.ws-content .bar-fill', root).forEach((bar) => {
        if ((bar.style.width || '0%') !== '0%') {
          gsap.from(bar, { scaleX: 0, duration: 0.5, ease: 'power3.out', clearProps: 'transform' });
        }
      });
    },
    root
  );
}

function isEditingField() {
  if (S.modal && S.modal.type === 'invalid_detail') return true;
  const ae = document.activeElement;
  if (!ae) return false;
  const tag = ae.tagName;
  return tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || ae.isContentEditable;
}

function render(opts = {}) {
  if (opts.animateScreen) cleanupMotion();
  const fn = SCREENS[S.screen] || renderLanding;
  $('#app').innerHTML = fn() + renderModal();
  bindDynamicForms();
  if (opts.animateScreen) {
    runScreenMotion(S.screen);
  } else if (opts.animatePreview) {
    animatePreviewSwitch();
  } else if (opts.animateModal) {
    animateModalOnly();
  }
}

function setErr(msg) {
  S.err = msg;
  const el = $('#err');
  if (el) el.textContent = msg;
  else if (msg) toast(msg);
}

function curChainId() {
  return S.screen === 'results' ? (S.cur && S.cur.id) : S.scid;
}

// ---------- Business Actions ----------
async function openElectionForVote(id) {
  const e = S.elections.find((x) => x.id === id);
  if (!e) return;
  if (e.status === 'closed') {
    await showResults(e.id);
    return;
  }
  if (e.type === 'e' && e.voted) {
    toast('Bạn đã bỏ phiếu cho cuộc bầu cử này.');
    return;
  }
  if (e.type === 'e' && e.status === 'soon') {
    toast('Cuộc bầu cử chưa tới thời gian mở.');
    return;
  }
  S.cur = e;
  S.pick = null;
  go('vote');
}

async function joinByCode(rawCode) {
  const code = String(rawCode || '').trim().toUpperCase();
  if (!code) {
    setErr('Vui lòng nhập mã cuộc bầu cử.');
    return;
  }
  try {
    const el = await api('/elections/join', { method: 'POST', body: { code } });
    S.pendingCode = '';
    if (!S.elections.find((x) => x.id === el.id)) {
      S.elections.unshift(el);
    }
    await openElectionForVote(el.id);
  } catch (err) {
    setErr(err.message);
  }
}

async function openScan(id) {
  try {
    S.scid = id;
    S.closeAsk = false;
    S.upStatus = '';
    S.tplFileName = '';
    S.scanDraft = { names: '', max: '1' };
    S.invalidOpen = false;
    S.invalidFilter = 'all';
    S.sc = await api(`/elections/${id}/scan`);
    go('scanm');
  } catch (err) {
    toast(err.message);
  }
}

async function showResults(id) {
  try {
    S.elections = await api('/elections');
    const e = S.elections.find((x) => x.id === id);
    if (e && e.type === 's' && e.mine && e.status !== 'closed') {
      await openScan(id);
      return;
    }
    const r = await api(`/elections/${id}/results`);
    S.res = r;
    S.cur = e;
    S.verifyMsg = '';
    S.verifyOk = null;
    S.invalidOpen = false;
    S.invalidFilter = 'all';
    go('results');
  } catch (err) {
    toast(err.message);
  }
}

async function createScanElection() {
  const D = S.draft;
  try {
    const el = await api('/elections', {
      method: 'POST',
      body: { name: D.name, type: 's', start: D.from, end: D.to, desc: D.desc, cands: [] }
    });
    S.elections.unshift(el);
    await openScan(el.id);
  } catch (err) {
    setErr(err.message);
  }
}

async function uploadBallotFiles(fileList) {
  const files = [...fileList].filter((f) => /^image\/(jpeg|png)$/.test(f.type) || /\.zip$/i.test(f.name));
  if (!files.length) {
    toast('Chỉ hỗ trợ ảnh JPG, PNG hoặc tệp ZIP.');
    return;
  }
  let ok = 0, dup = 0, bad = 0, lastMsg = '';
  for (let i = 0; i < files.length; i++) {
    const f = files[i];
    S.upStatus = `Đang tải lên và xử lý tệp ${i + 1}/${files.length}: ${f.name}… (ZIP lớn có thể mất vài phút)`;
    const st = $('#upst');
    if (st) st.textContent = S.upStatus;

    if (!f.size) {
      bad++;
      lastMsg = `Tệp "${f.name}" có kích thước 0 byte.`;
      continue;
    }
    try {
      const rs = await fetch(`/api/elections/${S.scid}/scan/upload?name=${encodeURIComponent(f.name)}`, {
        method: 'POST',
        headers: {
          Authorization: 'Bearer ' + TOKEN,
          'Content-Type': 'application/octet-stream'
        },
        body: f
      });
      const j = await rs.json().catch(() => null);
      if (!rs.ok) {
        throw new Error(j && typeof j.detail === 'string' ? j.detail : `Lỗi máy chủ (${rs.status})`);
      }
      ok += j.ok;
      dup += j.dup;
      bad += j.errors.length;
      if (j.errors.length) lastMsg = `${j.errors[0].name}: ${j.errors[0].message}`;
    } catch (err) {
      bad++;
      lastMsg = err.message;
    }
  }
  S.upStatus = '';
  S.sc = await api(`/elections/${S.scid}/scan`);
  render();
  toast(
    `Đã xử lý ${ok} ảnh`
    + (dup ? `, bỏ ${dup} ảnh trùng` : '')
    + (bad ? `, ${bad} lỗi (${lastMsg})` : '')
  );
}

async function openReview(bid) {
  const p = S.sc.pending.find((x) => x.id === bid);
  if (!p) return;
  S.rv = { id: bid, label: p.label, marked: p.marked.slice(), img: '', n: p.fname };
  try {
    const r = await fetch(`/api/scan/ballots/${bid}/image`, {
      headers: { Authorization: 'Bearer ' + TOKEN }
    });
    if (r.ok) S.rv.img = URL.createObjectURL(await r.blob());
  } catch (_) {}
  go('review');
}

async function openInvalidDetail(bid, opts = {}) {
  const src = getInvalidSourceList();
  const p = src.find((x) => x.id === bid);
  if (!p) return;
  const readOnly = opts.readOnly !== undefined ? Boolean(opts.readOnly) : (S.screen === 'results');
  const sy = window.scrollY;
  S.invalidOpen = true;
  const prevImg = S.modal && S.modal.type === 'invalid_detail' && S.modal.payload ? S.modal.payload.img : '';
  if (prevImg) {
    try { URL.revokeObjectURL(prevImg); } catch (_) {}
  }
  const aiMarked = Array.isArray(p.marked) ? p.marked.slice() : [];
  const wasOpen = Boolean(S.modal && S.modal.type === 'invalid_detail');
  S.modal = {
    type: 'invalid_detail',
    payload: {
      id: p.id,
      fname: p.fname,
      label: p.label === 'unverified' ? (p.ai_label || 'wrong_mark') : p.label,
      origLabel: p.label,
      marked: [],
      aiMarked,
      why: p.why || '',
      reasons: Array.isArray(p.reasons) ? p.reasons : [],
      engine: p.engine || 'rules',
      by: p.by || '',
      img: '',
      loading: true,
      zoomed: false,
      readOnly,
      saving: false,
      err: ''
    }
  };
  render(wasOpen ? {} : { animateModal: true });
  window.scrollTo(0, sy);

  try {
    const r = await fetch(`/api/scan/ballots/${bid}/image`, {
      headers: { Authorization: 'Bearer ' + TOKEN }
    });
    if (!S.modal || S.modal.type !== 'invalid_detail' || S.modal.payload.id !== bid) return;
    if (r.ok) {
      S.modal.payload.img = URL.createObjectURL(await r.blob());
    }
  } catch (_) {}
  if (S.modal && S.modal.type === 'invalid_detail' && S.modal.payload.id === bid) {
    S.modal.payload.loading = false;
    const sy2 = window.scrollY;
    render();
    window.scrollTo(0, sy2);
  }
}

async function stepInvalidDetail(delta) {
  if (!S.modal || S.modal.type !== 'invalid_detail') return;
  const filtered = getFilteredInvalidList();
  const idx = filtered.findIndex((x) => x.id === S.modal.payload.id);
  const next = filtered[idx + delta];
  if (next) await openInvalidDetail(next.id, { readOnly: S.modal.payload.readOnly });
}

async function saveInvalidDetail() {
  if (!S.modal || S.modal.type !== 'invalid_detail') return;
  const m = S.modal.payload;
  if (m.readOnly || m.saving) return;
  const maxSel = (S.sc && S.sc.max) || 1;
  if (m.label === 'valid') {
    if (!m.marked.length) {
      m.err = 'Vui lòng chọn ít nhất một ứng cử viên cho phiếu hợp lệ.';
      render();
      return;
    }
    if (m.marked.length > maxSel) {
      m.err = `Phiếu hợp lệ chỉ được chọn tối đa ${maxSel} ứng cử viên.`;
      render();
      return;
    }
  }

  const prevList = getFilteredInvalidList();
  const curIdx = prevList.findIndex((x) => x.id === m.id);
  const sy = window.scrollY;
  m.saving = true;
  m.err = '';
  render();
  window.scrollTo(0, sy);

  try {
    await api(`/scan/ballots/${m.id}/review`, {
      method: 'POST',
      body: { label: m.label, marked: m.label === 'valid' ? m.marked : [] }
    });
    S.sc = await api(`/elections/${S.scid}/scan`);
    const nextFiltered = getFilteredInvalidList(S.sc.invalid_list || []);
    let nextItem = null;
    if (m.label === 'valid') {
      nextItem = nextFiltered[curIdx] || nextFiltered[curIdx - 1] || null;
      if (!nextItem && (S.sc.invalid_list || []).length && S.invalidFilter !== 'all') {
        S.invalidFilter = 'all';
      }
    } else {
      const newIdx = nextFiltered.findIndex((x) => x.id === m.id);
      if (newIdx >= 0 && newIdx < nextFiltered.length - 1) {
        nextItem = nextFiltered[newIdx + 1];
      } else if (newIdx < 0 && curIdx >= 0) {
        nextItem = nextFiltered[curIdx] || nextFiltered[curIdx - 1] || null;
      }
    }

    const msg = m.label === 'valid'
      ? `Đã chuyển "${m.fname}" thành Hợp lệ và cập nhật xếp hạng.`
      : `Đã lưu phân loại "${LABELS[m.label] || m.label}" cho "${m.fname}".`;

    if (nextItem) {
      toast(msg);
      await openInvalidDetail(nextItem.id, { readOnly: false });
    } else {
      closeModal();
      render();
      window.scrollTo(0, sy);
      toast(msg);
    }
  } catch (err) {
    if (S.modal && S.modal.type === 'invalid_detail' && S.modal.payload.id === m.id) {
      m.saving = false;
      m.err = err.message;
      render();
      window.scrollTo(0, sy);
    }
  }
}

async function loadChain(deep) {
  const id = curChainId();
  if (!id) return;
  try {
    const k = await api(`/elections/${id}/chain${deep ? '?deep=1' : ''}`);
    k.id = id;
    S.chain = k;
    render();
  } catch (err) {
    toast(err.message);
  }
}

async function downloadFile(path, filename) {
  try {
    const r = await fetch(API + path, {
      headers: { Authorization: 'Bearer ' + TOKEN }
    });
    if (!r.ok) {
      const j = await r.json().catch(() => null);
      throw new Error(j && typeof j.detail === 'string' ? j.detail : `Lỗi (${r.status})`);
    }
    const url = URL.createObjectURL(await r.blob());
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 3000);
  } catch (err) {
    toast(err.message);
  }
}

async function copyText(text, okMsg) {
  try {
    await navigator.clipboard.writeText(text);
    toast(okMsg);
  } catch (_) {
    toast('Không tự sao chép được. Vui lòng bôi đen và chép thủ công.');
  }
}

async function afterAuthSuccess() {
  await loadWorkspace();
  if (S.pendingDeepLink) {
    const dl = S.pendingDeepLink;
    S.pendingDeepLink = null;
    await handleDeepLink(dl);
    return;
  }
  if (S.pendingCode) {
    const code = S.pendingCode;
    S.pendingCode = '';
    go('join');
    await joinByCode(code);
    return;
  }
  if (S.pendingIntent && S.pendingIntent !== 'login' && S.pendingIntent !== 'register') {
    const next = S.pendingIntent;
    S.pendingIntent = '';
    if (next === 'create') S.draft = freshDraft();
    go(next);
    return;
  }
  go('home');
}

// ---------- Mobile <-> Desktop Linking Actions ----------
function startElectionRealtime(eid, kind) {
  stopElectionWS();
  if (!TOKEN || !window.KND_LINK) return;
  _electionWS = new window.KND_LINK.RealtimeClient(
    () => `/ws/election/${encodeURIComponent(eid)}?token=${encodeURIComponent(TOKEN)}`,
    async (msg) => {
      if (msg.event === 'connected') {
        if (typeof msg.count === 'number' && S.cur && S.cur.id === eid) {
          S.cur.count = msg.count;
          const cntEl = $('#live-vote-count');
          if (cntEl) cntEl.textContent = String(msg.count);
        }
        if (Array.isArray(msg.devices) && S.scanPairing && S.scanPairing.electionId === eid) {
          S.scanPairing.devices = msg.devices;
          if (S.screen === 'scanm' && S.sc && S.sc.configured && !isEditingField()) render();
        }
      } else if (msg.event === 'vote_count' && msg.election_id === eid) {
        const el = S.elections.find((x) => x.id === eid);
        if (el) el.count = msg.count;
        if (S.cur && S.cur.id === eid) S.cur.count = msg.count;
        const cntEl = $('#live-vote-count');
        if (cntEl) cntEl.textContent = String(msg.count);
      } else if (msg.event === 'scan_device_update' && msg.election_id === eid) {
        if (!S.scanPairing || S.scanPairing.electionId !== eid) {
          S.scanPairing = { electionId: eid, token: null, expiresTs: 0, devices: msg.devices || [] };
        } else {
          S.scanPairing.devices = msg.devices || [];
        }
        if (S.screen === 'scanm' && S.sc && S.sc.configured && !isEditingField()) render();
      } else if ((msg.event === 'scan_ballot_ingested' || msg.event === 'scan_ballot_reviewed') && msg.election_id === eid) {
        if (S.screen === 'scanm' && S.scid === eid && S.sc && S.sc.configured) {
          try {
            S.sc = await api(`/elections/${eid}/scan`);
            if (!isEditingField()) render();
            if (msg.event === 'scan_ballot_ingested' && msg.device_label) {
              toast(`${msg.device_label}: ${msg.pending ? 'phiếu chờ xác minh' : (msg.label_vi || 'đã nhận phiếu mới')}`);
            }
          } catch (_) {}
        }
      } else if (msg.event === 'election_closed' && msg.election_id === eid) {
        toast('Cuộc bầu cử đã đóng và chốt gốc Merkle.');
        if (S.screen === 'projector' || S.screen === 'manage_e') {
          await showResults(eid);
        }
      }
    },
    (st) => {
      S.wsStatus = st;
      document.querySelectorAll('.live-pill').forEach((p) => {
        p.classList.toggle('offline', st !== 'open');
      });
    }
  );
  // Fallback polling nhẹ khi WS bị gián đoạn
  _electionPollTimer = setInterval(async () => {
    if (S.wsStatus === 'open') return;
    try {
      if (kind === 'e' && (S.screen === 'manage_e' || S.screen === 'projector')) {
        const list = await api('/elections');
        S.elections = list;
        const fresh = list.find((x) => x.id === eid);
        if (fresh && S.cur && S.cur.id === eid) {
          S.cur = fresh;
          const cntEl = $('#live-vote-count');
          if (cntEl) cntEl.textContent = String(fresh.count || 0);
        }
      } else if (kind === 's' && S.screen === 'scanm' && S.scid === eid) {
        if (!S.sc || !S.sc.configured) return;
        const prevSc = JSON.stringify(S.sc);
        const prevPair = JSON.stringify(S.scanPairing);
        S.sc = await api(`/elections/${eid}/scan`);
        await loadScanPairingState(eid, true);
        const changed = JSON.stringify(S.sc) !== prevSc || JSON.stringify(S.scanPairing) !== prevPair;
        if (changed && !isEditingField()) render();
      }
    } catch (_) {}
  }, 5000);
}

async function loadScanPairingState(eid, silent = false) {
  try {
    const r = await api(`/elections/${eid}/scan/devices`);
    S.scanPairing = {
      electionId: eid,
      token: r.pairing_token,
      expiresTs: r.expires_ts,
      devices: r.devices || []
    };
    if (!silent && S.screen === 'scanm' && S.sc && S.sc.configured && !isEditingField()) render();
  } catch (_) {}
}

async function openOrRegenScanPairing(eid, forceNew = false) {
  try {
    if (window.KND_LINK) await window.KND_LINK.NetworkBase.load();
    const r = await api(`/elections/${eid}/scan/pairing?force_new=${forceNew ? 1 : 0}`, { method: 'POST' });
    S.scanPairing = {
      electionId: eid,
      token: r.pairing_token,
      expiresTs: r.expires_ts,
      devices: r.devices || []
    };
    render();
    toast(forceNew ? 'Đã tạo mã QR ghép nối mới.' : 'Đã mở mã QR liên kết điện thoại.');
  } catch (err) {
    toast(err.message);
  }
}

async function revokeScanPairing(eid) {
  try {
    const r = await api(`/elections/${eid}/scan/pairing`, { method: 'DELETE' });
    S.scanPairing = { electionId: eid, token: null, expiresTs: 0, devices: [] };
    render();
    toast(`Đã thu hồi mã QR${r.disconnected ? ` và ngắt ${r.disconnected} điện thoại` : ''}.`);
  } catch (err) {
    toast(err.message);
  }
}

async function kickScanDevice(eid, did) {
  try {
    await api(`/elections/${eid}/scan/devices/${encodeURIComponent(did)}`, { method: 'DELETE' });
    if (S.scanPairing && S.scanPairing.electionId === eid) {
      S.scanPairing.devices = (S.scanPairing.devices || []).filter((x) => x.id !== did);
    }
    render();
    toast('Đã ngắt kết nối thiết bị chụp phiếu.');
  } catch (err) {
    toast(err.message);
  }
}

async function joinRemoteScan(pairingToken) {
  S.remote = null;
  S.err = '';
  go('remote_scan');
  try {
    const r = await api('/scan/remote/join', {
      method: 'POST',
      body: { pairing_token: pairingToken, label: '' }
    });
    S.remote = {
      deviceId: r.device_id,
      deviceToken: r.device_token,
      label: r.label,
      electionId: r.election_id,
      electionName: r.election_name,
      max: r.max,
      candidates: r.candidates || [],
      templateRatio: r.template_ratio || 1.41,
      uploadedCount: 0,
      electionTotal: null,
      wsStatus: 'connecting',
      revokedReason: '',
      cameraActive: false,
      queue: [],
      uploading: false
    };
    if (window.KND_LINK) {
      window.KND_LINK.RemoteScanStore.set({
        deviceId: r.device_id,
        deviceToken: r.device_token,
        electionId: r.election_id
      });
    }
    render();
    startRemoteRealtime();
    if (window.KND_LINK && window.KND_LINK.CameraHelper.canLiveCamera()) {
      await startRemoteCamera();
    }
  } catch (err) {
    S.err = err.message;
    render();
  }
}

function startRemoteRealtime() {
  stopRemoteWS();
  if (!S.remote || !window.KND_LINK) return;
  const rm = S.remote;
  _remoteWS = new window.KND_LINK.RealtimeClient(
    () => `/ws/scan-device/${encodeURIComponent(rm.deviceId)}?token=${encodeURIComponent(rm.deviceToken)}`,
    (msg) => {
      if (!S.remote) return;
      if (msg.event === 'revoked') {
        S.remote.revokedReason = msg.reason || 'Máy tính đã ngắt kết nối thiết bị này.';
        stopCameraStream();
        stopRemoteWS();
        if (window.KND_LINK) window.KND_LINK.RemoteScanStore.clear();
        render();
      } else if (msg.event === 'election_closed') {
        S.remote.revokedReason = 'Cuộc bầu cử đã đóng và chốt kết quả.';
        stopCameraStream();
        stopRemoteWS();
        if (window.KND_LINK) window.KND_LINK.RemoteScanStore.clear();
        render();
      }
    },
    (st, code) => {
      if (!S.remote) return;
      S.remote.wsStatus = st;
      if (st === 'rejected') {
        S.remote.revokedReason = code === 4409
          ? 'Cuộc bầu cử đã đóng.'
          : 'Phiên chụp phiếu đã bị thu hồi hoặc hết hạn.';
        stopCameraStream();
        if (window.KND_LINK) window.KND_LINK.RemoteScanStore.clear();
        render();
        return;
      }
      document.querySelectorAll('.remote-header .live-pill').forEach((p) => {
        p.classList.toggle('offline', st !== 'open');
        const sp = p.querySelector('span:last-child');
        if (sp) sp.textContent = st === 'open' ? 'Đã liên kết' : 'Đang nối…';
      });
    }
  );
}

async function startRemoteCamera() {
  stopCameraStream();
  const vid = $('#remote-video');
  if (!vid || !navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) return;
  try {
    const stream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: { ideal: 'environment' }, width: { ideal: 1920 }, height: { ideal: 1080 } },
      audio: false
    });
    _cameraStream = stream;
    vid.srcObject = stream;
    if (S.remote) S.remote.cameraActive = true;
  } catch (err) {
    toast('Không mở được camera trực tiếp (' + err.message + '). Hãy dùng nút Thư viện hoặc kiểm tra quyền camera.');
  }
}

function enqueueRemoteBlob(blob, name) {
  if (!S.remote || S.remote.revokedReason) return;
  const item = {
    id: Date.now() + '_' + Math.random().toString(36).slice(2, 6),
    name,
    blob,
    state: 'sending',
    tag: 'Đang gửi',
    msg: 'Đang tải ảnh lên máy chủ & phân loại AI…'
  };
  S.remote.queue.unshift(item);
  render();
  if (S.remote.cameraActive && _cameraStream) {
    const vid = $('#remote-video');
    if (vid) vid.srcObject = _cameraStream;
  }
  drainRemoteQueue();
}

async function drainRemoteQueue() {
  const rm = S.remote;
  if (!rm || rm.uploading || rm.revokedReason) return;
  const next = [...rm.queue].reverse().find((x) => x.state === 'sending' && x.blob);
  if (!next) return;
  rm.uploading = true;
  try {
    const rs = await fetch(`/api/scan/remote/upload?name=${encodeURIComponent(next.name)}`, {
      method: 'POST',
      headers: {
        'X-Scan-Device-Token': rm.deviceToken,
        'Content-Type': 'application/octet-stream'
      },
      body: next.blob
    });
    const j = await rs.json().catch(() => null);
    if (!rs.ok) {
      if (rs.status === 401 || rs.status === 409) {
        rm.revokedReason = (j && j.detail) || 'Phiên chụp phiếu đã bị ngắt.';
        stopCameraStream();
        stopRemoteWS();
        if (window.KND_LINK) window.KND_LINK.RemoteScanStore.clear();
      }
      next.state = 'err';
      next.tag = 'Lỗi';
      next.msg = (j && j.detail) || `Lỗi gửi ảnh (${rs.status})`;
    } else if (j.duplicate) {
      next.state = 'warn';
      next.tag = 'Trùng lặp';
      next.msg = 'Ảnh phiếu này đã có trên máy tính (tự bỏ qua).';
    } else if (j.pending) {
      rm.uploadedCount = j.uploaded_count;
      rm.electionTotal = j.election_total;
      next.state = 'warn';
      next.tag = 'Chờ duyệt';
      next.msg = `AI gợi ý: ${j.label_vi || j.label} — đã chuyển vào hàng đợi duyệt trên máy tính.`;
    } else {
      rm.uploadedCount = j.uploaded_count;
      rm.electionTotal = j.election_total;
      next.state = j.label === 'valid' ? 'ok' : 'warn';
      next.tag = j.label_vi || j.label;
      next.msg = `Đã phân loại tự động và ghi sổ cái (độ tin cậy ${Math.round((j.conf || 0) * 100)}%).`;
    }
  } catch (_) {
    next.state = 'err';
    next.tag = 'Mất mạng';
    next.msg = 'Không kết nối được máy chủ. Kiểm tra Wi-Fi và chụp lại.';
  } finally {
    next.blob = null;
    rm.uploading = false;
    render();
    if (S.remote && !S.remote.revokedReason && _cameraStream) {
      const vid = $('#remote-video');
      if (vid) vid.srcObject = _cameraStream;
    }
    drainRemoteQueue();
  }
}

async function startDesktopQrLogin() {
  stopQrAuthWS();
  S.qrAuth = null;
  render();
  try {
    if (window.KND_LINK) await window.KND_LINK.NetworkBase.load();
    const r = await api('/auth/qr/create', { method: 'POST', body: { direction: 'to_desktop' } });
    S.qrAuth = { id: r.id, secret: r.secret, direction: 'to_desktop', expiresTs: r.expires_ts, status: 'pending' };
    render();

    const finishDesktopLogin = async (tok) => {
      stopQrAuthWS();
      S.qrAuth = null;
      setToken(tok);
      toast('Đã xác nhận đăng nhập từ điện thoại.');
      await afterAuthSuccess();
    };

    if (window.KND_LINK) {
      _qrAuthWS = new window.KND_LINK.RealtimeClient(
        () => `/ws/qr-auth/${encodeURIComponent(r.id)}?secret=${encodeURIComponent(r.secret)}`,
        async (msg) => {
          if (msg.event === 'approved' && msg.token) {
            await finishDesktopLogin(msg.token);
          } else if (msg.event === 'cancelled' || msg.event === 'expired') {
            if (S.qrAuth) S.qrAuth.status = 'expired';
            stopQrAuthWS();
            render();
          }
        },
        (st) => {
          S.wsStatus = st;
        }
      );
    }
    _qrAuthPollTimer = setInterval(async () => {
      if (!S.qrAuth || S.qrAuth.id !== r.id) { stopQrAuthWS(); return; }
      if (Date.now() / 1000 > S.qrAuth.expiresTs) {
        S.qrAuth.status = 'expired';
        stopQrAuthWS();
        render();
        return;
      }
      try {
        const pr = await api(`/auth/qr/${encodeURIComponent(r.id)}/poll`, {
          method: 'POST',
          body: { secret: r.secret }
        });
        if (pr.status === 'approved' && pr.token) {
          await finishDesktopLogin(pr.token);
        } else if (pr.status === 'expired' || pr.status === 'cancelled') {
          S.qrAuth.status = 'expired';
          stopQrAuthWS();
          render();
        }
      } catch (_) {}
    }, 2200);
  } catch (err) {
    S.err = err.message;
    render();
  }
}

async function openMobileHandoffModal() {
  stopQrAuthWS();
  S.qrAuth = null;
  S.modal = { type: 'qr_handoff' };
  render({ animateModal: true });
  try {
    if (window.KND_LINK) await window.KND_LINK.NetworkBase.load();
    const r = await api('/auth/qr/create', { method: 'POST', body: { direction: 'to_mobile' } });
    S.qrAuth = { id: r.id, secret: r.secret, shortCode: r.short_code || '', direction: 'to_mobile', expiresTs: r.expires_ts, status: 'pending', deviceLabel: '' };
    render();
    if (window.KND_LINK) {
      _qrAuthWS = new window.KND_LINK.RealtimeClient(
        () => `/ws/qr-auth/${encodeURIComponent(r.id)}?secret=${encodeURIComponent(r.secret)}`,
        (msg) => {
          if (msg.event === 'claimed' && S.qrAuth) {
            S.qrAuth.status = 'claimed';
            S.qrAuth.deviceLabel = msg.device_label || 'Điện thoại';
            stopQrAuthWS();
            loadSessions();
            render();
            toast('Điện thoại đã nhận phiên đăng nhập thành công.');
          }
        }
      );
    }
  } catch (err) {
    S.modal = null;
    render();
    toast(err.message);
  }
}

async function openQrConfirm(direction, id, secret = '') {
  S.qrConfirm = { id, direction, secret, info: '', userName: '', status: 'loading', error: '' };
  go('qr_confirm');
  try {
    const info = await api(`/auth/qr/${encodeURIComponent(id)}`);
    S.qrConfirm.info = info.requester_info || '';
    S.qrConfirm.userName = info.user_name || '';
    if (info.status !== 'pending') {
      S.qrConfirm.status = info.status;
      S.qrConfirm.error = info.status === 'expired'
        ? 'Mã QR đã hết hạn. Vui lòng tạo mã mới trên máy tính.'
        : 'Mã QR này đã được sử dụng hoặc đã bị hủy.';
    } else {
      S.qrConfirm.status = 'pending';
    }
    render();
  } catch (err) {
    S.qrConfirm.status = 'error';
    S.qrConfirm.error = err.message;
    render();
  }
}

async function loadSessions() {
  try {
    S.sessions = await api('/sessions');
    if (S.screen === 'me') render();
  } catch (_) {}
}

async function decodeQrFromImageFile(file) {
  if (!file) return;
  S.qrScanner = { active: false, busy: true, error: '' };
  render();
  try {
    let payload = file;
    // Nén nhẹ trên trình duyệt nếu ảnh camera quá lớn để tải lên dưới 0.3s
    if (file.size > 900_000 && typeof createImageBitmap === 'function') {
      try {
        const bmp = await createImageBitmap(file);
        const maxSide = 1400;
        const scale = Math.max(bmp.width, bmp.height) > maxSide ? maxSide / Math.max(bmp.width, bmp.height) : 1;
        const c = document.createElement('canvas');
        c.width = Math.max(1, Math.round(bmp.width * scale));
        c.height = Math.max(1, Math.round(bmp.height * scale));
        c.getContext('2d').drawImage(bmp, 0, 0, c.width, c.height);
        bmp.close();
        const blob = await new Promise((res) => c.toBlob(res, 'image/jpeg', 0.9));
        if (blob) payload = blob;
      } catch (_) {}
    }
    const rs = await fetch('/api/qr/decode', {
      method: 'POST',
      headers: { 'Content-Type': 'application/octet-stream' },
      body: payload
    });
    const j = await rs.json().catch(() => null);
    if (!rs.ok) {
      throw new Error((j && j.detail) || `Không nhận diện được mã QR (${rs.status}).`);
    }
    S.qrScanner = { active: false, busy: false, error: '' };
    await handleScannedText(j.text);
  } catch (err) {
    S.qrScanner = { active: false, busy: false, error: err.message };
    render();
  }
}

async function claimByShortCode(rawCode) {
  const code = String(rawCode || '').trim().toUpperCase();
  if (!code) {
    S.qrScanner.error = 'Vui lòng nhập mã 6 ký tự hiển thị trên máy tính.';
    render();
    return;
  }
  S.qrScanner.error = '';
  try {
    const r = await api('/auth/qr/claim-code', { method: 'POST', body: { code } });
    setToken(r.token);
    stopQrAuthWS();
    S.qrAuth = null;
    await loadWorkspace();
    toast('Đã đăng nhập thành công trên thiết bị này.');
    go('home');
  } catch (err) {
    S.qrScanner.error = err.message;
    render();
  }
}

async function applyQrZoom(level) {
  const target = Math.max(1, Math.min(5, Number(level) || 1));
  const qs = S.qrScanner;
  qs.zoom = target;
  let appliedHw = 1;
  if (_qrScanStream) {
    const track = _qrScanStream.getVideoTracks()[0];
    if (track && typeof track.getCapabilities === 'function') {
      try {
        const caps = track.getCapabilities();
        if (caps && caps.zoom && typeof caps.zoom.max === 'number' && caps.zoom.max > 1) {
          qs.hwZoomMax = caps.zoom.max;
          const minZ = caps.zoom.min || 1;
          const clamped = Math.max(minZ, Math.min(caps.zoom.max, target));
          await track.applyConstraints({ advanced: [{ zoom: clamped }] });
          appliedHw = clamped;
        }
      } catch (_) {}
    }
  }
  qs.hwZoomApplied = appliedHw;
  qs.digitalScale = Math.max(1, +(target / appliedHw).toFixed(2));
  const vid = $('#qr-video');
  if (vid) vid.style.transform = `scale(${qs.digitalScale})`;
  document.querySelectorAll('[data-qr-zoom]').forEach((b) => {
    b.classList.toggle('active', Number(b.dataset.qrZoom) === target);
  });
}

async function toggleQrTorch() {
  if (!_qrScanStream) return;
  const track = _qrScanStream.getVideoTracks()[0];
  if (!track) return;
  const next = !S.qrScanner.torchOn;
  try {
    await track.applyConstraints({ advanced: [{ torch: next }] });
    S.qrScanner.torchOn = next;
    const btn = $('#qr-torch-btn');
    if (btn) btn.classList.toggle('active', next);
  } catch (_) {
    toast('Thiết bị không hỗ trợ bật đèn flash từ trình duyệt.');
  }
}

function drawZoomedCenterCrop(vid, canvas, ctx, digitalScale, maxSide = 900) {
  const vw = vid.videoWidth;
  const vh = vid.videoHeight;
  if (!vw || !vh) return false;
  const dScale = Math.max(1, Number(digitalScale) || 1);
  // Crop đúng vùng giữa tương ứng với mức phóng đại số để bộ đọc QR nhìn to & rõ nét y như mắt người
  const cropW = vw / dScale;
  const cropH = vh / dScale;
  const sx = (vw - cropW) / 2;
  const sy = (vh - cropH) / 2;
  const outScale = Math.max(cropW, cropH) > maxSide ? maxSide / Math.max(cropW, cropH) : 1;
  canvas.width = Math.max(1, Math.round(cropW * outScale));
  canvas.height = Math.max(1, Math.round(cropH * outScale));
  ctx.drawImage(vid, sx, sy, cropW, cropH, 0, 0, canvas.width, canvas.height);
  return true;
}

async function startQrCameraScanner() {
  stopQrScannerStream();
  Object.assign(S.qrScanner, {
    active: true,
    busy: false,
    error: '',
    zoom: 1,
    hwZoomMax: 1,
    hwZoomApplied: 1,
    digitalScale: 1,
    torchSupported: false,
    torchOn: false
  });
  const vid = $('#qr-video');
  if (!vid) return;
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    S.qrScanner.active = false;
    S.qrScanner.error = 'Trình duyệt không cho phép mở camera trực tiếp (hãy dùng địa chỉ https://…:8443).';
    render();
    return;
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: { ideal: 'environment' }, width: { ideal: 1920 }, height: { ideal: 1080 } },
      audio: false
    });
    _qrScanStream = stream;
    vid.srcObject = stream;
    await vid.play();

    // Kiểm tra khả năng zoom quang học & đèn flash của camera
    const track = stream.getVideoTracks()[0];
    if (track && typeof track.getCapabilities === 'function') {
      try {
        const caps = track.getCapabilities();
        if (caps && caps.zoom && caps.zoom.max) S.qrScanner.hwZoomMax = caps.zoom.max;
        if (caps && caps.torch) {
          S.qrScanner.torchSupported = true;
          const tbtn = $('#qr-torch-btn');
          if (tbtn) tbtn.style.visibility = 'visible';
        }
      } catch (_) {}
    }

    const canvas = document.createElement('canvas');
    const ctx = canvas.getContext('2d');

    // 1. Trình duyệt có BarcodeDetector gốc (Chrome Android) -> quét liên tục, hỗ trợ crop theo mức zoom
    if (window.KND_QR && window.KND_QR.hasNativeDetector()) {
      const detector = new window.BarcodeDetector({ formats: ['qr_code'] });
      const tick = async () => {
        if (!S.qrScanner.active || !_qrScanStream) return;
        try {
          let source = vid;
          if ((S.qrScanner.digitalScale || 1) > 1.05 && drawZoomedCenterCrop(vid, canvas, ctx, S.qrScanner.digitalScale, 1080)) {
            source = canvas;
          }
          const codes = await detector.detect(source);
          if (codes && codes.length && codes[0].rawValue) {
            const raw = codes[0].rawValue.trim();
            stopQrScannerStream();
            await handleScannedText(raw);
            return;
          }
        } catch (_) {}
        _qrScanRaf = requestAnimationFrame(tick);
      };
      _qrScanRaf = requestAnimationFrame(tick);
      return;
    }

    // 2. Fallback cho iPhone Safari / trình duyệt không có BarcodeDetector:
    // tự động gửi khung hình vùng trung tâm (đã áp zoom) về OpenCV mỗi 450ms -> quét live tự động!
    let inflight = false;
    const pollFrame = async () => {
      if (!S.qrScanner.active || !_qrScanStream) return;
      if (!inflight && drawZoomedCenterCrop(vid, canvas, ctx, S.qrScanner.digitalScale || 1, 800)) {
        inflight = true;
        try {
          const blob = await new Promise((res) => canvas.toBlob(res, 'image/jpeg', 0.86));
          if (blob && S.qrScanner.active) {
            const rs = await fetch('/api/qr/decode', {
              method: 'POST',
              headers: { 'Content-Type': 'application/octet-stream' },
              body: blob
            });
            if (rs.ok) {
              const j = await rs.json().catch(() => null);
              if (j && j.text && S.qrScanner.active) {
                stopQrScannerStream();
                await handleScannedText(j.text);
                return;
              }
            }
          }
        } catch (_) {}
        inflight = false;
      }
      if (S.qrScanner.active && _qrScanStream) {
        _qrScanRaf = setTimeout(pollFrame, 450);
      }
    };
    _qrScanRaf = setTimeout(pollFrame, 400);
  } catch (err) {
    S.qrScanner.active = false;
    S.qrScanner.error = 'Không mở được camera quét QR: ' + err.message;
    render();
  }
}

async function claimHandoffImmediate(id, secret) {
  try {
    const r = await api(`/auth/qr/${encodeURIComponent(id)}/claim`, {
      method: 'POST',
      body: { secret }
    });
    setToken(r.token);
    stopQrAuthWS();
    S.qrAuth = null;
    S.qrConfirm = null;
    await loadWorkspace();
    toast('Đã đăng nhập thành công trên thiết bị này.');
    go('home');
  } catch (err) {
    // Nếu có lỗi (hết hạn / đã dùng) thì hiển thị thông báo rõ ràng
    S.qrScanner.error = err.message;
    await openQrConfirm('to_mobile', id, secret);
  }
}

async function handleScannedText(raw) {
  const dl = window.KND_LINK ? window.KND_LINK.parseDeepLink(raw) : null;
  if (dl) {
    await handleDeepLink(dl);
    return;
  }
  await joinByCode(raw);
}

async function handleDeepLink(dl) {
  if (!dl) return;
  if (window.KND_LINK) window.KND_LINK.clearUrlQuery();
  if (dl.kind === 'pair') {
    await joinRemoteScan(dl.token);
    return;
  }
  if (dl.kind === 'handoff') {
    await claimHandoffImmediate(dl.id, dl.secret);
    return;
  }
  if (dl.kind === 'qrlogin') {
    if (!S.authed) {
      S.pendingDeepLink = dl;
      go('login');
      toast('Đăng nhập trên điện thoại trước để xác nhận mã QR cho máy tính.');
      return;
    }
    await openQrConfirm('to_desktop', dl.id);
    return;
  }
  if (dl.kind === 'join') {
    S.pendingCode = dl.code;
    if (S.authed) {
      go('join');
      await joinByCode(dl.code);
    } else {
      go('login');
    }
  }
}

// ---------- Dynamic Form & Drag/Drop Bindings ----------
function bindDynamicForms() {
  const lpForm = $('#lp-join-form');
  if (lpForm) {
    lpForm.onsubmit = async (ev) => {
      ev.preventDefault();
      const code = ($('#lp-code')?.value || '').trim().toUpperCase();
      if (!code) {
        toast('Vui lòng nhập mã cuộc bầu cử (ví dụ: KND-7H2Q9X).');
        return;
      }
      S.pendingCode = code;
      if (S.authed) {
        go('join');
        await joinByCode(code);
      } else {
        go('login');
      }
    };
  }

  const loginForm = $('#login-form');
  if (loginForm) {
    loginForm.onsubmit = async (ev) => {
      ev.preventDefault();
      const u = $('#u').value.trim();
      const p = $('#p').value;
      if (!u || !p) { setErr('Vui lòng nhập đầy đủ tài khoản và mật khẩu.'); return; }
      try {
        const r = await api('/login', { method: 'POST', body: { id: u, password: p } });
        setToken(r.token);
        await afterAuthSuccess();
      } catch (err) {
        setErr(err.message);
      }
    };
  }

  const regForm = $('#register-form');
  if (regForm) {
    regForm.onsubmit = async (ev) => {
      ev.preventDefault();
      const n = $('#rn').value.trim();
      const ph = $('#rp').value.trim();
      const em = $('#re').value.trim();
      const p1 = $('#r1').value;
      const p2 = $('#r2').value;
      if (!n || !ph || !em || !p1) { setErr('Vui lòng điền đầy đủ thông tin.'); return; }
      if (p1.length < 6) { setErr('Mật khẩu cần tối thiểu 6 ký tự.'); return; }
      if (p1 !== p2) { setErr('Mật khẩu xác nhận chưa khớp.'); return; }
      try {
        const r = await api('/register', { method: 'POST', body: { name: n, phone: ph, email: em, password: p1 } });
        setToken(r.token);
        await loadWorkspace();
        go('nfc');
      } catch (err) {
        setErr(err.message);
      }
    };
  }

  const joinForm = $('#join-code-form');
  if (joinForm) {
    joinForm.onsubmit = async (ev) => {
      ev.preventDefault();
      await handleScannedText(($('#code')?.value || '').trim());
    };
  }

  const shortCodeForm = $('#short-code-form');
  if (shortCodeForm) {
    shortCodeForm.onsubmit = async (ev) => {
      ev.preventDefault();
      await claimByShortCode($('#short-code-in')?.value || '');
    };
  }

  const verifyForm = $('#verify-form');
  if (verifyForm) {
    verifyForm.onsubmit = async (ev) => {
      ev.preventDefault();
      const rc = ($('#rc')?.value || '').trim().toUpperCase();
      if (!rc) {
        S.verifyMsg = 'Vui lòng nhập mã biên nhận.';
        S.verifyOk = false;
        render();
        return;
      }
      try {
        const r = await api(`/elections/${S.cur.id}/verify/${encodeURIComponent(rc)}`);
        S.verifyOk = Boolean(r.found);
        S.verifyMsg = r.found
          ? `Xác nhận hợp lệ: Lá phiếu có trong lô Merkle đã chốt. Lựa chọn ghi nhận: ${r.choice}.`
          : 'Không tìm thấy mã biên nhận này trong cuộc bầu cử.';
        render();
      } catch (err) {
        S.verifyOk = false;
        S.verifyMsg = err.message;
        render();
      }
    };
  }

  const dz = $('#scan-dropzone');
  if (dz) {
    dz.ondragover = (ev) => { ev.preventDefault(); dz.classList.add('dragover'); };
    dz.ondragleave = () => dz.classList.remove('dragover');
    dz.ondrop = (ev) => {
      ev.preventDefault();
      dz.classList.remove('dragover');
      if (ev.dataTransfer?.files?.length) uploadBallotFiles(ev.dataTransfer.files);
    };
  }

  const invDet = $('#invalid-details');
  if (invDet) {
    invDet.ontoggle = () => { S.invalidOpen = invDet.open; };
  }
}

// ---------- Global Event Delegation ----------
document.addEventListener('input', (ev) => {
  const t = ev.target;
  if (t.id === 'list-search') {
    S.search = t.value;
    const listEl = $('#list-results');
    if (listEl) {
      const q = S.search.trim().toLowerCase();
      const filtered = S.elections.filter((e) => {
        if (S.filter === 'open' && e.status !== 'open') return false;
        if (S.filter === 'mine' && !e.mine) return false;
        if (S.filter === 'closed' && e.status !== 'closed') return false;
        if (q && !e.name.toLowerCase().includes(q) && !(e.code || '').toLowerCase().includes(q)) return false;
        return true;
      });
      listEl.innerHTML = filtered.length
        ? filtered.map(electionCardHTML).join('')
        : '<div class="card empty-state"><strong>Không có cuộc bầu cử phù hợp</strong></div>';
    }
  } else if (t.id === 'join-q') {
    S.joinQuery = t.value;
    const q = S.joinQuery.trim().toLowerCase();
    const matches = S.elections.filter((e) => !q || e.name.toLowerCase().includes(q));
    const resEl = $('#join-res');
    if (resEl) resEl.innerHTML = renderJoinMatchesHTML(matches);
  } else if (t.id === 'cn') {
    S.draft.name = t.value;
  } else if (t.id === 'desc') {
    S.draft.desc = t.value;
  } else if (t.id === 'd1') {
    S.draft.from = t.value;
    if (t.value && (!S.draft.toEdited || S.draft.to <= t.value)) {
      S.draft.to = addDays(t.value, 10);
      S.draft.toEdited = false;
      const d2 = $('#d2');
      if (d2) d2.value = S.draft.to;
    }
  } else if (t.id === 'd2') {
    S.draft.to = t.value;
    S.draft.toEdited = true;
  } else if (t.classList.contains('cn')) {
    S.draft.cands[+t.dataset.i].n = t.value;
  } else if (t.classList.contains('cd')) {
    S.draft.cands[+t.dataset.i].d = t.value;
  } else if (t.id === 'sn') {
    S.scanDraft.names = t.value;
  } else if (t.id === 'sm') {
    S.scanDraft.max = t.value;
  }
});

document.addEventListener('compositionend', (ev) => {
  const t = ev.target;
  if (!t) return;
  if (t.id === 'sn') S.scanDraft.names = t.value;
  else if (t.id === 'cn') S.draft.name = t.value;
  else if (t.id === 'desc') S.draft.desc = t.value;
  else if (t.classList && t.classList.contains('cn')) S.draft.cands[+t.dataset.i].n = t.value;
  else if (t.classList && t.classList.contains('cd')) S.draft.cands[+t.dataset.i].d = t.value;
});

document.addEventListener('change', (ev) => {
  const t = ev.target;
  if (t.id === 'uf' && t.files?.length) {
    uploadBallotFiles(t.files);
    t.value = '';
  } else if (t.id === 'tf' && t.files?.[0]) {
    S.tplFileName = t.files[0].name;
    const lbl = document.querySelector('label[for="tf"] strong');
    if (lbl) lbl.textContent = S.tplFileName;
  } else if ((t.id === 'remote-native-cam' || t.id === 'remote-gallery-in') && t.files?.length) {
    [...t.files].forEach((f) => {
      enqueueRemoteBlob(f, f.name || `phone_${Date.now()}.jpg`);
    });
    t.value = '';
  } else if ((t.id === 'qr-cam-file' || t.id === 'qr-gal-file') && t.files?.[0]) {
    const f = t.files[0];
    t.value = '';
    decodeQrFromImageFile(f);
  }
});

document.addEventListener('click', async (ev) => {
  // Smooth GSAP ScrollToPlugin anchor navigation on Landing Page
  const anchor = ev.target.closest('a[href^="#"]');
  if (anchor && S.screen === 'landing') {
    const targetId = anchor.getAttribute('href');
    if (targetId && targetId.length > 1) {
      const targetEl = document.querySelector(targetId);
      if (targetEl && typeof window.gsap !== 'undefined' && window.ScrollToPlugin) {
        ev.preventDefault();
        initGSAPOnce();
        const reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        window.gsap.to(window, {
          duration: reduce ? 0 : 0.6,
          ease: 'power3.out',
          scrollTo: { y: targetEl, offsetY: 64 }
        });
        return;
      }
    }
  }

  if (ev.target.dataset && ev.target.dataset.modalBg) {
    const sy = window.scrollY;
    closeModal();
    render();
    window.scrollTo(0, sy);
    return;
  }

  const btn = ev.target.closest(
    '[data-go],[data-act],[data-lp-tab],[data-lp-pick],[data-filter],[data-join],[data-manage-e],[data-projector],[data-scan-open],[data-res],[data-del-ask],[data-type],[data-rm-cand],[data-pick],[data-rv],[data-rl],[data-rk],[data-inv-view],[data-inv-filter],[data-inv-lbl],[data-inv-cand],[data-copy-url],[data-copy-rc],[data-wallet-verify],[data-wallet-rm],[data-revoke-sess],[data-scan-kick],[data-set-origin],[data-qr-zoom]'
  );
  if (!btn) return;
  const d = btn.dataset;

  if (d.qrZoom) { await applyQrZoom(+d.qrZoom); return; }

  if (d.lpTab) { S.lpTab = d.lpTab; updateLandingPreview(true); return; }
  if (d.lpPick !== undefined) { S.lpPick = +d.lpPick; updateLandingPreview(false); return; }
  if (d.filter) { S.filter = d.filter; render({ animateScreen: true }); return; }
  if (d.type) { S.draft.type = d.type; render(); return; }
  if (d.pick !== undefined) { S.pick = +d.pick; render(); return; }
  if (d.copyUrl) { await copyText(d.copyUrl, 'Đã sao chép liên kết QR.'); return; }
  if (d.copyRc) { await copyText(d.copyRc, 'Đã sao chép mã biên nhận ' + d.copyRc); return; }
  if (d.setOrigin && window.KND_LINK) {
    window.KND_LINK.NetworkBase.setOverride(d.setOrigin);
    render();
    toast('Đã cập nhật địa chỉ QR: ' + d.setOrigin);
    return;
  }
  if (d.walletVerify) {
    S.receipt = d.walletRc || '';
    await showResults(d.walletVerify);
    if (S.screen === 'results' && S.cur && d.walletRc) {
      try {
        const r = await api(`/elections/${S.cur.id}/verify/${encodeURIComponent(d.walletRc)}`);
        S.verifyOk = Boolean(r.found);
        S.verifyMsg = r.found
          ? `Xác nhận hợp lệ: Lá phiếu có trong lô Merkle đã chốt. Lựa chọn ghi nhận: ${r.choice}.`
          : 'Không tìm thấy mã biên nhận này trong cuộc bầu cử.';
        render();
      } catch (err) {
        toast(err.message);
      }
    }
    return;
  }
  if (d.walletRm && window.KND_LINK) {
    window.KND_LINK.ReceiptWallet.remove(d.walletRm, d.walletRc || '');
    render();
    toast('Đã xóa mã biên nhận khỏi thiết bị.');
    return;
  }
  if (d.revokeSess) {
    try {
      await api(`/sessions/${encodeURIComponent(d.revokeSess)}`, { method: 'DELETE' });
      await loadSessions();
      toast(d.revokeSess === 'others' ? 'Đã đăng xuất tất cả thiết bị khác.' : 'Đã đăng xuất thiết bị khỏi tài khoản.');
    } catch (err) {
      toast(err.message);
    }
    return;
  }
  if (d.scanKick && S.scid) {
    await kickScanDevice(S.scid, d.scanKick);
    return;
  }
  if (d.projector) {
    const e = S.elections.find((x) => x.id === d.projector);
    if (e) {
      S.cur = e;
      if (window.KND_LINK) await window.KND_LINK.NetworkBase.load();
      go('projector');
    }
    return;
  }

  if (d.go) {
    if (isLeavingEmptyScan(d.go)) {
      const curEl = S.elections.find((x) => x.id === S.scid) || { id: S.scid, name: 'Cuộc bầu cử' };
      S.modal = {
        type: 'leave_empty_scan',
        payload: { electionId: S.scid, name: curEl.name, nextScreen: d.go }
      };
      render({ animateModal: true });
      return;
    }
    if (d.go === 'create') S.draft = freshDraft();
    go(d.go);
    return;
  }

  if (d.join) { await openElectionForVote(d.join); return; }
  if (d.manageE) {
    const e = S.elections.find((x) => x.id === d.manageE);
    if (e) { S.cur = e; go('manage_e'); }
    return;
  }
  if (d.scanOpen) { await openScan(d.scanOpen); return; }
  if (d.res) { await showResults(d.res); return; }
  if (d.delAsk) {
    const e = S.elections.find((x) => x.id === d.delAsk);
    if (e) { S.modal = { type: 'confirm_delete', payload: e }; render({ animateModal: true }); }
    return;
  }
  if (d.rmCand !== undefined) {
    if (S.draft.cands.length > 2) {
      S.draft.cands.splice(+d.rmCand, 1);
      render();
    } else {
      toast('Cần ít nhất 2 ứng cử viên.');
    }
    return;
  }
  if (d.rv) { await openReview(+d.rv); return; }
  if (d.invView) { await openInvalidDetail(+d.invView); return; }
  if (d.invFilter) {
    const sy = window.scrollY;
    S.invalidFilter = d.invFilter;
    S.invalidOpen = true;
    render();
    window.scrollTo(0, sy);
    return;
  }
  if (d.invLbl && S.modal && S.modal.type === 'invalid_detail' && !S.modal.payload.readOnly) {
    const m = S.modal.payload;
    const sy = window.scrollY;
    m.label = d.invLbl;
    m.err = '';
    if (d.invLbl === 'valid' && !m.marked.length && m.aiMarked && m.aiMarked.length) {
      m.marked = m.aiMarked.slice();
    } else if (d.invLbl !== 'valid') {
      m.marked = [];
    }
    render();
    window.scrollTo(0, sy);
    return;
  }
  if (d.invCand !== undefined && S.modal && S.modal.type === 'invalid_detail' && !S.modal.payload.readOnly) {
    const m = S.modal.payload;
    const sy = window.scrollY;
    const idx = +d.invCand;
    m.err = '';
    m.marked = m.marked.includes(idx) ? m.marked.filter((x) => x !== idx) : [...m.marked, idx].sort((a, b) => a - b);
    render();
    window.scrollTo(0, sy);
    return;
  }
  if (d.rl) {
    S.rv.label = d.rl;
    if (d.rl !== 'valid') S.rv.marked = [];
    render();
    return;
  }
  if (d.rk !== undefined) {
    const idx = +d.rk;
    const m = S.rv.marked;
    S.rv.marked = m.includes(idx) ? m.filter((x) => x !== idx) : [...m, idx];
    render();
    return;
  }

  switch (d.act) {
    case 'toggle_theme':
      applyTheme(THEME === 'dark' ? 'light' : 'dark');
      break;

    case 'lp_cast_demo':
      S.lpVoted = true;
      updateLandingPreview(true);
      break;

    case 'lp_reset_vote':
      S.lpVoted = false;
      updateLandingPreview(true);
      break;

    case 'start_create':
      S.draft = freshDraft();
      if (S.authed) go('create');
      else { S.pendingIntent = 'create'; go('login'); }
      break;

    case 'start_join':
      if (S.authed) go('join');
      else { S.pendingIntent = 'join'; go('login'); }
      break;

    case 'logout':
      setToken('');
      S.authed = false;
      S.user = { id: '', name: '', email: '' };
      S.elections = [];
      S.pendingCode = '';
      S.pendingIntent = '';
      go('landing');
      toast('Đã đăng xuất.');
      break;

    case 'scan_nfc':
      S.nfcBusy = true;
      render();
      setTimeout(async () => {
        S.nfcBusy = false;
        if (S.authed) {
          toast('Bản thử nghiệm: chưa kết nối phần cứng đọc chip CCCD thật.');
          await afterAuthSuccess();
        } else {
          toast('Bản thử nghiệm: vui lòng đăng nhập bằng tài khoản để tiếp tục.');
          go('login');
        }
      }, 1500);
      break;

    case 'create_next': {
      const name = ($('#cn')?.value || '').trim();
      S.draft.name = name;
      if (!name) { setErr('Vui lòng nhập tên cuộc bầu cử.'); return; }
      if (!S.draft.from || !S.draft.to) { setErr('Vui lòng chọn ngày bắt đầu và ngày kết thúc.'); return; }
      if (S.draft.to < S.draft.from) { setErr('Ngày kết thúc phải sau hoặc bằng ngày bắt đầu.'); return; }
      if (S.draft.type === 'e') go('cevote');
      else await createScanElection();
      break;
    }

    case 'add_cand':
      S.draft.cands.push({ n: '', d: '' });
      render();
      break;

    case 'create_finish': {
      const D = S.draft;
      const cands = D.cands.filter((c) => c.n.trim()).map((c) => [c.n.trim(), c.d.trim()]);
      if (cands.length < 2) { setErr('Vui lòng nhập tên cho ít nhất 2 ứng cử viên.'); return; }
      try {
        const el = await api('/elections', {
          method: 'POST',
          body: { name: D.name, type: 'e', start: D.from, end: D.to, desc: D.desc, cands }
        });
        S.newCode = el.code;
        S.newElectionId = el.id;
        S.elections.unshift(el);
        go('created');
      } catch (err) {
        setErr(err.message);
      }
      break;
    }

    case 'copy_code':
      await copyText(S.newCode, 'Đã sao chép mã ' + S.newCode);
      break;

    case 'copy_cur_code':
      if (S.cur?.code) await copyText(S.cur.code, 'Đã sao chép mã ' + S.cur.code);
      break;

    case 'copy_receipt':
      if (S.receipt) await copyText(S.receipt, 'Đã sao chép mã biên nhận ' + S.receipt);
      break;

    case 'share_code': {
      const joinUrl = window.KND_LINK ? window.KND_LINK.NetworkBase.buildUrl({ join: S.newCode }) : '';
      const msg = `Mời tham gia cuộc bầu cử trên KND với mã: ${S.newCode}${joinUrl ? `\nMở trực tiếp: ${joinUrl}` : ''}`;
      if (navigator.share) {
        navigator.share({ title: 'KND – Hệ thống Bầu cử', text: msg, url: joinUrl || undefined }).catch(() => {});
      } else {
        await copyText(msg, 'Đã sao chép nội dung mời tham gia.');
      }
      break;
    }

    case 'vote_review':
      if (S.pick !== null) {
        S.modal = { type: 'confirm_vote' };
        render({ animateModal: true });
      }
      break;

    case 'cast_vote':
      try {
        const r = await api(`/elections/${S.cur.id}/vote`, {
          method: 'POST',
          body: { choice: S.pick }
        });
        S.cur.voted = true;
        if (typeof S.cur.count === 'number') S.cur.count += 1;
        S.receipt = r.receipt;
        if (window.KND_LINK) {
          window.KND_LINK.ReceiptWallet.save({
            electionId: S.cur.id,
            electionName: S.cur.name,
            receipt: r.receipt
          });
        }
        S.modal = null;
        go('done');
      } catch (err) {
        S.modal = null;
        render();
        toast(err.message);
      }
      break;

    case 'close_e_ask':
      S.modal = { type: 'confirm_close_e', payload: S.cur };
      render({ animateModal: true });
      break;

    case 'close_e_confirm':
      try {
        await api(`/elections/${S.cur.id}/close`, { method: 'POST' });
        S.modal = null;
        toast('Đã đóng cuộc bầu cử và chốt kết quả.');
        await showResults(S.cur.id);
      } catch (err) {
        S.modal = null;
        render();
        toast(err.message);
      }
      break;

    case 'scfg': {
      const names = ($('#sn')?.value || '').split('\n').map((x) => x.trim()).filter(Boolean);
      const mx = +($('#sm')?.value || 0);
      const f = $('#tf')?.files?.[0];
      if (names.length < 2) { setErr('Nhập ít nhất 2 ứng cử viên, mỗi dòng một tên.'); return; }
      if (!(mx >= 1 && mx <= names.length)) { setErr(`Số lựa chọn tối đa phải từ 1 đến ${names.length}.`); return; }
      if (!f) { setErr('Vui lòng chọn ảnh mẫu phiếu trống.'); return; }
      if (!/^image\/(jpeg|png)$/.test(f.type)) {
        setErr('Ảnh mẫu phải là 1 ảnh JPG hoặc PNG của phiếu trống (không chọn tệp ZIP ở bước này).');
        return;
      }
      try {
        await api(`/elections/${S.scid}/scan/config`, {
          method: 'POST',
          body: { names, max: mx, template: await readDataURL(f) }
        });
        S.sc = await api(`/elections/${S.scid}/scan`);
        const configuredEl = S.elections.find((x) => x.id === S.scid);
        if (configuredEl) configuredEl.empty = false;
        S.err = '';
        S.scanDraft = { names: '', max: '1' };
        render();
        startElectionRealtime(S.scid, 's');
        loadScanPairingState(S.scid);
        toast('Đã lưu cấu hình mẫu phiếu.');
      } catch (err) {
        setErr(err.message);
      }
      break;
    }

    case 'sclose':
      if (S.sc.pending.length) {
        S.closeAsk = true;
        render();
      } else {
        S.modal = { type: 'confirm_close_s' };
        render({ animateModal: true });
      }
      break;

    case 'sclose_confirm':
      try {
        S.modal = null;
        await api(`/elections/${S.scid}/close`, { method: 'POST' });
        toast('Đã đóng cuộc bầu cử và chốt kết quả.');
        await showResults(S.scid);
      } catch (err) {
        setErr(err.message);
      }
      break;

    case 'sclose_cancel':
      S.closeAsk = false;
      render();
      break;

    case 'sclose_force':
      toast('Đang đóng cuộc bầu cử và ghi blockchain, vui lòng đợi…');
      try {
        await api(`/elections/${S.scid}/close?invalidate_pending=1`, { method: 'POST' });
        S.closeAsk = false;
        await showResults(S.scid);
      } catch (err) {
        setErr(err.message);
      }
      break;

    case 'rsave': {
      const r = S.rv;
      if (r.label === 'valid' && !r.marked.length) {
        setErr('Vui lòng chọn ít nhất một ứng cử viên cho phiếu hợp lệ.');
        return;
      }
      try {
        await api(`/scan/ballots/${r.id}/review`, {
          method: 'POST',
          body: { label: r.label, marked: r.marked }
        });
        S.sc = await api(`/elections/${S.scid}/scan`);
        go('scanm');
        toast('Đã lưu quyết định xác minh.');
      } catch (err) {
        setErr(err.message);
      }
      break;
    }

    case 'chain':
      await loadChain(false);
      break;

    case 'chaindeep':
      toast('Đang băm lại ảnh gốc để đối chiếu, vui lòng đợi…');
      await loadChain(true);
      break;

    case 'chaintest':
      try {
        const r = await api(`/elections/${curChainId()}/chain/selftest`, { method: 'POST' });
        toast(
          r.detected
            ? `Mô phỏng sửa block ${r.tampered_index} trên bản sao: chuỗi đã phát hiện lỗi tại block ${r.bad_index}.`
            : 'Không phát hiện được sửa đổi (bất thường).'
        );
      } catch (err) {
        toast(err.message);
      }
      break;

    case 'chaindl':
      await downloadFile(`/elections/${curChainId()}/chain/export`, `chain_${curChainId()}.json`);
      break;

    case 'batchdl':
      await downloadFile(`/elections/${curChainId()}/chain/batch`, `fabric_batch_${curChainId()}.json`);
      break;

    case 'delete_confirm': {
      const e = S.modal?.payload;
      if (!e) return;
      closeModal();
      toast('Đang xóa cuộc bầu cử…');
      try {
        const r = await api(`/elections/${e.id}`, { method: 'DELETE' });
        S.elections = S.elections.filter((x) => x.id !== e.id);
        if (S.scid === e.id) { S.scid = ''; S.sc = null; }
        go('list');
        toast('Đã xóa cuộc bầu cử' + (r.freed_mb > 1 ? ` (đang dọn ${r.freed_mb} MB ảnh ở nền)` : '.'));
      } catch (err) {
        render();
        toast(err.message);
      }
      break;
    }

    case 'leave_empty_keep': {
      const p = S.modal?.payload;
      const next = (p && p.nextScreen) || 'list';
      closeModal();
      if (next === 'create') S.draft = freshDraft();
      go(next);
      break;
    }

    case 'leave_empty_delete': {
      const p = S.modal?.payload;
      if (!p) return;
      const next = p.nextScreen || 'list';
      closeModal();
      try {
        await api(`/elections/${p.electionId}`, { method: 'DELETE' });
        S.elections = S.elections.filter((x) => x.id !== p.electionId);
        if (S.scid === p.electionId) { S.scid = ''; S.sc = null; }
        if (next === 'create') S.draft = freshDraft();
        go(next);
        toast('Đã xóa cuộc bầu cử chưa có dữ liệu.');
      } catch (err) {
        render();
        toast(err.message);
      }
      break;
    }

    case 'modal_close': {
      const sy = window.scrollY;
      closeModal();
      render();
      window.scrollTo(0, sy);
      break;
    }

    case 'inv_zoom':
      if (S.modal && S.modal.type === 'invalid_detail') {
        const sy = window.scrollY;
        S.modal.payload.zoomed = !S.modal.payload.zoomed;
        render();
        window.scrollTo(0, sy);
      }
      break;

    case 'inv_prev':
      await stepInvalidDetail(-1);
      break;

    case 'inv_next':
      await stepInvalidDetail(1);
      break;

    case 'inv_save':
      await saveInvalidDetail();
      break;

    case 'toggle_net_panel':
      S.netPanelOpen = !S.netPanelOpen;
      render();
      break;

    case 'apply_origin': {
      const val = ($('#custom-origin-in')?.value || '').trim();
      if (!/^https?:\/\/[^/\s]+/i.test(val)) {
        toast('Địa chỉ phải bắt đầu bằng http:// hoặc https://');
        return;
      }
      if (window.KND_LINK) window.KND_LINK.NetworkBase.setOverride(val);
      S.netPanelOpen = false;
      render();
      toast('Đã áp dụng địa chỉ máy chủ cho mã QR.');
      break;
    }

    case 'login_mode_pw':
      S.loginMode = 'password';
      stopQrAuthWS();
      render();
      break;

    case 'login_mode_qr':
      S.loginMode = 'qr';
      await startDesktopQrLogin();
      break;

    case 'qr_login_refresh':
      await startDesktopQrLogin();
      break;

    case 'open_handoff_qr':
      await openMobileHandoffModal();
      break;

    case 'handoff_close':
      stopQrAuthWS();
      S.modal = null;
      render();
      break;

    case 'refresh_sessions':
      await loadSessions();
      toast('Đã cập nhật danh sách thiết bị.');
      break;

    case 'qr_approve_desktop':
      if (!S.qrConfirm) break;
      try {
        await api(`/auth/qr/${encodeURIComponent(S.qrConfirm.id)}/approve`, { method: 'POST' });
        S.qrConfirm.status = 'done';
        S.qrConfirm.error = '';
        render();
        toast('Đã cho phép máy tính đăng nhập.');
      } catch (err) {
        S.qrConfirm.error = err.message;
        render();
      }
      break;

    case 'qr_claim_mobile':
      if (!S.qrConfirm) break;
      try {
        const r = await api(`/auth/qr/${encodeURIComponent(S.qrConfirm.id)}/claim`, {
          method: 'POST',
          body: { secret: S.qrConfirm.secret }
        });
        setToken(r.token);
        S.qrConfirm = null;
        await loadWorkspace();
        toast('Đã đăng nhập thành công trên điện thoại.');
        go('home');
      } catch (err) {
        S.qrConfirm.error = err.message;
        render();
      }
      break;

    case 'qr_scan_open':
      S.qrScanner.returnTo = S.screen;
      S.qrScanner.error = '';
      go('qr_scanner');
      break;

    case 'qr_scan_close':
      stopQrScannerStream();
      go(S.qrScanner.returnTo || (S.authed ? 'join' : 'login'));
      break;

    case 'qr_scan_retry':
      S.qrScanner.error = '';
      render();
      await startQrCameraScanner();
      break;

    case 'qr_torch_toggle':
      await toggleQrTorch();
      break;

    case 'qr_scan_start':
      S.qrScanner.returnTo = S.screen;
      go('qr_scanner');
      break;

    case 'qr_scan_stop':
      stopQrScannerStream();
      go(S.qrScanner.returnTo || (S.authed ? 'join' : 'login'));
      break;

    case 'scan_pair_open':
      if (S.scid) await openOrRegenScanPairing(S.scid, false);
      break;

    case 'scan_pair_regen':
      if (S.scid) await openOrRegenScanPairing(S.scid, true);
      break;

    case 'scan_pair_revoke':
      if (S.scid) await revokeScanPairing(S.scid);
      break;

    case 'scan_pair_refresh':
      if (S.scid) {
        await loadScanPairingState(S.scid, false);
        toast('Đã cập nhật danh sách điện thoại.');
      }
      break;

    case 'remote_snap': {
      const vid = $('#remote-video');
      if (!vid || !vid.videoWidth) {
        toast('Camera chưa sẵn sàng. Hãy đợi 1 giây hoặc bấm làm mới Camera.');
        break;
      }
      try {
        const blob = await window.KND_LINK.CameraHelper.captureFromVideo(vid, 1600, 0.9);
        enqueueRemoteBlob(blob, `phieu_${Date.now()}.jpg`);
      } catch (err) {
        toast(err.message);
      }
      break;
    }

    case 'remote_cam_restart':
      await startRemoteCamera();
      break;

    case 'remote_exit':
      stopCameraStream();
      stopRemoteWS();
      if (window.KND_LINK) window.KND_LINK.RemoteScanStore.clear();
      S.remote = null;
      go(S.authed ? 'home' : 'landing');
      break;
  }
});

// Close modal or fullscreen QR scanner on Escape; navigate invalid detail modal with Arrow keys
document.addEventListener('keydown', (ev) => {
  if (ev.key === 'Escape') {
    if (S.modal) {
      const sy = window.scrollY;
      closeModal();
      render();
      window.scrollTo(0, sy);
    } else if (S.screen === 'qr_scanner') {
      stopQrScannerStream();
      go(S.qrScanner.returnTo || (S.authed ? 'join' : 'login'));
    }
  } else if (S.modal && S.modal.type === 'invalid_detail' && !S.modal.payload.saving) {
    if (ev.key === 'ArrowLeft') {
      ev.preventDefault();
      stepInvalidDetail(-1);
    } else if (ev.key === 'ArrowRight') {
      ev.preventDefault();
      stepInvalidDetail(1);
    }
  }
});

// ---------- Boot ----------
(async function init() {
  const dl = window.KND_LINK ? window.KND_LINK.parseDeepLink() : null;
  if (window.KND_LINK) {
    window.KND_LINK.NetworkBase.load().then(() => {
      const needsNetRender =
        ['created', 'manage_e', 'projector'].includes(S.screen)
        || (S.screen === 'scanm' && S.sc && S.sc.configured)
        || (S.screen === 'login' && S.loginMode === 'qr')
        || (S.modal && S.modal.type === 'qr_handoff');
      if (needsNetRender && !isEditingField()) {
        render();
      }
    });
  }
  if (TOKEN) {
    try {
      await loadWorkspace();
    } catch (_) {
      setToken('');
    }
  }
  if (dl) {
    await handleDeepLink(dl);
    return;
  }
  render({ animateScreen: true });
})();
