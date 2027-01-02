# Commands for part files

Space: the figure is 10 units tall, soles at z=0, crown at z=10, z is up. She faces -y. Her left is +x.
Part files are Python with these commands ready; use them first, they bring shading, folds and fit. What none of them can make you may model freely with real Blender Python and hand over with adopt(): see the end of the section Basic shapes, or: import bpy; build an object; adopt(obj, "Name", "8a5a34", mat="leather", bone="hips"). Colours are six hex digits: "c03040". Every piece needs its own name.
**Heights** are numbers or body places with a step: "waist", "knee+.3", "chin-.1". Places from the top: crown hairline brow eye ear nose mouth chin neck shoulder chest waist belly hip crotch thigh knee calf shin ankle floor, and on the arm elbow wrist. A step of .1 is a finger's width, 1.0 is about a head. The arms hang: wrist is as low as crotch.
**Angles** go round the body: 0 front, 90 her left, 180 back, -90 her right. On an Arm or Leg: 0 front, 90 outside, 180 back, -90 inside; both sides are made at once.
**on=** is "Torso", "Arm", "Leg" or "Neck". It always means the outermost layer made so far, so write garments from the skin outwards.
An **edge** (top, bottom) may be one height or a shape: [(0,"knee+.3"), (90,"knee"), (180,"knee-.1")] is a point in front that drops to the back.
Materials: cloth, silk (soft gloss), leather (gloss), suede (matt), fur, silver, gold. Metals: "silver" "gold" "steel" "bronze" "copper" "black". trim= is a metal name for a raised metal edge, or a hex colour for piping.
The values in the examples are examples. Choose your own from the brief.

<!-- body -->
## Body
```python
# The whole sculpted figure. Values are half widths. Usual woman: as here. Usual man: shoulder=1.0, chest=.66, bust=0, waist=.60, hip=.78, arm=.19, leg=.42, neck=1.45, head=1.0, seat=.6
figure(skin="f6d3b8", shoulder=.79, chest=.52, bust=1.0, waist=.47, hip=.80, arm=.165, leg=.42, head=1.05, legs=5.45, heel=0, neck=1.0, seat=1.0)
```
Limits: shoulder .6-1.2, chest .4-.95, bust 0-2.6 (.8 small, 1.2 full, 1.6 large, 2.3 very large), seat 0-2.2 (depth behind: 1.0 usual, 1.4 full, 1.9 very full), waist .32-.9, hip .5-1.05, arm .10-.28, leg .24-.55, head .85-1.35 (bigger = cuter), legs 4.6-6, neck .7-1.8. Slim: arm .145, leg .39. Fuller: arm .19, leg .44. Waist to hip: .6 is usual, .5 a clear hourglass (waist .455, hip .91, leg .47 so that the thighs go with the hips), below that it looks pinched. heel: 0 flat shoes, .45 high heels (the boots then get heels by themselves).

<!-- face -->
## Face
```python
eyes("4a78c8", size=1.0, height=1.0, lid=.05, tilt=.1, brow="5a4632", brow_tilt=0, brow_height=0, brow_thick=1.0)
mouth(smile=.2, width=1.0, lips="d88a86")          # lips: soft tint, leave it out for none. open_: 0 to 1
ears("human", skin="f6d3b8")                       # only if the hair leaves them free. Also "elf"
```
size .7-1.4. height: 1.3 round and young, .8 narrow. lid: 0 awake, .15 calm, .4 sleepy. tilt: outer corners up (+) or down (-), -1 to 1. brow_tilt: + stern, - sad. brow_thick 1.6 for a man. smile -1 to 1. Leave out what the brief does not ask for.
Marks: paint("Scar", [(x,z), ...], "c07060", on="Head", side="front") with the points of its edge.

