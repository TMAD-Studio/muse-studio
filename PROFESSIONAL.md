# Muse Studio professional workflow

Open **Start Muse Studio.cmd**. If an earlier version is running, let its job finish and close all its windows first. The previous server may take a minute to exit.

## Start a project

Under **Settings and rules → Character production**, select Professional, Compact, All targets and the desired wardrobe. Standard is the default. The selected AI still uses the normal chat, rules and approvals. Local Muse is the offline choice. Online providers can receive pictures selected from examples as well as your character.

New projects remember mode, topology, reuse and wardrobe. The checkbox for an existing project saves a restore point and changes its production profile. Existing scripts stay as written. Revisit the body stage to change topology or the outfit stage to introduce layers. Changing to Standard may require replacing Professional-only part commands. Hardware and export target settings apply across projects.

- **Style-specific base** uses the existing body and face builders. Anime prioritizes Hysilens-like painted gradients, silhouette and ornament. Regular or realistic prioritizes Irelia, Akali and Artoria-like material contrast, tailoring and hair detail. These are design goals. Use your own brief and references for the character's identity.
- **Original** asks the provider for the procedural figure topology. This has the procedural face and body limitations of that builder. Use sculpt for local contour changes. It does not perform automatic production retopology.
- **Compact** uses two Blender build threads, a 2048 pixel reference cache limit and a 2048 pixel professional bake. Balanced uses four threads and up to 4096 pixel references. Studio uses automatic threads and up to 8192 pixel references with 4096 pixel bakes. Import and simulation memory depend on the source mesh. Run one large job at a time.

## Example library

Use **Examples and tags → Add models, ZIP or RAR** while idle. ZIP, RAR and nested packs are unpacked into a separate library folder. RAR needs a compatible tar executable. Encrypted, split or unsupported collections may require manual extraction. The limits are 10,000 members, three nested levels and 24 GiB of extracted data. Provide free space for both the uploaded archive and extracted files. Add-ons and executable scripts are excluded from the imported assets.

The first item in sources.json selects the preview model. Move another listed path to the top while idle to use a different version. Keep the original download. DDS packs with diffuse or face maps but no standalone mesh provide a style sheet only. A buffer pack needs a rigged model export for fitting.

**Style only** uses visual information and measurements. **Fit selected parts** enables piece() and its simplified weight mapping. **Preserve original** offers a copy button on the model card. It creates an editable copy under source-projects with the original supported assets, including any native Blender rig and morph data. This is separate from automatic fitting. External dependencies and add-ons may still be needed. Check asset permissions before sharing derivative work.

## Outfit layers and animation

For an explicitly adult fictional character select **Adult fictional · three versions** before generating the outfit. Build the inner garment in 40_outfit.py, call outer_layer() on its own line, then construct the outer outfit. Put matching inner detailing before the same marker in 50_details.py. Without that marker the details file is treated as outer clothing. The base excludes both files. Keep shared hair, features and anatomy in earlier files. Exposed variants use illustrated game shading. Changes in clothing can add or remove secondary accessory bones.

Example structure for procedural clothing

    shirt('Jersey','315672')
    trousers('Leggings','23334a')
    outer_layer()
    belt('Belt','8b5934',z='belly+.02',height=.12,buckle=None)

Professional mode adds smooth local sculpting, painted gradients, tapered hair locks, raised seams, patterned UV textures, facial shapes and timed facial_track commands. Motion uses spring and swing controls, with automatic defaults for supported regions. In the Blender master, raise the IK constraint influence on a forearm or shin to use its target. It starts at zero to preserve the authored motion.

## Check the result

Review in Blender before approving. Check front, profile, rear, facial movement, arm raise, sitting and walking. The master retains its weights. The game path normalizes up to four influences per vertex on an export copy. For All or Game, look for GLB beside the FBX. Each professional FBX has an audit.json report with readback measurements. Heavy meshes can produce a reduced .lod.fbx candidate. The reducer favors keeping facial geometry intact.

Review the audit and inspect the exported model in the intended runtime. The editable Blender master retains its controls. Only the master gets an automatic film.

## Settings for Ollama, Codex and Claude

The provider builds the character with Muse. The Ollama builder dropdown chooses the local language model. The other two providers still use their signed-in subscription clients. Settings for local generation are shared across providers. A new job reads the settings when it starts.

