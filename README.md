# Illusion CAPTCHA

**Can what you see become a way to prove you're human?**

Two gray patches can have identical pixel values and still look like different shades. A static pattern can seem to move. Illusion CAPTCHA turns these quirks of human vision into a playable verification challenge. The browser asks what you perceive, and the server scores your answers across a series of illusions.

<p align="center">
  <img src="sorceress_gallery/cafeWall.png" width="420" alt="Café Wall illusion showing staggered rows of tiles separated by horizontal mortar lines.">
</p>

*Café Wall illusion. Follow the horizontal lines between the tiles. Do they look parallel?*

## Try the demo

Open the app and answer each prompt based on your first visual impression. A session starts with **five distinct categories** from the generated catalog. If your accuracy is **66% or lower**, you get one more challenge at a time. You pass once your overall accuracy is **above 66%**. If it is still 66% or lower after **12 challenges**, verification fails.

| What you'll do | Illusions you might see |
| --- | --- |
| Compare apparent brightness | Equal-gray patches look different against different surrounds in Dakin–Bex and White's illusion. A Cornsweet edge can make two sides look unequally bright. |
| Look for apparent motion | The expanding-hole and Enigma patterns can seem to move while standing still. In Footsteps, a striped background can make smoothly moving bars appear to slow down and speed up. |
| Follow edges, color, and shapes | Judge where two parallel lines seem closest, pick a palette after viewing a color-adaptation animation, or spot a silhouette moving through a stippled field. |

## How it works

1. **Generate the challenges.** A seeded Python pipeline renders ten categories as PNGs and looping GIFs. It uses Sorceress for base stimuli and builds comparison panels with matched controls. For example, the Footsteps panels share the same bar trajectories and timing while their backgrounds vary.
2. **Serve a session.** FastAPI samples pregenerated challenges and sends the React client the media, prompt, and input configuration. The answer rules and renderer metadata stay in a private catalog on the server.
3. **Score on the server.** The server enforces the deadline for each challenge and returns a final verdict after the session. A passing session receives a verification token.

## Run locally

Use **Python 3.11** and **Node.js 22.12 or newer**. From the repository root, set up the Python environment, generate the catalog, and start the API.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt -r backend/illusion_generation/requirements.txt
(cd backend/illusion_generation && python generate_assets.py --fail-on-missing-sources)
python -m uvicorn backend.server:app --port 8000
```

In a second terminal at the repository root, start the frontend.

```bash
cd frontend
npm ci
npm run dev
```

Open [the demo](http://localhost:5173) or explore the [interactive API docs](http://localhost:8000/docs). The frontend defaults to `http://localhost:8000` for the API. Set `VITE_API_BASE_URL` before starting Vite if your API runs elsewhere.

## What the prototype can establish

The demo shows that we can generate controlled visual stimuli and score responses in a browser-based session. The research question is whether those responses reliably distinguish people from automated solvers, including vision-language models. Measuring that requires human and model benchmarks. An accessible alternative and stronger replay protection are also needed before using this as a production gate.

## Explore the project

| Component | Where to look |
| --- | --- |
| Bilingual React and TypeScript interface | [`frontend/src/`](frontend/src/) |
| FastAPI sessions, asset serving, and scoring | [Backend guide](backend/README.md) |
| Seeded Python rendering pipeline and source images | [`backend/illusion_generation/`](backend/illusion_generation/) |
| Per-illusion design and evaluation rules | [Technical specification](.dev/perceptual_illusion_captcha_specification.md) |

After generating the catalog, run the backend tests from the repository root with `python -m unittest discover -s backend/tests`. To compile and bundle the frontend, run `npm run build` from `frontend/`.
