import { ChallengeDefinition } from '../types/challenge.types';

import blackholeImg from '../assets/blackhole.png';
import cafeWallImg from '../assets/cafeWall.png';
import chromaticGif from '../assets/chromatic.gif';
import dakinPexImg from '../assets/dakinPex.png';
import dotillImg from '../assets/dotill.png';
import enigmaImg from '../assets/enigma.png';
import eyecolourImg from '../assets/eyecolour.png';
import footstepsGif from '../assets/footsteps.gif';
import grids2Img from '../assets/grids2.png';
import whiteillImg from '../assets/whiteill.png';

import clipCrownGif from '../assets/clip_crown_3s.gif';
import clipFishGif from '../assets/clip_fish_3s.gif';
import clipHomeGif from '../assets/clip_home_3s.gif';
import clipKeyGif from '../assets/clip_key_3s.gif';
import clipPlaneGif from '../assets/clip_plane_3s.gif';
import clipStarGif from '../assets/clip_star_3s.gif';
import clipTreePineGif from '../assets/clip_tree-pine_3s.gif';

import clipAppleGif from '../assets/clip_apple_3s.gif';
import clipBellGif from '../assets/clip_bell_3s.gif';
import clipCameraGif from '../assets/clip_camera_3s.gif';
import clipCarrotGif from '../assets/clip_carrot_3s.gif';
import clipGlassesGif from '../assets/clip_glasses_3s.gif';
import clipHammerGif from '../assets/clip_hammer_3s.gif';
import clipHeartGif from '../assets/clip_heart_3s.gif';
import clipShipGif from '../assets/clip_ship_3s.gif';
// import ccobImg from '../assets/ccob.png';

type ShapeOption = {
    value: string;
    label: string;
};

const ALL_SHAPES: Record<string, ShapeOption> = {
    apple: { value: 'apple', label: 'Măr' },
    bell: { value: 'bell', label: 'Clopoțel' },
    camera: { value: 'camera', label: 'Cameră foto' },
    carrot: { value: 'carrot', label: 'Morcov' },
    crown: { value: 'crown', label: 'Coroană' },
    fish: { value: 'fish', label: 'Pește' },
    glasses: { value: 'glasses', label: 'Ochelari' },
    hammer: { value: 'hammer', label: 'Ciocan' },
    heart: { value: 'heart', label: 'Inimă' },
    home: { value: 'home', label: 'Casă' },
    key: { value: 'key', label: 'Cheie' },
    plane: { value: 'plane', label: 'Avion' },
    ship: { value: 'ship', label: 'Navă' },
    star: { value: 'star', label: 'Stea' },
    tree_pine: { value: 'tree_pine', label: 'Brad' },
};

const SHAPE_KEYS = Object.keys(ALL_SHAPES) as Array<keyof typeof ALL_SHAPES>;

const buildShapeOptions = (
    correctKey: keyof typeof ALL_SHAPES,
    preferredDistractors: Array<keyof typeof ALL_SHAPES>,
    totalOptions = 10
): ShapeOption[] => {
    const used = new Set<keyof typeof ALL_SHAPES>([correctKey]);
    const distractors: ShapeOption[] = [];

    for (const key of preferredDistractors) {
        if (distractors.length >= totalOptions - 2) break;
        if (!used.has(key)) {
            used.add(key);
            distractors.push(ALL_SHAPES[key]);
        }
    }

    for (const key of SHAPE_KEYS) {
        if (distractors.length >= totalOptions - 2) break;
        if (!used.has(key)) {
            used.add(key);
            distractors.push(ALL_SHAPES[key]);
        }
    }

    return [
        ALL_SHAPES[correctKey],
        ...distractors,
        { value: 'no_clear_shape', label: 'Nu disting nicio formă clară' },
    ];
};

