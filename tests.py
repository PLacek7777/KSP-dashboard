from math import cos, sin
import time


class _VesselSituation:
    orbiting = "orbiting"
    sub_orbital = "sub_orbital"
    landed = "landed"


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
    def __init__(self, name: str, get_state, is_orbiting_fn):
        self.name = name
        self._get_state = get_state
        self._is_orbiting_fn = is_orbiting_fn
        self.orbit = _OrbitMock(get_state)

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
        )

    @property
    def vessels(self) -> list[_VesselMock]:
        return [
            _VesselMock(
                name=vessel_name,
                get_state=self._client._compute_state,
                is_orbiting_fn=self._client._is_in_orbit,
            )
            for vessel_name in self._client._vessels_names
        ]


class Client:
    """Klasa mock udająca klienta krpc.connect(...) ze strukturą kompatybilną z oryginalnym kodem."""

    def __init__(self, name: str = "Willson", address: str = "192.168.50.200"):
        self.name = name
        self.address = address
        self._start_time = time.monotonic()
        self._active_vessel_name = "Kerbal X (Mock)"
        self._vessels_names = ["Kerbal X (Mock)", "Mun Lander", "Satellite Alpha"]
        self.space_center = _SpaceCenterMock(self)

    def _elapsed(self) -> float:
        return time.monotonic() - self._start_time

    def _is_in_orbit(self) -> bool:
        return self._elapsed() >= 120.0

    def _compute_state(self) -> dict:
        t = self._elapsed()

        if t < 120.0:
            alt = (t ** 2) * 4.5
            ias = t * 18.0
            vs = t * 9.0
            q = max(0.0, 15.0 * (t / 40.0) * max(0.0, 1.0 - (t / 100.0)))
            ap = (alt / 1000.0) + ((t ** 1.5) * 0.8)
            pe = 0.0
        else:
            orbit_t = t - 120.0
            alt = 85000.0 + 5000.0 * sin(orbit_t * 0.05)
            ias = 2250.0 + 100.0 * cos(orbit_t * 0.05)
            vs = 250.0 * cos(orbit_t * 0.05)
            q = 0.0
            ap = 90.0
            pe = 80.0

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
    """Zamiennik krpc.connect(...) zwracający obiekt kompatybilny z krpc.Client."""
    return Client(name=name, address=address)