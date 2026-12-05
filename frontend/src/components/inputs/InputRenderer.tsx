import React from 'react';
import { ChallengeDefinition } from '../../types/challenge.types';
import {Wheel} from "@uiw/react-color";
import {PulsingHoleCanvas} from "./PulsingHoleCanvas";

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
    const { inputType, options, swatches, secondaryOptions, sliderConfig } = challenge;

    // 1. Radio + Slider (Blackhole, CafeWall, Grids2)
    if (inputType === 'radio_plus_slider') {
        const selectedOption = value?.option ?? '';
        const sliderVal = value?.slider ?? sliderConfig?.defaultValue ?? 0;
        const isCafeWall = challenge.category === 'CafeWall';

        return (
            <div className="space-y-6">
                <div className="space-y-2.5">
                    {options?.map((opt) => (
                        <label
                            key={opt.value}
                            className={`flex cursor-pointer items-center gap-3 rounded-lg border p-3.5 transition-all ${
                                selectedOption === opt.value
                                    ? 'border-indigo-600 bg-indigo-50/70 text-indigo-950 font-medium'
                                    : 'border-slate-200 hover:border-slate-300 hover:bg-slate-50 text-slate-700'
                            }`}
                        >
                            <input
                                type="radio"
                                name={challenge.id}
                                value={opt.value}
                                checked={selectedOption === opt.value}
                                onChange={() => onChange({ option: opt.value, slider: sliderVal })}
                                className="h-4 w-4 text-indigo-600 focus:ring-indigo-500"
                            />
                            <span className="text-sm leading-snug">{opt.label}</span>
                        </label>
                    ))}
                </div>

              {/*  {sliderConfig && (*/}
              {/*      <div className="rounded-lg border border-slate-200 bg-slate-50 p-4">*/}
              {/*          <div className="mb-2 flex items-center justify-between">*/}
              {/*              <span className="text-sm font-medium text-slate-700">{sliderConfig.label}</span>*/}
              {/*              <span className="rounded bg-indigo-100 px-2 py-0.5 text-sm font-semibold text-indigo-700">*/}
              {/*  {sliderVal > 0 && isCafeWall ? `+${sliderVal}` : sliderVal}*/}
              {/*                  {sliderConfig.unit ?? ''}*/}
              {/*</span>*/}
              {/*          </div>*/}

              {/*          /!* Previzualizare dinamică a unghiului de înclinare pentru CafeWall *!/*/}
              {/*          {isCafeWall && (*/}
              {/*              <div className="relative my-3 flex h-14 w-full items-center justify-center overflow-hidden rounded-md border border-slate-200 bg-white">*/}
              {/*                  /!* Linie de referință orizontală (0°) *!/*/}
              {/*                  <div className="absolute h-px w-4/5 border-t border-dashed border-slate-300" />*/}
              {/*                  /!* Punct central de pivot *!/*/}
              {/*                  <div className="absolute h-2 w-2 rounded-full bg-indigo-600 z-10" />*/}
              {/*                  /!* Linia care se înclină în funcție de slider *!/*/}
              {/*                  <div*/}
              {/*                      style={{ transform: `rotate(${sliderVal}deg)` }}*/}
              {/*                      className="h-0.5 w-3/4 rounded-full bg-indigo-600 transition-transform duration-75 ease-out"*/}
              {/*                  />*/}
              {/*              </div>*/}
              {/*          )}*/}

              {/*          /!*{challenge.category === 'Blackhole' && (*!/*/}
              {/*          /!*    <PulsingHoleCanvas intensity={sliderVal} />*!/*/}
              {/*          /!*)}*!/*/}

              {/*          <input*/}
              {/*              type="range"*/}
              {/*              min={sliderConfig.min}*/}
              {/*              max={sliderConfig.max}*/}
              {/*              step={sliderConfig.step}*/}
              {/*              value={sliderVal}*/}
              {/*              onChange={(e) =>*/}
              {/*                  onChange({ option: selectedOption, slider: Number(e.target.value) })*/}
              {/*              }*/}
              {/*              className="w-full accent-indigo-600"*/}
              {/*          />*/}
              {/*          <div className="mt-1 flex justify-between text-xs text-slate-500">*/}
              {/*              <span>{sliderConfig.leftLabel}</span>*/}
              {/*              {sliderConfig.centerLabel && <span>{sliderConfig.centerLabel}</span>}*/}
              {/*              <span>{sliderConfig.rightLabel}</span>*/}
              {/*          </div>*/}
              {/*      </div>*/}
              {/*  )}*/}
            </div>
        );
    }

    // 2. Swatch Selector (Chromatic)
    // 2. Color Wheel pentru Chromatic (swatch_selector)
    // if (inputType === 'swatch_selector') {
    //     const currentHex = typeof value === 'string' && value.startsWith('#') ? value : '#FFFFFF';
    //
    //     return (
    //         <div className="flex flex-col items-center justify-between gap-6 rounded-xl border border-slate-200 bg-slate-50 p-5 sm:flex-row">
    //             <div className="shrink-0">
    //                 <Wheel
    //                     color={currentHex}
    //                     onChange={(color) => onChange(color.hex.toUpperCase())}
    //                 />
    //             </div>
    //
    //             <div className="flex flex-1 flex-col items-center justify-center gap-3 rounded-xl border border-slate-200 bg-white p-4">
    //       <span className="text-xs font-medium uppercase tracking-wider text-slate-400">
    //         Culoare selectată
    //       </span>
    //
    //                 <div
    //                     className="h-24 w-24 rounded-2xl border border-black/15 shadow-inner transition-colors"
    //                     style={{ backgroundColor: currentHex }}
    //                 />
    //
    //                 <span className="font-mono text-sm font-bold text-slate-800">
    //         {currentHex}
    //       </span>
    //             </div>
    //         </div>
    //     );
    // }
    if (inputType === 'swatch_selector') {
        const hasPicked = typeof value === 'string' && value.startsWith('#');
        const wheelColor = hasPicked ? value : '#FFFFFF';

        return (
            <div className="flex flex-col items-center justify-between gap-6 rounded-2xl border border-slate-200/90 bg-slate-50/80 p-5 sm:flex-row">
                <div className="shrink-0">
                    <Wheel
                        color={wheelColor}
                        onChange={(color) => onChange(color.hex.toUpperCase())}
                    />
                </div>

                <div className="flex flex-1 flex-col items-center justify-center gap-3 rounded-2xl border border-slate-200/90 bg-white p-4 shadow-[0_1px_4px_rgba(15,23,42,0.04)]">
        <span className="text-[11px] font-bold uppercase tracking-wider text-slate-600">
          CULOARE SELECTATĂ
        </span>

                    {hasPicked ? (
                        <>
                            <div
                                className="h-24 w-24 rounded-2xl border border-slate-300/80 shadow-inner transition-colors"
                                style={{ backgroundColor: value }}
                            />
                            <span className="tabular-nums-ui rounded-lg bg-slate-100 px-2.5 py-1 text-sm font-bold text-slate-800">
              {value}
            </span>
                        </>
                    ) : (
                        <>
                            <div
                                aria-label="Nicio culoare selectată încă"
                                className="checkerboard-empty flex h-24 w-24 items-center justify-center rounded-2xl border border-dashed border-slate-300"
                            />
                            <span className="tabular-nums-ui text-xs font-medium text-slate-500">
              Alege de pe cerc
            </span>
                        </>
                    )}
                </div>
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
                                className={`flex cursor-pointer items-center gap-3 rounded-lg border p-3.5 transition-all ${
                                    checked
                                        ? 'border-indigo-600 bg-indigo-50/70 font-medium text-indigo-950'
                                        : 'border-slate-200 hover:bg-slate-50 text-slate-700'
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
                    className={`w-full rounded-lg border px-4 py-3 text-sm font-medium transition-all ${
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

    // 4. Interactive Canvas Points (Dotill - punctele 1-9 se dau click direct pe imagine, aici afișăm starea + butonul None)
    if (inputType === 'interactive_canvas_points') {
        const points: number[] = value?.points ?? [];
        const noneSeen: boolean = value?.none ?? false;

        return (
            <div className="space-y-4">
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-4">
                    <p className="text-sm font-medium text-slate-700">Selected intersections on grid:</p>
                    <div className="mt-2 flex flex-wrap gap-2">
                        {points.length > 0 ? (
                            points.sort((a, b) => a - b).map((pt) => (
                                <span
                                    key={pt}
                                    className="inline-flex items-center rounded-md bg-indigo-600 px-2.5 py-1 text-xs font-semibold text-white"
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
                    className={`w-full rounded-lg border px-4 py-3 text-sm font-medium transition-all ${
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
        const isMotionSelected = choice === 'shimmering_rotation' || choice === 'pulsing_in_out';

        return (
            <div className="space-y-5">
                <div className="space-y-2.5">
                    {options?.map((opt) => (
                        <label
                            key={opt.value}
                            className={`flex cursor-pointer items-center gap-3 rounded-lg border p-3.5 transition-all ${
                                choice === opt.value
                                    ? 'border-indigo-600 bg-indigo-50/70 font-medium text-indigo-950'
                                    : 'border-slate-200 hover:bg-slate-50 text-slate-700'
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
                    <div className="rounded-lg border border-slate-200 bg-slate-50 p-4">
                        <span className="mb-2 block text-sm font-medium text-slate-700">Viteză percepută:</span>
                        <div className="grid grid-cols-3 gap-2">
                            {secondaryOptions.map((sec) => (
                                <button
                                    key={sec.value}
                                    type="button"
                                    onClick={() => onChange({ choice, speed: sec.value })}
                                    className={`rounded-md border py-2 text-xs font-semibold transition-all ${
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
                            className={`rounded-lg border p-3.5 text-left text-sm transition-all ${
                                selectedColor === opt.value
                                    ? 'border-indigo-600 bg-indigo-50/80 font-semibold text-indigo-950'
                                    : 'border-slate-200 hover:bg-slate-50 text-slate-700'
                            }`}
                        >
                            {opt.label}
                        </button>
                    ))}
                </div>

                {sliderConfig && (
                    <div className="rounded-lg border border-slate-200 bg-slate-50 p-4">
                        <div className="mb-1 flex justify-between text-xs font-medium text-slate-600">
                            <span>{sliderConfig.label}</span>
                            <span>{confidence} / 5</span>
                        </div>
                        <input
                            type="range"
                            min={sliderConfig.min}
                            max={sliderConfig.max}
                            step={sliderConfig.step}
                            value={confidence}
                            onChange={(e) =>
                                onChange({ color: selectedColor, confidence: Number(e.target.value) })
                            }
                            className="w-full accent-indigo-600"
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
                        className={`flex cursor-pointer items-center gap-3 rounded-lg border p-3.5 transition-all ${
                            value === opt.value
                                ? 'border-indigo-600 bg-indigo-50/70 font-medium text-indigo-950'
                                : 'border-slate-200 hover:bg-slate-50 text-slate-700'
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
    if (inputType === 'comparative_slider' && sliderConfig) {
        const sliderVal = typeof value === 'number' ? value : sliderConfig.defaultValue;

        return (
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-5">
                <div className="mb-4 flex items-center justify-between">
                    <span className="text-sm font-medium text-slate-700">{sliderConfig.label}</span>
                    <span className="rounded-md bg-indigo-600 px-2.5 py-1 text-sm font-bold text-white">
            {sliderVal > 0 ? `+${sliderVal}` : sliderVal}
          </span>
                </div>

                <input
                    type="range"
                    min={sliderConfig.min}
                    max={sliderConfig.max}
                    step={sliderConfig.step}
                    value={sliderVal}
                    onChange={(e) => onChange(Number(e.target.value))}
                    className="w-full accent-indigo-600"
                />

                <div className="mt-2 flex justify-between text-xs font-medium text-slate-500">
                    <span>{sliderConfig.leftLabel}</span>
                    <span>{sliderConfig.centerLabel}</span>
                    <span>{sliderConfig.rightLabel}</span>
                </div>
            </div>
        );
    }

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
                            className={`rounded-lg border p-3.5 text-left text-sm transition-all ${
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