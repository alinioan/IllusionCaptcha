import { useCallback, useEffect, useState } from 'react';
import fastApiLogo from '../../assets/presentation/fastapi.png';
import reactLogo from '../../assets/presentation/react.png';
import sorceressLogo from '../../assets/presentation/sorceress.png';
import generatedCafeWall from '../../assets/presentation/generated-cafe-wall.png';
import generatedWhite from '../../assets/presentation/generated-white.png';
import cafeWall from '../../assets/cafeWall.png';
import dakinBex from '../../assets/dakinPex.png';
import kineticCamouflage from '../../assets/presentation/kinetic-camouflage.gif';
import { getCopy, Language } from '../../i18n';
import { HomeLogo } from '../common/HomeLogo';
import './PresentationDeck.css';

interface PresentationDeckProps {
    language: Language;
    onStartHumanTest: () => void;
    onStartAiDemo: () => void;
    onBackToStart: () => void;
}

const teamMembers = ['Alexandru Alin', 'Alexandru Maria', 'Alexandru Marius'];

const copyByLanguage = {
    ro: {
        titles: [
            'Illusion CAPTCHA',
            'Descriere',
            'Exemple de iluzii optice',
            'Cum funcționează',
            'Comparație cu un model de limbaj și viziune',
            'Concluzie',
        ],
        subtitle: 'Un CAPTCHA bazat pe iluziile percepției umane.',
        idea: 'Ideea',
        ideaText: 'Creierul interpretează luminozitatea, forma și mișcarea în funcție de context. Un model de IA poate interpreta aceleași imagini diferit.',
        solution: 'Soluția',
        solutionText: 'Generăm variante pentru mai multe tipuri de iluzii. Ipoteza este că diversitatea lor îngreunează antrenarea unui model care să rezolve probe noi.',
        generatedExamples: 'Exemple generate',
        generatedCafeAlt: 'Model de plăci decalate, cu două linii albastre evidențiate',
        generatedWhiteAlt: 'Două bare gri marcate A și B, pe dungi deschise și închise',
        cafeAlt: 'Rânduri decalate de plăci albe și negre',
        cafePrompt: 'Urmărește liniile dintre rânduri. Par paralele?',
        dakinAlt: 'Două modele cu zone gri pe fundaluri diferite',
        dakinPrompt: 'Compară zonele gri. Par la fel de luminoase?',
        kineticAlt: 'Model animat de puncte în care se poate distinge o siluetă în mișcare',
        kineticPrompt: 'Ce obiect se mișcă printre pixeli?',
        pipeline: [
            { title: 'Sorceress + randomizare', description: 'Variază parametrii vizuali pentru fiecare tip de iluzie.' },
            { title: 'Iluzii optice', description: 'Salvează variantele generate ca imagini PNG și animații GIF.' },
            { title: 'Server FastAPI', description: 'Alege probele și evaluează răspunsurile.' },
            { title: 'Frontend React', description: 'Afișează probele și trimite răspunsurile.' },
        ],
        simulation: 'Rata de trecere a testului într-o simulare',
        benchmark: 'Rezultate pe categorii selectate',
        source: 'Sursă: captcha_results.csv · 10 categorii',
        finding: 'Gemma 3 4B a trecut aproximativ un sfert dintre probe. Performanța a variat mult de la o iluzie la alta.',
        nextSteps: 'Dezvoltare ulterioară',
        nextStepsText: 'Putem extinde prototipul prin algoritmi de generare procedurală mai sofisticați și noi tipuri de iluzii optice.',
        simulatedDemo: 'Urmărește simularea cu IA',
        navigation: 'Navigare în prezentare',
    },
    en: {
        titles: [
            'Illusion CAPTCHA',
            'Project overview',
            'Optical illusion examples',
            'How it works',
            'Comparison with a vision-language model',
            'Conclusion',
        ],
        subtitle: 'A CAPTCHA based on illusions in human perception.',
        idea: 'The idea',
        ideaText: 'The brain interprets brightness, shape, and motion in context. An AI model may interpret the same images differently.',
        solution: 'The solution',
        solutionText: 'We generate variations across several types of illusions. Our hypothesis is that this variety makes it harder to train a model that can solve new challenges.',
        generatedExamples: 'Generated examples',
        generatedCafeAlt: 'Staggered tile pattern with two highlighted blue lines',
        generatedWhiteAlt: 'Two gray bars marked A and B against light and dark stripes',
        cafeAlt: 'Staggered rows of black and white tiles',
        cafePrompt: 'Follow the lines between the rows. Do they look parallel?',
        dakinAlt: 'Two patterns with gray regions on different backgrounds',
        dakinPrompt: 'Compare the gray regions. Do they look equally bright?',
        kineticAlt: 'Animated dot pattern that can reveal a moving silhouette',
        kineticPrompt: 'What object is moving among the pixels?',
        pipeline: [
            { title: 'Sorceress + randomization', description: 'Varies the visual parameters for each type of illusion.' },
            { title: 'Optical illusions', description: 'Saves generated variants as PNG images and GIF animations.' },
            { title: 'FastAPI server', description: 'Selects challenges and scores answers.' },
            { title: 'React frontend', description: 'Displays challenges and submits answers.' },
        ],
        simulation: 'Test pass rate estimated with',
        benchmark: 'Results for selected categories',
        source: 'Source: captcha_results.csv · 10 categories',
        finding: 'Gemma 3 4B passed about a quarter of the challenges. Performance varied widely across illusions.',
        nextSteps: 'Future development',
        nextStepsText: 'We can extend the prototype with more sophisticated procedural generation algorithms and new kinds of optical illusions.',
        simulatedDemo: 'Watch the AI simulation',
        navigation: 'Presentation navigation',
    },
};

