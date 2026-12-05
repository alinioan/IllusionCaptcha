import React, { useCallback, useEffect, useRef, useState } from 'react';

interface ColorPickerBoxProps {
    value: string | null;
    onChange: (hex: string) => void;
}

function hsvToRgb(h: number, s: number, v: number): { r: number; g: number; b: number } {
    const hue = ((h % 360) + 360) % 360;
    const sat = Math.max(0, Math.min(1, s));
    const val = Math.max(0, Math.min(1, v));

    const c = val * sat;
    const x = c * (1 - Math.abs(((hue / 60) % 2) - 1));
    const m = val - c;

    let rPrime = 0;
    let gPrime = 0;
    let bPrime = 0;

    if (hue < 60) {
        rPrime = c;
        gPrime = x;
    } else if (hue < 120) {
        rPrime = x;
        gPrime = c;
    } else if (hue < 180) {
        gPrime = c;
        bPrime = x;
    } else if (hue < 240) {
        gPrime = x;
        bPrime = c;
    } else if (hue < 300) {
        rPrime = x;
        bPrime = c;
    } else {
        rPrime = c;
        bPrime = x;
    }

    return {
        r: Math.round((rPrime + m) * 255),
        g: Math.round((gPrime + m) * 255),
        b: Math.round((bPrime + m) * 255),
    };
}

function rgbToHex(r: number, g: number, b: number): string {
    const toHex = (n: number) =>
        Math.max(0, Math.min(255, Math.round(n)))
            .toString(16)
            .padStart(2, '0')
            .toUpperCase();
    return `#${toHex(r)}${toHex(g)}${toHex(b)}`;
}

function hexToHsv(hex: string): { h: number; s: number; v: number } | null {
    const clean = hex.replace('#', '').trim();
    if (!/^[0-9a-fA-F]{6}$/.test(clean)) return null;

    const r = parseInt(clean.slice(0, 2), 16) / 255;
    const g = parseInt(clean.slice(2, 4), 16) / 255;
    const b = parseInt(clean.slice(4, 6), 16) / 255;

    const max = Math.max(r, g, b);
    const min = Math.min(r, g, b);
    const d = max - min;

    let h = 0;
    if (d !== 0) {
        if (max === r) h = 60 * (((g - b) / d) % 6);
        else if (max === g) h = 60 * ((b - r) / d + 2);
        else h = 60 * ((r - g) / d + 4);
    }
    if (h < 0) h += 360;

    const s = max === 0 ? 0 : d / max;
    const v = max;

    return { h, s, v };
}

