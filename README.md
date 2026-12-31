# models-0ad

Units, trees, crops, Wonders and buildings for [civ.one](https://civ.one)'s 3D map, converted from [0 A.D.](https://play0ad.com/)'s
art by [Wildfire Games](https://www.wildfiregames.com/), under
[CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).

0 A.D.'s units are realistic and finely made, but they're all ancient: soldiers, ships and siege engines up to the Roman
era. So this set covers the early units, and the 3D map draws the rest with its own figures, or with other sets. It
also draws the five units of civ.one's Three Kingdoms scenario from 0 A.D.'s Han: Migrants (a peasant in a rice hat),
the Halberdier (with a *ji*), the Crossbowman, the Lancer (a horseman with a *ji*) and the Tower Ship (a *louchuan*,
at the Trireme's scale, as it's modelled, having no animation). And it draws the fourteen units of civ.one's campaign of
1066, the Norman Conquest: 0 A.D.'s bodies, heads and horses, dressed by `tools/norman.py` in what 0 A.D., being
ancient, hasn't got (see [below](#the-norman-conquest)). Its
trees are as finely made, and few-sided enough to stand by the thousand in a forest: a pine and a fir; a large oak, a
holm oak and a beech, drawn as the map's birch; a teak, a tropical tree, a date palm and a banana; and a dead tree. Its
crops stand on the map's irrigated fields, each its own kind of plant, cheap enough to stand by the hundred: wheat,
barley and millet (crossed cards of stalks, 12 triangles each), rice shoots, vegetables (a small leafy bush of 0 A.D.'s,
standing in for them), vines (its hedge, which reads as a trained vine row from above), and olive and apple trees for
groves and orchards. And it draws six of the ancient Wonders from 0 A.D.'s own: the Colossus of Rhodes, the Pharos (the
Lighthouse), the Ptolemies' library (the Great Library), the Han imperial academy (Sun Tzu's War Academy), the
Achaemenids' Hanging Gardens of Babylon and the Seleucids' temple of Apollo (the Oracle). And it draws the two city
buildings of civ.one's Three Kingdoms scenario from 0 A.D.'s Han: the Beacon Tower (its defence tower, a lookout under
tiled roofs on a base of rammed earth) and the Ancestral Shrine (its temple, a hall on a stone platform, without its
lanterns and cauldron).

## What's here

