# Observable Task

&emsp;&emsp;The `ObservableTask` class is an `Observable` subclass designed to wrap any Python callable and its arguments into a self-contained, reactive unit of work. Unlike a standard function call that runs immediately and returns a result to the caller, an `ObservableTask` is evaluated lazily by packaging the callable and its parameters together so you can pass the task around, attach multiple observers to it, and trigger its execution whenever needed.

&emsp;&emsp;With `ObservableTask`, you can turn both `sync` and `async` functions or generators, as well as custom callable objects, into push-based observables. Once the task is triggered, it executes the wrapped callback with the given arguments and streams any returned or yielded values, raised exceptions, and completion signals to its subscribers accordingly.

## Declaration

&emsp;&emsp;An `ObservableTask` can be created in two ways depending on whether you are wrapping a single one-off call or reusing the same function with different arguments.

- **Direct Instantiation:** You can instantiate the `ObservableTask` class directly by passing both the callable and its positional or keyword arguments to the constructor. This packages that specific callable and those exact arguments into a single `ObservableTask` instance ready to be subscribed to and executed on demand.

    ```Python linenums="1" hl_lines="9-11"
    from pyventus.reactive import ObservableTask


    def stream_text(string: str, reverse: bool = False):
        yield from reversed(string) if reverse else string


    obst: ObservableTask[str] = ObservableTask[str](
        callback=stream_text,
        args=("Hello, World!",),
        kwargs={"reverse": True},
    )
    ```

- **Decorator Wrapping:** When the function stays the same across calls and only its arguments change, you can wrap it with the `@as_observable_task` decorator instead of instantiating `ObservableTask` manually every time. Once decorated, calling the function with your parameters automatically creates and returns a new `ObservableTask` for that function and those arguments, rather than executing the function and returning its value right away.

    ```Python linenums="1" hl_lines="4-5 9-10"
    from pyventus.reactive import as_observable_task, ObservableTask


    @as_observable_task
    def stream_text(string: str, reverse: bool = False):
        yield from reversed(string) if reverse else string


    obst1: ObservableTask[str] = stream_text("Hello, World1!", reverse=True)
    obst2: ObservableTask[str] = stream_text("Hello, World2!", reverse=False)
    ```

## Signal Triggering

&emsp;&emsp;Every observable emits three types of signals to communicate with its subscribers, and `ObservableTask` translates standard Python execution flows directly into those signals.

- **Next:** This signal is triggered by the `return` or `yield` statements inside the wrapped callable, carrying the returned value or yielded values directly to the subscribers depending on the callable type.

    - **Regular Functions and Methods:** In both `sync` and `async` functions or methods, this signal is triggered when the callable returns, streaming the returned value to its subscribers.

        ```Python linenums="1" hl_lines="6 10"
        from pyventus.reactive import as_observable_task, ObservableTask


        @as_observable_task
        def uppercase_text(text: str):  # (1)!
            return text.upper()


        obst: ObservableTask[int] = uppercase_text("Hello, World!")
        obst.subscribe(next_callback=lambda val: print(f"Next: {val}"))
        obst()
        ```

        1. You can also work with `async` functions:
          ```Python hl_lines="1"
          async def uppercase_text(text: str):
          ```

    - **Generators** In both `sync` and `async` generators, this signal is triggered on every `yield` expression, streaming each yielded value to the subscribers as the generator iterates.

        ```Python linenums="1" hl_lines="7 11"
        from pyventus.reactive import as_observable_task, ObservableTask


        @as_observable_task
        def stream_text(text: str):  # (1)!
            for character in text:
                yield character


        obst: ObservableTask[str] = stream_text("Hello, World!")
        obst.subscribe(next_callback=lambda value: print(f"Next: {value}"))
        obst()
        ```

        1. You can also work with `async` generators:
          ```Python linenums="1" hl_lines="1"
          async def stream_text(text: str):
          ```

- **Error:** This signal is triggered by raising any unhandled exception distinct from `Observable.Completed` inside the wrapped callable, immediately stopping execution and sending that exception to the subscribers.

    ```Python linenums="1" hl_lines="8 15"
    from pyventus.reactive import as_observable_task, ObservableTask


    @as_observable_task
    def stream_text(text: str, max_chars: int):
        for index, character in enumerate(text):
            if index == max_chars:
                raise ValueError("Text is too long")
            yield character


    obst: ObservableTask[str] = stream_text("Hello, World!", max_chars=5)
    obst.subscribe(
        next_callback=lambda val: print(f"Next: {val}"),
        error_callback=lambda err: print(f"Error: {err}"),
    )
    obst()
    ```

