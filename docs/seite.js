{
  const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];

  // Filter und Suche
  const knoepfe = $$(".filter button"), listen = $$(".filter select"), zeilen = $$(".liste li"), suche = $("#suche"), Z = {};
  const filtern = () => {
    const w = (suche?.value || "").toLowerCase().split(/\s+/);
    let n = 0;
    for (const z of zeilen) {
      const ja = Object.entries(Z).every(([g, x]) => !x || z.dataset[g] === x) && w.every(x => z.dataset.such.includes(x));
      z.hidden = !ja; n += ja;
    }
    for (const b of knoepfe) b.setAttribute("aria-pressed", Z[b.dataset.g] === b.dataset.w);
    for (const s of listen) { s.value = Z[s.dataset.g] || ""; s.classList.toggle("an", !!s.value); }
    $("#anzahl").textContent = n === 1 ? "1 Video" : n + " Videos";
    $("#leeren").hidden = n === zeilen.length; $("#nichts").hidden = n > 0;
  };
  for (const b of knoepfe) b.onclick = () => { const { g, w } = b.dataset; Z[g] = Z[g] === w ? "" : w; filtern(); };
  for (const s of listen) s.onchange = () => { Z[s.dataset.g] = s.value; filtern(); };
  if (suche) suche.oninput = filtern;
  if ($("#leeren")) $("#leeren").onclick = () => { for (const g in Z) Z[g] = ""; if (suche) suche.value = ""; filtern(); };

  // Player erst nach Klick laden
  const p = $(".player");
  if (p) $(".ab").onclick = ev => {
    ev.preventDefault();
    const f = document.createElement("iframe");
    f.src = p.dataset.src; f.title = p.dataset.titel; f.allow = "fullscreen; autoplay"; f.allowFullscreen = true;
    p.replaceChildren(f);
  };

  // Streifen in der Anleitung
  const pins = $$(".pins button"), halte = $$(".halte li");
  const zeige = i => {
    pins.forEach((b, j) => b.setAttribute("aria-pressed", i === j)); halte.forEach((h, j) => h.classList.toggle("an", i === j));
    $("#nadel").style.left = pins[i].style.left;
  };
  pins.forEach((b, i) => b.onclick = () => zeige(i)); halte.forEach((h, i) => h.onclick = () => zeige(i));
  if (pins.length) zeige(0);
}
