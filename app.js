// SPDX-License-Identifier: MPL-2.0
// Copyright (c) 2026 Trent Slade / QSOL-IMC
"use strict";

const OWNER = "QSOLKCB";
const CATEGORY_ORDER = ["Research", "Physics", "AI", "Security", "Audio", "Games"];
const CATEGORY_CODES = {
  Research: "RESEARCH",
  Physics: "PHYSICS",
  AI: "AI SYSTEMS",
  Security: "SEC / TOOLS",
  Audio: "AUDIO / VIZ",
  Games: "GAMES / EXP"
};

// Curated whitelist: only repositories explicitly selected for the QSOL-IMC constellation.
const REPOS = Object.freeze([
  { name: "AUSTRALIAN-FOR-AIS", category: "Research", description: "Benchmarks AI understanding of Australian humour and social context." },
  { name: "QSOL-GEO-REASON", category: "Research", description: "Experiments on reasoning geometry in local-model latent spaces." },
  { name: "QSOL-BLUE-FORGE", category: "Security", description: "Defensive security experiments with deterministic verification." },
  { name: "QSOL-MORPH", category: "Research", description: "Research into deterministic code translation and optimisation." },
  { name: "CTC", category: "Research", description: "Models of mutually accelerating human–AI cognitive coevolution." },
  { name: "GALAXY", category: "Physics", description: "Deterministic galaxy dynamics on browser, CPU and GPU." },
  { name: "AIPAP", category: "Audio", description: "The AI Perception Audio Protocol (formerly QSOL-MAP) turns audio into reproducible measurements." },
  { name: "2DLab", category: "Games", description: "2D Lab v2.0.0 lets you move a jump by one tick, compare replays and build scenes with a JavaScript SDK." },
  { name: "GAMES", category: "Games", description: "A collection of deterministic, offline browser games." },
  { name: "HERESY-API", category: "Games", description: "Software-art satire about APIs, abstraction and token-heavy ceremony." },
  { name: "QSOL-FED", category: "Security", description: "Federation protocols for independent computational worlds and AI councils." },
  { name: "COSMO", category: "Physics", description: "A formalisation of the Cosmovirus model." },
  { name: "OPT", category: "Research", description: "Reusable methods for faster, leaner computation without weakening correctness." },
  { name: "GLUBALL", category: "Physics", description: "A deterministic torus-knot geometry and visualisation laboratory." },
  { name: "GREEN_PR", category: "Games", description: "An offline browser game about surviving pull-request reviews." },
  { name: "QSOL-IBAE", category: "AI", description: "Bounded, auditable execution of OpenAI agent tools." },
  { name: "UFT-ID-3.0", category: "Research", description: "Formal models and simulations of information dynamics." },
  { name: "QSOL-SUBSTRATE", category: "AI", description: "Portable, vendor-neutral context storage for AI systems." },
  { name: "AI-CONTEXT", category: "AI", description: "Turns user-controlled sources into reviewed, selectively shared AI memory." },
  { name: "QSOL-ORACLE", category: "AI", description: "Evidence handling around QSOL-NEXUS and its research architecture." },
  { name: "igm", category: "Research", description: "Simulates immunoglobulin M structures. The runtime draws on J. Robitaille’s RSH geometry." },
  { name: "cbt", category: "Research", description: "An Encarta-style CBT resource with exercises and AI context materials." },
  { name: "SAW-1", category: "Audio", description: "Formalises ETQ-101 sonification and industrial audio transformation." },
  { name: "QSOL-NEXUS", category: "AI", description: "A shared computational world and council for different AI models." },
  { name: "sabine-gpt", category: "AI", description: "Custom ChatGPT context designed for Sabine Hossenfelder." },
  { name: "QSOL-CONTROL", category: "AI", description: "Human–AI control plane for QSOL reasoning, evidence and memory." },
  { name: "QSOL-IMC-Desktop", category: "AI", description: "Independent Ubuntu workstation for controlled OpenAI model access. Formerly ChatGPT." },
  { name: "UFF", category: "Physics", description: "Reproducible astrophysics experiments and falsification tools." },
  { name: "LATTICE", category: "AI", description: "A logical 3×3×3 memory protocol for structured record references." },
  { name: "QSOL-ARK", category: "AI", description: "Preserves research context so future models can reconstruct the work." },
  { name: "QSOL-INT", category: "AI", description: "Connects QSOL-SUBSTRATE with QSOL-ARK." },
  { name: "QSOL-IMPORT", category: "AI", description: "Normalises AI conversation exports while preserving provenance." },
  { name: "QSOL-THOTH", category: "AI", description: "Public routing for QSOL context capsules." },
  { name: "HERESY", category: "Games", description: "A satirical simulator of modern software development." },
  { name: "LCOS", category: "Games", description: "Browser parody of the Lunduke Computer Operating System. Forked from BryanLunduke/LCOS." },
  { name: "BRAINROTLLM", category: "AI", description: "A reproducible parody language model with no learned parameters." },
  { name: "RSH", category: "Research", description: "Robitaille–Slade Helix geometry and evidence runner by J. Robitaille and Trent Slade." },
  { name: "WHOAMI-18437", category: "AI", description: "A multi-language software satire that deterministically answers “TRENT”." },
  { name: "deepseekc64", category: "AI", description: "A retro software-art experiment: DeepSeek lost in the C64 matrix." },
  { name: "E8_MUSIC", category: "Audio", description: "A music-making workbench that turns E8 geometry into sound." },
  { name: "HERESY-SEC", category: "Security", description: "Replay tools for AI-agent actions. Credits Dr. John Robitaille for HERESY-GEOM and the parallel Forman work." },
  { name: "QEC", category: "Physics", description: "Quantum error-correction experiments and evidence. Forked from multimodalas/fusion-qec." },
  { name: "phalpern", category: "Physics", description: "An interactive laboratory exploring the great atom debate." },
  { name: "jitterbug", category: "Audio", description: "Turns jitterbug geometry into reproducible WAV sonifications." },
  { name: "synergetics2", category: "Physics", description: "An exploration of the history of Synergetics." },
  { name: "TFT", category: "Physics", description: "Explores tensor dynamics linking geometry, sound and information." },
  { name: "SPECTRAL", category: "Audio", description: "Reproducible sonification, audible geometry and WAV-generation tools." },
  { name: "E8", category: "Physics", description: "An interactive laboratory for exploring E8 geometry." },
  { name: "TONELAB", category: "Audio", description: "Creates binaural, trinaural and isochronic tones for music production." },
  { name: "syn-son", category: "Audio", description: "A laboratory for turning Synergetics into sound." },
  { name: "substratism", category: "Research", description: "Visualises the Substratism Scale and study results published by Ladak and colleagues." },
  { name: "DORK", category: "Games", description: "A meme-filled spin on Zork-style text adventure." },
  { name: "VIZ", category: "Audio", description: "An offline visual instrument for ETQ-101 and ETQ-303 states." },
  { name: "QSOLAI", category: "AI", description: "A deterministic orchestration kernel for bounded agent systems." },
  { name: "SONIFICATION", category: "Audio", description: "Maps E8-derived symbolic states into reproducible musical artifacts." },
  { name: "QAI-UFT", category: "Research", description: "Early QSOL field-framework modules, symbolic mappings and tuning tools." },
  { name: "QNTOY", category: "Audio", description: "An Amiga-inspired audiovisual entropy simulator." },
  { name: "PSYCLE-LINUX", category: "Audio", description: "Linux port of the Psycle community’s music studio, dedicated to Juan Antonio Arguelles Rius (Arguru)." },
  { name: "QSOLQEC", category: "Physics", description: "Experimental classical emulation of quantum and qudit computation." },
  { name: "QSOL-MESH", category: "Research", description: "Deterministic workload execution and CPU/GPU memory-placement planning." },
  { name: "QSOL-QEC-BRIDGE", category: "Physics", description: "A planned conformance path from QSOLQEC experiments into QEC." },
  { name: "QSOL-SEMANTIC-RELAY", category: "Research", description: "Tests whether agents can pass semantic state through shared artifacts." },
  { name: "res-rag", category: "Research", description: "RES=RAG formalisation and CSNP software. Jean-Charles Tassan originated the theory. See the full team in AUTHORS.md." },
  { name: "ETHICS", category: "Research", description: "QSOL’s ethics framework, plus a satirical talking browser therapist." },
  { name: "res-rag-viz", category: "Audio", description: "Visualisation and sonification companion to the RES=RAG formalisation. Cite the main work." },
  { name: "synergetics", category: "Physics", description: "A software laboratory for experimental Synergetics." },
  { name: "synergetics-viz", category: "Physics", description: "Browser-based teaching tools for Synergetics demonstrations." },
  { name: "BLOCH", category: "Physics", description: "Bloch sphere grid and path recording proposed by 罔 rō'nin (@theronin42). Visualisation by Trent Slade." },
  { name: "TAS", category: "Physics", description: "Acoustic workbench by Trent Slade and Robert Dumont. Concept by Dumont and the AMENRA S-DMT collective." },
  { name: "SDMT-TATE-LAB", category: "Audio", description: "Trent Slade’s sonification and comparison lab for Robert Dumont’s SDMT–TATE proposal." },
  { name: "coin", category: "Physics", description: "Coin rotation paradox lab idea by Sefray セーフ雷 (@Sefray1, IlyaSefray). Visualisation by Trent Slade." },
  { name: "C64", category: "Games", description: "A Commodore 64 emulator experience for Linux." },
  { name: "NS", category: "Physics", description: "A reproducible Navier–Stokes research workbench with numerical labs and bounded hypothesis testing." },
  { name: "NS-SIM", category: "Physics", description: "Reproducible Navier–Stokes simulations with validation, visualisation and sonification." },
  { name: "NS-LLM", category: "AI", description: "A proposed Navier–Stokes reasoning architecture separating memory, simulation and verification." },
  { name: "YANG-MILLS", category: "Physics", description: "A Yang–Mills research lab for lattice dynamics, glueball spectra and provenance-bound numerical evidence." },
  { name: "NEXUS", category: "Physics", description: "A deterministic centre-transit geometry engine with replayable ledgers and a reversible lattice." },
  { name: "LHC", category: "Physics", description: "An educational beam-cycle simulator with a reproducible Rust runtime and Lean-checked contracts." },
  { name: "Trinite", category: "AI", description: "An open workbench for studying small, inspectable models with frozen protocols and replayable evidence." },
  { name: "QSOL-SYNTHESIS", category: "Research", description: "Cross-project research into trustworthy transformation, observation, recovery and evidence boundaries." },
  { name: "CONSTRAINT-SHIFT", category: "Research", description: "Studies AI-assisted software development through specification, constraints and verification." },
  { name: "NOTEBOOK", category: "Research", description: "Experiments on the behaviour of NotebookLM and Gemini Notebook AI hosts." },
  { name: "RECEIPTS", category: "Research", description: "Audits public sources, metadata and funding, and tests whether AI conclusions stay within the evidence." },
  { name: "PROVENANCE", category: "Security", description: "Cryptographic provenance and independent chain-of-custody verification for AI and automated systems." },
  { name: "QSOL-MACH", category: "AI", description: "A deterministic runtime for LLM agents, compiled contracts, tool execution and reproducible workflows." },
  { name: "WORKBENCH", category: "Research", description: "A capability-driven project workspace with CLI, terminal and local browser interfaces." },
  { name: "RIVET", category: "Research", description: "A capability-driven C runtime and interface toolkit for small native applications." },
  { name: "RUNE", category: "Research", description: "A memory-first, integer-only CPU runtime for bounded execution and explicit data movement." },
  { name: "ROADRUNNER", category: "Research", description: "An experimental C17 graph-routing library with exact shortest paths and reusable bounded memory." },
  { name: "RANDO", category: "Research", description: "Experiments in AI-led invention, from seeded ideas to a procedural micro-tracker." },
  { name: "486", category: "Games", description: "A browser-based 486-class PC lab with persistent virtual disks and retro DSP audio." },
  { name: "ARCADE", category: "Games", description: "Original retro browser games preserving classic arcade experiences." },
  { name: "QwakeTF", category: "Games", description: "A browser-based Team Fortress-inspired shooter with AI teammates and opponents." },
  { name: "CorpoWars", category: "Games", description: "A Syndicate-inspired tactical browser game with original procedural visuals, fiction and audio." },
  { name: "BLOAT-OPS", category: "Games", description: "A satirical tactical shooter waging software warfare against corporate inefficiency." },
  { name: "LOWBLOWLEGENDS", category: "Games", description: "A 2D arcade fighter with silly rivals, psychological warfare and unconventional finishing moves." },
  { name: "QUICKSCOPER", category: "Games", description: "A browser quickscope simulator with fast shooting, AI enemies and controller support." },
  { name: "TrustMeBro", category: "Games", description: "A satirical terminal game about auditing big tech claims, gathering receipts and surviving bureaucracy." },
  { name: "ZERO-DAY-DREAD", category: "Games", description: "A satirical cybersecurity dashboard generating fictional advisories and absurd AI panic ratings." },
  { name: "GameTricks", category: "Games", description: "GameTricks v1.0.0 explores 26 graphics, physics and numerical experiments with side-by-side browser comparisons." },
  { name: "Demolab", category: "Audio", description: "Demolab v2.0.1 turns editable recipes into game audio with a Rust CLI, WebAssembly studio and cartridge SDK." },
  { name: "PQCR", category: "Security", description: "Post-quantum cryptography research. Compare 76 live cases across ARM64 and x86-64 or audit the portable evidence offline." },
  { name: "3DLab", category: "Games", description: "3D Lab v2.0.0 connects terrain, physics and animation experiments to Blender assets, Godot examples and a Rust CLI." },
  { name: "VANILLAJS", category: "Games", description: "VANILLAJS v4.0.0 separates simulation from rendering so developers can replay the same commands at different frame rates." },
  { name: "WEAPON-MODEL-FOUNDRY", category: "Games", description: "Weapon Model Foundry v2.0.0 lets artists paint fictional game props, inspect silhouettes and export animated GLBs." },
  { name: "RailShooterLab", category: "Games", description: "Rail Shooter Lab v2.0.0 lets you compare cover and dodge timing across two arcade campaigns at 120 ticks per second." },
  { name: "Outruin3D", category: "Games", description: "Outruin 3D v2.0.0 combines arcade racing, pursuit and cockpit driving with repeatable braking and handling experiments." },
  { name: "Level-Edit", category: "Games", description: "Level-Edit v2.0.0 lets designers change a map, test routes with simulated players and take over at the decisive turn." }
]);

