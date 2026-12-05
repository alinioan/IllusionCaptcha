import React, { useEffect, useRef } from 'react';

interface PulsingHoleCanvasProps {
    intensity: number; // ex. -10..10 sau 0..10
}

export const PulsingHoleCanvas: React.FC<PulsingHoleCanvasProps> = ({ intensity }) => {
    const canvasRef = useRef<HTMLCanvasElement | null>(null);

    useEffect(() => {
        const canvas = canvasRef.current;
        if (!canvas) return;
        const ctx = canvas.getContext('2d');
        if (!ctx) return;

        let animId: number;
        const startTime = performance.now();

        const width = canvas.width;
        const height = canvas.height;
        const cx = width / 2;
        const cy = height / 2;

        const render = (now: number) => {
            const elapsed = (now - startTime) / 1000; // secunde

            // Dacă intensitatea este 0, rămâne fără puls (factor = 1)
            const absIntensity = Math.min(Math.abs(intensity), 10);
            const directionSign = intensity < 0 ? -1 : 1;

            const pulseSpeed = 1.4 + absIntensity * 0.25;
            const pulseAmplitude = (absIntensity / 10) * 0.28; // până la ±28% din rază
            const wave = Math.sin(elapsed * pulseSpeed * Math.PI * 2);
            const scaleFactor = absIntensity === 0 ? 1 : 1 + wave * pulseAmplitude * directionSign;

            ctx.clearRect(0, 0, width, height);

            // Fundal deschis cu grilă fină de puncte (ajută la percepția expansiunii/contracției)
            ctx.fillStyle = '#f8fafc';
            ctx.fillRect(0, 0, width, height);

            ctx.fillStyle = '#0f172a';
            const step = 18;
            for (let x = step / 2; x < width; x += step) {
                for (let y = step / 2; y < height; y += step) {
                    const dx = x - cx;
                    const dy = y - cy;
                    const dist = Math.hypot(dx, dy);
                    // Punctele din jurul găurii se deplasează ușor radial în sincron cu pulsul
                    const radialShift = dist > 20 ? (scaleFactor - 1) * 14 : 0;
                    const angle = Math.atan2(dy, dx);
                    const px = x + Math.cos(angle) * radialShift;
                    const py = y + Math.sin(angle) * radialShift;

                    ctx.beginPath();
                    ctx.arc(px, py, 2.2, 0, Math.PI * 2);
                    ctx.fill();
                }
            }

            // Contur de referință fix (dimensiunea de bază)
            const baseRx = 46;
            const baseRy = 34;
            ctx.save();
            ctx.strokeStyle = 'rgba(79, 70, 229, 0.35)';
            ctx.setLineDash([4, 4]);
            ctx.lineWidth = 1.5;
            ctx.beginPath();
            ctx.ellipse(cx, cy, baseRx, baseRy, 0, 0, Math.PI * 2);
            ctx.stroke();
            ctx.restore();

            // Gaura întunecată pulsatilă cu gradient radial
            const rx = Math.max(12, baseRx * scaleFactor);
            const ry = Math.max(10, baseRy * scaleFactor);

            ctx.save();
            ctx.translate(cx, cy);
            ctx.scale(rx / baseRx, ry / baseRy);

            const grad = ctx.createRadialGradient(0, 0, 6, 0, 0, baseRx * 1.35);
            grad.addColorStop(0, 'rgba(0, 0, 0, 1)');
            grad.addColorStop(0.65, 'rgba(9, 9, 11, 0.95)');
            grad.addColorStop(1, 'rgba(9, 9, 11, 0)');

            ctx.fillStyle = grad;
            ctx.beginPath();
            ctx.ellipse(0, 0, baseRx * 1.35, baseRy * 1.35, 0, 0, Math.PI * 2);
            ctx.fill();
            ctx.restore();

            animId = requestAnimationFrame(render);
        };

        animId = requestAnimationFrame(render);

        return () => {
            if (animId) cancelAnimationFrame(animId);
        };
    }, [intensity]);

    return (
        <div className="my-3 flex flex-col items-center justify-center overflow-hidden rounded-lg border border-slate-200 bg-slate-50 p-2">
            <canvas
                ref={canvasRef}
                width={340}
                height={140}
                className="block w-full max-w-[340px] rounded-md"
            />
            <div className="mt-1.5 flex w-full max-w-[340px] items-center justify-between px-1 text-[11px] text-slate-500">
                <span>Puls continuu (60fps)</span>
                <span className="font-mono font-semibold text-indigo-600">
          {intensity === 0 ? 'Static (0)' : `Amplitudine: ${intensity > 0 ? `+${intensity}` : intensity}`}
        </span>
            </div>
        </div>
    );
};