- **Complete:** This signal is triggered whenever the `Observable.Completed` exception is raised during the execution of the `ObservableTask`. By default, this exception is always raised once the wrapped callable finishes executing. However, you can disable this behavior by setting the `auto_complete` property to `False`, requiring `Observable.Completed` to be raised explicitly inside the wrapped callable to trigger the signal.

    ```Python linenums="1" hl_lines="1 4 12 19"
    from pyventus.reactive import as_observable_task, Completed, ObservableTask


    @as_observable_task(auto_complete=False)  # (1)!
    def stream_text(text: str, max_chars: int, truncate: bool = False):
        for index, character in enumerate(text):
            if index == max_chars:
                if truncate:
                    break
                raise ValueError("Text is too long")
            yield character
        raise Completed


    obst: ObservableTask[str] = stream_text("Hello, World!", max_chars=5, truncate=True)
    obst.subscribe(
        next_callback=lambda val: print(f"Next: {val}"),
        error_callback=lambda err: print(f"Error: {err}"),
        complete_callback=lambda: print(f"Completed!"),
    )
    obst()
    ```

    1. &emsp;&emsp;By default, `auto_complete` is set to `True`. When enabled, `Completed` is raised automatically once the wrapped callable finishes executing. This produces the same behavior as the previous example, but implicitly:

        ```Python linenums="1" hl_lines="1"
        @as_observable_task(auto_complete=True)
        def stream_text(text: str, max_chars: int, truncate: bool = False):
            for index, character in enumerate(text):
                if index == max_chars:
                    if truncate:
                        break
                    raise ValueError("Text is too long")
                yield character
        ```

        &emsp;&emsp;Enabling `auto_complete` does not prevent you from raising `Completed` explicitly. You can still raise it inside the wrapped callable whenever you want to trigger the `complete` signal early.

## Key Highlights

&emsp;&emsp;In addition to the capabilities inherited from the `Observable` base class and the behavior already described above, the `ObservableTask` class also offers a series of distinct highlights that are worth mentioning:

- **Order-Preserving Execution:** Calls to an `ObservableTask` are managed and synchronized through an internal queue, ensuring that their order is preserved and no inconsistent notifications are generated.

    ```Python linenums="1" hl_lines="22-24"
    from asyncio import run, sleep

    from pyventus.reactive import as_observable_task, ObservableTask


    async def main() -> None:
        click_number = 0

        @as_observable_task(auto_complete=False)
        async def process_click():
            nonlocal click_number
            click_number += 1

            current_click = click_number
            yield f"Click {current_click}: started"
            await sleep(0.3 if current_click == 1 else 0.01)
            yield f"Click {current_click}: finished"

        obst: ObservableTask[str] = process_click()
        obst.subscribe(next_callback=print)  # (1)!

        obst()
        obst()
        obst()

        print("Three executions submitted.")
        await obst.wait_for_tasks()


    run(main())
    ```

    1. &emsp;&emsp;Although the first execution takes longer than the subsequent ones, the internal queue preserves call order, ensuring that each click’s notifications are delivered together and in sequence.

        ```console
        Three executions submitted.
        Click 1: started
        Click 1: finished
        Click 2: started
        Click 2: finished
        Click 3: started
        Click 3: finished
        ```

- **Simplified Execution for Observable Tasks:** Having to explicitly call each observable task to initiate their execution can be tedious and easily overlooked, especially when working with multiple observables at the same time. However, by using observable tasks within a `with` statement block, you can avoid this manual work and enable what is known as their execution context, which will allow you to work with them as usual while ensuring that they are called upon exiting the context block.

    ```Python linenums="1" hl_lines="10"
    from pyventus.reactive import as_observable_task


    @as_observable_task
    def simple_counter(stop: int):
        for count in range(stop):
            yield count + 1


    with simple_counter(stop=16) as obst:
        obst.subscribe(lambda val: print(f"Subscriber 1 - Received: {val}"))
        obst.subscribe(lambda val: print(f"Subscriber 2 - Received: {val}"))
        obst.subscribe(lambda val: print(f"Subscriber 3 - Received: {val}"))
    ```