// Editorial importance: group order and name order are intentional, never alphabetical.
// Keep this list exhaustive; the catalog check rejects omissions, duplicates and unknown names.
const PROJECT_GROUPS = Object.freeze([
  {
    id: "flagship", title: "Flagship projects", code: "01",
    note: "Start here. Foundational research, major platforms and signature creative work.",
    names: ["UFT-ID-3.0", "QEC", "QSOLQEC", "GALAXY", "QSOL-MESH", "OPT", "QSOL-NEXUS", "PSYCLE-LINUX", "E8_MUSIC"]
  },
  {
    id: "research", title: "Research & foundations", code: "02",
    note: "The wider research programme: models, frameworks and computational investigations.",
    names: ["res-rag", "CTC", "QSOL-GEO-REASON", "QSOL-SEMANTIC-RELAY", "ETHICS", "QSOL-MORPH", "QSOL-QEC-BRIDGE", "NS", "NS-SIM", "NS-LLM", "YANG-MILLS", "NEXUS", "LHC", "Trinite", "QSOL-SYNTHESIS", "CONSTRAINT-SHIFT", "NOTEBOOK", "RECEIPTS", "E8", "COSMO", "UFF", "TFT", "QAI-UFT", "RSH", "igm", "substratism", "AUSTRALIAN-FOR-AIS", "BLOCH", "TAS", "synergetics", "synergetics-viz", "synergetics2", "phalpern", "coin", "GLUBALL"]
  },
  {
    id: "systems", title: "Systems & tools", code: "03",
    note: "AI systems, security work and supporting tools from the constellation.",
    names: ["QSOL-BLUE-FORGE", "QSOL-SUBSTRATE", "AI-CONTEXT", "QSOL-CONTROL", "QSOL-ORACLE", "QSOL-IBAE", "QSOL-MACH", "PROVENANCE", "WORKBENCH", "RIVET", "RUNE", "ROADRUNNER", "QSOL-FED", "LATTICE", "QSOL-ARK", "QSOL-INT", "QSOL-IMPORT", "QSOL-THOTH", "HERESY-SEC", "QSOLAI", "QSOL-IMC-Desktop", "cbt", "sabine-gpt"]
  },
  {
    id: "experiments", title: "Sound, play & experiments", code: "04",
    note: "Explore the rest: sonification, games, visualisation and assorted computational heresy.",
    names: ["SPECTRAL", "SONIFICATION", "AIPAP", "res-rag-viz", "TONELAB", "SAW-1", "2DLab", "GAMES", "ARCADE", "QwakeTF", "CorpoWars", "BLOAT-OPS", "LOWBLOWLEGENDS", "QUICKSCOPER", "TrustMeBro", "ZERO-DAY-DREAD", "486", "RANDO", "QNTOY", "C64", "deepseekc64", "syn-son", "jitterbug", "SDMT-TATE-LAB", "VIZ", "GREEN_PR", "HERESY-API", "HERESY", "LCOS", "DORK", "WHOAMI-18437", "BRAINROTLLM", "GameTricks", "Demolab", "PQCR", "3DLab", "VANILLAJS", "WEAPON-MODEL-FOUNDRY", "RailShooterLab", "Outruin3D", "Level-Edit"]
  }
]);
const PRIORITY_NAMES = PROJECT_GROUPS.flatMap((group) => group.names);
const PRIORITY = new Map(PRIORITY_NAMES.map((name, index) => [name, index]));
const ORDERED_REPOS = [...REPOS].sort((a, b) => PRIORITY.get(a.name) - PRIORITY.get(b.name));

