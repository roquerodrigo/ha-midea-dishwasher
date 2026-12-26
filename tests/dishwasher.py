"""
A dishwasher that answers under the real library, in place of the network.

Only ``socket.create_connection`` is replaced, so a test fails in the ways the
library really does.
"""

import os
import threading
from contextlib import contextmanager
from hashlib import sha256
from typing import TYPE_CHECKING
from unittest.mock import patch

from midea_dishwasher_api.protocol import assemble_frame, parse_frame
from midea_dishwasher_api.security import Security, v2_pack, v2_unpack
from midea_dishwasher_api.security.crypto import (
    PACKET_HEADER_LEN,
    SIGN_LEN,
    TYPE_ENCRYPTED_RESPONSE,
    TYPE_ERROR,
    TYPE_HANDSHAKE_RESPONSE,
    aes_cbc_decrypt,
    aes_cbc_encrypt,
    build_header,
)

if TYPE_CHECKING:
    from collections.abc import Iterator

HOST = "192.0.2.10"
PORT = 6444
DEVICE_ID = 100000000000001
TOKEN = "ab" * 64
KEY = "cd" * 32

QUERY = 0x03
CONTROL = 0x02
ZERO_IV = bytes(16)

DOOR_CLOSED = 0x01
RINSE_AID_LACK = 0x02
SALT_LACK = 0x04

REJECTED_HANDSHAKE = build_header(0, TYPE_ERROR) + b"\x00\x00"


FIELD_OFFSETS = {
    "cycle_state": 1,
    "mode": 2,
    "extra_drying": 3,
    "flags": 5,
    "left_time": 6,
    "wash_stage": 9,
    "error_code": 10,
    "temperature": 11,
    "bright": 24,
}
RUNNING_ECO = {
    "cycle_state": 0x03,
    "mode": 0x04,
    "extra_drying": 0x01,
    "flags": DOOR_CLOSED,
    "left_time": 42,
    "wash_stage": 0x02,
    "error_code": 0x00,
    "temperature": 21,
    "bright": 3,
}


def status_body(**changes: int) -> bytes:
    """Return the status of a running ECO cycle, with the given fields changed."""
    body = bytearray(46)
    body[0] = 0x08
    for field, value in (RUNNING_ECO | changes).items():
        body[FIELD_OFFSETS[field]] = value
    return bytes(body)


class FakeDishwasher:
    """What the dishwasher answers, and what it was asked for."""

    def __init__(self) -> None:
        self.status = status_body()
        self.key = bytes.fromhex(KEY)
        # Set to an exception to fail the connection.
        self.unreachable: OSError | None = None
        # Raw bytes that replace an answer; the connection closes after them.
        self.handshake: bytes | None = None
        self.answer: bytes | None = None
        # Keep quiet instead of closing once there is nothing left to read.
        self.is_silent = False
        self.commands: list[bytes] = []
        self.connections: list[FakeConnection] = []
        self.most_open_connections = 0
        self.may_answer = threading.Event()
        self.may_answer.set()
        self.was_asked = threading.Event()

    @property
    def open_connections(self) -> int:
        return sum(not connection.is_closed for connection in self.connections)

    def create_connection(self, *_arguments, **_options) -> FakeConnection:
        if self.unreachable is not None:
            raise self.unreachable
        connection = FakeConnection(self)
        self.connections.append(connection)
        self.most_open_connections = max(
            self.most_open_connections, self.open_connections
        )
        return connection

    @contextmanager
    def on_the_network(self) -> Iterator[FakeDishwasher]:
        with patch("socket.create_connection", self.create_connection):
            yield self


class FakeConnection:
    """One connection, from the side of the dishwasher."""

    def __init__(self, dishwasher: FakeDishwasher) -> None:
        self._dishwasher = dishwasher
        self._security: Security | None = None
        self._inbound = bytearray()
        self.is_closed = False

    def settimeout(self, _timeout: float) -> None:
        pass

    def close(self) -> None:
        self.is_closed = True

    def sendall(self, data: bytes) -> None:
        if self._security is None:
            self._inbound += self._shake_hands()
        else:
            self._inbound += self._answer(data)

    def recv(self, size: int) -> bytes:
        if not self._inbound and self._dishwasher.is_silent:
            raise TimeoutError
        chunk = bytes(self._inbound[:size])
        del self._inbound[:size]
        return chunk

    def _shake_hands(self) -> bytes:
        plain = os.urandom(32)
        key = self._dishwasher.key
        response = (
            build_header(64, TYPE_HANDSHAKE_RESPONSE)
            + b"\x00\x00"
            + aes_cbc_encrypt(plain, key, ZERO_IV)
            + sha256(plain).digest()
        )
        self._security = Security()
        self._security.authenticate(response, key)
        if self._dishwasher.handshake is not None:
            return self._dishwasher.handshake
        return response

    def _answer(self, request: bytes) -> bytes:
        _type, packet = self._security.decode(request)
        msg_type, body = parse_frame(v2_unpack(packet))
        if msg_type == CONTROL:
            self._dishwasher.commands.append(body)
        self._dishwasher.was_asked.set()
        assert self._dishwasher.may_answer.wait(10)
        if self._dishwasher.answer is not None:
            return self._dishwasher.answer
        return self.seal(v2_pack(DEVICE_ID, assemble_frame(self._body, msg_type)))

    @property
    def _body(self) -> bytes:
        return self._dishwasher.status

    def seal(self, packet: bytes) -> bytes:
        """Encrypt a packet the way the dishwasher does, signing its own type."""
        request = bytearray(self._security.encode(packet))
        request[5] = (request[5] & 0xF0) | TYPE_ENCRYPTED_RESPONSE
        header = bytes(request[:PACKET_HEADER_LEN])
        ciphertext = bytes(request[PACKET_HEADER_LEN:-SIGN_LEN])
        plain = aes_cbc_decrypt(ciphertext, self._security.tcp_key, ZERO_IV)
        return header + ciphertext + sha256(header + plain).digest()
