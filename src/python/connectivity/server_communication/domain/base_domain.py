import json

from dataclasses import asdict, dataclass


@dataclass
class BaseDomain:
    def to_json(self) -> str:
        return json.dumps(self._to_dict_with_camel_case_keys())

    def _to_dict_with_camel_case_keys(self) -> dict:
        return {
            self._snake_to_camel(key): value
            for key, value in asdict(self).items()
        }

    def _snake_to_camel(self, input: str) -> str:
        camel_cased = "".join(word.capitalize() for word in input.split("_"))
        if camel_cased:
            return camel_cased[0].lower() + camel_cased[1:]
        else:
            return camel_cased