const state = {
  category: "ALL",
  query: ""
};

const elements = {
  grid: document.getElementById("repo-grid"),
  filters: document.getElementById("filters"),
  search: document.getElementById("repo-search"),
  total: document.getElementById("total-nodes"),
  visible: document.getElementById("visible-nodes"),
  result: document.getElementById("result-line"),
  scope: document.getElementById("scope-status"),
  empty: document.getElementById("empty-state"),
  random: document.getElementById("random-node"),
  copy: document.getElementById("copy-link"),
  toast: document.getElementById("toast"),
  canvas: document.getElementById("sky"),
  backTop: document.getElementById("back-top")
};

const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
let visibleRepos = [...ORDERED_REPOS];
let toastTimer = null;
let resizeFrame = null;

function repoUrl(name) {
  return `https://github.com/${OWNER}/${encodeURIComponent(name)}`;
}

function nodeNumber(name) {
  return String(PRIORITY.get(name) + 1).padStart(2, "0");
}

function buildFilters() {
  ["ALL", ...CATEGORY_ORDER].forEach((category) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "filter-button";
    button.dataset.category = category;
    button.textContent = category === "ALL" ? "ALL FIELDS" : CATEGORY_CODES[category];
    button.setAttribute("aria-pressed", category === "ALL" ? "true" : "false");
    button.addEventListener("click", () => {
      state.category = category;
      render();
    });
    elements.filters.appendChild(button);
  });
}

