"""Build the standalone "Mdluex" vendor profile for Orca-based slicers.

The Mdluex presets in profiles/Klipper and profiles/Marlin inherit from Orca's
"Prusa MK3S" system presets, which only exist in Orca Slicer. This script asks
Orca Slicer (command line) to resolve every preset into its full list of
settings, then writes a vendor profile that depends on nothing else:

    profiles/vendor/Mdluex.json
    profiles/vendor/Mdluex/            machine/, process/, filament/,
                                       printer picture, bed model, bed texture

Bambu Studio, Anycubic Slicer Next, Orca Slicer and other Orca/Bambu-based
slicers can load it as a normal printer brand ("Mdluex" -> "Mdluex i3").

Run on Windows with Orca Slicer installed:   python profiles/tools/build_vendor.py
"""
import glob
import json
import math
import os
import shutil
import struct
import subprocess
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # .../profiles
ORCA = r'C:\Program Files\OrcaSlicer\orca-slicer.exe'
ORCA_DATA = os.path.join(os.environ['APPDATA'], 'OrcaSlicer')
OUT = os.path.join(ROOT, 'vendor')
VENDOR = 'Mdluex'
MODEL = 'Mdluex i3'   # file prefix of the shared bed model / texture
# One printer model per firmware: Orca's printer list shows one entry per model and nozzle,
# so two presets on the same model would hide one of them.
MODELS = {'Mdluex i3 Klipper 0.4 nozzle': 'Mdluex i3 Klipper', 'Mdluex i3 Marlin 0.4 nozzle': 'Mdluex i3 Marlin'}
VERSION = '01.04.00.00'

MACHINES = {   # vendor preset name -> source preset in this repo
    'Mdluex i3 Klipper 0.4 nozzle': os.path.join(ROOT, 'Klipper', 'printer', 'Mdluex MK3S - Klipper 0.4 nozzle.json'),
    'Mdluex i3 Marlin 0.4 nozzle': os.path.join(ROOT, 'Marlin', 'printer', 'Mdluex MK3S - Marlin 0.4 nozzle.json'),
}
FILAMENT_SRC = os.path.join(ROOT, 'Klipper', 'filament', 'Generic PLA @Mdluex.json')
FILAMENT = 'Mdluex PLA @Mdluex i3'
PROCESS_DIR = os.path.join(ROOT, 'Klipper', 'process')
DEFAULT_PROCESS = '0.20mm Speed @Mdluex i3'

# Keys that only describe a preset, never copied from the resolved settings.
META = {'name', 'inherits', 'from', 'setting_id', 'instantiation', 'is_custom_defined', 'version', 'type',
        'print_settings_id', 'printer_settings_id', 'filament_settings_id', 'different_settings_to_system',
        'compatible_printers', 'compatible_printers_condition', 'compatible_prints', 'compatible_prints_condition',
        'inherits_group', 'print_compatible_printers', 'filament_ids', 'bed_custom_model', 'bed_custom_texture',
        'printer_model', 'printer_variant', 'default_print_profile', 'default_filament_profile',
        'upward_compatible_machine', 'filament_vendor', 'filament_id', 'curr_bed_type', 'filament_colour',
        'flush_volumes_matrix', 'flush_volumes_vector', 'filament_map', 'filament_self_index', 'extruder_ams_count'}


def cube_stl(path):
    v = [(0, 0, 0), (20, 0, 0), (20, 20, 0), (0, 20, 0), (0, 0, 20), (20, 0, 20), (20, 20, 20), (0, 20, 20)]
    f = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
    b = bytearray(80) + struct.pack('<I', len(f))
    for t in f:
        b += struct.pack('<3f', 0, 0, 0) + b''.join(struct.pack('<3f', *v[i]) for i in t) + b'\0\0'
    open(path, 'wb').write(b)


def stage(src, kind, tmp):
    """Orca's command line only resolves presets that are installed in Orca's user folder
    (it looks them up by name), so use the installed copy and check it matches the repo."""
    inst = os.path.join(ORCA_DATA, 'user', 'default', kind, os.path.basename(src))
    if not os.path.exists(inst):
        raise SystemExit(f'Not installed in Orca Slicer: {inst}\nImport the .orca_printer bundle first.')
    if json.load(open(inst, encoding='utf-8')) != json.load(open(src, encoding='utf-8')):
        raise SystemExit(f'Installed preset differs from the repo:\n  {inst}\n  {src}\nRe-import the bundle or copy the repo file over it.')
    return inst