- **Thread Offloading for Observable Tasks:** By default, the processing of each observable task is handled by the AsyncIO framework, either synchronously or asynchronously depending on the context. However, for multithreaded environments, Pyventus also provides support for running these observable tasks in separate threads.

    ```Python linenums="1" hl_lines="17 26-28"
    from concurrent.futures import ThreadPoolExecutor
    from threading import current_thread
    from time import sleep

    from pyventus.reactive import as_observable_task


    @as_observable_task
    def simple_counter(name: str, stop: int):
        for count in range(stop):
            sleep(0.1)  # Simulate blocking, I/O-like work
            yield name, count + 1


    if __name__ == "__main__":

        with ThreadPoolExecutor(max_workers=3) as executor:
            obstA = simple_counter("A", 8)
            obstB = simple_counter("B", 8)
            obstC = simple_counter("C", 8)

            obstA.subscribe(lambda item: print(f"{current_thread().name}: Task {item[0]} -> {item[1]}"))
            obstB.subscribe(lambda item: print(f"{current_thread().name}: Task {item[0]} -> {item[1]}"))
            obstC.subscribe(lambda item: print(f"{current_thread().name}: Task {item[0]} -> {item[1]}"))

            obstA(executor)  # (1)!
            obstB(executor)
            obstC(executor)
    ```

    1. &emsp;&emsp;Although `simple_counter` blocks while it works, each observable runs on its own thread, so the others can continue running concurrently. Output order may vary.

        ```console
        ThreadPoolExecutor-0_1: Task B -> 1
        ThreadPoolExecutor-0_2: Task C -> 1
        ThreadPoolExecutor-0_0: Task A -> 1
        ThreadPoolExecutor-0_1: Task B -> 2
        ThreadPoolExecutor-0_0: Task A -> 2
        ThreadPoolExecutor-0_2: Task C -> 2
        ThreadPoolExecutor-0_1: Task B -> 3
        ThreadPoolExecutor-0_2: Task C -> 3
        ThreadPoolExecutor-0_0: Task A -> 3
        ThreadPoolExecutor-0_1: Task B -> 4
        ThreadPoolExecutor-0_2: Task C -> 4
        ThreadPoolExecutor-0_0: Task A -> 4
        ThreadPoolExecutor-0_1: Task B -> 5
        ThreadPoolExecutor-0_2: Task C -> 5
        ThreadPoolExecutor-0_0: Task A -> 5
        ThreadPoolExecutor-0_0: Task A -> 6
        ThreadPoolExecutor-0_2: Task C -> 6
        ThreadPoolExecutor-0_1: Task B -> 6
        ThreadPoolExecutor-0_1: Task B -> 7
        ThreadPoolExecutor-0_0: Task A -> 7
        ThreadPoolExecutor-0_2: Task C -> 7
        ThreadPoolExecutor-0_2: Task C -> 8
        ThreadPoolExecutor-0_1: Task B -> 8
        ThreadPoolExecutor-0_0: Task A -> 8
        ```

## Usage Examples

&emsp;&emsp;To illustrate how `ObservableTask` works in practice, the following self-contained examples demonstrate the different ways it can be defined, subscribed to, and executed across various scenarios:

```Python title="Non-Blocking HTTP Fetcher" linenums="1" hl_lines="5 8-9 51 54 56-57 61-62 66"
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection, HTTPException, HTTPResponse, HTTPSConnection
from urllib.parse import ParseResult, urlparse

from pyventus.reactive import as_observable_task


@as_observable_task
def http_get(url: str) -> str:
    """Perform an HTTP GET request and return the response data."""
    parsed_url: ParseResult = urlparse(url)  # Parse the URL

    # Create a connection based on the URL scheme (HTTP or HTTPS)
    if parsed_url.scheme == "https":
        connection: HTTPConnection = HTTPSConnection(parsed_url.netloc)
    else:
        connection: HTTPConnection = HTTPConnection(parsed_url.netloc)

    # Send the request, retrieve the response, and close the connection
    connection.request("GET", parsed_url.path)
    response: HTTPResponse = connection.getresponse()
    data: str = response.read().decode()
    connection.close()

    # Raise an exception for HTTP errors; otherwise, return the response
    if response.status >= 400:
        raise HTTPException(response.status, data)
    return data


def main():
    print(
        "🌐  Welcome to the Reactive HTTP Fetcher!\n\n💡  Try searching for:\n"
        "    1. - https://httpbin.org/get\n"
        "    2. - https://httpbin.org/uuid\n"
        "    3. - https://httpbin.org/ip\n"
        "    4. - https://httpbin.org/404"
    )

    prompt = "\n🔗  Enter the URL (Type '\033[36mexit\033[0m' to quit): "
    metrics = {"success_count": 0, "error_count": 0}  # Initialize metrics
    executor = ThreadPoolExecutor()  # Create a thread pool for concurrent execution

    while True:
        # Get user input
        url = input(prompt)
        if url.lower() == "exit":
            break

        # Call the HTTP function, which returns an observable
        obs = http_get(url)

        # Subscribe to the observable using a subscription context
        with obs.subscribe() as subctx:

            @subctx.on_next
            def next(result: str) -> None:
                metrics["success_count"] += 1  # Increment success count
                print(f"\r{' ' * len(prompt)}\r✅  HTTPResponse: {result!r}\n", end=f"{prompt}")

            @subctx.on_error
            def error(error: Exception) -> None:
                metrics["error_count"] += 1  # Increment error count
                print(f"\r{' ' * len(prompt)}\r⚠️   HTTPException: {error!r}\n", end=f"{prompt}")

        obs(executor)  # Execute the observable with the thread pool
        print(f"🔍  Requested URL: \033[32m{url!r}\033[0m \n⏳  Fetching data... ")

    # Shutdown the executor
    executor.shutdown()

    # Print summary of requests
    print(
        f"\n🎯  Summary:\n"
        f"    - Total Requests: {metrics['success_count'] + metrics['error_count']}\n"
        f"    - Successful Requests: \033[32m{metrics['success_count']}\033[0m\n"
        f"    - Error Requests: \033[31m{metrics['error_count']}\033[0m"
    )


main()
```
