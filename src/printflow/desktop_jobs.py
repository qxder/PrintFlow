"""Serialize PDFium work and pass job notifications to the UI thread."""

from collections.abc import Callable, Iterator
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from queue import Empty, SimpleQueue
from threading import Event

from .pipeline import ConversionCancelled, check_cancelled


@dataclass(frozen=True)
class Message:
    job: int
    kind: str
    value: object = None


class DesktopJobs:
    def __init__(self) -> None:
        self._pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="printflow-pdf")
        self._results: SimpleQueue[Message] = SimpleQueue()
        self._current: tuple[Event, Future] | None = None
        self.job = 0

    def start(self, task: Callable) -> None:
        self.invalidate()
        job = self.job
        stopped = Event()

        def progress(done: int, total: int) -> None:
            check_cancelled(stopped.is_set)
            self._results.put(Message(job, "progress", (done, total)))

        def run() -> None:
            try:
                check_cancelled(stopped.is_set)
                value = task(stopped.is_set, progress)
            except ConversionCancelled:
                self._results.put(Message(job, "cancelled"))
            except Exception as exc:
                self._results.put(Message(job, "error", exc))
            else:
                self._results.put(Message(job, "done", value))

        self._current = stopped, self._pool.submit(run)

    def cancel(self) -> None:
        if self._current:
            stopped, future = self._current
            stopped.set()
            if future.cancel():
                self._results.put(Message(self.job, "cancelled"))

    def invalidate(self) -> None:
        self.cancel()
        self.job += 1

    def poll(self) -> Iterator[Message]:
        while True:
            try:
                message = self._results.get_nowait()
            except Empty:
                return
            if message.job == self.job:
                if message.kind != "progress":
                    self._current = None
                yield message

    def close(self) -> None:
        self.invalidate()
        self._pool.shutdown(wait=False, cancel_futures=True)
