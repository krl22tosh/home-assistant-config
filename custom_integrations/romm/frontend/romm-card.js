class RommCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._config = {};
    this._hass = null;
    this._platforms = [];
    this._roms = [];
    this._total = 0;
    this._rawOffset = 0;
    this._selectedPlatform = "";
    this._favouriteOnly = false;
    this._search = "";
    this._loading = true;
    this._loadingMore = false;
    this._error = null;
    this._activeGame = null;
    this._initialized = false;
    this._searchTimer = null;
  }

  setConfig(config) {
    this._config = {
      title: config.title || "RomM Arcade",
      platform_id: config.platform_id || "",
      max_items: config.max_items || 48,
      ...config,
    };
    this._selectedPlatform = String(this._config.platform_id || "");
    if (this._hass && !this._initialized) {
      this._init();
    }
  }

  set hass(hass) {
    this._hass = hass;
    if (!this._initialized) {
      this._init();
    }
  }

  getCardSize() {
    return 8;
  }

  getGridOptions() {
    return {
      columns: "full",
      rows: "auto",
    };
  }

  static getStubConfig() {
    return {
      title: "RomM Arcade",
      max_items: 48,
    };
  }

  async _init() {
    this._initialized = true;
    this._renderShell();
    try {
      const platRes = await this._hass.callApi("GET", "romm/platforms");
      this._platforms = platRes.platforms || [];
      this._renderPlatforms();
    } catch {
      // Handled when loading ROMs
    }
    await this._loadRoms(false);
  }

  async _loadRoms(append = false) {
    if (append) {
      this._loadingMore = true;
    } else {
      this._loading = true;
      this._rawOffset = 0;
    }
    this._renderGrid();

    const limit = Number(this._config.max_items) || 48;
    const params = new URLSearchParams({
      limit: String(limit),
      offset: String(this._rawOffset),
    });
    if (this._selectedPlatform) {
      params.set("platform_id", this._selectedPlatform);
    }
    if (this._favouriteOnly) {
      params.set("favourite_only", "true");
    }
    if (this._search.trim()) {
      params.set("search", this._search.trim());
    }

    try {
      const res = await this._hass.callApi("GET", `romm/roms?${params.toString()}`);
      const items = res.items || [];
      this._total = Number(res.total ?? items.length);
      this._roms = append ? [...this._roms, ...items] : items;
      this._rawOffset =
        res.raw_offset !== undefined
          ? Number(res.raw_offset)
          : this._roms.length;
      this._error = null;
    } catch (err) {
      if (!append) {
        this._roms = [];
      }
      this._error = err?.message || "Failed to load ROMs.";
    } finally {
      this._loading = false;
      this._loadingMore = false;
      this._renderGrid();
    }
  }

  async _launchGame(rom) {
    if (!rom.playable) {
      alert(`No EmulatorJS core mapped for "${rom.platform_name || rom.platform_slug}".`);
      return;
    }
    this._activeGame = { name: rom.name, playerUrl: null, loading: true };
    this._renderPlayer();

    try {
      const res = await this._hass.callApi("GET", `romm/launch/${rom.id}`);
      this._activeGame = {
        name: res.name || rom.name,
        playerUrl: res.player_url,
        loading: false,
      };
      this._renderPlayer();
    } catch (err) {
      this._activeGame = null;
      this._renderPlayer();
      alert(`Failed to launch game: ${err?.message || err}`);
    }
  }

  _closePlayer() {
    if (document.fullscreenElement) {
      document.exitFullscreen().catch(() => {});
    }
    this._activeGame = null;
    this._renderPlayer();
  }

  _toggleFullscreen() {
    const overlay = this.shadowRoot.querySelector("#player-overlay");
    if (!overlay) return;
    if (!document.fullscreenElement) {
      overlay.requestFullscreen?.().catch(() => {});
    } else {
      document.exitFullscreen?.().catch(() => {});
    }
  }

  _renderShell() {
    this.shadowRoot.innerHTML = `
      <style>
        :host {
          display: block;
          width: 100%;
        }
        ha-card {
          padding: 16px;
          display: flex;
          flex-direction: column;
          gap: 12px;
        }
        .top {
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          gap: 10px;
        }
        .title {
          font-size: 1.2rem;
          font-weight: 700;
          margin-right: auto;
        }
        .count {
          font-size: 0.85rem;
          color: var(--secondary-text-color);
        }
        .search-input {
          flex: 1 1 200px;
          max-width: 320px;
          padding: 8px 14px;
          border-radius: 999px;
          border: 1px solid var(--divider-color, rgba(255,255,255,0.18));
          background: var(--primary-background-color, rgba(0,0,0,0.2));
          color: var(--primary-text-color, inherit);
          font-size: 0.9rem;
          outline: none;
        }
        .search-input:focus {
          border-color: var(--primary-color, #03a9f4);
        }
        .platforms {
          display: flex;
          gap: 8px;
          overflow-x: auto;
          padding-bottom: 4px;
          scrollbar-width: none;
          -webkit-overflow-scrolling: touch;
        }
        .platforms::-webkit-scrollbar {
          display: none;
        }
        .chip {
          flex: 0 0 auto;
          padding: 6px 13px;
          border-radius: 999px;
          border: 1px solid var(--divider-color, rgba(255,255,255,0.15));
          background: var(--secondary-background-color, rgba(255,255,255,0.05));
          color: var(--primary-text-color, inherit);
          font-size: 0.82rem;
          font-weight: 500;
          cursor: pointer;
          -webkit-tap-highlight-color: transparent;
        }
        .chip.active {
          background: var(--primary-color, #03a9f4);
          border-color: var(--primary-color, #03a9f4);
          color: #fff;
        }
        .chip.fav.active {
          background: #d97706;
          border-color: #d97706;
          color: #fff;
        }
        .grid {
          display: grid;
          grid-template-columns: repeat(auto-fill, minmax(135px, 1fr));
          gap: 14px;
        }
        @media (min-width: 768px) {
          .grid {
            grid-template-columns: repeat(auto-fill, minmax(165px, 1fr));
          }
        }
        .item {
          cursor: pointer;
          border-radius: 12px;
          overflow: hidden;
          background: var(--secondary-background-color, rgba(255,255,255,0.04));
          border: 1px solid var(--divider-color, rgba(255,255,255,0.08));
          display: flex;
          flex-direction: column;
          transition: transform 0.14s ease;
          -webkit-tap-highlight-color: transparent;
        }
        .item:active {
          transform: scale(0.97);
        }
        .cover {
          position: relative;
          width: 100%;
          aspect-ratio: 3 / 4;
          background: rgba(0,0,0,0.25);
          display: flex;
          align-items: center;
          justify-content: center;
          overflow: hidden;
        }
        .cover img {
          width: 100%;
          height: 100%;
          object-fit: cover;
        }
        .badge {
          position: absolute;
          top: 6px;
          left: 6px;
          background: rgba(0,0,0,0.72);
          color: #fff;
          font-size: 0.68rem;
          font-weight: 600;
          padding: 2px 6px;
          border-radius: 5px;
        }
        .fav-badge {
          position: absolute;
          top: 6px;
          right: 6px;
          background: rgba(0,0,0,0.72);
          color: #fbbf24;
          font-size: 0.8rem;
          padding: 2px 6px;
          border-radius: 5px;
        }
        .meta {
          padding: 8px 10px;
          display: flex;
          flex-direction: column;
          gap: 2px;
        }
        .name {
          font-size: 0.85rem;
          font-weight: 600;
          line-height: 1.25;
          display: -webkit-box;
          -webkit-line-clamp: 2;
          -webkit-box-orient: vertical;
          overflow: hidden;
        }
        .sub {
          font-size: 0.72rem;
          color: var(--secondary-text-color);
        }
        .footer {
          display: flex;
          justify-content: center;
          padding-top: 6px;
        }
        .load-more {
          padding: 9px 20px;
          border-radius: 999px;
          border: 1px solid var(--primary-color, #03a9f4);
          background: transparent;
          color: var(--primary-color, #03a9f4);
          font-weight: 600;
          font-size: 0.88rem;
          cursor: pointer;
        }
        .status {
          text-align: center;
          padding: 28px;
          color: var(--secondary-text-color);
        }
        .player-overlay {
          display: none;
          position: fixed;
          inset: 0;
          z-index: 9999;
          background: #0b0e14;
          flex-direction: column;
        }
        .player-overlay.open {
          display: flex;
        }
        .player-bar {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 8px;
          padding: 8px 12px;
          background: #111827;
          color: #f8fafc;
        }
        .btn {
          padding: 6px 12px;
          border-radius: 8px;
          border: 1px solid rgba(255,255,255,0.2);
          background: rgba(255,255,255,0.1);
          color: #fff;
          cursor: pointer;
          font-weight: 600;
        }
        .btn-danger {
          background: #dc2626;
          border-color: #dc2626;
        }
        iframe {
          flex: 1;
          width: 100%;
          height: 100%;
          border: none;
        }
      </style>
      <ha-card>
        <div class="top">
          <div class="title">${this._escape(this._config.title)}</div>
          <span id="rom-count" class="count"></span>
          <input id="search-input" class="search-input" type="search" placeholder="Search games..." />
        </div>
        <div id="platforms" class="platforms"></div>
        <div id="grid-container"></div>
        <div id="footer" class="footer"></div>
      </ha-card>
      <div id="player-overlay" class="player-overlay">
        <div class="player-bar">
          <span id="player-title" style="font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;"></span>
          <div style="display:flex;gap:8px;flex-shrink:0;">
            <button id="fs-btn" class="btn">Fullscreen</button>
            <button id="close-btn" class="btn btn-danger">Exit</button>
          </div>
        </div>
        <div id="player-body" style="flex:1;display:flex;"></div>
      </div>
    `;

    this.shadowRoot
      .querySelector("#search-input")
      .addEventListener("input", (e) => {
        this._search = e.target.value;
        clearTimeout(this._searchTimer);
        this._searchTimer = setTimeout(() => this._loadRoms(false), 300);
      });

    this.shadowRoot
      .querySelector("#close-btn")
      .addEventListener("click", () => this._closePlayer());
    this.shadowRoot
      .querySelector("#fs-btn")
      .addEventListener("click", () => this._toggleFullscreen());
  }

  _renderPlatforms() {
    const container = this.shadowRoot.querySelector("#platforms");
    if (!container) return;

    container.innerHTML = "";

    const favBtn = document.createElement("button");
    favBtn.className = `chip fav ${this._favouriteOnly ? "active" : ""}`;
    favBtn.textContent = "★ Favorites";
    favBtn.onclick = () => {
      this._favouriteOnly = !this._favouriteOnly;
      this._renderPlatforms();
      this._loadRoms(false);
    };
    container.appendChild(favBtn);

    const allBtn = document.createElement("button");
    allBtn.className = `chip ${this._selectedPlatform === "" ? "active" : ""}`;
    allBtn.textContent = "All Platforms";
    allBtn.onclick = () => {
      this._selectedPlatform = "";
      this._favouriteOnly = false;
      this._renderPlatforms();
      this._loadRoms(false);
    };
    container.appendChild(allBtn);

    for (const p of this._platforms) {
      const btn = document.createElement("button");
      btn.className = `chip ${
        String(this._selectedPlatform) === String(p.id) ? "active" : ""
      }`;
      btn.textContent = `${p.name} (${p.rom_count || 0})`;
      btn.onclick = () => {
        this._selectedPlatform = String(p.id);
        this._favouriteOnly = false;
        this._renderPlatforms();
        this._loadRoms(false);
      };
      container.appendChild(btn);
    }
  }

  _renderGrid() {
    const container = this.shadowRoot.querySelector("#grid-container");
    const countEl = this.shadowRoot.querySelector("#rom-count");
    const footerEl = this.shadowRoot.querySelector("#footer");
    if (!container) return;

    if (countEl) {
      countEl.textContent = this._total ? `${this._roms.length} / ${this._total}` : "";
    }

    if (this._loading) {
      container.innerHTML = `<div class="status">Loading ROMs...</div>`;
      if (footerEl) footerEl.innerHTML = "";
      return;
    }
    if (this._error) {
      container.innerHTML = `<div class="status">${this._escape(this._error)}</div>`;
      if (footerEl) footerEl.innerHTML = "";
      return;
    }
    if (!this._roms.length) {
      container.innerHTML = `<div class="status">No ROMs found.</div>`;
      if (footerEl) footerEl.innerHTML = "";
      return;
    }

    const grid = document.createElement("div");
    grid.className = "grid";

    for (const rom of this._roms) {
      const item = document.createElement("div");
      item.className = "item";
      item.onclick = () => this._launchGame(rom);
      item.innerHTML = `
        <div class="cover">
          ${
            rom.cover_url
              ? `<img src="${this._escape(rom.cover_url)}" loading="lazy" alt="${this._escape(rom.name)}" />`
              : `<span style="font-size:2rem;opacity:0.4;">🎮</span>`
          }
          <span class="badge">${this._escape(rom.platform_slug || rom.platform_name || "")}</span>
          ${rom.is_favourite ? `<span class="fav-badge" title="Favorited">★</span>` : ""}
        </div>
        <div class="meta">
          <div class="name">${this._escape(rom.name)}</div>
          <div class="sub">${rom.playable ? "Tap to Play" : "Unsupported core"}</div>
        </div>
      `;
      grid.appendChild(item);
    }

    container.innerHTML = "";
    container.appendChild(grid);

    if (footerEl) {
      footerEl.innerHTML = "";
      if (this._roms.length < this._total) {
        const moreBtn = document.createElement("button");
        moreBtn.className = "load-more";
        moreBtn.textContent = this._loadingMore ? "Loading..." : "Load More";
        moreBtn.disabled = this._loadingMore;
        moreBtn.onclick = () => this._loadRoms(true);
        footerEl.appendChild(moreBtn);
      }
    }
  }

  _renderPlayer() {
    const overlay = this.shadowRoot.querySelector("#player-overlay");
    const titleEl = this.shadowRoot.querySelector("#player-title");
    const bodyEl = this.shadowRoot.querySelector("#player-body");
    if (!overlay || !titleEl || !bodyEl) return;

    if (!this._activeGame) {
      overlay.classList.remove("open");
      bodyEl.innerHTML = "";
      return;
    }

    overlay.classList.add("open");
    titleEl.textContent = this._activeGame.name;

    if (this._activeGame.loading) {
      bodyEl.innerHTML = `<div class="status" style="width:100%;align-self:center;">Starting emulator...</div>`;
    } else if (this._activeGame.playerUrl) {
      bodyEl.innerHTML = `<iframe src="${this._escape(
        this._activeGame.playerUrl
      )}" allow="fullscreen; gamepad; autoplay" allowfullscreen></iframe>`;
    }
  }

  _escape(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }
}

customElements.define("romm-card", RommCard);

window.customCards = window.customCards || [];
window.customCards.push({
  type: "romm-card",
  name: "RomM Arcade Card",
  description: "Browse and play your RomM game library with touch controls.",
});
