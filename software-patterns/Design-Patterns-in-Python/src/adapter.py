"""Object and stream adapters."""

from typing import TextIO


class Adaptee:
    def specific_request(self) -> str:
        return "Adaptee"


class Adapter:
    def __init__(self, adaptee: Adaptee) -> None:
        self.adaptee = adaptee

    def request(self) -> str:
        return self.adaptee.specific_request()


class UppercasingWriter:
    """Adapt a text stream's write operation while retaining stream ownership outside."""

    def __init__(self, stream: TextIO) -> None:
        self.stream = stream

    def write(self, text: str) -> int:
        return self.stream.write(text.upper())


if __name__ == "__main__":
    from io import StringIO

    print(Adapter(Adaptee()).request())
    buffer = StringIO()
    UppercasingWriter(buffer).write("hello")
    print(buffer.getvalue())
