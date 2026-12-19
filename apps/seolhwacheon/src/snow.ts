/** Light pixel snow over the whole picture. Stays off for people who asked their system for less motion. */
export function snowfall(canvas: HTMLCanvasElement) {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) { canvas.remove(); return; }
  const c = canvas.getContext('2d')!, flakes = Array.from({ length: 70 }, (_, i) => ({ x: (i * .6180339) % 1, y: (i * .3819) % 1, size: i % 5 ? 2 : 3, speed: 18 + i % 7 * 5, sway: i }));
  let last = 0;
  const fit = () => { canvas.width = innerWidth; canvas.height = innerHeight; }; fit(); addEventListener('resize', fit);
  const draw = (t: number) => {
    requestAnimationFrame(draw); const dt = Math.min(.1, (t - last) / 1000); if (dt < .03) return; last = t;
    c.clearRect(0, 0, canvas.width, canvas.height); c.fillStyle = '#ffffffcc';
    for (const f of flakes) { f.y += f.speed * dt / canvas.height; if (f.y > 1) f.y -= 1; c.fillRect(Math.round(f.x * canvas.width + Math.sin(t / 1400 + f.sway) * 9), Math.round(f.y * canvas.height), f.size, f.size); }
  };
  requestAnimationFrame(draw);
}
