import React from 'react';
import { ChallengeDefinition } from '../../types/challenge.types';
import { ColorPickerBox } from './ColorPickerBox';

interface InputRendererProps {
    challenge: ChallengeDefinition;
    value: any;
    onChange: (newValue: any) => void;
}

export const InputRenderer: React.FC<InputRendererProps> = ({
                                                                challenge,
                                                                value,
                                                                onChange,
                                                            }) => {
    const { inputType, options, secondaryOptions, sliderConfig } = challenge;

    // 1. Radio + Slider (Blackhole, CafeWall, Grids2)
    if (inputType === 'radio_plus_slider') {
        const isCafeWall = challenge.category === 'CafeWall';
        const isGrids2 = challenge.category === 'Grids2';

        const effectiveSliderConfig = sliderConfig ?? {
            label: isCafeWall
                ? 'Apparent tilt from the axis (degrees)'
                : isGrids2
                    ? 'Percentage that seemed to fade at once'
                    : 'Strength of motion',
            min: isCafeWall ? -15 : 0,
            max: isCafeWall ? 15 : isGrids2 ? 100 : 10,
            step: 1,
            defaultValue: 0,
            unit: isCafeWall ? '°' : isGrids2 ? '%' : '',
            leftLabel: isCafeWall ? '-15°' : isGrids2 ? '0%' : '0',
            centerLabel: isCafeWall ? '0°' : undefined,
            rightLabel: isCafeWall ? '+15°' : isGrids2 ? '100%' : '10',
        };

        const selectedOption = value?.option ?? '';
        const sliderVal =
            typeof value?.slider === 'number'
                ? value.slider
                : (effectiveSliderConfig.defaultValue ?? 0);

        return (
            <div className="space-y-6">
                <div className="space-y-2.5">
                    {options?.map((opt) => (
                        <label
                            key={opt.value}
                            className={`flex cursor-pointer items-center gap-3 rounded-xl border p-3.5 transition-all ${
                                selectedOption === opt.value
                                    ? 'border-indigo-600 bg-indigo-50/70 font-medium text-indigo-950'
                                    : 'border-slate-200 text-slate-700 hover:border-slate-300 hover:bg-slate-50'
                            }`}
                        >
                            <input
                                type="radio"
                                name={challenge.id}
                                value={opt.value}
                                checked={selectedOption === opt.value}
                                onChange={() =>
                                    onChange({
                                        option: opt.value,
                                        slider: sliderVal,
                                    })
                                }
                                className="h-4 w-4 text-indigo-600 focus:ring-indigo-500"
                            />
                            <span className="text-sm leading-snug">{opt.label}</span>
                        </label>
                    ))}
                </div>

                <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                    <div className="mb-2 flex items-center justify-between gap-2">
                        <span className="text-sm font-medium text-slate-700">
                            {effectiveSliderConfig.label}
                        </span>
                        <span className="tabular-nums-ui rounded-lg bg-indigo-100 px-2.5 py-0.5 text-sm font-semibold text-indigo-700">
                            {sliderVal > 0 && isCafeWall ? `+${sliderVal}` : sliderVal}
                            {effectiveSliderConfig.unit ?? ''}
                        </span>
                    </div>

                    {/* Previzualizare dinamică a unghiului de înclinare pentru CafeWall */}
                    {isCafeWall && (
                        <div className="relative my-3 flex h-14 w-full items-center justify-center overflow-hidden rounded-xl border border-slate-200 bg-white">
                            {/* Linie de referință orizontală (0°) */}
                            <div className="absolute h-px w-4/5 border-t border-dashed border-slate-300" />
                            {/* Punct central de pivot */}
                            <div className="z-10 h-2 w-2 rounded-full bg-indigo-600" />
                            {/* Linia care se înclină în funcție de slider */}
                            <div
                                style={{ transform: `rotate(${sliderVal}deg)` }}
                                className="h-0.5 w-3/4 rounded-full bg-indigo-600 transition-transform duration-75 ease-out"
                            />
                        </div>
                    )}

                    <input
                        type="range"
                        min={effectiveSliderConfig.min}
                        max={effectiveSliderConfig.max}
                        step={effectiveSliderConfig.step ?? 1}
                        value={sliderVal}
                        onChange={(e) =>
                            onChange({
                                option: selectedOption || null,
                                slider: Number(e.target.value),
                            })
                        }
                        className="w-full cursor-pointer accent-indigo-600"
                    />

                    <div className="tabular-nums-ui mt-1.5 flex justify-between text-xs text-slate-500">
                        <span>{effectiveSliderConfig.leftLabel ?? effectiveSliderConfig.min}</span>
                        {effectiveSliderConfig.centerLabel && (
                            <span>{effectiveSliderConfig.centerLabel}</span>
                        )}
                        <span>{effectiveSliderConfig.rightLabel ?? effectiveSliderConfig.max}</span>
                    </div>
                </div>
            </div>
        );
    }

    // 2. Swatch Selector (Chromatic)
    // if (inputType === 'swatch_selector') {
    //     return (
    //         <ColorPickerBox
    //             value={typeof value === 'string' ? value : null}
    //             onChange={(hex) => onChange(hex)}
    //         />
    //     );
    // }
    if (inputType === 'swatch_selector') {
        const paletteOptions =
            options && options.length > 0
                ? options
                : [
                    { value: 'A', label: 'Palette A' },
                    { value: 'B', label: 'Palette B' },
                    { value: 'C', label: 'Palette C' },
                    { value: 'D', label: 'Palette D' },
                ];

        const selectedOption =
            typeof value === 'string'
                ? value
                : value && typeof value === 'object'
                    ? (value.option ?? value.swatch ?? '')
                    : '';

        return (
            <div className="space-y-2.5">
                {paletteOptions.map((opt) => {
                    const isSelected = selectedOption === opt.value;
                    return (
                        <button
                            key={opt.value}
                            type="button"
                            onClick={() => onChange(opt.value)}
                            className={`flex w-full items-center justify-between rounded-xl border px-4 py-3 text-left text-sm transition-all ${
                                isSelected
                                    ? 'border-indigo-600 bg-indigo-50/80 font-semibold text-indigo-950 shadow-[0_0_0_1px_rgba(79,70,229,0.2)]'
                                    : 'border-slate-200 bg-white text-slate-700 hover:border-indigo-300 hover:bg-indigo-50/35'
                            }`}
                        >
                            <span>{opt.label}</span>
                            <span
                                className={`rounded-lg px-2.5 py-0.5 text-xs font-bold ${
                                    isSelected
                                        ? 'bg-indigo-600 text-white'
                                        : 'bg-slate-100 text-slate-600'
                                }`}
                            >
                                {opt.value}
                            </span>
                        </button>
                    );
                })}
            </div>
        );
    }

    // 3. Multi-select Image Grid (DakinPexc)
    if (inputType === 'multi_select_image_grid') {
        const selectedPanels: string[] = value?.panels ?? [];
        const noneSelected: boolean = value?.none ?? false;

        const togglePanel = (panelName: string) => {
            const updated = selectedPanels.includes(panelName)
                ? selectedPanels.filter((p) => p !== panelName)
                : [...selectedPanels, panelName];
            onChange({ panels: updated, none: false });
        };

        const selectNone = () => {
            onChange({ panels: [], none: true });
        };

        return (
            <div className="space-y-4">
                <div className="grid grid-cols-2 gap-3">
                    {options?.map((opt) => {
                        const checked = selectedPanels.includes(opt.value);
                        return (
                            <label
                                key={opt.value}
                                className={`flex cursor-pointer items-center gap-3 rounded-xl border p-3.5 transition-all ${
                                    checked
                                        ? 'border-indigo-600 bg-indigo-50/70 font-medium text-indigo-950'
                                        : 'border-slate-200 text-slate-700 hover:bg-slate-50'
                                }`}
                            >
                                <input
                                    type="checkbox"
                                    checked={checked}
                                    onChange={() => togglePanel(opt.value)}
                                    className="h-4 w-4 rounded text-indigo-600 focus:ring-indigo-500"
                                />
                                <span className="text-sm">{opt.label}</span>
                            </label>
                        );
                    })}
                </div>

                <button
                    type="button"
                    onClick={selectNone}
                    className={`w-full rounded-xl border px-4 py-3 text-sm font-medium transition-all ${
                        noneSelected
                            ? 'border-slate-800 bg-slate-800 text-white'
                            : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50'
                    }`}
                >
                    None — they all look the same
                </button>
            </div>
        );
    }

    // 4. Interactive Canvas Points (Dotill)
    if (inputType === 'interactive_canvas_points') {
        const points: number[] = value?.points ?? [];
        const noneSeen: boolean = value?.none ?? false;

        return (
            <div className="space-y-4">
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                    <p className="text-sm font-medium text-slate-700">Selected intersections on grid:</p>
                    <div className="mt-2 flex flex-wrap gap-2">
                        {points.length > 0 ? (
                            [...points]
                                .sort((a, b) => a - b)
                                .map((pt) => (
                                    <span
                                        key={pt}
                                        className="inline-flex items-center rounded-lg bg-indigo-600 px-2.5 py-1 text-xs font-semibold text-white"
                                    >
                                        Zone #{pt}
                                    </span>
                                ))
                        ) : (
                            <span className="text-xs text-slate-500">
                                Click directly on the numbered intersections in the image on the right.
                            </span>
                        )}
                    </div>
                </div>

                <button
                    type="button"
                    onClick={() => onChange({ points: [], none: true })}
                    className={`w-full rounded-xl border px-4 py-3 text-sm font-medium transition-all ${
                        noneSeen
                            ? 'border-slate-800 bg-slate-800 text-white'
                            : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50'
                    }`}
                >
                    I don&apos;t see any dots
                </button>
            </div>
        );
    }

    // 5. Multi-choice + Direction/Speed (Enigma)
    if (inputType === 'multi_choice_plus_direction') {
        const choice = value?.choice ?? '';
        const speed = value?.speed ?? 'Medium';
        const isMotionSelected =
            choice === 'shimmering_rotation' || choice === 'pulsing_in_out';

        return (
            <div className="space-y-5">
                <div className="space-y-2.5">
                    {options?.map((opt) => (
                        <label
                            key={opt.value}
                            className={`flex cursor-pointer items-center gap-3 rounded-xl border p-3.5 transition-all ${
                                choice === opt.value
                                    ? 'border-indigo-600 bg-indigo-50/70 font-medium text-indigo-950'
                                    : 'border-slate-200 text-slate-700 hover:bg-slate-50'
                            }`}
                        >
                            <input
                                type="radio"
                                name={challenge.id}
                                checked={choice === opt.value}
                                onChange={() => onChange({ choice: opt.value, speed })}
                                className="h-4 w-4 text-indigo-600"
                            />
                            <span className="text-sm">{opt.label}</span>
                        </label>
                    ))}
                </div>

                {isMotionSelected && secondaryOptions && (
                    <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                        <span className="mb-2 block text-sm font-medium text-slate-700">
                            Viteză percepută:
                        </span>
                        <div className="grid grid-cols-3 gap-2">
                            {secondaryOptions.map((sec) => (
                                <button
                                    key={sec.value}
                                    type="button"
                                    onClick={() => onChange({ choice, speed: sec.value })}
                                    className={`rounded-xl border py-2 text-xs font-semibold transition-all ${
                                        speed === sec.value
                                            ? 'border-indigo-600 bg-indigo-600 text-white'
                                            : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-100'
                                    }`}
                                >
                                    {sec.label}
                                </button>
                            ))}
                        </div>
                    </div>
                )}
            </div>
        );
    }

    // 6. Color Chips + Optional Confidence (Eyecolour)
    if (inputType === 'color_wheel_or_chips') {
        const selectedColor = value?.color ?? '';
        const confidence = value?.confidence ?? 3;

        return (
            <div className="space-y-5">
                <div className="grid grid-cols-2 gap-2.5">
                    {options?.map((opt) => (
                        <button
                            key={opt.value}
                            type="button"
                            onClick={() => onChange({ color: opt.value, confidence })}
                            className={`rounded-xl border p-3.5 text-left text-sm transition-all ${
                                selectedColor === opt.value
                                    ? 'border-indigo-600 bg-indigo-50/80 font-semibold text-indigo-950'
                                    : 'border-slate-200 text-slate-700 hover:bg-slate-50'
                            }`}
                        >
                            {opt.label}
                        </button>
                    ))}
                </div>

                {sliderConfig && (
                    <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                        <div className="mb-1 flex justify-between text-xs font-medium text-slate-600">
                            <span>{sliderConfig.label}</span>
                            <span>{confidence} / 5</span>
                        </div>
                        <input
                            type="range"
                            min={sliderConfig.min ?? 1}
                            max={sliderConfig.max ?? 5}
                            step={sliderConfig.step ?? 1}
                            value={confidence}
                            onChange={(e) =>
                                onChange({
                                    color: selectedColor,
                                    confidence: Number(e.target.value),
                                })
                            }
                            className="w-full cursor-pointer accent-indigo-600"
                        />
                    </div>
                )}
            </div>
        );
    }

    // 7. Structured Choice (Footsteps)
    if (inputType === 'structured_choice') {
        return (
            <div className="space-y-2.5">
                {options?.map((opt) => (
                    <label
                        key={opt.value}
                        className={`flex cursor-pointer items-center gap-3 rounded-xl border p-3.5 transition-all ${
                            value === opt.value
                                ? 'border-indigo-600 bg-indigo-50/70 font-medium text-indigo-950'
                                : 'border-slate-200 text-slate-700 hover:bg-slate-50'
                        }`}
                    >
                        <input
                            type="radio"
                            name={challenge.id}
                            checked={value === opt.value}
                            onChange={() => onChange(opt.value)}
                            className="h-4 w-4 text-indigo-600"
                        />
                        <span className="text-sm">{opt.label}</span>
                    </label>
                ))}
            </div>
        );
    }

    // 8. Comparative Slider (Whiteill, CCOB)
    if (inputType === 'comparative_slider') {
        const cfg = sliderConfig ?? {
            label: 'Apparent brightness difference',
            min: -5,
            max: 5,
            step: 0.1,
            defaultValue: 0,
            leftLabel: 'Left',
            centerLabel: '0',
            rightLabel: 'Right',
        };
        const sliderVal =
            typeof value === 'number' ? value : (cfg.defaultValue ?? 0);

        return (
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-5">
                <div className="mb-4 flex items-center justify-between gap-2">
                    <span className="text-sm font-medium text-slate-700">{cfg.label}</span>
                    <span className="tabular-nums-ui rounded-xl bg-indigo-600 px-2.5 py-1 text-sm font-bold text-white">
                        {sliderVal > 0 ? `+${sliderVal}` : sliderVal}
                    </span>
                </div>

                <input
                    type="range"
                    min={cfg.min}
                    max={cfg.max}
                    step={cfg.step ?? 0.1}
                    value={sliderVal}
                    onChange={(e) => onChange(Number(e.target.value))}
                    className="w-full cursor-pointer accent-indigo-600"
                />

                <div className="mt-2 flex justify-between text-xs font-medium text-slate-500">
                    <span>{cfg.leftLabel}</span>
                    <span>{cfg.centerLabel}</span>
                    <span>{cfg.rightLabel}</span>
                </div>
            </div>
        );
    }

    // 9. Shape Choice (DynamicShape)
    if (inputType === 'shape_choice') {
        return (
            <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
                {options?.map((opt) => {
                    const isSelected = value === opt.value;
                    return (
                        <button
                            key={opt.value}
                            type="button"
                            onClick={() => onChange(opt.value)}
                            className={`rounded-xl border p-3.5 text-left text-sm transition-all ${
                                isSelected
                                    ? 'border-indigo-600 bg-indigo-50/80 font-semibold text-indigo-950'
                                    : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
                            }`}
                        >
                            {opt.label}
                        </button>
                    );
                })}
            </div>
        );
    }

    return null;
};

export default InputRenderer;