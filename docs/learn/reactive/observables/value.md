# Observable Value

&emsp;&emsp;The `ObservableValue` class is a value-centric `Observable` subclass that encapsulates a value and provides a mechanism for streaming its changes over time.

&emsp;&emsp;With the `ObservableValue` class, you can turn any Python value into a push-based observable and subscribe to it to receive notifications of all its mutations as they occur, including valid and invalid ones, as well as value resets.

## Declaration

&emsp;&emsp;In order to define an `ObservableValue`, you simply have to create an instance of the class with an initial `seed` value and, optionally, a series of `validators` to enforce rules on future updates.

```Python linenums="1" hl_lines="3"
from pyventus.reactive import ObservableValue

obsv = ObservableValue[int](seed=0)  # (1)!
```

1.  &emsp;&emsp;Validators do not apply to the `seed` value, neither upon instantiation nor during resets.

    ```Python linenums="1" hl_lines="4 10 13"
    from pyventus.reactive import ObservableValue


    def validate_natural_number(value: object) -> None:
        if not isinstance(value, int) or value < 0:
            raise ValueError(f"{value!r} is not a natural number")


    obsv = ObservableValue[int](
        seed=-1, validators=[validate_natural_number]
    )

    obsv.clear_value()
    ```

## Signal Triggering

&emsp;&emsp;Every observable emits three types of signals to communicate with its subscribers, and `ObservableValue` translates state mutations and validation outcomes directly into those signals.

- **Next:** This signal is triggered whenever a valid value is set through the `set_value()` method. A value is deemed valid if it passes all configured `validators` or if no validators are present.

    ```Python linenums="1" hl_lines="5 8-10"
    from pyventus.reactive import ObservableValue

    obsv = ObservableValue[int](seed=-1)
    obsv.subscribe(
        next_callback=lambda val: print(f"Next: {val}"),
    )

    obsv.set_value(0)  # (1)!
    obsv.set_value(1)
    obsv.set_value(2)
    ```

    1. &emsp;&emsp;The `get_value()` method can be called at any time to retrieve the observable’s current value.

        ```Python linenums="1" hl_lines="1"
        obsv.get_value(lambda value: print(f"Current value: {value}"))
        ```

- **Error:** This signal is triggered whenever an invalid value is set through the `set_value()` method. A value is deemed invalid if any of the configured `validators` raises an exception. Both the value and the exception are stored for later retrieval.

    ```Python linenums="1" hl_lines="4-6 9 12 16"
    from pyventus.reactive import ObservableValue


    def validate_natural_number(value: object) -> None:
        if not isinstance(value, int) or value < 0:
            raise ValueError(f"{value!r} is not a natural number")


    obsv = ObservableValue[int](seed=-1, validators=[validate_natural_number])
    obsv.subscribe(
        next_callback=lambda val: print(f"Next: {val}"),
        error_callback=lambda err: print(f"Error: {err}"),
    )

    obsv.set_value(0)
    obsv.set_value(-7)  # (1)!
    obsv.set_value(2)
    ```

    1. &emsp;&emsp;The observable’s current error and the value that caused it can be retrieved at any time using `get_error()` and `get_value()`, respectively.

        ```Python linenums="1" hl_lines="1 2"
        obsv.get_error(lambda error: print(f"Validation error: {error}"))
        obsv.get_value(lambda value: print(f"Value that caused the error: {value}"))
        ```

- **Complete:** This signal is triggered whenever the value is cleared and reset to its initial `seed` state through the `clear_value()` method.

    ```Python linenums="1" hl_lines="13 18"
    from pyventus.reactive import ObservableValue


    def validate_natural_number(value: object) -> None:
        if not isinstance(value, int) or value < 0:
            raise ValueError(f"{value!r} is not a natural number")


    obsv = ObservableValue[int](seed=-1, validators=[validate_natural_number])
    obsv.subscribe(
        next_callback=lambda val: print(f"Next: {val}"),
        error_callback=lambda err: print(f"Error: {err}"),
        complete_callback=lambda: print(f"Completed!"),
    )

    obsv.set_value(0)
    obsv.set_value(-7)
    obsv.clear_value()
    ```

## Key Highlights

&emsp;&emsp;In addition to the capabilities inherited from the `Observable` base class and the behavior already described above, the `ObservableValue` class also offers a series of distinct highlights that are worth mentioning:

