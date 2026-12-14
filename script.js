const header = document.querySelector("header");
const menu = header.querySelector(".menu");
const navigation = header.querySelector("nav");
const language = header.querySelector(".language");

menu.hidden = false;
header.classList.add("menu-ready");
const closeMenu = () => menu.setAttribute("aria-expanded", "false");
menu.addEventListener("click", () => {
  const open = menu.getAttribute("aria-expanded") !== "true";
  menu.setAttribute("aria-expanded", String(open));
  if (open) navigation.querySelector("a").focus({ preventScroll: true });
});
document.addEventListener("click", event => {
  if (!menu.contains(event.target)) closeMenu();
});
document.addEventListener("keydown", event => {
  if (event.key === "Escape" && menu.getAttribute("aria-expanded") === "true") {
    closeMenu();
    menu.focus();
  }
});
header.addEventListener("focusout", event => {
  if (!header.contains(event.relatedTarget)) closeMenu();
});

const carousel = document.querySelector("#projects");
const stage = carousel.querySelector(".stage");
const slides = [...carousel.querySelectorAll(".slide")];
const choices = [...carousel.querySelectorAll(".choice")];
const status = carousel.querySelector(".status");
const rotate = carousel.querySelector(".rotate");
const reduced = matchMedia("(prefers-reduced-motion: reduce)");
const interval = 8500;
carousel.style.setProperty("--interval", interval + "ms");
let active = 0;
let timer;
let playing = !reduced.matches;
let visible = true;

function schedule() {
  clearTimeout(timer);
  const running = playing && visible && !document.hidden;
  carousel.classList.toggle("is-playing", running);
  if (running) timer = setTimeout(() => show(active + 1), interval);
}

function setPlaying(enabled) {
  playing = enabled;
  rotate.classList.toggle("paused", !playing);
  rotate.setAttribute("aria-label", playing ? rotate.dataset.pause : rotate.dataset.play);
  schedule();
}

function show(requested, manual = false) {
  if (manual) setPlaying(false);
  const next = (requested + slides.length) % slides.length;
  if (next !== active) {
    const old = slides[active];
    const current = slides[next];
    old.classList.remove("is-active");
    old.inert = true;
    old.setAttribute("aria-hidden", "true");
    choices[active].classList.remove("is-active");
    choices[active].setAttribute("aria-pressed", "false");
    current.classList.add("is-active");
    current.inert = false;
    current.removeAttribute("aria-hidden");
    choices[next].classList.add("is-active");
    choices[next].setAttribute("aria-pressed", "true");
    active = next;
    if (manual) status.textContent = current.querySelector("h2").textContent;
    language.hash = current.id;
    if (!reduced.matches && window.gsap) {
      gsap.fromTo(current.querySelector(".scene"), { scale: 1.045 },
        { scale: 1, duration: 1.3, ease: "power2.out", overwrite: true });
      gsap.fromTo(current.querySelectorAll(".copy > *"), { y: 12, opacity: 0 },
        { y: 0, opacity: 1, stagger: .055, duration: .5, ease: "power2.out", overwrite: true });
    }
  }
  schedule();
}

choices.forEach((choice, index) => {
  choice.setAttribute("role", "button");
  choice.setAttribute("aria-pressed", String(index === active));
  choice.addEventListener("click", event => {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    show(index, true);
  });
  choice.addEventListener("keydown", event => {
    if (event.key === " ") {
      event.preventDefault();
      show(index, true);
    }
  });
});
carousel.querySelector(".controls").hidden = false;
carousel.querySelector(".previous").addEventListener("click", () => show(active - 1, true));
carousel.querySelector(".next").addEventListener("click", () => show(active + 1, true));
rotate.addEventListener("click", () => setPlaying(!playing));
carousel.addEventListener("focusin", event => {
  if (event.target !== rotate && event.target.matches(":focus-visible")) setPlaying(false);
});
carousel.addEventListener("keydown", event => {
  if (event.key !== "ArrowRight" && event.key !== "ArrowLeft") return;
  event.preventDefault();
  show(active + (event.key === "ArrowRight" ? 1 : -1), true);
  if (event.target.closest(".choice")) choices[active].focus({ preventScroll: true });
  if (event.target.closest(".visit")) slides[active].querySelector(".visit").focus({ preventScroll: true });
});

