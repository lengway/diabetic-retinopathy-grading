"""Access from phones and tablets. The computer with the service shows a QR code, a phone opens it and is connected.

Without DR_LAN=1 the service answers only to this computer. Codes and sessions are only in memory: a restart
disconnects every phone. The code works once and for five minutes. Only hashes are kept.
The connection is HTTP without encryption, so it is only for a private hotspot and invented patients.
"""
import base64
import hashlib
import re
import secrets
import socket
import subprocess
import time
from typing import Literal

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from . import reading
from .validation import ApiError

Role = Literal["nurse", "laboratory", "photo", "doctor"]
COOKIE, INVITE_SECONDS, SESSION_SECONDS = "dr_session", 5 * 60, 12 * 60 * 60
LOCAL = {"localhost", "127.0.0.1"}
PUBLIC = {"/join", "/static/join.js", "/static/app.css", "/api/v1/devices/join"}
router = APIRouter(prefix="/api/v1/devices")


def lan_address() -> str | None:
    """The address of this computer in the local network. A VPN has its own address, and a phone cannot open it."""
    try:
        text = subprocess.run(["ifconfig"], capture_output=True, text=True, timeout=5).stdout
    except OSError:
        text = ""
    # Wi-Fi and cable are en0, en1... on a Mac; bridge is the network that the Mac shares itself.
    found = re.findall(r"^(en|bridge)\d+:(?:.*\n[ \t]+)*?.*?inet (\d+\.\d+\.\d+\.\d+)", text, re.M)
    if found:
        return sorted(found, reverse=True)[0][1]
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:  # other systems; nothing is sent
        try:
            s.connect(("192.0.2.1", 9))
            return s.getsockname()[0]
        except OSError:
            return None


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class Access:
    def __init__(self, lan: bool):
        self.lan, self.invites, self.sessions = lan, {}, {}

    def invite(self, role: str) -> str:
        token = secrets.token_urlsafe(24)
        self.invites = {digest(token): (role, time.time() + INVITE_SECONDS)}  # a new code cancels the old one
        return token

    def join(self, token: str) -> str | None:
        role, until = self.invites.pop(digest(token), (None, 0))  # pop: the code works only once
        if role is None or until < time.time():
            return None
        session = secrets.token_urlsafe(32)
        self.sessions[digest(session)] = {"id": secrets.token_hex(4), "role": role, "until": time.time() + SESSION_SECONDS}
        return session

    def role(self, session: str | None) -> str | None:
        found = self.sessions.get(digest(session)) if session else None
        return found["role"] if found and found["until"] > time.time() else None


def check(request: Request, access: Access) -> tuple[int, str, str] | None:
    """Set request.state.role or return an error. It runs before every request."""
    host, name = request.headers.get("host", ""), request.url.hostname
    on_this_computer = request.client is not None and request.client.host in ("127.0.0.1", "::1") and name in LOCAL
    # A phone uses the address of this computer. A name of another site is refused (DNS rebinding).
    if not on_this_computer and not (access.lan and name == (request.scope.get("server") or [None])[0]):
        return 400, "wrong_host", "This address is not allowed."
    origin = request.headers.get("origin")
    if origin and origin.split("://")[-1] != host:  # another site in the same browser must not send requests
        return 403, "wrong_origin", "Requests from other sites are not allowed."
    request.state.role = "computer" if on_this_computer else access.role(request.cookies.get(COOKIE))
    if request.state.role is None and request.url.path not in PUBLIC:
        return 401, "not_connected", "This device is not connected. Scan the QR code on the computer again."
    return None


class Invite(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role: Role


class Join(BaseModel):
    model_config = ConfigDict(extra="forbid")
    token: str = Field(max_length=100)


def only_computer(request: Request) -> Access:
    if request.state.role != "computer":
        raise ApiError(403, "computer_only", "Do this on the computer with the service.")
    return request.app.state.access


@router.get("")
def devices(request: Request):
    access = request.app.state.access
    connected = [{"id": s["id"], "role": s["role"]} for s in list(access.sessions.values()) if s["until"] > time.time()]
    return {"role": request.state.role, "lan": access.lan, "devices": connected if request.state.role == "computer" else []}


@router.post("/invite", status_code=201)
def invite(request: Request, body: Invite):
    access, address = only_computer(request), lan_address()
    if not access.lan or address is None:
        raise ApiError(409, "no_network", "Phones are switched off. Connect the computer to a network and start the service with DR_LAN=1.")
    # The part after # is not sent to the server and is not in any log.
    link = f"http://{address}:{request.url.port or 80}/join#{access.invite(body.role)}"
    try:
        code = base64.b64encode(reading.run_reader("qr", link.encode())).decode()
    except reading.ReaderUnavailable:
        code = None
    return {"link": link, "qr": code, "minutes": INVITE_SECONDS // 60}


@router.post("/join")
def join(request: Request, response: Response, body: Join):
    session = request.app.state.access.join(body.token)
    if session is None:
        raise ApiError(403, "wrong_code", "This code was already used or is too old. Make a new one on the computer.")
    response.set_cookie(COOKIE, session, max_age=SESSION_SECONDS, httponly=True, samesite="strict")
    return {"ok": True}


@router.delete("/{device_id}", status_code=204)
def disconnect(request: Request, device_id: str):
    access = only_computer(request)
    access.sessions = {k: s for k, s in access.sessions.items() if s["id"] != device_id}
