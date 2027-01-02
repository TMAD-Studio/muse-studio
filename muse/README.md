# Muse Studio

Muse Studio builds Blender characters stage by stage. Local Muse is the default and can work offline.

**Start it** with the "Muse Studio" shortcut (or `python app.py` in this folder).

## Choose an AI provider

Open **Settings and rules → AI provider**, choose a provider and save. Finish or stop active work first. The setting applies to all characters from the next job, including chat, modelling, second looks and automatic jobs.

- **Local Muse** uses the saved Ollama model. Switching providers preserves this choice.
- **Codex** and **Claude** use their installed command-line clients and default models. Use **Sign in** if needed. The client may require a separate login from its desktop app. Each step returns a complete answer or a Muse action. Muse runs actions through its usual rules and approval controls.

Online calls may include earlier conversation, character code, automatically selected examples, reference images, renders and tool output. Each step, including reviews, uses your allowance. Choose local Muse for offline work.

Muse requires a personal subscription login for online requests. It omits API keys from the client environment and stops on a failed check or provider error. It never retries with another billing method.

- **Codex** checks the ChatGPT login, remaining limits and credit balance before each request. A positive or unverifiable credit balance blocks the request even when some included usage remains. Keep automatic reload off.
- **Claude** requires a Claude.ai login. Disable usage credits under **Claude Settings → Usage**, then confirm this in Muse settings each time Muse starts. The CLI cannot verify that switch. Keep credits disabled and restart Muse if you change accounts.

These checks cannot control provider-side billing changes during a request. Muse does not change your account settings.

## How a character is made
1. **New character**: a name, a description and, if you have one, a drawing.
2. Muse works through nine stages: brief, body, face, hair, features (what is not human: scales, fur, horns, tails, wings; and what is inside: bones, organs, fluids; skipped if there is none), outfit, details, poses, motion (a film with swinging hair, cloth and body). It writes a small script, Blender builds it, and Muse looks at each picture large, takes close pictures of doubtful spots, and mends faults.
   Before a stage is ready, Muse looks at it a second time with fresh eyes and a strict list, and mends what it finds. This happens up to three times (Settings: Second looks per stage).
3. After each stage it stops for you. Approve it, or write what should change. Questions are fine too.
4. When all are approved, "Make the finished files and film" gives a `.blend` with skeleton, an `.fbx` and an `.mp4`.

A stage takes from half an hour to several hours: the second looks take time. Keep the computer awake (the app asks Windows not to sleep while it works).

## Three styles
Characters are **realistic** unless the idea asks for something else.
- **Realistic**: painted skin, eyes with depth, hair from thin strips, cloth that hangs and folds.
- **Anime**: the look of current anime games. A sculpted body with a drawn head, light in clear steps, thin ink lines. Words like anime, manga or gacha in the idea choose it.
- **Cartoon**: simple smooth shapes with drawn lines.

The brief says which it is, under "Style"; change it there or write it to Muse.

## Good to know
- **Posing a cape**: in Blender the skeleton has two extra bones, `cape.L` and `cape.R`. Turn them to swing the cape open when you move an arm. The stage **motion** adds more bones, for the swing of hair, tails, cape, skirt, bust and seat; its film is stored in the Blender file and the FBX as ordinary keyframes. When you pose her yourself, those bones stay as they are: the swing is worked out for the written movement, not live.
- **Open in Blender** (under Pictures) opens the newest build in the normal Blender, with skeleton, to look at or to change. Save your own changes under another name: the next build replaces `NAME-now.blend`.
- **Go on by itself** approves every stage for you and ends with the finished files. If something breaks off, it goes on from the files by itself. Better to look yourself: Muse still overlooks faults, even with second looks.
- **Click an approved stage** to go back to it, then write what should change. After a new body, the approved face and hair stay, and Muse fits its old clothes to the new body. Everything from before is also kept in the `old` folder.
- **Every prompt** Muse gets is written word for word to `log.jsonl` in the character's folder, with its answers. `old/builds` holds the scripts of each build.
- **Click a picture**, then "Write about this picture", to show Muse what you mean.
- **Messages during work** are read at the next step. Until then they say "Not read yet", and **Take back** removes the newest one and puts its text back into the message box. **Stop** keeps everything up to the last finished step.
- **Files**: open the scripts and the brief, change them by hand, then "Build again".
- **Closing the window** during work: the current stage is finished first. Otherwise the app ends about a minute later.

## Videos as examples
**Add video example** (or drop a video on the window) shows Muse a video, for one of two things:
- **Look**: outfit, body, details. Muse sees up to 4 clear moments. Choose a part that shows the thing from several sides.
- **Movement**: animation and physics. Muse sees 12 moments, evenly apart, with their times. Choose 1 to 4 seconds for the swing of hair, cloth or soft parts, up to 8 for a whole move.

