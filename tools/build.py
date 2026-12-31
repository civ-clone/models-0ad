"""build.py <art_dir> [--only id,id] : builds models/*.glb and manifest.json from roster.json.

<art_dir> is `binaries/data/mods/public/art` in a checkout of 0 A.D. at the commit roster.json names, its Git LFS
files fetched. Each model is converted by convert.py, posed as roster.json says (the first frame of its Idle
animation unless it says otherwise), and the manifest says what each is, where it came from, and its file's SHA-256.
With --only, just those are built, and the rest are taken as they are, if they were built as the roster says.

Run it with `python3 -I`: it reads 0 A.D.'s files as data, and runs nothing from them.
"""
import argparse
import atexit
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
# A plant as the 3D map names it: a kind, as `conifer` or `deadTree`, or a kind on a terrain (`Jungle:broadleaf`).
PLANT = r'([A-Z][A-Za-z]*:)?[a-z][A-Za-z]*'
# The Wonders the 3D map lays on their sites, by the engine's names for them (the Great Wall it draws along a city's edge).
WONDERS = {
    'Pyramids', 'HangingGardens', 'Colossus', 'Lighthouse', 'GreatLibrary', 'Oracle', 'SunTzusWarAcademy',
    'KingRichardsCrusade', 'MarcoPolosEmbassy', 'MichelangelosChapel', 'CopernicusObservatory', 'MagellansExpedition',
    'ShakespearesTheatre', 'LeonardosWorkshop', 'JsBachsCathedral', 'IsaacNewtonsCollege', 'AdamSmithsTradingCompany',
    'DarwinsVoyage', 'StatueOfLiberty', 'EiffelTower', 'WomensSuffrage', 'HooverDam', 'ManhattanProject',
    'UnitedNations', 'ApolloProgram', 'SetiProgram', 'CureForCancer',
}
# The names every object has, which the 3D map keeps nothing by (a building's is looked up among its names).
EVERY_OBJECTS = {
    'constructor', 'hasOwnProperty', 'isPrototypeOf', 'propertyIsEnumerable', 'toLocaleString', 'toString', 'valueOf',
}
# The buildings the 3D map draws as landmarks by code of its own, which a set's model can't take the place of.
LANDMARKS = {
    'Palace', 'Temple', 'Marketplace', 'Factory', 'Library', 'Colosseum', 'Cathedral', 'Granary', 'University',
    'Barracks', 'Courthouse', 'Bank',
}
ROOT = os.path.dirname(HERE)

parser = argparse.ArgumentParser(description='Builds the models and the manifest from roster.json.')
parser.add_argument('art', help="0 A.D.'s binaries/data/mods/public/art, at the roster's commit")
parser.add_argument('--only', help='the models to build, by name, comma-separated')
parser.add_argument('--blender', default='/Applications/Blender.app/Contents/MacOS/Blender',
                    help='Blender, for a model the roster decimates (4.5 was used)')
options = parser.parse_args()

roster = json.load(open(os.path.join(ROOT, 'roster.json')))
source = roster['source']
only = options.only.split(',') if options.only else None

if not os.path.isdir(options.art):
    sys.exit(f'{options.art}: no such directory')

if only is not None:
    unknown = [name for name in only if name not in roster['models']]
    if unknown:
        sys.exit(f'not in roster.json: {", ".join(unknown)}')

