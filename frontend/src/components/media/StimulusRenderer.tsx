import React, { useEffect, useRef, useState } from 'react';
import { ChallengeDefinition } from '../../types/challenge.types';
import type { ChallengeOption } from '../../types/challenge.types';
import { getCopy, Language } from '../../i18n';
import cafeWallImage from '../../assets/cafeWall.png';

interface StimulusRendererProps {
    challenge: ChallengeDefinition;
    language: Language;
    answerValue: any;
    onAnswerChange: (val: any) => void;
    onMediaReady: () => void;
}

export const StimulusRenderer: React.FC<StimulusRendererProps> = ({
                                                                      challenge,
                                                                      language,
                                                                      answerValue,
                                                                      onAnswerChange,
                                                                      onMediaReady,
                                                                  }) => {
    const canvasRef = useRef<HTMLCanvasElement | null>(null);
    const [imageSize, setImageSize] = useState<{ url: string; ratio: number }>();
    const copy = getCopy(language);
    const mediaUrl = challenge.mediaUrl || (challenge.category === 'CafeWall' ? cafeWallImage : undefined);

    useEffect(() => {
        if (!mediaUrl) {
            onMediaReady();
        }
    }, [challenge.id, mediaUrl, onMediaReady]);

    useEffect(() => {
        if (mediaUrl || !canvasRef.current) return;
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
            ctx.fillText(copy.unsupportedStimulus, w / 2, h / 2);
        }

        return () => {
            if (animId) cancelAnimationFrame(animId);
        };
    }, [challenge, copy.unsupportedStimulus, mediaUrl]);

    const toggleDotZone = (zoneId: number) => {
        const currentPoints: number[] = answerValue?.points ?? [];
        const updated = currentPoints.includes(zoneId)
            ? currentPoints.filter((id) => id !== zoneId)
            : [...currentPoints, zoneId];
        onAnswerChange({ points: updated, none: false });
    };

    const toggleDakinPanel = (panelId: string) => {
        const selectedPanels: string[] = answerValue?.panels ?? [];
        const updated = selectedPanels.includes(panelId)
            ? selectedPanels.filter((id) => id !== panelId)
            : [...selectedPanels, panelId];
        onAnswerChange({ panels: updated, none: false });
    };

    const ratio = imageSize && imageSize.url === mediaUrl ? imageSize.ratio : 1;
    const panelOptions: ChallengeOption[] = challenge.expectedConfig?.panelOptions ?? challenge.options ??
        [1, 2, 3, 4].map((id) => ({ value: String(id), label: `${language === 'ro' ? 'Panoul' : 'Panel'} ${id}` }));

    return (
        <div className="stimulus-content" style={{ maxInlineSize: `calc(85svh * ${ratio})` }}>
            <div className="stimulus-media">
                {mediaUrl ? (
                    <img
                        key={challenge.id}
                        src={mediaUrl}
                        alt={copy.stimulusAlt}
                        draggable={false}
                        onLoad={({ currentTarget }) => {
                            if (currentTarget.naturalHeight) {
                                setImageSize({ url: mediaUrl, ratio: currentTarget.naturalWidth / currentTarget.naturalHeight });
                            }
                            onMediaReady();
                        }}
                    />
                ) : (
                    <canvas
                        key={challenge.id}
                        ref={canvasRef}
                        width={520}
                        height={520}
                    />
                )}

                {challenge.category === 'Dotill' && (
                    <div className="dot-zone-overlay pointer-events-none absolute inset-0 grid grid-cols-3 grid-rows-3">
                        {[1, 2, 3, 4, 5, 6, 7, 8, 9].map((num) => {
                            const isSelected = (answerValue?.points ?? []).includes(num);
                            return (
                                <div key={num} className="flex items-center justify-center">
                                    <button
                                        type="button"
                                        onClick={() => toggleDotZone(num)}
                                        className={`pointer-events-auto flex h-7 w-7 items-center justify-center rounded-full border text-xs font-bold transition-all ${
                                            isSelected
                                                ? 'scale-110 border-[#18181B] bg-[#18181B] text-white'
                                                : 'border-[#77736B] bg-[#FCFBF9] text-[#18181B] hover:bg-[#E9E6DF]'
                                        }`}
                                    >
                                        {num}
                                    </button>
                                </div>
                            );
                        })}
                    </div>
                )}

                {challenge.category === 'DakinPexc' && (
                    <div className="dakin-panel-overlay" role="group" aria-label={copy.selectablePanels}>
                        {panelOptions.slice(0, 4).map((option) => {
                            const selected = (answerValue?.panels ?? []).includes(option.value);
                            return (
                                <button
                                    key={option.value}
                                    type="button"
                                    aria-label={option.label}
                                    aria-pressed={selected}
                                    onClick={() => toggleDakinPanel(option.value)}
                                    className={selected ? 'is-selected' : ''}
                                >
                                    <span>#{option.value}</span>
                                </button>
                            );
                        })}
                    </div>
                )}
            </div>
            {challenge.category === 'CCOB' && (
                <div className="stimulus-labels font-data mt-4 flex items-center justify-between gap-2 text-[11px] uppercase tracking-[0.14em] text-[#55524D]">
                    <span className="border-l-2 border-[#18181B] pl-2">
                        {copy.left}
                    </span>
                    <span className="border-r-2 border-[#18181B] pr-2">
                        {copy.right}
                    </span>
                </div>
            )}
        </div>
    );
};
