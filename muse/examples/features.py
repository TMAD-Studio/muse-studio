# parts/35_features.py of a dragon woman: a lighter belly, scales where the skin stays bare, all in two greens, horns and claws in one dark tone
pattern("belly", "e6dcb4", on="Torso", strength=.7)
scales("Arm scales", "Arm", "35604a", top="elbow+.35", bottom="wrist+.08", size=.12, tip="6fa06a")
scales("Shin scales", "Leg", "35604a", top="knee-.1", bottom="ankle+.05", size=.15, tip="6fa06a")
scales("Shoulder scales", "Arm", "35604a", top="shoulder", bottom="shoulder-.5", angle=90, spread=70, size=.13, tip="6fa06a")
horns("dragon", "3a3038", length=1.2, width=.16, tip="8a7a70")
creature_tail("dragon", "35604a", tip="6fa06a", length=4.2)
spikes("Tail spikes", "d8c8a0", on="Tail", count=10, size=.24)
wings("bat", "6a2a34", span=3.4, up=38, back=35, bone_color="35604a")
claws("241c22"); claws("241c22", on="feet")

# parts/36_insides.py of a character whose organs were asked for
inside("all", sex="female")
fill("stomach", .5, "acid"); fill("bladder", .6, "urine"); fill("gallbladder", .8, "bile"); fill("heart", 1, "blood")