drawn_by = {}
grown_by = {}
raised_by = {}
built_by = {}
for name, entry in roster['models'].items():
    if not any(entry.get(kind) for kind in ('units', 'plants', 'wonders', 'buildings')):
        sys.exit(f'{name}: draws no unit, plant, Wonder or building in roster.json')
    # A game's plugin's city buildings it draws, by the engine's names for them (`BeaconTower`), as the 3D map lays
    #  one on its site among a city's houses, by its box: so it draws nothing else, which is laid otherwise.
    if entry.get('buildings') and any(entry.get(kind) for kind in ('units', 'plants', 'wonders')):
        sys.exit(f'{name}: draws a building, so nothing of another kind')
    for building in entry.get('buildings', []):
        if not re.fullmatch(r'[A-Za-z]+', building) or building in LANDMARKS or building in EVERY_OBJECTS:
            sys.exit(f'building {building}: not a plugin\'s city building by the engine\'s name for it')
        if building in built_by:
            sys.exit(f'building {building}: drawn by both {built_by[building]} and {name} in roster.json')
        built_by[building] = name
    for unit in entry.get('units', []):
        if unit in drawn_by:
            sys.exit(f'unit {unit}: drawn by both {drawn_by[unit]} and {name} in roster.json')
        drawn_by[unit] = name
    # The plants it draws, by the 3D map's kinds (`conifer`), or a kind on a terrain of its own (`Jungle:broadleaf`).
    for plant in entry.get('plants', []):
        if not re.fullmatch(PLANT, plant):
            sys.exit(f'plant {plant}: not a kind of plant (`conifer`), or one on a terrain (`Jungle:broadleaf`)')
        if plant in grown_by:
            sys.exit(f'plant {plant}: drawn by both {grown_by[plant]} and {name} in roster.json')
        grown_by[plant] = name
    # The Wonders it draws, by the engine's names for them (`Pyramids`), as the 3D map lays one on its site.
    for wonder in entry.get('wonders', []):
        if wonder not in WONDERS:
            sys.exit(f'Wonder {wonder}: not one of the engine\'s Wonders the 3D map draws')
        if wonder in raised_by:
            sys.exit(f'Wonder {wonder}: drawn by both {raised_by[wonder]} and {name} in roster.json')
        raised_by[wonder] = name

# The converter, by its contents, as it records itself in what it writes.
converter = hashlib.sha256(open(os.path.join(HERE, 'convert.py'), 'rb').read()).hexdigest()[:16]
# And norman.py, by its own, as it's recorded in the models whose actors it makes.
maker = hashlib.sha256(open(os.path.join(HERE, 'norman.py'), 'rb').read()).hexdigest()[:16]


def is_made(entry):
    return entry['actor'].startswith('made/')


def glb_json(path):
    """The JSON chunk of a glTF binary."""
    with open(path, 'rb') as f:
        magic, _, _ = struct.unpack('<III', f.read(12))
        if magic != 0x46546C67:
            raise ValueError(f'{path} is not a glTF binary')
        length, kind = struct.unpack('<II', f.read(8))
        return json.loads(f.read(length))


def pose_of(entry):
    return entry.get('pose', ['Idle', 0])


def atlas_of(entry):
    return entry.get('atlas', roster['atlas'])


def drop_of(entry):
    drop = entry.get('drop', [])
    if len(set(drop)) != len(drop):
        sys.exit(f'a drop names an actor twice: {sorted(drop)}')
    return sorted(drop)


def turn_of(entry):
    return entry.get('turn', 0)


def decimate_of(entry):
    return {actor: float(ratio) for actor, ratio in sorted(entry.get('decimate', {}).items())}


def bake_of(entry):
    return entry.get('bake', 496) if decimate_of(entry) else None


def grounded(entry):
    # A Wonder or a building stands on the map's ground, cut where 0 A.D.'s terrain would hide it.
    return bool(entry.get('wonders') or entry.get('buildings'))


def parts_of(path):
    """A glTF binary's JSON and its buffer, as convert.py writes them."""
    data = open(path, 'rb').read()
    length = struct.unpack('<I', data[12:16])[0]
    return json.loads(data[20:20 + length]), data[20 + length + 8:]


def rewrite(path, gltf, buffer):
    """Writes a model again, whole or not at all."""
    text = json.dumps(gltf, separators=(',', ':')).encode()
    while len(text) % 4:
        text += b' '
    with open(path + '.part', 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(text) + 8 + len(buffer)))
        f.write(struct.pack('<II', len(text), 0x4E4F534A) + text)
        f.write(struct.pack('<II', len(buffer), 0x004E4942) + bytes(buffer))
    os.replace(path + '.part', path)


def signed(path):
    """Says in a model of an actor norman.py makes which norman.py that was (`extras.maker`), and in its credit what's
    been changed. The rest of the file is as convert.py wrote it."""
    gltf, buffer = parts_of(path)
    gltf['scenes'][0]['extras']['maker'] = maker
    gltf['asset']['copyright'] += ', its clothes dyed or painted over, and dressed in parts made by dom111'
    rewrite(path, gltf, buffer)