- **`models/*.glb`:** one glTF binary for each model, standing on its origin and facing `+z`. Each is posed as it
  stands still (the first frame of its idle animation, or as it's modelled where it has none), with what it carries,
  wears and rides on it. Each draws from a texture atlas, and from a second for what's see-through, such as a horse's
  tail.
- **The owner's colour:** where 0 A.D. paints a unit in its player's colour, the atlas's alpha is the mask. Colour is
  `rgb × mix(owner, white, alpha)`, as 0 A.D. does it, and the solid atlas's material says so (`extras.playerColour`).
  Everywhere else the alpha is solid. Load the atlas with its alpha as it is, not premultiplied, or the colour under the
  mask is lost.
- **`manifest.json`:** the set, as civ.one's library describes a set of models:
  - its licence, with the credit to show wherever it's used (`licence.attribution`), and its credits;
  - the scale it's drawn at, and any model's own where it isn't the set's;
  - each model's file and its SHA-256, how far it reaches (`extent`, in its own units), and its source;
  - which unit types each model draws (`names.unit`, by the engine's names for them);
  - which Wonders each model draws (`names.wonder`, by the engine's names for them), one model each, laid on its site
    in a city as the map lays a Wonder: still, sized to the site, and in its owner's colour where its mask says. Each
    stands on its origin with nothing below it, cut at the ground where 0 A.D. sinks its foundations into the terrain
    (the Colossus at the waterline, its pedestal's foot), and is no more than the map draws of one: 12,000 triangles,
    2 MB, and atlases 1,024 wide;
  - which of a game's plugin's city buildings each model draws (`names.building`, by the engine's names for them, as
    `BeaconTower`), one model each, drawing nothing else, laid among a city's houses in place of the landmark the
    plugin draws it like, fitted to that site by its box: still, with no owner's colour (its atlas is solid, and no
    material asks for one), standing on the middle of its footprint (to within a twentieth of its box, which `check.py` holds it to), cut at
    the ground, and no more than the map asks
    of one: 4,000 triangles, 1 MB and one atlas, 512 wide;
  - which plants each model draws (`names.plant`), by the 3D map's kinds of plant: here the trees, `conifer`, `fir`,
    `broadleaf`, `oak`, `birch`, `tropical`, `palm`, `banana` and `deadTree`; the crops, `wheat`, `barley`, `millet`,
    `rice`, `vegetables`, `vines`, `olive` and `apple`, laid on fields as the map lays its own; or a kind on a terrain
    of its own, as `Jungle:broadleaf`, which is meant to be looked up first. Where a set has no model for a kind, the
    map draws its base kind's (a fir's is a conifer's, an oak's and a birch's a broadleaf's). A tree is meant to be
    drawn as tall as the map's own trees of its kind, by its height over its origin (`extent.height`), not at the set's
    scale. A plant stands on its origin, as 0 A.D. plants it, though some reach a little below it (the teak's, the dead
    tree's, the holm oak's, the olive's and the banana's roots, and the rice's and the vegetables' leaves), and the vine
    row's leaves start a little above it.
- **`roster.json`:** what's built:
  - the 0 A.D. commit it's built from;
  - each model's 0 A.D. actor;
  - the unit types it draws, each by one model, and the plants, each by one model;
  - a scale where it isn't the set's own, a pose where it isn't the first frame of its idle animation, and the
    largest a texture may be in its atlas (`atlas`) where it isn't the roster's;
  - the city buildings it draws (`buildings`, by the engine's names for them), each drawing nothing else;
  - the Wonders it draws (`wonders`), the props left off (`drop`: the Ancestral Shrine's lanterns and cauldron, see-through and a second atlas, where a
    building has one; the library's date palms and the temple of Apollo's
    cypresses and grass, as the map grows its own plants round a Wonder; to fit the map's 12,000 triangles, the
    temple's cult statue and reliefs, and a log in the Hanging Gardens), how far it's turned about up (`turn`: the
    Lighthouse and the temple, their long sides laid across their sites), and the actors whose own meshes are cut
    down to a share, also to fit (`decimate`): a solid part's triangles by Blender's collapse, its texture baked
    afresh onto it, as 0 A.D.'s tiled textures can't be kept on a simplified mesh (the Gardens' terraces and the
    temple), and a see-through part's small pieces (cards of leaves, tufts of grass) thinned, each kept or left whole,
    its bigger ones (trunks) all kept (the Gardens' plants). Decimating needs Blender, the one the roster names
    (`blender`), as another may cut differently.

  The converter puts an actor's props together as 0 A.D. does: a variant's props replace those on the points it names,
  and a point can hold any number of them. So the horsemen's, the chariot's and the trader's horses have their manes,
  the trader's its blanket, the trireme its sails, and the teak its leaves. As in 0 A.D., what a unit shoots (a prop at
  `projectile`) isn't drawn on it, nor the ammunition it holds ready (at `loaded-*`), and an actor with no mesh carries
  no props. A decal, a mark on the ground (the olive's), isn't drawn. A Wonder is cut at the ground, where 0 A.D.
  sinks its foundations into its terrain. `check.py` holds a Wonder to its owner's-colour mask (in its atlas's alpha)
  and, where it's much deeper than wide, to lying with its long side across.

  The set no longer draws `Warrior`, `Settlers`, `Knight`, `Explorer` or `Sail`. civ.one draws those with the models
  in [models-realistic-cc0](https://github.com/civ-clone/models-realistic-cc0), which fit Civilization's units better
  than the stand-ins here did: a javelin-thrower, a citizen, Roman heavy cavalry, a mounted scout and a knarr. Their
  models are in this repository's history, and the roster from then builds them again.

  The horseman, the Lancer and the chariot are drawn at three-quarters of the set's scale, close to the trader's own
  (`0.03`). The 3D map draws units bigger than life, as a tabletop game's figures are, and at the set's own scale a
  horse towered over the later units' vehicles.
- **`tools/`:** the converter that builds them (`convert.py`, `build.py`), what makes the Norman Conquest's own parts
  (`norman.py`), and the check CI runs (`check.py`).

## Building them again

The models are built from 0 A.D.'s art at the commit `roster.json` names, with its Git LFS files fetched. You only need
the art under `binaries/data/mods/public/art`. A model whose files are missing, or still LFS pointers, fails to build,
and nothing's written for it. Then:

```bash
python3 -I tools/build.py <0ad>/binaries/data/mods/public/art
python3 -I tools/check.py
```

The tools need only Python 3, with nothing to install, but for the models the roster decimates (the Hanging Gardens
and the Oracle), which also need Blender: the one the roster names (`blender`, 4.5.3), as another may cut and bake
them differently (`build.py --blender` says where it is). They read 0 A.D.'s files as data (XML, COLLADA, PNG, DDS)
and run nothing from them; Blender is given only OBJ and PNG files the converter writes. Each model records the 0 A.D.
commit it's from and the converter that built it, so a change to either means building them all again. The same build
makes the same files with the same zlib (and, for a decimated model, the same Blender); another zlib may compress the
atlases differently, though their pixels are the same.

`convert.py` builds one model from one actor:
- **Variants:** it takes the first variant of each of the actor's groups.
- **Props:** it puts the actor's props at their points.
- **Pose:** it poses the skinned meshes as the animation says; a tree, which has none, stands as it's modelled
  (`none`), as the Tower Ship does.
- **Axes:** it turns each file's up axis to glTF's.
- **Atlas:** it packs each part's base texture into the atlas, halved till no side is over 128 px (256 for the trees,
  whose leaves are cut out of theirs, and thin out when halved further; the crops' cards stay at 128, as they're drawn
  small; 256 for the two buildings and the Norman Conquest's units, and 256 or 512 for most of the Wonders, as the roster says, `atlas`). A texture's coordinates are stopped at its edge: the beech's, the large oak's, the tropical tree's and the
  apple tree's leaves reach past theirs, so less of their textures show on them than in 0 A.D. (#8). Each part has 8 px
  of its own edges round it, and the rest of the atlas is the parts' mean colour, so the smaller copies a far-off map is
  drawn with don't darken their edges.
- **Ground:** a Wonder or a building is cut at its origin (`--ground`), where 0 A.D. sinks its foundations into its
  terrain.
- **No owner's colour** (`build.py`, after the converter, for a building): the map draws a building in no owner's
  colour, so the mask in its atlas's alpha is made solid, each texel showing the colour 0 A.D. paints under its
  player's, and its material doesn't ask for the colour. The file says so (`extras.unowned`), and its copyright that
  it's been taken off. `convert.py` isn't changed for it, so the other models are as they were.
- **Decimation** (`--decimate ACTOR=RATIO`, only where the roster says): the actor's own meshes are cut down, after
  the ground cut. A solid part is collapsed by Blender to about RATIO of its triangles, unwrapped afresh and its
  texture baked from the original onto a texture of its own, 496 px square or as the roster says (`bake`: 640 for the
  Oracle): its colour and owner's-colour mask averaged over 64 samples a texel. Texels the bake misses (slivers) are read from the original at the nearest point,
  and the gaps between are filled from their neighbours. A see-through part's small pieces (cards, tufts) are thinned
  to RATIO, each kept or left whole and grown by 1/√RATIO, at most twice (so a part thinned below a quarter covers
  less than it did), its bigger pieces (trunks) all kept.

## The Norman Conquest

The Huscarl, Fyrdman, Norman Knight, Foot, Archer and Ship, Norse Warrior, Bridge Axeman, King Harold, Duke William, King
Hardrada, and Earls Tostig, Edwin and Morcar are actors of my own, `made/*.xml`, which `tools/norman.py` writes for
`convert.py` to build as it builds 0 A.D.'s. `build.py` runs it for them, on a copy of the art, so a checkout of 0 A.D.
is left as it is.

- **From 0 A.D.:** the bodies in their tunics, the heads, the poses, the horses and their harness, the capes, the spears,
  swords, bows, quivers and scabbards. The tunics' texture is dyed, or painted over with a hauberk's mail.
- **Made by the script, drawn from no picture:** the nasal helms with their coifs, the crowns and caps, the kite and round
  shields, the Dane axes, William's baton, the lances and their pennons, the banners (the dragon of Wessex, a papal
  cross, the raven, and three for the earls), and the ship.

The owner's colour is on the shields, cloaks, pennons and sail, and on most tunics: the Fyrdman and the Bridge Axeman
have it only as trim. The banners keep their own colours, as do the tunics of Hardrada and the three earls and the cross
on William's shield, which is how to tell one leader from another.

Each of these models records the `norman.py` that made its actor, so a change to that means building the fourteen again.

## Licence

- **The models and the manifest** (`models/`, `manifest.json`) are adapted from 0 A.D.'s art by Wildfire Games.
  They're under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/), as 0 A.D.'s art is. 0 A.D.'s own
  notice for its art directory is in [NOTICE-0AD.txt](NOTICE-0AD.txt), as it is. Anything made from them must credit
  Wildfire Games, with a link to https://www.wildfiregames.com/ and to the licence, and be shared under the same
  licence. Each file says so in its glTF `asset.copyright`.
- **The parts `tools/norman.py` makes** are mine. In the models they're under CC BY-SA 3.0 with the rest of the file.
- **The tools and the roster** (`tools/`, `roster.json`) are mine, under the MIT licence.

See [LICENSE.md](LICENSE.md).
