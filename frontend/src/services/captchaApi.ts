import {
    ChallengeDefinition,
    ChallengeInputType,
    ChallengeOption,
    ChallengeResponsePayload,
} from '../types/challenge.types';
import { getChallengeName, getCopy, Language } from '../i18n';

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

const CATEGORY_PROMPTS: Record<string, string> = {
    Blackhole: 'Privește centrul fiecărui panou timp de aproximativ 2 secunde. În care panou centrul pare să se deschidă sau să se miște cel mai mult?',
    CafeWall: 'Privește cele două linii marcate cu puncte la margini. La care capăt par să fie cel mai apropiate?',
    Chromatic: 'Urmărește animația, apoi selectează paleta care corespunde cel mai bine culorilor percepute.',
    DakinPexc: 'Selectează toate panourile în care cele două regiuni gri marcate par să aibă nuanțe diferite.',
    Dotill: 'Privește grila în mod natural. Selectează toate punctele numerotate care par să se estompeze sau să dispară.',
    Enigma: 'Privește relaxat în apropierea centrului fiecărui panou timp de câteva secunde. Selectează toate panourile în care ceva pare să sclipească sau să se rotească.',
    Eyecolour: 'Privește ochiul din imagine. Ce culoare pare să aibă irisul?',
    Footsteps: 'Urmărește fiecare animație repetitivă timp de câteva secunde. În care dintre ele barele par să meargă sacadat, cu opriri și porniri?',
    Grids2: 'Privește fix semnul + timp de 5 secunde. Ce se întâmplă cu cercurile mici din colțuri?',
    KineticCamouflage: 'Urmărește grila punctată timp de 3 secunde, fără să pui animația pe pauză. Ce obiect real percepi deplasându-se prin imagine și cât de clară este forma definită prin mișcare?',
    Whiteill: 'Compară Bara A cu Bara B. Care pare mai deschisă și cu cât?',
    CCOB: 'Compară luminozitatea generală a părții stângi cu cea a părții drepte. Deplasează indicatorul pentru a arăta care parte pare, în ansamblu, mai luminoasă.',
    DynamicShape: 'Privește animația. Ce obiect sau ce formă distingi?',
};

const CATEGORY_OPTION_LABELS: Record<string, Record<string, string>> = {
    Blackhole: {
        panel_1: 'Panoul 1', panel_2: 'Panoul 2', panel_3: 'Panoul 3', none: 'Niciunul',
    },
    CafeWall: {
        left: 'La capătul din stânga', right: 'La capătul din dreapta', same: 'La fel pe toată lungimea',
    },
    Chromatic: {
        A: 'Paleta A', B: 'Paleta B', C: 'Paleta C', D: 'Paleta D',
    },
    Enigma: {
        panel_1: 'Panoul 1', panel_2: 'Panoul 2', panel_3: 'Panoul 3', none: 'Niciunul',
    },
    Footsteps: {
        loop_1: 'Animația 1', loop_2: 'Animația 2', loop_3: 'Animația 3', none: 'Niciuna',
    },
    KineticCamouflage: {
        airplane: 'Avion', car: 'Mașină', cat: 'Pisică', none: 'Niciun obiect ascuns',
        sailboat: 'Velier', star: 'Stea', tree: 'Copac', umbrella: 'Umbrelă',
    },
    DynamicShape: {
        apple: 'Măr', bell: 'Clopoțel', camera: 'Cameră foto', carrot: 'Morcov',
        crown: 'Coroană', fish: 'Pește', glasses: 'Ochelari', hammer: 'Ciocan',
        heart: 'Inimă', home: 'Casă', key: 'Cheie', plane: 'Avion', ship: 'Navă',
        star: 'Stea', tree_pine: 'Brad', no_clear_shape: 'Nu disting nicio formă clară',
    },
};

const OPTION_LABELS: Record<string, string> = {
    expanding_outward: 'Centrul întunecat pare să se extindă',
    contracting_inward: 'Centrul întunecat pare să se contracte',
    completely_still: 'Imaginea pare plată și nemișcată',
    completely_static: 'Inelele par complet statice',
    spinning: 'Imaginea pare să se rotească',
    wavy: 'Curbate sau ondulate',
    slanted_alternating: 'Înclinate în direcții alternative',
    slanted_same: 'Înclinate în aceeași direcție',
    perfectly_parallel: 'Perfect drepte și paralele',
    shimmering_rotation: 'Inelele par să sclipească sau să se rotească',
    flashing_colors: 'Inelele luminează intermitent în culori diferite',
    pulsing_in_out: 'Inelele par să pulseze spre interior și exterior',
    teleporting: 'Barele dispar și reapar',
    stepping_stuttering: 'Barele accelerează și încetinesc în trepte',
    perfectly_constant: 'Barele alunecă uniform, cu viteză constantă',
    oscillating_back_forth: 'Barele oscilează înainte și înapoi',
    some_disappear: 'Unele cercuri se estompează sau dispar',
    all_stay_visible: 'Toate cercurile rămân clar vizibile',
    circles_change_color: 'Cercurile își schimbă culoarea',
    slow: 'Lent',
    medium: 'Mediu',
    fast: 'Rapid',
    blue_cyan: 'Albastru / cyan',
    green_hazel: 'Verde / căprui-verzui',
    red_amber: 'Roșu / chihlimbar',
    pure_gray: 'Gri pur / alb-negru',
};

