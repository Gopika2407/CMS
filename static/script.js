// Flash auto-dismiss
document.addEventListener("DOMContentLoaded", () => {
  setTimeout(() => {
    document.querySelectorAll(".flash").forEach(el => {
      el.style.transition = "opacity .5s, transform .5s";
      el.style.opacity = "0";
      el.style.transform = "translateY(-6px)";
      setTimeout(() => el.remove(), 500);
    });
  }, 3500);
});

// Ripple effect on buttons
document.addEventListener("click", (e) => {
  const btn = e.target.closest(".btn");
  if (!btn) return;
  const r = document.createElement("span");
  const rect = btn.getBoundingClientRect();
  const size = Math.max(rect.width, rect.height);
  r.className = "r";
  r.style.width = r.style.height = size + "px";
  r.style.left = (e.clientX - rect.left - size / 2) + "px";
  r.style.top  = (e.clientY - rect.top  - size / 2) + "px";
  btn.appendChild(r);
  setTimeout(() => r.remove(), 600);
});

// Lightweight 3D tilt (no library)
(function(){
  const els = document.querySelectorAll("[data-tilt]");
  els.forEach(el => {
    const strength = 10; // degrees
    let xp = 0, yp = 0;
    function onMove(e){
      const rect = el.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;
      const rx = ((y / rect.height) - 0.5) * -strength;
      const ry = ((x / rect.width)  - 0.5) *  strength;
      xp = ry; yp = rx;
      el.style.transform = `perspective(800px) rotateX(${yp}deg) rotateY(${xp}deg) translateZ(0)`;
    }
    function reset(){
      el.style.transform = "perspective(800px) rotateX(0) rotateY(0) translateZ(0)";
    }
    el.addEventListener("mousemove", onMove);
    el.addEventListener("mouseleave", reset);
    el.addEventListener("touchmove", (e) => {
      const t = e.touches[0];
      onMove({ clientX: t.clientX, clientY: t.clientY });
    }, {passive:true});
    el.addEventListener("touchend", reset);
  });
})();
