"""Die OpenAPI-Beschreibung von `/v1` (seit 2.10.0, S11).

Von Hand geschrieben und nicht aus dem Code erzeugt: die Beschreibung ist der
Vertrag, der Code muss sich nach ihr richten. `tests/test_api.py` vergleicht
die Felder einer echten Antwort mit den Schemas hier, damit beide nicht
auseinanderlaufen. Englisch, weil sie fuer Programme und deren Entwickler ist.
"""
from __future__ import annotations

from typing import Any

FEHLER = {
    "type": "object",
    "required": ["error"],
    "properties": {"error": {
        "type": "object",
        "required": ["code", "message", "details"],
        "properties": {
            "code": {"type": "string",
                     "description": "Stable machine-readable key, "
                                    "e.g. `schnittstelle_aus`, `feld_text`, "
                                    "`text_leer`, `vorgabe_pflicht_tag`."},
            "message": {"type": "string",
                        "description": "Human-readable message (German)."},
            "details": {"type": "object"},
            "notes": {"type": "array",
                      "items": {"$ref": "#/components/schemas/Note"}},
        },
    }},
}

HINWEIS = {
    "type": "object",
    "required": ["code", "message", "details"],
    "properties": {
        "code": {"type": "string"},
        "message": {"type": "string"},
        "details": {"type": "object"},
    },
}


def _stelle(tags: list[str]) -> dict[str, Any]:
    return {
        "type": "object",
        "required": ["type", "start", "end", "text", "placeholder", "kept",
                     "source", "score", "sensitive"],
        "properties": {
            "type": {"type": "string", "enum": tags},
            "start": {"type": "integer",
                      "description": "Character offset in `original`."},
            "end": {"type": "integer"},
            "text": {"type": "string",
                     "description": "The detected value (clear text)."},
            "placeholder": {"type": ["string", "null"],
                            "description": "E.g. `[NAME_1]`; null when kept."},
            "kept": {"type": "boolean",
                     "description": "True when the type was listed in `keep`."},
            "source": {"type": "string",
                       "description": "Which stage found it: pattern, model, "
                                      "rule, propagation."},
            "score": {"type": ["number", "null"]},
            "sensitive": {"type": "boolean",
                          "description": "Particularly sensitive personal "
                                         "data under the Swiss FADP."},
        },
    }