const SLIDER_COPY: Record<string, Pick<BackendSliderConfig, 'label' | 'leftLabel' | 'centerLabel' | 'rightLabel'>> = {
    Blackhole: { label: 'Intensitatea mișcării' },
    CafeWall: { label: 'Înclinarea aparentă față de axă' },
    Grids2: { label: 'Procentul care pare să dispară simultan' },
    Whiteill: {
        label: 'Diferența aparentă de luminozitate',
        leftLabel: 'Bara A pare mai luminoasă',
        centerLabel: 'Par identice',
        rightLabel: 'Bara B pare mai luminoasă',
    },
    CCOB: {
        label: 'Diferența aparentă de luminozitate',
        leftLabel: 'Partea stângă pare mult mai luminoasă',
        centerLabel: 'Ambele părți par la fel de luminoase',
        rightLabel: 'Partea dreaptă pare mult mai luminoasă',
    },
    KineticCamouflage: {
        label: 'Claritatea obiectului camuflat prin mișcare',
        leftLabel: 'Complet ascuns / imposibil de distins',
        rightLabel: 'Recunoscut imediat și clar în mișcare',
    },
    Eyecolour: { label: 'Nivel de încredere (opțional)' },
};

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

function mapOptions(
    list?: BackendInputOption[],
    category?: string,
    language: Language = 'ro'
): ChallengeOption[] | undefined {
    if (!Array.isArray(list) || list.length === 0) return undefined;
    return list
        .map((item) => {
            const value = String(item.value ?? item.id ?? '');
            let label = item.label;
            if (category === 'KineticCamouflage' && value === 'none' && language === 'en') {
                label = 'No hidden object';
            }
            if (language === 'ro') {
                label = CATEGORY_OPTION_LABELS[category ?? '']?.[value]
                    ?? OPTION_LABELS[value.toLowerCase()]
                    ?? label;
            }
            if (category === 'DakinPexc') {
                label = `${language === 'ro' ? 'Panoul' : 'Panel'} ${value.match(/\d+$/)?.[0] ?? value}`;
            }
            return { value, label };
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
    indexLabel?: { current: number; total: number },
    language: Language = 'ro'
): ChallengeDefinition {
    const inputCfg = raw.input_config ?? {};
    const resolvedInputType = normalizeInputType(raw.input_type ?? raw.inputType, raw.category);

    const primaryAssetUrl =
        raw.assets && raw.assets.length > 0 ? raw.assets[0]?.url : undefined;
    const mediaUrl = resolveAssetUrl(raw.media_url ?? raw.mediaUrl ?? primaryAssetUrl);

    const optionsInAssetOrder =
        mapOptions(inputCfg.options, raw.category, language) ??
        mapOptions(raw.options, raw.category, language);
    const options = raw.category === 'DakinPexc'
        ? optionsInAssetOrder?.slice().sort((a, b) => Number(a.value) - Number(b.value))
        : optionsInAssetOrder;

    const secondaryOptions =
        mapOptions(inputCfg.secondary_options ?? inputCfg.secondaryOptions, raw.category, language) ??
        mapOptions(raw.secondary_options ?? raw.secondaryOptions, raw.category, language);

    const sliderRaw =
        inputCfg.slider ?? raw.slider_config ?? raw.sliderConfig;

    const localizedSlider = language === 'ro' ? SLIDER_COPY[raw.category] : undefined;
    const sliderConfig = sliderRaw
        ? {
            label: localizedSlider?.label ?? sliderRaw.label,
            min: Number(sliderRaw.min ?? -10),
            max: Number(sliderRaw.max ?? 10),
            step: Number(sliderRaw.step ?? 1),
            defaultValue: Number(
                sliderRaw.default ?? sliderRaw.defaultValue ?? 0
            ),
            unit: sliderRaw.unit,
            leftLabel: localizedSlider?.leftLabel ?? sliderRaw.left_label ?? sliderRaw.leftLabel,
            centerLabel: localizedSlider?.centerLabel ?? sliderRaw.center_label ?? sliderRaw.centerLabel,
            rightLabel: localizedSlider?.rightLabel ?? sliderRaw.right_label ?? sliderRaw.rightLabel,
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

    const promptText = language === 'ro'
        ? CATEGORY_PROMPTS[raw.category]
            ?? 'Analizează stimulul vizual și alege răspunsul.'
        : raw.prompt ?? 'Analyze the visual stimulus and choose an answer.';

    return {
        id: raw.challenge_id,
        challenge_id: raw.challenge_id,
        category: raw.category,
        title:
            (indexLabel
                ? `${language === 'ro' ? 'Verificare vizuală' : 'Visual check'} ${indexLabel.current} / ${indexLabel.total}`
                : getChallengeName(raw.category, language)),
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
            panelOptions: raw.category === 'DakinPexc' ? optionsInAssetOrder : undefined,
            noneLabel: inputCfg.none_label && (language === 'ro' ? getCopy(language).nonePanels : inputCfg.none_label),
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
    maxTimePerTestSec?: number;
    language?: Language;
}): Promise<SessionResponse> {
    const body: Record<string, any> = {};
    if (typeof options?.totalTests === 'number') body.total_tests = options.totalTests;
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
        throw new Error(
            options?.language === 'en'
                ? `Could not start the session (${response.status}): ${errorText}`
                : `Pornirea sesiunii a eșuat (${response.status}): ${errorText}`
        );
    }

    return response.json();
}

export async function submitSessionAnswer(
    sessionId: string,
    currentTest: number,
    submission: ChallengeResponsePayload,
    language: Language = 'ro'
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
                current_test: currentTest,
                payload: normalizedPayload,
                response_time_ms: responseTimeMs,
            }),
        }
    );

    if (!response.ok) {
        const errorText = await response.text();
        throw new Error(
            language === 'en'
                ? `Could not submit the response (${response.status}): ${errorText}`
                : `Trimiterea răspunsului a eșuat (${response.status}): ${errorText}`
        );
    }

    return response.json();
}