let touch;
stage.addEventListener("pointerdown", event => {
  if (!event.isPrimary || event.pointerType === "mouse" || event.target.closest("button, a")) return;
  touch = event;
  stage.setPointerCapture(event.pointerId);
});
stage.addEventListener("pointerup", event => {
  if (touch?.pointerId !== event.pointerId) return;
  const dx = event.clientX - touch.clientX;
  const dy = event.clientY - touch.clientY;
  touch = null;
  if (Math.abs(dx) > Math.max(40, Math.abs(dy) * 1.4)) show(active + (dx < 0 ? 1 : -1), true);
});
stage.addEventListener("pointercancel", () => { touch = null; });

new IntersectionObserver(([entry]) => {
  visible = entry.isIntersecting;
  schedule();
}, { threshold: .15 }).observe(stage);
document.addEventListener("visibilitychange", schedule);
reduced.addEventListener("change", () => setPlaying(!reduced.matches));
function showLinkedProject() {
  const linked = slides.findIndex(slide => "#" + slide.id === location.hash);
  if (linked >= 0) show(linked, true);
  if (location.hash === "#projects") show(0);
}
setPlaying(playing);
showLinkedProject();
window.addEventListener("hashchange", showLinkedProject);
navigation.querySelector('a[href="#projects"]').addEventListener("click", event => {
  if (location.hash === "#projects" && !event.metaKey && !event.ctrlKey && !event.shiftKey) show(0);
});

const archive = document.querySelector(".history");
const years = archive.querySelector(".years");
const timeline = archive.querySelector(".timeline");
function filterNews(year) {
  for (const button of years.querySelectorAll("button")) {
    button.setAttribute("aria-pressed", String(button.dataset.year === year));
  }
  for (const row of timeline.children) {
    row.hidden = !row.querySelector("time").dateTime.startsWith(year);
  }
}
years.hidden = false;
years.addEventListener("click", event => {
  const choice = event.target.closest("button");
  if (!choice) return;
  filterNews(choice.dataset.year);
  timeline.scrollTop = 0;
  window.ScrollTrigger?.refresh();
});
archive.addEventListener("toggle", () => window.ScrollTrigger?.refresh());

document.addEventListener("click", event => {
  const link = event.target.closest("a[href]");
  if (!link || link.target === "_blank" || event.defaultPrevented || event.button !== 0 ||
      event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  if (!link.closest("#news")) {
    if (history.state?.news) {
      const { news, ...state } = history.state;
      history.replaceState(state, "");
    }
    return;
  }
  const news = {
    open: archive.open,
    year: years.querySelector('[aria-pressed="true"]').dataset.year,
    listTop: timeline.scrollTop,
    pageTop: window.scrollY
  };
  history.replaceState({ ...history.state, news }, "");
});

function restoreNews(event) {
  const news = history.state?.news;
  if (!news) return;
  if (event.type === "pageshow" && !event.persisted &&
      performance.getEntriesByType("navigation")[0]?.type === "reload") return;
  archive.open = news.open;
  filterNews(news.year);
  document.fonts.ready.then(() => requestAnimationFrame(() => {
    if (history.state?.news !== news) return;
    timeline.scrollTop = news.listTop;
    window.scrollTo({ top: news.pageTop, behavior: "instant" });
  }));
}
window.addEventListener("pageshow", restoreNews);
window.addEventListener("popstate", restoreNews);

const visitorMap = document.querySelector(".visitor-map");
if (visitorMap && location.hostname === "amap-cvlab.github.io") {
  const counter = new Image();
  counter.fetchPriority = "low";
  counter.src = visitorMap.dataset.counter;
}

if (window.gsap && window.ScrollTrigger) {
  gsap.registerPlugin(ScrollTrigger);
  gsap.matchMedia().add("(prefers-reduced-motion: no-preference)", () => {
    for (const selector of ["#news .highlights li", ".intro > *", ".areas details"]) {
      const items = document.querySelectorAll(selector);
      gsap.from(items, {
        y: 16, opacity: .35, duration: .55, stagger: .06, ease: "power2.out",
        clearProps: "opacity,transform",
        scrollTrigger: { trigger: items[0], start: "top 96%", once: true }
      });
    }
  });
}