function createCard(repo) {
  const article = document.createElement("article");
  article.className = "repo-card";
  article.dataset.category = repo.category;

  const link = document.createElement("a");
  link.href = repoUrl(repo.name);
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  link.setAttribute("aria-label", `Open ${repo.name} on GitHub`);

  const meta = document.createElement("div");
  meta.className = "node-meta";

  const id = document.createElement("span");
  id.textContent = `#${nodeNumber(repo.name)}`;

  const category = document.createElement("span");
  category.textContent = CATEGORY_CODES[repo.category];

  const title = document.createElement("h4");
  title.textContent = repo.name;

  const description = document.createElement("p");
  description.className = "repo-description";
  description.textContent = repo.description;

  const path = document.createElement("p");
  path.className = "repo-path";
  path.textContent = `${OWNER}/${repo.name}`;

  const open = document.createElement("span");
  open.className = "open-node";
  open.textContent = "OPEN REPOSITORY ↗";

  meta.append(id, category);
  link.append(meta, title, description, path, open);
  article.appendChild(link);
  return article;
}

function filteredRepos() {
  const query = state.query.trim().toLowerCase();
  // Resolve against the full directory before filtering. Keep bare text searches such as "486".
  const number = /^#?(\d+)$/.exec(query);
  const position = number && Number(number[1]);
  const byNumber = number && (query.startsWith("#") || position <= ORDERED_REPOS.length);
  return ORDERED_REPOS.filter((repo) => {
    if (state.category !== "ALL" && repo.category !== state.category) return false;
    if (byNumber) return repo === ORDERED_REPOS[position - 1];
    return !query || `${repo.name} ${repo.description} ${repo.category} ${CATEGORY_CODES[repo.category]}`.toLowerCase().includes(query);
  });
}

