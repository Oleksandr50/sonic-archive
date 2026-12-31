import languages from "./lang.js?v=0.2.7";
const esc = (v) =>
  String(v ?? "").replace(/[&<>"']/g, (c) => "&#" + c.charCodeAt(0) + ";");
const clock = (n) =>
  Math.floor((n || 0) / 60) +
  ":" +
  String(Math.floor((n || 0) % 60)).padStart(2, "0");
const skin = `
.full{grid-template-columns:minmax(0,1fr)}.full>*{min-width:0}.content .line .art,footer .line .art{height:var(--size,56px);grid-template-columns:minmax(0,1fr);grid-template-rows:minmax(0,1fr)}.art img{min-height:0;min-width:0}.full nav{flex-wrap:wrap;overflow:auto;max-height:28dvh}.full nav section{max-width:100%}.full nav section div{display:flex;flex-wrap:wrap}.full .personal+.line button{max-width:82%;overflow:hidden;text-overflow:ellipsis}@container(max-width:600px){.full nav section+section{padding:0;border:0}.full nav section div button{min-height:32px;padding:0 7px;font-size:12px}.full .line .art{height:42px;width:42px}.full header input[type=search]{order:3;flex:1 0 100%}.full .content .line>small{display:none}.full .content .line>button:not(.flat){padding:0 7px;min-width:30px}.full header .title{min-width:150px}}nav section{flex-shrink:0}nav section+section{padding-left:12px;border-left:1px solid #8885}nav section small{letter-spacing:1.6px;font-size:10px;text-transform:uppercase;margin:0 6px 6px}nav section div{display:flex;gap:4px}dialog{border:none;border-radius:20px;max-width:min(86vw,410px);background:var(--paper);color:var(--ink);box-shadow:0 18px 60px #0006}dialog::backdrop{background:#0007}dialog button{display:block;width:100%;margin:6px 0;overflow:hidden;text-overflow:ellipsis}.personal{display:flex;gap:6px;flex-wrap:wrap;align-items:center}.personal h2{flex:1;font-size:18px}.content .line button[data-id^=star],.content .line button[data-id^=pick]{padding:0 8px;min-width:32px}.content .line .flat{width:0}.content .line button[data-id^=star]{color:var(--accent);font-size:20px}.content .line button[data-id^=star]:hover{color:#15181d}

:host{display:block;color:var(--primary-text-color);font:14px var(--ha-font-family-body,system-ui);--accent:#ee7850;--paper:var(--card-background-color,#202329);--ink:var(--primary-text-color,#ececf1);--dim:var(--secondary-text-color,#9299a5)}

*{box-sizing:border-box}
main{background:var(--paper);color:var(--ink);border-radius:var(--ha-card-border-radius,16px);overflow:hidden;container-type:inline-size}
main.light{--paper:#fffaf6;--ink:#21232a;--dim:#696a72}
main.dark{--paper:#15181d;--ink:#fbf5ee;--dim:#adb1bb}
.full{height:100dvh;border-radius:0;display:grid;grid-template-rows:auto auto 1fr auto;min-height:320px}
header,nav,footer,.line,.controls,.head,.title,.pages{display:flex;align-items:center;gap:12px}
header,footer,.pages{justify-content:space-between}
header,nav,footer,.content{padding:16px clamp(14px,3vw,40px)}
header{flex-wrap:wrap;padding-bottom:8px}
strong{font-size:19px;letter-spacing:-.7px}
b,span,small{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
small{color:var(--dim);margin-top:5px;font-size:12px}
.logo{background:repeating-radial-gradient(circle,#262328 0 2px,#474246 3px 4px);border:4px solid var(--accent);border-radius:100%;width:30px;height:30px;flex-shrink:0}
.content{overflow:auto;min-height:0;padding-top:8px}
h1{font-size:clamp(24px,4vw,36px);letter-spacing:-1.3px;margin:12px 0}
nav{overflow-x:auto;border-bottom:1px solid #8883;gap:5px;flex-shrink:0}
input,button,select{font:inherit;color:inherit;background:color-mix(in srgb,var(--ink) 6%,var(--paper));border:0;border-radius:12px;min-height:38px;max-width:100%;padding:0 12px}
input[type=search]{flex:1;min-width:135px}
select{max-width:190px}
button{cursor:pointer;white-space:nowrap;flex-shrink:0}
button:disabled,input:disabled{opacity:.42;cursor:default}
button:hover:not(:disabled),button.on{background:var(--accent);color:#1b1716}
button.flat{background:none;text-align:left;overflow:hidden;text-overflow:ellipsis;flex:1;min-width:0;padding:4px}
button.flat:hover:not(:disabled){background:#8882;color:var(--ink)}
.head{justify-content:space-between;flex-wrap:wrap}
.tiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(158px,100%),1fr));gap:18px}
.tile{height:auto;padding:0 0 14px;text-align:left;border-radius:16px;overflow:hidden}
.tile b{margin:12px 12px 0}
.line .flat:disabled{opacity:1}
.line{padding:9px 0;border-bottom:1px solid #8882}
.copy{flex:1;min-width:0}
.art{width:var(--size,56px);aspect-ratio:1;flex-shrink:0;border-radius:11px;display:grid;place-items:center;overflow:hidden;background:linear-gradient(125deg,hsl(var(--h) 54% 36%),hsl(calc(var(--h) + 56) 65% 66%));color:#fff}
.art i{width:69%;height:69%;border:1px solid #fff9;border-radius:100%;background:repeating-radial-gradient(circle,#0006 0 2px,#0009 3px 5px);display:grid;place-items:center}
.art i:before{content:'';width:30%;height:30%;background:#ffe5be;border-radius:50%}
.art img{width:100%;height:100%;object-fit:cover}
.tile .art{width:100%;border-radius:0}
.pages{margin:15px 0}
.content .line[aria-current="true"]{background:color-mix(in srgb,var(--accent) 15%,transparent);box-shadow:inset 4px 0 var(--accent);border-radius:9px}
.content .line[aria-current="true"] b{color:var(--accent)}
.content .line[aria-current="true"] b:before{content:'♫  '}
.controls{gap:4px;flex-wrap:wrap}
.controls button{padding:0 10px;min-width:38px}
footer{border-top:1px solid #8884;flex-wrap:wrap}
.now{flex:1;min-width:min(100%,210px)}
.bar{width:100%;accent-color:var(--accent);padding:0;min-height:20px;margin:4px 0}
.vol{width:100px;accent-color:var(--accent);padding:0}
.compact footer{display:grid;padding:15px;gap:10px;grid-template-columns:1fr}
.compact .now{width:100%}
.compact .controls{justify-content:center}
.error{color:var(--accent)}
.dense{--size:38px}
.dense .line{padding:4px 0}
.tablet button{min-height:54px}
.tablet .art{--size:84px}

@container(max-width:600px){header,nav,footer,.content{padding:10px 12px}header{gap:8px}nav{padding-top:0}.tiles{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.controls{justify-content:center;width:100%}.line{gap:7px}.line .art{width:42px}.title{flex:1}footer{gap:6px}.now{flex-basis:100%}select{max-width:150px}.vol{max-width:82px}strong{font-size:17px}.controls button{min-width:34px;padding:0 7px}.full .art{--size:46px}}
`;
class Sonic extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this.cfg = {};
    this.view = "home";
    this.key = "";
    this.offset = 0;
    this.q = "";
    this.seq = 0;
    this.root = this.shadowRoot;
    this.root.addEventListener("click", (e) => this.action(e));
    this.root.addEventListener("change", (e) => this.change(e));
    this.root.addEventListener("input", (e) => {
      if (e.target.type === "search") {
        this.q = e.target.value;
        clearTimeout(this.debounce);
        this.debounce = setTimeout(() => this.go("tracks", "", 0, true), 380);
      }
    });
  }
  setConfig(c) {
    this.cfg = c;
    this.view = this.full ? "home" : "tracks";
    if (this.h) this.init();
  }
  getCardSize() {
    return 4;
  }
  static getStubConfig() {
    return { theme: "auto", technical: false };
  }
  set hass(h) {
    const old = this.h;
    this.h = h;
    if (!old || old.language !== h.language || old.user?.id !== h.user?.id)
      this.init();
    else if (old.states[this.player] !== h.states[this.player]) { this.footer(); if(this.managed && old.states[this.player]?.state !== this.state?.state) this.sessionInfo(); }
  }
  connectedCallback() {
    this.timer = setInterval(() => {
      this.tick();
      if (!document.hidden && Date.now() > (this.pollAt || 0)) {
        this.pollAt = Date.now() + (this.managed ? 2000 : 5000);
        this.sessionInfo();
      }
    }, 1000);
    this.refresh = setInterval(() => {
      if (this.h && this.isConnected && !this.root.activeElement) this.init();
    }, 60000);
    if (this.h) this.init();
  }
  disconnectedCallback() {
    clearInterval(this.timer);
    clearInterval(this.refresh);
    clearTimeout(this.debounce);
    this.seq++;
  }
  text(k) {
    return (
      (languages[
        (this.s?.language && this.s.language !== "auto"
          ? this.s.language
          : this.h.language
        )
          ?.toLowerCase()
          .split(/[-_]/)[0]
      ] || languages.en)[k] ||
      languages.en[k] ||
      k
    );
  }
  btn(id, txt, label = id, disabled = false, on = false) {
    return `<button data-id="${esc(id)}" title="${esc(this.text(label))}" aria-label="${esc(this.text(label))}" ${disabled ? "disabled" : ""} class="${on ? "on" : ""}">${esc(txt)}</button>`;
  }
  async init() {
    let n = ++this.seq;
    try {
      const data = await this.h.callWS({ type: "sonic_archive/browse" });
      if (n !== this.seq) return;
      this.servers = data;
      this.matchKey = null;
      this.s =
        data.find((s) => s.id === (this.cfg.server || this.s?.id)) ||
        (!this.cfg.server && data[0]);
      if (!this.s) {
        this.root.innerHTML = `<style>${skin}</style><main><footer>${this.text("private")}</footer></main>`;
        return;
      }
      if (this.full && !this.s.menu.includes(this.view) && !this.q) {
        this.view = this.s.menu[0];
        this.offset = 0;
        this.key = "";
      }
      this.prefKey = `sonic024:${this.h.user?.id}:${this.s.id}`;
      try {
        this.pref = JSON.parse(localStorage.getItem(this.prefKey) || "{}");
      } catch {
        this.pref = {};
      }
      this.tv = this.s.players.includes(this.pref.tv) ? this.pref.tv : "";
      this.effect = this.s.effects?.includes(this.pref.effect)
        ? this.pref.effect
        : this.s.effects?.[0] || "";
      this.rotate = !!this.pref.rotate;
      this.player =
        this.s.players.find(
          (p) =>
            p ===
            (this.player ||
              this.cfg.player ||
              this.pref.player ||
              this.s.player),
        ) ||
        this.s.players[0] ||
        "";
      this.render();
      if (this.full) this.load();
    } catch {
      this.error();
    }
  }
  art(row = {}) {
    const hue =
      [...String(row.title || "Sonic")].reduce(
        (a, c) => a + c.charCodeAt(0) * 13,
        0,
      ) % 360;
    return `<div class="art" style="--h:${hue}">${row.thumbnail && row.thumbnail.startsWith("/api/") ? `<img alt="" loading="lazy" src="${esc(row.thumbnail)}">` : "<i></i>"}</div>`;
  }
  render() {
    const t = (k) => this.text(k);
    this.root.innerHTML = `<style>${skin}</style><main style="--size:${Math.max(32, Math.min(140, Number(this.cfg.cover_size) || 56))}px" class="${this.full ? "full" : "compact"} ${["dark", "light"].includes(this.cfg.theme) ? this.cfg.theme : ""} ${this.cfg.dense ? "dense" : ""} ${this.cfg.tablet ? "tablet" : ""}"><header><div class="title"><div class="logo"></div><strong>Sonic Archive</strong></div>${this.full ? `<input type="search" value="${esc(this.q)}" placeholder="${t("search")}">` : ""}<select aria-label="${t("server")}" id="server">${this.servers.map((s) => `<option value="${esc(s.id)}" ${this.s.id === s.id ? "selected" : ""}>${esc(s.title)}</option>`).join("")}</select>${this.full ? "" : this.btn("library", "↗ " + t("library"))}</header>${
      this.full
        ? `<nav>${["library", "music"]
            .map((group) => {
              const tabs = this.s.menu.filter(
                (k) =>
                  [
                    "queue",
                    "playlists",
                    "favorites",
                    "history",
                    "sonic_likes",
                  ].includes(k) ===
                  (group === "music"),
              );
              return tabs.length
                ? `<section><small>${t(group)}</small><div>${tabs.map((v) => this.btn(v, t(v), v, false, v === this.view)).join("")}</div></section>`
                : "";
            })
            .join("")}</nav><div class="content"></div>`
        : ""
    }<footer></footer></main>`;
    this.footer();
  }
  get state() {
    return this.h.states[this.player];
  }
  get features() {
    return this.state?.attributes.supported_features || 0;
  }
  get native() {
    return this.s.queue === "native" && this.features & 2097152;
  }
  highlight() {
    const active=this.managed && this.info;
    for (const row of this.root.querySelectorAll('.content [data-track]')) {
      const current=this.kind==='queue' ? Number(row.dataset.number)===active?.index : row.dataset.track===active?.track;
      if(current) row.setAttribute('aria-current','true'); else row.removeAttribute('aria-current');
    }
  }
  async sessionInfo() {
    if (!this.s || !this.player || this.checking) return;
    this.checking = true;
    try {
      const server = this.s.id,
        player = this.player;
      const data = await this.h.callWS({
        type: "sonic_archive/browse",
        server,
        kind: "sessions",
      });
      if (this.s.id !== server || this.player !== player) return;
      const info = data[player];
      this.sampleAt = performance.now();
      if(info && this.info && this.managed && JSON.stringify({...info,position:0}) === JSON.stringify({...this.info,position:0})) {
        this.info=info;this.tick();return;
      }
      if (
        JSON.stringify(info) !== JSON.stringify(this.info) ||
        this.managed !== !!info
      ) {
        const refresh=this.info?.revision!==info?.revision || this.info?.total!==info?.total;
        this.info = info;
        this.managed = !!info;
        if(this.view==='queue' && refresh){this.offset=0;this.load();}
        else this.highlight();
        this.footer();
      }
    } catch {
    } finally {
      this.checking = false;
    }
  }
  tick() {
    const a = this.state?.attributes;
    if (!a) return;
    const session = this.managed && this.info;
    let p = session ? session.position + (session.running ? (performance.now()-this.sampleAt)/1000 : 0) : a.media_position;
    const pos = this.root.querySelector("#seek");
    if (!pos || pos === this.root.activeElement || p == null) return;
    if (!session && this.state.state === "playing" && a.media_position_updated_at)
      p += Math.max(
        0,
        (Date.now() - Date.parse(a.media_position_updated_at)) / 1000,
      );
    const duration = session?.duration || a.media_duration || this.track?.duration;
    if (!Number.isFinite(p)) return;
    p = Math.max(0, duration ? Math.min(duration,p) : p);
    pos.hidden = !duration;
    if (duration) {
      pos.max = duration;
      pos.value = p;
    }
    this.root.querySelector("#time").textContent =
      clock(p) + (duration ? " / " + clock(duration) : "");
  }
  footer() {
    const f = this.root.querySelector("footer");
    if (!f || !this.s) return;
    const t = (k) => this.text(k),
      a = this.state?.attributes || {},
      playing = this.state?.state === "playing";
    const matchKey = JSON.stringify([
      this.s.id,
      this.player,
      a.media_title,
      a.media_artist,
    ]);
    if (this.matchKey !== matchKey) {
      this.matchKey = matchKey;
      this.track = null;
      if (a.media_title && a.media_artist)
        this.h
          .callWS({
            type: "sonic_archive/browse",
            server: this.s.id,
            kind: "tracks",
            q: String(a.media_title).slice(0, 128),
          })
          .then((data) => {
            if (this.matchKey !== matchKey) return;
            const found = data.items.filter(
              (r) => r.title === a.media_title && r.artist === a.media_artist,
            );
            if (found.length === 1) {
              this.track = found[0];
              this.footer();
            }
          })
          .catch(() => {});
    }
    const row = this.track || {};
    const mode = this.managed && this.info || a;
    const control = (key, icon, flag, on = false) =>
      (this.features & flag ||
        (this.managed && ["next", "prev", "stop", "shuffle", "repeat"].includes(key))) &&
      !this.cfg.hidden?.includes(key)
        ? this.btn(key, icon, key, false, on)
        : "";
    f.innerHTML = `<div class="line now">${this.art({ title: a.media_title, thumbnail: row.thumbnail || a.entity_picture })}<div class="copy"><b>${esc((this.managed && this.info?.title) || a.media_title || t("idle"))}</b><small>${esc(a.media_artist || this.s.title)}</small>${this.cfg.technical && row.codec ? `<small>${esc(row.codec)} · ${Number(row.rate) || 0} Hz</small>` : ""}<input type="range" id="seek" class="bar" aria-label="${t("seek")}" min="0" max="${Number(a.media_duration) || 1}" value="0" ${this.features & 2 && a.media_duration ? "" : "disabled"}><small id="time"></small></div></div><div class="controls">${control("prev", "◀◀", 16)}${playing ? control("pause", "Ⅱ", 1, true) : control("play", "▶", 16384)}${control("next", "▶▶", 32)}${control("stop", "■", 4096)}${control("shuffle", "⤨", 32768, mode.shuffle)}${control("repeat", mode.repeat === "one" ? "↻1" : "↻", 262144, mode.repeat && mode.repeat !== "off")}${control("mute", "◖", 8, a.is_volume_muted)}${this.features & 4 ? `<input aria-label="${t("volume")}" type="range" class="vol" id="volume" min="0" max="100" value="${Math.round((a.volume_level || 0) * 100)}">` : ""}</div><select id="player" aria-label="${t("player")}">${this.s.players.length ? this.s.players.map((p) => `<option value="${esc(p)}" ${p === this.player ? "selected" : ""}>${esc(this.h.states[p]?.attributes.friendly_name || p)}</option>`).join("") : `<option>${t("none")}</option>`}</select><small class="error"></small>`;
    if (this.managed && this.info)
      f.insertAdjacentHTML(
        "beforeend",
        `<small style="width:100%">${t("queue")} ${this.info.index}/${this.info.total} · ${esc(this.info.title)} ${esc(this.info.effect)}</small>`,
      );
    if (this.s.effects?.length) {
      const option = (v, label, selected) =>
        `<option value="${esc(v)}" ${v === selected ? "selected" : ""}>${esc(label)}</option>`;
      f.insertAdjacentHTML(
        "beforeend",
        `<div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;width:100%;min-width:0"><label>${t("tv")} <select id="tv" style="max-width:180px">${option("", t("off"), this.tv)}${this.s.players.map((v) => option(v, this.h.states[v]?.attributes.friendly_name || v, this.tv)).join("")}</select></label>${this.tv ? `<select id="effect" aria-label="${t("effect")}">${this.s.effects.map((v) => option(v, v, this.effect)).join("")}</select><label><input id="rotate" type="checkbox" ${this.rotate ? "checked" : ""}> ${t("rotate")}</label>` : ""}${this.managed && this.info?.tv ? this.btn("video_off", t("videoOff"), "videoOff") : ""}</div>`,
      );
    }
    this.tick();
  }
  error() {
    const el = this.root.querySelector(".error");
    if (el) el.textContent = this.text("failed");
    else this.root.textContent = this.text("failed");
  }
  go(view, key = "", offset = 0, search = false) {
    this.view = view;
    this.key = key;
    this.offset = offset;
    if (!search) {
      this.q = "";
      this.render();
    } else {
      this.root
        .querySelectorAll("nav button")
        .forEach((b) => b.classList.toggle("on", b.dataset.id === view));
    }
    this.load();
  }
  personal(op, values = {}) {
    return this.h.callWS({
      type: "sonic_archive/browse",
      server: this.s.id,
      op,
      ...values,
    });
  }
  async editList(id) {
    const t = (k) => this.text(k);
    const [op, num] = id.split(":");
    const track = this.data?.items?.[Number(num)]?.id;
    const key = this.key.slice(3);
    if (op === "star") {
      await this.personal("favorite", { track });
    }
    if (op === "newList" || op === "rename") {
      const name = window
        .prompt(t(op), op === "rename" ? this.titleText : "")
        ?.trim();
      if (!name) return;
      await this.personal(op === "rename" ? "rename" : "create", { name, key });
      if (op === "rename") this.titleText = name;
    }
    if (op === "remove") {
      if (!window.confirm(t("remove"))) return;
      await this.personal("delete", { key });
      this.go("playlists");
      return;
    }
    if (op === "pick") {
      const server = this.s.id;
      const data = await this.personal("list", { track });
      if (server !== this.s.id) return;
      const dlg = document.createElement("dialog");
      dlg.innerHTML = `<strong>${t("pick")}</strong>${data.lists.map((x, i) => this.btn("choose" + i, (x.selected ? "✓ " : "") + x.title, "pick", false, x.selected)).join("")}${this.btn("newList", "+ " + t("newList"))}${this.btn("close", t("close"))}`;
      this.root.querySelector("main").append(dlg);
      dlg.onclose = () => dlg.remove();
      dlg.addEventListener("click", async (e) => {
        e.stopPropagation();
        const k = e.target.closest("button")?.dataset.id;
        if (!k) return;
        dlg.close();
        if (k === "close" || server !== this.s.id) return;
        try {
          if (k === "newList") {
            const name = window.prompt(t("newList"))?.trim();
            if (!name) return;
            await this.personal("create", { name, track });
          } else
            await this.personal("toggle", {
              key: data.lists[Number(k.slice(6))].id,
              track,
            });
          await this.load();
        } catch {
          this.error();
        }
      });
      dlg.showModal();
      return;
    }
    await this.load();
  }
  async load() {
    const n = ++this.seq;
    const el = this.root.querySelector(".content");
    if (!el) return;
    const t = (k) => this.text(k);
    el.textContent = t("loading");
    el.scrollTop = 0;
    const kind =
      this.view === "home"
        ? this.s.menu.includes("albums")
          ? "albums"
          : "tracks"
        : this.view;
    this.kind = kind;
    if (kind === "queue") {
      try {
        const d=await this.h.callWS({type:'sonic_archive/browse',server:this.s.id,kind:'queue',key:this.player||'',offset:this.offset});
        if(n!==this.seq)return;
        this.data=d;
        const end=d.offset+d.items.length;
        el.innerHTML=`<div class="head"><h1>${t('queue')} · ${d.total}</h1>${this.btn('refresh','↺')}</div>` + (d.total ? d.items.map((r,i)=>`<div class="line" data-number="${i+d.offset+1}" data-track="${esc(r.id)}" ${i+d.offset===d.index?'aria-current="true"':''}><small>${i+d.offset+1}</small><button class="flat" data-id="jump:${i+d.offset}"><b>${esc(r.title||'—')}</b><small>${esc([r.artist,r.album].filter(Boolean).join(' · '))}</small></button><small>${clock(r.duration)}</small>${this.btn('jump:'+(i+d.offset),'▶','play')}</div>`).join('')+`<div class="pages">${this.btn('less','←','prev',!d.offset)}<small>${d.offset+1}–${end} / ${d.total}</small>${this.btn('more','→','next',end>=d.total)}</div>` : `<p>${t('empty')}</p>`);
      } catch {if(n===this.seq)el.textContent=t('failed');}
      return;
    }
    try {
      const mine = await this.personal("list");
      if (n !== this.seq) return;
      const local = kind === "playlists" && this.key.startsWith("ha:");
      const rootList = kind === "playlists" && !this.key;
      const remote = this.s.sections.includes("playlists");
      const d =
        local || kind === "favorites"
          ? await this.personal("read", {
              key: local ? this.key.slice(3) : "favorites",
              offset: this.offset,
            })
          : rootList && !remote
            ? { items: [], folders: true, total: 0, offset: 0 }
            : await this.h.callWS({
                type: "sonic_archive/browse",
                server: this.s.id,
                kind,
                key: this.key,
                q: this.q,
                offset: this.offset,
              });
      if (n !== this.seq) return;
      this.data = d;
      this.mine = mine;
      const top = rootList
        ? `<div class="personal"><h2>${t("local")}</h2>${this.btn("newList", "+ " + t("newList"))}</div><p>${t("hint")}</p>${mine.lists.map((x, i) => `<div class="line">${this.btn("local:" + i, x.title, "open")}<small>${x.count}</small></div>`).join("")}${remote ? `<h2>${t("remote")}</h2>` : ""}`
        : local
          ? `<div class="personal">${this.btn("rename", t("rename"))}${this.btn("remove", t("remove"))}</div>`
          : "";
      if (rootList && !remote) {
        el.innerHTML = top;
        this.footer();
        return;
      }
      let next = d.offset + d.items.length;
      const folderBar =
        kind === "folders"
          ? `<div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center">${this.btn("folderPlay", "▶ " + t("playFolder"), "playFolder", !this.player)}${this.btn("folderTree", "▶ " + t("recursive"), "recursive", !this.player)}${(d.breadcrumbs || []).map((r, i) => this.btn("crumb:" + i, r.title, "folders")).join("")}</div>`
          : "";
      el.innerHTML = `${top}${folderBar}<div class="head"><h1>${this.key ? this.btn("back", "←", "prev") + " " + esc(this.titleText) : t(this.view)} <small>${t(d.folders || kind === "folders" ? kind : "tracks")} · ${d.total}</small></h1>${!d.folders && d.total && kind !== "folders" ? this.btn("all", "▶ " + t("play")) : ""}${this.btn("refresh", "↺")}</div><div class="${d.folders || (kind === "folders" && d.items.every((r) => r.type === "folder")) ? "tiles" : ""}">${d.items.map((r, i) => (d.folders || r.type === "folder" ? `<button class="tile" data-id="item:${i}">${this.art(r)}<b>${esc(r.title)}</b></button>` : `<div class="line" data-track="${esc(r.id)}">${this.art(r)}<button class="flat" data-id="item:${i}" ${this.player ? "" : "disabled"}><b>${esc(r.title || "—")}</b><small>${esc([r.artist, r.album].filter(Boolean).join(" · "))}</small>${this.cfg.technical ? `<small>${esc([r.codec, r.bitrate ? Math.round(r.bitrate / 1000) + " kbps" : "", r.rate ? r.rate + " Hz" : "", r.channels ? r.channels + " ch" : ""].filter(Boolean).join(" · "))}</small>` : ""}</button><small>${clock(r.duration)}</small>${kind === "audiobooks" ? "" : this.btn("star:" + i, mine.favorites.includes(r.id) ? "♥" : "♡", "favorites")}${kind === "audiobooks" ? "" : this.btn("pick:" + i, "+", "pick")}${this.native ? this.btn("add:" + i, "+", "add") : ""}${this.btn("item:" + i, "▶", "play", !this.player)}</div>`)).join("") || t(kind === "favorites" ? "star" : local ? "hint" : "empty")}</div><div class="pages">${this.btn("less", "←", "prev", !d.offset)}<small>${d.total ? d.offset + 1 : 0}–${next} / ${d.total}</small>${this.btn("more", "→", "next", next >= d.total)}</div>`;
      this.highlight();
      this.footer();
    } catch {
      if (n === this.seq) el.textContent = t("failed");
    }
  }
  async call(service, args = {}) {
    if (!this.player) return;
    try {
      await this.h.callService("media_player", service, {
        entity_id: this.player,
        ...args,
      });
    } catch {
      this.error();
    }
  }
  savePrefs() {
    try {
      localStorage.setItem(
        this.prefKey,
        JSON.stringify({
          tv: this.tv,
          effect: this.effect,
          rotate: this.rotate,
          player: this.player,
        }),
      );
    } catch {}
  }
  videoOptions() {
    return this.tv && this.effect
      ? { tv: this.tv, effect: this.effect, rotate: this.rotate }
      : {};
  }
  async launch(kind, key, append = false, recursive = false, start = "") {
    if (this.pending) return;
    this.pending = true;
    const note = this.root.querySelector(".error");
    if (note) note.textContent = this.text("preparing");
    try {
      const opts = append || kind === "queue" || kind === "audiobooks" || key.startsWith("b-") ? {} : this.videoOptions();
      await this.h.callService("sonic_archive", "play", {
        server: this.s.id,
        player: this.player,
        key,
        kind,
        append,
        recursive,
        ...(!append ? {start, search: this.q || ""} : {}),
        ...opts,
      });
      if (!append && kind!=="queue") {this.managed = true; this.info = null;}
      this.footer();
      this.sessionInfo();
    } catch {
      this.error();
    } finally {
      this.pending = false;
    }
  }
  change(e) {
    let { id, value } = e.target;
    if (["tv", "effect", "rotate"].includes(id)) {
      this[id] = id === "rotate" ? e.target.checked : value;
      this.savePrefs();
      this.footer();
      return;
    }
    if (id === "player") {
      this.player = value;
      this.managed = false;
      this.info = null;
      this.savePrefs();
      this.sessionInfo();
      this.footer();
      if (this.full) this.load();
    }
    if (id === "server") {
      this.s = this.servers.find((s) => s.id === value);
      this.player = "";
      this.managed = false;
      this.info = null;
      this.key = "";
      this.view = "home";
      this.q = "";
      this.offset = 0;
      this.init();
    }
    if (id === "volume")
      this.call("volume_set", { volume_level: +value / 100 });
    if (id === "seek") this.call("media_seek", { seek_position: +value });
  }
  async action(e) {
    const id = e.target.closest("button")?.dataset.id;
    if (!id) return;
    const a = this.state?.attributes || {};
    if (id.startsWith("local:")) {
      const list = this.mine.lists[Number(id.split(":")[1])];
      this.titleText = list.title;
      this.go("playlists", "ha:" + list.id);
      return;
    }
    if (/^(star:|pick:|newList$|rename$|remove$)/.test(id)) {
      try {
        await this.editList(id);
      } catch {
        this.error();
      }
      return;
    }
    if (id === "library") {
      history.pushState(null, "", "/sonic-archive");
      window.dispatchEvent(new Event("location-changed"));
      return;
    }
    if (id.startsWith("jump:")) return this.launch("queue",this.data.revision+":"+id.slice(5));
    if (id === "refresh") {
      this.init();
      return;
    }
    if (id === "folderPlay" || id === "folderTree")
      return this.launch("folders", this.key, false, id === "folderTree");
    if (id.startsWith("crumb:")) {
      const r = this.data.breadcrumbs[Number(id.split(":")[1])];
      this.titleText = r.title;
      this.go("folders", r.id);
      return;
    }
    if (id === "back") {
      const parent = this.view === "folders" && this.data?.breadcrumbs?.at(-2);
      if (parent) this.titleText = parent.title;
      this.go(this.view, parent?.id || "");
      return;
    }
    if (id === "less" || id === "more") {
      this.go(
        this.view,
        this.key,
        Math.max(0, this.offset + (id === "more" ? 1 : -1) * this.s.page),
        true,
      );
      return;
    }
    if (id.includes(":") || id === "all") {
      const r = this.data.items[Number(id.split(":")[1])];
      if (id !== "all" && (this.data.folders || r.type === "folder")) {
        this.titleText = r.title;
        this.go(this.kind, r.id);
        return;
      }
      if (id.startsWith("add:")) return this.launch("tracks",r.id,true);
      return this.launch(this.kind,this.key || "",false,false,id === "all" ? "" : r.id);
    }
    if (this.managed && ["next", "prev", "stop", "video_off", "shuffle", "repeat"].includes(id)) {
      try {
        await this.h.callService("sonic_archive", "sequence", {
          server: this.s.id,
          player: this.player,
          command: id,
        });
        if (id === "stop") this.managed = false;
        this.footer();
        this.sessionInfo();
      } catch {
        this.error();
      }
      return;
    }
    const commands = {
      prev: "media_previous_track",
      next: "media_next_track",
      play: "media_play",
      pause: "media_pause",
      stop: "media_stop",
    };
    if (commands[id]) this.call(commands[id]);
    else if (id === "mute")
      this.call("volume_mute", { is_volume_muted: !a.is_volume_muted });
    else if (id === "shuffle")
      this.call("shuffle_set", { shuffle: !a.shuffle });
    else if (id === "repeat")
      this.call("repeat_set", {
        repeat: { all: "one", one: "off" }[a.repeat] || "all",
      });
    else this.go(id);
  }
}
class Full extends Sonic {
  constructor() {
    super();
    this.full = true;
  }
}
if (!customElements.get("sonic-library"))
  customElements.define("sonic-library", Full);
if (!customElements.get("sonic-player")) {
  customElements.define("sonic-player", Sonic);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "sonic-player",
    name: "Sonic Archive",
    preview: true,
  });
}