<!-- hair -->
## Hair
hair_cap first: it combs the hair from a parting over the skull. Then rows of large locks that fan out from the parting and split at the tips. Different lengths, tips that bend in, streaks, shine, strand lines and single loose hairs are made by the commands. Locks beside the face pass outside the eyes by themselves.
```python
hair_cap("8a5a3a", part=25, volume=1.0, front="hairline", side="ear", back="mouth")   # part: where the parting is, 0 middle, 25 her left, -25 her right. side, back: where the cap ends
fringe("Fringe", style="swept_right", length="brow")                                    # straight, swept_left, swept_right, parted, side_long. A parting on her left sweeps to the right
locks("Side left", 6, 48, 105, tip=("chin","chin-.1"), width=.22)                       # 6 locks from angle 48 to 105. tip: one height, or (first, last)
locks("Side right", 6, -48, -105, tip=("chin","chin-.1"), width=.22)
locks("Back", 13, 105, 255, tip="chin-.05", width=.30, ends="blunt")          # past 180 goes on to her right side: 255 is the same as -105
# vary: how uneven the lengths are, .10 usual, .2 shaggy. ends: pointed (usual, liveliest), blunt (a clean cut), wild
# Long hair: tip="waist", width=.34, wave=.2. Short: tip="ear", width=.16. curl: tips out (+.1) or in (-.05)
tail("Pony tail", angle=180, height="hairline", length=3.0, width=.55, wave=.12, tie="gold", tip_color=None)
tail("Twin tail", angle=125, height="hairline", length=4.0, width=.65, mirror=True)     # mirror=True: one on each side
ears("cat")                                                                              # cat or wolf ears on top, in the hair colour
```
The rows must meet: the fringe reaches about 50 degrees to each side, so the sides start at 48 and end where the back starts. Never put a row of locks() between -48 and 48: it falls across eyes and cheeks. Only fringe() belongs there, and length="brow" keeps the eyes free; "eye" covers them. The side rows already frame the face. No bare skin between them. With tails use hair_cap(..., up=True, back="chin"): the hair is combed back over the crown and needs no back row. Natural hair is uneven: sides a little longer or shorter than the back, not one straight line all round. Do not set hook, thick or lift.

<!-- outfit -->
## Clothes, from the skin outwards
```python
shirt("Shirt", "e8dcc3", neck="round", bottom="hip", sleeve="elbow-.55", loose=.045, puff=.10)        # neck: high, round, v, deep, square, strapless, or an edge. sleeve: where it ends, None for sleeveless
trousers("Trousers", "2f4a3a", top="waist", bottom="ankle+.2", loose=.04)               # shorts: bottom="crotch-.35"
shirt("Vest", "7a5230", neck="v", bottom="hip-.1", sleeve=None, loose=.03, drape=.8, mat="leather", trim="4a2e1c", open_=(.34,.22))   # open_: stands open down the front, width at the neck and at the hem. Leave it out: closed
skirt("Skirt", "46608a", top="waist", bottom="knee", flare=.35, folds=14, depth=.05, trim="gold", hem="2c4060")   # also tunic skirts and coat tails: flare=.12. open_=120, open_at=0: open in front. bottom=[(0,"thigh"),(180,"knee")]: shorter in front
skirt("Pleated skirt", "8a9199", top="waist", bottom="thigh+.25", flare=.16, folds=22, depth=.055, style="pleated", hem="2e4a6b")   # sharp pressed pleats, close at waist and hips; hem= is a clean band. For school, uniform and tennis skirts: 18 to 26 folds, flare .10 to .25
stockings("Stockings", "34406e", top="thigh", bottom="ankle", mat="leather", trim="silver")
boots("Boots", "5a3820", top=[(0,"knee+.1"),(180,"knee-.2")], trim="3a2414")            # cuff="8a5a34": turned-down top. With a heel in the body: heel="block" or "slim"
sleeves("Bracers", "5a3820", top="elbow-.2", bottom="wrist", trim="bronze")             # round both forearms
gloves("5a3820", top="wrist+.4")                                                         # fingers=False: fingerless
belt("Belt", "4a2e1c", z="waist", height=.17, tilt=0, buckle="gold")                    # tilt=.18: hangs lower on her left. buckle=None: none
band("Collar", "Neck", "neck+.33", "neck+.02", "34406e", trim="silver")                 # a band round Neck, Torso, Arm or Leg: collar, sash, cuff, garter
cape("Cape", "8fae6b", top="neck", bottom="calf", spread=112, lining="5f7a48", trim="c8d8a0", pin="gold", pin_gem="8fae6b")   # spread 112: lies on the shoulders and arms, 85: only behind her, shoulders bare. pin: one round brooch on her right shoulder with a strap across the chest (pin_side="left": the other). ragged=.5: torn. bottom=[(90,"hip"),(180,"calf")]: longer at the back. point=.5: the middle of the hem hangs lower
cape("Half cape", "2e7d78", top="neck", bottom="belly", side="left", spread=72, point=.35, lining="f7f4ee", trim="c9a24b", pin="gold", pin_gem="2e7d78")   # a small cape on ONE shoulder, over that arm, with brooch and a strap across the chest. End it at waist or belly: longer ones are in the way of the forearm
hood("Hood", "8fae6b")                                                                   # lies round the neck. up=True: over the head
```
loose: .02 tight, .045 normal, .08 wide. drape: 0 follows every curve, 1 hangs over them. Shirts and trousers overlap: tuck a shirt in by making it end lower than the trousers begin, and write the trousers after it. Leather garments: mat="leather", loose .02-.03.
puff: how much a sleeve billows (.06 a little, .10 loose, .16 wide); it is gathered where it ends. Without puff a sleeve is as tight as skin. With gloves, end the sleeve just inside the glove: sleeve="elbow-.55" and gloves(top="elbow-.45"). Never put a cuff band over a glove.
A shirt under an open vest needs neck="high" or a collar band that reaches down to it, or bare skin shows between them.
Pouches, lacing, clasps, buttons and buckles have their own commands in the next stage, Details. Do not imitate them here with band() or seam(): leave them out. The same for epaulettes.
A garment looks finished with a trim, a hem in a second tone or a seam. seam("Vest seam", "Torso", [(35,"chest+.2"),(28,"waist"),(35,"hip+.1")]) draws a line; make its partner with minus angles.