function render() {
  visibleRepos = filteredRepos();
  const fragment = document.createDocumentFragment();

  for (const group of PROJECT_GROUPS) {
    const repos = visibleRepos.filter((repo) => group.names.includes(repo.name));
    if (!repos.length) continue;

    const section = document.createElement("section");
    section.className = `project-group ${group.id}`;
    section.setAttribute("aria-labelledby", `group-${group.id}`);
    const heading = document.createElement("div");
    heading.className = "group-heading";
    const title = document.createElement("h3");
    title.id = `group-${group.id}`;
    title.textContent = `${group.code} / ${group.title}`;
    const count = document.createElement("span");
    count.textContent = `${String(repos.length).padStart(2, "0")} PROJECTS`;
    heading.append(title, count);
    const note = document.createElement("p");
    note.className = "group-note";
    note.textContent = group.note;
    const grid = document.createElement("div");
    grid.className = "repo-grid";
    for (const repo of repos) grid.appendChild(createCard(repo));
    section.append(heading, note, grid);
    fragment.appendChild(section);
  }

  elements.grid.replaceChildren(fragment);
  elements.empty.hidden = visibleRepos.length !== 0;
  elements.visible.textContent = String(visibleRepos.length);
  elements.total.textContent = String(REPOS.length);
  elements.result.textContent = `${visibleRepos.length} / ${REPOS.length} NODES VISIBLE / PRIORITY ORDER`;
  elements.scope.textContent = `${state.category === "ALL" ? "ALL SIGNALS" : CATEGORY_CODES[state.category]} / ${visibleRepos.length} NODES`;

  elements.filters.querySelectorAll("button").forEach((button) => {
    const active = button.dataset.category === state.category;
    button.classList.toggle("is-active", active);
    button.setAttribute("aria-pressed", active ? "true" : "false");
  });

  drawSky();
}

