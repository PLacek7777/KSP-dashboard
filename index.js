const telemetry = new WebSocket(`ws://${location.host}/telemetry`);

const shipName = document.getElementById("name");

const topmenu1 = document.getElementById("top1");
const topmenu2 = document.getElementById("top2");
const topmenu3 = document.getElementById("top3");
const topmenu4 = document.getElementById("top4");

const altM = document.getElementById("alt");
const iasM = document.getElementById("ias");
const vsM = document.getElementById("vs");
const qM = document.getElementById("q");
const apM = document.getElementById("ap");
const peM = document.getElementById("pe");

const sasControls = {
  stability_assist: document.getElementById("sas-stability"),
  maneuver: document.getElementById("sas-maneuver"),
  prograde: document.getElementById("sas-prograde"),
  retrograde: document.getElementById("sas-retrograde"),
  normal: document.getElementById("sas-normal"),
  anti_normal: document.getElementById("sas-antinormal"),
  radial: document.getElementById("sas-radial"),
  anti_radial: document.getElementById("sas-antiradial"),
  target: document.getElementById("sas-target"),
  anti_target: document.getElementById("sas-antitarget"),
};


let sasModes

function sendEvent(name, args = []) {
  telemetry.send(JSON.stringify({
    "contains": "event",
    "event": name,
    "args": args
  }));
}

function getInfo() {
  if (telemetry && telemetry.readyState === WebSocket.OPEN) {
    telemetry.send(
      JSON.stringify({
        contains: "getInfo",
      })
    );
  }
}

const handlers = {
  ticktele (msg) {
    altM.textContent = msg.alt;
    iasM.textContent = msg.ias;
    vsM.textContent = msg.vs;
    qM.textContent = msg.q;
    apM.textContent = msg.ap;
    peM.textContent = msg.pe;
  },

  event (msg) {
    return;
  },

  info (msg) {
    shipName.textContent = msg.activeV;
    sasModes = msg.sasModes;
    for (const [modeName, btn] of Object.entries(sasControls)) {
    if (sasModes.includes(modeName)) {
      btnOn(btn);
    } else {
      btnOff(btn);
    }
  }
},

  alert (msg) {
    btnOn(topmenu4);
  }
}

function btnOn (btn) {
  btn.classList.add("is-on");
}
function btnOff (btn) {
  btn.classList.remove("is-on");
}

topmenu1.addEventListener("click", () => {
  const isOn = topmenu1.classList.toggle("is-on");
  sendEvent("sas", [isOn]);
});

topmenu2.addEventListener('click', () => {
  const isOn = topmenu2.classList.toggle("is-on");
  sendEvent("rcs", [isOn]);

});

topmenu3.addEventListener('click', () => {
  const isOn = topmenu3.classList.toggle("is-on");
  btnOn(topmenu4);
  sendEvent("eng", [isOn]);

});

topmenu4.addEventListener('click', () => {
  if (!topmenu4.classList.contains("is-on")) return;
  topmenu4.classList.toggle('is-on');

});

telemetry.onmessage = (event) => {
  let msg;
  try {
    msg = JSON.parse(event.data);
  } catch {
    return;
  }
  
  const fn = handlers[msg.contains];
  if (fn) {
    fn(msg);
  }

};

telemetry.onopen = () => {
  getInfo();
}