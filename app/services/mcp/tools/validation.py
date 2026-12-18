"""Validation des arguments d'un outil contre son inputSchema."""

_JSON_TYPES = {
    "string": lambda v: isinstance(v, str),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
}


def validate_arguments(schema: dict, arguments: dict) -> list[str]:
    """Validation simple d'un inputSchema de type object : champs requis,
    types des propriétés et additionalProperties: false."""

    errors = []
    properties = schema.get("properties", {})

    for field in schema.get("required", []):
        if field not in arguments:
            errors.append(f"Missing required argument: '{field}'")

    for field, value in arguments.items():
        if field not in properties:
            if schema.get("additionalProperties") is False:
                errors.append(f"Unexpected argument: '{field}'")
            continue

        field_schema = properties[field]
        expected = field_schema.get("type")
        check = _JSON_TYPES.get(expected)
        if check and not check(value):
            errors.append(f"Argument '{field}' must be of type {expected}")
            continue

        allowed = field_schema.get("enum")
        if allowed is not None and value not in allowed:
            errors.append(
                f"Argument '{field}' must be one of: " + ", ".join(map(str, allowed))
            )
            continue

        if expected == "array":
            min_items = field_schema.get("minItems")
            if min_items is not None and len(value) < min_items:
                errors.append(
                    f"Argument '{field}' must contain at least {min_items} item(s)"
                )

            item_type = field_schema.get("items", {}).get("type")
            item_check = _JSON_TYPES.get(item_type)
            if item_check:
                for index, item in enumerate(value):
                    if not item_check(item):
                        errors.append(
                            f"Argument '{field}[{index}]' must be of type {item_type}"
                        )

    return errors
