class RommPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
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
    this._searchTimer = null;
    this._initialized = false;
  }

  set hass(hass) {
    this._hass = hass;
    if (!this._initialized) {
      this._initialized = true;
      this._renderShell();
      this._loadPlatforms().then(() => this._loadRoms(false));
    }
  }

  set narrow(val) {
    this._narrow = val;
    const menuBtn = this.shadowRoot?.querySelector("#menu-btn");
    if (menuBtn) {
      menuBtn.style.display = val ? "inline-flex" : "none";
    }
  }

  async _apiGet(path) {
    return this._hass.callApi("GET", path);
  }

  async _loadPlatforms() {
    try {
      const res = await this._apiGet("romm/platforms");
      this._platforms = res.platforms || [];
      this._renderPlatforms();
    } catch (err) {
      this._error = err?.message || "Failed to load platforms from RomM.";
      this._renderGrid();
    }
  }

  async _loadRoms(append = false) {
    if (append) {
      this._loadingMore = true;
    } else {
      this._loading = true;
      this._rawOffset = 0;
    }
    this._error = null;
    this._renderGrid();

    const params = new URLSearchParams({
      limit: "60",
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
      const res = await this._apiGet(`romm/roms?${params.toString()}`);
      const items = res.items || [];
      this._total = Number(res.total ?? items.length);
      this._roms = append ? [...this._roms, ...items] : items;
      this._rawOffset =
        res.raw_offset !== undefined
          ? Number(res.raw_offset)
          : this._roms.length;
    } catch (err) {
      this._error = err?.message || "Failed to load ROMs from RomM.";
      if (!append) this._roms = [];
    } finally {
      this._loading = false;
      this._loadingMore = false;
      this._renderGrid();
    }
  }

  async _launchGame(rom) {
    if (!rom.playable) {
      alert(
        `Platform "${rom.platform_name || rom.platform_slug}" does not have an in-browser EmulatorJS core mapped.`
      );
      return;
    }

    this._activeGame = {
      name: rom.name,
      platform: rom.platform_name,
      playerUrl: null,
      loading: true,
    };
    this._renderPlayer();

    try {
      const res = await this._apiGet(`romm/launch/${rom.id}`);
      this._activeGame = {
        name: res.name || rom.name,
        platform: rom.platform_name,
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
          height: 100%;
          background: var(--primary-background-color, #111827);
          color: var(--primary-text-color, #f8fafc);
          font-family: var(--paper-font-body1_-_font-family, system-ui, sans-serif);
        }
        .container {
          display: flex;
          flex-direction: column;
          height: 100%;
          max-width: 1600px;
          margin: 0 auto;
        }
        .header {
          display: flex;
          align-items: center;
          gap: 12px;
          padding: 12px 16px;
          background: var(--app-header-background-color, var(--card-background-color, #1f2937));
          border-bottom: 1px solid var(--divider-color, rgba(255,255,255,0.1));
          position: sticky;
          top: 0;
          z-index: 10;
        }
        .menu-btn {
          display: none;
          align-items: center;
          justify-content: center;
          background: transparent;
          border: none;
          color: inherit;
          font-size: 22px;
          padding: 6px;
          cursor: pointer;
          border-radius: 8px;
        }
        .title {
          font-size: 1.2rem;
          font-weight: 700;
          white-space: nowrap;
        }
        .search-box {
          flex: 1;
          max-width: 420px;
          margin-left: auto;
        }
        .search-box input {
          width: 100%;
          box-sizing: border-box;
          padding: 9px 14px;
          border-radius: 999px;
          border: 1px solid var(--divider-color, rgba(255,255,255,0.18));
          background: var(--primary-background-color, rgba(0,0,0,0.25));
          color: var(--primary-text-color, #f8fafc);
          font-size: 0.95rem;
          outline: none;
        }
        .search-box input:focus {
          border-color: var(--primary-color, #03a9f4);
        }
        .platforms {
          display: flex;
          gap: 8px;
          padding: 10px 16px;
          overflow-x: auto;
          scrollbar-width: none;
          -webkit-overflow-scrolling: touch;
          border-bottom: 1px solid var(--divider-color, rgba(255,255,255,0.08));
        }
        .platforms::-webkit-scrollbar {
          display: none;
        }
        .chip {
          flex: 0 0 auto;
          padding: 7px 14px;
          border-radius: 999px;
          border: 1px solid var(--divider-color, rgba(255,255,255,0.15));
          background: var(--card-background-color, #1f2937);
          color: var(--primary-text-color, #f8fafc);
          font-size: 0.85rem;
          font-weight: 500;
          cursor: pointer;
          transition: background 0.15s, border-color 0.15s;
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
        .grid-wrap {
          flex: 1;
          overflow-y: auto;
          padding: 16px;
        }
        .grid {
          display: grid;
          grid-template-columns: repeat(auto-fill, minmax(145px, 1fr));
          gap: 14px;
        }
        @media (min-width: 768px) {
          .grid {
            grid-template-columns: repeat(auto-fill, minmax(175px, 1fr));
            gap: 18px;
          }
        }
        .card {
          background: var(--card-background-color, #1f2937);
          border-radius: 12px;
          overflow: hidden;
          border: 1px solid var(--divider-color, rgba(255,255,255,0.08));
          display: flex;
          flex-direction: column;
          cursor: pointer;
          transition: transform 0.15s ease, box-shadow 0.15s ease;
          -webkit-tap-highlight-color: transparent;
        }
        .card:active {
          transform: scale(0.97);
        }
        @media (hover: hover) {
          .card:hover {
            transform: translateY(-3px);
            box-shadow: 0 8px 20px rgba(0,0,0,0.3);
          }
        }
        .cover-wrap {
          position: relative;
          width: 100%;
          aspect-ratio: 3 / 4;
          background: rgba(0,0,0,0.3);
          display: flex;
          align-items: center;
          justify-content: center;
          overflow: hidden;
        }
        .cover-wrap img {
          width: 100%;
          height: 100%;
          object-fit: cover;
        }
        .cover-placeholder {
          font-size: 2.2rem;
          opacity: 0.4;
        }
        .badge {
          position: absolute;
          top: 8px;
          left: 8px;
          background: rgba(0,0,0,0.72);
          color: #fff;
          font-size: 0.7rem;
          font-weight: 600;
          padding: 3px 7px;
          border-radius: 6px;
          backdrop-filter: blur(4px);
        }
        .fav-badge {
          position: absolute;
          top: 8px;
          right: 8px;
          background: rgba(0,0,0,0.72);
          color: #fbbf24;
          font-size: 0.85rem;
          padding: 2px 6px;
          border-radius: 6px;
          backdrop-filter: blur(4px);
        }
        .card-body {
          padding: 10px;
          display: flex;
          flex-direction: column;
          gap: 4px;
        }
        .rom-title {
          font-size: 0.9rem;
          font-weight: 600;
          line-height: 1.25;
          display: -webkit-box;
          -webkit-line-clamp: 2;
          -webkit-box-orient: vertical;
          overflow: hidden;
        }
        .rom-sub {
          font-size: 0.75rem;
          color: var(--secondary-text-color, #94a3b8);
        }
        .footer {
          display: flex;
          justify-content: center;
          padding: 20px 0 8px;
        }
        .load-more {
          padding: 10px 24px;
          border-radius: 999px;
          border: 1px solid var(--primary-color, #03a9f4);
          background: transparent;
          color: var(--primary-color, #03a9f4);
          font-weight: 600;
          font-size: 0.9rem;
          cursor: pointer;
        }
        .status {
          text-align: center;
          padding: 48px 16px;
          color: var(--secondary-text-color, #94a3b8);
          font-size: 1rem;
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
          border-bottom: 1px solid rgba(255,255,255,0.1);
          min-height: 44px;
        }
        .player-title {
          font-size: 0.95rem;
          font-weight: 600;
          overflow: hidden;
          text-overflow: ellipsis;
          white-space: nowrap;
        }
        .player-actions {
          display: flex;
          gap: 8px;
          flex-shrink: 0;
        }
        .btn {
          padding: 6px 12px;
          border-radius: 8px;
          border: 1px solid rgba(255,255,255,0.2);
          background: rgba(255,255,255,0.08);
          color: #fff;
          font-size: 0.85rem;
          font-weight: 600;
          cursor: pointer;
        }
        .btn-danger {
          background: #dc2626;
          border-color: #dc2626;
        }
        .player-frame {
          flex: 1;
          width: 100%;
          height: 100%;
          border: none;
          background: #000;
        }
      </style>
      <div class="container">
        <div class="header">
          <button id="menu-btn" class="menu-btn" title="Menu">☰</button>
          <div class="title">RomM Arcade</div>
          <div class="search-box">
            <input id="search-input" type="search" placeholder="Search games..." />
          </div>
        </div>
        <div id="platforms" class="platforms"></div>
        <div class="grid-wrap">
          <div id="grid-container"></div>
          <div id="footer" class="footer"></div>
        </div>
      </div>
      <div id="player-overlay" class="player-overlay">
        <div class="player-bar">
          <div id="player-title" class="player-title">Loading...</div>
          <div class="player-actions">
            <button id="fs-btn" class="btn">Fullscreen</button>
            <button id="close-btn" class="btn btn-danger">Exit</button>
          </div>
        </div>
        <div id="player-body" style="flex:1; display:flex;"></div>
      </div>
    `;

    this.shadowRoot.querySelector("#menu-btn").addEventListener("click", () => {
      this.dispatchEvent(
        new CustomEvent("hass-toggle-menu", { bubbles: true, composed: true })
      );
    });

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
    const footerEl = this.shadowRoot.querySelector("#footer");
    if (!container) return;

    if (this._loading) {
      container.innerHTML = `<div class="status">Loading your ROM library...</div>`;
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
      const card = document.createElement("div");
      card.className = "card";
      card.onclick = () => this._launchGame(rom);

      const coverHtml = rom.cover_url
        ? `<img src="${this._escape(rom.cover_url)}" alt="${this._escape(
            rom.name
          )}" loading="lazy" />`
        : `<div class="cover-placeholder">🎮</div>`;

      card.innerHTML = `
        <div class="cover-wrap">
          ${coverHtml}
          <span class="badge">${this._escape(
            rom.platform_slug || rom.platform_name || ""
          )}</span>
          ${rom.is_favourite ? `<span class="fav-badge" title="Favorited">★</span>` : ""}
        </div>
        <div class="card-body">
          <div class="rom-title">${this._escape(rom.name)}</div>
          <div class="rom-sub">${
            rom.playable ? "Tap to Play" : "Core unsupported"
          }</div>
        </div>
      `;
      grid.appendChild(card);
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
      bodyEl.innerHTML = `<iframe class="player-frame" src="${this._escape(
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

customElements.define("romm-panel", RommPanel);
