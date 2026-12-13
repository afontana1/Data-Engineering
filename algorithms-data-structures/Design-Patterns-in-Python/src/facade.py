"""A computer facade coordinates its hardware components."""

from dataclasses import dataclass, field


class CPU:
    def freeze(self) -> None:
        print("CPU frozen")

    def jump(self, position: int) -> None:
        print(f"CPU jumped to {position}")

    def execute(self) -> None:
        print("CPU executing")


class Memory:
    def load(self, position: int, data: bytes) -> None:
        print(f"Loaded {len(data)} bytes at {position}")


class HardDrive:
    def read(self, lba: int, size: int) -> bytes:
        print(f"Reading {size} bytes from block {lba}")
        return bytes(size)


@dataclass
class Computer:
    cpu: CPU = field(default_factory=CPU)
    memory: Memory = field(default_factory=Memory)
    hard_drive: HardDrive = field(default_factory=HardDrive)

    def start(self) -> None:
        self.cpu.freeze()
        self.memory.load(0, self.hard_drive.read(0, 1024))
        self.cpu.jump(10)
        self.cpu.execute()


if __name__ == "__main__":
    Computer().start()
