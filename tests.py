from collections import deque
from math import cos, sin
import time


class _VesselSituation:
    orbiting = "orbiting"
    sub_orbital = "sub_orbital"
    landed = "landed"

class _ToggleControl:
    """Supports both method calls like control.sas(True) and attribute read/write."""

    def __init__(self, initial: bool = False):
        self._attr_name: str = ""
        self._initial: bool = bool(initial)

    def __set_name__(self, owner, name: str) -> None:
        self._attr_name = f"_toggle_{name}"

    def _get_value(self, instance) -> bool:
        return getattr(instance, self._attr_name, self._initial)

    def _set_value(self, instance, value: bool) -> bool:
        val = bool(value)
        setattr(instance, self._attr_name, val)
        return val

    def __get__(self, instance, owner):
        if instance is None:
            return self
        current = self._get_value(instance)

        def _call(value: bool | None = None) -> bool:
            if value is None:
                return current
            return self._set_value(instance, value)

        _call.value = current
        return _call

    def __set__(self, instance, value: bool) -> None:
        self._set_value(instance, value)


class _ControlMock:
    """Mock of kRPC Vessel.control supporting control.sas(True) and control.rcs(True)."""

    sas = _ToggleControl(False)
    rcs = _ToggleControl(False)
    brakes = _ToggleControl(False)
    gear = _ToggleControl(True)

    def __init__(self, on_stage_fn=None, on_throttle_fn=None):
        self._throttle: float = 0.0
        self._on_stage_fn = on_stage_fn
        self._on_throttle_fn = on_throttle_fn

    @property
    def throttle(self) -> float:
        return self._throttle

    @throttle.setter
    def throttle(self, value: float) -> None:
        self._throttle = max(0.0, min(1.0, float(value)))
        if self._on_throttle_fn:
            self._on_throttle_fn(self._throttle)

    def activate_next_stage(self) -> None:
        if self._on_stage_fn:
            self._on_stage_fn()

class _FlightMock:
    def __init__(self, get_state):
        self._get_state = get_state

    @property
    def surface_altitude(self) -> float:
        return self._get_state()["alt"]

    @property
    def true_air_speed(self) -> float:
        return self._get_state()["ias"]

    @property
    def vertical_speed(self) -> float:
        return self._get_state()["vs"]

    @property
    def dynamic_pressure(self) -> float:
        return self._get_state()["q"] * 1000.0


class _BodyMock:
    reference_frame = "body_reference_frame"


class _OrbitMock:
    def __init__(self, get_state):
        self._get_state = get_state
        self.body = _BodyMock()

    @property
    def speed(self) -> float:
        return self._get_state()["ias"]

    @property
    def apoapsis_altitude(self) -> float:
        return self._get_state()["ap"] * 1000.0

    @property
    def periapsis_altitude(self) -> float:
        return self._get_state()["pe"] * 1000.0


class _VesselMock:
    def __init__(self, name: str, get_state, is_orbiting_fn, control: _ControlMock):
        self.name = name
        self._get_state = get_state
        self._is_orbiting_fn = is_orbiting_fn
        self.orbit = _OrbitMock(get_state)
        self.control = control

    @property
    def situation(self):
        if self._is_orbiting_fn():
            return _VesselSituation.orbiting
        return _VesselSituation.sub_orbital

    def flight(self, frame) -> _FlightMock:
        return _FlightMock(self._get_state)


class _SpaceCenterMock:
    VesselSituation = _VesselSituation

    def __init__(self, client):
        self._client = client

    @property
    def active_vessel(self) -> _VesselMock:
        return _VesselMock(
            name=self._client._active_vessel_name,
            get_state=self._client._compute_state,
            is_orbiting_fn=self._client._is_in_orbit,
            control=self._client._control,
        )

    @property
    def vessels(self) -> list[_VesselMock]:
        return [
            _VesselMock(
                name=vessel_name,
                get_state=self._client._compute_state,
                is_orbiting_fn=self._client._is_in_orbit,
                control=self._client._control,
            )
            for vessel_name in self._client._vessels_names
        ]