"Show what Muse will see" shows exactly those pictures before you attach them. Then write what Muse should take from it. Up to three examples go with one message. Muse writes what it takes from them into the brief, and sees them again when it starts a stage they fit. It sees still pictures, not the video: it can follow poses, order and timing, but it cannot copy a movement exactly. Videos stay in the character's `references/` folder. Online providers can receive the selected frames.

**The folder `video-examples`** (beside `muse`) is for videos Muse should use without being told, for every character: `look` for outfits, bodies, faces, hair and details, `movement` for animation and physics. Name them by what they show; `READ ME.txt` in the folder explains the rest. At the start of a stage Muse gets the one or two that fit best and can ask for others by name.

## Models as examples
**Examples and tags** (left, below the list) shows the folders `model-examples` and `video-examples`. "Add models", or drop a file on the window. Best is BLEND, then FBX with its picture files, then GLB or VRM; OBJ, USDZ, STL and PLY work without a skeleton. A model with several files gets a folder of its own; unpack ZIP and RAR first.
Blender reads each model once, in one to three minutes. Its own scripts stay off. The panel then shows what Muse took: the proportions of the body, and the hair, clothes and other pieces with their materials. Muse sees the four models that fit best and can put their pieces on its character, fitted to the new body and in another colour.
What this does not do: Muse does not write new tools for itself from a model. It learns numbers, sees pictures, and uses pieces. The licence of a model also counts for a character that wears a piece of it.

## Tags
Give a model or video one or more tags in "Examples and tags", for example `boots`. Then write "use the #boots" in a message or in the idea of a new character. After `#` the message box offers your tags; Tab takes the first. Muse gets exactly those examples, with pictures and names of their pieces, also in a later stage if it is meant for one. Muse also reads the tags when it chooses examples by itself.

## Restore points
The tab **Restore** lists the character as it was at each moment, with a picture.
- **By itself:** after each build without errors, at each approval, every 10 minutes of work if something changed, before a message changes a character at rest, and before anything is replaced.
- **By you:** give it a name (or none) and choose "Save a restore point now", also while Muse works. Yours carry a star and are never thinned out.
- **Restore** brings back the whole character: files, approved stages, and the finished files if that point has them. The present state becomes a restore point first, so you can go forward again. If Muse is working on that character, it is stopped; choose "Continue" when you want it to go on from there.
- Finished files are large (about 150 MB). Automatic points keep them only for the newest five; the rest of an older point stays, and "Make the finished files and film" makes them again.
- **I am finished with this character** makes one last complete point. Older points are deleted only if you tick that box. Writing to Muse, or "Open again", opens the character again.
- They are in the character's folder under `saves/`. A copy of the whole folder on another drive protects you if this drive fails.

## Your rules
`rules.py` is empty on purpose; write it before you use this for real. Until then nothing is forbidden: Muse can run any command and its scripts can do anything your Windows account can. Open it under "Settings and rules". `TEXT` is told to Muse, `check` is enforced before each action. "Ask me before: Builds and commands" shows you every build and command first.
One gap to know: `check` sees the text of a script when it is written, not what the script does when Blender runs it.

## Without internet
Needed once, then never again: Blender, Python with the packages of `requirements.txt`, Ollama with the Muse model, and Chrome for the window. If Ollama is not running, it is started; no page, font or model is fetched.

## Without the window
`python muse.py -h` lists the commands; `python muse.py auto NAME` does everything by itself. Only one character is worked on at a time.

| File | What it is |
| --- | --- |
| `app.py`, `app.html` | the window |
| `muse.py` | talks to the model, runs the stages |
| `motion.py` | the movements and the physics: springs, hanging hair and cloth, contacts |
| `build.py` | run by Blender: builds the scripts, skeleton, pictures, film |
| `forms.py` | the sculpted body, hands, head, eyes and mouth |
| `dress.py` | hair, clothes, trims, armour and materials |
| `.cache/` | finished metal shapes, kept to save time; can be deleted |
| `features.py` | scales, fur, feathers, horns, claws, tails, wings, snake and fish bodies, bones for anything else, own poses, finger bones |
| `videos.py` | picks the moments out of a video example |
| `models.py`, `model_read.py`, `pieces.py` | read the example models, and fit their pieces to a body |
| `tags.py` | tags on examples |
| `real.py`, `base/` | the realistic style: body, face, hair and cloth |
| `anime.py` | the anime style: stepped light, ink lines, head and body |
| `saves.py` | restore points |
| `insides.py` | skeleton, muscles, organs, vessels, nerves, fluids with a level, and their pictures |
| `COMMANDS.md` | what Muse is told about these commands, in one section per stage |
| `examples/` | finished work it sees at each stage, to learn from |
| `settings.json`, `rules.py` | yours to change |
| `../characters/` | everything that was made. |

Restore points: `python muse.py points NAME`, `save NAME "title"`, `restore NAME ID`, `forget NAME ID`, `close NAME [--clear]`, `reopen NAME`.