function showToast(message) {
  window.clearTimeout(toastTimer);
  elements.toast.textContent = message;
  elements.toast.classList.add("is-visible");
  toastTimer = window.setTimeout(() => elements.toast.classList.remove("is-visible"), 1800);
}

async function copyCurrentLink() {
  try {
    await navigator.clipboard.writeText(window.location.href);
    showToast("ARCHIVE LINK COPIED");
  } catch {
    window.prompt("Copy this archive link:", window.location.href);
  }
}

function openRandomNode() {
  if (!visibleRepos.length) {
    showToast("NO VISIBLE NODE TO OPEN");
    return;
  }
  const repo = visibleRepos[Math.floor(Math.random() * visibleRepos.length)];
  window.open(repoUrl(repo.name), "_blank", "noopener,noreferrer");
}

function hashString(value) {
  let hash = 2166136261;
  for (let i = 0; i < value.length; i += 1) {
    hash ^= value.charCodeAt(i);
    hash = Math.imul(hash, 16777619);
  }
  return hash >>> 0;
}

function mulberry32(seed) {
  return function random() {
    let value = seed += 0x6D2B79F5;
    value = Math.imul(value ^ (value >>> 15), value | 1);
    value ^= value + Math.imul(value ^ (value >>> 7), value | 61);
    return ((value ^ (value >>> 14)) >>> 0) / 4294967296;
  };
}

function pointForRepo(repo, width, height) {
  const random = mulberry32(hashString(repo.name));
  const marginX = Math.min(100, width * 0.08);
  const marginY = Math.min(90, height * 0.09);
  return {
    x: marginX + random() * Math.max(1, width - marginX * 2),
    y: marginY + random() * Math.max(1, height - marginY * 2),
    repo
  };
}