class Client:
    """Mock client matching krpc.connect(...) with vessel.control and simulated events."""

    def __init__(self, name: str = "Willson", address: str = "192.168.50.200"):
        self.name = name
        self.address = address
        self._start_time = time.monotonic()
        self._active_vessel_name = "Kerbal X (Mock)"
        self._vessels_names = ["Kerbal X (Mock)", "Mun Lander", "Satellite Alpha"]
        self._forced_orbit: bool | None = None
        self._boost_until: float = 0.0
        self._event_queue: deque[dict] = deque()
        self._control = _ControlMock(
            on_stage_fn=lambda: self.trigger_event("stage"),
            on_throttle_fn=self._on_throttle_change,
        )
        self.space_center = _SpaceCenterMock(self)

    def _elapsed(self) -> float:
        return time.monotonic() - self._start_time

    def _is_in_orbit(self) -> bool:
        if self._forced_orbit is not None:
            return self._forced_orbit
        return self._elapsed() >= 120.0

    def _on_throttle_change(self, value: float) -> None:
        if value > 0.0 and self._boost_until < time.monotonic():
            self._boost_until = time.monotonic() + 2.0

    def trigger_event(self, event_name: str, payload: dict | None = None) -> dict:
        now = time.monotonic()
        extra = payload or {}

        if event_name == "stage":
            self._boost_until = now + 5.0
        elif event_name == "orbit":
            self._forced_orbit = True
        elif event_name == "sub_orbital" or event_name == "reentry":
            self._forced_orbit = False
        elif event_name == "reset":
            self._start_time = now
            self._forced_orbit = None
            self._boost_until = 0.0
            self._control.throttle = 0.0
        elif event_name == "switch_vessel":
            target = extra.get("vessel")
            if target and target in self._vessels_names:
                self._active_vessel_name = target
            else:
                idx = (self._vessels_names.index(self._active_vessel_name) + 1) % len(self._vessels_names)
                self._active_vessel_name = self._vessels_names[idx]

        event_msg = {
            "contains": "game_event",
            "event": event_name,
            "vessel": self._active_vessel_name,
            "timestamp": round(now, 2),
            "data": extra,
        }
        self._event_queue.append(event_msg)
        return event_msg

    def pop_events(self) -> list[dict]:
        events = list(self._event_queue)
        self._event_queue.clear()
        return events

    def _compute_state(self) -> dict:
        t = self._elapsed()
        now = time.monotonic()

        if t < 120.0 and not self._forced_orbit:
            alt = (t ** 2) * 4.5
            ias = t * 18.0
            vs = t * 9.0
            q = max(0.0, 15.0 * (t / 40.0) * max(0.0, 1.0 - (t / 100.0)))
            ap = (alt / 1000.0) + ((t ** 1.5) * 0.8)
            pe = 0.0
        else:
            orbit_t = max(0.0, t - 120.0)
            alt = 85000.0 + 5000.0 * sin(orbit_t * 0.05)
            ias = 2250.0 + 100.0 * cos(orbit_t * 0.05)
            vs = 250.0 * cos(orbit_t * 0.05)
            q = 0.0
            ap = 90.0
            pe = 80.0

        throttle_factor = self._control.throttle if self._control.throttle > 0 else 0.3
        if now < self._boost_until:
            vs += 45.0 * throttle_factor
            ias += 120.0 * throttle_factor
            ap += 5.0 * throttle_factor

        return {
            "alt": alt,
            "ias": ias,
            "vs": vs,
            "q": q,
            "ap": ap,
            "pe": pe,
        }

    def close(self) -> None:
        return None


def connect(name: str = "Willson", address: str = "192.168.50.200") -> Client:
    return Client(name=name, address=address)