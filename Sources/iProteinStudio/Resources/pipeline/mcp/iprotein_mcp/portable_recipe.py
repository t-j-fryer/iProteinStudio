"""Inspect the same settings-only recipe shared by the app. Never executes."""
import json
from pathlib import Path

from .common import StudioError

FORMAT = 'iproteinstudio.design-recipe'
INTENTIONS = {'monomer', 'minibinder', 'nanobody', 'smallMolecule', 'motif', 'optimize'}


def inspect(recipe):
    if not isinstance(recipe, dict):
        raise StudioError('Expected a recipe object.')
    try:
        size = len(json.dumps(recipe, allow_nan=False, ensure_ascii=False).encode())
    except (TypeError, ValueError) as exc:
        raise StudioError('Recipe must be valid JSON.') from exc
    fields = {'format', 'schema', 'name', 'intention', 'route', 'settings'}
    if (size > 128 * 1024 or set(recipe) != fields or recipe['format'] != FORMAT
            or type(recipe['schema']) is not int or recipe['schema'] != 1):
        raise StudioError('Choose a version 1 iProteinStudio design recipe of at most 128 KiB.')
    name, intention, route, options = (recipe[key] for key in ('name', 'intention', 'route', 'settings'))
    policy = json.loads((Path(__file__).resolve().parents[1] / 'schemas/portable-workflow-fields.json').read_text())
    if (not isinstance(name, str) or not 0 < len(name.strip().encode()) <= 120
            or any(ord(character) < 32 or 127 <= ord(character) <= 159 for character in name)
            or not isinstance(intention, str) or intention not in INTENTIONS
            or not isinstance(route, str) or route not in policy['routes'] or not isinstance(options, dict)):
        raise StudioError('Invalid recipe title, intention, route or settings.')
    allowed = policy['routes'][route]
    if not set(allowed['required']).issubset(options):
        raise StudioError('Recipe is missing required workflow settings.')

    def number(value, upper, integer=False):
        return type(value) in (int, float) and 0 <= value <= upper and (not integer or int(value) == value)

    def allowed_value(key, value, scalar=False):
        if scalar and (type(value) is bool or number(value, 100_000)):
            return True
        if key in allowed['numeric'] and number(value, policy['upper_limits'].get(key, 4_294_967_295), key in policy['integer_fields']):
            return True
        if key in allowed['switches'] and type(value) is bool:
            return True
        if key in allowed['options'] and isinstance(value, str) and value in allowed['options'][key]:
            return True
        if key in allowed['option_arrays'] and isinstance(value, list) and len(value) <= 128 and all(
                isinstance(item, str) and item in allowed['option_arrays'][key] for item in value):
            return True
        if key in allowed['numeric_arrays'] and isinstance(value, list) and len(value) <= 128 and all(
                number(item, 2000, integer=True) for item in value):
            return True
        if key in allowed['objects'] and isinstance(value, dict) and all(
                field in allowed['objects'][key] and allowed_value(f'{key}.{field}', item, scalar=True)
                for field, item in value.items()):
            return True
        return key in allowed['indexed_numeric_maps'] and isinstance(value, dict) and len(value) <= 2000 and all(
            isinstance(field, str) and field.isascii() and field.isdigit() and 0 < len(field) <= 4
            and str(int(field)) == field and 1 <= int(field) <= 2000 and number(item, 10000, integer=True)
            for field, item in value.items())

    if any(not allowed_value(key, value) for key, value in options.items()):
        raise StudioError('The recipe contains unsupported, private or out-of-range settings.')
    return {'recipe': recipe, 'requires_input_review': True,
            'note': 'Attach target and site-specific inputs and create a fresh supported workflow plan before submission.'}