export const TEST_DEFINITIONS: ChallengeDefinition[] = [
    {
        id: 'test-01-blackhole',
        category: 'Blackhole',
        title: 'Verificare vizuală 1 / 26',
        prompt:
            'Privește fix în centrul imaginii timp de 3 secunde. Ce senzație de mișcare resimți și cât de puternică este?',
        fixationSeconds: 3,
        mediaUrl: blackholeImg,
        minWidth: 360,
        minHeight: 360,
        inputType: 'radio_plus_slider',
        options: [
            { value: 'expanding_outward', label: 'Centrul întunecat pare că se extinde spre exterior' },
            { value: 'contracting_inward', label: 'Centrul întunecat pare că se micșorează spre interior' },
            { value: 'completely_still', label: 'Pare complet plat și nemișcat' },
            { value: 'spinning', label: 'Pare că se rotește' },
        ],
        sliderConfig: {
            label: 'Simulare dimensiune gaură',
            min: -10,
            max: 10,
            step: 1,
            defaultValue: 0,
            leftLabel: '-10 (Se micșorează)',
            centerLabel: '0 (Bază)',
            rightLabel: '+10 (Se mărește)',
        },
    },
    {
        id: 'test-02-cafewall',
        category: 'CafeWall',
        title: 'Verificare vizuală 2 / 26',
        prompt:
            'Privește liniile de mortar dintre rândurile de plăci. Cum îți par și cam la ce unghi pare înclinată linia din mijloc?',
        mediaUrl: cafeWallImg,
        minWidth: 420,
        minHeight: 300,
        inputType: 'radio_plus_slider',
        options: [
            { value: 'slanted_alternating', label: 'Înclinate alternativ / în formă de pană' },
            { value: 'slanted_same', label: 'Toate înclinate în aceeași direcție' },
            { value: 'perfectly_parallel', label: 'Perfect orizontale și paralele' },
            { value: 'wavy', label: 'Curbate sau vălurite' },
        ],
        sliderConfig: {
            label: 'Unghiul aparent de înclinare',
            min: -15,
            max: 15,
            step: 1,
            defaultValue: 0,
            unit: '°',
            leftLabel: '-15°',
            centerLabel: '0°',
            rightLabel: '+15°',
        },
    },
    {
        id: 'test-03-chromatic',
        category: 'Chromatic',
        title: 'Verificare vizuală 3 / 26',
        prompt:
            'Urmărește animația câteva secunde, apoi alege mostra (swatch) care se potrivește cel mai bine cu felul în care arată zona evidențiată la finalul buclei.',
        mediaUrl: chromaticGif,
        minWidth: 360,
        minHeight: 320,
        inputType: 'swatch_selector',
        swatches: [
            { id: 'A', hex: '#7C9A92', label: 'Mostra A' },
            { id: 'B', hex: '#888888', label: 'Mostra B' },
            { id: 'C', hex: '#A38B7E', label: 'Mostra C' },
            { id: 'D', hex: '#7D87A3', label: 'Mostra D' },
        ],
        expectedConfig: { perceptualSwatch: 'A', rawSwatch: 'B' },
    },
    {
        id: 'test-04-dakinpexc',
        category: 'DakinPexc',
        title: 'Verificare vizuală 4 / 26',
        prompt:
            'În fiecare panou, compară cele două zone gri marcate (Stânga și Dreapta). Selectează toate panourile unde cele două zone par să aibă nuanțe diferite de gri.',
        mediaUrl: dakinPexImg,
        minWidth: 440,
        minHeight: 440,
        inputType: 'multi_select_image_grid',
        options: [
            { value: 'Panel 1', label: 'Panoul 1' },
            { value: 'Panel 2', label: 'Panoul 2' },
            { value: 'Panel 3', label: 'Panoul 3' },
            { value: 'Panel 4', label: 'Panoul 4' },
        ],
    },
    {
        id: 'test-05-dotill',
        category: 'Dotill',
        title: 'Verificare vizuală 5 / 26',
        prompt:
            'Privește natural peste grilă. Dă click pe intersecțiile numerotate unde vezi puncte slabe gri/întunecate apărând sau clipind.',
        mediaUrl: dotillImg,
        minWidth: 400,
        minHeight: 400,
        inputType: 'interactive_canvas_points',
        expectedConfig: { decoyPoint: 5 },
    },
    {
        id: 'test-06-enigma',
        category: 'Enigma',
        title: 'Verificare vizuală 6 / 26',
        prompt:
            'Concentrează-te pe punctul din centru timp de 3–5 secunde. Ce pare să se întâmple în inelele colorate?',
        fixationSeconds: 4,
        mediaUrl: enigmaImg,
        minWidth: 380,
        minHeight: 380,
        inputType: 'multi_choice_plus_direction',
        options: [
            { value: 'shimmering_rotation', label: 'Par să sclipească sau să se rotească în jurul centrului' },
            { value: 'pulsing_in_out', label: 'Par să pulseze spre interior / exterior' },
            { value: 'completely_static', label: 'Sunt complet statice, fără nicio mișcare' },
            { value: 'flashing_colors', label: 'Inelele luminează intermitent în culori diferite' },
        ],
        secondaryOptions: [
            { value: 'Slow', label: 'Lent' },
            { value: 'Medium', label: 'Mediu' },
            { value: 'Fast', label: 'Rapid' },
        ],
    },
    {
        id: 'test-07-eyecolour',
        category: 'Eyecolour',
        title: 'Verificare vizuală 7 / 26',
        prompt: 'Privește ochiul din imagine. Ce culoare pare să aibă irisul?',
        mediaUrl: eyecolourImg,
        minWidth: 360,
        minHeight: 300,
        inputType: 'color_wheel_or_chips',
        options: [
            { value: 'blue_cyan', label: 'Albastru / Cyan' },
            { value: 'green_hazel', label: 'Verde / Căprui-verzui' },
            { value: 'red_amber', label: 'Roșu / Chihlimbar' },
            { value: 'pure_gray', label: 'Gri pur / Alb-negru' },
        ],
        sliderConfig: {
            label: 'Nivel de încredere (opțional)',
            min: 1,
            max: 5,
            step: 1,
            defaultValue: 3,
            leftLabel: '1 (Scăzut)',
            rightLabel: '5 (Ridicat)',
        },
        expectedConfig: { expectedHue: 'blue_cyan' },
    },
    {
        id: 'test-08-footsteps',
        category: 'Footsteps',
        title: 'Verificare vizuală 8 / 26',
        prompt:
            'Ține privirea fixată pe dreptunghiul roșu mic din mijloc. Cum par să se miște barele în deplasare?',
        mediaUrl: footstepsGif,
        minWidth: 440,
        minHeight: 280,
        inputType: 'structured_choice',
        options: [
            {
                value: 'stepping_stuttering',
                label: 'Par să accelereze și să încetinească în trepte / opriri și porniri',
            },
            {
                value: 'oscillating_back_forth',
                label: 'Par să oscileze sau să se miște înainte și înapoi',
            },
            {
                value: 'perfectly_constant',
                label: 'Alunecă la o viteză complet lină și constantă',
            },
            { value: 'teleporting', label: 'Apar și dispar' },
        ],
    },
    {
        id: 'test-09-grids2',
        category: 'Grids2',
        title: 'Verificare vizuală 9 / 26',
        prompt:
            'Privește fix semnul + din centru timp de 5 secunde fără să miști ochii. Ce se întâmplă cu cercurile mici din colțuri?',
        fixationSeconds: 5,
        mediaUrl: grids2Img,
        minWidth: 400,
        minHeight: 400,
        inputType: 'radio_plus_slider',
        options: [
            { value: 'some_disappear', label: 'Unele cercuri exterioare par să se estompeze sau să dispară' },
            { value: 'all_stay_visible', label: 'Toate cercurile rămân clar vizibile pe tot parcursul' },
            { value: 'circles_change_color', label: 'Cercurile își schimbă culoarea' },
        ],
        sliderConfig: {
            label: 'Cam ce procent din cercuri păreau să dispară deodată?',
            min: 0,
            max: 100,
            step: 5,
            defaultValue: 0,
            unit: '%',
            leftLabel: '0%',
            rightLabel: '100%',
        },
    },
    {
        id: 'test-10-whiteill',
        category: 'Whiteill',
        title: 'Verificare vizuală 10 / 26',
        prompt: 'Compară Bara A și Bara B. Care bară pare mai deschisă la culoare și cu cât?',
        mediaUrl: whiteillImg,
        minWidth: 420,
        minHeight: 300,
        inputType: 'comparative_slider',
        sliderConfig: {
            label: 'Comparație a luminozității percepute',
            min: -5,
            max: 5,
            step: 1,
            defaultValue: 0,
            leftLabel: '-5 (Bara A mult mai deschisă)',
            centerLabel: '0 (Identice)',
            rightLabel: '+5 (Bara B mult mai deschisă)',
        },
        expectedConfig: { expectedDirection: 'negative' },
    },
    {
        id: 'test-11-ccob',
        category: 'CCOB',
        title: 'Verificare vizuală 11 / 26',
        prompt:
            'Privește luminozitatea generală a părții din Stânga față de partea din Dreapta. Trage cursorul pentru a arăta care parte pare mai luminoasă per ansamblu.',
        // mediaUrl: ccobImg, // adaugă src/assets/ccob.png și decomentează linia
        minWidth: 420,
        minHeight: 300,
        inputType: 'comparative_slider',
        sliderConfig: {
            label: 'Echilibrul general al luminozității',
            min: -5,
            max: 5,
            step: 1,
            defaultValue: 0,
            leftLabel: '-5 (Stânga mult mai luminoasă)',
            centerLabel: '0 (La fel de luminoase)',
            rightLabel: '+5 (Dreapta mult mai luminoasă)',
        },
        expectedConfig: { expectedDirection: 'negative' },
    },
];

