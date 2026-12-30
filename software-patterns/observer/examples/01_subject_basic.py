from observer_core import Observer, Subject


class PrintObserver(Observer):
    def update(self, *new_state):
        print(f"{self.name} got state: {new_state}")


def main():
    subject = Subject(name="DemoSubject")
    a = PrintObserver(name="A")
    b = PrintObserver(name="B")

    subject.subscribe(a)
    subject.subscribe(b)
    subject.publish("value-changed", 42)


if __name__ == "__main__":
    main()