<!-- details -->
## Details: metal, straps, armour
```python
ornament("Clasp", "Torso", 0, "chest+.35", (.30,.30), "round", metal="gold", gem="c03040")   # name, on, angle, height, (width, height), style
# styles: round, shield, diamond, wings, spike, scroll, star, leaf, buckle. gem: colour of its stone. A crest on the chest or belt: size about (.55,.50)
jewel("Collar stone", "Neck", 0, "neck+.15", .13, "c03040", metal="gold")
pouch("Pouch", "6a4428", angle=65, height="belly-.2", size=(.30,.30,.14), metal="gold")     # hangs below the belt: its middle about .2 under the belt
strap("Chest strap", "4a2e1c", [(-35,"neck-.12"),(-15,"chest"),(30,"waist+.3"),(70,"waist")], width=.09, buckle="bronze")   # both ends under another piece: collar, cape or belt
band("Ankle strap", "Leg", "ankle+.40", "ankle+.28", "4a2e1c", loose=.04)                    # a leather strap round a boot, arm or thigh: band, never armor (that is metal plate). Its buckle:
ornament("Ankle strap buckle", "Leg", 0, "ankle+.34", (.16,.18), "buckle", metal="gold")
lacing("Laces", "d8d0c8", top="chest-.2", bottom="waist-.1", width=.16)                      # crossed laces down the front
armor("Knee", "Leg", "knee+.32", "knee-.28", spread=62, metal="silver", gem="d04070")        # bent plate from a height to a height, spread degrees to each side of angle
armor("Pauldron", "Arm", "shoulder+.12", "shoulder-.55", angle=80, spread=85, layers=3, flare=.05)
epaulettes("Epaulettes", "2e4a6b", trim="gold", fringe="gold")                              # shoulder tabs of a uniform, with button and fringe. Never band() or armor() for these; a shoulder under a small cape is left out by itself
armor("Bracer", "Arm", "elbow-.15", "wrist+.1", angle=90, spread=75)
piping("Hem line", "Leg", [(-180,"calf"),(-60,"calf+.1"),(0,"calf-.1"),(60,"calf+.1"),(180,"calf")], trim="silver")   # raised line through points: ONE line. Left and right are two pipings, with plus and with minus angles
ornament("Hair clip", "Head", 60, "brow+.2", (.24,.16), "wings", metal="gold")                # Head: on the outside of the hair. band("Headband", "Head", "hairline-.05", "hairline-.15", ...) goes round it
seam("Boot shine", "Leg", [(20,"calf+.2"),(16,"calf"),(20,"shin")], shine=True)   # painted streak of light on leather; without color= it is a lighter tone of the garment
chain("Cloak chain", [(-.42,-.50,7.7),(0,-.80,7.35),(.42,-.50,7.7)], metal="gold")                # through points in space; spot("Torso", angle, height, off) gives such a point
```
What the outfit already has (trim=, cuffs, belt buckle, cape pin, tie of the ponytail, pleats, hem) is not made a second time: read the outfit file first, and add only what is missing. Metals: silver, gold, brass, steel, bronze, copper, black. On Arm and Leg both sides are made. On Torso and Neck one is made; mirror=True makes the partner.

