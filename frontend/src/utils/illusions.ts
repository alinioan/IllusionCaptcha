// All diagrams share the same coordinate system as their verification overlays.
export function diagram(content: string) {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 440">${content}</svg>`;
  return 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
}

const ink = '#202128';
const paper = '#f2efdf';
const circle = (x: number, y: number, r: number, color: string) =>
  `<circle cx="${x}" cy="${y}" r="${r}" fill="${color}"/>`;

// Twisted checkerboard bands create a vortex around a fixed central target.
function vortex() {
  const paths = [];
  const point = (r: number, a: number) =>
    `${(320 + r * Math.cos(a)).toFixed(2)},${(220 + r * Math.sin(a)).toFixed(2)}`;
  for (let band = 0; band < 9; band++) {
    const r = 205 * Math.pow(0.78, band);
    const inner = r * 0.78;
    for (let k = 0; k < 32; k += 2) {
      const a = ((k + band * 1.6) * Math.PI) / 16;
      const b = a + Math.PI / 16;
      paths.push(
        `<path fill="${ink}" d="M${point(r, a)} A${r} ${r} 0 0 1 ${point(r, b)} Q${point((r + inner) / 2, b + 0.12)} ${point(inner, b + 0.32)} A${inner} ${inner} 0 0 0 ${point(inner, a + 0.32)} Q${point((r + inner) / 2, a + 0.12)} ${point(r, a)}Z"/>`,
      );
    }
  }
  return diagram(
    circle(320, 220, 205, paper) +
      paths.join('') +
      circle(320, 220, 21, ink) +
      circle(320, 220, 6, '#ff654e'),
  );
}

function cluster(x: number, radius: number, distance: number) {
  return (
    Array.from({ length: 6 }, (_, i) => {
      const a = (i * Math.PI) / 3;
      return circle(
        x + distance * Math.cos(a),
        220 + distance * Math.sin(a),
        radius,
        paper,
      );
    }).join('') + circle(x, 220, 26, '#ff775e')
  );
}

export const illustrations = {
  vortex: vortex(),
  arrows: diagram(
    '<g fill="none" stroke="#f2efdf" stroke-width="8"><path d="M170 145H470 M211 107L170 145L211 183 M429 107L470 145L429 183"/><path d="M170 290H470 M129 252L170 290L129 328 M511 252L470 290L511 328"/></g>',
  ),
  circles: diagram(cluster(164, 38, 78) + cluster(468, 14, 48)),
  rails: diagram(
    '<path d="M115 400L292 40 M525 400L348 40" fill="none" stroke="#f2efdf" stroke-width="7"/><path d="M254 146H386 M254 315H386" stroke="#ffb800" stroke-width="14"/>',
  ),
  shades: diagram(
    '<rect x="55" y="95" width="265" height="250" fill="#454650"/><rect x="320" y="95" width="265" height="250" fill="#e1dfd5"/><path d="M148 180h80v80h-80z M412 180h80v80h-80z" fill="#999999"/>',
  ),
};