- CPU uses system RAM for local inference and Cycles baking. Automatic prefers CPU for image generation below 4 GiB free VRAM or reconstruction below 10 GiB. GPU attempts CUDA inference. Forced GPU reconstruction refuses cards below 8 GiB. Ollama manages its own offload. Cycles checks available compute backends and reports a CPU fallback. Eevee previews still require graphics hardware.
- For this 2 GB laptop start with CPU, Compact, and Muse builder only. A reference checkpoint is optional. A supplied drawing takes priority. Otherwise SDXL generates a design reference before the brief. Use an Illustrious-compatible checkpoint for the optional LoRA and start at a low strength. Keep the same seed to compare designs.
- Hunyuan3D 2.1 needs a drawing or generated reference. A single centered figure with a transparent background works best. It saves an unrigged mesh in `references/shape.glb` and orthographic views in `references/shape.png`. Enable picture input to let the builder use those views. It builds the rigged character separately. Reference pictures may be sent to the selected online provider. Check `reference-generation.log` and `shape-generation.log` in the character folder if generation stops.
- In Professional mode choose adaptive joint deformation for volume preservation and bend-driven elbow and knee corrections in Blender. These drivers do not run in game engines. Stable reduces motion and settling time, Lively increases them. Rigged secondary motion needs appropriate hair, skirt or cape geometry and a motion stage.
- Balanced and Dense remesh eligible objects with QuadriFlow on an FBX readback copy. The separate `.retopo.blend` is for inspection. Facial shape keys, small objects, shared meshes, and multi-material boundaries are protected. Inspect weights, seams and collisions before using any candidate. Bend deltas are interpolated on the new surface. The master and primary exports retain original topology. The optional game LOD can resample facial shapes when protected geometry alone exceeds budget. Check the audit and test those expressions.

## Live tracking

1. Export a Professional character with All or VTubing. Import the resulting VRM 0.x into Warudo or VNyan. Use a VMC receiver on the same computer. Match its UDP port with Muse, initially 39540. Enable expressions and head rotation. Disable external bone translation if the host applies the zero head position.
2. In Muse Settings select the destination and camera index. Click Start camera. Closing Settings leaves tracking active. Click Stop camera to release the camera. Stop and start again after changing ports. Frames stay in the tracker process. Data goes to loopback only. Check `.runtime/tracking.log` if it exits.
3. For VRChat use native face OSC instead, normally port 9000. Enable OSC in VRChat. The avatar needs Face Tracking enabled with Use All Tracking Keys, the face renderer assigned and blendshapes mapped. Review Auto-Fill and manually adjust any unmatched channels. Unavailable tracker channels remain zero. See [VRChat setup](https://creators.vrchat.com/avatars/face-tracking/) and the [OSC format](https://creators.vrchat.com/avatars/face-tracking/osc/).

## VRChat project

Export with All or VRChat. In a Unity VRChat Avatars SDK project, copy the FBX and one copy of `Editor/MuseAvatar.cs` under Assets. Select the FBX and use Tools → Muse → Create VRChat avatar from selected FBX. This changes the FBX importer to Humanoid and creates a new prefab with descriptor, viewpoint, supported visemes and PhysBones on hanging chains. Inspect the T-pose, scale, materials, visemes, clipping, collision settings, performance rank and SDK validation. The editor helper attempts native tracking setup for compatible SDKs. Review the resulting mappings and follow the manual steps above for missing channels. Test locally before uploading. Muse does not publish avatars.

## Local dependencies

On a new Windows x64 computer install uv and run `& '.\Install local generation.ps1'` in PowerShell from Muse Studio. Add `-Cuda` on a compatible NVIDIA system. Supply the model library separately. The installer does not install Blender, Unity, VRChat, Warudo or VNyan.

The ignored `.runtime` folder contains machine-local Python environments for ComfyUI, Hunyuan and MediaPipe, an optional CUDA package overlay, the face landmarker task and Blender VRM add-on. Recreate environments on another machine. Set `MUSE_MODEL_LIBRARY` to the root containing Runtimes, Civitai and Hunyuan3D-2.1 if it is outside the normal download folders. To use alternate installations set `MUSE_COMFY_PYTHON` or `MUSE_SHAPE_PYTHON` to a Python executable. Use only trusted local runtimes and model configurations. The library is never modified by a generation job.

## Offline checks

Use PowerShell in the Muse Studio folder while idle. Run one check at a time to keep RAM usage down. These checks use temporary files.

- `python -B tests/settings_smoke.py` checks provider settings without calling the providers.
- `python -B tests/production_smoke.py` exports all three synthetic variants. Add `--figure` to exercise the clothed procedural figure, fingers, secondary motion, facial mappings and game reduction.
- `.runtime/tracking/Scripts/python.exe -B tests/tracking_smoke.py` tests a blank frame and local packets without using the webcam.
- `.runtime/comfy/Scripts/python.exe -B tests/reference_smoke.py` samples a small image with NoobAI and a Chin LoRA.
- `.runtime/shape/Scripts/python.exe -B tests/shape_smoke.py` reconstructs a shaded shape with Hunyuan3D. This uses six sampling steps at reduced resolution. Production uses 40 steps and higher resolution.