def beschreibung(version: str, tags: list[str]) -> dict[str, Any]:
    eingabe = {
        "type": "object",
        "required": ["text"],
        "properties": {
            "text": {"type": "string"},
            "keep": {"type": "array", "items": {"type": "string", "enum": tags},
                     "description": "Entity types to leave in clear text. "
                                    "Omitted: the user's saved preferences "
                                    "apply. Empty list: mask everything."},
            "dictionary": {"type": "boolean", "default": True,
                           "description": "Return a mapping for /v1/unmask. "
                                          "False: same placeholders, no "
                                          "mapping."},
            "rules": {"type": "boolean", "default": True,
                      "description": "Apply the user's own rules."},
            "allow_sensitive": {"type": "boolean", "default": False,
                                "description": "Required to `keep` a "
                                               "particularly sensitive type."},
        },
    }
    datei = {
        "type": "object",
        "properties": {
            "file": {"type": "string", "format": "binary",
                     "description": "One file: txt, md, csv, pdf, docx, xlsx, "
                                    "pptx, odt, eml, msg, …"},
            "keep": {"type": "string",
                     "description": "JSON list or space/comma separated."},
            "dictionary": {"type": "string", "enum": ["true", "false"]},
            "rules": {"type": "string", "enum": ["true", "false"]},
            "allow_sensitive": {"type": "string", "enum": ["true", "false"]},
        },
    }
    koerper = {"required": True, "content": {
        "application/json": {"schema": eingabe},
        "multipart/form-data": {"schema": datei},
    }}
    fehler = {
        "description": "Error",
        "content": {"application/json": {
            "schema": {"$ref": "#/components/schemas/Error"}}},
    }
    fehlerfaelle = {"400": fehler, "401": fehler, "403": fehler, "413": fehler}
    notes = {"type": "array", "items": {"$ref": "#/components/schemas/Note"}}
    stellen = {"type": "array", "items": {"$ref": "#/components/schemas/Entity"}}

    def ok(schema: dict[str, Any]) -> dict[str, Any]:
        return {"200": {"description": "OK", "content": {
            "application/json": {"schema": schema}}}, **fehlerfaelle}

    return {
        "openapi": "3.1.0",
        "info": {
            "title": "MASCHERA API",
            "version": version,
            "description": (
                "Local pseudonymisation of Swiss documents (de/fr/it/en). "
                "Masks personal data with placeholders such as `[NAME_1]` "
                "and restores them from the mapping. Nothing is stored: the "
                "mapping travels with the response and comes back with "
                "/v1/unmask.\n\n"
                "Desktop app: off by default. Turn it on under Settings, "
                "«API for other programs», and send the key as "
                "`Authorization: Bearer msk_…`. Server image: access is "
                "decided by the login proxy in front of it."),
            "license": {"name": "AGPL-3.0-or-later"},
        },
        "servers": [{"url": "/"}],
        "components": {
            "securitySchemes": {"schluessel": {
                "type": "http", "scheme": "bearer",
                "description": "Desktop app only; key from Settings."}},
            "schemas": {"Error": FEHLER, "Note": HINWEIS,
                        "Entity": _stelle(tags)},
        },
        "security": [{"schluessel": []}],
        "paths": {
            "/v1/mask": {"post": {
                "summary": "Mask a text or a file",
                "requestBody": koerper,
                "responses": ok({
                    "type": "object",
                    "required": ["masked", "original", "entities", "mapping",
                                 "notes", "stats"],
                    "properties": {
                        "masked": {"type": "string"},
                        "original": {"type": "string",
                                     "description": "The input as processed "
                                     "(blank lines collapsed); offsets refer "
                                     "to it."},
                        "entities": stellen,
                        "mapping": {"type": "object",
                                    "additionalProperties": {"type": "string"},
                                    "description": "Placeholder -> clear "
                                    "text. Keep it local."},
                        "notes": notes,
                        "stats": {"type": "object", "properties": {
                            "characters": {"type": "integer"},
                            "masked_characters": {"type": "integer"},
                            "entities": {"type": "integer"},
                            "mapping_entries": {"type": "integer"},
                            "duration_ms": {"type": "integer"}}},
                    }}),
            }},
            "/v1/analyze": {"post": {
                "summary": "Find personal data without masking",
                "requestBody": koerper,
                "responses": ok({
                    "type": "object",
                    "required": ["text", "entities", "notes"],
                    "properties": {"text": {"type": "string"},
                                   "entities": stellen, "notes": notes}}),
            }},
            "/v1/unmask": {"post": {
                "summary": "Put the clear text back",
                "requestBody": {"required": True, "content": {
                    "application/json": {"schema": {
                        "type": "object", "required": ["text", "mapping"],
                        "properties": {
                            "text": {"type": "string"},
                            "mapping": {"type": "object",
                                        "additionalProperties":
                                            {"type": "string"}}}}}}},
                "responses": ok({
                    "type": "object",
                    "required": ["text", "replaced", "not_found", "notes"],
                    "properties": {
                        "text": {"type": "string"},
                        "replaced": {"type": "integer"},
                        "not_found": {"type": "array",
                                      "items": {"type": "string"},
                                      "description": "Placeholders in the "
                                      "text that are not in the mapping, e.g. "
                                      "rewritten by a language model."},
                        "notes": notes}}),
            }},
            "/v1/status": {"get": {
                "summary": "Version, model, entity types",
                "responses": ok({
                    "type": "object",
                    "required": ["service", "version", "api", "model",
                                 "entity_types"],
                    "properties": {
                        "service": {"const": "maschera"},
                        "version": {"type": "string"},
                        "api": {"const": 1},
                        "model": {"type": "boolean"},
                        "entity_types": {"type": "array",
                                         "items": {"type": "string"}}}}),
            }},
            "/v1/openapi.json": {"get": {
                "summary": "This description",
                "responses": {"200": {"description": "OpenAPI 3.1"}},
            }},
        },
    }
