import React, { useEffect, useRef } from 'react';
import { ChallengeDefinition } from '../../types/challenge.types';

interface StimulusRendererProps {
    challenge: ChallengeDefinition;
    answerValue: any;
    onAnswerChange: (val: any) => void;
    onMediaReady: () => void;
}

export const StimulusRenderer: React.FC<StimulusRendererProps> = ({
                                                                      challenge,
                                                                      answerValue,
                                                                      onAnswerChange,
                                                                      onMediaReady,
                                                                  }) => {
    const canvasRef = useRef<HTMLCanvasElement | null>(null);

    useEffect(() => {
        if (!challenge.mediaUrl) {
            onMediaReady();
        }
    }, [challenge.id, challenge.mediaUrl, onMediaReady]);

    useEffect(() => {
        if (challenge.mediaUrl || !canvasRef.current) return;
        const canvas = canvasRef.current;
        const ctx = canvas.getContext('2d');
        if (!ctx) return;

        let animId: number;
        const w = canvas.width;
        const h = canvas.height;
        ctx.clearRect(0, 0, w, h);

        if (challenge.category === 'Blackhole') {
            ctx.fillStyle = '#ffffff';
            ctx.fillRect(0, 0, w, h);
            ctx.fillStyle = '#000000';
            for (let x = 24; x < w; x += 36) {
                for (let y = 24; y < h; y += 36) {
                    ctx.beginPath();
                    ctx.ellipse(x, y, 7, 4, 0, 0, Math.PI * 2);
                    ctx.fill();
                }
            }
            const grad = ctx.createRadialGradient(w / 2, h / 2, 20, w / 2, h / 2, 135);
            grad.addColorStop(0, 'rgba(0,0,0,1)');
            grad.addColorStop(0.55, 'rgba(0,0,0,0.92)');
            grad.addColorStop(1, 'rgba(0,0,0,0)');
            ctx.fillStyle = grad;
            ctx.fillRect(0, 0, w, h);
        } else if (challenge.category === 'CafeWall') {
            const rows = 8;
            const rowH = h / rows;
            const tileW = 48;
            const offsets = [0, 14, 28, 14, 0, 14, 28, 14];
            for (let r = 0; r < rows; r++) {
                for (let c = -1; c < w / tileW + 2; c++) {
                    ctx.fillStyle = c % 2 === 0 ? '#111827' : '#f8fafc';
                    ctx.fillRect(c * tileW + offsets[r], r * rowH, tileW, rowH - 2);
                }
                ctx.fillStyle = '#808080';
                ctx.fillRect(0, (r + 1) * rowH - 2, w, 2);
            }
        } else if (challenge.category === 'Dotill') {
            ctx.fillStyle = '#ffffff';
            ctx.fillRect(0, 0, w, h);
            const step = 80;
            const bar = 16;
            ctx.fillStyle = '#111111';
            for (let x = 40; x < w; x += step) {
                for (let y = 40; y < h; y += step) {
                    ctx.fillRect(x, y, step - bar, step - bar);
                }
            }
        } else if (challenge.category === 'Whiteill') {
            const stripes = 14;
            const sh = h / stripes;
            for (let i = 0; i < stripes; i++) {
                ctx.fillStyle = i % 2 === 0 ? '#111111' : '#f1f5f9';
                ctx.fillRect(0, i * sh, w, sh);
            }
            ctx.fillStyle = '#808080';
            for (let i = 2; i < stripes - 2; i += 2) {
                ctx.fillRect(70, i * sh, 80, sh);
                ctx.fillRect(w - 150, (i + 1) * sh, 80, sh);
            }
            ctx.fillStyle = '#ef4444';
            ctx.font = 'bold 14px sans-serif';
            ctx.fillText('Bar A', 90, 22);
            ctx.fillText('Bar B', w - 130, 22);
        } else if (challenge.category === 'CCOB') {
            const imgData = ctx.createImageData(w, h);
            const mid = w / 2;
            for (let x = 0; x < w; x++) {
                const d = x - mid;
                let lum = 128;
                if (Math.abs(d) < 45) {
                    lum = d < 0 ? 128 + 38 * (1 + d / 45) : 128 - 38 * (1 - d / 45);
                }
                for (let y = 0; y < h; y++) {
                    const idx = (y * w + x) * 4;
                    imgData.data[idx] = lum;
                    imgData.data[idx + 1] = lum;
                    imgData.data[idx + 2] = lum;
                    imgData.data[idx + 3] = 255;
                }
            }
            ctx.putImageData(imgData, 0, 0);
            ctx.fillStyle = '#ffffff';
            ctx.font = 'bold 14px sans-serif';
            ctx.fillText('LEFT', 30, 30);
            ctx.fillText('RIGHT', w - 75, 30);
        } else if (challenge.category === 'Footsteps') {
            let pos = 0;
            const renderStep = () => {
                const stripeW = 16;
                for (let x = 0; x < w; x += stripeW) {
                    ctx.fillStyle = (x / stripeW) % 2 === 0 ? '#0f172a' : '#f8fafc';
                    ctx.fillRect(x, 0, stripeW, h);
                }
                pos = (pos + 1.4) % (w + 80);
                ctx.fillStyle = '#1e3a8a';
                ctx.fillRect(pos - 60, 55, 60, 26);
                ctx.fillStyle = '#facc15';
                ctx.fillRect(pos - 60, h - 81, 60, 26);

                ctx.fillStyle = '#ef4444';
                ctx.fillRect(w / 2 - 5, h / 2 - 5, 10, 10);
                animId = requestAnimationFrame(renderStep);
            };
            renderStep();
        } else {
            ctx.fillStyle = '#1e293b';
            ctx.fillRect(0, 0, w, h);
            ctx.fillStyle = '#94a3b8';
            ctx.font = '14px sans-serif';
            ctx.textAlign = 'center';
            ctx.fillText(`Stimulus Asset: ${challenge.category}`, w / 2, h / 2);
        }

        return () => {
            if (animId) cancelAnimationFrame(animId);
        };
    }, [challenge]);

    const toggleDotZone = (zoneId: number) => {
        const currentPoints: number[] = answerValue?.points ?? [];
        const updated = currentPoints.includes(zoneId)
            ? currentPoints.filter((id) => id !== zoneId)
            : [...currentPoints, zoneId];
        onAnswerChange({ points: updated, none: false });
    };

    return (
        <div className="relative inline-flex items-center justify-center">
            {challenge.mediaUrl ? (
                <img
                    key={challenge.id}
                    src={challenge.mediaUrl}
                    alt="Visual stimulus"
                    draggable={false}
                    onLoad={onMediaReady}
                    style={{
                        maxWidth: '420px',
                        maxHeight: '420px',
                    }}
                    className="block h-auto w-auto max-h-[420px] max-w-[420px] object-contain select-none"
                />
            ) : (
                <canvas
                    key={challenge.id}
                    ref={canvasRef}
                    width={420}
                    height={420}
                    className="block max-h-[420px] max-w-[420px]"
                />
            )}

            {challenge.category === 'Dotill' && (
                <div className="pointer-events-none absolute inset-0 grid grid-cols-3 grid-rows-3 p-8">
                    {[1, 2, 3, 4, 5, 6, 7, 8, 9].map((num) => {
                        const isSelected = (answerValue?.points ?? []).includes(num);
                        return (
                            <div key={num} className="flex items-center justify-center">
                                <button
                                    type="button"
                                    onClick={() => toggleDotZone(num)}
                                    className={`pointer-events-auto flex h-7 w-7 items-center justify-center rounded-full border text-xs font-bold transition-all ${
                                        isSelected
                                            ? 'scale-110 border-indigo-400 bg-indigo-600 text-white shadow-md'
                                            : 'border-slate-400/70 bg-white/85 text-slate-800 hover:bg-indigo-100'
                                    }`}
                                >
                                    {num}
                                </button>
                            </div>
                        );
                    })}
                </div>
            )}
        </div>
    );
};