"""Process-local rolling quotas shared by all sessions and nodes."""
from collections import deque
from dataclasses import dataclass
from threading import Lock
from time import monotonic


class QuotaExceeded(Exception):
    pass


@dataclass
class Reservation:
    timestamp: float
    count: int
    tokens: int


class MinuteLimit:
    def __init__(self, rpm, tpm):
        self.rpm = rpm
        self.tpm = tpm
        self.lock = Lock()
        self.entries = deque()
        self.requests = 0
        self.blocked_until = 0.0

    def reserve(self, tokens):
        with self.lock:
            now = monotonic()
            while self.entries and self.entries[0].timestamp <= now - 60:
                self.entries.popleft()
            if (now < self.blocked_until or len(self.entries) >= self.rpm
                    or sum(r.tokens for r in self.entries) + tokens > self.tpm):
                raise QuotaExceeded()
            self.requests += 1
            entry = Reservation(now, self.requests, tokens)
            self.entries.append(entry)
            return entry

    def reconcile(self, entry, actual):
        with self.lock:
            entry.tokens = actual

    def cooldown(self, seconds):
        with self.lock:
            self.blocked_until = max(self.blocked_until, monotonic() + seconds)
