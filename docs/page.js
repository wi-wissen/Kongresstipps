{
  const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];

  // Filters and search: buttons on wide screens, selects on phones
  const buttons = $$(".filters button"), selects = $$(".filters select"), rows = $$(".list li"), search = $("#search"), active = {};
  const applyFilters = () => {
    const words = (search?.value || "").toLowerCase().split(/\s+/);
    let count = 0;
    for (const row of rows) {
      const match = Object.entries(active).every(([key, value]) => !value || row.dataset[key] === value)
        && words.every(word => row.dataset.search.includes(word));
      row.hidden = !match; count += match;
    }
    for (const b of buttons) b.setAttribute("aria-pressed", active[b.dataset.filter] === b.dataset.value);
    for (const s of selects) { s.value = active[s.dataset.filter] || ""; s.classList.toggle("active", !!s.value); }
    $("#count").textContent = count === 1 ? "1 Video" : count + " Videos";
    $("#reset").hidden = count === rows.length; $("#empty").hidden = count > 0;
  };
  for (const b of buttons) b.onclick = () => {
    const { filter, value } = b.dataset;
    active[filter] = active[filter] === value ? "" : value; applyFilters();
  };
  for (const s of selects) s.onchange = () => { active[s.dataset.filter] = s.value; applyFilters(); };
  if (search) search.oninput = applyFilters;
  if ($("#reset")) $("#reset").onclick = () => { for (const key in active) active[key] = ""; if (search) search.value = ""; applyFilters(); };

  // Load the player only after a click
  const player = $(".player");
  if (player) $(".play").onclick = event => {
    event.preventDefault();
    const frame = document.createElement("iframe");
    frame.src = player.dataset.src; frame.title = player.dataset.title; frame.allow = "fullscreen; autoplay"; frame.allowFullscreen = true;
    player.replaceChildren(frame);
  };

  // Annotated timeline strip in the guide
  const pins = $$(".pins button"), stops = $$(".stops li");
  const select = i => {
    pins.forEach((pin, j) => pin.setAttribute("aria-pressed", i === j)); stops.forEach((stop, j) => stop.classList.toggle("active", i === j));
    $("#needle").style.left = pins[i].style.left;
  };
  pins.forEach((pin, i) => pin.onclick = () => select(i)); stops.forEach((stop, i) => stop.onclick = () => select(i));
  if (pins.length) select(0);
}
