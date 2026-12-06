import { ChallengeDefinition } from '../types/challenge.types';

export interface AiAnswerEntry {
    challengeId: string;
    category: string;
    inputType: string;
    passed: boolean;
    parsedJson: Record<string, any> | null;
    rawOutput: string;
}

/**
 * Parsează un CSV RFC-4180 (suportă câmpuri între ghilimele, "" escaped și newline în interiorul câmpurilor).
 */
export function parseCsvRows(csvText: string): string[][] {
    const rows: string[][] = [];
    let currentRow: string[] = [];
    let currentField = '';
    let inQuotes = false;

    for (let i = 0; i < csvText.length; i++) {
        const char = csvText[i];
        const nextChar = csvText[i + 1];

        if (inQuotes) {
            if (char === '"' && nextChar === '"') {
                currentField += '"';
                i++;
            } else if (char === '"') {
                inQuotes = false;
            } else {
                currentField += char;
            }
        } else {
            if (char === '"') {
                inQuotes = true;
            } else if (char === ',') {
                currentRow.push(currentField);
                currentField = '';
            } else if (char === '\r' && nextChar === '\n') {
                currentRow.push(currentField);
                rows.push(currentRow);
                currentRow = [];
                currentField = '';
                i++;
            } else if (char === '\n' || char === '\r') {
                currentRow.push(currentField);
                rows.push(currentRow);
                currentRow = [];
                currentField = '';
            } else {
                currentField += char;
            }
        }
    }

    if (currentField.length > 0 || currentRow.length > 0) {
        currentRow.push(currentField);
        rows.push(currentRow);
    }

    return rows.filter((row) => row.some((cell) => cell.trim() !== ''));
}

function safeParseJson(value: string): Record<string, any> | null {
    const trimmed = value.trim();
    if (!trimmed || trimmed === '{}') return null;

    const cleaned = trimmed
        .replace(/^```json\s*/i, '')
        .replace(/^```\s*/i, '')
        .replace(/\s*```$/i, '')
        .trim();

    try {
        const parsed = JSON.parse(cleaned);
        return typeof parsed === 'object' && parsed !== null ? parsed : null;
    } catch {
        return null;
    }
}

export function buildAiAnswersMapFromCsv(csvText: string): Record<string, AiAnswerEntry> {
    const rows = parseCsvRows(csvText);
    if (rows.length < 2) return {};

    const headers = rows[0].map((h) => h.trim());
    const idxId = headers.indexOf('challenge_id');
    const idxCat = headers.indexOf('category');
    const idxInput = headers.indexOf('input_type');
    const idxPassed = headers.indexOf('passed');
    const idxParsedJson = headers.indexOf('parsed_json');
    const idxRaw = headers.indexOf('raw_output');

    const map: Record<string, AiAnswerEntry> = {};

    for (let i = 1; i < rows.length; i++) {
        const r = rows[i];
        const challengeId = (r[idxId] ?? '').trim();
        if (!challengeId) continue;

        map[challengeId] = {
            challengeId,
            category: (r[idxCat] ?? '').trim(),
            inputType: (r[idxInput] ?? '').trim(),
            passed: String(r[idxPassed] ?? '').trim().toLowerCase() === 'true',
            parsedJson: safeParseJson(r[idxParsedJson] ?? ''),
            rawOutput: r[idxRaw] ?? '',
        };
    }

    return map;
}

export async function loadAiAnswersFromPath(csvPath: string): Promise<Record<string, AiAnswerEntry>> {
    const response = await fetch(csvPath);
    if (!response.ok) {
        throw new Error(`Nu s-a putut încărca CSV-ul de la "${csvPath}" (${response.status})`);
    }
    const text = await response.text();
    return buildAiAnswersMapFromCsv(text);
}

export function resolveAiAnswerForChallenge(
    challenge: ChallengeDefinition,
    aiMap: Record<string, AiAnswerEntry>
): any {
    const entry = aiMap[challenge.id];

    if (entry?.parsedJson) {
        const pj = entry.parsedJson;

        if (challenge.inputType === 'radio_plus_slider') {
            return {
                option: pj.option ?? challenge.options?.[0] ?? '',
                slider: typeof pj.slider === 'number'
                    ? pj.slider
                    : (challenge.sliderConfig?.defaultValue ?? 0),
            };
        }

        if (challenge.inputType === 'multi_select_image_grid' && Array.isArray(pj.selected_panels)) {
            return pj.selected_panels;
        }

        if (typeof pj.option === 'string') {
            return pj.option;
        }
    }

    if (entry?.rawOutput) {
        const raw = entry.rawOutput;

        if (Array.isArray(challenge.options) && challenge.options.length > 0) {
            const matched = challenge.options.find((opt) => {
                const candidate =
                    typeof opt === 'string'
                        ? opt
                        : (opt as any).label ?? (opt as any).value ?? (opt as any).id ?? '';
                return typeof candidate === 'string' && candidate.length > 0 && raw.toLowerCase().includes(candidate.toLowerCase());
            });

            if (matched) {
                return typeof matched === 'string'
                    ? matched
                    : (matched as any).value ?? (matched as any).id ?? (matched as any).label;
            }
        }

        if (challenge.inputType === 'comparative_slider') {
            if (/left/i.test(raw)) return challenge.sliderConfig?.min ?? -50;
            if (/right/i.test(raw)) return challenge.sliderConfig?.max ?? 50;
            return challenge.sliderConfig?.defaultValue ?? 0;
        }

        return raw;
    }

    if (challenge.inputType === 'comparative_slider') {
        const min = challenge.sliderConfig?.min ?? -100;
        const max = challenge.sliderConfig?.max ?? 100;
        return Math.round((min + max) / 2);
    }

    if (challenge.inputType === 'radio_plus_slider') {
        return {
            option: challenge.options?.[0] ?? '',
            slider: challenge.sliderConfig?.defaultValue ?? 0,
        };
    }

    if (Array.isArray(challenge.options) && challenge.options.length > 0) {
        return challenge.options[0];
    }

    return null;
}