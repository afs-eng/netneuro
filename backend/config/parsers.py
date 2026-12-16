from io import BytesIO

from rest_framework.exceptions import APIException
from rest_framework.parsers import JSONParser

MAX_JSON_BYTES = 512 * 1024


class JSONBodyTooLarge(APIException):
    status_code = 413
    default_detail = 'O conteúdo JSON excede o limite de 512 KiB.'
    default_code = 'json_body_too_large'


class BoundedJSONParser(JSONParser):
    def parse(self, stream, media_type=None, parser_context=None):
        # Limita os bytes lidos antes de decodificar JSON, inclusive sem Content-Length.
        body = stream.read(MAX_JSON_BYTES + 1)
        if len(body) > MAX_JSON_BYTES:
            raise JSONBodyTooLarge()
        return super().parse(BytesIO(body), media_type, parser_context)
