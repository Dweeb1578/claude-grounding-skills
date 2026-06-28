// Browser-injected design-system harvester. Evaluated as an IIFE via Playwright
// page.evaluate(); returns a JSON-serialisable snapshot of the rendered design.
// All heavy DOM work happens here (language-agnostic) and comes back as plain data.
(() => {
  const MAX_ELEMENTS = 7000;
  const inc = (map, key) => {
    if (key == null) return;
    const k = String(key).trim();
    if (!k) return;
    map[k] = (map[k] || 0) + 1;
  };
  const TRANSPARENT = new Set(["transparent", "rgba(0, 0, 0, 0)", "rgba(0,0,0,0)"]);

  const colors = { text: {}, background: {}, border: {} };
  const typography = {}; // key -> {count, heading}
  const spacing = {};
  const radii = {};
  const shadows = {};
  const textShadows = {};
  const borderWidths = {};
  const zIndex = {};
  const motion = { durations: {}, timings: {}, animations: {} };

  const pushPx = (map, v) => {
    if (!v) return;
    if (v === "0px" || v.startsWith("-")) return;
    if (v.endsWith("px") || v.endsWith("%")) inc(map, v);
  };

  const els = document.querySelectorAll("*");
  const total = Math.min(els.length, MAX_ELEMENTS);
  for (let i = 0; i < total; i++) {
    const el = els[i];
    const tag = el.tagName;
    if (tag === "SCRIPT" || tag === "STYLE" || tag === "NOSCRIPT") continue;
    const s = getComputedStyle(el);

    // Colours, split by role.
    if (!TRANSPARENT.has(s.color)) inc(colors.text, s.color);
    if (!TRANSPARENT.has(s.backgroundColor)) inc(colors.background, s.backgroundColor);
    for (const side of ["Top", "Right", "Bottom", "Left"]) {
      if (s["border" + side + "Width"] !== "0px" && s["border" + side + "Style"] !== "none") {
        if (!TRANSPARENT.has(s["border" + side + "Color"])) inc(colors.border, s["border" + side + "Color"]);
        pushPx(borderWidths, s["border" + side + "Width"]);
      }
    }

    // Typography (frequency of full style tuples).
    const isHeading = /^H[1-6]$/.test(tag);
    const typeKey = [
      s.fontFamily, s.fontSize, s.fontWeight, s.lineHeight, s.letterSpacing,
    ].join(" | ");
    if (!typography[typeKey]) typography[typeKey] = { count: 0, heading: false };
    typography[typeKey].count += 1;
    if (isHeading) typography[typeKey].heading = true;

    // Spacing.
    for (const p of ["marginTop", "marginRight", "marginBottom", "marginLeft",
                     "paddingTop", "paddingRight", "paddingBottom", "paddingLeft",
                     "rowGap", "columnGap"]) {
      pushPx(spacing, s[p]);
    }
    // Radii.
    for (const c of ["borderTopLeftRadius", "borderTopRightRadius",
                     "borderBottomLeftRadius", "borderBottomRightRadius"]) {
      pushPx(radii, s[c]);
    }
    // Shadows.
    if (s.boxShadow && s.boxShadow !== "none") inc(shadows, s.boxShadow);
    if (s.textShadow && s.textShadow !== "none") inc(textShadows, s.textShadow);
    // Stacking.
    if (s.zIndex && s.zIndex !== "auto") inc(zIndex, s.zIndex);
    // Motion.
    if (s.transitionDuration) {
      s.transitionDuration.split(",").forEach((d) => { d = d.trim(); if (d && d !== "0s") inc(motion.durations, d); });
    }
    if (s.transitionTimingFunction) {
      s.transitionTimingFunction.split(",").forEach((t) => { t = t.trim(); if (t) inc(motion.timings, t); });
    }
    if (s.animationName && s.animationName !== "none") {
      s.animationName.split(",").forEach((a) => { a = a.trim(); if (a && a !== "none") inc(motion.animations, a); });
      if (s.animationDuration) s.animationDuration.split(",").forEach((d) => { d = d.trim(); if (d && d !== "0s") inc(motion.durations, d); });
      if (s.animationTimingFunction) s.animationTimingFunction.split(",").forEach((t) => { t = t.trim(); if (t) inc(motion.timings, t); });
    }
  }

  // Stylesheets: breakpoints, keyframes, custom props, @font-face.
  const breakpoints = {}; // value -> count (frequency-ranked; real breakpoints recur)
  const keyframes = new Set();
  const customProps = {};
  const fontFaces = [];
  const blockedStylesheets = [];

  const walkRules = (rules) => {
    for (const rule of rules) {
      try {
        if (rule.type === 1) { // STYLE_RULE
          if (rule.selectorText && rule.selectorText.includes(":root")) {
            const style = rule.style;
            for (let i = 0; i < style.length; i++) {
              const prop = style[i];
              if (prop.startsWith("--")) customProps[prop] = style.getPropertyValue(prop).trim();
            }
          }
        } else if (rule.type === 4) { // MEDIA_RULE
          const cond = rule.conditionText || (rule.media && rule.media.mediaText) || "";
          const re = /(?:min|max)-width:\s*(\d+(?:\.\d+)?)(px|em|rem)/g;
          let m;
          while ((m = re.exec(cond))) inc(breakpoints, m[1] + m[2]);
          if (rule.cssRules) walkRules(rule.cssRules);
        } else if (rule.type === 7) { // KEYFRAMES_RULE
          if (rule.name) keyframes.add(rule.name);
        } else if (rule.type === 5) { // FONT_FACE_RULE
          const fam = (rule.style.getPropertyValue("font-family") || "").replace(/['"]/g, "").trim();
          const src = rule.style.getPropertyValue("src") || "";
          if (fam) fontFaces.push({ family: fam, src });
        } else if (rule.cssRules) {
          walkRules(rule.cssRules);
        }
      } catch (e) { /* ignore individual rule errors */ }
    }
  };

  for (const sheet of document.styleSheets) {
    let rules = null;
    try { rules = sheet.cssRules; } catch (e) { if (sheet.href) blockedStylesheets.push(sheet.href); continue; }
    if (rules) walkRules(rules);
  }

  // Loaded fonts.
  const loadedFonts = [];
  try {
    document.fonts.forEach((f) => loadedFonts.push({
      family: (f.family || "").replace(/['"]/g, ""), weight: f.weight, style: f.style, status: f.status,
    }));
  } catch (e) { /* FontFaceSet unsupported */ }

  return {
    url: location.href,
    title: document.title,
    elementsScanned: total,
    colors,
    typography,
    spacing,
    radii,
    shadows,
    textShadows,
    borderWidths,
    zIndex,
    motion,
    breakpoints,
    keyframes: [...keyframes],
    customProps,
    fontFaces,
    loadedFonts,
    blockedStylesheets,
  };
})();
