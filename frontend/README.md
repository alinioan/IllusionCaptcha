# KINETIC OPTICS // LAB 76

Quiz interactiv în română cu cinci iluzii optice. Folosește React, TypeScript, Vite, Tailwind CSS și animații CSS.

## Pornire locală

```bash
npm install
npm run dev
```

Pentru versiunea de producție, rulează `npm run build`, apoi `npm run preview`.

## Structură

- `src/App.tsx` gestionează sesiunea, scorul și seria de răspunsuri corecte.
- `src/data/questions.ts` conține întrebările, explicațiile și reperele de verificare. Pentru imagini proprii, înlocuiește `imageUrl` cu un URL sau cu o cale din `public/` și adaptează traseul SVG `guide` în sistemul de coordonate 640 × 440.
- `src/utils/illusions.ts` generează cele cinci diagrame SVG integrate.
- `src/components/lab/` conține monitorul, telemetria, panoul de răspuns și mascota Lumi.
- `src/styles/lab.css` definește aspectul și animațiile. Preferința de mișcare se păstrează local.
