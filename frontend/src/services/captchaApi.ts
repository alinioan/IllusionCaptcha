import {
    ChallengeDefinition,
    ChallengeInputType,
    ChallengeOption,
    ChallengeResponsePayload,
} from '../types/challenge.types';

const API_BASE_URL =
    import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, '') || 'http://localhost:8000';

export interface BackendAsset {
    id?: string;
    url: string;
    label?: string | null;
}

export interface BackendInputOption {
    id?: string;
    value?: string;
    label: string;
}

export interface BackendSliderConfig {
    label?: string;
    min: number;
    max: number;
    step?: number;
    default?: number;
    defaultValue?: number;
    unit?: string;
    left_label?: string;
    leftLabel?: string;
    center_label?: string;
    centerLabel?: string;
    right_label?: string;
    rightLabel?: string;
}

export interface BackendInputConfig {
    options?: BackendInputOption[];
    secondary_options?: BackendInputOption[];
    secondaryOptions?: BackendInputOption[];
    slider?: BackendSliderConfig;
    none_label?: string;
    submission_field?: string;
    [key: string]: any;
}

export interface BackendChallenge {
    challenge_id: string;
    category: string;
    title?: string;
    prompt?: string;
    instruction_hint?: string;
    input_type?: string;
    inputType?: string;
    media_type?: string;
    mediaType?: 'image' | 'video';
    media_url?: string;
    mediaUrl?: string;
    assets?: BackendAsset[];
    fixation_seconds?: number;
    fixationSeconds?: number;
    min_width?: number;
    minWidth?: number;
    min_height?: number;
    minHeight?: number;
    input_config?: BackendInputConfig;
    options?: BackendInputOption[];
    secondary_options?: BackendInputOption[];
    secondaryOptions?: BackendInputOption[];
    swatches?: Array<{ id: string; hex: string; label?: string }>;
    slider_config?: BackendSliderConfig;
    sliderConfig?: BackendSliderConfig;
    [key: string]: any;
}

export interface SessionResponse {
    session_id: string;
    status: 'in_progress' | 'VERIFIED_HUMAN' | 'VERIFICATION_FAILED' | string;
    total_tests: number;
    current_test: number;
    challenge?: BackendChallenge;
    verification_token?: string;
}

export function resolveAssetUrl(url?: string | null): string | undefined {
    if (!url) return undefined;
    if (
        url.startsWith('http://') ||
        url.startsWith('https://') ||
        url.startsWith('data:') ||
        url.startsWith('blob:')
    ) {
        return url;
    }
    const cleanPath = url.startsWith('/') ? url : `/${url}`;
    return `${API_BASE_URL}${cleanPath}`;
}

function mapOptions(list?: BackendInputOption[]): ChallengeOption[] | undefined {
    if (!Array.isArray(list) || list.length === 0) return undefined;
    return list
        .map((item) => {
            const val = item.value ?? item.id ?? '';
            return {
                value: String(val),
                label: item.label,
            };
        })
        .filter((opt) => opt.value.length > 0);
}

function normalizeInputType(rawType: string | undefined, category: string): ChallengeInputType {
    if (rawType === 'radio_plus_count_estimate') {
        return 'radio_plus_slider';
    }
    if (rawType) {
        return rawType as ChallengeInputType;
    }

    switch (category) {
        case 'Blackhole':
        case 'CafeWall':
        case 'Grids2':
            return 'radio_plus_slider';
        case 'Chromatic':
            return 'swatch_selector';
        case 'DakinPexc':
            return 'multi_select_image_grid';
        case 'Dotill':
            return 'interactive_canvas_points';
        case 'Enigma':
            return 'multi_choice_plus_direction';
        case 'Eyecolour':
            return 'color_wheel_or_chips';
        case 'Footsteps':
            return 'structured_choice';
        case 'Whiteill':
        case 'CCOB':
            return 'comparative_slider';
        case 'DynamicShape':
            return 'shape_choice';
        default:
            return 'structured_choice';
    }
}