def resolve(machine_json, process_json, tmp):
    """Full settings Orca uses for machine + process + filament."""
    out = tempfile.mkdtemp(dir=tmp)
    r = subprocess.run([ORCA, '--datadir', ORCA_DATA, '--slice', '0',
                        '--load-settings', stage(machine_json, 'machine', tmp) + ';' + stage(process_json, 'process', tmp),
                        '--load-filaments', stage(FILAMENT_SRC, 'filament', tmp), '--outputdir', out, '--export-3mf', 'p.3mf',
                        os.path.join(tmp, 'cube.stl')], capture_output=True, text=True)
    bad = [l for l in (r.stdout + r.stderr).splitlines() if 'not valid' in l]
    if bad:
        raise SystemExit('Orca reported invalid values:\n' + '\n'.join(bad))
    if not os.path.exists(os.path.join(out, 'p.3mf')):
        raise SystemExit('Orca could not resolve the presets:\n' + (r.stdout + r.stderr)[-2000:])
    return json.loads(zipfile.ZipFile(os.path.join(out, 'p.3mf')).read('Metadata/project_settings.config'))


def key_types():
    """machine / process / filament key sets, taken from vendor profiles of installed slicers
    plus the keys our own presets set."""
    sets = {'machine': set(), 'process': set(), 'filament': set()}
    ap = os.environ['APPDATA']
    roots = [os.path.join(ap, 'BambuStudio', 'system'), os.path.join(ap, 'AnycubicSlicerNext', 'system'),
             r'C:\Program Files\Bambu Studio\resources\profiles', r'C:\Program Files\AnycubicSlicerNext\resources\profiles']
    for r in roots:
        for kind in sets:
            for p in glob.glob(os.path.join(r, '*', kind, '**', '*.json'), recursive=True):
                try:
                    d = json.load(open(p, encoding='utf-8'))
                except Exception:
                    continue
                if isinstance(d, dict):
                    sets[kind].update(d.keys())
    for kind, files in (('machine', MACHINES.values()), ('filament', [FILAMENT_SRC]),
                        ('process', glob.glob(os.path.join(PROCESS_DIR, '*.json')))):
        for p in files:
            sets[kind].update(json.load(open(p, encoding='utf-8')).keys())
    return sets


def pick(cfg, keys):
    return {k: v for k, v in sorted(cfg.items()) if k in keys and k not in META}


FILES = {}   # relative path -> preset dict, written once per slicer family
NOZZLE_OF = {}   # relative path -> nozzle diameter (for converting % line widths to mm)


def write(rel, data):
    FILES[rel] = data


def dump(base, rel, data):
    p = os.path.join(base, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


def full_bed_texture(bed):
    """Texture for slicers that stretch it over the bed model's outline (Bambu Studio, Anycubic):
    the PEI sheet is 230 x 239.23 mm (front tab included); the printable area starts 10 mm from the back edge.
    These slicers draw their own grid over the printable area, so this texture carries only the logo."""
    src = open(os.path.join(bed, 'Mdluex_i3_texture.svg'), encoding='utf-8').read()
    body = src[src.index('>', src.index('<svg')) + 1:src.rindex('</svg>')]
    grid_start = body.find('<g opacity="0.55">')
    if grid_start >= 0:
        body = body[:grid_start] + body[body.index('</g>', grid_start) + 4:]
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2300 2392.3">\n'
            '<g transform="translate(0,100)">' + body + '</g>\n</svg>\n')


def bambu_known_values():
    """Keys and values Bambu Studio's own profiles use (to find settings Bambu Studio cannot read)."""
    root = os.path.join(os.environ['APPDATA'], 'BambuStudio', 'system')
    if not os.path.isdir(root):
        return None
    seen = {}
    for p in glob.glob(os.path.join(root, '**', '*.json'), recursive=True):
        if os.sep + VENDOR in p:
            continue
        try:
            d = json.load(open(p, encoding='utf-8'))
        except Exception:
            continue
        if isinstance(d, dict):
            for k, v in d.items():
                for x in (v if isinstance(v, list) else [v]):
                    seen.setdefault(k, set()).add(str(x))
    return seen