def unowned(path):
    """Takes the owner's colour off a model the map draws without it (a building, laid by its box): the mask in its
    atlas's alpha is made solid, so each texel shows the colour 0 A.D. paints under its player's, and its material no
    longer asks for the colour (`extras.playerColour`). The scene says so (`extras.unowned`). The rest of the file is
    as convert.py wrote it."""
    gltf, binary = parts_of(path)

    def chunk(kind, body):
        return struct.pack('>I', len(body)) + kind + body + struct.pack('>I', zlib.crc32(kind + body) & 0xFFFFFFFF)

    replaced = {}
    for material in gltf['materials']:
        if not material.get('extras', {}).pop('playerColour', False):
            continue
        image = gltf['images'][gltf['textures'][material['pbrMetallicRoughness']['baseColorTexture']['index']]['source']]
        view = gltf['bufferViews'][image['bufferView']]
        png = binary[view.get('byteOffset', 0):view.get('byteOffset', 0) + view['byteLength']]
        # As convert.py writes an atlas: 8-bit RGBA, one IDAT, each row unfiltered.
        width, height, depth, kind = struct.unpack('>IIBB', png[16:26])
        size = struct.unpack('>I', png[33:37])[0]
        if png[:8] != b'\x89PNG\r\n\x1a\n' or (depth, kind) != (8, 6) or png[37:41] != b'IDAT':
            sys.exit(f'{path}: an atlas convert.py did not write')
        rows = bytearray(zlib.decompress(png[41:41 + size]))
        stride = 1 + width * 4
        if len(rows) != stride * height or any(rows[y * stride] for y in range(height)):
            sys.exit(f'{path}: an atlas convert.py did not write')
        for y in range(height):
            rows[y * stride + 4:(y + 1) * stride:4] = b'\xff' * width
        replaced[image['bufferView']] = (
            png[:8] + chunk(b'IHDR', png[16:29]) + chunk(b'IDAT', zlib.compress(bytes(rows), 9)) + chunk(b'IEND', b'')
        )
    # The buffer again, each view where it now falls, as convert.py lays them: in turn, each on a multiple of four.
    parts = bytearray()
    for index, view in enumerate(gltf['bufferViews']):
        body = replaced.get(index, binary[view.get('byteOffset', 0):view.get('byteOffset', 0) + view['byteLength']])
        while len(parts) % 4:
            parts += b'\x00'
        view['byteOffset'] = len(parts)
        view['byteLength'] = len(body)
        parts += body
    while len(parts) % 4:
        parts += b'\x00'
    gltf['buffers'][0]['byteLength'] = len(parts)
    gltf['scenes'][0]['extras']['unowned'] = True
    gltf['asset']['copyright'] += ", its owner's colour taken off"
    rewrite(path, gltf, parts)


def made(art):
    """<art_dir> with what norman.py makes beside it, in a directory of its own, so 0 A.D.'s is left as it is: its files
    linked, not copied, where they can be. Anything norman.py made there before is left out, so it's never written
    through a link."""
    own = tempfile.mkdtemp(prefix='models-0ad-')
    atexit.register(shutil.rmtree, own)
    whole = os.path.join(own, 'art')

    def link(source_file, copy):
        try:
            os.link(source_file, copy)
        except OSError:
            shutil.copyfile(source_file, copy)

    shutil.copytree(os.path.realpath(art), whole, copy_function=link, ignore=shutil.ignore_patterns('made'))
    result = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'norman.py'), art, whole], capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit(f'norman.py: {result.stderr.strip() or result.stdout.strip()}')
    return whole


# What's built from an actor norman.py makes (`made/`) is built from 0 A.D.'s art with that beside it.
building = [entry for name, entry in roster['models'].items() if only is None or name in only]
making = made(options.art) if any(is_made(entry) for entry in building) else None

models = {}