<!-- basic -->
## Basic shapes, only for what the commands above cannot do
```python
ball("Bead", (0,-.7,7), .06, "c9a227", mat="gold", bone="chest")
tube("Horn", [(.5,0,9.8),(.8,.1,10.3),(.7,0,10.8)], [.12,.08,.01], "4a4048", mat="cloth", mirror=True, bone="head")   # points and thickness at each
plate("Feather", [(0,.9,9),(.1,.95,9.4),(0,1,9.9),(-.1,.95,9.4)], "c04040", mat="cloth", bone="head")
strand("Loose lock", [(x,y,z), ...], .05, "8a5a3a")
```
Free modelling with real Blender, for a shape no command has:
```python
import bpy, bmesh
bpy.ops.mesh.primitive_torus_add(location=spot("Torso", 60, "belly", .08), major_radius=.12, minor_radius=.02)
o = bpy.context.object                                                                     # any mesh or curve; modifiers such as Subdivision, Bevel or Solidify are applied
adopt(o, "Ring", "c9a24b", mat="gold", bone="hips")                                        # mirror=True: also on the other side. Every free object must be adopted, and only its own objects may be changed
```
bone: head, neck, chest, spine, hips, or with mirror=True upperarm, forearm, hand, thigh, shin, foot.

<!-- features -->
## What is not human (parts/35_features.py)
Everything here has its own bones, moves with the body and is reached by wind, gravity and swing. Take only what the brief asks for.
```python
pattern("belly", "e8dcc0")                                             # colour in the skin itself. kinds: spots, stripes, belly (light front), fade (stronger towards bottom), fill
pattern("stripes", "4a3020", on="Leg", top="thigh", bottom="ankle", size=.25)   # on: Body Torso Neck Arm Leg Hand Head. angle and spread limit it to one side
scales("Arm scales", "Arm", "3a6a4a", top="elbow+.3", bottom="wrist+.1", size=.13, tip="6a9a5a")   # on: Torso Neck Arm Leg. size .08 fine to .25 coarse
scales("Hip scales", "Torso", "3a6a4a", top="waist", bottom="hip-.2", angle=90, spread=40)          # only a patch: angle is its middle, spread to each side
fur("Leg fur", "Leg", "b86a34", top="knee+.2", bottom="ankle", size=.12, tip="e0b080")              # tufts that lie downwards. length= for long fur
feathers("Shoulder feathers", "Arm", "f0e8e0", top="shoulder", bottom="elbow", size=.18)
horns("dragon", "4a3a40", length=1.3, width=.17)                        # ram, curved, straight, dragon, antlers, stubs, unicorn. angle, height: where they grow
claws("201818"); claws("201818", on="feet")                            # on the fingers, on the toes
feet("paws", "b86a34")                                                  # paws, hooves, talons. Then no boots
muzzle("dog", "e0b080", nose="2a2024", length=.42)                      # dog, cat, dragon, beak
creature_tail("fox", "c86a30", tip="f4ece0", curl=30, count=1)          # cat fox wolf horse rabbit dragon lizard devil fish monkey. length, width in units. count=9: a fan of nine
spikes("Back spikes", "d8c8a0", count=9, size=.28)                      # down the back; on="Tail": along the tail
wings("bat", "7a2a34", span=3.6, up=35, back=30)                        # feathered, bat (dragon), insect. span: length of ONE wing, 2 small, 3.6 usual, 6 huge. up, back: degrees
lower_body("snake", "4a7a50", belly="d8cc90")                           # instead of legs. "fish": a mermaid. Then no trousers, no boots, no walk()
```
Animal ears are made with ears("cat") or ears("wolf") in the hair stage. Usual sets: dragon: horns, bat wings, dragon tail, scales on arms and legs, claws. Fox or wolf: wolf ears, tail, fur on legs, paws. Faun: ram horns, fur, hooves. Angel: feathered wings. Naga: snake body, scales on arms.
Scales, fur and feathers belong on skin that stays bare; under a garment they only make it thicker.
Something none of these makes (a tentacle, a fin, a third arm, a lizard's collar): give it bones, then model it and hang it on them:
```python
bones("Tentacle", [(.3,.4,6),(.9,.9,5.6),(1.5,1.0,4.8),(1.8,.8,4)], parent="hips", mirror=True, weight=.6)   # parent: hips spine chest neck head, or a limb
tube("Tentacle skin", [(.3,.4,6),(.9,.9,5.6),(1.5,1.0,4.8),(1.8,.8,4)], [.22,.17,.10,.03], "8a4a6a", mirror=True, bone="Tentacle")
```

<!-- insides -->
## What is inside (parts/36_insides.py)
Drawn as in an anatomy atlas and fitted to this body by itself. It never shows in the normal pictures, only in the inside views and the inside film.
```python
inside("all", sex="female")                                             # everything, or single systems: skeleton muscles brain nerves mouth throat digestion lungs blood urinary reproduction glands. sex: female, male, none
fill("stomach", .55, "acid")                                            # fluid in a hollow organ, 0 to 1. acid bile chyme food urine water blood mucus saliva, or color="58a8dc"
fill("bladder", .6, "urine")
fill("gallbladder", .8, "bile"); fill("heart", 1, "blood"); fill("large intestine", .7, "chyme")
```
Organs that can be filled: mouth, throat, gullet, stomach, gallbladder, small intestine, large intestine, rectum and anal canal, lung, heart, bladder. A filled organ becomes see-through. In movement the organs give a little and the fluid sloshes, all by itself.
Views: inside, inside_side, inside_back, skeleton, muscles, cutaway (half her outside, half her inside), trunk_inside (large), head_inside (brain, mouth, throat from the side).

<!-- posing -->
## Own poses (parts/55_poses.py)
```python
own_pose("Ready", angle=-30, hip_up=-.5, spine_bend=8, foot_forward_L=.7, foot_out_R=.4, arm_forward_L=50, elbow_L=80, grip_L=80, arm_out_R=30, elbow_R=60, grip_R=80, head_turn=-10)
own_pose("Greeting", angle=-20, arm_out_R=70, elbow_up_R=95, hip_side=.15, hip_tilt=4, spine_tilt=-5, head_tilt=8)
own_pose("Kneeling", angle=-45, hip_up=-2.3, foot_forward_L=1.2, foot_forward_R=-1.6, foot_pitch_R=70, spine_bend=6)
```
Degrees, with _L or _R: arm_out arm_forward elbow (bends forward) elbow_up (forearm up when the arm is out) wrist grip (0 open, 90 a fist) thumb index middle ring little (single fingers on top of grip) foot_pitch (heel up) foot_turn. Without side: spine_bend spine_turn spine_tilt head_nod head_turn head_tilt hip_turn hip_tilt hip_bend. In units: hip_side hip_forward hip_up (minus: lower, knees bend by themselves) foot_forward_L foot_out_L foot_up_L. Tails and wings: Tail_side Tail_up Tail_curl Wings_up Wings_side.
Up to six poses; they are the views pose1, pose2 and so on. In the motion file the same channels work in keys() with a dot: keys("grip.L", ...), keys("Tail.up", ...).

<!-- motion -->
## Movement and physics
The moves follow each other in the order you write them; every one starts and ends standing. Curves are smooth, standing feet stay where they are and the knees bend by themselves. Soft things are simulated from the movement with real gravity.
```python
# what is soft: only what this character has. All numbers may be left out
spring("bust", speed=2.3, settle=.9, amount=1.0)   # speed: swings a second (large and heavy 1.8-2.3, small 3-4). settle: seconds until it is still. amount: 1 is natural, .5 firm, 1.5 lively
spring("seat")
swing("hair", weight=.5, settle=1.0)               # weight: 0 light and airy, 1 heavy. Also "tail" (pony tails), "cape", "skirt"
swing("cape", weight=.7, settle=1.3)
spring("belly"); spring("thighs"); spring("arms")   # softness elsewhere, for a full figure
gravity(1.0)                                       # 1 earth, .17 the moon (high slow jumps, floating hair), 2 heavy. Before the moves
wind(6, angle=60, gusts=.5, start=2, seconds=5)    # metres a second: 2 a breeze, 6 fresh, 12 strong, 20 a storm. angle: where it comes from, 0 front, 90 her left, 180 behind. Moves hair, cloth, tails and wings
# the moves
idle(2)                                            # stands and breathes, seconds
walk(steps=6, stride=3.0, pace=1.8, sway=1.0, bounce=1.0, arms=1.0)   # the way she faces. Calm: stride 2.6 pace 1.6. Brisk: 3.6 and 2.1
turn(180)                                          # degrees on the spot, + to her left
jump(height=1.0, times=1)                          # 1.0 is a small jump, 2.5 a high one
sway(times=4, amount=1.0, pace=1.1)                # weight from hip to hip
wave("right", times=3)
look_around(38)
bow(35)
hands_on_hips(1.6)                                 # both hands on the hips, elbows out, held that long; side="left" or "right" for one. An arm under a cape for one shoulder stays down by itself. Never build this from keys(): the hands would not reach
# your own movement on top of the move written before it: (seconds, value), starts and ends at 0 by itself
keys("arm_forward.L", [(0,0),(.6,70),(1.4,70),(2,0)])
keys("elbow.L", [(0,0),(.6,95),(1.4,95),(2,0)])
wag("Tail", 60, times=4, pace=1.0)                  # during the move written before it: a tail swings from side to side
flap("Wings", 60, times=5, pace=1.5)               # during the move written before it: wings beat. at=1: starts a second later
camera([(0,-35),(6,-35),(10,90)])                  # (seconds, angle) of the view over the whole film: 0 front, 90 her left, 180 back
```
Channels for keys, in degrees: arm_out arm_forward elbow (bends forward) elbow_up (forearm up when the arm is out) wrist, each with .L or .R; spine_bend spine_turn spine_tilt; head_nod head_turn head_tilt; hip_turn hip_tilt hip_bend. In units: hip_side hip_forward hip_up (minus: crouches). Plus is forward, to her left, or out.
A gesture needs time: about .5 s to raise an arm, a short hold, .6 s back. Several keys() after one idle() play at the same time. After walk() she stands further ahead; turn(180) makes her walk back. The camera follows. When she turns, move the camera too if her face should be seen.
In motion a cape hangs behind the arms. If an arm still goes through it, move that arm less far back.

<!-- body_real -->
## Body, realistic style
```python
# The whole modelled figure with face, hands and feet, real skin and studio light. This call switches the character to the realistic style. Values are half widths. Usual woman: as here. Usual man: shoulder=1.03, chest=.72, bust=0, waist=.63, hip=.78, arm=.21, leg=.46, neck=1.3, seat=.6
realistic(skin="e8bfa8", shoulder=.84, chest=.60, bust=1.2, waist=.54, hip=.90, arm=.185, leg=.47, head=1.0, legs=5.45, heel=0, neck=1.0, seat=1.2, gloss=1.0)
```
Limits: shoulder .65-1.25, chest .45-.95, bust 0-2.6 (0 flat, .7 small, 1.2 full, 1.7 large, 2.3 very large), seat 0-2.4 (depth behind: .9 usual, 1.4 full, 2.0 very full), waist .38-.95, hip .6-1.15, arm .13-.30, leg .34-.62, head .9-1.2, legs 4.8-5.9, neck .8-1.7, heel 0 or .45 for high heels, gloss .3 matt to 2 wet. Slim: arm .165, leg .43. Fuller or strong: arm .215, leg .52. Hourglass: waist .48, hip .95. Never write figure() here: that is the cartoon style.
Skin tones: fair "f0cdb8", light "e8bfa8", olive "cfa07c", tan "c98f6b", brown "8a5a3e", dark "5a3a2a". Any other colour works too, such as "7a9a6a" for an orc.

<!-- face_real -->
## Face, realistic style
```python
eyes("4a78c8", size=1.0, height=1.0, lid=0, tilt=.1, brow="3a2a22", brow_tilt=0, brow_height=0, brow_thick=1.0)   # iris colour first
mouth(smile=.15, width=1.0, lips="c0605c", open_=0)
face(jaw=1.0, chin=1.0, cheeks=1.0, nose=1.0, nose_length=1.0, lips=1.0, eye_distance=1.0, brow_ridge=1.0, makeup=None, makeup_strength=.7)
```
face() makes this face its own: 1 is the usual form, .6 much less, 1.6 much more. Always change at least four of its values, or every character has the same face. Soft and young: jaw .85, chin .8, cheeks 1.25, nose .8, eyes size 1.08. Elegant: jaw .85, cheeks 1.35, nose .9, lips 1.2. Strong woman: jaw 1.2, chin 1.2, brow_ridge 1.2. Man: jaw 1.35, chin 1.3, nose 1.25, lips .75, brow_ridge 1.5, eyes size .88 and height .85, brow_thick 1.4, no lips colour. makeup: colour round the eyes, "5a2a3a", None for none.
eyes: size .8-1.2 (above 1.15 looks like a doll), height .8-1.2, lid 0 awake to .4 sleepy, tilt -1 to 1, brow_tilt + stern, - sad. smile -1 to 1. Ears are there already; ears("elf") adds pointed ones.

<!-- hair_real -->
## Hair, realistic style: hundreds of thin painted strips
Ready styles, fitted to this head. The best choice for long hair:
```python
hairstyle("long", "4a2a1a", tip_color=None, front=True, width=1.0, length=1.0)      # straight, parted in the middle, over the back to the hips. length .7 to the waist, .45 to the shoulder blades
hairstyle("ponytail", "14100f", tip_color="7a2030")                                 # high pony tail with parted strands beside the face
```
Anything else is built from rows, from the skull outwards:
```python
hair_cap("5a3a24", part=20, volume=1.0, front="hairline", side="ear", back="mouth")   # always first: combs the hair from the parting. part: 0 middle, 25 her left, -25 her right
fringe("Fringe", style="swept_left", length="brow")                                  # straight, swept_left, swept_right, parted, side_long
locks("Side left", 6, 48, 105, tip=("chin","chin-.1"), width=.20)                     # 6 locks from angle 48 to 105. tip: one height, or (first, last)
locks("Side right", 6, -48, -105, tip=("chin","chin-.1"), width=.20)
locks("Back", 13, 105, 255, tip="chin-.05", width=.26)                               # past 180 goes on to her right side
tail("Twin tail", angle=125, height="hairline", length=4.0, width=.65, mirror=True)   # with hair_cap(..., up=True, back="chin")
ears("cat")                                                                            # cat or wolf ears on top, in the hair colour
```
hairstyle() needs no hair_cap, no fringe and no locks. Rows must meet: sides start at 48 and end where the back starts. No row of locks() between -48 and 48. Natural colours are darker than they look: black "14100f", dark brown "2e1c12", brown "4a2a1a", auburn "6a2e1a", blond "b08a55", grey "8a8a8a".

<!-- outfit_real -->
## Clothes in the realistic style
Cloth hangs like a sheet under tension: loose .02 snug, .045 normal, .08 wide; below .012 it is painted on like tights. Materials look real: cloth, silk, leather, suede, silver, gold, fur. Use calm natural colours; pure bright ones look like plastic.
Finished pieces, fitted to this body, each with its own metal and patterns. color= gives their cloth another colour, metal stays metal:
```python
ready("stockings"); ready("thigh_highs", color="2a2a34"); ready("heels", color="1a1a20")   # heels need realistic(heel=.45)
ready("gloves", color="2a2a34"); ready("choker"); ready("earrings"); ready("circlet"); ready("thigh_strap")
ready("leotard", color="6a2030"); ready("leotard_metal"); ready("hip_plates")                # leotard_metal and hip_plates belong on the leotard
ready("bunny_ears"); ready("bunny_tail"); ready("veil"); ready("glove_ribbons")
```
Take them where they fit the brief; everything else is made with the commands below.

<!-- body_anime -->
## Body, anime style
```python
# A sculpted slender body with hands and feet, a drawn face, light in clean steps and thin lines, as in modern anime games. This call switches the character to the anime style. Values are half widths. Usual woman: as here. Usual man: shoulder=.98, chest=.68, bust=0, waist=.59, hip=.77, arm=.195, leg=.45, head=1.05, neck=1.15, seat=.6
anime(skin="f8dccb", shoulder=.80, chest=.56, bust=1.1, waist=.47, hip=.82, arm=.165, leg=.41, head=1.10, legs=5.55, heel=0, neck=.88, seat=1.0)
```
Limits: shoulder .65-1.25, chest .45-.95, bust 0-2.6 (0 flat, .7 small, 1.1 full, 1.6 large, 2.3 very large), seat 0-2.4, waist .38-.95, hip .6-1.15, arm .13-.30, leg .34-.62, head .9-1.2 (bigger = younger look), legs 4.8-5.9 (longer = more elegant), neck .8-1.7, heel 0 or .45 for high heels. Slim: arm .15, leg .42. Fuller: arm .19, leg .50.
Skin tones are light and warm: fair "fbe6da", light "f8dccb", tan "dca988", brown "a87456", dark "7a4e3c". Any other colour works too.

<!-- face_anime -->
## Face, anime style
Large clear eyes carry the face: eyes size 1.05-1.2, height .95-1.1, lid .05-.2, brows thin (brow_thick .8-1.2) in a darker tone of the hair colour. Mouth small: width .8-1, a light lips tint for a woman. The commands:

<!-- hair_anime -->
## Hair, anime style
Shape first: a clear fringe that frames the eyes, side locks that hang to the chin or chest, and one mass behind. Two tones look rich: tip_color in the rows, a little lighter or in the accent colour. If the person's example models have hair that fits the brief, piece("model", "hair piece") wraps it round this head, and nothing else is needed: no cap, no fringe, no locks.

<!-- outfit_anime -->
## Clothes in the anime style
A jacket or coat worn over a skirt is written AFTER the skirt; it then lies over it. A top tucked into the skirt is written before it. Longer than the hip: shirt(..., bottom="hip") for the upper part and skirt(..., open_=60, flare=.12) after it for the tails. A cape is written last of all, after cuffs, epaulettes and belts: it makes room for what is already there. When a build warns that one garment comes through another, mend that first.
Few large clean forms and rich edges: contrast between dark and light garments, metal or piping on every hem, layers of different length, something that flows (coat tails, ribbons, open skirt). Clear, slightly cool colours; no pure black, take "20242e", and no pure white, take "eef0f6". Snug garments: loose .02, folds .4. Pieces of the person's example models keep their own pictures here and get the same clean light and lines: piece("model", "name").

