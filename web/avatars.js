/* Prosedürel insan avatarları. Harici görsel veya servis kullanılmaz; her çalışan
   için kalıcı ve birbirinden farklı bir SVG portresi üretilir. */
(() => {
  const NS = "http://www.w3.org/2000/svg";
  const SKIN = ["#f6d7c3", "#eec4a6", "#e0ac86", "#c98e66", "#a86f4c", "#7d4f35", "#f2cfae", "#d9a07a"];
  const HAIR = {
    black: "#1c1a22", brown: "#4a2f22", chestnut: "#6e3b22", auburn: "#8c3b24", blonde: "#d8b46a",
    ash: "#a49c92", silver: "#d7dde6", copper: "#b55a2d", plum: "#4b2a4f", navy: "#22283f",
  };

  // Seed tablosundaki 25 çalışanın her biri için elle seçilmiş görünüm.
  const PRESET = {
    Atlas: {skin: 2, hair: "silver", style: "side", shirt: "#141a33", collar: "#3ee6ff", tie: true, beard: "stubble", glasses: "thin", f: false, halo: true},
    Ece: {skin: 0, hair: "chestnut", style: "long", shirt: "#3a2f7a", f: true, earrings: true},
    Arda: {skin: 3, hair: "black", style: "short", shirt: "#20506d", beard: "short"},
    Selin: {skin: 1, hair: "blonde", style: "ponytail", shirt: "#7a2f5e", f: true},
    Kerem: {skin: 4, hair: "black", style: "curly", shirt: "#2c4a3a", glasses: "round"},
    Zeynep: {skin: 2, hair: "brown", style: "bun", shirt: "#6a2d7a", f: true, glasses: "thin", earrings: true},
    Elif: {skin: 6, hair: "auburn", style: "wavy", shirt: "#1f5b63", f: true},
    Can: {skin: 1, hair: "brown", style: "mohawk", shirt: "#5a3a1d", beard: "stubble"},
    Bora: {skin: 5, hair: "black", style: "buzz", shirt: "#283a6e", beard: "full"},
    Eren: {skin: 3, hair: "brown", style: "side", shirt: "#18324f", glasses: "square"},
    Mert: {skin: 0, hair: "ash", style: "messy", shirt: "#2b2b38", beard: "stubble"},
    Ada: {skin: 4, hair: "plum", style: "bob", shirt: "#0f4c5c", f: true, earrings: true},
    Emre: {skin: 2, hair: "black", style: "short", shirt: "#3b1f4a", glasses: "square", beard: "short"},
    Defne: {skin: 7, hair: "black", style: "long", shirt: "#1d3a56", f: true, glasses: "round"},
    Burak: {skin: 1, hair: "chestnut", style: "side", shirt: "#45325f", beard: "full"},
    "İrem": {skin: 3, hair: "copper", style: "wavy", shirt: "#5d2741", f: true},
    Ozan: {skin: 6, hair: "brown", style: "curly", shirt: "#1d4d43"},
    Duru: {skin: 0, hair: "blonde", style: "bob", shirt: "#2d3e78", f: true, earrings: true},
    "Ayşe": {skin: 5, hair: "black", style: "afro", shirt: "#7a3b2a", f: true},
    Kaan: {skin: 2, hair: "navy", style: "messy", shirt: "#26474f", glasses: "thin"},
    Melis: {skin: 1, hair: "brown", style: "ponytail", shirt: "#5a2f7a", f: true, glasses: "thin"},
    Ali: {skin: 4, hair: "ash", style: "buzz", shirt: "#20324a", beard: "short", glasses: "square"},
    Deniz: {skin: 7, hair: "auburn", style: "short", shirt: "#3b4b1f"},
    "Aslı": {skin: 2, hair: "black", style: "bun", shirt: "#155a6b", f: true},
    "Yiğit": {skin: 3, hair: "brown", style: "afro", shirt: "#4a2531", beard: "stubble"},
    Nil: {skin: 1, hair: "auburn", style: "wavy", shirt: "#6b2f45", f: true, earrings: true},
    Tuna: {skin: 3, hair: "black", style: "side", shirt: "#2f4a6b", glasses: "square"},
    Lara: {skin: 2, hair: "brown", style: "long", shirt: "#4f6b2f", f: true},
    Efe: {skin: 4, hair: "brown", style: "mohawk", shirt: "#3a3a52", beard: "stubble"},
  };
  const STYLES = ["short", "side", "curly", "long", "bob", "bun", "ponytail", "wavy", "buzz", "messy", "afro", "mohawk"];

  function hash(text) {
    let value = 2166136261;
    for (const char of text) value = Math.imul(value ^ char.codePointAt(0), 16777619);
    return value >>> 0;
  }

  function traits(name) {
    if (PRESET[name]) return PRESET[name];
    const h = hash(name);
    const colors = Object.keys(HAIR);
    return {
      skin: h % SKIN.length, hair: colors[(h >> 3) % colors.length], style: STYLES[(h >> 7) % STYLES.length],
      shirt: `hsl(${(h >> 11) % 360} 45% 28%)`, f: Boolean((h >> 13) & 1), glasses: (h >> 15) % 4 === 0 ? "thin" : null,
    };
  }

  function el(tag, attrs = {}, parent) {
    const node = document.createElementNS(NS, tag);
    for (const [key, value] of Object.entries(attrs)) if (value !== undefined && value !== null) node.setAttribute(key, value);
    if (parent) parent.append(node);
    return node;
  }

  function shade(hex, amount) {
    if (!hex.startsWith("#")) return hex;
    const n = parseInt(hex.slice(1), 16);
    const c = [n >> 16, (n >> 8) & 255, n & 255].map((v) => Math.max(0, Math.min(255, Math.round(v + amount))));
    return "#" + c.map((v) => v.toString(16).padStart(2, "0")).join("");
  }

  // Saçın kafanın arkasında kalan kısmı.
  function hairBack(g, t, color) {
    const s = t.style;
    if (s === "long") el("path", {d: "M19 26c0-11 6-17 13-17s13 6 13 17v20c-3 3-6 4-9 4H28c-3 0-6-1-9-4Z", fill: color}, g);
    if (s === "wavy") el("path", {d: "M18 27c0-12 6-18 14-18s14 6 14 18l1 9c1 5-2 9-2 11l-3-4-1 4-3-3H26l-3 3-1-4-3 4c0-2-3-6-2-11Z", fill: color}, g);
    if (s === "bob") el("path", {d: "M19 27c0-11 6-17 13-17s13 6 13 17v10c0 2-2 3-4 3H23c-2 0-4-1-4-3Z", fill: color}, g);
    if (s === "afro") el("circle", {cx: 32, cy: 23, r: 17, fill: color}, g);
    if (s === "bun") el("circle", {cx: 32, cy: 9, r: 5.5, fill: color}, g);
    if (s === "ponytail") el("path", {d: "M42 18c6 2 8 9 6 18-1 4-4 6-5 5 2-6 1-12-3-16Z", fill: color}, g);
  }

  // Alnı ve kafa üstünü örten saç katmanı.
  function hairFront(g, t, color) {
    const s = t.style;
    const paths = {
      short: "M20.5 25c-1-9 5-15 11.5-15s12.5 5 11.5 15c-2-4-5-6-9-6-5 0-9 1-11 2-1 1-2 2-3 4Z",
      side: "M20.5 26c-1.5-10 5-16 11.5-16 7 0 13 5 11.5 15-1-3-3-6-6-7-6 3-12 3-17 8Z",
      curly: "M19.5 26c-2-4 0-6 0-8 1-4 4-4 5-6 2-2 5-1 7-2 3 0 5 1 7 2 2 1 4 3 5 5 1 3 0 6 0 9-1-2-3-4-4-5-1 2-3 1-4 0-2 2-4 1-5 0-2 2-4 1-5 0-2 2-4 2-6 5Z",
      long: "M20 28c-1-11 5-17 12-17s13 6 12 17c-3-5-7-8-12-9-5 1-9 4-12 9Z",
      wavy: "M19.5 28c-1-12 6-18 12.5-18 8 0 13 6 12.5 18-2-5-5-8-9-9-2 2-5 3-8 2-3 1-6 3-8 7Z",
      bob: "M20 28c-1-11 5-17 12-17s13 6 12 17c-1-4-2-6-4-7H24c-2 1-3 3-4 7Z",
      bun: "M20.5 25c-1-9 5-14 11.5-14s12.5 5 11.5 14c-3-4-7-6-11.5-6s-8.5 2-11.5 6Z",
      ponytail: "M20.5 25c-1-9 5-14 11.5-14s12.5 5 11.5 14c-3-3-7-5-11.5-5s-8.5 2-11.5 5Z",
      buzz: "M21 23c0-8 5-12 11-12s11 4 11 12c-3-2-7-3-11-3s-8 1-11 3Z",
      messy: "M20 26c-2-8 2-15 8-16l2-3 2 3 3-3 1 3c6 1 9 6 8 16-1-3-3-5-5-5l-2 2-2-2-3 2-2-2-3 2-2-2c-3 0-4 2-5 5Z",
      afro: "M18.5 26c-2-10 4-17 13.5-17s15.5 7 13.5 17c-3-4-8-6-13.5-6s-10.5 2-13.5 6Z",
      mohawk: "M27 20c0-7 2-13 5-15 3 2 5 8 5 15-2-1-3-1-5-1s-3 0-5 1Z",
    };
    if (paths[s]) el("path", {d: paths[s], fill: color}, g);
    if (s === "mohawk") el("path", {d: "M21 24c1-5 3-7 6-7M43 24c-1-5-3-7-6-7", stroke: shade(color, -10), "stroke-width": 1.4, fill: "none", opacity: .6}, g);
  }

  function face(g, t, skin) {
    const dark = shade(skin, -40);
    el("ellipse", {cx: 20.3, cy: 29, rx: 2.2, ry: 3.2, fill: shade(skin, -14)}, g);
    el("ellipse", {cx: 43.7, cy: 29, rx: 2.2, ry: 3.2, fill: shade(skin, -14)}, g);
    el("path", {d: "M21 27c0-9 5-15 11-15s11 6 11 15c0 9-5 15-11 15s-11-6-11-15Z", fill: skin}, g);
    // Göz, kaş, burun, ağız.
    const eyes = el("g", {class: "eyes"}, g);
    el("ellipse", {cx: 27.6, cy: 29, rx: 1.5, ry: 1.7, fill: "#1a1624"}, eyes);
    el("ellipse", {cx: 36.4, cy: 29, rx: 1.5, ry: 1.7, fill: "#1a1624"}, eyes);
    el("circle", {cx: 28.1, cy: 28.4, r: .45, fill: "#fff"}, eyes);
    el("circle", {cx: 36.9, cy: 28.4, r: .45, fill: "#fff"}, eyes);
    const brow = t.f ? 0.9 : 1.4;
    el("path", {d: "M25 25.3q2.6-1.5 5 0M34 25.3q2.6-1.5 5 0", stroke: shade(HAIR[t.hair] || "#333", t.hair === "silver" ? -60 : 0), "stroke-width": brow, fill: "none", "stroke-linecap": "round"}, g);
    el("path", {d: "M32 30.5v4.2l-1.6.6", stroke: dark, "stroke-width": .9, fill: "none", "stroke-linecap": "round", opacity: .7}, g);
    el("path", {d: t.f ? "M29 37.2q3 2.2 6 0" : "M29.2 37.4q2.8 1.6 5.6 0", stroke: t.f ? "#b04a5a" : shade(skin, -60), "stroke-width": t.f ? 1.5 : 1.2, fill: "none", "stroke-linecap": "round"}, g);
    if (t.f) {
      el("ellipse", {cx: 25.5, cy: 33.5, rx: 2, ry: 1.1, fill: "#e86a7a", opacity: .18}, g);
      el("ellipse", {cx: 38.5, cy: 33.5, rx: 2, ry: 1.1, fill: "#e86a7a", opacity: .18}, g);
    }
    if (t.beard === "stubble") el("path", {d: "M23 33c1 6 5 9 9 9s8-3 9-9c-2 4-5 5-9 5s-7-1-9-5Z", fill: shade(HAIR[t.hair], 0), opacity: .28}, g);
    if (t.beard === "short") el("path", {d: "M22.5 32c0 7 4 11 9.5 11s9.5-4 9.5-11c-1 3-3 4-5 4l-1-1.5h-7l-1 1.5c-2 0-4-1-5-4Z", fill: HAIR[t.hair], opacity: .9}, g);
    if (t.beard === "full") el("path", {d: "M21.5 29c0 10 4 15 10.5 15s10.5-5 10.5-15c-1 4-3 6-5 6l-1-1.8h-9l-1 1.8c-2 0-4-2-5-6Z", fill: HAIR[t.hair]}, g);
    if (t.glasses) {
      const frame = {stroke: t.glasses === "thin" ? "#c9d3e6" : "#151320", "stroke-width": t.glasses === "thin" ? .8 : 1.3, fill: "rgba(160,220,255,.12)"};
      if (t.glasses === "round") {
        el("circle", {cx: 27.6, cy: 29, r: 3.4, ...frame}, g);
        el("circle", {cx: 36.4, cy: 29, r: 3.4, ...frame}, g);
      } else {
        el("rect", {x: 23.6, y: 26.4, width: 7.6, height: 5.2, rx: 1.4, ...frame}, g);
        el("rect", {x: 32.8, y: 26.4, width: 7.6, height: 5.2, rx: 1.4, ...frame}, g);
      }
      el("path", {d: "M31.2 28.6h1.6", stroke: frame.stroke, "stroke-width": .8}, g);
    }
    if (t.earrings) {
      el("circle", {cx: 20.4, cy: 33, r: .9, fill: "#f2d27a"}, g);
      el("circle", {cx: 43.6, cy: 33, r: .9, fill: "#f2d27a"}, g);
    }
  }

  function body(g, t, skin) {
    const shirt = t.shirt;
    el("path", {d: "M28.5 40h7v6h-7Z", fill: shade(skin, -18)}, g);
    el("path", {d: "M10 64c0-10 6-17 14-19l8 4 8-4c8 2 14 9 14 19Z", fill: shirt}, g);
    el("path", {d: "M24 45l8 6 8-6-3-1.5-5 3.5-5-3.5Z", fill: t.collar || shade(shirt, 40), opacity: t.collar ? 1 : .55}, g);
    if (t.tie) el("path", {d: "M31 50.5h2l1.4 11-2.4 2.5-2.4-2.5Z", fill: t.collar}, g);
    el("path", {d: "M14 64c0-6 2-10 5-13M50 64c0-6-2-10-5-13", stroke: shade(shirt, -25), "stroke-width": 1, fill: "none", opacity: .7}, g);
  }

  /** 64x64 koordinat sisteminde bir portre grubu döndürür. */
  function portrait(name) {
    const t = traits(name);
    const skin = SKIN[t.skin % SKIN.length];
    const hairColor = HAIR[t.hair] || t.hair;
    const g = el("g", {class: "avatar-art"});
    if (t.halo) {
      el("ellipse", {cx: 32, cy: 27, rx: 19, ry: 19, fill: "none", stroke: "#3ee6ff", "stroke-width": .8, opacity: .55, "stroke-dasharray": "2 3", class: "halo"}, g);
    }
    hairBack(g, t, hairColor);
    body(g, t, skin);
    face(g, t, skin);
    hairFront(g, t, hairColor);
    return g;
  }

  /** Bağımsız bir <svg> portre öğesi (profil çekmecesi ve listeler için). */
  function badge(name, size = 56) {
    const svg = el("svg", {viewBox: "6 4 52 52", width: size, height: size, class: "avatar", "aria-hidden": "true"});
    const defs = el("defs", {}, svg);
    const id = "av-" + hash(name).toString(36) + "-" + Math.random().toString(36).slice(2, 7);
    const clip = el("clipPath", {id}, defs);
    el("circle", {cx: 32, cy: 30, r: 26}, clip);
    el("circle", {cx: 32, cy: 30, r: 26, class: "avatar-bg"}, svg);
    const inner = el("g", {"clip-path": `url(#${id})`}, svg);
    inner.append(portrait(name));
    return svg;
  }

  window.Avatars = {portrait, badge, traits, hash};
})();
