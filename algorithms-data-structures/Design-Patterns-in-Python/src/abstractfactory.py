"""Create matching pets and food through interchangeable factories."""

import random
from typing import Protocol


class Pet(Protocol):
    def speak(self) -> str: ...


class PetFactory(Protocol):
    def get_pet(self) -> Pet: ...
    def get_food(self) -> str: ...


class Dog:
    def speak(self) -> str:
        return "woof"

    def __str__(self) -> str:
        return "Dog"


class Cat:
    def speak(self) -> str:
        return "meow"

    def __str__(self) -> str:
        return "Cat"


class DogFactory:
    def get_pet(self) -> Dog:
        return Dog()

    def get_food(self) -> str:
        return "dog food"


class CatFactory:
    def get_pet(self) -> Cat:
        return Cat()

    def get_food(self) -> str:
        return "cat food"


class PetShop:
    def __init__(self, factory: PetFactory) -> None:
        self.factory = factory

    def show_pet(self) -> None:
        pet = self.factory.get_pet()
        print(f"This is a lovely {pet}")
        print(f"It says {pet.speak()}")
        print(f"It eats {self.factory.get_food()}")


def get_factory(rng: random.Random | None = None) -> PetFactory:
    chooser = rng if rng is not None else random
    return chooser.choice((DogFactory, CatFactory))()


if __name__ == "__main__":
    for _ in range(3):
        PetShop(get_factory()).show_pet()
        print("=" * 10)