# ---- Bambu Studio variant ------------------------------------------------------------------
# Bambu Studio refuses the whole brand when a single value has a format it does not know.
# Only these known differences are changed; every other setting is kept as it is.
BAMBU_CONVERT = {                       # Orca value -> Bambu Studio value
    'enable_arc_fitting': {'disabled': '0', 'enabled': '1'},
    'fuzzy_skin': {'disabled_fuzzy': 'none'},
    'support_ironing_pattern': {'rectilinear': 'zig-zag'},
    'sparse_infill_pattern': {'crosshatch': 'grid'},
    'gcode_flavor': {'klipper': 'marlin', 'marlin2': 'marlin'},     # Klipper accepts Marlin's M204 too
    'printer_structure': {'undefine': 'i3'},
    'best_object_pos': {'0.5,0.5': '0.5x0.5'},
    'support_style': {'organic': 'tree_hybrid'},
}
BAMBU_DROP = {                          # left to Bambu Studio's own default
    'seam_slope_type',                  # Orca scarf seam
    'top_color_penetration_layers', 'bottom_color_penetration_layers',   # Bambu rejects 0
}
BAMBU_KEEP = {                          # Bambu Studio's own profiles never set these, but it reads them
    'print_host', 'print_host_webui', 'host_type', 'printhost_apikey', 'printhost_cafile',
    'printhost_ssl_ignore_revoke', 'printhost_authorization_type', 'printhost_user', 'printhost_password',
    'printhost_port'}
META_KEEP = {'type', 'name', 'from', 'setting_id', 'instantiation', 'compatible_printers',
             'compatible_printers_condition', 'printer_model', 'printer_variant', 'default_print_profile',
             'default_filament_profile', 'filament_id', 'filament_vendor', 'model_id', 'machine_tech', 'family',
             'bed_model', 'bed_texture', 'hotend_model', 'default_materials', 'nozzle_diameter'}


def bambu_safe(d, seen, nozzle):
    out = {}
    for k, v in d.items():
        if k in META_KEEP or k in BAMBU_KEEP:
            out[k] = v
            continue
        if k in BAMBU_DROP or k not in seen:
            continue                     # not a Bambu Studio setting
        vals = v if isinstance(v, list) else [v]
        if k in BAMBU_CONVERT:
            vals = [BAMBU_CONVERT[k].get(x, x) for x in vals]
        elif k.endswith('line_width') and all(isinstance(x, str) and x.endswith('%') for x in vals):
            vals = [f'{nozzle * float(x[:-1]) / 100:.3f}'.rstrip('0').rstrip('.') for x in vals]   # % -> mm
        elif k.endswith('_density') and all(isinstance(x, str) and x.endswith('%') for x in vals) \
                and not any(y.endswith('%') for y in seen[k]):
            vals = [x[:-1] for x in vals]
        elif k.startswith('filament_') and any(x == 'nil' for x in vals) and 'nil' not in seen[k]:
            continue
        out[k] = vals if isinstance(v, list) else vals[0]
    return out


# ---- nozzle variants -----------------------------------------------------------------------
# The 0.4 mm processes are the tested ones. The other nozzles reuse them with layer heights for that
# nozzle (multiples of 0.04 mm = one full step of the TR8x8 Z screw, at most 75 % of the nozzle).
# Line widths are in % of the nozzle, so they scale by themselves.
NOZZLES = {     # 0.4 first: it is the default nozzle in every slicer
    '0.4': None,   # tested processes, unchanged
    '0.25': {'first_layer': '0.16', 'max_layer': '0.18', 'default': '0.12mm Standard',
             'processes': [('0.08mm Fine', '0.12mm Fine'), ('0.12mm Standard', '0.16mm Quality'),
                           ('0.16mm Draft', '0.20mm Standard')]},
    '0.6': {'first_layer': '0.32', 'max_layer': '0.45', 'default': '0.24mm Standard',
            'processes': [('0.24mm Standard', '0.20mm Standard'), ('0.32mm Speed', '0.24mm Speed'),
                          ('0.40mm Draft', '0.28mm Speed')]},
    '0.8': {'first_layer': '0.40', 'max_layer': '0.6', 'default': '0.32mm Standard',
            'processes': [('0.32mm Standard', '0.20mm Standard'), ('0.40mm Speed', '0.24mm Speed'),
                          ('0.48mm Draft', '0.28mm Speed')]},
}
DEFAULT_PLATE = 'Textured PEI Plate'
# Orca-based slicers other than Orca itself (Anycubic Slicer Next ...) show Orca's newer
# "disabled_fuzzy" as an enabled fuzzy skin option; "none" is the value their own profiles use.
COMPAT_CONVERT = {'fuzzy_skin': {'disabled_fuzzy': 'none'}}
HOST = {'host_type': 'octoprint', 'print_host': 'http://mdluexi3.local:7125',   # Moonraker (Octoprint API)
        'print_host_webui': 'http://mdluexi3.local'}                           # Mainsail