for name, entry in roster['models'].items():
    out = os.path.join(ROOT, 'models', f'{name}.glb')
    anim, frame = pose_of(entry)
    if only is None or name in only:
        result = subprocess.run(
            [
                sys.executable,
                '-I',
                os.path.join(HERE, 'convert.py'),
                making if is_made(entry) else options.art,
                entry['actor'],
                out,
                '--anim',
                anim,
                '--frame',
                str(frame),
                '--max',
                str(atlas_of(entry)),
                '--source',
                source['commit'],
                *[arg for actor in drop_of(entry) for arg in ('--drop', actor)],
                *(['--turn', str(turn_of(entry))] if turn_of(entry) else []),
                *[arg for actor, ratio in decimate_of(entry).items() for arg in ('--decimate', f'{actor}={ratio!r}')],
                *(['--blender', options.blender, '--bake', str(bake_of(entry))] if decimate_of(entry) else []),
                *(['--ground'] if grounded(entry) else []),
            ],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            sys.exit(f'{name}: {result.stderr.strip() or result.stdout.strip()}')
        print(result.stdout.strip())
        if result.stderr.strip():
            print(result.stderr.strip(), file=sys.stderr)
        # A building is drawn in no owner's colour, so its file has none.
        if entry.get('buildings'):
            unowned(out)
        if is_made(entry):
            signed(out)
    elif not os.path.exists(out):
        sys.exit(f'{name}: models/{name}.glb is missing: build it')
    built = glb_json(out)['scenes'][0]['extras']
    # Taken as it is: it must have been built from the actor, in the pose and with the atlas the roster says, from the
    #  commit it names, by this converter, and this norman.py if it makes the actor.
    if [built.get(key) for key in ('actor', 'pose', 'atlas', 'source', 'converter')] + [
        built.get('drop', []), built.get('turn', 0), built.get('ground', False), built.get('decimate', {}),
        built.get('blender'), built.get('bake'), built.get('unowned', False), built.get('maker'),
    ] != [
        entry['actor'],
        [anim, frame],
        atlas_of(entry),
        source['commit'],
        converter,
        drop_of(entry),
        turn_of(entry),
        grounded(entry),
        decimate_of(entry),
        roster.get('blender') if decimate_of(entry) else None,
        bake_of(entry),
        bool(entry.get('buildings')),
        maker if is_made(entry) else None,
    ]:
        sys.exit(f'{name}: models/{name}.glb was built otherwise than roster.json says, or by another converter: build it')
    models[name] = {
        'file': f'models/{name}.glb',
        **({'scale': entry['scale']} if 'scale' in entry else {}),
        'sha256': hashlib.sha256(open(out, 'rb').read()).hexdigest(),
        'extent': built['extent'],
        'from': {
            'actor': entry['actor'],
            'pose': [anim, frame],
            **({'drop': drop_of(entry)} if drop_of(entry) else {}),
            **({'turn': turn_of(entry)} if turn_of(entry) else {}),
            **({'decimate': decimate_of(entry), 'bake': bake_of(entry)} if decimate_of(entry) else {}),
        },
    }

licence = {'name': 'CC BY-SA 3.0', 'url': 'https://creativecommons.org/licenses/by-sa/3.0/'}
manifest = {
    'schema': 1,
    'kind': 'models',
    'id': '0ad-ancient',
    'name': '0 A.D.: ancient units, plants, Wonders and buildings',
    'source': 'hosted',
    # As it's shown wherever the set is: the credit CC BY-SA asks for.
    'licence': {
        **licence,
        'attribution': (
            'Copyright (C) 2009 Wildfire Games. '
            'Adapted from 0 A.D. by Wildfire Games (https://www.wildfiregames.com/), '
            'CC BY-SA 3.0 (https://creativecommons.org/licenses/by-sa/3.0/): '
            'posed, put together, converted and atlased by dom111, some turned and cut at the ground, some simplified, their textures baked afresh, some with their owner\'s colour taken off, and the Norman Conquest\'s with their clothes dyed or painted over, and dressed in parts made by dom111.'
        ),
    },
    'credits': [
        {
            'work': source['name'],
            'author': source['author'],
            'url': source['url'],
            'licence': licence,
            'from': f"{source['repository']} at {source['commit']}",
        }
    ],
    # How big a model is drawn: the 3D map's squares to each of 0 A.D.'s units, a person as tall as the built-in set's.
    #  A tree is drawn by its height (`extent`), as tall as the map's own trees, not at this scale.
    'scale': roster['scale'],
    'models': models,
    'names': {
        'unit': {
            unit: drawn_by[unit] for unit in drawn_by
        },
        'plant': {
            plant: grown_by[plant] for plant in grown_by
        },
        **({'wonder': dict(raised_by)} if raised_by else {}),
        **({'building': dict(built_by)} if built_by else {}),
    },
}

with open(os.path.join(ROOT, 'manifest.json'), 'w') as f:
    f.write(json.dumps(manifest, indent=2) + '\n')

print(
    f'manifest.json: {len(models)} models, {len(manifest["names"]["unit"])} unit types, '
    f'{len(manifest["names"]["plant"])} plants, {len(raised_by)} Wonders, {len(built_by)} buildings'
)