function canvasSize() {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const width = window.innerWidth;
  const height = window.innerHeight;

  if (elements.canvas.width !== Math.floor(width * dpr) || elements.canvas.height !== Math.floor(height * dpr)) {
    elements.canvas.width = Math.floor(width * dpr);
    elements.canvas.height = Math.floor(height * dpr);
    elements.canvas.style.width = `${width}px`;
    elements.canvas.style.height = `${height}px`;
  }

  const context = elements.canvas.getContext("2d");
  context.setTransform(dpr, 0, 0, dpr, 0, 0);
  return { context, width, height };
}

function drawBackgroundStars(context, width, height) {
  const random = mulberry32(0x51534F4C);
  const count = Math.max(90, Math.min(230, Math.floor((width * height) / 8500)));
  context.save();

  for (let i = 0; i < count; i += 1) {
    const x = random() * width;
    const y = random() * height;
    const radius = random() < 0.88 ? 0.55 : 1.05;
    const alpha = 0.12 + random() * 0.34;
    context.beginPath();
    context.fillStyle = `rgba(112, 221, 234, ${alpha})`;
    context.arc(x, y, radius, 0, Math.PI * 2);
    context.fill();
  }

  context.restore();
}

function drawConnections(context, points) {
  const groups = new Map();
  for (const point of points) {
    if (!groups.has(point.repo.category)) groups.set(point.repo.category, []);
    groups.get(point.repo.category).push(point);
  }

  context.save();
  context.lineWidth = 0.65;
  context.strokeStyle = "rgba(106, 149, 223, 0.14)";

  for (const group of groups.values()) {
    const ordered = [...group].sort((a, b) => hashString(a.repo.name) - hashString(b.repo.name));
    for (let i = 1; i < ordered.length; i += 1) {
      const a = ordered[i - 1];
      const b = ordered[i];
      context.beginPath();
      context.moveTo(a.x, a.y);
      context.lineTo(b.x, b.y);
      context.stroke();
    }
  }

  context.restore();
}

function drawNodes(context, points) {
  const labelNodes = points.length <= 14;
  context.save();

  for (const point of points) {
    context.beginPath();
    context.fillStyle = "rgba(112, 221, 234, 0.92)";
    context.shadowBlur = 12;
    context.shadowColor = "rgba(112, 221, 234, 0.32)";
    context.arc(point.x, point.y, 2.2, 0, Math.PI * 2);
    context.fill();

    context.beginPath();
    context.strokeStyle = "rgba(155, 189, 255, 0.32)";
    context.lineWidth = 0.7;
    context.arc(point.x, point.y, 5.4, 0, Math.PI * 2);
    context.stroke();

    if (labelNodes) {
      context.shadowBlur = 0;
      context.fillStyle = "rgba(231, 240, 250, 0.58)";
      context.font = "10px ui-monospace, monospace";
      context.fillText(point.repo.name, point.x + 9, point.y - 6);
    }
  }

  context.restore();
}

function drawSky() {
  if (!elements.canvas) return;
  const { context, width, height } = canvasSize();
  context.clearRect(0, 0, width, height);
  drawBackgroundStars(context, width, height);
  const points = visibleRepos.map((repo) => pointForRepo(repo, width, height));
  drawConnections(context, points);
  drawNodes(context, points);
}

function resetFilters() {
  state.category = "ALL";
  state.query = "";
  elements.search.value = "";
  render();
}

elements.search.addEventListener("input", (event) => {
  state.query = event.currentTarget.value;
  render();
});

document.querySelectorAll(".directory-strip a").forEach((link) => {
  link.addEventListener("click", () => resetFilters());
});

elements.copy.addEventListener("click", copyCurrentLink);
elements.random.addEventListener("click", openRandomNode);
elements.backTop.addEventListener("click", (event) => {
  event.preventDefault();
  window.scrollTo({ top: 0, behavior: reduceMotion.matches ? "auto" : "smooth" });
});

window.addEventListener("keydown", (event) => {
  const target = event.target;
  const typing = target instanceof HTMLInputElement || target instanceof HTMLTextAreaElement || target?.isContentEditable;

  if (event.key === "/" && !typing) {
    event.preventDefault();
    elements.search.focus();
  }

  if (event.key === "Escape") {
    resetFilters();
    elements.search.blur();
  }
});

window.addEventListener("resize", () => {
  window.cancelAnimationFrame(resizeFrame);
  resizeFrame = window.requestAnimationFrame(drawSky);
});

buildFilters();
render();