- **Sync and Async Validation:** Any of the `validators` can be defined as either a `sync` or `async` callable. However, it is important to note that all of them are run concurrently during validation and executed as defined, meaning that blocking validators will still freeze the event loop until they finish.

    ```Python linenums="1" hl_lines="5 9 13 22-24 33-36"
    from asyncio import sleep
    from pyventus.reactive import ObservableValue


    def validate_username_type(value: object) -> None:
        if not isinstance(value, str):
            raise TypeError("Username must be a string")

    def validate_username_length(value: str) -> None:
        if not 3 <= len(value) <= 20:
            raise ValueError("Username must be 3-20 characters long")

    async def validate_username_availability(value: str) -> None:
        await sleep(0.25)  # Simulate an I/O check
        if value.lower() == "taken":
            raise ValueError("Username is already taken")


    obsv = ObservableValue[str | None](
        seed=None,
        validators=[  # (1)!
            validate_username_type,          #  Sync: Check type first.
            validate_username_length,        #  Sync: Check length next.
            validate_username_availability,  # Async: Check availability last.
        ],
    )
    obsv.subscribe(
        next_callback=lambda value: print(f"Accepted: {value}"),
        error_callback=lambda error: print(f"Rejected: {error}"),
    )


    obsv.set_value("ok")     # Rejected: Too short.
    obsv.set_value("sam")    # Accepted: Valid username.
    obsv.set_value(123567)   # Rejected: Not a string.
    obsv.set_value("taken")  # Rejected: Already taken.
    ```

    1. &emsp;&emsp;Validators run in the order they are registered. Therefore, sequence your validators so that prerequisites are handled first, followed by lightweight checks and then asynchronous operations, ensuring the most efficient path to validation.

- **Order-Preserving Execution:** All update and retrieval operations inside the `ObservableValue` are managed and synchronized through a queue, ensuring that their order is preserved and no inconsistent states or notifications are generated.

    ```Python linenums="1" hl_lines="6 13-14 16-17 19-20"
    from asyncio import run, sleep
    from pyventus.reactive import ObservableValue


    async def variable_delay_validator(value: str) -> None:
        await sleep(0.3 if value == "first" else 0.01)


    async def main() -> None:
        obsv = ObservableValue[str](seed="", validators=[variable_delay_validator])
        obsv.subscribe(next_callback=lambda value: print(f"Notified: {value}"))

        obsv.set_value("first")  # (1)!
        obsv.get_value(lambda value: print(f"Read: {value}"))

        obsv.set_value("second")
        obsv.get_value(lambda value: print(f"Read: {value}"))

        obsv.set_value("third")
        obsv.get_value(lambda value: print(f"Read: {value}"))

        print("Three updates submitted.")
        await obsv.wait_for_tasks()


    run(main())
    ```

    1. &emsp;&emsp;Although validation of `first` takes longer than validation of the subsequent values, the observable preserves submission order, so each read and notification occurs in sequence.

        ```console
        Three updates submitted.
        Notified: first
        Read: first
        Notified: second
        Read: second
        Notified: third
        Read: third
        ```

- **Subscriber Priming:** One or more subscribers can be primed at any time through the `prime_subscribers()` method of an `ObservableValue`. Based on its current state, this method will trigger the corresponding signals for only the given subscribers.

    ```Python linenums="1" hl_lines="11-20 25-30"
    from pyventus.reactive import ObservableValue


    def validate_natural_number(value: object) -> None:
        if not isinstance(value, int) or value < 0:
            raise ValueError(f"{value!r} is not a natural number")


    obsv = ObservableValue[int](seed=-1, validators=[validate_natural_number])

    sub1, sub2 = obsv.prime_subscribers(
        obsv.subscribe(
            next_callback=lambda value: print(f"Next (Sub1): {value}"),
            error_callback=lambda error: print(f"Error (Sub1): {error}"),
        ),
        obsv.subscribe(
            next_callback=lambda value: print(f"Next (Sub2): {value}"),
            error_callback=lambda error: print(f"Error (Sub2): {error}"),
        ),
    )

    obsv.set_value(0)
    obsv.set_value(-7)

    sub3 = obsv.prime_subscribers(
        obsv.subscribe(
            next_callback=lambda value: print(f"Next (Sub3): {value}"),
            error_callback=lambda error: print(f"Error (Sub3): {error}"),
        )
    )
    ```

## Usage Examples

&emsp;&emsp;To illustrate how `ObservableValue` works in practice, the following self-contained examples demonstrate the different ways it can be defined, subscribed to, and updated across various scenarios:

```Python title="Reactive Console Input" linenums="1" hl_lines="9 14-26 30 33 35"
from pyventus.reactive import ObservableValue


def validate_non_empty(text: str) -> None:
    if not text.strip():
        raise ValueError("Input cannot be empty.")


input_value = ObservableValue[str](seed="", validators=[validate_non_empty])


def main() -> None:

    with input_value.subscribe() as subctx:

        @subctx.on_next
        def show_value(text: str) -> None:
            print(f"- Input received: {text}")

        @subctx.on_error
        def show_error(error: Exception) -> None:
            print(f"- Invalid input: {error}")

        @subctx.on_complete
        def show_completion() -> None:
            print("- Input finished.")

    try:
        while True:
            text = input("Enter text (or 'quit' to exit): ").strip()
            if text.lower() in {"quit", "exit"}:
                break
            input_value.set_value(text)
    finally:
        input_value.clear_value()


if __name__ == "__main__":
    main()
```
