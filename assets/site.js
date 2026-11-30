// Before/after sliders
document.querySelectorAll(".ba input").forEach((r) => {
  const box = r.closest(".ba"), after = box.querySelector(".after"), bar = box.querySelector(".bar");
  const set = () => { after.style.clipPath = `inset(0 0 0 ${r.value}%)`; bar.style.left = r.value + "%"; };
  r.addEventListener("input", set); set();
});
// Play reels only when visible (saves data on mobile)
const io = new IntersectionObserver((es) => es.forEach((x) => {
  const v = x.target; if (x.isIntersecting) { v.preload = "auto"; v.play().catch(() => {}); } else v.pause();
}), { threshold: 0.4 });
document.querySelectorAll("video[data-autoplay]").forEach((v) => io.observe(v));
