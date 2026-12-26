/* ==========================================================================
   KND – Hệ thống Bầu cử Điện tử & Kiểm phiếu Minh bạch
   Frontend Application (Vanilla JS, Zero Dependencies)
   Preserves 100% of existing KND Election Server API functionality.
   ========================================================================== */

'use strict';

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
  moon: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>'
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

  // Blockchain state
  chain: null,

  // UI overlays
  modal: null, // { type: 'confirm_vote' | 'confirm_close_e' | 'confirm_close_s' | 'confirm_delete', payload }
  nfcBusy: false,
  err: ''
};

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
  ['join', 'Tham gia bằng mã', 'Nhập mã', ICON.key],
  ['notif', 'Thông báo', 'Thông báo', ICON.bell],
  ['me', 'Tài khoản', 'Tài khoản', ICON.user]
];

function workspaceShell(title, content, opts = {}) {
  const activeTab = opts.tab || '';
  const backTarget = opts.back || '';
  const narrow = opts.narrow ? 'narrow' : '';

  const sideLinks = NAV_ITEMS.map(([id, label, _shortLabel, ic]) =>
    `<button class="ws-nav-item ${activeTab === id ? 'active' : ''}" data-go="${id}">${ic}<span>${label}</span></button>`
  ).join('');

  const mobileLinks = NAV_ITEMS.map(([id, _label, shortLabel, ic]) =>
    `<button class="${activeTab === id ? 'active' : ''}" data-go="${id}">${ic}<span>${shortLabel}</span></button>`
  ).join('');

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
    actions = e.type === 's'
      ? `<button class="btn btn-primary btn-sm" data-scan-open="${e.id}">Quản lý &amp; kiểm phiếu</button>`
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
            <h1>Tổ chức và tham gia bầu cử<br>tối giản, minh bạch</h1>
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

function renderLogin() {
  return renderAuthShell(
    'Đăng nhập',
    'Truy cập bảng điều khiển để tạo hoặc tham gia cuộc bầu cử.',
    `<form id="login-form" class="stack">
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
    <button class="btn btn-secondary btn-block" data-go="nfc" type="button">Đăng nhập bằng CCCD gắn chip (NFC)</button>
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
    <section class="card row" style="padding:20px 24px;">
      <div class="row-start" style="gap:12px;">
        <div class="avatar lg">${esc(initialOf(S.user.name))}</div>
        <div>
          <h2 style="font-size:18px;font-weight:500;">${esc(S.user.name)}</h2>
          <div class="row-start" style="margin-top:4px;gap:8px;">
            <span class="seal-dot"></span>
            <span style="font-size:13px;color:var(--ink-muted);">${esc(S.user.email || 'Tài khoản đã xác thực')} · Sẵn sàng bầu cử</span>
          </div>
        </div>
      </div>
      <div class="row-start">
        <button class="btn btn-secondary" data-go="join" type="button">${ICON.key}<span>Tham gia bằng mã</span></button>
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

  const body = `
    <section class="card stack">
      <div>
        <h2 class="card-title">Tham gia bằng mã mời</h2>
        <p class="card-desc">Nhập mã do cơ quan hoặc nhà trường cung cấp (ví dụ: KND-7H2Q9X).</p>
      </div>
      <form id="join-code-form" class="stack-sm">
        <div class="row" style="align-items:stretch;">
          <input class="input" id="code" placeholder="KND-XXXXXX" autocapitalize="characters" style="flex:1;min-width:200px;font-family:var(--font-mono);font-weight:500;text-transform:uppercase;" value="${esc(S.pendingCode)}">
          <button class="btn btn-primary" type="submit">Tham gia ngay</button>
        </div>
        <p class="error-msg" id="err">${esc(S.err)}</p>
      </form>
    </section>

    <section class="card stack">
      <div>
        <h2 class="card-title">Hoặc tìm theo tên cuộc bầu cử</h2>
        <p class="card-desc">Chọn nhanh từ các cuộc bầu cử đang có trên hệ thống.</p>
      </div>
      <input class="input" id="join-q" placeholder="Nhập tên cuộc bầu cử..." value="${esc(S.joinQuery)}">
      <div id="join-res" class="stack-sm">
        ${renderJoinMatchesHTML(matches)}
      </div>
    </section>
  `;

  return workspaceShell('Tham gia cuộc bầu cử', body, { tab: 'join', narrow: true });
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

function renderProfile() {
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
      <h3 class="card-title">Tùy chọn tài khoản</h3>
      <div class="row">
        <div>
          <strong style="font-size:14px;font-weight:500;">Xác thực CCCD gắn chip (NFC)</strong>
          <p class="card-desc">Mô phỏng quy trình quét thẻ CCCD cho bản thử nghiệm.</p>
        </div>
        <button class="btn btn-secondary btn-sm" data-go="nfc">Mở mô phỏng NFC</button>
      </div>
      <div class="row" style="padding-top:16px;border-top:1px solid var(--line);">
        <div>
          <strong style="font-size:14px;font-weight:500;">Đăng xuất khỏi phiên hiện tại</strong>
          <p class="card-desc">Xóa mã phiên trên trình duyệt này và quay về trang giới thiệu.</p>
        </div>
        <button class="btn btn-danger-outline btn-sm" data-act="logout">${ICON.logout}<span>Đăng xuất</span></button>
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
  const body = `
    <section class="card stack" style="text-align:center;padding:34px 26px;">
      <div class="success-icon">${ICON.checkLg}</div>
      <div>
        <h2 style="font-size:22px;font-weight:500;">Tạo cuộc bầu cử thành công</h2>
        <p class="card-desc" style="margin-top:8px;">Chia sẻ mã mời dưới đây cho cử tri để tham gia bỏ phiếu.</p>
      </div>
      <div class="code-showcase">
        <span class="code-showcase-label">Mã cuộc bầu cử</span>
        <span class="code-showcase-val">${esc(S.newCode)}</span>
      </div>
      <div class="row" style="justify-content:center;">
        <button class="btn btn-primary" data-act="copy_code" type="button">${ICON.copy}<span>Sao chép mã</span></button>
        <button class="btn btn-secondary" data-act="share_code" type="button">Chia sẻ nội dung mời</button>
      </div>
      <div class="row" style="justify-content:center;padding-top:10px;border-top:1px solid var(--line);">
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
      <div class="code-showcase">
        <span class="code-showcase-label">Mã mời cử tri</span>
        <span class="code-showcase-val">${esc(e.code || '')}</span>
      </div>
      <div class="row">
        <span style="font-size:14px;color:var(--ink-secondary);">Số lượt đã bỏ phiếu: <strong style="font-weight:500;">${e.count || 0} phiếu</strong> (kết quả đang được niêm phong)</span>
        <button class="btn btn-secondary btn-sm" data-act="copy_cur_code">${ICON.copy}<span>Sao chép mã</span></button>
      </div>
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

    <div class="row">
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
        <p class="card-desc" style="margin-top:8px;">Cảm ơn bạn đã tham gia. Hãy lưu mã biên nhận dưới đây để tự kiểm tra lá phiếu sau khi cuộc bầu cử đóng.</p>
      </div>
      <div class="code-showcase">
        <span class="code-showcase-label">Mã biên nhận lá phiếu</span>
        <span class="code-showcase-val">${esc(S.receipt || '—')}</span>
      </div>
      <div class="row" style="justify-content:center;">
        <button class="btn btn-primary" data-act="copy_receipt" type="button">${ICON.copy}<span>Sao chép mã biên nhận</span></button>
        <button class="btn btn-secondary" data-go="home" type="button">Về bảng điều khiển</button>
      </div>
    </section>
  `;

  return workspaceShell('Hoàn tất bỏ phiếu', body, { back: 'home', narrow: true });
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
          <textarea class="textarea" id="sn" rows="5" placeholder="Nguyễn Văn A&#10;Trần Thị B&#10;Lê Văn C"></textarea>
        </div>
        <div class="field" style="max-width:220px;">
          <label class="field-label" for="sm">Số lựa chọn tối đa trên 1 phiếu</label>
          <input class="input" id="sm" type="number" min="1" value="1">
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
        <div><button class="btn btn-primary" data-act="scfg" type="button">Lưu cấu hình mẫu phiếu</button></div>
      </section>`;

  const uploadSection = c.configured
    ? `<section class="card stack">
        <div>
          <h3 class="card-title">2. Tải ảnh phiếu bầu</h3>
          <p class="card-desc">Chọn nhiều ảnh JPG/PNG cùng lúc hoặc một tệp ZIP chứa các ảnh phiếu. Ảnh trùng lặp sẽ tự động bỏ qua.</p>
        </div>
        <label class="dropzone" id="scan-dropzone" for="uf">
          <span style="color:var(--brand);">${ICON.upload}</span>
          <strong>Nhấn để chọn ảnh phiếu hoặc tệp ZIP</strong>
          <span class="field-hint">Kéo thả tệp vào đây · Hỗ trợ .jpg, .png, .zip</span>
          <input id="uf" type="file" accept="image/jpeg,image/png,.zip,application/zip" multiple>
        </label>
        <p class="field-hint" id="upst" style="font-weight:600;color:var(--brand);">${esc(S.upStatus)}</p>
      </section>`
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
        ${c.invalid_list.length ? `
          <details style="padding-top:10px;border-top:1px solid var(--line);">
            <summary>Xem danh sách phiếu không hợp lệ (${c.invalid_list.length}) <span>▾</span></summary>
            ${c.invalid_list.map((p) => `<div class="invalid-item"><strong>${esc(p.fname)}</strong> — ${esc(p.why)}</div>`).join('')}
          </details>
        ` : ''}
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
      <div class="row">
        <button class="btn btn-secondary" data-go="scanm" type="button">Quay lại</button>
        <button class="btn btn-primary" data-act="rsave" type="button">Lưu quyết định</button>
      </div>
    </section>
  `;

  return workspaceShell('Xác minh phiếu bầu', body, { back: 'scanm', narrow: true });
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
        ${(R.invalid_list || []).length ? `
          <details style="padding-top:10px;border-top:1px solid var(--line);">
            <summary>Xem danh sách phiếu không hợp lệ (${R.invalid_list.length}) <span>▾</span></summary>
            ${R.invalid_list.map((p) => `<div class="invalid-item"><strong>${esc(p.fname)}</strong> — ${esc(p.why)}</div>`).join('')}
          </details>
        ` : ''}
      ` : ''}
    </section>

    ${blockchainCardHTML(e.id)}

    <section class="card stack">
      <div>
        <h3 class="card-title">Kiểm chứng gốc Merkle${R.scan ? '' : ' & tra cứu biên nhận'}</h3>
        <p class="card-desc">Gốc Merkle v2 đại diện cho toàn bộ tập lá phiếu đã chốt.</p>
      </div>
      <div class="mono-hash">${esc(R.root)}</div>
      ${R.scan ? '' : `
        <form id="verify-form" class="stack-sm">
          <label class="field-label" for="rc">Tra cứu phiếu của bạn bằng mã biên nhận</label>
          <div class="row" style="align-items:stretch;">
            <input class="input" id="rc" placeholder="Nhập mã biên nhận 10 ký tự..." autocapitalize="characters" style="flex:1;font-family:var(--font-mono);text-transform:uppercase;">
            <button class="btn btn-primary" type="submit">Kiểm tra phiếu</button>
          </div>
          ${S.verifyMsg ? `<div class="alert ${S.verifyOk ? 'ok' : 'danger'}">${esc(S.verifyMsg)}</div>` : ''}
        </form>
      `}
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
        <h3 id="m-title">Xóa vĩnh viễn cuộc bầu cử?</h3>
        <p class="card-desc">Toàn bộ phiếu, ảnh và chuỗi blockchain của <strong>"${esc(e.name)}"</strong> sẽ bị xóa vĩnh viễn và không thể khôi phục.</p>
        <div class="alert warn">Nếu cần lưu bằng chứng kiểm toán, hãy bấm Hủy, mở Kết quả để tải chuỗi (JSON) và lô Merkle trước.</div>
        <div class="row">
          <button class="btn btn-secondary" data-act="modal_close" type="button">Hủy</button>
          <button class="btn btn-primary" data-act="delete_confirm" type="button">Xóa vĩnh viễn</button>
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
  notif: renderNotif,
  me: renderProfile,
  create: renderCreate,
  cevote: renderCreateElectronic,
  created: renderCreated,
  manage_e: renderManageElectronic,
  vote: renderVote,
  done: renderVoteDone,
  scanm: renderScanManage,
  review: renderReview,
  results: renderResults
};

function go(screen) {
  const authedScreens = new Set(['home', 'list', 'join', 'notif', 'me', 'create', 'cevote', 'created', 'manage_e', 'vote', 'done', 'scanm', 'review', 'results']);
  if (authedScreens.has(screen) && !S.authed) {
    S.pendingIntent = screen;
    S.screen = 'login';
  } else {
    S.screen = screen;
  }
  S.err = '';
  S.modal = null;
  render({ animateScreen: true });
  window.scrollTo(0, 0);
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
      await joinByCode($('#code')?.value || '');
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
  }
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
    S.modal = null;
    render();
    return;
  }

  const btn = ev.target.closest(
    '[data-go],[data-act],[data-lp-tab],[data-lp-pick],[data-filter],[data-join],[data-manage-e],[data-scan-open],[data-res],[data-del-ask],[data-type],[data-rm-cand],[data-pick],[data-rv],[data-rl],[data-rk]'
  );
  if (!btn) return;
  const d = btn.dataset;

  if (d.lpTab) { S.lpTab = d.lpTab; updateLandingPreview(true); return; }
  if (d.lpPick !== undefined) { S.lpPick = +d.lpPick; updateLandingPreview(false); return; }
  if (d.filter) { S.filter = d.filter; render({ animateScreen: true }); return; }
  if (d.type) { S.draft.type = d.type; render(); return; }
  if (d.pick !== undefined) { S.pick = +d.pick; render(); return; }

  if (d.go) {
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
      const msg = `Mời tham gia cuộc bầu cử trên KND với mã: ${S.newCode}`;
      if (navigator.share) {
        navigator.share({ title: 'KND – Hệ thống Bầu cử', text: msg }).catch(() => {});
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
        S.err = '';
        render();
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
      S.modal = null;
      toast('Đang xóa cuộc bầu cử…');
      try {
        const r = await api(`/elections/${e.id}`, { method: 'DELETE' });
        S.elections = S.elections.filter((x) => x.id !== e.id);
        go('list');
        toast('Đã xóa cuộc bầu cử' + (r.freed_mb > 1 ? ` (đang dọn ${r.freed_mb} MB ảnh ở nền)` : '.'));
      } catch (err) {
        render();
        toast(err.message);
      }
      break;
    }

    case 'modal_close':
      S.modal = null;
      render();
      break;
  }
});

// Close modal on Escape
document.addEventListener('keydown', (ev) => {
  if (ev.key === 'Escape' && S.modal) {
    S.modal = null;
    render();
  }
});

// ---------- Boot ----------
(async function init() {
  if (TOKEN) {
    try {
      await loadWorkspace();
    } catch (_) {
      setToken('');
    }
  }
  render({ animateScreen: true });
})();
