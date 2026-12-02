import time
import krpc
import pyttsx3

conn = krpc.connect(name="Willson", address="192.168.50.200")
ship = conn.space_center.active_vessel
name = ship.name

frame = ship.orbit.body.reference_frame
flight = ship.flight(frame)

accent = True

milestones = [1_000, 5_000, 10_000, 50_000, 100_000, 140_000]
announced = set()
flameouts = set()

orbiting = conn.add_event(lambda: ship.orbit.apoapsis > 140_000 and ship.orbit.periapsis > 140_000)
abort = conn.add_event(lambda: ship.control.abort == True)

def reached():
    speak(f"{name}, stable orbit!")
    orbiting.remove()
    accent = False
orbiting.add_callback(reached)

def aborted():
    speak("Abort! Abort! Abort!")
    print("--------ABORT ABORT ABORT--------")
    abort.remove()
    accent = False

abort.add_callback(aborted)
    

def speak(text: str):
    engine = pyttsx3.init()
    engine.setProperty("voice", "HKEY_LOCAL_MACHINE\\SOFTWARE\\Microsoft\\Speech\\Voices\\Tokens\\TTS_MS_EN-US_ZIRA_11.0")
    engine.say(text)
    engine.runAndWait()
    engine.stop()


while accent:
    alt = flight.mean_altitude
    met = ship.met

    print(f"MET {met:.1f}s | {name}: {alt:.0f} m")

    for target in milestones:
        if alt >= target-100 and target not in announced:
            announced.add(target)
            speak(f"{target} meters")

    for eng in ship.parts.engines:
        if bool(eng.active) and ship.control.throttle > 0.05 and eng.thrust == 0 and eng._object_id not in flameouts:
            flameouts.add(eng._object_id)
            speak("Flame out! Flame out!")


    time.sleep(1)

