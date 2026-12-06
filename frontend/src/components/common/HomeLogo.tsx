import { getCopy, Language } from '../../i18n';

interface HomeLogoProps {
    as?: 'h1' | 'div';
    language: Language;
    onClick: () => void;
}

export function HomeLogo({ as: Element = 'h1', language, onClick }: HomeLogoProps) {
    return (
        <Element>
            <button type="button" className="brand-home" onClick={onClick} aria-label={getCopy(language).homeLogoLabel}>
                Illusion CAPTCHA
                <span className="brand-sparkle" aria-hidden="true">✦</span>
            </button>
        </Element>
    );
}
