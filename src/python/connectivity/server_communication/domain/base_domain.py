import json

from dataclasses import asdict, dataclass


@dataclass
class BaseDomain:
    def to_json(self) -> str:
        data_dict = asdict(self)
        camel_case_dict = self._convert_dict(data_dict)
        return json.dumps(camel_case_dict)

    def _convert_dict(self, obj):
        if isinstance(obj, dict):
            return {
                self._snake_to_camel(key): self._convert_dict(value) 
                for key, value in obj.items()
            }
        elif isinstance(obj, list):
            return [self._convert_dict(element) for element in obj]
        else:
            return obj

    def _snake_to_camel(self, input: str) -> str:
        camel_cased = "".join(word.capitalize() for word in input.split("_"))
        if camel_cased:
            return camel_cased[0].lower() + camel_cased[1:]
        else:
            return camel_cased