export const ColorPickerBox: React.FC<ColorPickerBoxProps> = ({ value, onChange }) => {
    // Stare internă inițială: galben-auriu similar imaginii de referință, dar fără a marca culoarea ca selectată
    // până când utilizatorul interacționează cu panoul sau bara de nuanță
    const [hsv, setHsv] = useState<{ h: number; s: number; v: number }>({
        h: 44,
        s: 0.96,
        v: 0.93,
    });
    const [hasInteracted, setHasInteracted] = useState<boolean>(Boolean(value));
    const [activeDrag, setActiveDrag] = useState<'sv' | 'hue' | null>(null);

    const svRef = useRef<HTMLDivElement | null>(null);
    const hueRef = useRef<HTMLDivElement | null>(null);

    useEffect(() => {
        if (value && typeof value === 'string') {
            const parsed = hexToHsv(value);
            if (parsed) {
                setHsv(parsed);
                setHasInteracted(true);
            }
        } else if (value === null) {
            setHasInteracted(false);
        }
    }, [value]);

    const commitHsv = useCallback(
        (nextHsv: { h: number; s: number; v: number }) => {
            setHsv(nextHsv);
            setHasInteracted(true);
            const { r, g, b } = hsvToRgb(nextHsv.h, nextHsv.s, nextHsv.v);
            onChange(rgbToHex(r, g, b));
        },
        [onChange]
    );

    const updateFromSvPointer = useCallback(
        (clientX: number, clientY: number) => {
            const el = svRef.current;
            if (!el) return;
            const rect = el.getBoundingClientRect();
            const s = Math.max(0, Math.min(1, (clientX - rect.left) / rect.width));
            const v = Math.max(0, Math.min(1, 1 - (clientY - rect.top) / rect.height));
            commitHsv({ h: hsv.h, s, v });
        },
        [commitHsv, hsv.h]
    );

    const updateFromHuePointer = useCallback(
        (clientX: number) => {
            const el = hueRef.current;
            if (!el) return;
            const rect = el.getBoundingClientRect();
            const ratio = Math.max(0, Math.min(1, (clientX - rect.left) / rect.width));
            const h = Math.round(ratio * 360);
            commitHsv({ h, s: hsv.s, v: hsv.v });
        },
        [commitHsv, hsv.s, hsv.v]
    );

    useEffect(() => {
        if (!activeDrag) return;

        const handleMouseMove = (e: MouseEvent) => {
            if (activeDrag === 'sv') {
                updateFromSvPointer(e.clientX, e.clientY);
            } else if (activeDrag === 'hue') {
                updateFromHuePointer(e.clientX);
            }
        };

        const handleMouseUp = () => {
            setActiveDrag(null);
        };

        window.addEventListener('mousemove', handleMouseMove);
        window.addEventListener('mouseup', handleMouseUp);
        return () => {
            window.removeEventListener('mousemove', handleMouseMove);
            window.removeEventListener('mouseup', handleMouseUp);
        };
    }, [activeDrag, updateFromSvPointer, updateFromHuePointer]);

    const currentRgb = hsvToRgb(hsv.h, hsv.s, hsv.v);
    const currentHex = rgbToHex(currentRgb.r, currentRgb.g, currentRgb.b);
    const pureHueRgb = hsvToRgb(hsv.h, 1, 1);
    const pureHueHex = rgbToHex(pureHueRgb.r, pureHueRgb.g, pureHueRgb.b);

    const thumbLeftPct = hsv.s * 100;
    const thumbTopPct = (1 - hsv.v) * 100;
    const hueLeftPct = (hsv.h / 360) * 100;

    return (
        <div className="w-full rounded-2xl border border-slate-200/90 bg-white p-3.5 shadow-[0_4px_16px_-8px_rgba(15,23,42,0.08)]">
            {/* Zona principală: Previzualizare stânga + Câmp SV dreapta */}
            <div className="grid grid-cols-12 gap-2.5">
                {/* Swatch solid în stânga */}
                <div className="col-span-4 flex flex-col">
                    <div
                        className="h-44 w-full rounded-xl border border-slate-200/80 transition-colors sm:h-48"
                        style={{ backgroundColor: currentHex }}
                        title={currentHex}
                    />
                </div>

                {/* Dreptunghi Saturație (X) x Luminozitate/Valoare (Y) */}
                <div
                    ref={svRef}
                    onMouseDown={(e) => {
                        e.preventDefault();
                        setActiveDrag('sv');
                        updateFromSvPointer(e.clientX, e.clientY);
                    }}
                    className="relative col-span-8 h-44 cursor-crosshair select-none rounded-xl border border-slate-200/80 sm:h-48"
                    style={{
                        backgroundColor: pureHueHex,
                        backgroundImage:
                            'linear-gradient(to top, #000000, transparent), linear-gradient(to right, #ffffff, transparent)',
                    }}
                >
                    {/* Marker circular pe câmpul SV */}
                    <div
                        style={{
                            left: `${thumbLeftPct}%`,
                            top: `${thumbTopPct}%`,
                            backgroundColor: currentHex,
                        }}
                        className="pointer-events-none absolute h-5 w-5 -translate-x-1/2 -translate-y-1/2 rounded-full border-[3px] border-white shadow-[0_1px_5px_rgba(0,0,0,0.45)]"
                    />
                </div>
            </div>

            {/* Bară orizontală de nuanță (Hue) */}
            <div className="mt-3.5 px-1">
                <div
                    ref={hueRef}
                    onMouseDown={(e) => {
                        e.preventDefault();
                        setActiveDrag('hue');
                        updateFromHuePointer(e.clientX);
                    }}
                    className="relative h-3.5 w-full cursor-pointer select-none rounded-full"
                    style={{
                        background:
                            'linear-gradient(to right, #ff0000 0%, #ffff00 17%, #00ff00 33%, #00ffff 50%, #0000ff 67%, #ff00ff 83%, #ff0000 100%)',
                    }}
                >
                    {/* Cursor circular pe bara de nuanță */}
                    <div
                        style={{
                            left: `${hueLeftPct}%`,
                            backgroundColor: pureHueHex,
                        }}
                        className="pointer-events-none absolute top-1/2 h-5 w-5 -translate-x-1/2 -translate-y-1/2 rounded-full border-[3px] border-white shadow-[0_1px_5px_rgba(0,0,0,0.4)]"
                    />
                </div>
            </div>

            {/* Etichetă discretă cu codul HEX selectat */}
            <div className="tabular-nums-ui mt-2.5 flex items-center justify-between px-1 text-xs text-slate-500">
                <span>{hasInteracted ? 'Culoare selectată' : 'Glisează pe panou sau pe bară'}</span>
                <span className="font-bold text-slate-800">{hasInteracted ? currentHex : '—'}</span>
            </div>
        </div>
    );
};