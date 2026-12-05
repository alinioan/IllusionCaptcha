export type TestCategory =
    | 'Blackhole'
    | 'CafeWall'
    | 'Chromatic'
    | 'DakinPexc'
    | 'Dotill'
    | 'Enigma'
    | 'Eyecolour'
    | 'Footsteps'
    | 'Grids2'
    | 'Whiteill'
    | 'CCOB'
    | 'DynamicShape'
    | (string & {});

export type ChallengeInputType =
    | 'single_select'
    | 'multi_select'
    | 'radio_plus_slider'
    | 'swatch_selector'
    | 'multi_select_image_grid'
    | 'interactive_canvas_points'
    | 'multi_choice_plus_direction'
    | 'color_wheel_or_chips'
    | 'structured_choice'
    | 'comparative_slider'
    | 'shape_choice'
    | (string & {});

// Alias păstrat pentru compatibilitate cu fișierele existente
export type InputType = ChallengeInputType;

export interface ChallengeOption {
    value: string;
    label: string;
}

export type RadioOption = ChallengeOption;

export interface ChallengeSwatch {
    id: string;
    hex: string;
    label?: string;
}

export interface SwatchOption {
    id: 'A' | 'B' | 'C' | 'D' | (string & {});
    hex: string;
    label?: string;
}

export interface ChallengeSliderConfig {
    label?: string;
    min: number;
    max: number;
    step?: number;
    defaultValue?: number;
    unit?: string;
    leftLabel?: string;
    centerLabel?: string;
    rightLabel?: string;
}

export interface ChallengeDefinition {
    id: string;
    challenge_id?: string;
    category: TestCategory;
    title?: string;
    prompt: string;
    inputType: ChallengeInputType;
    mediaType?: 'image' | 'video';
    mediaUrl?: string;
    fixationSeconds?: number;
    minWidth?: number;
    minHeight?: number;
    options?: ChallengeOption[];
    secondaryOptions?: ChallengeOption[];
    swatches?: ChallengeSwatch[];
    sliderConfig?: ChallengeSliderConfig;
    expectedConfig?: Record<string, any>;
}

export interface TelemetryPayload {
    response_time_ms: number;
    flag?: 'normal' | 'suspiciously_fast' | 'abnormally_long' | (string & {});
    [key: string]: any;
}

export interface ChallengeResponsePayload {
    challengeId: string;
    category: TestCategory;
    answer: any;
    telemetry: TelemetryPayload;
}