// Results shown in the revised presentation.
const benchmark = {
    simulatedPassRate: 1.10,
    categories: [
        { name: 'Footsteps', passed: 20, total: 20 },
        { name: 'Grid2', passed: 20, total: 20 },
        { name: 'Kinetic Camouflage', passed: 4, total: 20 },
        { name: 'Whiteill', passed: 0, total: 20 },
    ],
};

const pipelineImages = [sorceressLogo, generatedWhite, fastApiLogo, reactLogo];

export function PresentationDeck({
    language,
    onStartHumanTest,
    onStartAiDemo,
    onBackToStart,
}: PresentationDeckProps) {
    const [slide, setSlide] = useState(0);
    const copy = getCopy(language);
    const content = copyByLanguage[language];
    const lastSlide = content.titles.length - 1;

    const changeSlide = useCallback((offset: number) => {
        setSlide((current) => Math.max(0, Math.min(lastSlide, current + offset)));
    }, [lastSlide]);

    useEffect(() => {
        const handleKeyDown = (event: KeyboardEvent) => {
            if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
            if (event.target instanceof HTMLElement &&
                (event.target.matches('input, textarea, select') || event.target.isContentEditable)) return;

            if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
                event.preventDefault();
                changeSlide(event.key === 'ArrowRight' ? 1 : -1);
            }
        };

        window.addEventListener('keydown', handleKeyDown);
        return () => window.removeEventListener('keydown', handleKeyDown);
    }, [changeSlide]);

    useEffect(() => {
        window.scrollTo({ top: 0 });
    }, [slide]);

    const examples = [
        { name: 'Café Wall', image: cafeWall, alt: content.cafeAlt, prompt: content.cafePrompt },
        { name: 'Dakin–Bex', image: dakinBex, alt: content.dakinAlt, prompt: content.dakinPrompt },
        { name: 'Kinetic Camouflage', image: kineticCamouflage, alt: content.kineticAlt, prompt: content.kineticPrompt },
    ];

    const heading = <h1 id="presentation-heading" className="deck-title">{content.titles[slide]}</h1>;

    return (
        <main className="presentation-deck">
            <section key={slide} className={`deck-slide deck-slide-${slide}`} aria-labelledby="presentation-heading">
                {slide === 0 && (
                    <div className="deck-split deck-cover">
                        <div>
                            {heading}
                            <p className="deck-lead">{content.subtitle}</p>
                            <ul className="deck-authors">
                                {teamMembers.map((member) => <li key={member}>{member}</li>)}
                            </ul>
                        </div>
                        <div className="deck-cover-logo">
                            <div>
                                <HomeLogo as="div" language={language} onClick={onBackToStart} />
                            </div>
                        </div>
                    </div>
                )}

                {slide === 1 && (
                    <>
                        {heading}
                        <div className="deck-split">
                            <div className="deck-notes">
                                <div>
                                    <h2>{content.idea}</h2>
                                    <p>{content.ideaText}</p>
                                </div>
                                <div>
                                    <h2>{content.solution}</h2>
                                    <p>{content.solutionText}</p>
                                </div>
                            </div>
                            <figure className="deck-generated">
                                <div className="deck-generated-images">
                                    <img src={generatedCafeWall} alt={content.generatedCafeAlt} />
                                    <img src={generatedWhite} alt={content.generatedWhiteAlt} />
                                </div>
                                <figcaption>{content.generatedExamples}</figcaption>
                            </figure>
                        </div>
                    </>
                )}

                {slide === 2 && (
                    <>
                        {heading}
                        <div className="deck-gallery">
                            {examples.map(({ name, image, alt, prompt }) => (
                                <figure key={name}>
                                    <img src={image} alt={alt} />
                                    <figcaption>
                                        <h2>{name}</h2>
                                        <p>{prompt}</p>
                                    </figcaption>
                                </figure>
                            ))}
                        </div>
                    </>
                )}

                {slide === 3 && (
                    <>
                        {heading}
                        <ol className="deck-pipeline">
                            {content.pipeline.map(({ title, description }, index) => (
                                <li key={title}>
                                    {index > 0 && <span className="deck-pipeline-arrow" aria-hidden="true">→</span>}
                                    <img src={pipelineImages[index]} alt="" />
                                    <h2>{title}</h2>
                                    <p>{description}</p>
                                </li>
                            ))}
                        </ol>
                    </>
                )}

                {slide === 4 && (
                    <>
                        {heading}
                        <div className="deck-split deck-benchmark">
                            <div className="deck-score">
                                <h2>Gemma 3 4B</h2>
                                <p className="deck-score-value">
                                    {benchmark.simulatedPassRate.toFixed(2)}%
                                </p>
                                <p>
                                    {content.simulation} <strong>Monte Carlo</strong>
                                </p>
                            </div>
                            <div className="deck-chart">
                                <h2>{content.benchmark}</h2>
                                <ul>
                                    {benchmark.categories.map(({ name, passed, total }) => (
                                        <li key={name}>
                                            <div><span>{name}</span><strong>{passed} / {total}</strong></div>
                                            <div className="deck-chart-track" aria-hidden="true">
                                                <span style={{ width: `${100 * passed / total}%` }} />
                                            </div>
                                        </li>
                                    ))}
                                </ul>
                                <p className="deck-source">{content.source}</p>
                            </div>
                        </div>
                    </>
                )}

                {slide === lastSlide && (
                    <div className="deck-conclusion">
                        {heading}
                        <p className="deck-lead">{content.finding}</p>
                        <div className="deck-notes">
                            <div>
                                <h2>{content.nextSteps}</h2>
                                <p>{content.nextStepsText}</p>
                            </div>
                        </div>
                        <div className="deck-actions">
                            <button type="button" className="new-session-button" onClick={onStartHumanTest}>
                                {copy.startHumanTest}
                            </button>
                            <button type="button" className="new-session-button" onClick={onStartAiDemo}>
                                {content.simulatedDemo}
                            </button>
                        </div>
                    </div>
                )}
            </section>

            <nav className="deck-navigation" aria-label={content.navigation}>
                <button type="button" className="new-session-button" onClick={onBackToStart}>
                    {copy.back}
                </button>
                <div className="deck-navigation-controls">
                    <span className="deck-slide-count" aria-live="polite">
                        {slide + 1} / {lastSlide + 1}
                        <span className="sr-only"> {content.titles[slide]}</span>
                    </span>
                    <button
                        type="button"
                        className="new-session-button"
                        onClick={() => changeSlide(-1)}
                        disabled={slide === 0}
                        aria-label={copy.previousSlide}
                    >
                        ←
                    </button>
                    <button
                        type="button"
                        className="new-session-button"
                        onClick={() => changeSlide(1)}
                        disabled={slide === lastSlide}
                        aria-label={copy.nextSlide}
                    >
                        →
                    </button>
                </div>
            </nav>
        </main>
    );
}
