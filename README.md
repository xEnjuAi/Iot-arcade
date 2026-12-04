# CV Arcade

Five mini-games and three interactives controlled with your hands, face and QR cards.
Built with Python + OpenCV + MediaPipe.

## Run it
```
pip install -r requirements.txt
python main.py
```
* First run with newer MediaPipe downloads two small model files into `models/`
  (internet needed once). Older MediaPipe needs nothing.
* `python main.py --make-qr` only creates the QR cards and exits.
* Mouse always works too. Pinch (thumb + index finger) = click / hold.
* Menu keys: `1`-`9` open an activity, `Esc` goes back. Top-right buttons: theme
  (Midnight Blue / Muted Yellow), settings, fullscreen, exit.

## What is inside
| # | Activity | How it works |
|---|----------|--------------|
| 1 | QR Quiz | Show a QR card -> question appears -> type the answer |
| 2 | Scan the Answer | Question stays 10+ s -> hold up the A/B/C/D card |
| 3 | Fruit Slice | 60 s, swipe your index finger, bombs end the game, gets harder |
| 4 | Whack-a-Mole | Pinch over a mole. Your own pictures: `assets/moles/` |
| 5 | React Reaction | Copy a face / hand pose in ~2 s |
| 6 | Solar System | Spread two hands to expand orbits, pinch a planet to ZOOM in (spinning textured planets, moons, Prev/Next) |
| 7 | The Face | Expressions -> meme pictures (`assets/memes/`), incl. "Erm, actually" (raise one finger beside your face) |
| 8 | Periodic Table | Click to zoom, View Atom, Experiment (build atoms) |
| 9 | Sandevistan | A window on the camera: pinch the top-right and bottom-left corners to place it (it stays put when you let go). Move fast inside it and you leave Edgerunners-style colour trails |

The camera / hand tracker runs on the menu (turn off in Settings -> "Hand control on menu").
The QR scanner only starts inside the QR games and the face tracker only inside
React Reaction and The Face.

## Pinch tips
* The ring around the cursor shrinks as your fingers close; when it turns solid you are pinching.
* Pinch detection copes with tilted/rotated hands and short tracking drop-outs. If it is still too
  strict or too loose for someone: Settings -> "Pinch sensitivity" (higher = easier).
* Sandevistan: pinch a corner handle with each hand (or one hand after the other), or pinch inside the
  window to move all of it. Trail copies, spacing, strength, glitch, colours: Settings.

## Changing things
* **In the app:** menu -> gear icon (times, number of questions, speed, grid size ...).
* **In a file:** `config.py` - every value is labelled. `settings.json` (created by the app) overrides it.
* **QR questions:** edit `QR Quiz Questionnaires/questions.json` (typed answers) and
  `scan_the_answer.json` (multiple choice), then press **Make QR cards** inside the game and
  print `qr_cards/` and `answer_cards/` (or show them on a phone).
* **Memes:** replace the placeholder pictures in `assets/memes/` (keep the file names:
  happy, sad, angry, mogging, uwu, shocked, thinker, noface, neutral, sus).
* **Moles:** drop PNG/JPG files in `assets/moles/`.
* **Scores:** `leaderboards.json` (clear a board from the Leaderboards page).

## Tips for the exhibit
* Good front light on the player's face; stand 0.5-1 m from the camera.
* Expressions are measured against a calm face - the game asks players to relax for a second first
  ("Recalibrate" button in The Face). If an expression is too hard/easy to trigger,
  tune the `expression` section in `config.py`.
* Using a phone camera: set `camera_source` to your IP-webcam stream address in `config.py`.