def nozzle_list(v, n):
    return [n for _ in v] if isinstance(v, list) else n


def main():
    tmp = tempfile.mkdtemp()
    cube_stl(os.path.join(tmp, 'cube.stl'))
    types = key_types()
    for p in sorted(glob.glob(os.path.join(OUT, '**', '*'), recursive=True), reverse=True):
        if os.path.isfile(p):
            os.remove(p)

    process_files = sorted(glob.glob(os.path.join(PROCESS_DIR, '*.json')))
    vendor = {'name': VENDOR, 'version': VERSION, 'force_update': '0',
              'description': 'Mdluex i3 (Prusa i3 MK3S clone, Bowden, Klipper or Marlin)',
              'machine_model_list': [{'name': m, 'sub_path': f'machine/{m}.json'} for m in MODELS.values()],
              'process_list': [], 'filament_list': [], 'machine_list': []}
    NOZZLE_OF.clear()

    def mname(base_name, nozzle):            # 'Mdluex i3 Klipper 0.4 nozzle' -> '... 0.6 nozzle'
        return base_name.replace(' 0.4 nozzle', f' {nozzle} nozzle')

    all_machines = [mname(b, n) for n in NOZZLES for b in MACHINES]

    # machines: one per firmware and nozzle
    first_cfg = None
    i = 0
    for base_name, src in MACHINES.items():
        cfg = resolve(src, process_files[0], tmp)
        first_cfg = first_cfg or cfg
        for nozzle, spec in NOZZLES.items():
            name = mname(base_name, nozzle)
            default = DEFAULT_PROCESS if spec is None else f"{spec['default']} @Mdluex i3 {nozzle} nozzle"
            m = {'type': 'machine', 'name': name, 'from': 'system', 'setting_id': f'MDLX_M{i:02d}',
                 'instantiation': 'true', 'printer_model': MODELS[base_name], 'printer_variant': nozzle,
                 'default_print_profile': default, 'default_filament_profile': [FILAMENT]}
            m.update(pick(cfg, types['machine']))
            m['printer_notes'] = ''          # Prusa's keywords made Orca list the Prusa @MK3S processes
            m['default_bed_type'] = DEFAULT_PLATE
            if 'Klipper' in base_name:
                m.update(HOST)               # Marlin has no Moonraker: keep its own (empty) host
            if spec is not None:
                m['nozzle_diameter'] = nozzle_list(m['nozzle_diameter'], nozzle)
                m['max_layer_height'] = nozzle_list(m['max_layer_height'], spec['max_layer'])
            write(f'{VENDOR}/machine/{name}.json', m)
            NOZZLE_OF[f'{VENDOR}/machine/{name}.json'] = float(nozzle)
            vendor['machine_list'].append({'name': name, 'sub_path': f'machine/{name}.json'})
            i += 1

    # processes (same for Klipper and Marlin)
    first_machine = list(MACHINES.values())[0]
    resolved = {}
    for src in process_files:
        resolved[os.path.basename(src)[:-5].replace(' @Mdluex', '')] = resolve(first_machine, src, tmp)
    i = 0
    for nozzle, spec in NOZZLES.items():
        compat = [mname(b, nozzle) for b in MACHINES]
        if spec is None:
            items = [(k, k, None) for k in resolved]
        else:
            items = [(new, base, new.split('mm')[0]) for new, base in spec['processes']]
        for new, base, layer in items:
            name = f'{new} @Mdluex i3' + ('' if spec is None else f' {nozzle} nozzle')
            p = {'type': 'process', 'name': name, 'from': 'system', 'setting_id': f'MDLX_P{i:02d}',
                 'instantiation': 'true', 'compatible_printers': compat, 'compatible_printers_condition': ''}
            p.update(pick(resolved[base], types['process'] - types['machine']))
            if layer is not None:
                # support gap: at least 0.3 mm, rounded up to whole layers (Default style rounds to layers)
                gap = f'{round(max(1, math.ceil(round(0.3 / float(layer), 6))) * float(layer) + 1e-9, 2):g}'
                p.update({'layer_height': layer, 'initial_layer_print_height': spec['first_layer'],
                          'support_top_z_distance': gap, 'support_bottom_z_distance': gap})
            rel = f'{VENDOR}/process/{name}.json'
            write(rel, p)
            NOZZLE_OF[rel] = float(nozzle)
            vendor['process_list'].append({'name': name, 'sub_path': f'process/{name}.json'})
            i += 1
    machine_names = all_machines

    # filament
    f = {'type': 'filament', 'name': FILAMENT, 'from': 'system', 'setting_id': 'MDLX_F00',
         'filament_id': 'MDLX01', 'instantiation': 'true', 'filament_vendor': ['Generic'],
         'compatible_printers': machine_names, 'compatible_printers_condition': ''}
    fil = pick(first_cfg, types['filament'] - types['machine'] - types['process'])
    # Orca keeps one value per extruder variant (Direct Drive / Bowden, Standard / High Flow ...).
    # They are all the same here; keep a single value like a normal vendor profile.
    n = len(fil.get('filament_extruder_variant', []))
    if n > 1:
        for k, v in fil.items():
            if isinstance(v, list) and len(v) == n:
                if len(set(map(str, v))) > 1 and k != 'filament_extruder_variant':
                    raise SystemExit(f'{k} differs between extruder variants: {v}')
                fil[k] = v[:1]
    f.update(fil)
    write(f'{VENDOR}/filament/{FILAMENT}.json', f)
    vendor['filament_list'].append({'name': FILAMENT, 'sub_path': f'filament/{FILAMENT}.json'})

    # printer model, picture, bed
    for model in MODELS.values():
        write(f'{VENDOR}/machine/{model}.json', {
            'type': 'machine_model', 'name': model, 'model_id': model.replace(' ', '-'),
            'nozzle_diameter': ';'.join(NOZZLES),
            'machine_tech': 'FFF', 'family': VENDOR, 'bed_model': f'{MODEL}_bed.stl',
            'bed_texture': f'{MODEL}_texture.svg', 'hotend_model': '', 'default_materials': FILAMENT,
            'default_bed_type': DEFAULT_PLATE})
    write(f'{VENDOR}.json', vendor)

    families = {'orca': FILES,
                'compat': {rel: {k: (COMPAT_CONVERT[k].get(v, v) if k in COMPAT_CONVERT and isinstance(v, str) else v)
                                 for k, v in d.items()} for rel, d in FILES.items()}}
    bambu = bambu_known_values()
    if bambu:
        families['bambu'] = {rel: bambu_safe(d, bambu, NOZZLE_OF.get(rel, 0.4))
                             if 'type' in d and d['type'] != 'machine_model' else d
                             for rel, d in FILES.items()}
    else:
        print('Bambu Studio not installed: skipping the Bambu Studio variant')
    bed = os.path.join(ROOT, 'bed')
    for fam, files in families.items():
        base = os.path.join(OUT, fam)
        for rel, d in files.items():
            dump(base, rel, d)
        sub = os.path.join(base, VENDOR)
        for model in MODELS.values():
            shutil.copy(os.path.join(bed, 'Mdluex_i3_cover.png'), os.path.join(sub, f'{model}_cover.png'))
        shutil.copy(os.path.join(bed, 'Mdluex_i3_bed.stl'), os.path.join(sub, f'{MODEL}_bed.stl'))
        # Orca maps the bed texture onto the printable area; Bambu Studio / Anycubic stretch it over
        # the whole bed model. The installer copies the right one to "<model>_texture.svg".
        shutil.copy(os.path.join(bed, 'Mdluex_i3_texture.svg'), os.path.join(sub, f'{MODEL}_texture.svg'))
        open(os.path.join(sub, f'{MODEL}_texture_full_bed.svg'), 'w', encoding='utf-8').write(full_bed_texture(bed))
        # Bambu Studio shows printer pictures from resources/images/printer_preview_<model_id>.png (104 px);
        # the installer copies this one there for each Mdluex printer model.
        from PIL import Image
        Image.open(os.path.join(bed, 'Mdluex_i3_cover.png')).resize((104, 104), Image.LANCZOS).save(
            os.path.join(sub, f'{MODEL}_preview_104.png'))
        print('Vendor written to', base)
    for k in ('machine_list', 'process_list', 'filament_list'):
        print(' ', k, [x['name'] for x in vendor[k]])


if __name__ == '__main__':
    main()
