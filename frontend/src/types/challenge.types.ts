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
    | 'DynamicShape';

export type InputType =
    | 'radio_plus_slider'
    | 'swatch_selector'
    | 'multi_select_image_grid'
    | 'interactive_canvas_points'
    | 'multi_choice_plus_direction'
    | 'color_wheel_or_chips'
    | 'structured_choice'
    | 'comparative_slider'
    | 'shape_choice';

export interface RadioOption {
    value: string;
    label: string;
}

export interface SwatchOption {
    id: 'A' | 'B' | 'C' | 'D';
    hex: string;
    label: string;
}

export interface ChallengeDefinition {
    id: string;
    category: TestCategory;
    title: string;
    prompt: string;
    fixationSeconds?: number;
    mediaUrl?: string; // URL din manifest.json în producție
    minWidth: number;
    minHeight: number;
    inputType: InputType;
    options?: RadioOption[];
    swatches?: SwatchOption[];
    secondaryOptions?: RadioOption[];
    sliderConfig?: {
        label: string;
        min: number;
        max: number;
        step: number;
        defaultValue: number;
        unit?: string;
        leftLabel?: string;
        centerLabel?: string;
        rightLabel?: string;
    };
    // Regulile de evaluare (în producție stau exclusiv pe backend)
    expectedConfig?: Record<string, any>;
}

export interface ChallengeResponsePayload {
    challengeId: string;
    category: TestCategory;
    answer: any;
    telemetry: {
        response_time_ms: number;
        flag: 'normal' | 'suspiciously_fast' | 'abnormally_long';
    };
}