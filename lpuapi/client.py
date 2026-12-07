"""
LPU Touch API client.

Two backends, two auth styles (discovered by watching the app's own traffic):

  1. mobileapi.lpu.in/api   -- bearer-token REST. You CAN log in from scratch:
                               POST /security/createToken {userName, password}
                               -> {"token": ...}; send it as "Authorization: Bearer <token>".

  2. ums.lpu.in/.../umswebservice.svc -- the main data service (attendance,
     timetable, profile, fees, marks). Auth is a per-device session GUID
     ("AccessToken") plus a DeviceId, baked into the URL path. That GUID is
     minted by an encrypted login call, so this client does NOT reproduce it;
     you grab it once from a real app session and reuse it (see README).

Everything here is read-only and talks only to your own account.
"""
from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any, Optional

UMS = "https://ums.lpu.in/umswebservice/umswebservice.svc"
MOBILE = "https://mobileapi.lpu.in"
UA = "lpuapi/0.1 (+https://github.com/)"


@dataclass
class Session:
    """Credentials for the two backends. See config.example.json."""
    user_id: str                      # your registration number
    access_token: str                 # ums.svc session GUID (from an app login)
    device_id: str                    # ums.svc device id (from an app login)
    bearer: Optional[str] = None      # mobileapi token (can be fetched via login())

    @classmethod
    def from_file(cls, path: str) -> "Session":
        with open(path) as f:
            d = json.load(f)
        return cls(
            user_id=str(d["user_id"]),
            access_token=d["access_token"],
            device_id=d["device_id"],
            bearer=d.get("bearer"),
        )

    @classmethod
    def from_env(cls) -> "Session":
        return cls(
            user_id=os.environ["LPU_USER_ID"],
            access_token=os.environ["LPU_ACCESS_TOKEN"],
            device_id=os.environ["LPU_DEVICE_ID"],
            bearer=os.environ.get("LPU_BEARER"),
        )


class LPUClient:
    def __init__(self, session: Session, timeout: int = 25):
        self.s = session
        self.timeout = timeout

    # ---- low-level helpers -------------------------------------------------
    def _req(self, url: str, method: str = "GET",
             data: Optional[bytes] = None, headers: Optional[dict] = None) -> Any:
        hdr = {"User-Agent": UA, "Accept": "application/json"}
        if headers:
            hdr.update(headers)
        req = urllib.request.Request(url, data=data, method=method, headers=hdr)
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            raw = r.read().decode("utf-8", "replace")
        try:
            body = json.loads(raw)
        except ValueError:
            return raw
        # ums.svc wraps results as {"<Method>Result": <payload>}; unwrap it.
        if isinstance(body, dict) and len(body) == 1:
            k = next(iter(body))
            if k.endswith("Result"):
                val = body[k]
                if isinstance(val, str):
                    try:
                        return json.loads(val)
                    except ValueError:
                        return val
                return val
        return body

    def _ums(self, *parts: str) -> str:
        return UMS + "/" + "/".join(urllib.parse.quote(str(p), safe="") for p in parts)

    # ---- mobileapi.lpu.in (bearer) ----------------------------------------
    def login(self, username: str, password: str) -> str:
        """Standalone login for the mobileapi backend. Returns + stores a bearer token."""
        payload = json.dumps({"userName": username, "password": password}).encode()
        out = self._req(f"{MOBILE}/security/createToken", "POST", payload,
                        {"Content-Type": "application/json"})
        if not (isinstance(out, dict) and out.get("token")):
            raise RuntimeError(f"login failed: {out}")
        self.s.bearer = out["token"]
        return self.s.bearer

    def mobile_get(self, path: str, **query) -> Any:
        """GET an /api/... endpoint using the bearer token."""
        if not self.s.bearer:
            raise RuntimeError("no bearer token; call login() first")
        url = f"{MOBILE}{path}"
        if query:
            url += "?" + urllib.parse.urlencode(query)
        return self._req(url, headers={"Authorization": f"Bearer {self.s.bearer}"})

    def marks(self):      return self.mobile_get("/api/Student/GetStudentMarks")
    def result(self):     return self.mobile_get("/api/Student/GetStudentResult")
    def holidays(self):   return self.mobile_get("/api/Student/Holidays")
    def seating_plan(self): return self.mobile_get("/api/Student/SeatingPlan")

    # ---- ums.lpu.in/.../umswebservice.svc (session GUID) ------------------
    # Argument order per endpoint was taken verbatim from observed traffic.
    def attendance(self) -> Any:
        return self._req(self._ums("StudentAttendanceForServiceNew",
                                   self.s.user_id, self.s.access_token, self.s.device_id))

    def attendance_detail(self, course_code: str) -> Any:
        return self._req(self._ums("StudentAttendanceDetailForService",
                                   self.s.user_id, self.s.access_token, self.s.device_id,
                                   course_code))

    def timetable(self) -> Any:
        return self._req(self._ums("StudentTimeTableForService",
                                   self.s.user_id, self.s.access_token, self.s.device_id))

    def profile(self) -> Any:
        return self._req(self._ums("Profile",
                                   self.s.access_token, self.s.device_id, self.s.user_id))

    def basic_info(self) -> Any:
        return self._req(self._ums("StudentBasicInfoForService",
                                   self.s.user_id, self.s.access_token, self.s.device_id,
                                   "null", "null"))

    def account_statement(self, session: str) -> Any:
        """session e.g. '2026-2027'."""
        return self._req(self._ums("StudentAccountStatmentForServiceNew",
                                   self.s.user_id, self.s.access_token, self.s.device_id,
                                   session))

    def academic_task_marks(self) -> Any:
        return self._req(self._ums("GetStudentAcademicTaskMarks",
                                   self.s.access_token, self.s.device_id, self.s.user_id))

    def messages(self) -> Any:
        return self._req(self._ums("StudentMyMessagesForService",
                                   self.s.user_id, self.s.access_token, self.s.device_id))

    def tiles(self) -> Any:
        return self._req(self._ums("GetTiles",
                                   self.s.user_id, self.s.access_token, self.s.device_id))