const DYNAMIC_CLIP_SPECS: Array<{
    id: string;
    index: number;
    mediaUrl: string;
    shape: keyof typeof ALL_SHAPES;
    distractors: Array<keyof typeof ALL_SHAPES>;
}> = [
    {
        id: 'test-12-clip-crown',
        index: 12,
        mediaUrl: clipCrownGif,
        shape: 'crown',
        distractors: ['star', 'home', 'key', 'heart', 'bell', 'fish', 'plane'],
    },
    {
        id: 'test-13-clip-fish',
        index: 13,
        mediaUrl: clipFishGif,
        shape: 'fish',
        distractors: ['ship', 'apple', 'bell', 'star', 'carrot', 'plane', 'home'],
    },
    {
        id: 'test-14-clip-home',
        index: 14,
        mediaUrl: clipHomeGif,
        shape: 'home',
        distractors: ['tree_pine', 'crown', 'key', 'camera', 'ship', 'bell', 'star'],
    },
    {
        id: 'test-15-clip-key',
        index: 15,
        mediaUrl: clipKeyGif,
        shape: 'key',
        distractors: ['hammer', 'glasses', 'bell', 'star', 'crown', 'plane', 'home'],
    },
    {
        id: 'test-16-clip-plane',
        index: 16,
        mediaUrl: clipPlaneGif,
        shape: 'plane',
        distractors: ['ship', 'star', 'fish', 'key', 'camera', 'crown', 'tree_pine'],
    },
    {
        id: 'test-17-clip-star',
        index: 17,
        mediaUrl: clipStarGif,
        shape: 'star',
        distractors: ['crown', 'heart', 'tree_pine', 'bell', 'fish', 'key', 'home'],
    },
    {
        id: 'test-18-clip-tree-pine',
        index: 18,
        mediaUrl: clipTreePineGif,
        shape: 'tree_pine',
        distractors: ['carrot', 'home', 'star', 'bell', 'apple', 'fish', 'crown'],
    },
    {
        id: 'test-19-clip-apple',
        index: 19,
        mediaUrl: clipAppleGif,
        shape: 'apple',
        distractors: ['carrot', 'heart', 'bell', 'fish', 'star', 'tree_pine', 'crown'],
    },
    {
        id: 'test-20-clip-bell',
        index: 20,
        mediaUrl: clipBellGif,
        shape: 'bell',
        distractors: ['crown', 'heart', 'apple', 'key', 'star', 'fish', 'home'],
    },
    {
        id: 'test-21-clip-camera',
        index: 21,
        mediaUrl: clipCameraGif,
        shape: 'camera',
        distractors: ['glasses', 'home', 'ship', 'key', 'hammer', 'plane', 'bell'],
    },
    {
        id: 'test-22-clip-carrot',
        index: 22,
        mediaUrl: clipCarrotGif,
        shape: 'carrot',
        distractors: ['apple', 'tree_pine', 'fish', 'hammer', 'bell', 'star', 'key'],
    },
    {
        id: 'test-23-clip-glasses',
        index: 23,
        mediaUrl: clipGlassesGif,
        shape: 'glasses',
        distractors: ['camera', 'key', 'crown', 'star', 'hammer', 'bell', 'heart'],
    },
    {
        id: 'test-24-clip-hammer',
        index: 24,
        mediaUrl: clipHammerGif,
        shape: 'hammer',
        distractors: ['key', 'carrot', 'camera', 'ship', 'glasses', 'bell', 'plane'],
    },
    {
        id: 'test-25-clip-heart',
        index: 25,
        mediaUrl: clipHeartGif,
        shape: 'heart',
        distractors: ['apple', 'star', 'bell', 'crown', 'fish', 'key', 'home'],
    },
    {
        id: 'test-26-clip-ship',
        index: 26,
        mediaUrl: clipShipGif,
        shape: 'ship',
        distractors: ['fish', 'plane', 'home', 'camera', 'star', 'hammer', 'key'],
    },
];

export const DYNAMIC_SHAPE_CHALLENGES: ChallengeDefinition[] = DYNAMIC_CLIP_SPECS.map((spec) => ({
    id: spec.id,
    category: 'DynamicShape',
    title: `Verificare vizuală ${spec.index} / 26`,
    prompt:
        'Privește animația timp de 3 secunde fără să fixezi un singur punct. Ce formă sau obiect pare să se contureze din zgomot?',
    fixationSeconds: 3,
    mediaUrl: spec.mediaUrl,
    minWidth: 420,
    minHeight: 420,
    inputType: 'shape_choice',
    options: buildShapeOptions(spec.shape, spec.distractors, 10),
    expectedConfig: { expectedShape: spec.shape },
}));

TEST_DEFINITIONS.push(...DYNAMIC_SHAPE_CHALLENGES);