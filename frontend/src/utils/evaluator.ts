import {ChallengeDefinition, ChallengeResponsePayload, TestCategory} from '../types/challenge.types';

export interface MockEvaluationResult {
    challengeId: string;
    category: TestCategory;
    verdict: 'PASS' | 'FAIL' | 'INCOMPLETE';
    reason: string;
    telemetryFlag: 'normal' | 'suspiciously_fast' | 'abnormally_long';
    responseTimeMs: number;
}

function hexToRgb(hex: string): { r: number; g: number; b: number } | null {
    const clean = hex.replace('#', '').trim();
    if (!/^[0-9a-fA-F]{6}$/.test(clean)) return null;
    return {
        r: parseInt(clean.slice(0, 2), 16),
        g: parseInt(clean.slice(2, 4), 16),
        b: parseInt(clean.slice(4, 6), 16),
    };
}

function rgbDistance(a: { r: number; g: number; b: number }, b: { r: number; g: number; b: number }): number {
    return Math.hypot(a.r - b.r, a.g - b.g, a.b - b.b);
}

export function evaluateMockResponse(
    payload: ChallengeResponsePayload,
    challengeDef?: ChallengeDefinition
): MockEvaluationResult {
    const { challengeId, category, answer, telemetry } = payload;

    const telemetryFlag: MockEvaluationResult['telemetryFlag'] =
        telemetry.flag === 'suspiciously_fast' || telemetry.flag === 'abnormally_long'
            ? (telemetry.flag as MockEvaluationResult['telemetryFlag'])
            : 'normal';

    const base = {
        challengeId,
        category,
        telemetryFlag,
        responseTimeMs: telemetry.response_time_ms,
    };

    if (answer === null || answer === undefined) {
        return {
            ...base,
            verdict: 'INCOMPLETE',
            reason: 'Nu a fost selectat niciun răspuns.',
        };
    }

    switch (category) {
        // 1. Blackhole: PASS dacă expanding_outward sau contracting_inward ȘI slider >= 2
        case 'Blackhole': {
            const opt = answer?.option;
            const strength = Number(answer?.slider ?? 0);
            if (!opt) {
                return { ...base, verdict: 'INCOMPLETE', reason: 'Selectează o opțiune de mișcare.' };
            }
            if (opt === 'completely_still' || strength <= 1) {
                return {
                    ...base,
                    verdict: 'FAIL',
                    reason: 'Răspuns static sau intensitate prea mică (<= 1).',
                };
            }
            if ((opt === 'expanding_outward' || opt === 'contracting_inward') && strength >= 2) {
                return {
                    ...base,
                    verdict: 'PASS',
                    reason: `Percepție de mișcare radială (${opt}) cu intensitate ${strength} (>= 2).`,
                };
            }
            return {
                ...base,
                verdict: 'FAIL',
                reason: `Opțiunea "${opt}" sau intensitatea (${strength}) nu îndeplinește criteriul PASS.`,
            };
        }

        // 2. CafeWall: PASS dacă slanted_alternating / slanted_same / wavy ȘI |slider| >= 2
        case 'CafeWall': {
            const opt = answer?.option;
            const angle = Number(answer?.slider ?? 0);
            if (!opt) {
                return { ...base, verdict: 'INCOMPLETE', reason: 'Selectează aspectul liniilor.' };
            }
            if (opt === 'perfectly_parallel' || Math.abs(angle) <= 1) {
                return {
                    ...base,
                    verdict: 'FAIL',
                    reason: 'Linii percepute ca paralele sau unghi prea mic (|angle| <= 1°).',
                };
            }
            if (
                (opt === 'slanted_alternating' || opt === 'slanted_same' || opt === 'wavy') &&
                Math.abs(angle) >= 2
            ) {
                return {
                    ...base,
                    verdict: 'PASS',
                    reason: `Înclinare/curbură percepută (${opt}) cu |${angle}°| >= 2°.`,
                };
            }
            return { ...base, verdict: 'FAIL', reason: 'Nu îndeplinește criteriul PASS.' };
        }

        // 3. Chromatic: PASS dacă alege 'A' (perceptual), FAIL dacă alege 'B' (raw RGB)
        case 'Chromatic': {
            if (typeof answer !== 'string') {
                return { ...base, verdict: 'INCOMPLETE', reason: 'Alege o culoare de pe roata cromatica.' };
            }

            const picked = hexToRgb(answer);
            if (!picked) {
                return { ...base, verdict: 'INCOMPLETE', reason: 'Format HEX invalid.' };
            }

            // Valori configurabile per asset (în producție vin din manifest.json pe server)
            const perceptualTarget = hexToRgb('#7C9A92')!;
            const rawTarget = hexToRgb('#888888')!;
            const maxPassDistance = 65; // ajustezi în funcție de cât de strict vrei testul

            const distToPerceptual = rgbDistance(picked, perceptualTarget);
            const distToRaw = rgbDistance(picked, rawTarget);

            if (distToPerceptual <= maxPassDistance && distToPerceptual < distToRaw) {
                return {
                    ...base,
                    verdict: 'PASS',
                    reason: `Culoarea (${answer}) este aproape de percepția adaptată (dist=${Math.round(distToPerceptual)}).`,
                };
            }

            if (distToRaw <= 25 || distToRaw < distToPerceptual) {
                return {
                    ...base,
                    verdict: 'FAIL',
                    reason: `Culoarea (${answer}) este mai aproape de valoarea brută/neadaptată (dist raw=${Math.round(distToRaw)}).`,
                };
            }

            return {
                ...base,
                verdict: 'FAIL',
                reason: `Culoarea (${answer}) este în afara pragului acceptat (dist=${Math.round(distToPerceptual)} > ${maxPassDistance}).`,
            };
        }

        // 4. DakinPexc: PASS dacă >= 2 panouri selectate și NU "None"
        case 'DakinPexc': {
            const panels: string[] = answer?.panels ?? [];
            const none: boolean = Boolean(answer?.none);
            if (!none && panels.length === 0) {
                return { ...base, verdict: 'INCOMPLETE', reason: 'Selectează cel puțin un panou sau None.' };
            }
            if (none) {
                return { ...base, verdict: 'FAIL', reason: 'A fost selectat „Niciunul — toate par identice”.' };
            }
            if (panels.length >= 2) {
                return {
                    ...base,
                    verdict: 'PASS',
                    reason: `Selectate ${panels.length} panouri (>= 2) cu diferență percepută de gri.`,
                };
            }
            return { ...base, verdict: 'FAIL', reason: 'Selectat doar 1 panou (< 2).' };
        }

        // 5. Dotill: PASS dacă >= 2 puncte goale selectate și NU "None"
        case 'Dotill': {
            const points: number[] = answer?.points ?? [];
            const none: boolean = Boolean(answer?.none);
            const decoyPoint = 5;
            const emptyPoints = points.filter((p) => p !== decoyPoint);

            if (!none && points.length === 0) {
                return {
                    ...base,
                    verdict: 'INCOMPLETE',
                    reason: 'Selectează intersecțiile sau alege „Nu observ niciun punct”.',
                };
            }
            if (none || emptyPoints.length === 0) {
                return { ...base, verdict: 'FAIL', reason: 'Nicio intersecție goală selectată.' };
            }
            if (emptyPoints.length >= 2) {
                return {
                    ...base,
                    verdict: 'PASS',
                    reason: `Selectate ${emptyPoints.length} intersecții goale (>= 2).`,
                };
            }
            return { ...base, verdict: 'FAIL', reason: 'Mai puțin de 2 intersecții goale selectate.' };
        }

        // 6. Enigma: PASS dacă shimmering_rotation sau pulsing_in_out
        case 'Enigma': {
            const choice = answer?.choice;
            if (!choice) {
                return { ...base, verdict: 'INCOMPLETE', reason: 'Selectează o opțiune.' };
            }
            if (choice === 'completely_static') {
                return { ...base, verdict: 'FAIL', reason: 'Răspuns complet static.' };
            }
            if (choice === 'shimmering_rotation' || choice === 'pulsing_in_out') {
                return {
                    ...base,
                    verdict: 'PASS',
                    reason: `Mișcare percepută (${choice}), viteză: ${answer?.speed ?? 'N/A'}.`,
                };
            }
            return { ...base, verdict: 'FAIL', reason: `Opțiune non-PASS (${choice}).` };
        }

        // 7. Eyecolour: PASS dacă nuanța indusă (blue_cyan), FAIL dacă pure_gray
        case 'Eyecolour': {
            const color = answer?.color;
            if (!color) {
                return { ...base, verdict: 'INCOMPLETE', reason: 'Alege o culoare pentru iris.' };
            }
            if (color === 'pure_gray') {
                return { ...base, verdict: 'FAIL', reason: 'Răspuns geometric/literal: Pure Gray.' };
            }
            if (color === 'blue_cyan') {
                return { ...base, verdict: 'PASS', reason: 'Nuanță indusă percepută: Blue / Cyan.' };
            }
            return { ...base, verdict: 'FAIL', reason: `Culoare selectată: ${color}.` };
        }

        // 8. Footsteps: PASS dacă stepping_stuttering sau oscillating_back_forth
        case 'Footsteps': {
            if (!answer) {
                return { ...base, verdict: 'INCOMPLETE', reason: 'Selectează modul de mișcare.' };
            }
            if (answer === 'perfectly_constant') {
                return { ...base, verdict: 'FAIL', reason: 'Mișcare percepută ca fiind constantă.' };
            }
            if (answer === 'stepping_stuttering' || answer === 'oscillating_back_forth') {
                return { ...base, verdict: 'PASS', reason: `Efect de mișcare perceput: ${answer}.` };
            }
            return { ...base, verdict: 'FAIL', reason: `Opțiune non-PASS (${answer}).` };
        }

        // 9. Grids2: PASS dacă some_disappear ȘI slider >= 10
        case 'Grids2': {
            const opt = answer?.option;
            const pct = Number(answer?.slider ?? 0);
            if (!opt) {
                return { ...base, verdict: 'INCOMPLETE', reason: 'Selectează o opțiune.' };
            }
            if (opt === 'all_stay_visible' || pct === 0) {
                return { ...base, verdict: 'FAIL', reason: 'Cercurile au rămas vizibile sau procentul este 0%.' };
            }
            if (opt === 'some_disappear' && pct >= 10) {
                return { ...base, verdict: 'PASS', reason: `Dispariție percepută (${pct}% >= 10%).` };
            }
            return { ...base, verdict: 'FAIL', reason: 'Nu îndeplinește criteriul PASS.' };
        }

        // 10. Whiteill: PASS dacă slider <= -1 (Bar A pare mai deschisă)
        case 'Whiteill': {
            const val = Number(answer ?? 0);
            if (val === 0) {
                return { ...base, verdict: 'FAIL', reason: 'Sliderul este pe 0 (identice).' };
            }
            if (val <= -1) {
                return { ...base, verdict: 'PASS', reason: `Bara A percepută mai deschisă (${val} <= -1).` };
            }
            return { ...base, verdict: 'FAIL', reason: `Direcție opusă așteptării (${val}).` };
        }

        // 11. CCOB: PASS dacă |slider| >= 1 în direcția așteptată (<= -1)
        case 'CCOB': {
            const val = Number(answer ?? 0);
            if (val === 0) {
                return { ...base, verdict: 'FAIL', reason: 'Sliderul este pe 0 (egal luminoase).' };
            }
            if (val <= -1) {
                return { ...base, verdict: 'PASS', reason: `Partea stângă percepută mai luminoasă (${val}).` };
            }
            return { ...base, verdict: 'FAIL', reason: `Direcție opusă așteptării (${val}).` };
        }

        case 'DynamicShape': {
            const expectedShape: string | undefined = challengeDef?.expectedConfig?.expectedShape;
            if (!answer) {
                return { ...base, verdict: 'INCOMPLETE', reason: 'Alege o formă sau opțiunea fără formă.' };
            }
            if (answer === 'no_clear_shape') {
                return {
                    ...base,
                    verdict: 'FAIL',
                    reason: 'Nu a fost identificată nicio formă din zgomotul dinamic.',
                };
            }
            if (expectedShape && answer === expectedShape) {
                return {
                    ...base,
                    verdict: 'PASS',
                    reason: `Formă identificată corect (${answer}).`,
                };
            }
            return {
                ...base,
                verdict: 'FAIL',
                reason: `Forma selectată (${answer}) nu corespunde clipului (${expectedShape ?? 'necunoscut'}).`,
            };
        }

        default:
            return { ...base, verdict: 'FAIL', reason: 'Categorie necunoscută.' };
    }
}
