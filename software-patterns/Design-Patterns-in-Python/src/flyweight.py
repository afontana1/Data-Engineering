"""Share immutable genetic patterns across many family members."""

from dataclasses import dataclass
from functools import cache


@dataclass(frozen=True, slots=True)
class GeneticPattern:
    code: str

    @property
    def description(self) -> str:
        return f"ComplexPattern[{self.code}]"


@cache
def pattern_for(code: str) -> GeneticPattern:
    return GeneticPattern(code)


@dataclass(frozen=True, slots=True)
class FamilyMember:
    name: str
    family_id: int
    genetics: GeneticPattern

    @classmethod
    def create(cls, name: str, family_id: int, gene_code: str) -> "FamilyMember":
        return cls(name, family_id, pattern_for(gene_code))


if __name__ == "__main__":
    members = [
        FamilyMember.create("a", 1, "ATAG"),
        FamilyMember.create("a", 2, "AAGT"),
        FamilyMember.create("b", 1, "ATAG"),
    ]
    for member in members:
        print(member.name, member.genetics.description)
    print(members[0].genetics is members[2].genetics)