export function mapBackendChallengeToDefinition(
    raw: BackendChallenge,
    indexLabel?: { current: number; total: number }
): ChallengeDefinition {
    const inputCfg = raw.input_config ?? {};
    const resolvedInputType = normalizeInputType(raw.input_type ?? raw.inputType, raw.category);

    const primaryAssetUrl =
        raw.assets && raw.assets.length > 0 ? raw.assets[0]?.url : undefined;
    const mediaUrl = resolveAssetUrl(raw.media_url ?? raw.mediaUrl ?? primaryAssetUrl);

    const options =
        mapOptions(inputCfg.options) ?? mapOptions(raw.options);

    const secondaryOptions =
        mapOptions(inputCfg.secondary_options ?? inputCfg.secondaryOptions) ??
        mapOptions(raw.secondary_options ?? raw.secondaryOptions);

    const sliderRaw =
        inputCfg.slider ?? raw.slider_config ?? raw.sliderConfig;

    const sliderConfig = sliderRaw
        ? {
            label: sliderRaw.label,
            min: Number(sliderRaw.min ?? -10),
            max: Number(sliderRaw.max ?? 10),
            step: Number(sliderRaw.step ?? 1),
            defaultValue: Number(
                sliderRaw.default ?? sliderRaw.defaultValue ?? 0
            ),
            unit: sliderRaw.unit,
            leftLabel: sliderRaw.left_label ?? sliderRaw.leftLabel,
            centerLabel: sliderRaw.center_label ?? sliderRaw.centerLabel,
            rightLabel: sliderRaw.right_label ?? sliderRaw.rightLabel,
        }
        : undefined;

    const swatches =
        raw.swatches ??
        (raw.category === 'Chromatic' && options
            ? options.map((opt, idx) => ({
                id: opt.value,
                hex: ['#7C9A92', '#888888', '#A38B7E', '#7D87A3'][idx] ?? '#7C9A92',
                label: opt.label,
            }))
            : undefined);

    const promptText = raw.instruction_hint
        ? `${raw.prompt ?? 'Analizează stimulul vizual și alege răspunsul.'} (${raw.instruction_hint})`
        : raw.prompt ?? 'Analizează stimulul vizual și alege răspunsul.';

    return {
        id: raw.challenge_id,
        challenge_id: raw.challenge_id,
        category: raw.category,
        title:
            raw.title ??
            (indexLabel
                ? `Verificare vizuală ${indexLabel.current} / ${indexLabel.total}`
                : raw.category),
        prompt: promptText,
        inputType: resolvedInputType,
        mediaType:
            raw.media_type === 'animated' ? 'image' : (raw.mediaType ?? 'image'),
        mediaUrl,
        fixationSeconds: raw.fixation_seconds ?? raw.fixationSeconds,
        minWidth: raw.min_width ?? raw.minWidth ?? 360,
        minHeight: raw.min_height ?? raw.minHeight ?? 300,
        options,
        secondaryOptions,
        swatches,
        sliderConfig,
        expectedConfig: {
            noneLabel: inputCfg.none_label,
            submissionField: inputCfg.submission_field,
            assets: raw.assets,
            points: inputCfg.points,
        },
    };
}

export function normalizePayloadForBackend(
    submission: ChallengeResponsePayload
): Record<string, any> {
    const { category, answer } = submission;

    if (answer && typeof answer === 'object' && !Array.isArray(answer)) {
        const mapped: Record<string, any> = { ...answer };

        if (typeof answer.option === 'string') {
            mapped.option = answer.option;
            mapped.choice = answer.option;
        }

        if (typeof answer.choice === 'string' && !mapped.option) {
            mapped.option = answer.choice;
        }

        if (typeof answer.color === 'string' && !mapped.swatch) {
            mapped.swatch = answer.color;
        }

        if (Array.isArray(answer.panels)) {
            mapped.selected_panels = answer.panels;
            mapped.panel_count = answer.panels.length;
            if (!mapped.selections) mapped.selections = answer.panels;
        }

        if (Array.isArray(answer.points)) {
            mapped.selections = answer.points.map(String);
            mapped.empty_clicks = answer.points
                .map(String)
                .filter((p: string) => p !== '5');
            mapped.empty_click_count = mapped.empty_clicks.length;
        }

        if (typeof answer.none === 'boolean') {
            mapped.none_selected = answer.none;
            if (answer.none && !mapped.option) {
                mapped.option = 'none';
            }
        }

        return mapped;
    }

    if (typeof answer === 'number') {
        return {
            slider: answer,
            value: answer,
        };
    }

    if (category === 'Chromatic' && typeof answer === 'string') {
        return {
            option: answer,
            swatch: answer,
            color: answer,
        };
    }

    if (Array.isArray(answer)) {
        return {
            selections: answer,
        };
    }

    if (typeof answer === 'string') {
        return {
            option: answer,
            choice: answer,
        };
    }

    return {};
}

export async function startNewSession(options?: {
    totalTests?: number;
    minPassesRequired?: number;
    maxTimePerTestSec?: number;
}): Promise<SessionResponse> {
    const body: Record<string, any> = {};
    if (typeof options?.totalTests === 'number') body.total_tests = options.totalTests;
    if (typeof options?.minPassesRequired === 'number') {
        body.min_passes_required = options.minPassesRequired;
    }
    if (typeof options?.maxTimePerTestSec === 'number') {
        body.max_time_per_test_sec = options.maxTimePerTestSec;
    }

    const response = await fetch(`${API_BASE_URL}/api/session/start`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
    });

    if (!response.ok) {
        const errorText = await response.text();
        throw new Error(`Pornirea sesiunii a eșuat (${response.status}): ${errorText}`);
    }

    return response.json();
}

export async function submitSessionAnswer(
    sessionId: string,
    submission: ChallengeResponsePayload
): Promise<SessionResponse> {
    const responseTimeMs = Math.max(
        0,
        Math.round(submission.telemetry?.response_time_ms ?? 0)
    );
    const normalizedPayload = normalizePayloadForBackend(submission);

    const response = await fetch(
        `${API_BASE_URL}/api/session/${encodeURIComponent(sessionId)}/submit`,
        {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                payload: normalizedPayload,
                response_time_ms: responseTimeMs,
            }),
        }
    );

    if (!response.ok) {
        const errorText = await response.text();
        throw new Error(`Trimiterea răspunsului a eșuat (${response.status}): ${errorText}`);
    }

    return response.json();
}